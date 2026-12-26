"use client";

import { useState } from "react";
import type { Spec } from "@/lib/analysis";
import type { VisualEvent, VisualPoint } from "@/lib/visual-selection";
import VisualChart from "./VisualChart";
import VisualDetails from "./VisualDetails";

export type BoardChart = { dimension: Spec["group_by"]; metric?: "posts" | "comments"; split?: Spec["split_by"] };

/** A reusable group of charts sharing a base query. A click opens a linked, recursively explorable scope. */
export default function VisualBoard({ root, charts, onApply, onPoint, title = "Distribuzioni" }: {
  root: Spec; charts: BoardChart[]; onApply?: (points: VisualPoint[]) => boolean; onPoint?: (event: VisualEvent) => void; title?: string;
}) {
  const [active, setActive] = useState<{ key: string; event: VisualEvent } | null>(null);
  const key = JSON.stringify(root);
  const picked = active?.key === key ? active.event : null;
  return <section className="stack" aria-label={title}>
    <h2>{title}</h2>
    <div className="grid gap-3 xl:grid-cols-2">
      {charts.map(({ dimension, metric, split }, i) => <VisualChart key={i} spec={{ ...root, group_by: dimension, metric: metric ?? "posts", split_by: split ?? null }} onPoint={event=>onPoint ? onPoint(event) : setActive({ key, event })} />)}
    </div>
    {picked && <VisualDetails key={JSON.stringify(picked)} root={picked.spec} initial={picked} onApply={onApply ? points => { const success=onApply(points); if (success) setActive(null); return success; } : undefined} onClose={()=>setActive(null)} />}
  </section>;
}
