"use client";

import { useQuery, useMutation } from "@tanstack/react-query";
import { ArrowDownRight, ChartNoAxesCombined, CircleHelp, Compass, Filter, Layers, Search, X } from "lucide-react";
import Link from "next/link";
import { Suspense, useEffect, useMemo, useState } from "react";
import { apiFilters } from "@/lib/analyses";
import { api, type Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";
import { fmt } from "@/lib/format";
import { useUrlState } from "@/lib/url-state";
import { useData } from "@/app/providers";
import AtlasVisual, { clusterColor, viewDescriptions, type AtlasColor, type AtlasView } from "@/components/AtlasVisual";
import PostPanel from "@/components/PostPanel";
import { Party } from "@/components/PostList";

const views:{id:AtlasView;label:string}[]=[
  {id:"map",label:"Mappa"},{id:"treemap",label:"Sottotemi"},{id:"network",label:"Relazioni"},
  {id:"matrix",label:"Similarità"},{id:"sankey",label:"Flussi"},{id:"timeline",label:"Evoluzione"}
];
type Layer=NonNullable<Schemas["AtlasQuery"]["layer"]>;
type Constraint=Schemas["AtlasConstraint"];
const levels:{id:Layer;label:string;description:string;transfer:string}[]=[
  {id:"caption_sample",label:"Caption · campione",description:"5.000 caption canoniche per hash deterministico",transfer:"178 MB"},
  {id:"caption_full",label:"Caption · integrale",description:"Tutte le caption canoniche con un vettore valido",transfer:"178 MB"},
  {id:"sentences",label:"Frasi",description:"Baricentro delle frasi di ciascun post",transfer:"957 MB"},
  {id:"keyphrases",label:"Concetti dei post",description:"Baricentro delle keyphrase di ciascun post",transfer:"2,0 GB"},
  {id:"comments",label:"Reazioni",description:"Baricentro dei commenti, con soglia di privacy",transfer:"550 MB + 101 MB"},
  {id:"comment_keyphrases",label:"Concetti delle reazioni",description:"Baricentro delle keyphrase dei commenti, con soglia di privacy",transfer:"2,9 GB + 101 MB"},
];
const labelOf=(layer:Layer)=>levels.find(x=>x.id===layer)?.label??layer;
function Atlas() {
  const {filters,setFilters,replace,search,setParam}=useUrlState();
  const [view,setView]=useState<AtlasView>("map");
  const [second,setSecond]=useState<AtlasView|"none">("treemap");
  const [matrixMode,setMatrixMode]=useState<"party"|"profile">("party");
  const [color,setColor]=useState<AtlasColor>("cluster");
  const [brushActive,setBrushActive]=useState(false);
  const [rectangle,setRectangle]=useState<number[]|null>(null);
  const [constraints,setConstraints]=useState<(Constraint&{label:string})[]>([]);
  const [focus,setFocus]=useState<string|null>(null);
  const [post,setPost]=useState<string|null>(null);
  const [page,setPage]=useState(1);
  const [text,setText]=useState(filters.q);
  const [panel,setPanel]=useState<"themes"|"people"|"evidence">("themes");
  const [advanced,setAdvanced]=useState(false);
  const [levelOpen,setLevelOpen]=useState(false);
  const layer:Layer=levels.find(l=>l.id===search.get("layer"))?.id??"caption_sample";
  const level=levels.find(l=>l.id===layer)!;
  const clusterRaw=search.get("cluster"),subRaw=search.get("subcluster");
  const cluster=clusterRaw!==null&&/^-?\d+$/.test(clusterRaw)?Number(clusterRaw):null;
  const subcluster=subRaw!==null&&/^\d+$/.test(subRaw)?Number(subRaw):null;
  const filterKey=filterParams(filters).toString();
  useEffect(()=>{setText(filters.q);setPage(1);setFocus(null);setPost(null);},[filterKey,cluster,subcluster,layer,filters.q,rectangle,constraints]);
  const status=useQuery({queryKey:["atlas-status",layer],queryFn:({signal})=>api<Schemas["AtlasStatus"]>("/semantic/atlas/status",new URLSearchParams({layer}),signal),
    refetchInterval:q=>q.state.data?.state==="loading"?1200:false,retry:false});
  const start=useMutation({mutationFn:(selected:Layer)=>api<Schemas["AtlasStatus"]>("/semantic/atlas/start",new URLSearchParams({layer:selected}),undefined,"POST"),onSuccess:()=>status.refetch()});
  useEffect(()=>{if(status.data?.state==="idle"&&status.data.cached&&!start.isPending&&!start.isError)start.mutate(layer);},[status.data?.state,status.data?.cached,start.isPending,start.isError,layer]);
  const request=useMemo(()=>({filters:apiFilters(filters),layer,cluster,subcluster,rectangle,constraints:constraints.map(({label,...c})=>c)}),[filters,layer,cluster,subcluster,rectangle,constraints]);
  const result=useQuery({queryKey:["atlas-query",request], queryFn:({signal})=>api<Schemas["AtlasResult"]>("/semantic/atlas/query",undefined,signal,"POST",request),
    enabled:status.data?.state==="ready",staleTime:Infinity,retry:false});
  const data=result.data;
  const evidenceQuery=useQuery({queryKey:["atlas-evidence",request,focus,page],queryFn:({signal})=>api<Schemas["AtlasResult"]>("/semantic/atlas/query",undefined,signal,"POST",{...request,focus,page}),
    enabled:!!data && (focus!==null||page!==1),staleTime:Infinity,retry:false});
  const evidenceData=focus!==null||page!==1?evidenceQuery.data:data;
  const {data:facets}=useData<Schemas["Facets"]>("/facets");
  const people=data?.profiles??[];
  const parties=(data?.parties??[]).map(p=>[p.party,p.count] as const);
  function resetFocus(){setFocus(null);setPost(null);setPage(1);}
  function chooseCluster(id:number,sub?:number){
    const params=new URLSearchParams(window.location.search);
    params.set("cluster",String(id));if(sub===undefined)params.delete("subcluster");else params.set("subcluster",String(sub));
    replace(params);resetFocus();setPanel("themes");
  }
  function chooseChart(selection:{cluster?:number;subcluster?:number;parties?:string[];profiles?:string[];month?:string}){
    if(selection.parties)setFilters({party:selection.parties,profile:[]});
    if(selection.profiles)setFilters({profile:selection.profiles});
    if(selection.month){
      const [y,m]=selection.month.split("-").map(Number);
      const last=new Date(Date.UTC(y,m,0)).getUTCDate();
      setFilters({date_from:selection.month+"-01",date_to:selection.month+"-"+String(last).padStart(2,"0")});
    }
    if(selection.cluster!==undefined)chooseCluster(selection.cluster,selection.subcluster);
    resetFocus();
  }
  function choosePoint(id:string){setFocus(id);setPage(1);setPanel("evidence");}
  function chooseRegion(range:number[]){setBrushActive(false);setRectangle(range);resetFocus();setPanel("themes");}
  function switchLayer(next:Layer,keep:boolean){
    if(next===layer)return;
    if(keep&&(cluster!==null||subcluster!==null||rectangle)){
      setConstraints(prev=>[...prev.filter(c=>c.layer!==layer),{layer,cluster,subcluster,rectangle,label:currentCluster?.label??labelOf(layer)}]);
    }
    const params=new URLSearchParams(window.location.search);
    params.set("layer",next);params.delete("cluster");params.delete("subcluster");replace(params);
    setRectangle(null);setBrushActive(false);resetFocus();start.reset();setLevelOpen(false);
  }
  function clear(){setBrushActive(false);replace(new URLSearchParams({layer}));setRectangle(null);setConstraints([]);resetFocus();}
  const currentCluster=data?.clusters.find(c=>c.id===cluster);
  const currentSub=data?.subclusters.find(c=>c.id===subcluster);
  const focused=data?.points.find(p=>p.id===focus);
  return <div className="stack">
    <header className="flex flex-wrap justify-between gap-3 items-end">
      <div><h1>Semantic Explorer</h1><p className="meta mt-1">Esplora temi, concetti e reazioni attraverso gli embedding pubblicati da NLP-POL.</p></div>
      <Link className="btn" href={`/concepts?${filterKey}`}>Concept Explorer <ArrowDownRight size={13}/></Link><Link className="btn btn-ghost" href={`/statistics?${filterKey}`}><ChartNoAxesCombined size={15}/> Statistiche del corpus <ArrowDownRight size={13}/></Link>
    </header>
    <section className="panel !p-3">
      <div className="flex flex-wrap gap-2 items-center">
        <Layers size={17} className="text-accent"/><strong>Livello semantico</strong>
        <button className="btn" aria-expanded={levelOpen} onClick={()=>setLevelOpen(!levelOpen)}>{level.label} ▾</button>
        <span className="meta">{level.description}</span>
        {data&&<span className="meta ml-auto">{fmt.int(data.atlas_count)} post indicizzati · {fmt.int(data.source_rows)} vettori utilizzati</span>}
      </div>
      {levelOpen&&<div className="grid gap-2 mt-3 sm:grid-cols-2 lg:grid-cols-3">
        {levels.map(l=><div key={l.id} className={`border rounded p-3 ${layer===l.id?"border-accent":"border-line"}`}>
          <button className="text-left w-full font-medium hover:text-accent" onClick={()=>switchLayer(l.id,true)}>{l.label}</button>
          <p className="meta mt-1">{l.description} · fino a {l.transfer} alla prima lettura</p>
          {layer!==l.id&&(cluster!==null||rectangle)&&<button className="link text-xs mt-1" onClick={()=>switchLayer(l.id,false)}>Apri senza mantenere tema/area</button>}
        </div>)}
        <p className="meta sm:col-span-2 lg:col-span-3">Cambiare livello mantiene i filtri anagrafici e, per impostazione predefinita, i post del tema o dell’area selezionata. Gli spazi vettoriali non vengono combinati.</p>
      </div>}
    </section>
    <section className="panel !p-3 stack" aria-label="Perimetro condiviso">
      <div className="flex flex-wrap gap-2 items-center">
        <span className="font-semibold flex items-center gap-1"><Filter size={15}/> Perimetro</span>
        <select className="control max-w-full" aria-label="Partito" value="" onChange={e=>{if(e.target.value){setFilters({party:[...filters.party,e.target.value],profile:[]});resetFocus();}}}>
          <option value="">{filters.party.length?"+ Aggiungi partito":"Tutti i partiti · seleziona"}</option>{facets?.parties.filter(p=>!filters.party.includes(p.party)).map(p=><option key={p.party} value={p.party}>{p.party}</option>)}
        </select>
        <select className="control max-w-full" aria-label="Profilo" value={filters.profile[0]??""} onChange={e=>{setFilters({profile:e.target.value?[e.target.value]:[]});resetFocus();}}>
          <option value="">Tutti i profili</option>
          {filters.profile.length>0&&!people.some(p=>p.id===filters.profile[0])&&<option value={filters.profile[0]}>Profilo selezionato</option>}
          {people.map(p=><option key={p.id} value={p.id}>{p.name} · {p.party}</option>)}
        </select>
        <button className="btn" aria-expanded={advanced} onClick={()=>setAdvanced(!advanced)}>Periodo e testo</button>
        <button className="btn btn-ghost ml-auto" onClick={clear}>Azzera</button>
      </div>
      {advanced&&<div className="flex flex-wrap items-end gap-2">
        <label className="meta flex flex-col gap-1">Dal<input type="date" className="control" value={filters.date_from} max={filters.date_to||undefined} onChange={e=>setFilters({date_from:e.target.value})}/></label>
        <label className="meta flex flex-col gap-1">Al<input type="date" className="control" value={filters.date_to} min={filters.date_from||undefined} onChange={e=>setFilters({date_to:e.target.value})}/></label>
        <form className="flex flex-1 min-w-0 gap-1" onSubmit={e=>{e.preventDefault();setFilters({q:text.trim()});}}>
          <input className="control flex-1" aria-label="Filtro testuale" placeholder="Parole nelle caption" value={text} onChange={e=>setText(e.target.value)}/>
          <button type="submit" className="btn" aria-label="Applica filtro testuale"><Search size={15}/></button>
        </form>
      </div>}
      <div className="flex flex-wrap items-center gap-2">
        {filters.party.map(p=><span className="chip" key={p}><Party name={p}/><button className="btn btn-ghost !h-6 !px-1" aria-label={`Rimuovi ${p}`} onClick={()=>setFilters({party:filters.party.filter(x=>x!==p),profile:[]})}><X size={12}/></button></span>)}
        {filters.profile.map(p=><span key={p} className="chip">{people.find(x=>x.id===p)?.name??"Profilo selezionato"}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi profilo" onClick={()=>setFilters({profile:[]})}><X size={12}/></button></span>)}
        {(filters.date_from||filters.date_to)&&<span className="chip">{filters.date_from||"inizio"} – {filters.date_to||"fine"}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi periodo" onClick={()=>setFilters({date_from:"",date_to:""})}><X size={12}/></button></span>}
        {filters.q&&<span className="chip">Testo: {filters.q}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi testo" onClick={()=>setFilters({q:""})}><X size={12}/></button></span>}
        {filters.topic.map(t=><span className="chip" key={t}>Tema legacy: {t}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi tema legacy" onClick={()=>setFilters({topic:filters.topic.filter(x=>x!==t)})}><X size={12}/></button></span>)}
        {filters.sentiment&&<span className="chip">Tono legacy: {filters.sentiment}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi tono" onClick={()=>setFilters({sentiment:""})}><X size={12}/></button></span>}
        {filters.min_comments&&<span className="chip">Commenti ≥ {filters.min_comments}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi commenti" onClick={()=>setFilters({min_comments:""})}><X size={12}/></button></span>}
        {cluster!==null&&<span className="chip">{currentCluster?.label??`Cluster ${cluster<0?"non assegnati":cluster+1}`}<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi cluster" onClick={()=>{const params=new URLSearchParams(window.location.search);params.delete("cluster");params.delete("subcluster");replace(params);}}><X size={12}/></button></span>}
        {subcluster!==null&&<span className="chip">{currentSub?.label??"Sottotema"}<button className="btn btn-ghost !h-6 !px-1" onClick={()=>setParam("subcluster",null)} aria-label="Rimuovi sottotema"><X size={12}/></button></span>}
        {rectangle&&<span className="chip">Area semantica<button className="btn btn-ghost !h-6 !px-1" aria-label="Rimuovi regione" onClick={()=>setRectangle(null)}><X size={12}/></button></span>}
        {constraints.map(c=><span className="chip" key={c.layer}>{labelOf(c.layer)}: {c.label}<button className="btn btn-ghost !h-6 !px-1" onClick={()=>setConstraints(prev=>prev.filter(x=>x.layer!==c.layer))} aria-label="Rimuovi vincolo semantico"><X size={12}/></button></span>)}
        {data&&<span className="meta ml-auto"><strong className="text-fg num">{fmt.int(data.selected_count)}</strong> post selezionati · {fmt.int(data.matched_count)} indicizzati / {fmt.int(data.population)} nel corpus</span>}
      </div>
    </section>
    {status.error&&<p className="warn">{status.error.message} <button className="link" onClick={()=>status.refetch()}>Riprova</button></p>}
    {status.data?.state!=="ready"&&<section className="panel flex flex-col items-start gap-4 py-9">
      <Compass size={34} className="text-accent"/>
      <h2>{status.data?.state==="loading"?"Costruzione della mappa semantica":status.data?.state==="error"?"Mappa non disponibile":"Costruisci la mappa semantica"}</h2>
      <p className="max-w-2xl text-muted">{level.description}. Prima costruzione: fino a {level.transfer} da Hugging Face; i file sorgente sono temporanei. Gli aggregati per post e i checkpoint restano in locale. Nessuna chiamata OpenAI.</p>
      {status.data?.state==="loading"?<><p role="status">{status.data.phase} {status.data.total>0&&`· ${status.data.done}/${status.data.total} file`}</p><progress className="w-full accent-accent max-w-lg" value={status.data.done} max={status.data.total||1}/><p className="meta">Puoi lasciare la pagina e tornare. I file campionati completati sono riutilizzati.</p></>:<><button className="btn btn-primary" disabled={!status.data||start.isPending} onClick={()=>start.mutate(layer)}>{status.data?.state==="error"?"Riprendi costruzione":"Costruisci mappa"}</button>{status.data?.error&&<p className="warn max-w-full break-words">{status.data.error}</p>}{start.error&&<p className="warn">{start.error.message}</p>}</>}
    </section>}
    {status.data?.state==="ready"&&!data&&<section className="panel" role="status">{result.error?<>{result.error.message} <button className="link" onClick={()=>result.refetch()}>Riprova</button></>:"Aggiornamento del perimetro…"}</section>}
    {data&&<>
      <div className="grid gap-3 xl:grid-cols-[minmax(0,1fr)_340px] items-start">
        <section className="panel !p-0 min-w-0 overflow-hidden">
          <div className="flex items-center flex-wrap justify-between gap-2 border-b border-line p-3">
            <div className="flex flex-wrap items-center gap-1" role="group" aria-label="Visualizzazione semantica">{views.map(({id,label})=><button key={id} className="btn !px-2" aria-pressed={view===id} onClick={()=>{setView(id);setBrushActive(false);}}>{label}</button>)}</div>
            {view==="map"&&<div className="flex flex-wrap gap-1"><button className="btn !px-2" aria-pressed={brushActive} onClick={()=>setBrushActive(!brushActive)}>{brushActive?"Annulla selezione":"Seleziona area"}</button><select className="control" aria-label="Colore dei punti" value={color} onChange={e=>setColor(e.target.value as AtlasColor)}><option value="cluster">Colore: tema</option><option value="party">Colore: partito</option><option value="subcluster">Colore: sottotema</option></select></div>}
            {(view==="matrix"||second==="matrix")&&<select className="control" aria-label="Soggetti nella matrice" value={matrixMode} onChange={e=>setMatrixMode(e.target.value as "party"|"profile")}><option value="party">Partiti</option><option value="profile">Profili · primi 20</option></select>}
          </div>
          {data.selected_count? <AtlasVisual key={view} data={data} view={view} color={color} matrixMode={matrixMode} focus={focus} brushActive={brushActive} onPoint={choosePoint} onSelect={chooseChart} onRegion={chooseRegion}/>:<div className="min-h-72 flex items-center justify-center p-5 text-muted text-center">Nessun post indicizzato in questo perimetro. Non implica assenza nel corpus.</div>}
          <div className="px-3 py-2 border-t border-line"><p className="meta">{viewDescriptions[view]} {view==="map"&&data.points.length<data.selected_count&&`Visualizzati ${fmt.int(data.points.length)} di ${fmt.int(data.selected_count)} post; gli altri grafici usano tutti i post selezionati.`}</p></div>
          <div className="border-t border-line p-3 flex flex-wrap gap-2 items-center">
            <label className="meta" htmlFor="second-chart">Vista sincronizzata</label>
            <select id="second-chart" className="control" value={second} onChange={e=>setSecond(e.target.value as AtlasView|"none")}>
              <option value="none">Nessuna</option>{views.filter(v=>v.id!=="map").map(v=><option key={v.id} value={v.id}>{v.label}</option>)}
            </select>
          </div>
          {second!=="none"&&second!==view&&data.selected_count>0&&<><AtlasVisual key={"secondary-"+second} compact data={data} view={second} color={color} matrixMode={matrixMode} focus={focus} brushActive={false} onPoint={choosePoint} onSelect={chooseChart} onRegion={chooseRegion}/><p className="meta px-3 pb-3">{viewDescriptions[second]}</p></>}
          {view==="map"&&color==="party"&&<div className="px-3 pb-3 flex flex-wrap gap-2">{parties.map(([p,n])=><button className="chip" key={p} onClick={()=>{setFilters({party:[p],profile:[]});resetFocus();}}><Party name={p}/> {n}</button>)}</div>}
        </section>
        <aside className="panel !p-0 min-w-0">
          <div className="flex border-b border-line" role="group" aria-label="Inspector">
            {([["themes","Temi"],["people","Profili"],["evidence","Evidenze"]] as const).map(([id,label])=><button key={id} className={`tab flex-1 !px-2 ${panel===id?"!border-accent !text-fg":""}`} aria-pressed={panel===id} onClick={()=>setPanel(id)}>{label}</button>)}
          </div>
          <div className="p-3 stack max-h-[550px] overflow-y-auto">
          {panel==="themes"&&<>
            <div><h2>Cluster scoperti</h2><p className="meta">{data.clusters.filter(c=>c.id!==-1).length} gruppi · termini caratteristici automatici</p></div>
            {data.clusters.map(c=><button key={c.id} aria-pressed={cluster===c.id} className={`w-full text-left rounded border p-2.5 hover:border-accent ${cluster===c.id?"border-accent bg-selection":"border-line"}`} onClick={()=>chooseCluster(c.id)}>
              <div className="flex gap-2 items-start"><span className="dot mt-1.5" style={{background:clusterColor(c.id)}}/><span className="flex-1 font-medium">{c.label}</span><span className="num text-sm">{fmt.int(c.count)}</span></div>
              {c.keywords.length>3&&<p className="meta ml-4 mt-1">{c.keywords.slice(3).join(" · ")}</p>}
              <div className="h-1 rounded bg-subtle mt-2"><div className="h-full rounded" style={{width:`${c.count/Math.max(1,data.selected_count)*100}%`,background:clusterColor(c.id)}}/></div>
            </button>)}
            {cluster!==null&&data.subclusters.length>0&&<><h2>Sottotemi</h2>{data.subclusters.map(c=><button key={c.id} aria-pressed={subcluster===c.id} className="rounded border border-line p-2 text-left hover:border-accent flex gap-2 items-center" onClick={()=>chooseCluster(c.parent,c.id)}><span className="dot" style={{background:clusterColor(c.id)}}/><span className="flex-1">{c.label}</span><span className="num">{fmt.int(c.count)}</span></button>)}</>}
          </>}
          {panel==="people"&&<><h2>Profili nel perimetro</h2><p className="meta">Affiliazione indicata dalla fonte, non storicizzata.</p>{people.map(p=><button key={p.id} className="flex gap-2 items-center text-left border-b border-line pb-2 hover:text-accent" onClick={()=>{setFilters({profile:[p.id]});resetFocus();}}><div className="flex-1"><strong>{p.name}</strong><div className="meta"><Party name={p.party}/></div></div><span className="num">{p.count}</span></button>)}</>}
          {panel==="evidence"&&<>
            <h2>{focus?"Vicini semantici":"Post nel perimetro"}</h2>
            {focus?<div className="rounded border border-accent p-2 stack"><span className="meta">Post di riferimento</span><strong>{focused?.name??"Post di riferimento"}</strong>{focused&&<Party name={focused.party}/>}<div className="flex gap-1"><button className="btn" onClick={()=>setPost(focus)}>Leggi</button><button className="btn btn-ghost" onClick={resetFocus}>Rimuovi</button></div><p className="meta">Coseno calcolato sui vettori originali, nel sottoinsieme visibile.</p></div>:<p className="meta">Prima i post più vicini ai baricentri dei cluster, poi gli altri.</p>}
            {!evidenceData&&<p className="meta">{evidenceQuery.error?.message??"Ricerca dei post…"}</p>}{evidenceData?.evidence.map(p=><article key={p.id} className="border-b border-line pb-3 stack gap-1!"><div className="flex items-start gap-2 justify-between"><strong>{p.name}</strong>{p.similarity!=null&&<span className="tag">{p.similarity.toFixed(3)}</span>}</div><div className="meta flex flex-wrap gap-2"><Party name={p.party}/> {fmt.date(p.published_at)}</div><button className="text-left text-sm line-clamp-4 leading-relaxed hover:text-accent" onClick={()=>setPost(p.id)}>{p.snippet.map(s=>s.text).join("")||"Nessun testo"}</button><div className="flex gap-2"><button className="link text-xs" onClick={()=>setPost(p.id)}>Apri post</button><button className="link text-xs" onClick={()=>choosePoint(p.id)}>Cerca simili</button></div></article>)}
            <div className="flex justify-between gap-2 items-center"><button className="btn" disabled={page<=1} onClick={()=>setPage(page-1)}>Indietro</button><span className="meta">{page}/{Math.max(1,Math.ceil((evidenceData?.evidence_total??0)/10))}</span><button className="btn" disabled={!evidenceData||page*10>=evidenceData.evidence_total} onClick={()=>setPage(page+1)}>Avanti</button></div>
          </>}
          </div>
          <div className="border-t border-line p-3 meta flex gap-2"><Layers size={15} className="shrink-0"/> Tutti i pannelli usano la stessa selezione.</div>
        </aside>
      </div>
      <details className="panel !p-3">
        <summary className="cursor-pointer flex items-center gap-2 font-medium"><CircleHelp size={16}/> Metodo e copertura <span className="meta ml-auto">{data.model.split("/").pop()} · {data.dimensions} dimensioni</span></summary>
        <div className="stack mt-3 text-sm text-muted">
          <p>Fonte: embedding NLP-POL · {labelOf(data.layer)}, snapshot <code>{data.embedding_snapshot.slice(0,12)}</code>, versione vettori {data.dataset_version}. Mappa {data.atlas_id}, seed {data.seed}. {fmt.int(data.atlas_count)} vettori validi su {fmt.int(data.candidate_count)} post canonici candidati. I filtri non ricalcolano la proiezione.</p>
          <p>{data.layer==="caption_sample"?"UMAP 10D, HDBSCAN e raffinamento K-means; campione deterministico, non misura di prevalenza.":"Vettori unitari aggregati e normalizzati per post, senza mescolare modello, versione o dimensioni. Per oltre 5.000 post: UMAP addestrato su 5.000 ancore e trasformazione degli altri; MiniBatch K-means su tutti i vettori. Per livelli più piccoli: UMAP e HDBSCAN con raffinamento."} Sottotemi K-means sui vettori originali. Etichette TF-IDF delle caption associate; nel livello concetti dei post i temi principali usano le keyphrase pubblicate. Mai parole dei commentatori. I cluster sono esplorativi, le distanze 2D distorte, la similarità non è accordo ideologico.</p>
          <p>{data.layer==="comments"||data.layer==="comment_keyphrases"?"Reazioni aggregate per post. Inclusi solo post con almeno cinque commenti distinti nello stesso shard (soglia conservativa); per le keyphrase il baricentro pesa ogni frase chiave valida. Non rappresenta l’opinione pubblica.":"Affiliazione da snapshot della fonte, non storicizzata."} {data.other_space_rows>0&&`${fmt.int(data.other_space_rows)} vettori di altri spazi esclusi.`}</p>
        </div>
      </details>
      <div className="flex gap-3 flex-wrap items-center"><Link className="btn" href={`/explore?${filterKey}`}>Esplora tutti i post dei filtri anagrafici e testuali</Link><Link className="btn" href={`/analyze?${filterKey}`}>Analisi statistiche avanzate</Link>{(cluster!==null||rectangle||constraints.length>0)&&<span className="meta">I collegamenti al corpus non trasferiscono i vincoli semantici.</span>}</div>
    </>}
    {post&&<PostPanel id={post} onClose={()=>setPost(null)}/>}
  </div>;
}
export default function Page(){return <Suspense><Atlas/></Suspense>;}
