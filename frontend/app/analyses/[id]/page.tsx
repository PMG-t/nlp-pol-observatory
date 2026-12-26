"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ExternalLink, ShieldCheck, Trash2, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Suspense, useCallback, useState } from "react";

import FrozenResult from "@/components/FrozenResult";
import { Party } from "@/components/PostList";
import PostPanel from "@/components/PostPanel";
import { describeSpec, reopenHref, ROLE, specFilters } from "@/lib/analyses";
import { api, send, type Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";
import { fmt } from "@/lib/format";
import { useUrlState } from "@/lib/url-state";

const SECTIONS: Record<string, string> = {
  membership: "insieme dei post", meta: "metadati", totals: "totali", timeline: "andamento nel tempo", parties: "partiti",
  topics: "temi", sentiment: "tono", top_profiles: "profili", reactions: "reazioni", columns: "criteri", groups: "partiti",
  cells: "valori", baseline: "media complessiva", chart: "struttura del grafico",
};

function Heading({ analysis }: { analysis: Schemas["AnalysisDetail"] }) {
  const client = useQueryClient();
  const [title, setTitle] = useState(analysis.title);
  const [note, setNote] = useState(analysis.note);
  const update = useMutation({
    mutationFn: () => send<Schemas["AnalysisDetail"]>("PATCH", `/analyses/${analysis.id}`, { title, note }),
    onSuccess: (data) => {
      client.setQueryData(["analysis", data.id], data);
      client.invalidateQueries({ queryKey: ["analyses"] });
    },
  });
  const dirty = title !== analysis.title || note !== analysis.note;
  return (
    <form className="stack" onSubmit={(e) => { e.preventDefault(); update.mutate(); }}>
      <input className="w-full border-b border-transparent bg-transparent font-serif text-3xl font-semibold hover:border-line" aria-label="Titolo dell'analisi" required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
      <textarea className="control h-auto! w-full py-2" rows={2} maxLength={4000} placeholder="Domanda di ricerca, ipotesi o note" aria-label="Note" value={note} onChange={(e) => setNote(e.target.value)} />
      {dirty && <button className="btn btn-primary self-start" type="submit" disabled={!title.trim() || update.isPending}>Salva modifiche</button>}
      {update.error && <p className="warn" role="alert">{update.error.message}</p>}
    </form>
  );
}

function VerificationReport({ report, analysis }: { report: Schemas["Verification"]; analysis: Schemas["AnalysisDetail"] }) {
  const ok = report.reproduced && report.stored_result_intact;
  return (
    <div className="stack" role="status">
      <p className={`flex items-center gap-2 font-semibold ${ok ? "text-success" : "text-warning"}`}>
        {ok ? <CheckCircle2 size={16} aria-hidden /> : <TriangleAlert size={16} aria-hidden />}
        {ok ? "Risultato riprodotto identico" : "Il ricalcolo non coincide con il risultato salvato"}
      </p>
      {!report.stored_result_intact && <p className="warn">Il risultato memorizzato non corrisponde alla sua impronta: è stato alterato.</p>}
      {report.differences.length > 0 && (
        <p>Differenze in: {report.differences.map((d) => SECTIONS[d] ?? d).join(", ")}. Post: {fmt.int(analysis.population)} allora, {fmt.int(report.current_population)} ora.</p>
      )}
      {!report.same_snapshot && <p className="meta">Lo snapshot caricato ({report.current_snapshot.slice(0, 7)}) è diverso da quello dell&apos;analisi ({analysis.snapshot_core.slice(0, 7)}).</p>}
      {!report.same_engine_version && <p className="meta">Le regole di calcolo sono cambiate dalla data del salvataggio.</p>}
    </div>
  );
}

function EvidenceItem({ item, check, onPreview, onRemove }: {
  item: Schemas["Evidence"];
  check?: Schemas["EvidenceCheck"];
  onPreview: () => void;
  onRemove: () => void;
}) {
  const [confirming, setConfirming] = useState(false);
  return (
    <li className="panel stack">
      <p className="meta flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="tag text-fg!">{ROLE[item.role as keyof typeof ROLE]}</span>
        <strong className="text-fg">{item.author_name}</strong>
        <Party name={item.party} />
        <span>{fmt.dateTime(item.published_at)}</span>
      </p>
      <blockquote className="prose-serif line-clamp-6 border-l-2 border-line pl-3">{item.quotation || <em>Nessun testo</em>}</blockquote>
      {item.note && <p><span className="meta">Nota: </span>{item.note}</p>}
      {!item.in_population && <p className="warn">Questo post non rientra nel perimetro dell&apos;analisi: non contribuisce ai suoi numeri.</p>}
      {check && (
        <p className={`meta ${check.found && check.text_unchanged ? "text-success!" : "text-warning!"}`}>
          {!check.found ? "Verifica: post non più presente nei dati." : check.text_unchanged ? "Verifica: testo identico a quello citato." : "Verifica: il testo è cambiato rispetto alla citazione."}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button className="btn" onClick={onPreview}>Anteprima</button>
        <a className="btn" href={item.uri} target="_blank" rel="noopener noreferrer"><ExternalLink size={14} aria-hidden /> Originale</a>
        {confirming ? (
          <>
            <button className="btn btn-primary" onClick={onRemove}>Conferma rimozione</button>
            <button className="btn" onClick={() => setConfirming(false)}>Annulla</button>
          </>
        ) : (
          <button className="btn btn-ghost" onClick={() => setConfirming(true)}><Trash2 size={14} aria-hidden /> Rimuovi</button>
        )}
      </div>
    </li>
  );
}

function Analysis() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const client = useQueryClient();
  const { search, setParam } = useUrlState();
  const selected = search.get("post");
  const close = useCallback(() => setParam("post", null), [setParam]);
  const [confirming, setConfirming] = useState(false);

  const { data: analysis, error } = useQuery({
    queryKey: ["analysis", id],
    queryFn: ({ signal }) => api<Schemas["AnalysisDetail"]>(`/analyses/${encodeURIComponent(id)}`, undefined, signal),
    retry: false,
  });
  const verify = useMutation({ mutationFn: () => send<Schemas["Verification"]>("POST", `/analyses/${id}/verify`) });
  const removeEvidence = useMutation({
    mutationFn: (evidenceId: string) => send<Schemas["AnalysisDetail"]>("DELETE", `/analyses/${id}/evidence/${evidenceId}`),
    onSuccess: (data) => {
      client.setQueryData(["analysis", id], data);
      client.invalidateQueries({ queryKey: ["analyses"] });
    },
  });
  const remove = useMutation({
    mutationFn: () => send<void>("DELETE", `/analyses/${id}`),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["analyses"] });
      router.push("/analyses");
    },
  });

  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!analysis) return <p className="meta" role="status">Lettura dell&apos;analisi…</p>;
  const failure = verify.error ?? removeEvidence.error ?? remove.error;

  return (
    <div className={`stack max-w-5xl ${selected ? "2xl:pr-[440px]" : ""}`}>
      <p className="meta"><Link className="link" href="/analyses">Analisi salvate</Link></p>
      <Heading key={analysis.id} analysis={analysis} />
      <section className="panel stack">
        <ul>{describeSpec(analysis.spec).map((line) => <li key={line}>{line}</li>)}</ul>
        <p className="meta">
          Salvata il {new Date(analysis.created_at).toLocaleString("it-IT")} · snapshot <code>{analysis.snapshot_core.slice(0, 12)}</code> · impronta del risultato{" "}
          <code>{analysis.result_hash.slice(0, 12)}</code>
        </p>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-primary" onClick={() => verify.mutate()} disabled={verify.isPending}>
            <ShieldCheck size={14} aria-hidden /> {verify.isPending ? "Verifica in corso…" : "Verifica"}
          </button>
          <Link className="btn" href={reopenHref(analysis.spec)}>Riapri nella vista interattiva</Link>
          {confirming ? (
            <>
              <button className="btn btn-primary" onClick={() => remove.mutate()}>Conferma: elimina analisi ed evidenze</button>
              <button className="btn" onClick={() => setConfirming(false)}>Annulla</button>
            </>
          ) : (
            <button className="btn btn-ghost" onClick={() => setConfirming(true)}><Trash2 size={14} aria-hidden /> Elimina</button>
          )}
        </div>
        {verify.data && <VerificationReport report={verify.data} analysis={analysis} />}
        {failure && <p className="warn" role="alert">{failure.message}</p>}
      </section>

      <section className="stack">
        <h2>Evidenze citate ({analysis.evidence.length})</h2>
        {analysis.evidence.length === 0 && (
          <p className="panel">
            Nessuna evidenza. {analysis.spec.kind === "query" ? (<>Riapri il perimetro in{" "}<Link className="link" href={reopenHref(analysis.spec)}>Analizza</Link>, seleziona un elemento e apri un post</>) : (<>Apri un post in{" "}<Link className="link" href={`/explore?${filterParams(specFilters(analysis.spec))}`}>Esplora</Link></>)} e scegli
            «Cita come evidenza». Cerca anche i casi che contraddicono la tua ipotesi.
          </p>
        )}
        <ul className="stack">
          {analysis.evidence.map((item) => (
            <EvidenceItem
              key={item.id}
              item={item}
              check={verify.data?.evidence.find((c) => c.evidence_id === item.id)}
              onPreview={() => setParam("post", item.post_id)}
              onRemove={() => removeEvidence.mutate(item.id)}
            />
          ))}
        </ul>
      </section>

      <section className="stack">
        <h2>Risultato congelato al salvataggio</h2>
        <FrozenResult kind={analysis.kind} result={analysis.result} />
      </section>
      {selected && <PostPanel id={selected} onClose={close} />}
    </div>
  );
}

export default function Page() {
  return <Suspense><Analysis /></Suspense>;
}
