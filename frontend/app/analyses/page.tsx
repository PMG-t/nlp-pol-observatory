"use client";

import Link from "next/link";

import { describeSpec, useAnalyses } from "@/lib/analyses";
import { fmt } from "@/lib/format";

export default function Analyses() {
  const { data, error } = useAnalyses();
  return (
    <div className="stack max-w-4xl">
      <h1>Analisi salvate</h1>
      <p className="lede">
        Ogni analisi conserva i filtri, lo snapshot, il risultato calcolato e i post che hai citato. Riaprila per verificare
        che si possa riprodurre.
      </p>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {!data && !error && <p className="meta" role="status">Lettura del registro…</p>}
      {data?.length === 0 && (
        <p className="panel">
          Nessuna analisi salvata. Usa «Salva analisi» nella <Link className="link" href="/">Panoramica</Link>, in{" "}
          <Link className="link" href="/explore">Esplora</Link> o in <Link className="link" href="/compare">Confronta</Link>.
        </p>
      )}
      <ul className="stack">
        {data?.map((a) => (
          <li key={a.id}>
            <Link href={`/analyses/${a.id}`} className="panel block no-underline hover:border-accent">
              <h3>{a.title}</h3>
              <p className="meta">{describeSpec(a.spec).join(" · ")}</p>
              <p className="meta num">
                {fmt.int(a.population)} post · {fmt.int(a.evidence_count)} {a.evidence_count === 1 ? "evidenza" : "evidenze"} · salvata il{" "}
                {new Date(a.created_at).toLocaleDateString("it-IT")} · snapshot {a.snapshot_core.slice(0, 7)}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
