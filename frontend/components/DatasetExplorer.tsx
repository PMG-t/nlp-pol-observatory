"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { useCorpusStatus, useData } from "@/app/providers";
import { api, type Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";

const ROLE: Record<string, string> = { core: "Dataset principale", embeddings: "Dataset degli embedding (spazio MiniLM legacy, 384 dimensioni)" };

function SampleView({ table }: { table: string }) {
  const { data, error } = useData<Schemas["Sample"]>(`/corpus/dataset/${table}/sample`);
  if (error) return <p className="warn">{error.message}</p>;
  if (!data) return <p className="meta" role="status">Lettura del campione dalla sorgente…</p>;
  return (
    <div className="max-h-80 overflow-auto">
      <p className="meta mb-1">Prime righe del primo file: illustrano lo schema, non sono un campione statistico.</p>
      <table className="table">
        <thead><tr>{data.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>
          {data.rows.map((row, i) => (
            <tr key={i}>{row.map((value, j) => <td key={j} className="max-w-xs truncate" title={String(value ?? "")}>{value == null ? <em>null</em> : Array.isArray(value) ? value.join(", ") : String(value)}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TableRow({ table }: { table: Schemas["Table"] }) {
  const [sample, setSample] = useState(false);
  const loaded = (column: string) => table.loaded_columns.some((c) => (c.endsWith("*") ? column.startsWith(c.slice(0, -1)) : c === column));
  return (
    <details className="border-b border-line py-2">
      <summary className="grid cursor-pointer grid-cols-2 gap-2 sm:grid-cols-[1fr_auto_auto_auto]">
        <code>{table.name}</code>
        <span className="num meta">{fmt.int(table.rows)} righe</span>
        <span className="num meta">{table.files} file · {fmt.mb(table.bytes)}</span>
        <span className="tag justify-self-start">{table.access}</span>
      </summary>
      <div className="stack mt-2">
        <p className="flex flex-wrap gap-1">
          {table.columns.map((c) => (
            <span key={c.name} className={`tag ${loaded(c.name) ? "bg-selection text-fg!" : ""}`}>
              {c.name} <span className="opacity-70">{c.type}</span>
            </span>
          ))}
        </p>
        {table.sample_available ? (
          <div>
            <button className="btn" onClick={() => setSample(!sample)}>{sample ? "Nascondi righe" : "Mostra righe"}</button>
            {sample && <SampleView table={table.name} />}
          </div>
        ) : (
          <p className="meta">Anteprima righe non disponibile (dati di terzi o vettori di grandi dimensioni).</p>
        )}
      </div>
    </details>
  );
}

export default function DatasetExplorer() {
  const { data, error } = useQuery({
    queryKey: ["dataset"],
    queryFn: ({ signal }) => api<Schemas["DatasetDescription"]>("/corpus/dataset", undefined, signal),
    staleTime: Infinity,
  });
  const { data: status } = useCorpusStatus();

  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!data) return <p className="meta" role="status">Lettura dei metadati Parquet di entrambi i repository (circa 20 secondi al primo accesso)…</p>;
  const transferred = status?.stages.reduce((sum, s) => sum + (s.bytes_transferred ?? 0), 0);
  return (
    <div className="stack">
      <p className="lede">
        Struttura fisica letta da manifest e footer Parquet. I colori pieni indicano le colonne lette in memoria per questa
        sessione; tutto il resto resta su Hugging Face.
      </p>
      {status && <p className="meta">Trasferiti in questa sessione per le proiezioni: {fmt.mb(transferred)}.</p>}
      {data.repositories.map((repo) => (
        <section key={repo.role} className="panel">
          <h3>{ROLE[repo.role]}</h3>
          <p className="meta">
            <a className="link" href={`https://huggingface.co/datasets/${repo.repo}/tree/${repo.revision}`} target="_blank" rel="noopener noreferrer">{repo.repo}</a>{" "}
            @ <code>{repo.revision.slice(0, 12)}</code> · {fmt.mb(repo.tables.reduce((s, t) => s + t.bytes, 0))}
          </p>
          <div className="mt-2">{repo.tables.map((t) => <TableRow key={t.name} table={t} />)}</div>
        </section>
      ))}
    </div>
  );
}
