"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { useData } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { Party } from "./PostList";

type SortKey = "posts" | "comments" | "name" | "last_post";

export default function ProfileTable() {
  const { data, error } = useData<Schemas["ProfileList"]>("/profiles");
  const [query, setQuery] = useState("");
  const [party, setParty] = useState("");
  const [sort, setSort] = useState<SortKey>("posts");

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return (data?.items ?? [])
      .filter((p) => (!party || p.party === party) && (!needle || p.name.toLowerCase().includes(needle) || p.handle.toLowerCase().includes(needle)))
      .sort((a, b) => {
        if (sort === "name") return a.name.localeCompare(b.name, "it");
        if (sort === "last_post") return (b.last_post ?? "").localeCompare(a.last_post ?? "");
        return (b[sort] ?? 0) - (a[sort] ?? 0);
      });
  }, [data, query, party, sort]);
  const parties = useMemo(() => [...new Set(data?.items.map((p) => p.party))].sort(), [data]);

  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!data) return <p className="meta" role="status">Lettura dei profili…</p>;
  const header = (key: SortKey, label: string, right = false) => (
    <th className={right ? "text-right!" : ""} aria-sort={sort === key ? (key === "name" ? "ascending" : "descending") : undefined}>
      <button className={sort === key ? "font-bold text-fg" : ""} onClick={() => setSort(key)}>{label}{sort === key ? (key === "name" ? " ↑" : " ↓") : ""}</button>
    </th>
  );
  return (
    <div className="stack">
      <div className="flex flex-wrap gap-2">
        <input className="control" placeholder="Nome o handle" aria-label="Filtra profili" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className="control" value={party} onChange={(e) => setParty(e.target.value)} aria-label="Partito">
          <option value="">Tutti i partiti</option>
          {parties.map((p) => <option key={p}>{p}</option>)}
        </select>
        <span className="meta self-center">{fmt.int(rows.length)} profili</span>
      </div>
      <div className="panel overflow-x-auto p-0!">
        <table className="table num">
          <thead>
            <tr>
              {header("name", "Profilo")}
              <th>Partito</th>
              {header("posts", "Post", true)}
              {header("comments", "Commenti", true)}
              {header("last_post", "Ultimo post")}
            </tr>
          </thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.id}>
                <td>
                  <Link className="link" href={`/entities/${p.id}`}>{p.name}</Link>
                  <span className="meta ml-2">@{p.handle}</span>
                </td>
                <td><Party name={p.party} /></td>
                <td className="text-right">{fmt.int(p.posts)}</td>
                <td className="text-right">{p.posts ? fmt.int(p.comments ?? (data.items.some((i) => i.comments != null) ? 0 : null)) : "—"}</td>
                <td>{p.posts ? fmt.date(p.last_post) : "nessun post nel corpus"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
