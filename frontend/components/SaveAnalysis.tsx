"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BookmarkPlus } from "lucide-react";
import Link from "next/link";
import { useRef, useState } from "react";

import { stageReady, useCorpusStatus } from "@/app/providers";
import { apiFilters } from "@/lib/analyses";
import { send, type Schemas } from "@/lib/client";
import type { Filters } from "@/lib/filters";

type Props = {
  kind: "overview" | "compare" | "query";
  filters: Filters;
  measure?: "topics" | "terms";
  terms?: string[];
  query?: Schemas["AnalysisSpec"];
  suggestedTitle: string;
};

/** Saves the current specification; the server recomputes and stores the result. */
export default function SaveAnalysis({ kind, filters, measure = "topics", terms = [], query, suggestedTitle }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { data: status } = useCorpusStatus();
  const blocked = kind === "overview" && !stageReady(status, "comments");
  const [title, setTitle] = useState("");
  const [note, setNote] = useState("");
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: () =>
      send<Schemas["AnalysisDetail"]>("POST", "/analyses", {
        title, note, kind, measure, terms: measure === "terms" ? terms : [], filters: apiFilters(filters), query,
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["analyses"] }),
  });

  return (
    <>
      <button
        className="btn"
        disabled={blocked}
        title={blocked ? "Per salvare una panoramica attendi il caricamento delle reazioni aggregate." : undefined}
        onClick={() => {
          save.reset();
          setTitle(suggestedTitle.slice(0, 200));
          setNote("");
          dialog.current?.showModal();
        }}
      >
        <BookmarkPlus size={14} aria-hidden /> Salva analisi
      </button>
      <dialog ref={dialog} className="m-auto w-[min(480px,92vw)] rounded-md border border-line bg-raised p-4 text-fg backdrop:bg-black/40">
        {save.data ? (
          <div className="stack">
            <p role="status">Analisi salvata: {save.data.population.toLocaleString("it-IT")} post, snapshot {save.data.snapshot_core.slice(0, 7)}.</p>
            <div className="flex gap-2">
              <Link className="btn btn-primary" href={`/analyses/${save.data.id}`}>Apri</Link>
              <button className="btn" onClick={() => dialog.current?.close()}>Continua a esplorare</button>
            </div>
          </div>
        ) : (
          <form className="stack" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
            <h2>Salva analisi</h2>
            <p className="meta">Vengono registrati filtri, snapshot e risultato calcolato dal server. Potrai citare i post come evidenze.</p>
            <label className="stack">
              <span className="meta">Titolo</span>
              <input className="control" required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} autoFocus />
            </label>
            <label className="stack">
              <span className="meta">Domanda o nota (facoltativa)</span>
              <textarea className="control h-auto! py-2" rows={3} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />
            </label>
            {save.error && <p className="warn" role="alert">{save.error.message}</p>}
            <div className="flex gap-2">
              <button className="btn btn-primary" type="submit" disabled={save.isPending || !title.trim()}>{save.isPending ? "Salvataggio…" : "Salva"}</button>
              <button className="btn" type="button" onClick={() => dialog.current?.close()}>Annulla</button>
            </div>
          </form>
        )}
      </dialog>
    </>
  );
}
