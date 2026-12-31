"use client";
import {useCallback,useEffect,useMemo,useRef,useState,createContext,useContext} from "react";
import {ReactFlow,Background,Controls,MiniMap,Handle,Position,NodeResizer,applyNodeChanges,type NodeChange,type Node as FlowNode,type NodeProps,type Edge,type ReactFlowInstance} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {useQuery,useQueryClient} from "@tanstack/react-query";
import {BarChart3,Database,Download,GitMerge,MoreHorizontal,Network,Plus,Upload,Undo2,X,Sparkles} from "lucide-react";
import {api,ApiError,type Schemas} from "@/lib/client";
import {fmt} from "@/lib/format";
import {useCorpusStatus,stageReady} from "@/app/providers";
import PostPanel from "@/components/PostPanel";
import CanvasChart,{views,type View,type Row} from "./CanvasChart";
import ContextMenu from "./ContextMenu";
import CanvasAgent,{type AgentPatch,selectionFromMenu} from "./CanvasAgent";
import {DIM,VIEWS,graph,evaluateQueued,rowLabel,uid,type Facet,type Item,type InputScope,type Result,type Op,type Point,type MenuContext} from "./canvas-model";
import "./workspace.css";

type CanvasNode=FlowNode<{id:string},"investigation">;
const key="obs.investigation.v1";
function useResult(items:Item[],id:string,postsReady:boolean){
 const payload=useMemo(()=>graph(items,id),[items,id]);
 return useQuery({queryKey:["investigation",payload],queryFn:()=>evaluateQueued(payload),enabled:postsReady&&payload.nodes.length>0,staleTime:60000,retry:(count,error)=>error instanceof ApiError&&(error.code==="canvas_busy"?count<3:error.code==="corpus_loading"&&count<8),retryDelay:2000,refetchInterval:items.find(n=>n.id===id)?.operation.kind==="lab"?5000:false});
}
type Context={postsReady:boolean;corpusMessage:string;items:Item[];selected:string[];menu:MenuContext|null;toggle:(id:string)=>void;update:(id:string,patch:Partial<Item>)=>void;openPost:(id:string)=>void;open:(ctx:Omit<MenuContext,"point">,point?:Point)=>void;focus:(id:string)=>void};
const Ctx=createContext<Context>(null!);
const kindLabels:Record<Op["kind"],string>={source:"Sorgente",concept:"Concetto",atlas:"Atlante",group:"Analisi",units:"Granularità",lab:"Laboratorio",filter:"Selezione",similarity:"Similarità",expand:"Nuovo contesto",union:"Unione",intersection:"Intersezione",difference:"Differenza",compare:"Confronto"};
function Card({data}:NodeProps<CanvasNode>){
 const c=useContext(Ctx),item=c.items.find(n=>n.id===data.id);
 const query=useResult(c.items,data.id,c.postsReady),result=query.data;
 // React Flow may keep a removed card mounted for a render while its store
 // reconciles. Do not dereference a node removed by reset, undo or deletion.
 if(!item)return null;
 const available=item.operation.kind==="units"?["table"] as View[]:views(result);
 const view=item.view&&available.includes(item.view)?item.view:(result?.rows.length===1?"table":available[0]);
 const mode=result?.mode??item.operation.mode??item.input?.mode??"preview";
 const granularity=result?.granularity??item.operation.granularity??item.input?.granularity??"post";
 const open=(type:MenuContext["type"],extra:Partial<MenuContext>={},point?:Point)=>c.open({type,parents:[item.id],mode,granularity,snapshot:result?.snapshot,layer:item.operation.layer??item.input?.layer,view,available,...extra},point);
 const onAtlas=(s:{cluster?:number;subcluster?:number;parties?:string[];profiles?:string[];month?:string})=>{
  const facets:Facet[]=[];const layer=item.operation.layer;
  if(s.cluster!==undefined)facets.push({dimension:"cluster",values:[String(s.cluster)],layer});
  if(s.subcluster!==undefined)facets.push({dimension:"subcluster",values:[String(s.subcluster)],layer});
  if(s.parties?.length)facets.push({dimension:"party",values:s.parties});
  if(s.profiles?.length)facets.push({dimension:"profile",values:s.profiles});
  if(s.month)facets.push({dimension:"month",values:[s.month]});
  if(facets.length)open("cell",{facets,label:facets.map(f=>DIM[f.dimension]+": "+f.values.join(", ")).join(" · ")});
 };
 return <div className={"invest-node "+(c.selected.includes(item.id)?"invest-selected":"")+(c.menu?.parents.includes(item.id)?" invest-focused":"")} style={{width:item.width??320}}>
  <NodeResizer minWidth={290} minHeight={190} isVisible={c.selected.includes(item.id)} onResizeEnd={(_,p)=>c.update(item.id,{width:p.width})}/>
  {item.parents.length>0&&<Handle type="target" position={Position.Left} isConnectable={false}/>}
  <Handle type="source" position={Position.Right} isConnectable={false} className="canvas-handle"/>
  <button className="node-out-port nodrag nopan" aria-label={"Continua da "+item.title} title="Nuovo passaggio" onClick={e=>{open("branch",{}, {x:e.clientX,y:e.clientY})}}><Plus size={16}/></button>
  <div className="invest-node-head"><span className="node-kind">{item.operation.kind==="source"?<Database size={14}/>:item.operation.kind==="concept"?<Network size={14}/>:<BarChart3 size={14}/>} {item.agentReport?"Sintesi AI":item.answer?"Lettura AI":kindLabels[item.operation.kind]}</span><span className="grow"/><input className="nodrag nopan" type="checkbox" checked={c.selected.includes(item.id)} aria-label={"Seleziona "+item.title} onChange={()=>c.toggle(item.id)}/><button className="canvas-icon nodrag nopan" title="Opzioni del nodo" aria-label={"Opzioni di "+item.title} onClick={e=>open("edit",{}, {x:e.clientX,y:e.clientY})}><MoreHorizontal size={17}/></button></div>
  <button className="invest-title nodrag nopan" onClick={e=>open("edit",{}, {x:e.clientX,y:e.clientY})}>{item.title}</button>
  {item.contextLabel&&<div className="node-scope"><FilterChip text={item.contextLabel}/></div>}
  {!c.postsReady&&!result?<p className="meta p-3">{c.corpusMessage}</p>:query.isLoading?<p className="meta p-3">Calcolo della selezione…</p>:query.error?<div className="node-error nodrag"><p>{query.error.message}</p><button className="btn" onClick={()=>query.refetch()}>Riprova</button></div>:result&&<>
    <div className="node-stats"><strong>{fmt.int(result.posts)}</strong> post {result.unit_count!==null&&<><span>·</span><strong>{fmt.int(result.unit_count)}</strong> {result.granularity==="sentence"?"frasi":"keyphrase"}</>}<span className="grow"/><span className="meta">{result.granularity!=="post"||["concept","similarity"].includes(item.operation.kind)?(result.mode==="preview"?"Indice preview":"Indice completo"):"Post selezionati"}</span></div>
    {result.parent_posts.length===1&&result.parent_posts[0]!==result.posts&&<div className="node-coverage">Da {fmt.int(result.parent_posts[0])} post nel nodo precedente</div>}
    <div className="nodrag nowheel nopan">{item.agentReport?<div className="node-ai agent-report"><p>{item.agentReport.text}</p>{item.agentReport.evidence_scopes.map((s,i)=><small key={i}>{c.items.find(n=>n.id===s.node_id)?.title??s.node_id}: {fmt.int(s.read_posts)} / {fmt.int(s.population_posts)} post letti · {s.mode}</small>)}<small>{item.agentReport.evidence_scopes.length?"Lettura non rappresentativa; conteggi dal motore":"Sintesi dei risultati quantitativi"}</small>{item.agentReport.node_ids.map(id=><button key={id} className="link" onClick={()=>c.focus(id)}>Fonte: {c.items.find(n=>n.id===id)?.title??id} ↗</button>)}{item.agentReport.post_ids.map(id=><button key={id} className="link" onClick={()=>c.openPost(id)}>Post originale ↗</button>)}</div>:item.answer?<div className="node-ai"><p>{item.answer.text}</p><small>{item.answer.read_posts}/{item.answer.total_posts} post letti · ${item.answer.cost_usd.toFixed(4)}</small>{item.answer.post_ids.map(id=><button className="link" key={id} onClick={()=>c.openPost(id)}>Evidenza ↗</button>)}</div>:item.operation.kind==="units"?<div className="canvas-table unit-evidence">{result.evidence.length?result.evidence.map(e=><article key={e.id} className="evidence-item"><b>{e.name}</b><small>{e.party} · {e.sentiment??"n.d."} · {e.hate??"n.d."}</small><button onClick={()=>open("cell",{anchor:e.id,label:e.text})}>{e.text}</button><button className="link" onClick={()=>c.openPost(e.post_id)}>Post originale ↗</button></article>):result.records.map(p=><article className="evidence-item" key={p.id}><b>{p.name}</b><small>{p.party}</small><button onClick={()=>open("cell",{facets:[{dimension:"post",values:[p.id]}],label:p.name??"Post"})}>{p.snippet.map(s=>s.text).join("")}</button><button className="link" onClick={()=>c.openPost(p.id)}>Post originale ↗</button></article>)}{!result.evidence.length&&!result.records.length&&<p className="meta">Nessuna evidenza in questa selezione.</p>}</div>:<CanvasChart data={result} view={view} onRow={r=>{if(r.parent){c.focus(r.parent);c.open({type:"branch",parents:[r.parent]});return;}open("cell",{row:r});}} onFacet={(facets,label)=>open("cell",{facets,label})} onConcept={(id,text)=>open("cell",{anchor:id,label:text})} onAtlas={onAtlas} onPoint={id=>open("cell",{facets:[{dimension:"post",values:[id]}],label:"Post selezionato"})} onRegion={rectangle=>open("cell",{rectangle,label:"Regione semantica selezionata"})}/>}</div>
    {result.total_groups>result.rows.length&&!result.atlas&&!result.concept&&item.operation.kind!=="units"&&<p className="meta px-3 text-xs">Mostrate {result.rows.length} di {result.total_groups} celle</p>}
    <div className="node-footer nodrag nopan"><span>{VIEWS[view]}</span><button className="canvas-action" onClick={e=>open("edit",{initialAction:"visual"}, {x:e.clientX,y:e.clientY})}><BarChart3 size={13}/> Vista <span>›</span></button></div>
  </>}
 </div>;
}
function FilterChip({text}:{text:string}){return <span className="context-chip" title={text}>{text}</span>}
const nodeTypes={investigation:Card};
export default function Workspace(){
 const corpus=useCorpusStatus(),postsReady=stageReady(corpus.data,"posts");
 const corpusMessage=corpus.error?"Non riesco a verificare lo stato del corpus. Controlla il backend.":corpus.data?.state==="error"&&!postsReady?"Corpus non disponibile. Controlla lo stato e riprova il caricamento dalla panoramica.":"Caricamento dei post del corpus…";

 const [items,setItems]=useState<Item[]>([]),[ready,setReady]=useState(false),[selected,setSelected]=useState<string[]>([]),[menu,setMenu]=useState<MenuContext|null>(null),[post,setPost]=useState<string|null>(null),[history,setHistory]=useState<Item[][]>([]),[showMap,setShowMap]=useState(false);
 const [agentOpen,setAgentOpen]=useState(false),[agentBusy,setAgentBusy]=useState(false),[pinned,setPinned]=useState<ReturnType<typeof selectionFromMenu>|null>(null),[resetToken,setResetToken]=useState(0);
 const queryClient=useQueryClient(),itemsRef=useRef(items),agentUndo=useRef<string|null>(null);
 itemsRef.current=items;
 const importRef=useRef<HTMLInputElement>(null),flowRef=useRef<ReactFlowInstance<CanvasNode,Edge>|null>(null),flowContainer=useRef<HTMLDivElement>(null),pointer=useRef<Point>({x:350,y:220}),pendingFocus=useRef<string|null>(null);
 useEffect(()=>{try{const raw=localStorage.getItem(key);if(raw){const saved=JSON.parse(raw);if(Array.isArray(saved))setItems(saved)}}catch{}setReady(true)},[]);
 useEffect(()=>{if(ready)try{localStorage.setItem(key,JSON.stringify(items))}catch{}},[items,ready]);
 const applyAgentPatch=(patch:AgentPatch,runId:string)=>{
  const before=itemsRef.current;
  let next:Item[];
  if(patch.op==="delete"){
   const doomed=new Set(patch.ids);
   if(before.some(n=>!doomed.has(n.id)&&n.parents.some(p=>doomed.has(p))))return false;
   next=before.filter(n=>!doomed.has(n.id));setSelected(s=>s.filter(id=>!doomed.has(id)));
  }else{
   const n=patch.node,old=before.find(x=>x.id===n.id);
   if(n.parents.some(id=>!before.some(x=>x.id===id)))return false;
   if(!old&&before.length>=100)return false;
   const ps=before.filter(x=>n.parents.includes(x.id));
   const x=ps.length?Math.max(...ps.map(p=>p.position.x+(p.width??320)))+115:45;
   const baseY=ps.length?ps.reduce((a,p)=>a+p.position.y,0)/ps.length:50;
   const occupied=before.filter(p=>Math.abs(p.position.x-x)<330);
   const y=Math.max(baseY,...occupied.map(p=>p.position.y+(flowRef.current?.getNode(p.id)?.measured?.height??420)+55));
   const changed=old&&JSON.stringify([old.parents,old.operation,old.input])!==JSON.stringify([n.parents,n.operation,n.input]);
   const item:Item={...old,...n,input:n.input,agentReport:n.agentReport,view:n.view,answer:changed?undefined:old?.answer,position:old?.position??{x,y}};
   next=old?before.map(p=>p.id===item.id?item:p):[...before,item];
   queryClient.setQueryData(["investigation",graph(next,item.id)],patch.result);
   if(!old)pendingFocus.current=item.id;
  }
  if(agentUndo.current!==runId){agentUndo.current=runId;setHistory(h=>[...h.slice(-19),before]);}
  itemsRef.current=next;setItems(next);try{localStorage.setItem(key,JSON.stringify(next))}catch{}
  return true;
 };
 const agentFromMenu=(ctx:MenuContext)=>{setPinned(selectionFromMenu(ctx));setMenu(null);setAgentOpen(true)};
 const closeMenu=useCallback(()=>setMenu(null),[]);
 const open=useCallback((ctx:Omit<MenuContext,"point">,point?:Point)=>{const p=point&&point.x!==0?point:pointer.current;setMenu({...ctx,point:p})},[]);
 const blank=useCallback((p:Point)=>!agentBusy&&open({type:"blank",parents:[],position:flowRef.current?.screenToFlowPosition(p)},p),[open,agentBusy]);
 const update=useCallback((id:string,patch:Partial<Item>)=>{if(!agentBusy)setItems(prev=>prev.map(n=>n.id===id?{...n,...patch}:n))},[agentBusy]);
 const add=(operation:Op,title:string,view?:View,input?:InputScope,answer?:Schemas["ScopedAnswer"])=>{
  if(!menu||agentBusy)return;const id=uid(),parents=menu.parents;
  if(parents.length>12){alert("Puoi combinare al massimo 12 nodi per operazione.");return;}
  const ps=items.filter(n=>parents.includes(n.id));
  const x=ps.length?Math.max(...ps.map(p=>p.position.x+(p.width??320)))+115:menu.position?.x??45;
  const baseY=ps.length?ps.reduce((a,p)=>a+p.position.y,0)/ps.length:menu.position?.y??50;
  const occupied=ps.length?items.filter(n=>Math.abs(n.position.x-x)<260):[];
  const y=occupied.length?Math.max(baseY,...occupied.map(p=>p.position.y+(flowRef.current?.getNode(p.id)?.measured?.height??420)+55)):baseY;
  const label=menu.type==="cell"?(menu.row?rowLabel(menu.row):menu.label):undefined;
  const next:Item={id,title:title.slice(0,200),parents,operation,view,input,answer,contextLabel:label,position:{x,y}};
  if(graph([...items,next],id).nodes.length>100){alert("Questo percorso supera il limite di 100 operazioni del motore. Crea una nuova sorgente indipendente.");return;}
  setHistory(h=>[...h.slice(-19),items]);setItems(prev=>[...prev,next]);if(parents.length)pendingFocus.current=id;
  setMenu(null);if(menu.type==="merge")setSelected([]);
 };
 const toggle=useCallback((id:string)=>setSelected(s=>s.includes(id)?s.filter(x=>x!==id):[...s,id]),[]);
 const remove=(id:string)=>{if(agentBusy)return;const doomed=new Set([id]);let change=true;while(change){change=false;items.forEach(n=>{if(!doomed.has(n.id)&&n.parents.some(p=>doomed.has(p))){doomed.add(n.id);change=true;}})}setHistory(h=>[...h.slice(-19),items]);setItems(items.filter(n=>!doomed.has(n.id)));setSelected(s=>s.filter(x=>!doomed.has(x)));closeMenu()};
 const nodes=useMemo<CanvasNode[]>(()=>items.map(n=>({id:n.id,type:"investigation",position:n.position,data:{id:n.id},dragHandle:".invest-node-head",width:n.width??320})),[items]);
 const edges=useMemo<Edge[]>(()=>items.flatMap(n=>n.parents.map(p=>({id:p+"-"+n.id,source:p,target:n.id,type:"default",style:{stroke:selected.includes(p)?"#397995":undefined,strokeWidth:1.6}}))),[items,selected]);
 const onNodesChange=useCallback((changes:NodeChange<CanvasNode>[])=>{const positions=changes.filter(c=>c.type==="position");if(positions.length)setItems(prev=>{const updated=applyNodeChanges(positions,prev.map(n=>({id:n.id,position:n.position,data:{id:n.id}})));return prev.map(n=>({...n,position:updated.find(x=>x.id===n.id)?.position??n.position}));});},[]);
 const focus=(id:string)=>flowRef.current?.fitView({nodes:[{id}],maxZoom:1,padding:.22,duration:280});
 useEffect(()=>{const id=pendingFocus.current;if(!id)return;const node=items.find(n=>n.id===id);if(!node)return;pendingFocus.current=null;const t=window.setTimeout(()=>flowRef.current?.fitView({nodes:[{id},...node.parents.map(id=>({id}))],padding:.16,maxZoom:1,duration:300}),180);return()=>window.clearTimeout(t)},[items]);
 const exportGraph=()=>{const blob=new Blob([JSON.stringify({version:1,items},null,2)],{type:"application/json"}),url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="inchiesta-nlp-pol.json";a.click();URL.revokeObjectURL(url)};
 const importGraph=async(file:File)=>{if(agentBusy)return;try{const raw=JSON.parse(await file.text());if(raw.version!==1||!Array.isArray(raw.items)||raw.items.length>100||!raw.items.every((n:Item)=>n.id&&n.operation&&Array.isArray(n.parents)&&Number.isFinite(n.position?.x)&&Number.isFinite(n.position?.y)))throw Error("Formato non valido");setHistory(h=>[...h,items]);setItems(raw.items);setResetToken(t=>t+1);setSelected([]);closeMenu();setTimeout(()=>flowRef.current?.fitView({maxZoom:1,padding:.15}),200)}catch(e){alert("Importazione non riuscita: "+(e as Error).message)}};
 const startNew=()=>{if(agentBusy)return;if(items.length&&!confirm("Svuotare il Canvas? Puoi annullare o esportare prima l’indagine."))return;setHistory(h=>[...h.slice(-19),items]);setItems([]);setResetToken(t=>t+1);setSelected([]);closeMenu();flowRef.current?.setViewport({x:0,y:0,zoom:1})};
 const undo=()=>{if(agentBusy)return;const prev=history.at(-1);if(prev){setItems(prev);setHistory(h=>h.slice(0,-1));setSelected([]);closeMenu()}};
 return <Ctx.Provider value={{postsReady,corpusMessage,items,selected,menu,toggle,update,openPost:setPost,open,focus}}><div className="investigation" onPointerDownCapture={e=>{pointer.current={x:e.clientX,y:e.clientY}}}>
  <header className="workspace-title"><div className="workspace-id"><h1>Canvas d’indagine</h1><span className="meta">{items.length} {items.length===1?"nodo":"nodi"} · salvataggio locale</span></div><div className="workspace-actions"><button className="canvas-primary" onClick={()=>setAgentOpen(v=>!v)}><Sparkles size={15}/> Agente AI</button><button className="btn" disabled={agentBusy} onClick={e=>{const r=flowContainer.current?.getBoundingClientRect();blank(r?{x:r.left+r.width*.28,y:r.top+r.height*.22}:{x:e.clientX,y:e.clientY})}}><Plus size={15}/> Nuovo nodo</button><button className="btn" disabled={agentBusy||!history.length} onClick={undo} title="Annulla"><Undo2 size={15}/><span>Annulla</span></button><button className="btn" onClick={exportGraph}><Download size={15}/> Esporta</button><button className="btn" disabled={agentBusy} onClick={()=>importRef.current?.click()}><Upload size={15}/> Importa</button><button className="btn" disabled={agentBusy} onClick={startNew}>Svuota canvas</button><input ref={importRef} className="hidden" type="file" accept=".json,application/json" onChange={e=>{if(e.target.files?.[0])void importGraph(e.target.files[0]);e.target.value=""}}/></div></header>
  <div className="investigation-body"><div ref={flowContainer} className="invest-flow">{ready&&<ReactFlow onInit={instance=>{flowRef.current=instance}} nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onPaneClick={e=>blank({x:e.clientX,y:e.clientY})} onPaneContextMenu={e=>{e.preventDefault();blank({x:e.clientX,y:e.clientY})}} onMoveStart={()=>closeMenu()} nodesConnectable={false} elementsSelectable={false} deleteKeyCode={null} fitView={items.length>0} fitViewOptions={{maxZoom:1,padding:.15}} minZoom={.12} maxZoom={1.7} panOnScroll defaultEdgeOptions={{animated:false}} proOptions={{hideAttribution:true}}><Background gap={23} size={1}/><Controls showInteractive={false}/>{showMap&&<MiniMap pannable zoomable nodeColor="#7696a2" nodeStrokeColor="#397995" nodeStrokeWidth={3} maskColor="rgba(57,121,149,.14)" position="bottom-right"/>}</ReactFlow>}
    {ready&&!items.length&&<div className="empty-canvas"><div><span className="empty-plus"><Plus size={25}/></span><h2>Inizia da una domanda.</h2><p>Clicca un punto del canvas per scegliere da dove partire.</p></div></div>}
    {selected.length>0&&<div className="canvas-selection"><span>{selected.length} {selected.length===1?"nodo selezionato":"nodi selezionati"}</span><button className="canvas-primary" disabled={agentBusy||selected.length<2||selected.length>12} onClick={e=>open({type:"merge",parents:[...selected]},{x:e.clientX,y:e.clientY})}><GitMerge size={15}/> Combina selezioni</button><button className="canvas-icon" aria-label="Deseleziona nodi" onClick={()=>setSelected([])}><X size={15}/></button></div>}
    <div className="canvas-navigation"><button className="btn" onClick={()=>setShowMap(v=>!v)} aria-pressed={showMap}>Minimappa</button><details className="node-picker"><summary>Nodi ({items.length})</summary><div>{items.map(n=><label key={n.id}><input type="checkbox" checked={selected.includes(n.id)} onChange={()=>toggle(n.id)}/><button onClick={()=>focus(n.id)}>{n.title}</button></label>)}</div></details></div>
  </div></div>
  <div className="workspace-foot"><span>Clic su spazio libero: nuova sorgente · + sul bordo: nuovo ramo · caselle: selezione multipla</span><span>Le classificazioni legacy sono stime del modello, non giudizi sulle persone.</span></div>
 </div>{menu&&!agentBusy&&<ContextMenu key={`${menu.type}-${menu.parents.join("-")}-${menu.point.x}-${menu.point.y}`} ctx={menu} items={items} onClose={closeMenu} onCreate={add} onUpdate={update} onDelete={remove} onPost={setPost} onOriginal={focus} onAgent={agentFromMenu}/>} {ready&&<CanvasAgent postsReady={postsReady} corpusMessage={corpusMessage} items={items} selected={selected} pinned={pinned} onClearPinned={()=>setPinned(null)} open={agentOpen} onOpen={setAgentOpen} onBusy={setAgentBusy} onPatch={applyAgentPatch} onFocus={focus} resetToken={resetToken}/>} {post&&<PostPanel id={post} onClose={()=>setPost(null)}/>}</Ctx.Provider>;
}
