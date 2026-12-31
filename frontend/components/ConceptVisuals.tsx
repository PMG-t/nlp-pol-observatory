"use client";

import {useMemo} from "react";
import type {Schemas} from "@/lib/client";
import Chart,{type ChartColors,type ChartOption} from "./Chart";
import {HATE,SENTIMENT} from "@/lib/palette";

type Result=Schemas["ConceptResult"];
type Group=Schemas["ConceptGroup"];
export type Dimension="sentiment"|"hate";
export type GraphColor="relation"|Dimension;
export type Relation="both"|"similar"|"cooccurrence";
const sentimentColors:Record<string,string>={positive:"#388765",neutral:"#8c8981",negative:"#b96338",unknown:"#92918d"};
const hateColors:Record<string,string>={acceptable:"#4d8c83",inappropriate:"#b08d35",offensive:"#b96338",violent:"#9d4261",unknown:"#92918d"};
export const dimensionLabels=(d:Dimension):Record<string,string>=>d==="sentiment"?{positive:"Positivo",neutral:"Neutro",negative:"Negativo",unknown:"Non disponibile"}:{...HATE,unknown:"Non disponibile"};
const distribution=(g:Group,d:Dimension)=>({...g[d],unknown:d==="sentiment"?g.sentiment_unknown:g.hate_unknown});
function dominant(g:Group,d:Dimension){
 const counts=distribution(g,d);
 return Object.entries(counts).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))[0]?.[0]??"unknown";
}
const normalize=(s:string)=>s.toLocaleLowerCase("it").trim().replace(/\s+/g," ");

export function ConceptGraph({data,relation,color,layout,onNavigate}:{data:Result;relation:Relation;color:GraphColor;layout:"radial"|"local";onNavigate:(id:string,text:string)=>void}){
 const options=useMemo(()=>{
   const seen=new Set<string>([normalize(data.anchor.text)]);
   const similar=relation==="cooccurrence"?[]:data.related.filter(g=>normalize(g.text)!==normalize(data.anchor.text)).slice(0,12);
   similar.forEach(g=>seen.add(normalize(g.text)));
   const co=relation==="similar"?[]:data.cooccurring.filter(g=>!seen.has(normalize(g.text))).slice(0,12);
   // A group can satisfy both relations. Show its similarity edge and explicitly
   // report concurrent co-occurrence in the node tooltip, not double its count.
   const coMap=new Map(data.cooccurring.map(g=>[normalize(g.text),g]));
   return (colors:ChartColors):ChartOption=>{
     const entries=[...similar.map((g,i)=>({g,kind:"similar",i,n:similar.length})),...co.map((g,i)=>({g,kind:"cooccurrence",i,n:co.length}))];
     const nodes=[{id:data.anchor.id,name:data.anchor.text,x:0,y:0,value:data.matched_posts,anchor:true,symbolSize:54,itemStyle:{color:"#7464af"},label:{show:true,position:"bottom",fontWeight:"bold",width:155,overflow:"truncate"}} as any,
       ...entries.map(({g,kind,i,n})=>{
         const a=relation==="both"?(kind==="similar"?Math.PI/2:-Math.PI/2)+(i+.5)*Math.PI/Math.max(1,n):i*2*Math.PI/Math.max(1,n);
         const radius=kind==="similar"?105+(1-g.similarity)*100:165;
         const fill=color==="relation"?(kind==="similar"?"#397995":"#b58a43"):(color==="sentiment"?sentimentColors:hateColors)[dominant(g,color)];
         return {id:g.id,name:g.text,x:layout==="local"?data.positions[g.id]?.x??0:Math.cos(a)*radius,y:layout==="local"?data.positions[g.id]?.y??0:Math.sin(a)*radius,value:g.posts,group:g,relation:kind,
           coPosts:coMap.get(normalize(g.text))?.posts??null,symbolSize:Math.min(43,13+Math.sqrt(g.posts)*2),
           itemStyle:{color:fill},label:{show:true,position:Math.cos(a)<-.2?"left":Math.cos(a)>.2?"right":"bottom",
             width:Math.max(70,Math.min(120,colors.width*.18)),overflow:"truncate",fontSize:11,color:colors.fg,backgroundColor:colors.surface,padding:[2,3]}};
       })];
     const displayed=new Set(nodes.map(n=>n.id));
     const direct=data.relations.filter(l=>displayed.has(l.source)&&displayed.has(l.target)&&(relation==="both"||l.kind===relation)).map(l=>({...l,relation:l.kind,lineStyle:{color:l.kind==="similar"?"#397995":"#b58a43",type:l.kind==="similar"?"solid":"dashed",opacity:.26,width:1}}));
     return {animation:false,tooltip:{trigger:"item",renderMode:"richText",backgroundColor:colors.surface,borderColor:colors.line,textStyle:{color:colors.fg},
       formatter:(p:any)=>{
         if(p.dataType==="edge")return p.data.relation==="similar"?`Coseno: ${Number(p.data.value).toFixed(3)}`:`Co-occorrenza: ${p.data.value} post`;
         if(p.data.anchor)return `${data.anchor.text}\n${data.matched_posts} post selezionati`;
         const g=p.data.group as Group;
         return `${g.text}\n${g.posts} post · coseno ${g.similarity.toFixed(3)}\n${p.data.coPosts!=null?`Co-occorrenza: ${p.data.coPosts} post\n`:""}Sentiment del post: ${Object.entries(g.sentiment).map(([k,v])=>dimensionLabels("sentiment")[k]+": "+v).join(" · ")}\nHate speech del post: ${Object.entries(g.hate).map(([k,v])=>dimensionLabels("hate")[k]+": "+v).join(" · ")}`;
       }},
       series:[{type:"graph",layout:"none",roam:true,left:"20%",right:"20%",top:"10%",bottom:"10%",data:nodes,
         links:[...entries.map(({g,kind})=>({source:data.anchor.id,target:g.id,relation:kind,value:kind==="similar"?g.similarity:g.posts,
           lineStyle:{color:kind==="similar"?"#397995":"#b58a43",type:kind==="similar"?"solid":"dashed",opacity:.55,width:kind==="similar"?1.5:Math.min(4,1+Math.sqrt(g.posts)/3)}})),...direct],
         emphasis:{focus:"adjacency",label:{show:true}},label:{color:colors.fg},lineStyle:{curveness:.06}}]};
   };
 },[data,relation,color,layout]);
 return <Chart build={options} height={440} label="Grafo navigabile dei concetti" onSelect={e=>{
   if(e.dataType==="edge")return;const node=e.data as {id?:string;name?:string;anchor?:boolean}|undefined;
   if(node?.id&&node.name&&!node.anchor)onNavigate(node.id,node.name);
 }}/>;
}

