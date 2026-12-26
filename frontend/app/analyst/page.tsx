"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import AnalysisChart from "@/components/AnalysisChart";
import ReadingView from "@/components/ReadingView";
import SaveAnalysis from "@/components/SaveAnalysis";
import { reopenHref, specFilters } from "@/lib/analyses";
import { api, send, type Schemas } from "@/lib/client";
import { usd } from "@/lib/lab";

const STORE = "obs.analyst";
const EXAMPLES = [
  "Chi parla di più di sanità?",
  "Come parlano di immigrazione i partiti nel 2025? Ci sono toni discriminatori?",
  "Come sono cambiati nel 2025 i post di Fratelli d'Italia e Partito Democratico?",
  "Che parole usano Lega e Partito Democratico sul lavoro?",
];

function Turn({ answer }: { answer: Schemas["Answer"] }) {
  const spec = answer.spec;
  return (
    <article className="stack border-t border-line pt-4">
      <h2>{answer.question}</h2>
      {spec && (
        <p className="meta">
          <strong>Ho letto così:</strong> {answer.interpretation}
        </p>
      )}
      {answer.caveat && <p className="warn">{answer.caveat}</p>}
      {answer.message && <p className="panel">{answer.message}</p>}
      {answer.comment && (
        <div className="panel">
          <p className="meta">
            {answer.reading ? "Sintesi scritta dall'AI: controllala sulle citazioni" : "Commento scritto dall'AI: controllalo sul grafico"}
          </p>
          <p className="prose-serif">{answer.comment}</p>
        </div>
      )}
      {answer.comment_missing && <p className="meta">{answer.comment_missing}</p>}
      {answer.reading && <ReadingView reading={answer.reading} byParty={spec?.group_by !== "profile"} q={spec?.filters?.q ?? undefined} />}
      {spec && (
        <>
          {!answer.reading && (
            <AnalysisChart
              spec={spec}
              controls={(result) => (
                <SaveAnalysis kind="query" filters={specFilters({ filters: spec.filters ?? {} })} query={spec} suggestedTitle={result.title} />
              )}
            />
          )}
          <Link className="link self-start text-sm" href={reopenHref({ kind: "query", query: spec, filters: spec.filters ?? {} })}>
            {answer.reading ? "Quanti post per gruppo, in Analizza →" : "Modifica in Analizza →"}
          </Link>
        </>
      )}
      <p className="meta">Costo di questa risposta: {usd(answer.cost_usd)}</p>
    </article>
  );
}

export default function Analyst() {
  const [turns, setTurns] = useState<Schemas["Answer"][] | null>(null);
  const [question, setQuestion] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const { data: status } = useQuery({
    queryKey: ["analyst-status", turns?.length ?? 0],
    queryFn: ({ signal }) => api<Schemas["AnalystStatus"]>("/analyst/status", undefined, signal),
    retry: false,
  });
  const ask = useMutation({
    mutationFn: (text: string) =>
      send<Schemas["Answer"]>("POST", "/analyst/ask", {
        question: text,
        previous: turns?.findLast((turn) => turn.spec)?.spec ?? null,
        history: turns?.slice(-4).map((turn) => turn.question) ?? [],
      }),
    onSuccess: (answer) => {
      setTurns((current) => [...(current ?? []), answer]);
      setQuestion("");
      setTimeout(() => end.current?.scrollIntoView({ behavior: "smooth", block: "end" }), 100);
    },
  });

  // Paid answers survive navigation and reload within this tab.
  useEffect(() => {
    try {
      setTurns(JSON.parse(sessionStorage.getItem(STORE) ?? "[]"));
    } catch {
      setTurns([]);
    }
  }, []);
  useEffect(() => {
    if (turns) sessionStorage.setItem(STORE, JSON.stringify(turns));
  }, [turns]);

  const submit = (text: string) => {
    if (turns && text.trim().length >= 3 && !ask.isPending) ask.mutate(text.trim());
  };
  const unavailable = status && (!status.key_configured || status.budget_usd <= status.spent_usd);

  return (
    <div className="stack max-w-5xl">
      <h1>Chiedi</h1>
      <p className="lede">
        Fai una domanda sui post. Per le quantità il server calcola i numeri; per capire come se ne parla l&apos;AI legge un campione di post e tu controlli le citazioni.
      </p>
      {turns?.length === 0 && (
        <div className="flex flex-wrap gap-2" aria-label="Domande di esempio">
          {EXAMPLES.map((example) => (
            <button key={example} className="btn h-auto! py-1 text-left whitespace-normal!" disabled={ask.isPending} onClick={() => submit(example)}>{example}</button>
          ))}
        </div>
      )}
      {turns?.map((answer, i) => <Turn key={i} answer={answer} />)}
      <form className="stack border-t border-line pt-4" onSubmit={(e) => { e.preventDefault(); submit(question); }}>
        <div className="flex gap-2">
          <input className="control min-w-0 flex-1" value={question} maxLength={500} onChange={(e) => setQuestion(e.target.value)}
            placeholder={turns?.length ? "Continua: per esempio «e nel 2024?»" : "Scrivi la tua domanda"} aria-label="Domanda" />
          <button className="btn btn-primary" type="submit" disabled={ask.isPending || question.trim().length < 3 || !!unavailable}>
            {ask.isPending ? "Analizzo…" : "Chiedi"}
          </button>
        </div>
        {ask.isPending && <p className="meta" role="status">Se devo leggere i post può volerci un minuto.</p>}
        {ask.error && <p className="warn" role="alert">{ask.error.message}</p>}
        {unavailable && <p className="warn">{status.key_configured ? "Tetto di spesa raggiunto (OBS_ANALYST_BUDGET_USD in .env)." : "Chiave OpenAI non configurata."}</p>}
        <p className="meta">
          {status && `Spesi ${usd(status.spent_usd)} di ${usd(status.budget_usd)} · ${status.model}. `}
          La domanda e i risultati vengono inviati a OpenAI; per capire come se ne parla anche i testi dei post letti (mai i commenti).
          {!!turns?.length && <> <button type="button" className="link" onClick={() => setTurns([])}>Nuova conversazione</button></>}
        </p>
      </form>
      <div ref={end} />
    </div>
  );
}
