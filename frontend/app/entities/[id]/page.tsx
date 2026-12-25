"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useCallback, useMemo } from "react";

import { useData } from "@/app/providers";
import Chart from "@/components/Chart";
import ChartFrame from "@/components/ChartFrame";
import { PeriodPresets } from "@/components/FilterBar";
import PostList, { Party } from "@/components/PostList";
import PostPanel from "@/components/PostPanel";
import Reactions from "@/components/Reactions";
import { pairedBars, timeline } from "@/lib/charts";
import type { Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";
import { fmt, monthBounds } from "@/lib/format";
import { useUrlState } from "@/lib/url-state";

function Entity() {
  const { id } = useParams<{ id: string }>();
  const { filters, search, setFilters, setParam } = useUrlState();
  const selected = search.get("post");
  const params = useMemo(() => filterParams({ date_from: filters.date_from, date_to: filters.date_to }), [filters.date_from, filters.date_to]);
  const { data, error } = useData<Schemas["ProfileDetail"]>(`/profiles/${encodeURIComponent(id)}`, params);
  const close = useCallback(() => setParam("post", null), [setParam]);

  const months = useMemo(() => data?.timeline.map((t) => t.month) ?? [], [data]);
  const timelineOption = useMemo(() => timeline(months, data?.timeline.map((t) => t.posts) ?? [], false), [months, data]);
  const topics = useMemo(() => data?.topics.slice(0, 8) ?? [], [data]);
  const topicOption = useMemo(
    () => pairedBars(topics.map((t) => t.topic), [
      { name: "Questo profilo", values: topics.map((t) => t.share) },
      { name: "Tutto il corpus", values: topics.map((t) => t.corpus_share ?? null) },
    ]),
    [topics],
  );

  if (error) return <p className="warn" role="alert">{error.message}</p>;
  if (!data) return <p className="meta" role="status">Lettura del profilo…</p>;
  const { profile, stats } = data;
  const explore = `/explore?${filterParams({ profile: [profile.id], date_from: filters.date_from, date_to: filters.date_to })}`;

  return (
    <div className={`stack ${selected ? "xl:pr-[440px]" : ""}`}>
      <p className="meta"><Link className="link" href="/explore?tab=profiles">Profili</Link> / {profile.name}</p>
      <header className="stack">
        <h1>{profile.name}</h1>
        <p className="flex flex-wrap gap-x-4">
          <Party name={profile.party} />
          <a className="link" href={`https://www.instagram.com/${encodeURIComponent(profile.handle)}/`} target="_blank" rel="noopener noreferrer">@{profile.handle}</a>
          <span className="meta">{profile.roles?.join(" · ")}</span>
        </p>
        <p className="meta">Affiliazione e ruoli come registrati nello snapshot; la storia delle affiliazioni non è disponibile.</p>
      </header>
      <div className="flex flex-wrap items-center gap-3">
        <PeriodPresets filters={filters} onChange={setFilters} />
        {filters.date_from && !(filters.date_from === "2025-01-01" && filters.date_to === "2025-12-31") && (
          <span className="meta">Periodo: {fmt.date(filters.date_from)} – {fmt.date(filters.date_to)}</span>
        )}
        <Link className="btn btn-primary" href={explore}>Esplora i post</Link>
      </div>
      {data.meta.warnings.map((w) => <p key={w} className="warn">{w}</p>)}
      <p className="num">
        <strong>{fmt.int(stats.posts)}</strong> post nel periodo{stats.posts > 0 && ` · dal ${fmt.date(stats.first_post)} al ${fmt.date(stats.last_post)}`}
      </p>
      {stats.posts === 0 ? (
        <p className="panel">Nessun post di questo profilo nel corpus per il periodo selezionato. Non implica inattività su Instagram.</p>
      ) : (
        <>
          <ChartFrame
            title="Pubblicazioni nel tempo"
            method="Post del profilo per mese; seleziona una barra per restringere il periodo."
            meta={data.meta}
            table={{ columns: ["Mese", "Post"], rows: data.timeline.map((t) => [fmt.month(t.month), t.posts]) }}
          >
            <Chart height={180} label="Post del profilo per mese" build={timelineOption} onSelect={(e) => setFilters(monthBounds(months[e.dataIndex]))} />
          </ChartFrame>
          <div className="grid gap-3 xl:grid-cols-2">
            <ChartFrame
              title="Temi a confronto con il corpus"
              context="Quota di post con il tema nello stesso periodo"
              method="Etichette tematiche legacy, multilabel. La colonna di confronto usa tutti i post del corpus nello stesso periodo, incluso questo profilo."
              warning="Classificazione legacy non validata."
              meta={data.meta}
              table={{ columns: ["Tema", "Post", "Profilo", "Corpus"], rows: data.topics.map((t) => [t.topic, t.posts, fmt.pct(t.share), fmt.pct(t.corpus_share)]) }}
            >
              <Chart height={Math.max(240, topics.length * 40)} label="Temi del profilo e del corpus" build={topicOption} />
            </ChartFrame>
            <section className="panel stack">
              <h3>Reazioni del pubblico</h3>
              <Reactions reactions={data.reactions} />
            </section>
          </div>
          <div className="grid gap-3 xl:grid-cols-2">
            <section className="stack">
              <h2>Più commentati</h2>
              <PostList items={data.most_commented} selected={selected} onSelect={(p) => setParam("post", p)} />
            </section>
            <section className="stack">
              <h2>Più recenti</h2>
              <PostList items={data.recent} selected={selected} onSelect={(p) => setParam("post", p)} />
            </section>
          </div>
        </>
      )}
      {selected && <PostPanel id={selected} onClose={close} />}
    </div>
  );
}

export default function Page() {
  return <Suspense><Entity /></Suspense>;
}
