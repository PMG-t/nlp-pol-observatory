"use client";

import { Info, Table2 } from "lucide-react";
import { useState, type ReactNode } from "react";

import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";

type Props = {
  title: string;
  context?: ReactNode;
  method: string;
  meta?: Schemas["Meta"];
  table: { columns: string[]; rows: (string | number)[][] };
  controls?: ReactNode;
  warning?: string;
  children: ReactNode;
};

/** Every chart carries its context, method and underlying numbers. */
export default function ChartFrame({ title, context, method, meta, table, controls, warning, children }: Props) {
  const [view, setView] = useState<"chart" | "table">("chart");
  const [showMethod, setShowMethod] = useState(false);
  return (
    <section className="panel stack min-w-0" aria-label={title}>
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3>{title}</h3>
          {context && <p className="meta">{context}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-1">
          {controls}
          <button className="btn btn-ghost" aria-pressed={view === "table"} onClick={() => setView(view === "table" ? "chart" : "table")}>
            <Table2 size={14} aria-hidden /> Dati
          </button>
          <button className="btn btn-ghost" aria-pressed={showMethod} aria-expanded={showMethod} onClick={() => setShowMethod(!showMethod)}>
            <Info size={14} aria-hidden /> Metodo
          </button>
        </div>
      </header>
      {warning && <p className="warn">{warning}</p>}
      {view === "chart" ? (
        children
      ) : (
        <div className="max-h-96 overflow-auto">
          <table className="table num">
            <thead>
              <tr>{table.columns.map((c) => <th key={c}>{c}</th>)}</tr>
            </thead>
            <tbody>
              {table.rows.map((row, i) => (
                <tr key={i}>{row.map((cell, j) => <td key={j}>{typeof cell === "number" ? fmt.int(cell) : cell}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {showMethod && (
        <div className="meta stack border-t border-line pt-2">
          <p>{method}</p>
          {meta && (
            <p>
              Unità: {meta.unit}. Popolazione: {fmt.int(meta.population)} su {fmt.int(meta.corpus_population)} post.
              Snapshot: <code>{meta.snapshot.slice(0, 12)}</code>.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
