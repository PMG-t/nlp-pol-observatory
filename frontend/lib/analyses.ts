"use client";

import { useQuery } from "@tanstack/react-query";

import { api, type Schemas } from "./client";
import { filterParams, type Filters } from "./filters";
import { fmt } from "./format";
import { SENTIMENT } from "./palette";

export const ROLE = { supports: "Sostiene", contests: "Contraddice", context: "Contesto" } as const;
const DIMENSION_NAMES: Record<string, string> = { month: "mese", year: "anno", party: "partito", profile: "profilo", topic: "tema", sentiment: "tono (legacy)", hate_label: "discorso d’odio (legacy)" };

export function useAnalyses(enabled = true) {
  return useQuery({
    queryKey: ["analyses"],
    queryFn: ({ signal }) => api<Schemas["AnalysisSummary"][]>("/analyses", undefined, signal),
    enabled,
    retry: false,
  });
}

/** API filters use null and empty arrays; the UI uses empty strings. */
export function specFilters(spec: Schemas["AnalysisSummary"]["spec"]): Filters {
  const f = spec.filters as Partial<Record<keyof Filters, unknown>>;
  const text = (value: unknown) => (value == null ? "" : String(value));
  const list = (value: unknown) => (Array.isArray(value) ? value.map(String) : []);
  return {
    q: text(f.q), party: list(f.party), profile: list(f.profile), topic: list(f.topic),
    date_from: text(f.date_from), date_to: text(f.date_to), sentiment: text(f.sentiment), min_comments: text(f.min_comments),
  };
}

/** The filter payload accepted by the API, from UI filters. */
export function apiFilters(filters: Filters) {
  return {
    q: filters.q || null,
    party: filters.party,
    profile: filters.profile,
    topic: filters.topic,
    date_from: filters.date_from || null,
    date_to: filters.date_to || null,
    sentiment: (filters.sentiment || null) as "positive" | "neutral" | "negative" | null,
    min_comments: filters.min_comments ? Number(filters.min_comments) : null,
  };
}

export function describeSpec(spec: Schemas["AnalysisSummary"]["spec"]): string[] {
  const f = specFilters(spec);
  const parts: string[] = [];
  if (spec.kind === "query") {
    const query = spec.query as Schemas["AnalysisSpec"];
    const measure = {
      posts: "Numero di post", comments: "Commenti dichiarati", label_share: "Quota di un criterio del Laboratorio",
      match_share: "Quota di post con il testo o il tema filtrato",
    };
    const groups = [query.group_by, query.split_by].filter(Boolean).map((d) => DIMENSION_NAMES[d as string]);
    parts.push(`${measure[query.metric ?? "posts"]} per ${groups.join(" e ")}`);
    for (const point of query.within ?? []) parts.push(`${DIMENSION_NAMES[point.dimension]}: ${point.key}`);
    if (query.matched_only) parts.push("Solo classificati sì");
  }
  if (spec.kind === "compare") {
    parts.push(spec.measure === "terms" ? `Confronto sui criteri: ${(spec.terms as string[]).join(", ")}` : "Confronto sui temi (legacy)");
  }
  if (f.q) parts.push(`Testo: ${f.q}`);
  if (f.party.length) parts.push(`Partiti: ${f.party.join(", ")}`);
  if (f.profile.length) parts.push(`Profili selezionati: ${f.profile.length}`);
  if (f.topic.length) parts.push(`Temi: ${f.topic.join(", ")}`);
  if (f.date_from || f.date_to) parts.push(`Periodo: ${f.date_from ? fmt.date(f.date_from) : "inizio"} – ${f.date_to ? fmt.date(f.date_to) : "fine"}`);
  if (f.sentiment) parts.push(`Tono (legacy): ${SENTIMENT[f.sentiment as keyof typeof SENTIMENT].label}`);
  if (f.min_comments) parts.push(`Almeno ${f.min_comments} commenti`);
  return parts.length ? parts : ["Tutto il corpus, senza filtri"];
}

export function reopenHref(spec: Schemas["AnalysisSummary"]["spec"]): string {
  const filters = specFilters(spec);
  const params = filterParams(filters);
  if (spec.kind === "query") {
    const query = spec.query as Schemas["AnalysisSpec"];
    params.set("group", query.group_by);
    if (query.split_by) params.set("split", query.split_by);
    if (query.run_id) params.set("run", query.run_id);
    if (query.metric && query.metric !== "posts" && query.metric !== "label_share") params.set("metric", query.metric);
    if (query.matched_only) params.set("matched", "1");
    for (const point of query.within ?? []) params.append("within", `${point.dimension}:${point.key}`);
    return `/analyze?${params}`;
  }
  if (spec.kind !== "compare") return `/explore?${params}`;
  if (spec.measure === "terms") {
    params.set("measure", "terms");
    for (const term of spec.terms as string[]) params.append("term", term);
  }
  if (!filters.date_from && !filters.date_to) params.set("all", "1");
  return `/compare?${params}`;
}
