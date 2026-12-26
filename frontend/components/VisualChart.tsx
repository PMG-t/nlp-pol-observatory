"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState, type ReactNode } from "react";
import { stageReady, useCorpusStatus, usePreferences } from "@/app/providers";
import { draw, selectionLabel, tableRows, visualStyles, type Selected, type Spec } from "@/lib/analysis";
import { api, type Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import type { VisualEvent, VisualStyle } from "@/lib/visual-selection";
import Chart from "./Chart";
import ChartFrame from "./ChartFrame";

const STYLES: Record<VisualStyle, string> = { auto: "Automatico", bar: "Barre", line: "Linea", area: "Area", donut: "Anello", grouped: "Barre raggruppate" };

type Props = {
  spec: Spec;
  frozen?: Schemas["AnalysisResult"];
  controls?: (result: Schemas["AnalysisResult"]) => ReactNode;
  onPoint?: (event: VisualEvent) => void;
  inLinkedGroup?: boolean;
};

/** A renderer-independent AnalysisSpec becomes a chart; only user clicks emit semantic events. */
export default function VisualChart({ spec, frozen, controls, onPoint, inLinkedGroup = false }: Props) {
  const { data: status } = useCorpusStatus();
  const { theme } = usePreferences();
  const [style, setStyle] = useState<VisualStyle>("auto");
  const query = useQuery({
    queryKey: ["query", spec],
    queryFn: ({ signal }) => api<Schemas["AnalysisResult"]>("/query", undefined, signal, "POST", spec),
    enabled: !frozen && stageReady(status, "posts"),
    staleTime: Infinity,
    retry: false,
  });
  const result = frozen ?? query.data;
  const styles: VisualStyle[] = result ? visualStyles(result) : ["auto"];
  const usableStyle = styles.includes(style) ? style : "auto";
  const drawing = useMemo(() => (result ? draw(result, theme, usableStyle) : null), [result, theme, usableStyle]);
  const table = useMemo(() => (result ? tableRows(result) : null), [result]);
  if (query.error) return <p className="panel warn" role="alert">{query.error.message}</p>;
  if (!result || !drawing || !table) return <div className="panel meta" role="status">Calcolo in corso…</div>;

  const emit = (selection: Selected | null) => {
    if (!frozen && onPoint && selection?.length) onPoint({ source: result.title, spec, selection, label: selectionLabel(result, selection) });
  };
  const interactive = !frozen && !!onPoint;
  const warnings = result.meta.warnings.filter(w => !w.startsWith("Perimetro ristretto dalle selezioni grafiche") && !(inLinkedGroup && !["month", "year"].includes(result.chart.x.dimension) && w.includes("andamento negli anni")));
  return (
    <ChartFrame
      title={result.title}
      context={`${fmt.int(result.meta.population)} post · ${result.denominator}`}
      method={`Misura: ${result.chart.y.title}. Denominatore: ${result.denominator}. Calcolata dal server. ${result.spec.within?.length ? "Selezioni AND: " + result.spec.within.map(s => `${s.dimension}=${s.key}`).join(" · ") : ""} ${result.meta.warnings.join(" ")}`}
      meta={result.meta}
      warning={warnings.length ? warnings.join(" ") : undefined}
      controls={<>{controls?.(result)}{styles.length > 1 && <select className="control" aria-label={`Tipo di grafico: ${result.title}`} value={usableStyle} onChange={e => setStyle(e.target.value as VisualStyle)}>{styles.map(s => <option key={s} value={s}>{STYLES[s]}</option>)}</select>}</>}
      table={{ columns: table.headers, rows: table.rows.map(row => [interactive ? <button className="link" onClick={() => emit(row.selection)}>{row.cells[0]}</button> : row.cells[0], ...row.cells.slice(1)]) }}
    >
      {result.chart.x.values.length === 0 ? <p className="meta">Nessun dato per questa richiesta.</p> : (
        <div className="overflow-x-auto"><div style={{ minWidth: drawing.minWidth }}>
          <Chart height={drawing.height} label={result.title} build={drawing.build} onSelect={interactive ? event => emit(drawing.point(event)) : undefined} />
        </div></div>
      )}
      {interactive && result.chart.x.values.length > 0 && <p className="meta">Seleziona un elemento per approfondire.</p>}
    </ChartFrame>
  );
}
