/* Renderer-neutral selection. Each key is the server category key, not its visual index or label. */
import type { Spec, Selected } from "./analysis";
import { apiFilters } from "./analyses";
import { monthBounds } from "./format";
import type { Filters } from "./filters";

export type VisualPoint = { selection: Selected; label: string };
export type VisualEvent = VisualPoint & { source: string; spec: Spec };
export type VisualStyle = "auto" | "bar" | "line" | "area" | "donut" | "grouped";

export const corpusSpec = (filters: Filters, group_by: Spec["group_by"] = "party"): Spec => ({
  metric: "posts", matched_only: false, group_by, filters: apiFilters(filters),
});

export function scopedSpec(root: Spec, selections: Selected, group_by: Spec["group_by"], metric: "posts" | "comments" = "posts"): Spec {
  const within = [...(root.within ?? []), ...selections];
  const unique = within.filter((item, index) => within.findIndex((other) => other.dimension === item.dimension && other.key === item.key) === index);
  return { ...root, metric, group_by, split_by: null, within: unique, matched_only: !!root.run_id };
}

/* Project the exact AND constraints onto conventional URL filters only when representable.
   A topic OR filter plus a new different topic is not representable: keep it in the linked scope. */
export function pageFilter(base: Filters, selection: Selected): Filters | null {
  const next = { ...base };
  for (const { dimension, key } of selection) {
    if (dimension === "party" || dimension === "profile" || dimension === "topic") {
      const previous = next[dimension];
      if (previous.length && !previous.includes(key)) return null;
      next[dimension] = [key];
    } else if (dimension === "month" || dimension === "year") {
      const bounds = dimension === "month" ? monthBounds(key) : { date_from: `${key}-01-01`, date_to: `${key}-12-31` };
      if (!next.date_from || bounds.date_from > next.date_from) next.date_from = bounds.date_from;
      if (!next.date_to || bounds.date_to < next.date_to) next.date_to = bounds.date_to;
      if (next.date_from > next.date_to) return null;
    } else if (dimension === "sentiment" && ["positive", "neutral", "negative"].includes(key)) {
      if (next.sentiment && next.sentiment !== key) return null;
      next.sentiment = key;
    } else return null;
  }
  return next;
}
