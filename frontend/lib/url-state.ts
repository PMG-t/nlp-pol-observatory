"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";

import { filterParams, readFilters, type Filters } from "@/lib/filters";

/** Filters and view state live in the URL, so every analysis can be revisited and shared. */
export function useUrlState() {
  const router = useRouter();
  const pathname = usePathname();
  const search = useSearchParams();
  const filters = useMemo(() => readFilters(search), [search]);

  const replace = useCallback(
    (next: URLSearchParams) => router.replace(`${pathname}${next.size ? `?${next}` : ""}`, { scroll: false }),
    [router, pathname],
  );

  const setFilters = useCallback(
    (patch: Partial<Filters>) => {
      const next = new URLSearchParams(search);
      for (const key of Object.keys(patch)) next.delete(key);
      filterParams(patch).forEach((value, key) => next.append(key, value));
      next.delete("page");
      replace(next);
    },
    [search, replace],
  );

  const setParam = useCallback(
    (key: string, value: string | null) => {
      const next = new URLSearchParams(search);
      if (value == null) next.delete(key);
      else next.set(key, value);
      replace(next);
    },
    [search, replace],
  );

  return { filters, search, setFilters, setParam, replace };
}
