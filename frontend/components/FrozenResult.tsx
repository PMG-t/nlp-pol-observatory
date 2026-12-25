"use client";

import { useMemo } from "react";

import AnalysisChart from "@/components/AnalysisChart";
import Chart from "@/components/Chart";
import ChartFrame from "@/components/ChartFrame";
import Reactions from "@/components/Reactions";
import { heatmap, timeline } from "@/lib/charts";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";

/** Renders a stored result exactly as it was computed: no filtering or recalculation. */
export default function FrozenResult({ kind, result }: { kind: string; result: Record<string, unknown> }) {
  if (kind === "query") {
    const data = result.data as Schemas["AnalysisResult"];
    return <AnalysisChart spec={data.spec} frozen={data} />;
  }
  return kind === "compare"
    ? <FrozenComparison data={result.data as Schemas["Comparison"]} />
    : <FrozenOverview data={result.data as Schemas["Overview"]} />;
}

function FrozenOverview({ data }: { data: Schemas["Overview"] }) {
  const months = useMemo(() => data.timeline.map((t) => t.month), [data]);
  const option = useMemo(() => timeline(months, data.timeline.map((t) => t.posts), false), [months, data]);
  const { totals } = data;
  return (
    <div className="stack">
      <p className="num">
        <strong>{fmt.int(totals.posts)}</strong> post di {fmt.int(totals.active_profiles)} profili
        {totals.first_post && ` · dal ${fmt.date(totals.first_post)} al ${fmt.date(totals.last_post)}`}
      </p>
      {totals.posts > 0 && (
        <>
          <ChartFrame
            title="Post nel tempo"
            method="Conteggio mensile registrato al momento del salvataggio."
            meta={data.meta}
            table={{ columns: ["Mese", "Post"], rows: data.timeline.map((t) => [fmt.month(t.month), t.posts]) }}
          >
            <Chart height={180} label="Post per mese" build={option} />
          </ChartFrame>
          <div className="grid gap-3 xl:grid-cols-2">
            <section className="panel stack min-w-0 overflow-x-auto">
              <h3>Partiti</h3>
              <table className="table num">
                <thead><tr><th>Partito</th><th>Post</th><th>Quota</th></tr></thead>
                <tbody>{data.parties.map((p) => <tr key={p.party}><td>{p.party}</td><td>{fmt.int(p.posts)}</td><td>{fmt.pct(p.share)}</td></tr>)}</tbody>
              </table>
            </section>
            <section className="panel stack min-w-0 overflow-x-auto">
              <h3>Temi (legacy, non validati)</h3>
              <table className="table num">
                <thead><tr><th>Tema</th><th>Post</th><th>Quota</th></tr></thead>
                <tbody>{data.topics.slice(0, 10).map((t) => <tr key={t.topic}><td>{t.topic}</td><td>{fmt.int(t.posts)}</td><td>{fmt.pct(t.share)}</td></tr>)}</tbody>
              </table>
            </section>
          </div>
          <section className="panel stack">
            <h3>Reazioni del pubblico</h3>
            <Reactions reactions={data.reactions} />
          </section>
        </>
      )}
    </div>
  );
}

function FrozenComparison({ data }: { data: Schemas["Comparison"] }) {
  const cells = useMemo(() => new Map(data.cells.map((c) => [`${c.group}|${c.column}`, c])), [data]);
  const labels = useMemo(() => data.groups.map((g) => `${g.group}${g.small_sample ? " *" : ""} (n=${fmt.int(g.posts)})`), [data]);
  const option = useMemo(
    () => heatmap(labels, data.columns, data.cells.map((c) => [c.column, data.groups.findIndex((g) => g.group === c.group), c.share])),
    [labels, data],
  );
  if (!data.meta.population || !data.columns.length) return <p className="panel">Nessun post nel perimetro salvato.</p>;
  return (
    <ChartFrame
      title="Quota di post per partito"
      context={`${fmt.int(data.meta.population)} post`}
      method="Numeratore: post del partito che soddisfano il tema o il criterio. Denominatore: tutti i post del partito nel perimetro salvato."
      meta={data.meta}
      warning={data.groups.some((g) => g.small_sample) ? "* meno di 30 post: confronto poco affidabile." : undefined}
      table={{
        columns: ["Partito", "Post", ...data.columns],
        rows: data.groups.map((g) => [g.group, g.posts, ...data.columns.map((_, i) => `${fmt.pct(cells.get(`${g.group}|${i}`)?.share)} (${fmt.int(cells.get(`${g.group}|${i}`)?.count)})`)]),
      }}
    >
      <div className="overflow-x-auto">
        <div style={{ minWidth: 220 + data.columns.length * 90 }}>
          <Chart height={130 + data.groups.length * 34} label="Mappa di calore salvata" build={option} />
        </div>
      </div>
    </ChartFrame>
  );
}
