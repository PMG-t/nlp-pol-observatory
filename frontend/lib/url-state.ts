"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";

import { filterParams, readFilters, type Filters } from "@/lib/filters";

/** Filters and view state live in the URL, so every analysis can be revisited and shared. */
export function useUrlState() {
  const pathname = usePathname();
  const search = useSearchParams();
  const filters = useMemo(() => readFilters(search), [search]);

  // The History API updates the URL at once (no server round trip) and Next keeps useSearchParams in sync.
  const replace = useCallback(
    (next: URLSearchParams) => window.history.replaceState(null, "", `${pathname}${next.size ? `?${next}` : ""}`),
    [pathname],
  );

  const setFilters = useCallback(
    (patch: Partial<Filters>) => {
      const next = new URLSearchParams(window.location.search);
      for (const key of Object.keys(patch)) next.delete(key);
      filterParams(patch).forEach((value, key) => next.append(key, value));
      next.delete("page");
      replace(next);
    },
    [replace],
  );

  const setParam = useCallback(
    (key: string, value: string | null) => {
      const next = new URLSearchParams(window.location.search);
      if (value == null) next.delete(key);
      else next.set(key, value);
      replace(next);
    },
    [replace],
  );

  return { filters, search, setFilters, setParam, replace };
}
