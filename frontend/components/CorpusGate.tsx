"use client";

import { AlertTriangle, RotateCw } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { stageReady, useCorpusStatus } from "@/app/providers";
import { api } from "@/lib/client";
import { fmt } from "@/lib/format";

const STATE_LABEL: Record<string, string> = { pending: "in attesa", loading: "lettura in corso", ready: "pronto", error: "errore" };

/** Shows real loading progress from the source before rendering data views. */
export default function CorpusGate({ children }: { children: ReactNode }) {
  const { data: status, error, isPending, refetch } = useCorpusStatus();
  const client = useQueryClient();

  const retry = async () => {
    await api("/corpus/reload", undefined, undefined, "POST");
    client.resetQueries();
  };

  if (error) {
    return (
      <div className="panel stack max-w-2xl" role="alert">
        <h2 className="flex items-center gap-2"><AlertTriangle size={18} aria-hidden /> Server non raggiungibile</h2>
        <p>Avvia il backend FastAPI (vedi README) e riprova.</p>
        <p className="meta">{error.message}</p>
        <div><button className="btn" onClick={() => refetch()}><RotateCw size={14} aria-hidden /> Riprova</button></div>
      </div>
    );
  }
  if (status && stageReady(status, "posts")) {
    return (
      <>
        {status.state === "error" && (
          <p className="warn mb-3" role="alert">
            Reazioni del pubblico non disponibili: {status.error}{" "}
            <button className="link" onClick={retry}>Riprova</button>
          </p>
        )}
        {children}
      </>
    );
  }
  return (
    <div className="panel stack max-w-2xl" role="status" aria-live="polite">
      <h2>{status?.state === "error" ? "Lettura della sorgente non riuscita" : "Lettura del corpus da Hugging Face"}</h2>
      <p className="meta">
        Vengono lette solo le colonne necessarie, dalle revisioni fissate, e conservate in memoria per la sessione.
      </p>
      {isPending && <p>Connessione al server…</p>}
      <ul className="stack">
        {status?.stages.map((stage) => (
          <li key={stage.id} className="flex justify-between gap-4 border-b border-line pb-1">
            <span>{stage.label}</span>
            <span className="meta num">
              {stage.state === "ready" ? `${fmt.int(stage.rows)} record · ${fmt.mb(stage.bytes_transferred)}` : STATE_LABEL[stage.state]}
            </span>
          </li>
        ))}
      </ul>
      {status?.error && (
        <>
          <p className="text-error">{status.error}</p>
          <div><button className="btn btn-primary" onClick={retry}><RotateCw size={14} aria-hidden /> Riprova</button></div>
        </>
      )}
    </div>
  );
}
