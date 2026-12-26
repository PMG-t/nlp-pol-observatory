"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Suspense, useMemo } from "react";

import AnalysisChart from "@/components/AnalysisChart";
import FilterBar from "@/components/FilterBar";
import SaveAnalysis from "@/components/SaveAnalysis";
import { describeSpec } from "@/lib/analyses";
import { DIMENSIONS, readSpec, type Spec } from "@/lib/analysis";
import { api, type Schemas } from "@/lib/client";
import { useUrlState } from "@/lib/url-state";

type Dimension = Spec["group_by"];
const ALL = Object.keys(DIMENSIONS) as Dimension[];
const TIME = ["month", "year"];
const splittable = (group: Dimension, split: Dimension) =>
  split !== group && split !== "profile" && !(TIME.includes(group) && TIME.includes(split));

function Analyze() {
  const { filters, search, setFilters, replace } = useUrlState();
  const spec = useMemo(() => readSpec(search), [search]);
  const { data: runs } = useQuery({
    queryKey: ["lab", "full-runs"],
    queryFn: ({ signal }) => api<Schemas["FullRun"][]>("/lab/runs", undefined, signal),
    retry: false,
  });
  const measure = spec.run_id && !spec.matched_only ? `run:${spec.run_id}` : (spec.metric ?? "posts");

  const set = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(window.location.search);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    const group = (next.get("group") ?? "party") as Dimension;
    const split = next.get("split") as Dimension | null;
    if (split && !splittable(group, split)) next.delete("split");
    replace(next);
  };

  return (
    <div className="stack max-w-6xl">
      <h1>Analizza</h1>
      <p className="lede">Scegli cosa misurare e come raggrupparlo. Ogni numero è calcolato sui dati e porta ai post che conta.</p>
      <div className="flex flex-wrap items-end gap-2">
        <label className="stack w-full min-w-0 sm:w-auto">
          <span className="meta">Misura</span>
          <select className="control w-full" value={measure} onChange={(e) => {
            const value = e.target.value;
            set(value.startsWith("run:") ? { run: value.slice(4), metric: null, matched: null } : { run: null, matched: null, metric: value === "posts" ? null : value });
          }}>
            <option value="posts">Numero di post</option>
            <option value="comments">Commenti dichiarati</option>
            <option value="match_share" disabled={!filters.q && !filters.topic.length}>
              Quota di post con il testo o tema filtrato
            </option>
            {runs?.filter((run) => run.counts.annotated > 0).map((run) => (
              <option key={run.id} value={`run:${run.id}`}>
                Quota «{run.name}» v{run.version_number} · {describeSpec({ kind: "overview", filters: run.scope }).join(", ")}
              </option>
            ))}
          </select>
        </label>
        <label className="stack">
          <span className="meta">Raggruppa per</span>
          <select className="control" value={spec.group_by} onChange={(e) => set({ group: e.target.value })}>
            {ALL.map((d) => <option key={d} value={d}>{DIMENSIONS[d]}</option>)}
          </select>
        </label>
        <label className="stack">
          <span className="meta">Suddividi per</span>
          <select className="control" value={spec.split_by ?? ""} onChange={(e) => set({ split: e.target.value || null })}>
            <option value="">Nessuna suddivisione</option>
            {ALL.filter((d) => splittable(spec.group_by, d)).map((d) => <option key={d} value={d}>{DIMENSIONS[d]}</option>)}
          </select>
        </label>
      </div>
      {runs && !runs.length && (
        <p className="meta">Per misurare un tema o una posizione, classifica un ambito intero nel <Link className="link" href="/lab">Laboratorio</Link>.</p>
      )}
      <FilterBar
        fields={["q", "party", "topic", "period"]}
        filters={filters}
        onChange={setFilters}
        onReset={() => {
          const next = new URLSearchParams(window.location.search);
          for (const key of [...next.keys()]) if (!["metric", "group", "split", "run", "within", "matched"].includes(key)) next.delete(key);
          replace(next);
        }}
      />
      {!!spec.within?.length && <div className="panel flex flex-wrap items-center gap-2"><span className="meta">Selezioni grafiche:</span>{spec.within.map((s, i) => <span className="tag" key={i}>{DIMENSIONS[s.dimension]}: {s.key}</span>)}<button className="btn" onClick={() => set({ within: null, matched: null, run: spec.matched_only ? null : spec.run_id ?? null })}>Rimuovi selezioni</button></div>}
      {spec.matched_only && <p className="warn">Perimetro: solo post classificati «sì» dal criterio salvato.</p>}
      <AnalysisChart
        spec={spec}
        controls={(result) => <SaveAnalysis kind="query" filters={filters} query={spec} suggestedTitle={result.title} />}
      />
    </div>
  );
}

export default function Page() {
  return <Suspense><Analyze /></Suspense>;
}
