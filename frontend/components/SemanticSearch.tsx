"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { useData } from "@/app/providers";
import { apiFilters } from "@/lib/analyses";
import { api, send, type Schemas } from "@/lib/client";
import { filterParams, type Filters } from "@/lib/filters";
import { fmt } from "@/lib/format";
import PostList from "./PostList";

export const similarityLabel = (value: number) => `somiglianza ${value.toLocaleString("it-IT", { maximumFractionDigits: 2 })}`;

function Coverage() {
  const { data } = useQuery({
    queryKey: ["semantic-status"],
    queryFn: ({ signal }) => api<Schemas["SemanticStatus"]>("/semantic/status", undefined, signal),
    refetchInterval: (query) => (query.state.data?.run?.status === "running" ? 5_000 : false),
    retry: false,
  });
  if (!data) return null;
  const { run } = data;
  return (
    <p className="meta">
      {fmt.int(data.embedded)} post ricercabili per significato · spesa registrata {data.spent_usd.toFixed(3)} $ su {data.budget_usd.toFixed(2)} $
      {run?.status === "running" && ` · calcolo in corso: ${fmt.int(run.done)} di ${fmt.int(run.total)}`}
      {(run?.status === "stopped" || run?.status === "partial" || run?.status === "paused") &&
        ` · calcolo incompleto (${fmt.int(run.done)} di ${fmt.int(run.total)}): rilancia __scripts__\\embed.cmd`}
    </p>
  );
}

type Props = { filters: Filters; selected: string | null; onSelect: (id: string) => void };

export default function SemanticSearch({ filters, selected, onSelect }: Props) {
  const [limit, setLimit] = useState(30);
  const { data: facets } = useData<Schemas["Facets"]>("/facets");
  const query = filters.q.trim();
  const key = filterParams(filters).toString();
  const { data, error, isFetching } = useQuery({
    queryKey: ["semantic-search", key, limit],
    queryFn: () => send<Schemas["SemanticResults"]>("POST", "/semantic/search", { q: query, filters: apiFilters({ ...filters, q: "" }), limit }),
    enabled: query.length >= 2 && !!facets,
    staleTime: Infinity,
    retry: false,
  });
  const scores = useMemo(() => new Map(data?.items.map((item) => [item.id, item.similarity])), [data]);

  return (
    <div className="stack">
      <p className="meta">
        Ordina i post per vicinanza di significato a ciò che scrivi, con i filtri applicati. È una classifica, non un conteggio:
        non dice quanti post parlano del tema. Il testo cercato viene inviato a OpenAI.
      </p>
      <Coverage />
      {query.length < 2 && <p className="panel">Scrivi un tema o una frase, per esempio «cambiamento climatico e transizione ecologica».</p>}
      {error && <p className="warn" role="alert">{error.message}</p>}
      {isFetching && <p className="meta" role="status">Ricerca in corso…</p>}
      {data && query.length >= 2 && (
        <>
          <p className="num" role="status">
            I <strong>{fmt.int(data.items.length)}</strong> post più vicini tra {fmt.int(data.eligible)} che rispettano i filtri
          </p>
          <PostList items={data.items} selected={selected} onSelect={onSelect} note={(id) => similarityLabel(scores.get(id)!)} />
          {data.items.length === limit && limit < 100 && (
            <button className="btn self-center" onClick={() => setLimit(Math.min(100, limit + 30))}>Mostra altri</button>
          )}
        </>
      )}
    </div>
  );
}
