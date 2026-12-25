"use client";

import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useCallback, useMemo, useState, type ReactNode } from "react";

import { stageReady, useCorpusStatus, usePreferences } from "@/app/providers";
import { draw, selectionLabel, tableRows, type Selected, type Spec } from "@/lib/analysis";
import { api, send, type Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import Chart from "./Chart";
import ChartFrame from "./ChartFrame";
import PostList from "./PostList";
import PostPanel from "./PostPanel";

const PAGE = 10;

/** The posts counted by the selected bar, point or cell. */
function PointPosts({ spec, selection, title, onClose }: { spec: Spec; selection: Selected; title: string; onClose: () => void }) {
  const [page, setPage] = useState(1);
  const [post, setPost] = useState<string | null>(null);
  const close = useCallback(() => setPost(null), []);
  const { data, error } = useQuery({
    queryKey: ["query-posts", spec, selection, page],
    queryFn: () => send<Schemas["PointPosts"]>("POST", "/query/posts", { spec, selection, page, size: PAGE }),
  });
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE)) : 1;
  return (
    <div className="stack border-t border-line pt-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3>{title}{data && ` — ${fmt.int(data.total)} post${spec.metric === "label_share" ? " classificati «sì»" : ""}`}</h3>
        <button className="btn btn-ghost" onClick={onClose}><X size={14} aria-hidden /> Chiudi</button>
      </div>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {data && <PostList items={data.items} selected={post} onSelect={setPost} />}
      {pages > 1 && (
        <nav className="flex items-center justify-center gap-3" aria-label="Pagine">
          <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>Precedente</button>
          <span className="meta num">Pagina {fmt.int(page)} di {fmt.int(pages)}</span>
          <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Successiva</button>
        </nav>
      )}
      {post && <PostPanel id={post} onClose={close} />}
    </div>
  );
}

type Props = {
  spec: Spec;
  /** A saved result: drawn as stored, without recalculation or drill-down. */
  frozen?: Schemas["AnalysisResult"];
  controls?: (result: Schemas["AnalysisResult"]) => ReactNode;
};

export default function AnalysisChart({ spec, frozen, controls }: Props) {
  const { data: status } = useCorpusStatus();
  const { theme } = usePreferences();
  // A selection belongs to the analysis it was made on: changing the analysis discards it.
  const specKey = JSON.stringify(spec);
  const [selected, setSelected] = useState<{ key: string; points: Selected } | null>(null);
  const selection = selected?.key === specKey ? selected.points : null;
  const setSelection = (points: Selected | null) => setSelected(points && { key: specKey, points });
  const query = useQuery({
    queryKey: ["query", spec],
    queryFn: () => send<Schemas["AnalysisResult"]>("POST", "/query", spec),
    enabled: !frozen && stageReady(status, "posts"),
    retry: false,
  });
  const result = frozen ?? query.data;
  const drawing = useMemo(() => (result ? draw(result, theme) : null), [result, theme]);
  const table = useMemo(() => (result ? tableRows(result) : null), [result]);

  if (query.error) return <p className="warn" role="alert">{query.error.message}</p>;
  if (!result || !drawing || !table) return <p className="meta" role="status">Calcolo in corso…</p>;

  const [first, ...others] = result.meta.warnings;
  return (
    <div className="stack min-w-0">
      <ChartFrame
        title={result.title}
        context={`${fmt.int(result.meta.population)} post`}
        method={`Misura: ${result.chart.y.title}. Denominatore: ${result.denominator}. Calcolata dal server sui dati; il browser disegna soltanto.`}
        meta={result.meta}
        warning={first && [first, ...others].join(" ")}
        controls={controls?.(result)}
        table={{
          columns: table.headers,
          rows: table.rows.map((row) => [
            frozen ? row.cells[0] : <button className="link" onClick={() => setSelection(row.selection)}>{row.cells[0]}</button>,
            ...row.cells.slice(1),
          ]),
        }}
      >
        {result.chart.x.values.length === 0 ? (
          <p className="meta">Nessun dato per questa richiesta.</p>
        ) : (
          <div className="overflow-x-auto">
            <div style={{ minWidth: drawing.minWidth }}>
              <Chart height={drawing.height} label={result.title} build={drawing.build} onSelect={frozen ? undefined : (e) => setSelection(drawing.point(e))} />
            </div>
          </div>
        )}
        {!frozen && result.chart.x.values.length > 0 && <p className="meta">Seleziona una barra, un punto o una cella per leggere i post.</p>}
      </ChartFrame>
      {selection && !frozen && (
        <PointPosts key={JSON.stringify([spec, selection])} spec={spec} selection={selection} title={selectionLabel(result, selection)} onClose={() => setSelection(null)} />
      )}
    </div>
  );
}
