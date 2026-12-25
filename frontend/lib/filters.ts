export type Filters = {
  q: string;
  party: string[];
  profile: string[];
  topic: string[];
  date_from: string;
  date_to: string;
  sentiment: string;
  min_comments: string;
};

const SINGLE = ["q", "date_from", "date_to", "sentiment", "min_comments"] as const;
const MULTI = ["party", "profile", "topic"] as const;

export function readFilters(params: { get(k: string): string | null; getAll(k: string): string[] }): Filters {
  return {
    q: params.get("q") ?? "",
    party: params.getAll("party"),
    profile: params.getAll("profile"),
    topic: params.getAll("topic"),
    date_from: params.get("date_from") ?? "",
    date_to: params.get("date_to") ?? "",
    sentiment: params.get("sentiment") ?? "",
    min_comments: params.get("min_comments") ?? "",
  };
}

export function filterParams(filters: Partial<Filters>): URLSearchParams {
  const params = new URLSearchParams();
  for (const key of SINGLE) if (filters[key]) params.set(key, filters[key]!);
  for (const key of MULTI) for (const value of filters[key] ?? []) params.append(key, value);
  return params;
}

export function hasFilters(filters: Filters): boolean {
  return filterParams(filters).size > 0;
}
