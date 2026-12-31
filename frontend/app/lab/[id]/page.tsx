"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import CriterionForm from "@/components/CriterionForm";
import FilterBar from "@/components/FilterBar";
import RunLauncher from "@/components/RunLauncher";
import { apiFilters, describeSpec } from "@/lib/analyses";
import { api, send, type Schemas } from "@/lib/client";
import { readFilters, type Filters } from "@/lib/filters";
import { fmt } from "@/lib/format";
import { share, STATUS, usd } from "@/lib/lab";

const NO_FILTERS = readFilters(new URLSearchParams());

function Launch({ version }: { version: Schemas["CriterionVersion"] }) {
  const [scope, setScope] = useState<Filters>(NO_FILTERS);
  const [kind, setKind] = useState<"sample" | "full">("sample");
  const [size, setSize] = useState(200);
  return (
    <section className="panel stack" aria-label="Nuova classificazione">
      <h2>Classifica con la versione {version.number}</h2>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" aria-pressed={kind === "sample"} onClick={() => setKind("sample")}>Prova su campione</button>
        <button className="btn" aria-pressed={kind === "full"} onClick={() => setKind("full")}>Tutti i post dell&apos;ambito</button>
        {kind === "sample" && (
          <select className="control" value={size} aria-label="Dimensione del campione" onChange={(e) => setSize(Number(e.target.value))}>
            {[50, 100, 200, 400].map((n) => <option key={n} value={n}>{n} post</option>)}
          </select>
        )}
      </div>
      <p className="meta">
        {kind === "sample"
          ? "Metà dei post è estratta a caso (serve a stimare la quota), metà è scelta per affinità di significato (serve a controllare anche i casi rari)."
          : "Classifica ogni post con testo. I testi già classificati con questo criterio non vengono pagati di nuovo."}
      </p>
      <FilterBar fields={["party", "period"]} filters={scope} onChange={(patch) => setScope({ ...scope, ...patch })} onReset={() => setScope(NO_FILTERS)} />
      <RunLauncher
        request={{ version_id: version.id, kind, filters: apiFilters(scope), sample_size: size }}
        label={kind === "sample" ? "Avvia la prova" : "Avvia su tutto l'ambito"}
      />
    </section>
  );
}

export default function Definition() {
  const { id } = useParams<{ id: string }>();
  const client = useQueryClient();
  const [editing, setEditing] = useState(false);
  const { data, error } = useQuery({
    queryKey: ["lab", "definition", id],
    queryFn: ({ signal }) => api<Schemas["Definition"]>(`/lab/definitions/${id}`, undefined, signal),
    retry: false,
  });
  const save = useMutation({
    mutationFn: (criterion: Schemas["Criterion"]) =>
      send<Schemas["Definition"]>("POST", `/lab/definitions/${id}/versions`, criterion),
    onSuccess: (definition) => {
      client.setQueryData(["lab", "definition", id], definition);
      client.invalidateQueries({ queryKey: ["lab", "definitions"] });
      setEditing(false);
    },
  });
  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!data) return <p className="meta" role="status">Lettura del criterio…</p>;
  const latest = data.versions[0];
  const { name, criterion, include, exclude } = latest;

  return (
    <div className="stack max-w-4xl">
      <Link href="/lab" className="meta link">← Laboratorio</Link>
      <h1>{name} <span className="tag align-middle">versione {latest.number}</span></h1>
      {editing ? (
        <>
          <CriterionForm initial={{ name, criterion, include, exclude }} submitLabel="Salva come nuova versione" pending={save.isPending} error={save.error?.message} onSubmit={save.mutate} />
          <button className="link self-start text-sm" onClick={() => setEditing(false)}>Annulla</button>
        </>
      ) : (
        <div className="panel stack">
          <p className="prose-serif">{criterion}</p>
          {include && <p><strong>Includi:</strong> {include}</p>}
          {exclude && <p><strong>Escludi:</strong> {exclude}</p>}
          <button className="btn self-start" onClick={() => setEditing(true)}>Modifica</button>
        </div>
      )}
      {!editing && <Launch version={latest} />}
      {data.runs.length > 0 && (
        <section className="stack">
          <h2>Esecuzioni</h2>
          {data.runs.map((run) => (
            <Link key={run.id} href={`/lab/runs/${run.id}`} className="panel block no-underline hover:border-accent">
              <p>
                <strong>{run.kind === "sample" ? "Prova su campione" : "Ambito intero"}</strong> · versione {run.version_number} ·{" "}
                <span className="tag">{STATUS[run.status] ?? run.status}</span>
              </p>
              <p className="meta">{((run.scope.investigation as {title?:string;posts?:number}|undefined)?.title ?? describeSpec({ kind: "overview", filters: run.scope }).join(" · "))}</p>
              <p className="meta num">
                {fmt.int(run.counts.annotated)} di {fmt.int(run.counts.posts)} classificati · {fmt.int(run.counts.si)} sì{run.kind === "full" && ` (${share(run.counts)})`} ·{" "}
                {usd(run.cost_usd)} · {new Date(run.created_at).toLocaleString("it-IT")}
              </p>
            </Link>
          ))}
        </section>
      )}
    </div>
  );
}
