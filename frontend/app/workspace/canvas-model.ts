import {api,type Schemas} from "@/lib/client";
import {HATE,SENTIMENT} from "@/lib/palette";
import type {View,Row} from "./CanvasChart";
export type Facet=Pick<Schemas["Facet"],"dimension"|"values">&Partial<Omit<Schemas["Facet"],"dimension"|"values">>;
export type Op=Pick<Schemas["Operation"],"kind">&Partial<Omit<Schemas["Operation"],"kind"|"facets">>&{facets?:Facet[]};
export type Result=Schemas["NodeResult"];
export type Dim=Facet["dimension"]; export type Mode=NonNullable<Op["mode"]>; export type Gran=NonNullable<Op["granularity"]>; export type Layer=NonNullable<Op["layer"]>;
export type InputScope={facets?:Facet[];granularity?:Gran;mode?:Mode;context?:boolean;filters?:Op["filters"];rectangle?:number[];layer?:Layer;anchor?:string};
export type AgentReport={text:string;node_ids:string[];post_ids:string[];evidence_scopes:{node_id:string;population_posts:number;read_posts:number;mode:string;method:string;party_population?:Record<string,number>}[];snapshot:string};
export type Item={id:string;title:string;parents:string[];operation:Op;input?:InputScope;position:{x:number;y:number};view?:View;width?:number;note?:string;answer?:Schemas["ScopedAnswer"];contextLabel?:string;agentReport?:AgentReport};
export type Point={x:number;y:number};
export type MenuContext={type:"blank"|"branch"|"cell"|"edit"|"merge";parents:string[];point:Point;position?:Point;row?:Row;mode?:Mode;granularity?:Gran;view?:View;available?:View[];initialAction?:"visual";snapshot?:string;rectangle?:number[];layer?:Layer;facets?:Facet[];anchor?:string;label?:string};
export const DIM:Record<Dim,string>={party:"Partiti",profile:"Autori",topic:"Temi legacy",month:"Mesi",sentiment:"Sentiment",hate:"Hate speech",keyphrase:"Keyphrase",sentence:"Frasi",saliency_sentiment:"Saliency · sentiment",saliency_hate:"Saliency · hate speech",comment_sentiment:"Saliency commenti · sentiment",comment_hate:"Saliency commenti · hate speech",post:"Post",cluster:"Temi semantici",subcluster:"Sottotemi semantici",annotation:"Annotazioni"};
export const DIMS=Object.keys(DIM).filter(k=>!["post","annotation"].includes(k)) as Dim[];
export const LAYERS:Record<Layer,string>={caption_sample:"Caption · campione",caption_full:"Caption · completo",sentences:"Frasi · aggregato per post",keyphrases:"Keyphrase · aggregato per post",comments:"Commenti · aggregato per post",comment_keyphrases:"Keyphrase commenti · aggregato per post"};
export const VIEWS:Record<View,string>={map:"Mappa",concept:"Grafo concetti",bar:"Barre",line:"Linea",scatter:"Scatter",heatmap:"Heatmap",network:"Network",sankey:"Sankey",treemap:"Treemap",pie:"Anello",table:"Tabella"};
export function displayLabel(label:string,dim?:Dim){
 if(dim==="hate")return HATE[label as keyof typeof HATE]??label;
 if(dim==="sentiment")return SENTIMENT[label as keyof typeof SENTIMENT]?.label??label;
 return label;
}
export const rowLabel=(r:Row)=>displayLabel(r.label,r.facets?.[0]?.dimension)+(r.split_label?" · "+displayLabel(r.split_label,r.facets?.[1]?.dimension):"");
export const uid=()=>crypto.randomUUID();
// A visual node may contain a small, explicit pipeline. Compile its input scope
// into ordinary engine nodes so facets are applied BEFORE grouping/retrieval,
// including the scope used by evidence, the laboratory and AI. No client-side counts.
export function graph(items:Item[],target:string,page=1){
 const seen=new Set<string>(); const visit=(id:string)=>{if(seen.has(id))return;seen.add(id);items.find(n=>n.id===id)?.parents.forEach(visit);};visit(target);
 const nodes:{id:string;title:string;parents:string[];operation:Op}[]=[];
 for(const n of items.filter(n=>seen.has(n.id))){
  let parents=n.parents;
  const step=(suffix:string,operation:Op,title:string)=>{const id=n.id+"~"+suffix;nodes.push({id,title,parents,operation});parents=[id];};
  if(!parents.length&&n.operation.kind!=="source")step("source",{kind:"source",filters:n.input?.filters,mode:n.input?.mode??n.operation.mode},"Corpus di partenza");
  if(n.input?.rectangle)step("region",{kind:"atlas",rectangle:n.input.rectangle,layer:n.input.layer},"Regione della mappa");
  if(n.input?.facets?.length)step("selection",{kind:"filter",facets:n.input.facets},"Selezione del grafico");
  if(n.input?.anchor)step("anchor",{kind:"concept",anchor:n.input.anchor,mode:n.input.mode,exact:true,context:true},"Concetto selezionato");
  if(n.input?.granularity)step("units",{kind:"units",granularity:n.input.granularity,mode:n.input.mode,context:n.input.context},"Unità di analisi");
  nodes.push({id:n.id,title:n.title,parents,operation:n.operation});
 }
 return {nodes,target,page};
}
export function inheritedFacets(items:Item[],id:string){
 // The ancestry of a union or comparison is not a conjunction of its filters.
 // Only carry filters from the uninterrupted, single-parent scope.
 const out:Facet[]=[];let n=items.find(n=>n.id===id);const seen=new Set<string>();
 while(n&&!seen.has(n.id)){seen.add(n.id);out.push(...n.operation.facets??[],...n.input?.facets??[]);if(n.parents.length!==1||n.operation.kind==="expand")break;n=items.find(x=>x.id===n!.parents[0]);}
 return out;
}
let evaluationQueue:Promise<unknown>=Promise.resolve();
export function evaluateQueued(payload:ReturnType<typeof graph>):Promise<Result>{
 const next=evaluationQueue.then(()=>api<Result>("/investigation/evaluate",undefined,undefined,"POST",payload));
 evaluationQueue=next.catch(()=>undefined);return next;
}
export function compatibleViews(kind:Op["kind"],split?:Dim|null):View[]{
 if(kind==="atlas")return ["map","network","treemap","heatmap","sankey","line","table"];
 if(kind==="concept")return ["concept","heatmap","network","sankey","bar","scatter","table"];
 if(kind==="similarity")return ["network","heatmap","scatter","table"];
 if(kind==="group"&&split)return ["heatmap","sankey","network","bar","line","scatter","table"];
 if(kind==="units")return ["table"];
 return ["bar","treemap","pie","line","scatter","table"];
}
