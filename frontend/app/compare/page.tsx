"use client";

import { Suspense, useMemo, useState } from "react";

import { useData, usePreferences } from "@/app/providers";
import Chart from "@/components/Chart";
import ChartFrame from "@/components/ChartFrame";
import FilterBar from "@/components/FilterBar";
import SaveAnalysis from "@/components/SaveAnalysis";
import VisualDetails from "@/components/VisualDetails";
import { corpusSpec, type VisualPoint } from "@/lib/visual-selection";
import type { Spec } from "@/lib/analysis";
import { heatmap, multiLine, horizontalBars } from "@/lib/charts";
import type { Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";
import { fmt } from "@/lib/format";
import { partyColor } from "@/lib/palette";
import { useUrlState } from "@/lib/url-state";

const EXAMPLES = ["lavoro", "sicurezza", "clima"];
const MIN_MONTHLY = 30;

function Compare() {
  const { theme } = usePreferences();
  const { filters, search, setFilters, setParam, replace } = useUrlState();
  const measure = search.get("measure") === "terms" ? "terms" : "topics";
  const fromUrl = search.getAll("term");
  const terms = fromUrl.length ? fromUrl : EXAMPLES;
  // The pilot year is the explicit default period; "Tutto" sets all=1.
  const defaultPeriod = !filters.date_from && !filters.date_to && search.get("all") !== "1";
  const effective = useMemo(() => (defaultPeriod ? { ...filters, date_from: "2025-01-01", date_to: "2025-12-31" } : filters), [filters, defaultPeriod]);
  const [draft, setDraft] = useState<string | null>(null);
  const [series, setSeries] = useState(0);
  const [focus, setFocus] = useState<{ key: string; point: VisualPoint; root: Spec; party: string } | null>(null);

  const params = useMemo(() => {
    const next = filterParams(effective);
    next.set("measure", measure);
    if (measure === "terms") terms.forEach((t) => next.append("term", t));
    return next;
  }, [effective, measure, terms.join("\u0000")]);
  const { data, error, isPlaceholderData } = useData<Schemas["Comparison"]>("/compare", params);

  const scopeKey = params.toString();
  const picked = focus?.key === scopeKey ? focus : null;
  const shown = data?.measure === measure ? data : undefined;
  const cellMap = useMemo(() => new Map(shown?.cells.map((c) => [`${c.group}|${c.column}`, c])), [shown]);
  const rowLabels = useMemo(() => shown?.groups.map((g) => `${g.group}${g.small_sample ? " *" : ""} (n=${fmt.int(g.posts)})`) ?? [], [shown]);
  const heatOption = useMemo(
    () => heatmap(rowLabels, shown?.columns ?? [], shown?.cells.map((c) => [c.column, shown.groups.findIndex((g) => g.group === c.group), c.share]) ?? []),
    [rowLabels, shown],
  );

  const trend = useMemo(() => {
    if (!shown || shown.measure !== "terms") return null;
    const months = [...new Set(shown.timeline.map((t) => t.month))].sort();
    const top = picked ? shown.groups.filter(g=>g.group===picked.party) : shown.groups.slice(0, 5);
    const lookup = new Map(shown.timeline.filter((t) => t.column === series).map((t) => [`${t.group}|${t.month}`, t]));
    return {
      months,
      series: top.map((g) => ({
        name: g.group,
        color: partyColor(g.group, theme),
        values: months.map((m) => {
          const point = lookup.get(`${g.group}|${m}`);
          return point && point.posts >= MIN_MONTHLY ? point.count / point.posts : null;
        }),
      })),
    };
  }, [shown, series, theme, picked]);
  const trendOption = useMemo(() => (trend ? multiLine(trend.months.map(fmt.month), trend.series, fmt.pct) : null), [trend]);

  const drill = (column: number, group: number, month?: string) => {
    if (!shown || isPlaceholderData) return;
    const value = shown.columns[column];
    const party = shown.groups[group]?.group;
    if (!value || !party) return;
    const root = corpusSpec(measure === "terms" ? { ...effective, q: [effective.q, value].filter(Boolean).join(" ") } : effective);
    const selection: VisualPoint["selection"] = [{ dimension:"party", key:party }];
    if (measure === "topics") selection.push({ dimension:"topic", key:value });
    if (month) selection.push({ dimension:"month", key:month });
    setSeries(column);
    setFocus({key:scopeKey, root, party, point:{selection,label:`${party} · ${value}${month ? ` · ${fmt.month(month)}` : ""}`}});
  };
  const ranking = useMemo(() => {
    if (!shown) return [];
    return shown.groups.flatMap((g,index)=>{
      const c=cellMap.get(`${g.group}|${series}`);
      return c ? [{party:g.group,index,share:c.share,count:c.count,posts:g.posts}] : [];
    }).sort((a,b)=>b.share-a.share);
  },[shown,cellMap,series]);
  const rankingOption = useMemo(()=>horizontalBars(ranking.map(r=>r.party),ranking.map(r=>r.share),fmt.pct,p=>partyColor(p,theme),190),[ranking,theme]);
  const columns = shown?.columns ?? [];
  return (
    <div className="stack">
      <header className="stack">
        <h1>Confronta l&apos;agenda dei partiti</h1>
        <p className="lede">Quale quota dei post di ciascun partito affronta un tema o usa certe parole? Stesso criterio e stesso periodo per tutti.</p>
      </header>
      <div className="flex gap-1" role="group" aria-label="Misura">
        <button className="btn" aria-pressed={measure === "topics"} onClick={() => setParam("measure", null)}>Temi (legacy)</button>
        <button className="btn" aria-pressed={measure === "terms"} onClick={() => setParam("measure", "terms")}>Parole ed espressioni</button>
      </div>
      {measure === "terms" && (
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const values = (draft ?? terms.join(", ")).split(",").map((t) => t.trim()).filter(Boolean).slice(0, 6);
            const next = new URLSearchParams(search);
            next.delete("term");
            values.forEach((v) => next.append("term", v));
            replace(next);
            setDraft(null);
            setSeries(0);
          }}
        >
          <label className="stack min-w-60 flex-1">
            <span className="meta">Fino a 6 criteri separati da virgola (frasi tra virgolette)</span>
            <input className="control w-full" value={draft ?? terms.join(", ")} onChange={(e) => setDraft(e.target.value)} />
          </label>
          <button className="btn btn-primary" type="submit">Confronta</button>
        </form>
      )}
      <FilterBar
        filters={effective}
        fields={["period", "party"]}
        onChange={(patch) => {
          const all = "date_from" in patch && !patch.date_from && !patch.date_to;
          if (all) {
            const next = new URLSearchParams(search);
            next.delete("date_from");
            next.delete("date_to");
            next.set("all", "1");
            replace(next);
          } else setFilters(defaultPeriod ? { date_from: effective.date_from, date_to: effective.date_to, ...patch } : patch);
        }}
        onReset={() => replace(new URLSearchParams(measure === "terms" ? { measure } : {}))}
      />
      {defaultPeriod && <p className="meta">Periodo predefinito: 2025, l&apos;anno con la copertura principale del corpus.</p>}
      <div>
        <SaveAnalysis kind="compare" filters={effective} measure={measure} terms={terms} suggestedTitle={measure === "terms" ? `Confronto: ${terms.join(", ")}` : "Confronto dei temi tra partiti"} />
      </div>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {!shown && !error && <p className="meta" role="status">Calcolo in corso…</p>}
      {shown && shown.meta.population === 0 && <p className="panel">Nessun post nel perimetro selezionato.</p>}
      {shown && shown.meta.population > 0 && columns.length > 0 && (
        <div className={`stack ${isPlaceholderData ? "opacity-60" : ""}`}>
          {shown.meta.warnings.map((w) => <p key={w} className="warn">{w}</p>)}
          <ChartFrame
            title={measure === "topics" ? "Quota di post per tema e partito" : "Quota di post che soddisfano il criterio"}
            context={`Percentuale dei post di ogni partito · ${fmt.int(shown.meta.population)} post · seleziona una cella per approfondire e sincronizzare i grafici`}
            method={measure === "topics"
              ? "Numeratore: post del partito con il tema (etichette legacy non validate, multilabel). Denominatore: tutti i post del partito nel periodo. Mostrati i 10 temi più frequenti."
              : "Numeratore: post del partito la cui caption soddisfa il criterio lessicale. Denominatore: tutti i post del partito nel periodo. Misura l'uso di parole, non la posizione sul tema."}
            meta={shown.meta}
            warning={shown.groups.some((g) => g.small_sample) ? "* meno di 30 post: confronto poco affidabile." : undefined}
            table={{
              columns: ["Partito", "Post", ...columns],
              rows: [
                ...shown.groups.map((g, group) => [g.group, g.posts, ...columns.map((_, i) => <button className="link" onClick={()=>drill(i,group)}>{fmt.pct(cellMap.get(`${g.group}|${i}`)?.share)} ({fmt.int(cellMap.get(`${g.group}|${i}`)?.count)})</button>)]),
                ["Tutti", shown.meta.population, ...shown.baseline.map((b) => `${fmt.pct(b.share)} (${fmt.int(b.count)})`)],
              ],
            }}
          >
            <div className="overflow-x-auto">
              <div style={{ minWidth: 220 + columns.length * 90 }}>
                <Chart
                  height={130 + shown.groups.length * 34}
                  label="Mappa di calore: quota per partito"
                  build={heatOption}
                  onSelect={(e) => {
                    const [column, group] = e.value as [number, number, number];
                    drill(column, group);
                  }}
                />
              </div>
            </div>
            <p className="meta num">Media complessiva: {shown.baseline.map((b) => `${columns[b.column]} ${fmt.pct(b.share)}`).join(" · ")}</p>
          </ChartFrame>
          <ChartFrame title={`Confronto: ${columns[series] ?? columns[0]}`} context="Quota dei post di ogni partito nel perimetro; ordinata per quota" method="Stesso numeratore e denominatore della matrice. Le quote su pochi post sono da interpretare con cautela." meta={shown.meta} warning={shown.groups.some(g=>g.small_sample) ? "Alcuni partiti hanno meno di 30 post." : undefined}
            controls={<select className="control" aria-label="Criterio nel confronto" value={series} onChange={e=>{setSeries(Number(e.target.value));setFocus(null);}}>{columns.map((c,i)=><option key={i} value={i}>{c}</option>)}</select>}
            table={{columns:["Partito","Quota","Post corrispondenti","Totale"], rows:ranking.map(r=>[<button className="link" onClick={()=>drill(series,r.index)}>{r.party}</button>,fmt.pct(r.share),r.count,r.posts])}}>
            <Chart height={Math.max(200,ranking.length*28)} label="Confronto per quota" build={rankingOption} onSelect={e=>{const r=ranking[e.dataIndex];if(r)drill(series,r.index);}} />
          </ChartFrame>
          {trendOption && trend && (
            <ChartFrame
              title={`Andamento mensile: ${columns[series] ?? columns[0]}`}
              context={`${picked ? `Selezione: ${picked.party}` : "Cinque partiti con più post"}; mesi con meno di 30 post lasciati vuoti`}
              method="Quota mensile dei post del partito che soddisfano il criterio. I vuoti indicano dati insufficienti, non zero."
              meta={shown.meta}
              controls={
                <select className="control" value={series} aria-label="Criterio nel grafico" onChange={(e) => {setSeries(Number(e.target.value));setFocus(null);}}>
                  {columns.map((c, i) => <option key={c} value={i}>{c}</option>)}
                </select>
              }
              table={{ columns: ["Mese", ...trend.series.map((s) => s.name)], rows: trend.months.map((m, i) => [fmt.month(m), ...trend.series.map((s) => fmt.pct(s.values[i]))]) }}
            >
              <Chart height={300} label="Andamento mensile per partito" build={trendOption} onSelect={e=>{const p=trend.series[e.seriesIndex],m=trend.months[e.dataIndex]; if(p&&m) drill(series,shown.groups.findIndex(g=>g.group===p.name),m);}} />
            </ChartFrame>
          )}
          {picked && <VisualDetails key={JSON.stringify(picked.point)} root={picked.root} initial={picked.point} onClose={()=>setFocus(null)} />}
        </div>
      )}
    </div>
  );
}

export default function Page() {
  return <Suspense><Compare /></Suspense>;
}
