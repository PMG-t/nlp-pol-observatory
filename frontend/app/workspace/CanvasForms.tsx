"use client";
import {useEffect,useState} from "react";
import {useQuery,useMutation} from "@tanstack/react-query";
import {api,type Schemas} from "@/lib/client";
import {useData} from "@/app/providers";
import type {Op,Mode,Layer} from "./canvas-model";
export function SourceForm({onCreate,existing,button="Crea sorgente",preset="all"}:{onCreate:(op:Op,title:string)=>void;existing?:Op;button?:string;preset?:"all"|"subject"|"text"}){
 const {data:facets}=useData<Schemas["Facets"]>("/facets");
 const {data:profiles}=useData<Schemas["ProfileList"]>("/profiles");
 const [q,setQ]=useState(existing?.filters?.q??""),[party,setParty]=useState(existing?.filters?.party?.[0]??""),[profile,setProfile]=useState(existing?.filters?.profile?.[0]??""),[topic,setTopic]=useState(existing?.filters?.topic?.[0]??""),[from,setFrom]=useState(existing?.filters?.date_from??""),[to,setTo]=useState(existing?.filters?.date_to??"");
 return <form className="canvas-form" onSubmit={e=>{e.preventDefault();onCreate({kind:"source",filters:{q:q||null,party:party?[party]:[],profile:profile?[profile]:[],topic:topic?[topic]:[],date_from:from||null,date_to:to||null}},[q,party,profiles?.items.find(p=>p.id===profile)?.name,topic].filter(Boolean).join(" · ")||"Corpus Instagram");}}>
  {preset!=="subject"&&<label>Ricerca testuale<input value={q} onChange={e=>setQ(e.target.value)} placeholder="Parole o frase esatta"/></label>}
  {preset!=="text"&&<><label>Partito<select aria-label="Partito" value={party} onChange={e=>{setParty(e.target.value);setProfile("");}}><option value="">Tutti</option>{facets?.parties.map(p=><option key={p.party}>{p.party}</option>)}</select></label>
  <label>Politico<select aria-label="Politico" value={profile} onChange={e=>setProfile(e.target.value)}><option value="">Tutti</option>{profiles?.items.filter(p=>!party||p.party===party).map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label></>}
  {preset==="all"&&<><label>Tema della fonte<select aria-label="Tema della fonte" value={topic} onChange={e=>setTopic(e.target.value)}><option value="">Tutti</option>{facets?.topics.map(t=><option key={t.topic}>{t.topic}</option>)}</select></label>
  <div className="grid grid-cols-2 gap-2"><label>Dal<input type="date" value={from} onChange={e=>setFrom(e.target.value)}/></label><label>Al<input type="date" value={to} onChange={e=>setTo(e.target.value)}/></label></div></>}
  <button type="submit" className="canvas-primary" disabled={preset==="subject"&&!party&&!profile||preset==="text"&&!q.trim()}>{button}</button>
 </form>;
}
export function IndexControl({mode,layer,comments=false,onReady}:{mode?:Mode;layer?:Layer;comments?:boolean;onReady?:()=>void}){
 const path=comments?"/concepts/comment-saliency":layer?"/semantic/atlas":"/concepts";
 const params=new URLSearchParams(layer?{layer}:mode?{mode}:{});
 const status=useQuery({queryKey:["canvas-index",path,mode,layer],queryFn:()=>api<Schemas["JobStatus"]>(path+"/status",params),refetchInterval:query=>query.state.data?.state==="loading"?1500:false,retry:false});
 const start=useMutation({mutationFn:()=>api(path+"/start",params,undefined,"POST"),onSuccess:()=>status.refetch()});
 useEffect(()=>{if(status.data?.state==="ready")onReady?.()},[status.data?.state]); // eslint-disable-line
 return <div className="index-control"><span className="meta">{status.data?.state==="ready"?"Indice pronto":status.data?.state==="loading"?status.data.phase+" · "+status.data.done+"/"+status.data.total:status.data?.error??status.error?.message??"Indice non ancora pronto"}</span>{status.data?.state==="loading"?null:status.data?.state==="ready"?<button className="link" onClick={()=>status.refetch()}>Aggiorna</button>:<button className="btn" onClick={()=>start.mutate()} disabled={start.isPending}>Prepara indice</button>}{start.error&&<p className="text-xs">{start.error.message}</p>}</div>;
}
