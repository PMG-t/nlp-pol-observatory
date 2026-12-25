"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useState } from "react";

import PostList, { Party } from "@/components/PostList";
import PostPanel from "@/components/PostPanel";
import RunLauncher from "@/components/RunLauncher";
import { apiFilters, describeSpec, specFilters } from "@/lib/analyses";
import { api, send, type Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { LABEL, share, STATUS, STRATUM, usd, type Label } from "@/lib/lab";

const SMALL = 30;
const PAGE = 20;

function Breakdown({ title, groups, party }: { title: string; groups: Schemas["GroupTally"][]; party?: boolean }) {
  return (
    <section className="panel overflow-x-auto">
      <h3>{title}</h3>
      <table className="table num">
        <thead><tr><th>{party ? "Partito" : "Anno"}</th><th>Sì</th><th>Quota sì</th><th>Incerti</th><th>Post classificati</th></tr></thead>
        <tbody>
          {groups.map((g) => (
            <tr key={g.key}>
              <td>{party ? <Party name={g.key} /> : g.key}{g.annotated < SMALL && <span className="tag ml-2">campione piccolo</span>}</td>
              <td>{fmt.int(g.si)}</td>
              <td>{share(g)}</td>
              <td>{fmt.int(g.incerto)}</td>
              <td>{fmt.int(g.annotated)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function Items({ run }: { run: Schemas["LabRun"] }) {
  const client = useQueryClient();
  const [label, setLabel] = useState<Label | "">("si");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);
  const close = useCallback(() => setSelected(null), []);
  const params = new URLSearchParams({ page: String(page), size: String(PAGE) });
  if (label) params.set("label", label);
  const { data, error } = useQuery({
    // The number of annotations is part of the key so the list follows a running job.
    queryKey: ["lab", "items", run.id, label, page, run.counts.annotated],
    queryFn: ({ signal }) => api<Schemas["LabItems"]>(`/lab/runs/${run.id}/items`, params, signal),
    placeholderData: (previous) => previous,
  });
  const review = useMutation({
    mutationFn: ({ post, value }: { post: string; value: Label | null }) =>
      send<void>("PUT", `/lab/runs/${run.id}/reviews/${post}`, { label: value }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["lab"] }),
  });
  const items = new Map(data?.items.map((item) => [item.post.id, item]));
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE)) : 1;
  const choose = (value: Label | "") => { setLabel(value); setPage(1); };

  return (
    <section className={`stack ${selected ? "xl:pr-[440px]" : ""}`}>
      <h2>Controlla le risposte</h2>
      <p className="meta">Indica cosa risponderesti tu: il tuo controllo non cambia l&apos;esito automatico, lo misura.</p>
      <div className="flex flex-wrap gap-1" role="group" aria-label="Esito">
        {(["si", "incerto", "no"] as const).map((value) => (
          <button key={value} className="btn" aria-pressed={label === value} onClick={() => choose(value)}>{LABEL[value]} ({fmt.int(run.counts[value])})</button>
        ))}
        <button className="btn" aria-pressed={!label} onClick={() => choose("")}>Tutti</button>
      </div>
      {(error || review.error) && <p className="warn" role="alert">{(error ?? review.error)!.message}</p>}
      {data?.total === 0 && <p className="panel">Nessun post con questo esito.</p>}
      {data && (
        <PostList
          items={data.items.map((item) => item.post)}
          selected={selected}
          onSelect={setSelected}
          note={(id) => `${LABEL[items.get(id)!.label]} · ${STRATUM[items.get(id)!.stratum]}`}
          footer={(id) => {
            const item = items.get(id)!;
            return (
              <div className="flex flex-wrap items-center gap-2 px-2 py-1">
                <p className="meta basis-full">
                  {item.quote && <>«{item.quote.replace(/^[«"“]+|[»"”]+$/g, "")}» — </>}
                  {item.reason}
                  {!item.quote_ok && <strong className="text-warning"> Citazione non trovata nel testo.</strong>}
                </p>
                <span className="meta">Secondo me:</span>
                {(["si", "no", "incerto"] as const).map((value) => (
                  <button key={value} className="btn" aria-pressed={item.review === value} disabled={review.isPending}
                    onClick={() => review.mutate({ post: id, value: item.review === value ? null : value })}>
                    {LABEL[value]}
                  </button>
                ))}
              </div>
            );
          }}
        />
      )}
      {pages > 1 && (
        <nav className="flex items-center justify-center gap-3" aria-label="Pagine">
          <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>Precedente</button>
          <span className="meta num">Pagina {fmt.int(page)} di {fmt.int(pages)}</span>
          <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Successiva</button>
        </nav>
      )}
      {selected && <PostPanel id={selected} onClose={close} />}
    </section>
  );
}

export default function Run() {
  const { id } = useParams<{ id: string }>();
  const client = useQueryClient();
  const { data: run, error } = useQuery({
    queryKey: ["lab", "run", id],
    queryFn: ({ signal }) => api<Schemas["LabRun"]>(`/lab/runs/${id}`, undefined, signal),
    refetchInterval: (query) =>
      query.state.data?.status === "running" ? (query.state.data.counts.posts > 5000 ? 5000 : 1500) : false,
    refetchIntervalInBackground: true,
    retry: false,
  });
  const control = useMutation({
    mutationFn: (action: "stop" | "resume") => send<Schemas["LabRun"]>("POST", `/lab/runs/${id}/${action}`, { confirm: true }),
    onSuccess: (data) => client.setQueryData(["lab", "run", id], data),
  });
  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!run) return <p className="meta" role="status">Lettura dell&apos;esecuzione…</p>;
  const { counts, estimate, review } = run;

  return (
    <div className="stack max-w-5xl">
      <Link href={`/lab/${run.definition_id}`} className="meta link">← {run.criterion.name}</Link>
      <h1>{run.criterion.name}</h1>
      <p className="meta">
        {run.kind === "sample" ? "Prova su campione" : "Ambito intero"} · versione {run.version_number} ·{" "}
        {describeSpec({ kind: "overview", filters: run.scope }).join(" · ")} · {run.model} · snapshot {run.snapshot.slice(0, 7)}
      </p>
      <p className="warn">Risultati esplorativi, non validati: l&apos;etichetta è attribuita da un modello sul solo testo del post.</p>

      <div className="panel stack" role="status">
        <p className="num">
          <span className="tag">{STATUS[run.status] ?? run.status}</span> {fmt.int(counts.annotated)} di {fmt.int(counts.posts)} post classificati · spesa {usd(run.cost_usd)}
        </p>
        {counts.annotated < counts.posts && <progress className="w-full" max={counts.posts} value={counts.annotated} aria-label="Avanzamento" />}
        {run.error && <p className="warn">{run.error}</p>}
        {run.status === "running" && <button className="btn self-start" disabled={control.isPending} onClick={() => control.mutate("stop")}>Ferma</button>}
        {(run.status === "paused" || run.status === "partial") && <button className="btn btn-primary self-start" disabled={control.isPending} onClick={() => control.mutate("resume")}>Riprendi</button>}
        {control.error && <p className="warn" role="alert">{control.error.message}</p>}
      </div>

      {counts.annotated > 0 && (
        <div className="panel stack">
          <p className="num">
            <strong>{fmt.int(counts.si)}</strong> sì · <strong>{fmt.int(counts.incerto)}</strong> incerti · <strong>{fmt.int(counts.no)}</strong> no
          </p>
          {estimate && (
            <p>
              Nella parte casuale: {fmt.int(estimate.positive)} sì su {fmt.int(estimate.annotated)}, cioè <strong>{fmt.pct(estimate.share)}</strong>{" "}
              (intervallo al 95%: {fmt.pct(estimate.low)} – {fmt.pct(estimate.high)}). La quota riguarda l&apos;ambito scelto e l&apos;errore del modello non è incluso.
            </p>
          )}
          <p className="meta">
            {review.checked
              ? `Controllati a mano: ${review.checked} (${review.agreed} concordi). Tra i «sì» controllati, ${review.positive_confirmed} su ${review.positive_checked} confermati; tra i «no», ${review.negative_missed} su ${review.negative_checked} erano sì.`
              : "Nessun controllo manuale."}
            {run.unverified_quotes > 0 && ` Citazioni non trovate nel testo: ${run.unverified_quotes}.`}
          </p>
        </div>
      )}

      {run.by_party.length > 0 && <Breakdown title="Per partito" groups={run.by_party} party />}
      {run.by_year.length > 0 && <Breakdown title="Per anno" groups={run.by_year} />}

      {run.kind === "sample" && run.status === "completed" && (
        <section className="panel stack" aria-label="Estensione">
          <h3>Estendi a tutti i post dell&apos;ambito</h3>
          <p className="meta">Serve per le quote per partito e per anno. Controlla prima alcune risposte: se il criterio non convince, modificalo e ripeti la prova.</p>
          <RunLauncher request={{ version_id: run.version_id, kind: "full", filters: apiFilters(specFilters({ filters: run.scope })), sample_size: 200 }} label="Avvia su tutto l'ambito" />
        </section>
      )}

      {counts.annotated > 0 && <Items run={run} />}
    </div>
  );
}
