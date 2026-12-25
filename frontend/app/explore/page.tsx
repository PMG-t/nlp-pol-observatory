"use client";

import { Suspense, useCallback, useMemo } from "react";

import { useData } from "@/app/providers";
import Chart from "@/components/Chart";
import ChartFrame from "@/components/ChartFrame";
import DatasetExplorer from "@/components/DatasetExplorer";
import FilterBar from "@/components/FilterBar";
import PostList from "@/components/PostList";
import PostPanel from "@/components/PostPanel";
import ProfileTable from "@/components/ProfileTable";
import SaveAnalysis from "@/components/SaveAnalysis";
import SemanticSearch from "@/components/SemanticSearch";
import { timeline } from "@/lib/charts";
import type { Schemas } from "@/lib/client";
import { filterParams, hasFilters } from "@/lib/filters";
import { fmt, monthBounds } from "@/lib/format";
import { useUrlState } from "@/lib/url-state";

const TABS = [
  { id: "posts", label: "Post" },
  { id: "profiles", label: "Profili" },
  { id: "dataset", label: "Dataset" },
];
const PAGE_SIZE = 20;

function SelectionTimeline({ onMonth }: { onMonth: (month: string) => void }) {
  const { filters } = useUrlState();
  const params = useMemo(() => filterParams(filters), [filters]);
  const { data } = useData<Schemas["Overview"]>("/overview", params);
  const months = useMemo(() => data?.timeline.map((t) => t.month) ?? [], [data]);
  const option = useMemo(() => timeline(months, data?.timeline.map((t) => t.posts) ?? [], false), [months, data]);
  if (!data || !data.totals.posts) return null;
  return (
    <ChartFrame
      title="Distribuzione della selezione nel tempo"
      context={`${fmt.int(data.totals.posts)} post · ${data.parties.slice(0, 3).map((p) => `${p.party} ${fmt.pct(p.share)}`).join(" · ")}`}
      method="Post che soddisfano tutti i filtri, per mese. Seleziona una barra per restringere il periodo."
      meta={data.meta}
      table={{ columns: ["Mese", "Post"], rows: data.timeline.map((t) => [fmt.month(t.month), t.posts]) }}
    >
      <Chart height={150} label="Post selezionati per mese" build={option} onSelect={(e) => onMonth(months[e.dataIndex])} />
    </ChartFrame>
  );
}

function Posts() {
  const { filters, search, setFilters, setParam, replace } = useUrlState();
  const sort = search.get("sort") ?? "recent";
  const page = Math.max(1, Number(search.get("page") ?? 1) || 1);
  const selected = search.get("post");
  const meaning = search.get("mode") === "meaning";
  const params = useMemo(() => {
    const next = filterParams(filters);
    next.set("sort", sort);
    next.set("page", String(page));
    next.set("size", String(PAGE_SIZE));
    return next;
  }, [filters, sort, page]);
  const { data, error, isPlaceholderData } = useData<Schemas["PostPage"]>("/posts", params, !meaning);
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;
  const close = useCallback(() => setParam("post", null), [setParam]);
  const select = useCallback((id: string) => setParam("post", id), [setParam]);

  return (
    <div className={`stack ${selected ? "xl:pr-[440px]" : ""}`}>
      <div className="flex gap-1" role="group" aria-label="Modalità di ricerca">
        <button className="btn" aria-pressed={!meaning} onClick={() => setParam("mode", null)}>Parole</button>
        <button className="btn" aria-pressed={meaning} onClick={() => setParam("mode", "meaning")}>Significato</button>
      </div>
      <FilterBar
        filters={filters}
        onChange={setFilters}
        onReset={() => replace(new URLSearchParams(meaning ? { mode: "meaning" } : {}))}
        placeholder={meaning ? "Descrivi un tema con parole tue" : undefined}
      />
      {meaning ? (
        <SemanticSearch filters={filters} selected={selected} onSelect={select} />
      ) : (
        <>
          {filters.q && <p className="meta">Criterio lessicale: tutti i termini devono comparire; le parole singole valgono come inizio di parola, le frasi tra virgolette sono esatte, maiuscole e accenti ignorati. Per cercare il significato usa «Significato».</p>}
          {error && <p className="warn" role="alert">{error.message}</p>}
          {!data && !error && <p className="meta" role="status">Ricerca in corso…</p>}
          {data && (
            <>
              {hasFilters(filters) && <SelectionTimeline onMonth={(m) => setFilters(monthBounds(m))} />}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="num" role="status">
                  <strong>{fmt.int(data.total)}</strong> post{data.meta.filtered && ` su ${fmt.int(data.meta.corpus_population)} (${fmt.pct(data.total / data.meta.corpus_population)})`}
                </p>
                <div className="flex flex-wrap items-center gap-2">
                  <SaveAnalysis kind="overview" filters={filters} suggestedTitle={filters.q ? `Post su «${filters.q}»` : filters.party.length ? `Post di ${filters.party.join(", ")}` : "Selezione di post"} />
                  <select className="control" value={sort} aria-label="Ordinamento" onChange={(e) => setParam("sort", e.target.value === "recent" ? null : e.target.value)}>
                    <option value="recent">Più recenti</option>
                    <option value="oldest">Meno recenti</option>
                    <option value="comments">Più commentati</option>
                  </select>
                </div>
              </div>
              {data.total === 0 && <p className="panel">Nessun post del corpus soddisfa il criterio. Controlla i filtri o usa termini più brevi.</p>}
              <div className={isPlaceholderData ? "opacity-60" : ""}>
                <PostList items={data.items} selected={selected} onSelect={select} />
              </div>
              {pages > 1 && (
                <nav className="flex items-center justify-center gap-3" aria-label="Pagine">
                  <button className="btn" disabled={page <= 1} onClick={() => setParam("page", page === 2 ? null : String(page - 1))}>Precedente</button>
                  <span className="meta num">Pagina {fmt.int(page)} di {fmt.int(pages)}</span>
                  <button className="btn" disabled={page >= pages} onClick={() => setParam("page", String(page + 1))}>Successiva</button>
                </nav>
              )}
            </>
          )}
        </>
      )}
      {selected && <PostPanel id={selected} q={meaning ? "" : filters.q} onClose={close} />}
    </div>
  );
}

function Explore() {
  const { search, replace } = useUrlState();
  const tab = TABS.some((t) => t.id === search.get("tab")) ? search.get("tab")! : "posts";
  return (
    <div className="stack">
      <h1>Esplora</h1>
      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} className="tab" onClick={() => replace(new URLSearchParams(t.id === "posts" ? {} : { tab: t.id }))}>
            {t.label}
          </button>
        ))}
      </div>
      {tab === "posts" && <Posts />}
      {tab === "profiles" && <ProfileTable />}
      {tab === "dataset" && <DatasetExplorer />}
    </div>
  );
}

export default function Page() {
  return <Suspense><Explore /></Suspense>;
}
