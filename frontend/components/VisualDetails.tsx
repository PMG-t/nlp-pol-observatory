"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ChevronRight, Filter, RotateCcw, X, ChartNoAxesCombined } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, type Schemas } from "@/lib/client";
import type { Spec } from "@/lib/analysis";
import { fmt } from "@/lib/format";
import { scopedSpec, type VisualPoint } from "@/lib/visual-selection";
import PostList from "./PostList";
import PostPanel from "./PostPanel";
import VisualChart from "./VisualChart";
import SaveAnalysis from "./SaveAnalysis";
import { reopenHref, specFilters } from "@/lib/analyses";
import Link from "next/link";

const SIZE = 10;

type Props = {
  root: Spec;
  initial: VisualPoint;
  onClose: () => void;
  onApply?: (points: VisualPoint[]) => boolean;
};

/** A single shared scope drives all linked detail charts. Selections are local until explicitly applied. */
export default function VisualDetails({ root, initial, onClose, onApply }: Props) {
  const container = useRef<HTMLElement>(null);
  useEffect(() => { container.current?.scrollIntoView({ block: "start", behavior: "instant" }); }, []);
  const [path, setPath] = useState<VisualPoint[]>([initial]);
  const [showPosts, setShowPosts] = useState(false);
  const [page, setPage] = useState(1);
  const [post, setPost] = useState<string | null>(null);
  const [applyError, setApplyError] = useState(false);
  const [measure, setMeasure] = useState<"posts" | "comments">("posts");
  const selections = useMemo(() => path.flatMap(p => p.selection), [path]);
  const scope = useMemo(() => scopedSpec(root, selections, "party"), [root, selections]);
  const taken = new Set([...(scope.within ?? [])].map(s => s.dimension));
  const available = (["month", "topic", "party", "profile", "sentiment", "hate_label"] as Spec["group_by"][]).filter(d => !taken.has(d));
  const [dimension, setDimension] = useState<Spec["group_by"]>("topic");
  const secondary = available.includes(dimension) && dimension !== available[0] ? dimension : available[1];
  const dimensions = available[0] ? [available[0], ...(secondary ? [secondary] : [])] : [];
  const currentSpec = { ...scope, group_by: dimensions[0] ?? "month", metric: measure };
  const detail = useQuery({
    queryKey: ["visual-evidence", scope, page],
    queryFn: ({ signal }) => api<Schemas["PointPosts"]>("/query/posts", undefined, signal, "POST", { spec: scope, selection: [], page, size: SIZE }),
    staleTime: Infinity, retry: false,
  });
  const changePath = (next: VisualPoint[]) => { setPath(next); setPage(1); setPost(null); setApplyError(false); };
  return (
    <section ref={container} className="panel stack border-accent! scroll-mt-20" aria-label="Approfondimento visuale">
      <header className="flex flex-wrap justify-between items-start gap-2">
        <div className="stack min-w-0">
          <h2>Approfondimento visuale</h2>
          <p className="meta">Perimetro del dettaglio (distinto dai grafici di partenza) · {detail.data ? `${fmt.int(detail.data.total)} post` : "calcolo del perimetro…"}</p>
        </div>
        <button className="btn btn-ghost" onClick={onClose}><X size={15} aria-hidden /> Chiudi dettaglio</button>
      </header>
      <div className="flex flex-wrap gap-1 items-center" aria-label="Percorso selezioni">
        {path.map((p, i) => <span key={i} className="flex items-center gap-1"><ChevronRight size={14} aria-hidden /><button className="btn" aria-pressed={i === path.length - 1} onClick={() => changePath(path.slice(0, i+1))}>{p.label}</button></span>)}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" disabled={path.length === 1} onClick={() => changePath(path.slice(0, -1))}><ArrowLeft size={14} aria-hidden /> Indietro</button>
        <button className="btn" disabled={path.length === 1} onClick={() => changePath([initial])}><RotateCcw size={14} aria-hidden /> Selezione iniziale</button>
        {onApply && <button className="btn" onClick={() => setApplyError(!onApply(path))}><Filter size={14} aria-hidden /> Filtra pagina</button>}
        <select className="control" aria-label="Seconda dimensione" value={secondary ?? ""} onChange={e=>setDimension(e.target.value as Spec["group_by"])}>{available.slice(1).map(d=><option key={d} value={d}>{{month:"Mese",year:"Anno",party:"Partito",profile:"Profilo",topic:"Tema legacy",sentiment:"Tono legacy",hate_label:"Discorso d’odio legacy"}[d]}</option>)}</select>
        <select className="control" aria-label="Misura del dettaglio" value={measure} onChange={e=>setMeasure(e.target.value as typeof measure)}><option value="posts">Post</option><option value="comments">Commenti dichiarati</option></select>
        <SaveAnalysis kind="query" filters={specFilters({ kind: "query", filters: scope.filters ?? {} })} query={currentSpec} suggestedTitle={`Dettaglio: ${path.map(p => p.label).join(" / ")}`} />
        <Link className="btn" href={reopenHref({kind:"query", filters:scope.filters ?? {}, query:currentSpec})}><ChartNoAxesCombined size={14} aria-hidden /> Apri in Analizza</Link>
        <button className="btn btn-primary" aria-expanded={showPosts} onClick={() => setShowPosts(!showPosts)}>{showPosts ? "Nascondi post" : "Mostra i post"}</button>
      </div>
      {applyError && <p className="warn">Questa combinazione non è rappresentabile dai filtri della pagina senza cambiare il perimetro. Resta attiva nei grafici collegati e può essere salvata.</p>}
      {root.metric?.endsWith("_share") && <p className="meta">Il dettaglio riguarda i post del numeratore della quota selezionata, non tutti i post del denominatore.</p>}
      {detail.error && <p className="warn" role="alert">{detail.error.message}</p>}
      {showPosts && detail.data && <div className="stack">
        <PostList items={detail.data.items} selected={post} onSelect={setPost} />
        <div className="flex items-center gap-2"><button className="btn" disabled={page === 1} onClick={() => {setPage(page-1);setPost(null);}}>Precedente</button><span className="meta">Pagina {page} di {Math.max(1, Math.ceil(detail.data.total/SIZE))}</span><button className="btn" disabled={page*SIZE>=detail.data.total} onClick={() => {setPage(page+1);setPost(null);}}>Successiva</button></div>
      </div>}
      {post && <PostPanel id={post} onClose={() => setPost(null)} />}
      {detail.data?.total === 0 ? <p>Nessun post in questo perimetro.</p> : <div className="grid gap-3 xl:grid-cols-2">
        {dimensions.map(dimension => <VisualChart key={dimension} inLinkedGroup spec={scopedSpec(root,selections,dimension,measure)} onPoint={(scope.within?.length ?? 0) >= 12 ? undefined : event => {
          if ((scope.within?.length ?? 0) + event.selection.length <= 12) changePath([...path, event]);
        }} />)}
      </div>}
    </section>
  );
}
