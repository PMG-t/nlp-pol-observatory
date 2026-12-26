"use client";

import Link from "next/link";
import { Suspense, useMemo, useState } from "react";

import { useData, usePreferences } from "@/app/providers";
import Chart from "@/components/Chart";
import ChartFrame from "@/components/ChartFrame";
import FilterBar from "@/components/FilterBar";
import { Party } from "@/components/PostList";
import Reactions from "@/components/Reactions";
import SaveAnalysis from "@/components/SaveAnalysis";
import VisualBoard from "@/components/VisualBoard";
import VisualDetails from "@/components/VisualDetails";
import { corpusSpec, pageFilter, type VisualPoint } from "@/lib/visual-selection";
import { horizontalBars, timeline } from "@/lib/charts";
import type { Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";
import { fmt } from "@/lib/format";
import { partyColor } from "@/lib/palette";
import { useUrlState } from "@/lib/url-state";

function Kpi({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div className="panel">
      <p className="meta">{label}</p>
      <p className="num text-3xl font-semibold">{value}</p>
      <p className="meta">{note}</p>
    </div>
  );
}

function Overview() {
  const { theme } = usePreferences();
  const { filters, setFilters, replace } = useUrlState();
  const params = useMemo(() => filterParams(filters), [filters]);
  const { data, error, isPlaceholderData } = useData<Schemas["Overview"]>("/overview", params);
  const [perProfile, setPerProfile] = useState(false);

  const [focus, setFocus] = useState<{ key: string; point: VisualPoint } | null>(null);
  const scopeKey = params.toString();
  const picked = focus?.key === scopeKey ? focus.point : null;
  const root = useMemo(() => corpusSpec(filters), [filters]);
  const select = (point: VisualPoint) => { if (!isPlaceholderData) setFocus({ key: scopeKey, point }); };
  const apply = (points: VisualPoint[]) => {
    const next = pageFilter(filters, points.flatMap(p => p.selection));
    if (!next) return false;
    setFilters(next); setFocus(null); return true;
  };

  const months = useMemo(() => data?.timeline.map((t) => t.month) ?? [], [data]);
  const timelineOption = useMemo(() => timeline(months, data?.timeline.map((t) => t.posts) ?? []), [months, data]);
  const parties = useMemo(() => {
    const rows = [...(data?.parties ?? [])];
    if (perProfile) rows.sort((a, b) => (b.posts_per_profile ?? 0) - (a.posts_per_profile ?? 0));
    return rows;
  }, [data, perProfile]);
  const partyOption = useMemo(
    () => horizontalBars(parties.map((p) => p.party), parties.map((p) => (perProfile ? (p.posts_per_profile ?? 0) : p.posts)), perProfile ? fmt.num : fmt.int, (n) => partyColor(n, theme)),
    [parties, perProfile, theme],
  );
  const topics = useMemo(() => (data?.topics ?? []).slice(0, 12), [data]);
  const topicOption = useMemo(() => horizontalBars(topics.map((t) => t.topic), topics.map((t) => t.share ?? 0), fmt.pct, undefined, 200), [topics]);

  const totals = data?.totals;
  return (
    <div className={`stack ${isPlaceholderData ? "opacity-60" : ""}`}>
      <header className="stack">
        <h1>La comunicazione politica italiana su Instagram</h1>
        <p className="lede">
          Post di profili politici e reazioni raccolte nel corpus NLP-POL. Ogni numero è calcolato dai dati dello snapshot:
          seleziona un elemento per aprire grafici collegati, oppure applica la selezione a tutta la pagina.
        </p>
        <div className="flex flex-wrap gap-2">
          <Link className="btn btn-primary" href="/explore">Esplora i post</Link>
          <Link className="btn h-auto! min-h-8 whitespace-normal! py-1" href="/compare?measure=terms&term=lavoro&term=sicurezza&term=clima">Confronta lavoro, sicurezza e clima tra partiti</Link>
        </div>
      </header>
      <FilterBar filters={filters} onChange={setFilters} onReset={() => replace(new URLSearchParams())} fields={["q", "party", "topic", "period", "sentiment", "comments"]} />
      <div>
        <SaveAnalysis kind="overview" filters={filters} suggestedTitle={filters.party.length ? `Panoramica: ${filters.party.join(", ")}` : "Panoramica del corpus"} />
      </div>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {!data && !error && <p className="meta" role="status">Calcolo in corso…</p>}
      {data && totals && (
        <>
          {data.meta.warnings.map((w) => <p key={w} className="warn">{w}</p>)}
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Kpi label="Post" value={fmt.int(totals.posts)} note={data.meta.filtered ? `su ${fmt.int(data.meta.corpus_population)} nel corpus` : `${fmt.int(totals.contents)} contenuti distinti`} />
            <Kpi label="Profili con post" value={fmt.int(totals.active_profiles)} note={`su ${fmt.int(totals.profiles_registered)} censiti, ${totals.parties} gruppi`} />
            <Kpi label="Commenti raccolti" value={fmt.int(data.reactions?.comments)} note={data.reactions ? `su ${fmt.int(data.reactions.posts_with_comments)} post` : "in lettura…"} />
            <Kpi label="Copertura temporale" value={totals.first_post ? `${totals.first_post.slice(0, 4)}–${totals.last_post!.slice(0, 4)}` : "n.d."} note={`${fmt.date(totals.first_post)} – ${fmt.date(totals.last_post)}`} />
          </div>
          {totals.posts === 0 ? (
            <p className="panel">Nessun post corrisponde ai filtri. Non significa assenza di comunicazione: riguarda solo il corpus.</p>
          ) : (
            <>
              <ChartFrame
                title="Post nel tempo"
                context={`Per mese di pubblicazione · n = ${fmt.int(totals.posts)}`}
                method="Conteggio dei post per mese solare secondo l'orario sorgente. I mesi senza post nel corpus valgono zero: indicano assenza nella raccolta, non necessariamente inattività."
                meta={data.meta}
                table={{ columns: ["Mese", "Post"], rows: data.timeline.map((t) => [<button className="link" onClick={() => select({ selection: [{ dimension: "month", key: t.month }], label: fmt.month(t.month) })}>{fmt.month(t.month)}</button>, t.posts]) }}
              >
                <Chart height={260} label="Post per mese" build={timelineOption} onSelect={(e) => { const month=months[e.dataIndex]; if (month) select({selection:[{dimension:"month",key:month}],label:fmt.month(month)}); }} />
              </ChartFrame>
              <div className="grid gap-3 xl:grid-cols-2">
                <ChartFrame
                  title="Partiti"
                  context={perProfile ? "Post medi per profilo con almeno un post" : "Numero di post degli affiliati"}
                  method="Il partito è l'affiliazione registrata nello snapshot, non necessariamente quella alla data del post. I post degli affiliati non sono la voce ufficiale del partito."
                  meta={data.meta}
                  controls={<button className="btn" aria-pressed={perProfile} onClick={() => setPerProfile(!perProfile)}>Per profilo</button>}
                  table={{ columns: ["Partito", "Post", "Profili attivi", "Post per profilo"], rows: data.parties.map((p) => [<button className="link" onClick={() => select({ selection: [{ dimension: "party", key: p.party }], label: p.party })}>{p.party}</button>, p.posts, p.active_profiles, fmt.num(p.posts_per_profile)]) }}
                >
                  <Chart height={Math.max(220, parties.length * 28)} label="Post per partito" build={partyOption} onSelect={(e) => { const party=parties[e.dataIndex]?.party; if(party) select({selection:[{dimension:"party",key:party}],label:party}); }} />
                </ChartFrame>
                <ChartFrame
                  title="Temi"
                  context="Quota di post con il tema; un post può averne più d'uno, le quote non sommano a 100%"
                  method="Etichette tematiche legacy assegnate nella sorgente (tassonomia e modello non documentati). Numeratore: post con il tema; denominatore: post selezionati."
                  warning="Classificazione legacy non validata."
                  meta={data.meta}
                  table={{ columns: ["Tema", "Post", "Quota"], rows: data.topics.map((t) => [<button className="link" onClick={() => select({selection:[{dimension:"topic",key:t.topic}],label:t.topic})}>{t.topic}</button>, t.posts, fmt.pct(t.share)]) }}
                >
                  <Chart height={Math.max(220, topics.length * 28)} label="Quota di post per tema" build={topicOption} onSelect={(e) => { const topic=topics[e.dataIndex]?.topic; if(topic) select({selection:[{dimension:"topic",key:topic}],label:topic}); }} />
                </ChartFrame>
              </div>
              {picked && <VisualDetails key={JSON.stringify(picked)} root={root} initial={picked} onApply={apply} onClose={() => setFocus(null)} />}
              <VisualBoard root={root} title="Attività e linguaggio" charts={[{dimension:"profile"},{dimension:"month",metric:"comments"},{dimension:"sentiment"},{dimension:"hate_label"}]} onPoint={select} />
              <VisualBoard root={root} title="Dimensioni incrociate" charts={[{dimension:"month",split:"party"},{dimension:"party",split:"topic"}]} onPoint={select} />
              <div className="grid gap-3 xl:grid-cols-2">
                <section className="panel stack">
                  <h3>Reazioni del pubblico ai post selezionati</h3>
                  <p className="meta">Aggregate: i commenti non sono attribuiti a persone e non rappresentano l&apos;elettorato.</p>
                  <Reactions reactions={data.reactions} />
                </section>
                <section className="panel stack min-w-0 overflow-x-auto">
                  <h3>Profili con più post</h3>
                  <table className="table num">
                    <thead><tr><th>Profilo</th><th>Partito</th><th className="text-right!">Post</th></tr></thead>
                    <tbody>
                      {data.top_profiles.map((p) => (
                        <tr key={p.profile_id}>
                          <td><Link className="link" href={`/entities/${p.profile_id}`}>{p.name}</Link></td>
                          <td><Party name={p.party} /></td>
                          <td className="text-right">{fmt.int(p.posts)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="meta">Volume di pubblicazione, non rilevanza o qualità.</p>
                </section>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

export default function Page() {
  return <Suspense><Overview /></Suspense>;
}
