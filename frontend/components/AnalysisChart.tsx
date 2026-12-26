"use client";

import { useState, type ReactNode } from "react";
import type { Spec } from "@/lib/analysis";
import type { Schemas } from "@/lib/client";
import type { VisualEvent } from "@/lib/visual-selection";
import VisualChart from "./VisualChart";
import VisualDetails from "./VisualDetails";

type Props = {
  spec: Spec;
  frozen?: Schemas["AnalysisResult"];
  controls?: (result: Schemas["AnalysisResult"]) => ReactNode;
};

export default function AnalysisChart({ spec, frozen, controls }: Props) {
  const [state, setState] = useState<{ key: string; event: VisualEvent } | null>(null);
  const key = JSON.stringify(spec);
  const active = state?.key === key ? state.event : null;
  return <div className="stack min-w-0">
    <VisualChart spec={spec} frozen={frozen} controls={controls} onPoint={event => setState({ key, event })} />
    {!frozen && active && <VisualDetails key={JSON.stringify(active)} root={spec} initial={active} onClose={() => setState(null)} />}
  </div>;
}
