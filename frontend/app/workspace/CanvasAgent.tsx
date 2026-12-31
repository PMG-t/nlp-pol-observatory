"use client";
import {useCallback,useEffect,useRef,useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {ArrowUp,CheckCircle2,ChevronDown,ChevronUp,LoaderCircle,MessageSquare,Minus,RotateCcw,Sparkles,Square,X} from "lucide-react";
import {api,ApiError} from "@/lib/client";
import {uid,type InputScope,type Item,type Result,type MenuContext} from "./canvas-model";

import {normalizeAgentPatch,type AgentNode,type AgentPatch} from "./agent-wire";
export type {AgentNode,AgentPatch} from "./agent-wire";
type Event=AgentPatch|{seq:number;kind:"start"|"tool"|"tool_result"|"tool_error"|"approval"|"final";message?:string;action?:string;summary?:Record<string,unknown>;detail?:unknown};
type Autonomy="consultative"|"assisted"|"autonomous";
type Run={id:string;state:"running"|"waiting_approval"|"completed"|"stopped"|"error";events:Event[];cursor:number;pending:{id:string;action:string;detail:unknown}|null;cost_usd:number;max_cost_usd:number;steps:number;max_steps:number;phase?:string;phase_elapsed_s?:number;phase_limit_s?:number};
type Message={role:"user"|"assistant";text:string};
type Selection={parents:string[];input?:InputScope;label?:string};
type Stored={workspaceId:string;messages:Message[];events:Event[];run:Run|null;cursor:number;pendingRequest?:string;autonomy:Autonomy;budget:number};
const KEY="obs.canvas.agent.v1";
const empty=():Stored=>({workspaceId:uid(),messages:[],events:[],run:null,cursor:0,autonomy:"autonomous",budget:.10});
const active=(r:Run|null)=>r?.state==="running"||r?.state==="waiting_approval";
const cleanNode=({id,title,parents,operation,input,view,agentReport}:Item):AgentNode=>({id,title,parents,operation,input:operation.kind==="source"||!input||!Object.keys(input).length?undefined:input,view,agentReport});
export const selectionFromMenu=(ctx:MenuContext):Selection=>({parents:ctx.parents,label:ctx.row?ctx.row.label+(ctx.row.split_label?" · "+ctx.row.split_label:""):ctx.label,input:ctx.type==="cell"?{facets:ctx.row?.facets??ctx.facets,rectangle:ctx.rectangle,anchor:ctx.anchor,mode:ctx.mode,layer:ctx.layer}:undefined});
const toolLabels:Record<string,string>={catalog:"Catalogo del corpus",inspect:"Legge il nodo",search:"Ricerca semantica",read:"Legge evidenze",create:"Crea nodo",update:"Modifica nodo",delete:"Elimina ramo",report:"Crea sintesi",index_status:"Controlla indice",index_prepare:"Prepara indice",lab_estimate:"Stima annotazione",lab_start:"Avvia annotazione",finish:"Conclusione"};
const eventLabel=(e:Event)=>e.kind==="patch"?e.op==="upsert"?e.node.title:`${e.ids.length} nodi rimossi`:e.message??toolLabels[e.action??""]??e.kind;
// Every control request is bounded, including response parsing.
async function agentRequest<T>(path:string,params?:URLSearchParams,body?:unknown,signal?:AbortSignal):Promise<T>{
 const controller=new AbortController();
 const abort=()=>controller.abort();
 if(signal?.aborted)abort();else signal?.addEventListener("abort",abort,{once:true});
 const timer=setTimeout(abort,20000);
 try{return await api<T>(path,params,controller.signal,body===undefined?"GET":"POST",body)}
 finally{clearTimeout(timer);signal?.removeEventListener("abort",abort)}
}
function describeError(e:unknown){
 if(e instanceof ApiError)return `${e.status?e.status+" · ":""}${e.code}: ${e.message}`;
 if(e instanceof Error&&e.name==="AbortError")return "Tempo massimo della richiesta superato";
 return e instanceof Error?e.message:String(e);
}
const MAX_POLL_ERRORS=5;
type Props={postsReady:boolean;corpusMessage:string;items:Item[];selected:string[];pinned:Selection|null;onClearPinned:()=>void;open:boolean;onOpen:(open:boolean)=>void;onBusy:(busy:boolean)=>void;onPatch:(patch:AgentPatch,runId:string)=>boolean;onFocus:(id:string)=>void;resetToken:number};
export default function CanvasAgent({postsReady,corpusMessage,items,selected,pinned,onClearPinned,open,onOpen,onBusy,onPatch,onFocus,resetToken}:Props){
 const [store,setStore]=useState<Stored|null>(null),[question,setQuestion]=useState(""),[error,setError]=useState(""),[sending,setSending]=useState(false),[stopping,setStopping]=useState(false),[showTrace,setShowTrace]=useState(true),[decisionPending,setDecisionPending]=useState(false),[paused,setPaused]=useState(false),[pollEpoch,setPollEpoch]=useState(0);
 const ref=useRef<Stored|null>(null),patchRef=useRef(onPatch),busyRef=useRef(onBusy),scroll=useRef<HTMLDivElement>(null),resetSeen=useRef(resetToken);
 patchRef.current=onPatch;busyRef.current=onBusy;
 const save=useCallback((next:Stored)=>{ref.current=next;setStore(next);try{localStorage.setItem(KEY,JSON.stringify(next))}catch{}busyRef.current(Boolean(active(next.run)||next.pendingRequest));},[]);
 useEffect(()=>{let initial:Stored;try{const raw=localStorage.getItem(KEY);initial=raw?JSON.parse(raw):empty();if(!initial.workspaceId||!Array.isArray(initial.messages)||!Array.isArray(initial.events))initial=empty();}catch{initial=empty()}save(initial)},[save]);
 useEffect(()=>{if(resetSeen.current!==resetToken){resetSeen.current=resetToken;save(empty());setQuestion("");setError("");setPaused(false);onClearPinned()}},[resetToken,save,onClearPinned]);
 const status=useQuery({queryKey:["canvas-agent-status"],queryFn:()=>agentRequest<{model:string;key_configured:boolean;spent_usd:number;budget_usd:number}>("/investigation/agent/status"),enabled:open,retry:false,refetchInterval:open?10000:false});
 const process=useCallback((next:Run,requestId?:string):boolean=>{
  const current=ref.current;if(!current)return false;
  if(current.run&&current.run.id!==next.id&&!requestId)return false;
  let cursor=current.run?.id===next.id?current.cursor:0;let messages=[...current.messages],events=current.run?.id===next.id?[...current.events]:[];
  for(let event of next.events){if(event.seq<=cursor)continue;
   if(event.kind==="patch"){
    try{event=normalizeAgentPatch(event);if(!patchRef.current(event,next.id))throw Error("Il Canvas non corrisponde più alle dipendenze del nodo.")}
    catch(e){
     const message="Errore locale nell’applicazione del nodo: "+describeError(e)+". I nodi precedenti sono conservati.";
     setError(message);setPaused(true);
     save({...current,run:{...next,events:[]},cursor,messages:messages.slice(-40),events:events.slice(-100),pendingRequest:undefined});
     // Stop the remote run, but do not claim a stop until acknowledged.
     void agentRequest("/investigation/agent/runs/"+next.id+"/stop",undefined,{}).then(()=>{
      const latest=ref.current;if(latest?.run?.id===next.id)save({...latest,run:{...latest.run,state:"stopped",pending:null},messages:[...latest.messages,{role:"assistant",text:message+" Indagine interrotta."}]});
      setStopping(false);
     }).catch(err=>setError(message+" Arresto non confermato: "+describeError(err)));
     return false;
    }
   }
   if(event.kind==="final")messages.push({role:"assistant",text:event.message??"Indagine terminata."});
   events.push(event.kind==="patch"&&event.op==="upsert"?{...event,result:undefined as unknown as Result}:event);cursor=event.seq;
  }
  save({...current,run:{...next,events:[]},cursor,messages:messages.slice(-40),events:events.slice(-100),pendingRequest:undefined});
  if(!active(next)){setStopping(false);setPaused(false)}
  return true;
 },[save]);
 const runId=store?.run?.id, running=Boolean(active(store?.run??null)), pendingId=store?.pendingRequest;
 useEffect(()=>{
  if(!runId||!running||paused)return;
  let cancelled=false,timer:ReturnType<typeof setTimeout>,failures=0;
  const controller=new AbortController();
  const poll=async()=>{
   const current=ref.current;if(!current||current.run?.id!==runId)return;
   let next:Run;
   try{
    next=await agentRequest<Run>(`/investigation/agent/runs/${runId}`,new URLSearchParams({after:String(current.cursor)}),undefined,controller.signal);
    if(cancelled)return;
    if(!next||next.id!==runId||!Array.isArray(next.events)||!["running","waiting_approval","completed","stopped","error"].includes(next.state))throw Error("Risposta di stato non valida");
   }catch(e){
    if(cancelled)return;
    if(e instanceof ApiError&&e.status===404&&e.message.includes("Indagine non più in memoria")){
     const c=ref.current;if(c)save({...c,run:c.run?{...c.run,state:"stopped",pending:null}:null,pendingRequest:undefined,messages:[...c.messages,{role:"assistant",text:"Il server ha perso l’esecuzione o è stato riavviato. I nodi ricevuti restano nel Canvas. Non ho reinviato richieste a pagamento."}]});setStopping(false);setPaused(false);return;
    }
    failures++;const detail=describeError(e);
    if(failures>=MAX_POLL_ERRORS){setPaused(true);setStopping(false);setError("Sincronizzazione sospesa dopo "+failures+" errori. Stato del server non confermato. "+detail);return;}
    setError("Riconnessione "+failures+"/"+MAX_POLL_ERRORS+" · "+detail);
    timer=setTimeout(poll,Math.min(8000,1000*2**failures));return;
   }
   failures=0;setError("");
   try{if(!process(next))return}
   catch(e){setPaused(true);setStopping(false);setError("Errore locale nella sincronizzazione del Canvas: "+describeError(e));return;}
   if(active(next))timer=setTimeout(poll,900);
  };
  void poll();return()=>{cancelled=true;controller.abort();clearTimeout(timer)};
 },[runId,running,paused,pollEpoch,process,save]);
 useEffect(()=>{
  if(!pendingId||sending)return;
  let cancelled=false;const c=ref.current;if(!c)return;
  const controller=new AbortController();
  agentRequest<Run>("/investigation/agent/lookup",new URLSearchParams({workspace_id:c.workspaceId,request_id:pendingId}),undefined,controller.signal).then(r=>{if(!cancelled)process(r,pendingId)}).catch(e=>{
   if(cancelled)return;const current=ref.current;
   if(e instanceof ApiError&&e.status===404&&e.message.includes("Esecuzione non trovata")&&current){save({...current,pendingRequest:undefined});setError("Nessuna esecuzione trovata. Puoi inviare una nuova richiesta; non ho ritentato automaticamente.")}
   else setError("Esito dell’avvio non noto. Usa Riconnetti. "+describeError(e));
  });return()=>{cancelled=true;controller.abort()};
 },[pendingId,sending,pollEpoch,process,save]);
 useEffect(()=>{if(open&&scroll.current)scroll.current.scrollTop=scroll.current.scrollHeight},[open,store?.events.length,store?.messages.length,store?.cursor]);
 const start=async()=>{const c=ref.current;if(!c||!postsReady||sending||active(c.run)||c.pendingRequest||question.trim().length<3)return;
  const requestId=uid(),text=question.trim(),context=pinned??{parents:selected};
  setSending(true);setError("");setPaused(false);setQuestion("");
  const next={...c,messages:[...c.messages,{role:"user" as const,text}],events:[],run:null,cursor:0,pendingRequest:requestId};save(next);
  try{const run=await agentRequest<Run>("/investigation/agent/runs",undefined,{workspace_id:c.workspaceId,request_id:requestId,question:text,nodes:items.map(cleanNode),selected:context,history:c.messages.slice(-12).map(m=>({...m,text:m.text.slice(0,12000)})),autonomy:c.autonomy,max_cost_usd:c.budget,max_steps:30});process(run,requestId);}
  catch(e){setError((e as Error).message);if(e instanceof ApiError&&e.status>=400&&e.status<500||e instanceof ApiError&&e.status===503){const cur=ref.current;if(cur)save({...cur,pendingRequest:undefined});setQuestion(text)}}finally{setSending(false)}
 };
 const reconnect=()=>{setError("");setPaused(false);setPollEpoch(n=>n+1)};
 const stop=async()=>{if(!runId)return;setStopping(true);try{await agentRequest(`/investigation/agent/runs/${runId}/stop`,undefined,{});reconnect()}catch(e){setError("Arresto non confermato: "+describeError(e));setStopping(false)}};
 const decide=async(allow:boolean)=>{if(!runId||!store?.run?.pending)return;setDecisionPending(true);try{await agentRequest(`/investigation/agent/runs/${runId}/approval`,undefined,{approval_id:store.run.pending.id,allow});reconnect()}catch(e){setError(describeError(e))}finally{setDecisionPending(false)}};

 const context:Selection=pinned??{parents:selected},busy=running||sending||Boolean(pendingId),remaining=status.data?Math.max(0,status.data.budget_usd-status.data.spent_usd):null;
 if(!store)return null;
 if(!open)return running?<button className="agent-minimized" onClick={()=>onOpen(true)}><LoaderCircle size={16} className="agent-spin"/> {paused?"Sincronizzazione sospesa":"Agente in corso"}{store.run?.pending?" · conferma richiesta":""}<ChevronUp size={15}/></button>:null;
 return <aside className="canvas-agent" aria-label="Agente investigativo">
  <header className="agent-head"><span className="agent-symbol"><Sparkles size={18}/></span><div><h2>Agente investigativo</h2><p>{status.data?.model??"OpenAI"} · {paused?"Sincronizzazione sospesa":busy?"Indagine in corso":"Pronto"}</p></div><button className="canvas-icon" aria-label="Minimizza agente" onClick={()=>onOpen(false)}><Minus size={17}/></button><button className="canvas-icon" aria-label="Nuova conversazione" disabled={busy} title="Nuova conversazione" onClick={()=>{save({...store,messages:[],events:[],run:null,cursor:0});setError("")}}><RotateCcw size={15}/></button></header>
  <div className="agent-context"><span>Contesto</span>{context.parents.length?<>{context.parents.map(id=><button key={id} className="context-chip" onClick={()=>onFocus(id)}>{items.find(n=>n.id===id)?.title??id}</button>)}{context.label&&<span className="context-chip">{context.label}</span>}</>:<span className="context-chip">Intero Canvas</span>}{pinned&&<button className="canvas-icon" onClick={onClearPinned} aria-label="Rimuovi contesto fissato"><X size={14}/></button>}</div>
  <div ref={scroll} className="agent-conversation" aria-live="polite">
   {!store.messages.length&&<div className="agent-welcome"><Sparkles size={22}/><h3>Da dove iniziamo?</h3><p>Chiedimi di esplorare, costruire un percorso di analisi o confrontare i nodi esistenti.</p><button className="agent-suggestion" onClick={()=>setQuestion("Parti dal corpus e trova i concetti legati all’immigrazione. Analizza la distribuzione di hate speech e sentiment per partito, poi crea una sintesi documentata.")}>Indaga la comunicazione sull’immigrazione <ArrowUp size={13}/></button></div>}
   {store.messages.map((m,i)=><div className={`agent-message ${m.role}`} key={i}><span>{m.role==="user"?"Tu":"Agente"}</span><p>{m.text}</p></div>)}
   {store.events.length>0&&<div className="agent-trace"><button className="agent-trace-toggle" onClick={()=>setShowTrace(v=>!v)}><span>Operazioni dell’indagine · {store.run?.steps??0}</span>{showTrace?<ChevronUp size={15}/>:<ChevronDown size={15}/>}</button>{showTrace&&<div className="agent-events">{store.events.filter(e=>e.kind!=="final"&&e.kind!=="start").map(e=><div className={`agent-event ${e.kind}`} key={e.seq}>{e.kind==="tool"?<LoaderCircle size={13}/>:e.kind==="tool_error"?<X size={13}/>:<CheckCircle2 size={13}/>}<div><b>{e.kind==="patch"?e.op==="upsert"?"Nodo nel Canvas":"Ramo rimosso":toolLabels[e.action??""]??(e.kind==="tool_error"?"Risposta AI non valida":e.kind)}</b>{e.kind==="patch"&&e.op==="upsert"?<button className="link" onClick={()=>onFocus(e.node.id)}>{e.node.title} ↗</button>:e.kind==="tool_result"&&e.summary?.reused&&typeof e.summary.id==="string"?<button className="link" onClick={()=>onFocus(String(e.summary?.id))}>{eventLabel(e)} ↗</button>:<p>{eventLabel(e)}</p>}</div></div>)}</div>}</div>}
   {store.run?.pending&&<div className="agent-approval"><b>Autorizzazione richiesta</b><p>{toolLabels[store.run.pending.action]??store.run.pending.action}</p><details open><summary>Dettagli dell’operazione</summary><pre>{JSON.stringify(store.run.pending.detail,null,2)}</pre></details><div className="agent-approval-actions"><button className="canvas-primary" disabled={decisionPending||stopping||paused} onClick={()=>decide(true)}>Approva</button><button className="canvas-secondary" disabled={decisionPending||stopping||paused} onClick={()=>decide(false)}>Rifiuta</button></div></div>}
   {busy&&!store.run?.pending&&<p className="agent-working"><LoaderCircle size={15} className="agent-spin"/>{paused?"Stato dell’indagine non confermato":stopping?"Interruzione in corso…":sending?"Avvio…":store.run?.phase?store.run.phase+" · "+Math.round(store.run.phase_elapsed_s??0)+" s / "+(store.run.phase_limit_s??0)+" s":"L’agente sta lavorando…"}</p>}
  </div>
  <div className="agent-compose">{error&&<p className="agent-error">{error}{(pendingId||paused)&&<button className="link" onClick={reconnect}>Riconnetti</button>}</p>}
   {!postsReady&&<p className="agent-error">{corpusMessage}</p>}{status.data&&!status.data.key_configured&&<p className="agent-error">Configura OPENAI_API_KEY nel backend.</p>}{remaining!==null&&remaining<=0&&<p className="agent-error">Budget esaurito: OBS_ANALYST_BUDGET_USD in .env.</p>}
   <div className="agent-config"><label>Autonomia<select aria-label="Autonomia agente" disabled={busy} value={store.autonomy} onChange={e=>save({...store,autonomy:e.target.value as Autonomy})}><option value="autonomous">Autonoma</option><option value="assisted">Assistita</option><option value="consultative">Consultiva</option></select></label><label>Max $ per richiesta<input aria-label="Budget agente in dollari" type="number" min="0.01" max="5" step="0.01" value={store.budget} disabled={busy} onChange={e=>save({...store,budget:Math.max(0,Math.min(5,+e.target.value))})}/></label></div>
   <textarea aria-label="Domanda all’agente" placeholder="Chiedi, esplora, confronta…" rows={3} value={question} onChange={e=>setQuestion(e.target.value)} maxLength={4000} onKeyDown={e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();void start()}}}/>
   <div className="agent-bottom"><span>{store.run?`$${store.run.cost_usd.toFixed(4)} / $${store.run.max_cost_usd.toFixed(2)}`:remaining!==null?`Residuo $${remaining.toFixed(2)}`:"Budget server"}</span>{busy&&runId?<button className="canvas-secondary" onClick={stop} disabled={stopping}><Square size={13}/> Interrompi</button>:<button className="canvas-primary" onClick={start} disabled={!postsReady||busy||question.trim().length<3||store.budget<=0||status.data?.key_configured===false||remaining===0}><ArrowUp size={15}/> Avvia</button>}</div>
   <p className="agent-privacy">Invia a OpenAI domanda, struttura del Canvas e dati degli strumenti pertinenti. Niente note private. Le operazioni restano locali e annullabili.</p>
  </div>
 </aside>;
}
