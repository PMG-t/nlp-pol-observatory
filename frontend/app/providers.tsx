"use client";

import { QueryClient, QueryClientProvider, keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import { ApiError, api, type Schemas } from "@/lib/client";
import type { Theme } from "@/lib/palette";

export type ThemeChoice = "system" | Theme;
export type Density = "comfortable" | "standard" | "compact";

type Preferences = {
  theme: Theme;
  themeChoice: ThemeChoice;
  density: Density;
  setThemeChoice: (value: ThemeChoice) => void;
  setDensity: (value: Density) => void;
};

const PreferencesContext = createContext<Preferences | null>(null);

export function usePreferences(): Preferences {
  const value = useContext(PreferencesContext);
  if (!value) throw new Error("Preferences provider missing");
  return value;
}

function PreferencesProvider({ children }: { children: ReactNode }) {
  const [themeChoice, setThemeChoice] = useState<ThemeChoice>("system");
  const [density, setDensity] = useState<Density>("standard");
  const [theme, setTheme] = useState<Theme>("light");

  useEffect(() => {
    setThemeChoice((localStorage.getItem("obs.theme") as ThemeChoice | null) ?? "system");
    setDensity((localStorage.getItem("obs.density") as Density | null) ?? "standard");
  }, []);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      // Storage is written before state changes, so it is always current, including on first mount.
      const stored = localStorage.getItem("obs.theme") ?? "system";
      const next: Theme = stored === "system" ? (media.matches ? "dark" : "light") : (stored as Theme);
      document.documentElement.dataset.theme = next;
      setTheme(next);
    };
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [themeChoice]);

  const value = useMemo<Preferences>(
    () => ({
      theme,
      themeChoice,
      density,
      setThemeChoice: (next) => {
        localStorage.setItem("obs.theme", next);
        setThemeChoice(next);
      },
      setDensity: (next) => {
        localStorage.setItem("obs.density", next);
        document.documentElement.dataset.density = next;
        setDensity(next);
      },
    }),
    [theme, themeChoice, density],
  );
  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function useCorpusStatus() {
  return useQuery({
    queryKey: ["status"],
    queryFn: ({ signal }) => api<Schemas["CorpusStatus"]>("/corpus/status", undefined, signal),
    refetchInterval: (query) => {
      const state = query.state.data?.state;
      if (state === "ready") return 30_000;
      return state === "error" ? false : 1_000;
    },
    refetchIntervalInBackground: true,
    retry: false,
    staleTime: 0,
  });
}

export function stageReady(status: Schemas["CorpusStatus"] | undefined, id: string): boolean {
  return status?.stages.some((stage) => stage.id === id && stage.state === "ready") ?? false;
}

/** Refetch analyses once reaction aggregates become available. */
function ReactionsWatcher() {
  const client = useQueryClient();
  const { data } = useCorpusStatus();
  const ready = stageReady(data, "comments");
  const previous = useRef<boolean | null>(null);
  useEffect(() => {
    if (previous.current === false && ready) client.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "status" });
    if (data) previous.current = ready;
  }, [ready, data, client]);
  return null;
}

/** Data query against a pinned snapshot: results never go stale within a session. */
export function useData<T>(path: string, params?: URLSearchParams, enabled = true) {
  const { data: status } = useCorpusStatus();
  return useQuery({
    queryKey: [path, params?.toString() ?? ""],
    queryFn: ({ signal }) => api<T>(path, params, signal),
    enabled: enabled && stageReady(status, "posts"),
    placeholderData: keepPreviousData,
    staleTime: Infinity,
    retry: (count, error) => error instanceof ApiError && error.status === 503 && count < 3,
  });
}

export default function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false } } }));
  return (
    <QueryClientProvider client={client}>
      <PreferencesProvider>
        <ReactionsWatcher />
        {children}
      </PreferencesProvider>
    </QueryClientProvider>
  );
}
