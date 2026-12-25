"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { ROLE, useAnalyses } from "@/lib/analyses";
import { send, type Schemas } from "@/lib/client";

export default function CiteEvidence({ postId }: { postId: string }) {
  const [open, setOpen] = useState(false);
  const [analysisId, setAnalysisId] = useState("");
  const [role, setRole] = useState<keyof typeof ROLE>("supports");
  const [note, setNote] = useState("");
  const { data: analyses, error } = useAnalyses(open);
  const client = useQueryClient();
  const chosen = analysisId || analyses?.[0]?.id || "";
  const cite = useMutation({
    mutationFn: () => send<Schemas["AnalysisDetail"]>("POST", `/analyses/${chosen}/evidence`, { post_id: postId, role, note }),
    onSuccess: (analysis) => {
      client.setQueryData(["analysis", analysis.id], analysis);
      client.invalidateQueries({ queryKey: ["analyses"] });
    },
  });

  if (!open) {
    return <button className="btn self-start" onClick={() => setOpen(true)}>Cita come evidenza</button>;
  }
  return (
    <form className="panel stack" onSubmit={(e) => { e.preventDefault(); cite.mutate(); }}>
      <h3>Cita come evidenza</h3>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {analyses?.length === 0 && <p className="meta">Nessuna analisi salvata: usa «Salva analisi» in Esplora, Panoramica o Confronta.</p>}
      {!!analyses?.length && (
        <>
          <label className="stack">
            <span className="meta">Analisi</span>
            <select className="control" value={chosen} onChange={(e) => { setAnalysisId(e.target.value); cite.reset(); }}>
              {analyses.map((a) => <option key={a.id} value={a.id}>{a.title}</option>)}
            </select>
          </label>
          <label className="stack">
            <span className="meta">Ruolo rispetto all&apos;ipotesi</span>
            <select className="control" value={role} onChange={(e) => setRole(e.target.value as keyof typeof ROLE)}>
              {Object.entries(ROLE).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </label>
          <label className="stack">
            <span className="meta">Nota (facoltativa)</span>
            <textarea className="control h-auto! py-2" rows={2} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
          {cite.error && <p className="warn" role="alert">{cite.error.message}</p>}
          {cite.isSuccess && <p role="status" className="text-success">Aggiunto. <Link className="link" href={`/analyses/${cite.data.id}`}>Apri l&apos;analisi</Link></p>}
          <button className="btn btn-primary self-start" type="submit" disabled={cite.isPending}>Aggiungi</button>
        </>
      )}
    </form>
  );
}
