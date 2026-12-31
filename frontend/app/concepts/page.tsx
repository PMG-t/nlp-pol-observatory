"use client";

import {useEffect,useMemo,useState,Suspense} from "react";
import {useMutation,useQuery} from "@tanstack/react-query";
import {ArrowLeft,ArrowUpRight,Filter,GitFork,Search,X,Pin} from "lucide-react";
import Link from "next/link";
import {api,type Schemas} from "@/lib/client";
import {apiFilters} from "@/lib/analyses";
import {useUrlState} from "@/lib/url-state";
import {filterParams} from "@/lib/filters";
import {fmt} from "@/lib/format";
import FilterBar from "@/components/FilterBar";
import PostPanel from "@/components/PostPanel";
import {Party} from "@/components/PostList";
import {ConceptGraph,ContextMatrix,dimensionLabels,type Dimension,type GraphColor,type Relation} from "@/components/ConceptVisuals";

type Query=Schemas["ConceptQuery"];
type Mode=NonNullable<Query["mode"]>;
type Kind=NonNullable<Query["evidence_kind"]>;
type Word=NonNullable<Query["saliency_filter"]>;
type PinType=Schemas["ConceptPin"]&{label:string};
type Group=Schemas["ConceptGroup"];
type Evidence=Schemas["ConceptEvidence"];
type Panel="sentences"|"keyphrases"|"related"|"cooccurring";
const kindLabel=(k:string)=>k==="keyphrase"?"Keyphrase":"Frase";
const sv=(n:number)=>n.toFixed(3);
const short=(s:string,n=70)=>s.length>n?s.slice(0,n)+"…":s;
const paramMode=(s:string|null):Mode=>s==="full"?"full":"preview";
function LabelChips({sentiment,hate}:{sentiment:string|null;hate:string|null}){
 return <span className="flex flex-wrap gap-1"><span className="tag" title="Classificazione sentiment del post">Sentiment: {sentiment?dimensionLabels("sentiment")[sentiment]??sentiment:"n.d."}</span><span className="tag" title="Classificazione hate speech del post">Hate speech: {hate?dimensionLabels("hate")[hate]??hate:"n.d."}</span></span>;
}