export function ContextMatrix({data,dimension,subject,onSelect}:{data:Result;dimension:Dimension;subject:"parties"|"authors";onSelect:(id:string,label:string)=>void}){
 const rows=data[subject].slice(0,12);
 const names=dimensionLabels(dimension), cols=Object.keys(names);
 const build=useMemo(()=>(colors:ChartColors):ChartOption=>{
   const counts=rows.flatMap((r,y)=>cols.map((k,x)=>{
     const n=k==="unknown"?(dimension==="hate"?r.hate_unknown:r.sentiment_unknown):r[dimension][k]??0;
     return {value:[x,y,r.posts?n/r.posts:0],count:n,total:r.posts,id:r.id,key:k};
   }));
   return {animation:false,tooltip:{trigger:"item",renderMode:"richText",backgroundColor:colors.surface,borderColor:colors.line,textStyle:{color:colors.fg},
     formatter:(p:any)=>`${rows[p.value[1]].name} · ${names[cols[p.value[0]]]}\n${p.data.count}/${p.data.total} post · ${(p.value[2]*100).toFixed(1)}%`},
     grid:{left:Math.min(160,colors.width*.32),right:10,top:15,bottom:72},
     xAxis:{type:"category",data:cols.map(k=>names[k]),axisLabel:{color:colors.muted,interval:0,rotate:30,fontSize:10}},
     yAxis:{type:"category",data:rows.map(r=>r.name),inverse:true,axisLabel:{color:colors.muted,fontSize:11,width:Math.min(150,colors.width*.29),overflow:"truncate"}},
     visualMap:{min:0,max:1,text:["100%","0%"],orient:"horizontal",left:"center",bottom:3,textStyle:{color:colors.fg},inRange:{color:["#f1e9de","#b7cfcb","#397995"]}},
     series:[{type:"heatmap",data:counts,itemStyle:{borderColor:colors.surface,borderWidth:1},label:{show:true,formatter:(p:any)=>String(p.data.count),color:"#242b30",fontSize:10}}]};
 },[data,dimension,subject]); // rows derived from these inputs
 if(!rows.length)return <p className="meta p-4">Nessun soggetto nel perimetro.</p>;
 return <Chart build={build} height={Math.max(220,rows.length*25+100)} label="Matrice classificazioni dei post per soggetto" onSelect={e=>{
   const cell=e.data as {id?:string,key?:string,count?:number}|undefined;
   if(cell?.id&&cell.key&&cell.key!=="unknown"&&cell.count)onSelect(cell.id,cell.key);
 }}/>;
}