function EvidenceText({unit,dimension}:{unit:Evidence;dimension:"sentiment"|"hate_speech"}){
 const words=new Map((unit.saliency[dimension]??[]).filter(s=>s.in_unit).map(s=>[s.term.normalize("NFC").toLocaleLowerCase("it"),s.score]));
 return <p className="prose-serif leading-relaxed break-words">{unit.text.split(/([\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)?)/u).map((part,i)=>{
   const score=words.get(part.normalize("NFC").toLocaleLowerCase("it"));
   return score===undefined?<span key={i}>{part}</span>:<mark key={i} style={{background:"rgba(183,139,65,.23)",color:"inherit",borderBottom:"1px solid #b58a43"}} title={`Saliency del post: ${sv(score)}`}>{part}</mark>;
 })}</p>;
}
function EvidenceCard({unit,dimension,onNavigate,onOpen,onAuthor,onWord}:{unit:Evidence;dimension:"sentiment"|"hate_speech";onNavigate:(id:string,text:string)=>void;onOpen:()=>void;onAuthor:()=>void;onWord:(word:Word)=>void}){
 const [expanded,setExpanded]=useState(false);
 const words=(unit.saliency[dimension]??[]).filter(w=>w.in_unit);
 return <article className="border-b border-line pb-3 stack !gap-2">
   <div className="flex flex-wrap justify-between gap-1 items-start"><button className="font-semibold link text-left" onClick={onAuthor}>{unit.name}</button><span className="tag num" title="Coseno nello spazio vettoriale originale">{sv(unit.similarity)}{!unit.semantic_match?" · contesto":""}</span></div>
   <div className="meta flex gap-2 flex-wrap"><Party name={unit.party}/>{unit.date&&fmt.date(unit.date)}{unit.position!==null&&<span>Frase #{unit.position}</span>}</div>
   <EvidenceText unit={unit} dimension={dimension}/><LabelChips sentiment={unit.sentiment} hate={unit.hate}/>
   <div className="flex flex-wrap gap-1">{words.slice(0,8).map(w=><button key={w.term} className="chip text-xs" onClick={()=>onWord({source:"post",kind:dimension,term:w.term})} title="Filtra tutti i post con questa saliency">{w.term} · {sv(w.score)}</button>)}</div>
   <div className="flex flex-wrap gap-2"><button className="link text-xs" onClick={()=>onNavigate(unit.id,unit.text)}>Esplora questa {kindLabel(unit.kind).toLowerCase()}</button><button className="link text-xs" onClick={onOpen}>Post originale <ArrowUpRight size={11} className="inline"/></button><button className="link text-xs" onClick={()=>setExpanded(!expanded)}>{expanded?"Riduci":"Punteggi e saliency"}</button></div>
   {expanded&&<div className="rounded border border-line p-2 text-xs stack"><p className="meta">Punteggi della caption originale, non della singola unità.</p>{Object.entries(unit.sentiment_scores).map(([k,v])=><p key={k}>{dimensionLabels("sentiment")[k]}: {v==null?"n.d.":sv(v)}</p>)}{Object.entries(unit.hate_scores).map(([k,v])=><p key={k}>{dimensionLabels("hate")[k]}: {v==null?"n.d.":sv(v)}</p>)}<p className="meta">Saliency del post ({dimension==="sentiment"?"sentiment":"hate speech"}):</p><div className="flex flex-wrap gap-1">{(unit.saliency[dimension]??[]).map(w=><button key={w.term} className="chip" onClick={()=>onWord({source:"post",kind:dimension,term:w.term})}>{w.term} · {sv(w.score)}</button>)}</div></div>}
 </article>;
}
function ConceptExplorer(){
 const {filters,setFilters,replace,search,setParam}=useUrlState();
 const mode=paramMode(search.get("mode"));
 const anchor=search.get("anchor");
 const hate=(search.get("hate")||null) as Query["hate"];
 const [text,setText]=useState(search.get("term")??"");
 const [term,setTerm]=useState(search.get("term")??"");
 const [searchKind,setSearchKind]=useState<Kind>("keyphrase");
 const [threshold,setThreshold]=useState(.65),[draft,setDraft]=useState(.65);
 const [exact,setExact]=useState(false);
 const [pins,setPins]=useState<PinType[]>([]);
 const [keep,setKeep]=useState(false);
 const [trail,setTrail]=useState<{id:string;text:string}[]>([]);
 const [word,setWord]=useState<Word|null>(null);
 const [panel,setPanel]=useState<Panel>("sentences");
 const [evidenceScope,setEvidenceScope]=useState<"similar"|"context">("context");
 const [relation,setRelation]=useState<Relation>("both");
 const [layout,setLayout]=useState<"radial"|"local">("radial");
 const [color,setColor]=useState<GraphColor>("relation");
 const [dimension,setDimension]=useState<Dimension>("sentiment");
 const [subject,setSubject]=useState<"parties"|"authors">("parties");
 const [saliencySort,setSaliencySort]=useState<"posts"|"mean_abs">("posts");
 const [saliencyKind,setSaliencyKind]=useState<"sentiment"|"hate_speech">("sentiment");
 const [saliencySource,setSaliencySource]=useState<"post"|"comments">("post");
 const [page,setPage]=useState(1);
 const [post,setPost]=useState<string|null>(null);
 const [searchOpen,setSearchOpen]=useState(!anchor);
 const [filtersOpen,setFiltersOpen]=useState(false);
 const filterKey=filterParams(filters).toString();
 const params=new URLSearchParams({mode});
 const status=useQuery({queryKey:["concept-status",mode],queryFn:({signal})=>api<Schemas["ConceptStatus"]>("/concepts/status",params,signal),refetchInterval:q=>q.state.data?.state==="loading"?1000:false,retry:false});
 const start=useMutation({mutationFn:(m:Mode)=>api<Schemas["ConceptStatus"]>("/concepts/start",new URLSearchParams({mode:m}),undefined,"POST"),onSuccess:()=>status.refetch()});
 useEffect(()=>{if(status.data?.state==="idle"&&status.data.cached&&!start.isPending&&!start.isError)start.mutate(mode);},[status.data?.state,status.data?.cached,start.isPending,start.isError,mode]);
 const commentStatus=useQuery({queryKey:["concept-comment-status"],queryFn:({signal})=>api<Schemas["JobStatus"]>("/concepts/comment-saliency/status",undefined,signal),refetchInterval:q=>q.state.data?.state==="loading"?1200:false,retry:false});
 const commentStart=useMutation({mutationFn:()=>api<Schemas["JobStatus"]>("/concepts/comment-saliency/start",undefined,undefined,"POST"),onSuccess:()=>commentStatus.refetch()});
 useEffect(()=>{if(saliencySource==="comments"&&commentStatus.data?.cached&&commentStatus.data.state==="idle"&&!commentStart.isPending&&!commentStart.isError)commentStart.mutate();},[saliencySource,commentStatus.data?.cached,commentStatus.data?.state,commentStart.isPending,commentStart.isError]);
 const hits=useQuery({queryKey:["concept-search",mode,filterKey,term,searchKind],queryFn:({signal})=>api<Schemas["ConceptHit"][]>("/concepts/search",undefined,signal,"POST",{mode,filters:apiFilters(filters),q:term,kind:searchKind}),enabled:status.data?.state==="ready"&&searchOpen,retry:false,staleTime:60000});
 const evidenceKind:Kind=panel==="keyphrases"?"keyphrase":"sentence";
 const request=useMemo(()=>({mode,filters:apiFilters(filters),anchor,threshold,exact,pins:pins.map(({label,...p})=>p),hate,saliency_filter:word,evidence_kind:evidenceKind,evidence_scope:evidenceScope,page}),[mode,filters,anchor,threshold,exact,pins,hate,word,evidenceKind,evidenceScope,page]);
 const result=useQuery({queryKey:["concept-result",request,commentStatus.data?.state],queryFn:({signal})=>api<Schemas["ConceptResult"]>("/concepts/query",undefined,signal,"POST",request),enabled:status.data?.state==="ready"&&!!anchor,retry:false,staleTime:60000});
 const data=result.data;
 useEffect(()=>setPage(1),[anchor,threshold,exact,pins,filterKey,hate,word,panel,evidenceScope]);
 function navigate(id:string,label:string){
   if(anchor===id)return;
   if(keep&&data&&pins.length<8)setPins(p=>[...p,{anchor:data.anchor.id,threshold,exact,label:data.anchor.text}]);
   setTrail(t=>[...t,{id,text:label}]);setParam("anchor",id);setPage(1);setSearchOpen(false);
 }
 function back(){
   if(trail.length<2){setParam("anchor",null);setSearchOpen(true);setTrail([]);return;}
   const next=trail.slice(0,-1);setTrail(next);setParam("anchor",next[next.length-1].id);setPage(1);
 }
 function switchMode(next:Mode){
   const p=new URLSearchParams(window.location.search);p.set("mode",next);
   // Full mode contains the preview shards at the same occurrence IDs;
   // going back to preview may invalidate other anchors.
   if(next==="preview"){p.delete("anchor");setTrail([]);setPins([]);setSearchOpen(true);}
   replace(p);start.reset();setPage(1);
 }
 function clearFilters(){
   const p=new URLSearchParams({mode});if(anchor)p.set("anchor",anchor);replace(p);setPins([]);setWord(null);
 }
 function selectSubject(id:string,label:string){
   if(subject==="parties")setFilters({party:[id],profile:[],...(dimension==="sentiment"?{sentiment:label}:{})});
   else setFilters({profile:[id],...(dimension==="sentiment"?{sentiment:label}:{})});
   if(dimension==="hate")setParam("hate",label);
   setPage(1);
 }
 const list=panel==="related"?data?.related:panel==="cooccurring"?data?.cooccurring:undefined;
 const saliencyKey=saliencySource+"_"+saliencyKind;
 const saliency=useMemo(()=>[...(data?.saliency[saliencyKey]??[])].sort((a,b)=>b[saliencySort]-a[saliencySort]||b.posts-a.posts).slice(0,50),[data,saliencyKey,saliencySort]);
 const coverage=data?.saliency_coverage[saliencyKey]??0;
 const displayKind=saliencyKind;
 function groupRow(g:Group){
   return <div key={g.id} className="rounded border border-line p-2.5 stack !gap-1">
     <button className="w-full text-left hover:text-accent" onClick={()=>navigate(g.id,g.text)}><div className="flex gap-2 justify-between"><strong>{g.text}</strong><span className="num text-sm">{g.posts}</span></div></button>
     <div className="meta">Coseno {sv(g.similarity)} · {fmt.int(g.occurrences)} occorrenze</div>
     <div className="meta flex flex-wrap gap-x-2">Sentiment: {Object.entries(g.sentiment).filter(([,n])=>n>0).map(([k,n])=><span key={k}>{dimensionLabels("sentiment")[k]} {n}</span>)}</div>
     <div className="meta flex flex-wrap gap-x-2">Hate speech: {Object.entries(g.hate).filter(([,n])=>n>0).map(([k,n])=><span key={k}>{dimensionLabels("hate")[k]} {n}</span>)}</div>
     <button className="link text-xs self-start" onClick={()=>{navigate(g.id,g.text);setExact(true);setPanel("keyphrases");}}>Autori e occorrenze identiche</button>
   </div>;
 }
 return <div className="stack">
   <header className="flex flex-wrap justify-between gap-3 items-end"><div><h1>Concept Explorer</h1><p className="meta mt-1">Parti dalle parole, segui i concetti e confronta i contesti in cui vengono usati.</p></div><Link href={`/?${filterKey}`} className="btn btn-ghost">Atlante dei post <ArrowUpRight size={14}/></Link></header>
   <section className="panel !p-3 flex flex-wrap gap-3 items-center">
     <GitFork size={16} className="text-accent"/><strong>Indice semantico</strong>
     <select className="control" aria-label="Copertura indice" value={mode} onChange={e=>switchMode(e.target.value as Mode)}><option value="preview">Anteprima · primi shard</option><option value="full">Integrale · tutti gli shard</option></select>
     <span className="meta">{status.data?.state==="ready"?`${fmt.int(status.data.keyphrases)} keyphrase · ${fmt.int(status.data.sentences)} frasi · ${fmt.int(status.data.indexed_posts)} post`:"Vettori pubblicati da NLP-POL"}</span>
   </section>
   {status.data?.state!=="ready"?<section className="panel stack">
     <h2>{status.data?.state==="loading"?"Costruzione indice":status.data?.state==="error"?"Indice non disponibile":"Costruisci l’indice delle singole unità"}</h2>
     <p className="text-muted">{mode==="preview"?"Legge il primo shard di frasi, keyphrase e delle due saliency dei post. Copertura parziale, non campione rappresentativo.":"Legge tutti gli shard di frasi, keyphrase e saliency dei post (circa 3 GB trasferiti)."} Nessuna chiamata OpenAI. Il lavoro è riprendibile; i sorgenti temporanei vengono cancellati.</p>
     {status.data?.state==="loading"?<><p role="status">{status.data.phase} · {status.data.done}/{status.data.total} file</p><progress className="accent-accent w-full" value={status.data.done} max={status.data.total||1}/></>:<button className="btn btn-primary self-start" disabled={!status.data||start.isPending} onClick={()=>start.mutate(mode)}>{status.data?.state==="error"?"Riprendi":"Costruisci indice"}</button>}
     {(status.error||start.error||status.data?.error)&&<p className="warn">{status.error?.message??start.error?.message??status.data?.error}</p>}
   </section>:<>
   <section className="panel !p-3 stack">
     <div className="flex items-center flex-wrap gap-2"><button className="btn !px-2" onClick={()=>setSearchOpen(!searchOpen)} aria-expanded={searchOpen}><Search size={16}/> Cerca un concetto</button>
       {anchor&&<button className="btn btn-ghost" onClick={back}><ArrowLeft size={15}/> Indietro</button>}
       <button className="btn !px-2 ml-auto" onClick={()=>setFiltersOpen(!filtersOpen)} aria-expanded={filtersOpen}><Filter size={15}/> Filtri del corpus</button>
       <label className="meta flex items-center gap-1"><input type="checkbox" checked={keep} onChange={e=>setKeep(e.target.checked)}/> Mantieni contesto navigando</label>
     </div>
     {searchOpen&&<div className="stack">
       <form className="flex flex-wrap gap-2" onSubmit={e=>{e.preventDefault();setTerm(text.trim());}}>
         <input className="control flex-1 min-w-0" aria-label="Cerca concetti" placeholder="Es. immigrazione, lavoro, diritti…" value={text} onChange={e=>setText(e.target.value)}/>
         <select className="control" aria-label="Unità da cercare" value={searchKind} onChange={e=>setSearchKind(e.target.value as Kind)}><option value="keyphrase">Keyphrase</option><option value="sentence">Frasi</option></select>
         <button className="btn btn-primary" type="submit">Cerca</button>
       </form>
       <p className="meta">{term?"Corrispondenze lessicali reali; apri un risultato per navigare per coseno.":"Keyphrase più ricorrenti; per le frasi inserisci parole da cercare."}</p>
       {hits.isFetching&&<p className="meta">Ricerca…</p>}{hits.error&&<p className="warn">{hits.error.message}</p>}
       <div className="flex flex-wrap gap-1 max-h-44 overflow-y-auto">{hits.data?.map(h=><button key={h.id} className="chip max-w-full" onClick={()=>navigate(h.id,h.text)} title={h.text}><span className="truncate">{short(h.text,85)}</span><span className="meta num">{h.posts}</span></button>)}</div>
       {hits.data?.length===0&&<p className="meta">Nessuna unità corrispondente; prova una parola diversa o l’indice integrale.</p>}
     </div>}
     {filtersOpen&&<FilterBar filters={filters} onChange={setFilters} onReset={clearFilters} fields={["party","period","sentiment","q"]}/>}
     <div className="flex flex-wrap items-center gap-2">
       {filters.party.map(p=><button className="chip" key={p} onClick={()=>setFilters({party:filters.party.filter(x=>x!==p),profile:[]})}>{p}<X size={12}/></button>)}
       {filters.profile.map(p=><button className="chip" key={p} onClick={()=>setFilters({profile:filters.profile.filter(x=>x!==p)})}>{data?.authors.find(a=>a.id===p)?.name??"Profilo selezionato"}<X size={12}/></button>)}
       {filters.sentiment&&<button className="chip" onClick={()=>setFilters({sentiment:""})}>Sentiment: {dimensionLabels("sentiment")[filters.sentiment]}<X size={12}/></button>}
       {hate&&<button className="chip" onClick={()=>setParam("hate",null)}>Hate speech: {dimensionLabels("hate")[hate]}<X size={12}/></button>}
       {(filters.q||filters.date_from||filters.date_to||filters.topic.length>0||filters.min_comments)&&<span className="chip">Filtri del corpus attivi</span>}
       {word&&<button className="chip" onClick={()=>setWord(null)}>Saliency · {word.source==="post"?"post":"reazioni"} · {word.term}<X size={12}/></button>}
       {pins.map((p,i)=><button className="chip max-w-xs" key={i} onClick={()=>setPins(a=>a.filter((_,j)=>i!==j))}><Pin size={12}/><span className="truncate">{p.label}</span><X size={12}/></button>)}
       {(filterKey||hate||word||pins.length>0)&&<button className="link text-sm" onClick={clearFilters}>Azzera filtri</button>}
     </div>
     {trail.length>1&&<div className="flex flex-wrap gap-1 meta">{trail.slice(-6).map((t,i)=><button key={i} className="link" onClick={()=>{setParam("anchor",t.id);setPage(1);}}>{short(t.text,32)} {i<Math.min(5,trail.length-1)&&"›"}</button>)}</div>}
   </section>
   {anchor&&!data&&<section className="panel" role="status">{result.error?<><p className="warn">{result.error.message}</p><button className="btn" onClick={()=>result.refetch()}>Riprova</button></>:"Ricostruzione del perimetro concettuale…"}</section>}
   {data&&<>
     <section className="panel !p-3 stack">
       <div className="flex flex-wrap gap-2 items-start justify-between"><div className="min-w-0 flex-1"><span className="meta">{kindLabel(data.anchor.kind)} di riferimento</span><h2 className="break-words">{data.anchor.text}</h2></div><button className="btn" onClick={()=>setPost(data.anchor.post_id)}>Fonte dell’ancora</button></div>
       <div className="flex flex-wrap gap-x-5 gap-y-2 items-center"><span><strong className="num">{fmt.int(data.matched_posts)}</strong> post</span><span><strong className="num">{fmt.int(data.sentences)}</strong> / {fmt.int(data.context_sentences)} frasi</span><span><strong className="num">{fmt.int(data.keyphrases)}</strong> / {fmt.int(data.context_keyphrases)} keyphrase</span><span className="meta">{fmt.int(data.scope_posts)} post indicizzati nel perimetro / {fmt.int(data.population)} del corpus</span></div>
       <div className="flex flex-wrap gap-1 items-center"><span className="meta mr-1">Sentiment dei post</span>{Object.entries(data.sentiment).map(([k,n])=><button key={k} className="chip" disabled={!n} onClick={()=>setFilters({sentiment:k})}>{dimensionLabels("sentiment")[k]} <strong className="num">{n}</strong></button>)}{data.sentiment_unknown>0&&<span className="meta">n.d. {data.sentiment_unknown}</span>}</div>
       <div className="flex flex-wrap gap-1 items-center"><span className="meta mr-1">Hate speech dei post</span>{Object.entries(data.hate).map(([k,n])=><button key={k} className="chip" disabled={!n} onClick={()=>setParam("hate",k)}>{dimensionLabels("hate")[k]} <strong className="num">{n}</strong></button>)}{data.hate_unknown>0&&<span className="meta">n.d. {data.hate_unknown}</span>}</div>
       <div className="flex flex-wrap gap-3 items-center"><label className="flex gap-2 items-center text-sm">Soglia coseno <input type="range" min=".25" max=".95" step=".025" value={draft} onChange={e=>setDraft(Number(e.target.value))} aria-label="Soglia coseno"/><span className="num">{draft.toFixed(3)}</span></label><button className="btn" disabled={draft===threshold} onClick={()=>setThreshold(draft)}>Applica soglia</button><label className="flex gap-1 items-center text-sm"><input type="checkbox" checked={exact} onChange={e=>setExact(e.target.checked)}/> Solo post con unità testualmente identica</label></div>
       <p className="meta">Frasi e keyphrase: sopra soglia / tutte nei post associati. I conteggi riguardano il perimetro indicizzato e questa soglia, non la prevalenza di un concetto nell’intero corpus. Sentiment e hate speech si riferiscono al post originale.</p>
     </section>
     <div className="grid gap-3 xl:grid-cols-[minmax(0,1fr)_370px] items-start">
       <section className="panel !p-0 overflow-hidden min-w-0">
         <div className="border-b border-line p-3 flex flex-wrap items-center justify-between gap-2">
           <h2>Spazio concettuale</h2><select className="control" aria-label="Disposizione concetti" value={layout} onChange={e=>setLayout(e.target.value as "radial"|"local")}><option value="radial">Rete radiale</option><option value="local">Mappa locale (PCA)</option></select><select className="control" aria-label="Relazioni del grafo" value={relation} onChange={e=>setRelation(e.target.value as Relation)}><option value="both">Similarità e co-occorrenza</option><option value="similar">Solo similarità</option><option value="cooccurrence">Solo co-occorrenza</option></select>
           <select className="control" aria-label="Colore dei concetti" value={color} onChange={e=>setColor(e.target.value as GraphColor)}><option value="relation">Colore: relazione</option><option value="sentiment">Colore: sentiment del post</option><option value="hate">Colore: hate speech del post</option></select>
         </div>
         {data.matched_posts?<ConceptGraph data={data} relation={relation} color={color} layout={layout} onNavigate={navigate}/>:<p className="p-8 text-muted">Nessun post in questo perimetro. Riduci la soglia oppure rimuovi un filtro.</p>}
         <div className="border-t border-line p-3 meta flex flex-wrap gap-x-3 gap-y-1"><span><span style={{color:"#397995"}}>━</span> Similarità coseno</span><span><span style={{color:"#b58a43"}}>┄</span> Nello stesso post</span><span>Dimensione: post associati. {layout==="local"?"PCA locale sui vettori dei concetti mostrati; distanze approssimate.":"Disposizione radiale illustrativa, non proiezione vettoriale."} Clicca un nodo per aprirlo.</span>{color!=="relation"&&<span>Colore: etichetta prevalente nei post associati, non della keyphrase.</span>}</div>
       </section>
       <aside className="panel !p-0 min-w-0">
         <div className="flex flex-wrap border-b border-line">{([["sentences","Frasi"],["keyphrases","Keyphrase"],["related","Simili"],["cooccurring","Nello stesso post"]] as const).map(([id,label])=><button key={id} className={`tab !px-2 flex-1 ${panel===id?"!border-accent !text-fg":""}`} aria-pressed={panel===id} onClick={()=>{setPanel(id);setPage(1);}}>{label}</button>)}</div>
         <div className="p-3 stack max-h-[480px] overflow-y-auto">{list?<><p className="meta">{panel==="related"?"Keyphrase sopra la soglia di similarità del concetto.":"Keyphrase dei post selezionati: possono essere semanticamente distanti."} Clicca per aprire un nuovo concetto.</p>{list.map(groupRow)}{list.length===0&&<p className="meta">Nessun risultato.</p>}</>:<>
           <label className="meta flex flex-wrap gap-2 items-center">Unità da mostrare<select className="control" value={evidenceScope} onChange={e=>{setEvidenceScope(e.target.value as "similar"|"context");setPage(1);}}><option value="context">Tutte nei post associati</option><option value="similar">Solo semanticamente pertinenti</option></select></label><p className="meta">Prima le unità pertinenti; le altre sono marcate “contesto”. Le evidenziazioni sono corrispondenze con saliency della caption.</p>
           {data.evidence.map(unit=><EvidenceCard key={unit.id} unit={unit} dimension={displayKind} onNavigate={navigate} onOpen={()=>setPost(unit.post_id)} onAuthor={()=>{if(unit.profile_id)setFilters({profile:[unit.profile_id]});else setFilters({party:[unit.party]});}} onWord={setWord}/>)}
           {!data.evidence.length&&<p className="meta">Nessuna unità di questa granularità nel perimetro.</p>}
           <div className="flex justify-between gap-2 items-center"><button className="btn" disabled={page<=1} onClick={()=>setPage(p=>p-1)}>Indietro</button><span className="meta">{page}/{Math.max(1,Math.ceil(data.evidence_total/25))}</span><button className="btn" disabled={page*25>=data.evidence_total} onClick={()=>setPage(p=>p+1)}>Avanti</button></div>
         </>}</div>
       </aside>
     </div>
     <div className="grid gap-3 lg:grid-cols-2 items-start">
       <section className="panel !p-0 min-w-0">
         <div className="p-3 border-b border-line flex flex-wrap items-center gap-2"><h2 className="mr-auto">Chi lo usa e come</h2><select className="control" value={subject} aria-label="Soggetti" onChange={e=>setSubject(e.target.value as "parties"|"authors")}><option value="parties">Partiti</option><option value="authors">Profili</option></select><select className="control" value={dimension} aria-label="Classificazione" onChange={e=>setDimension(e.target.value as Dimension)}><option value="sentiment">Sentiment</option><option value="hate">Hate speech</option></select></div>
         <ContextMatrix data={data} dimension={dimension} subject={subject} onSelect={selectSubject}/>
         <p className="meta p-3 border-t border-line">Celle: numero di post, colore: quota all’interno del soggetto. Clicca una cella per filtrare soggetto e classificazione di tutti i pannelli. Primi 12 soggetti; classificazioni legacy, non validate.</p>
         <details className="p-3 border-t border-line"><summary className="cursor-pointer">Tutti i soggetti ({data[subject].length})</summary><div className="max-h-60 overflow-y-auto stack mt-2">{data[subject].map(a=><button key={a.id} className="flex justify-between text-left hover:text-accent" onClick={()=>subject==="parties"?setFilters({party:[a.id],profile:[]}):setFilters({profile:[a.id]})}><span>{a.name}</span><span className="num">{a.posts}</span></button>)}</div></details>
       </section>
       <section className="panel !p-0 min-w-0">
         <div className="p-3 border-b border-line flex flex-wrap gap-2 items-center"><h2 className="mr-auto">Saliency Explorer</h2><select className="control" aria-label="Fonte saliency" value={saliencySource} onChange={e=>setSaliencySource(e.target.value as "post"|"comments")}><option value="post">Post</option><option value="comments">Reazioni aggregate</option></select><select className="control" aria-label="Tipo saliency" value={saliencyKind} onChange={e=>setSaliencyKind(e.target.value as "sentiment"|"hate_speech")}><option value="sentiment">Sentiment</option><option value="hate_speech">Hate speech</option></select></div>
         {saliencySource==="comments"&&commentStatus.data?.state!=="ready"?<div className="p-3 stack"><p className="meta">Aggregazione opzionale: almeno cinque commenti distinti con lo stesso termine sullo stesso post nello stesso shard. Nessun identificativo o testo individuale.</p>{commentStatus.data?.state==="loading"?<><p>{commentStatus.data.phase} · {commentStatus.data.done}/{commentStatus.data.total}</p><progress value={commentStatus.data.done} max={commentStatus.data.total||1}/></>:<button className="btn self-start" disabled={commentStart.isPending||!commentStatus.data} onClick={()=>commentStart.mutate()}>Costruisci saliency delle reazioni</button>}{(commentStart.error||commentStatus.data?.error)&&<p className="warn">{commentStart.error?.message??commentStatus.data?.error}</p>}</div>:<div className="p-3 stack"><label className="meta flex gap-2 items-center">Ordina per <select className="control" value={saliencySort} onChange={e=>setSaliencySort(e.target.value as "posts"|"mean_abs")}><option value="posts">Numero di post</option><option value="mean_abs">Intensità media assoluta</option></select></label><p className="meta">{fmt.int(coverage)} / {fmt.int(data.matched_posts)} post con attribuzioni disponibili. Clicca una parola per filtrare i post che la contengono nella tabella saliency; nessuna inferenza sulla parola isolata.</p>
           <div className="flex flex-wrap gap-1.5 max-h-64 overflow-y-auto">{saliency.map(w=><button key={w.term} className="rounded border border-line hover:border-accent px-2 py-1 text-left max-w-full" style={{fontSize:`${11+Math.min(8,saliencySort==="posts"?Math.sqrt(w.posts):Math.abs(w.mean_abs)*16)}px`}} onClick={()=>setWord({source:saliencySource,kind:saliencyKind,term:w.term})} title={`${w.posts} post · score medio ${sv(w.score)} · media del valore assoluto ${sv(w.mean_abs)}`}>{w.term} <span className="meta num">{w.posts}</span></button>)}</div>
           {!saliency.length&&<p className="meta">Attribuzioni assenti nel perimetro indicizzato. Non equivale a punteggio zero.</p>}
           <details><summary className="meta cursor-pointer">Punteggi delle parole</summary><div className="max-h-52 overflow-auto"><table className="w-full text-xs"><thead><tr><th className="text-left">Termine</th><th>Post</th><th>Score medio</th></tr></thead><tbody>{saliency.map(w=><tr key={w.term}><td><button className="link" onClick={()=>setWord({source:saliencySource,kind:saliencyKind,term:w.term})}>{w.term}</button></td><td className="text-center num">{w.posts}</td><td className="text-center num">{sv(w.score)}</td></tr>)}</tbody></table></div></details>
         </div>}
       </section>
     </div>
     <details className="panel !p-3"><summary className="cursor-pointer font-medium">Metodo, copertura e limiti</summary><div className="stack mt-3 text-sm text-muted"><p>Indice {data.index_id} · {data.model} · versione {data.dataset_version} · snapshot {data.embedding_snapshot.slice(0,12)}. {fmt.int(data.excluded)} unità canoniche non valide o di spazio incompatibile escluse.</p><p>Le frasi e le keyphrase sono singole occorrenze; similarità coseno esatta nello spazio pubblicato. Il concetto è il vicinato di un’unità reale, non una categoria tematica validata. Il grafo mostra un sottoinsieme dei vicini più simili e delle co-occorrenze più frequenti. I conteggi per soggetto usano post distinti. La soglia seleziona post con almeno una unità sopra soglia; in modalità esatta, post con unità identica della stessa granularità.</p><p>Le saliency non hanno offset, riguardano il modello sul post intero; le corrispondenze nel testo sono solo lessicali. Le saliency delle reazioni sono aggregate con soglia conservativa. Nessuna annotazione originale è una prova di ideologia, razzismo o discorso d’odio.</p></div></details>
   </>}
   </>}
   {post&&<PostPanel id={post} onClose={()=>setPost(null)}/>}
 </div>;
}
export default function Page(){return <Suspense><ConceptExplorer/></Suspense>;}
