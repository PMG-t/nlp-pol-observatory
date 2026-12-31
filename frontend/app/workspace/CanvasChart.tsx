"use client";
import {useMemo} from "react";
import Chart,{type ChartColors,type ChartOption} from "@/components/Chart";
import AtlasVisual,{type AtlasView} from "@/components/AtlasVisual";
import {ConceptGraph} from "@/components/ConceptVisuals";
import type {Schemas} from "@/lib/client";
import {displayLabel,type Facet} from "./canvas-model";
export type View="table"|"bar"|"line"|"scatter"|"heatmap"|"network"|"sankey"|"treemap"|"pie"|"map"|"concept";
export type Row=Schemas["Row"];
export const views=(data?:Schemas["NodeResult"]):View[]=>{
 if(data?.atlas)return ["map","network","treemap","heatmap","sankey","line","table"];
 if(data?.concept)return ["concept","heatmap","network","sankey","bar","scatter","table"];
 if(data?.rows.some(r=>r.value!=null))return ["heatmap","network","scatter","table"];
 if(data?.rows.some(r=>r.split_key!=null))return ["heatmap","sankey","network","bar","line","scatter","table"];
 return ["bar","treemap","pie","line","scatter","table"];
};
const trim=(s:string)=>s.length>30?s.slice(0,29)+"…":s;
const palette=["#397995","#b96338","#77874c","#a65478","#7464af","#287c70","#ab8a40","#4772bf"];
export default function CanvasChart({data,view,onRow,onConcept,onAtlas,onPoint,onRegion,onFacet}:{data:Schemas["NodeResult"];view:View;onRow:(r:Row)=>void;onConcept:(id:string,text:string)=>void;onAtlas:(s:{cluster?:number;subcluster?:number;parties?:string[];profiles?:string[];month?:string})=>void;onPoint:(id:string)=>void;onRegion:(r:number[])=>void;onFacet?:(facets:Facet[],label:string)=>void}){
 const rows=useMemo(()=>data.rows.map(r=>({...r,label:displayLabel(r.label,r.facets?.[0]?.dimension),split_label:r.split_label?displayLabel(r.split_label,r.facets?.[1]?.dimension):r.split_label})),[data.rows]);
 const build=useMemo(()=>(colors:ChartColors):ChartOption=>{
   const tip={trigger:"item",renderMode:"richText",backgroundColor:colors.surface,textStyle:{color:colors.fg},borderColor:colors.line,
     formatter:(p:any)=>{const r=p.data?.row as Row|undefined;return r? r.label+(r.split_label?" · "+r.split_label:"")+"\n"+(r.value!=null?"Coseno "+r.value.toFixed(3):r.count+" osservazioni · "+r.posts+" post"):p.name??"";}};
   const measured=rows.some(r=>r.value!=null);
   const paired=rows.some(r=>r.split_key!=null);
   const left=[...new Map(rows.map(r=>[r.key,r.label])).entries()];
   const right=[...new Map(rows.filter(r=>r.split_key!=null).map(r=>[r.split_key!,r.split_label??r.split_key!])).entries()];
   const axis={axisLabel:{color:colors.muted,fontSize:10,overflow:"truncate",width:85},axisLine:{lineStyle:{color:colors.line}},splitLine:{lineStyle:{color:colors.line}}};
   if(view==="network"||view==="sankey"){
     const nodeFacet=(k:string,side:"a"|"b")=>{const r=rows.find(r=>side==="a"?r.key===k:r.split_key===k);const f=r?.facets?.[measured||side==="a"?0:1];return f?[{...f,values:[k]}]:[];};
     const nodes=[...left.map(([k,label])=>({name:"a:"+k,display:label,facets:nodeFacet(k,"a"),itemStyle:{color:palette[0]}})),...(measured?[]:right.map(([k,label])=>({name:"b:"+k,display:label,facets:nodeFacet(k,"b"),itemStyle:{color:palette[1]}})))];
     const edges=rows.filter(r=>r.split_key!=null&&(r.value??r.count)>0).map(r=>({source:"a:"+r.key,target:(measured?"a:":"b:")+r.split_key,value:r.value??r.count,row:r,lineStyle:{opacity:.4,width:Math.max(1,measured?(r.value??0)*5:1)}}));
     if(measured)right.forEach(([k,label])=>{if(!nodes.some(n=>n.name==="a:"+k))nodes.push({name:"a:"+k,display:label,facets:nodeFacet(k,"b"),itemStyle:{color:palette[1]}})});
     return {tooltip:tip,animation:false,series:[{type:view==="sankey"?"sankey":"graph",layout:"circular",roam:true,top:15,bottom:15,left:15,right:75,nodeWidth:12,nodeGap:6,data:nodes.map(n=>({...n,symbolSize:20,label:{show:true,formatter:trim(n.display),color:colors.fg,fontSize:10}})),links:edges,label:{formatter:(p:any)=>trim(p.data.display??p.name),color:colors.fg,fontSize:10},lineStyle:{color:"source",opacity:.4},emphasis:{focus:"adjacency"}}]};
   }
   if(view==="heatmap"){
     const all=measured?[...new Map([...left,...right]).entries()]:left, columns=measured?all:right;
     return {tooltip:tip,grid:{left:90,right:18,top:8,bottom:70},xAxis:{...axis,type:"category",data:columns.map(x=>trim(x[1])),axisLabel:{...axis.axisLabel,rotate:35}},yAxis:{...axis,type:"category",data:all.map(x=>trim(x[1]))},visualMap:{min:0,max:measured?1:Math.max(1,...rows.map(r=>r.count)),show:false,inRange:{color:["#e7e5df","#45869a","#19465a"]}},series:[{type:"heatmap",data:rows.filter(r=>r.split_key!=null).flatMap(r=>{const x=columns.findIndex(v=>v[0]===r.split_key),y=all.findIndex(v=>v[0]===r.key),v=r.value??r.count;return [{value:[x,y,v],row:r},...(measured?[{value:[y,x,v],row:r}]:[])];})}]};
   }
   if(view==="treemap"||view==="pie")return {tooltip:tip,series:[{type:view,data:rows.map((r,i)=>({name:trim(r.label),value:r.count,row:r,itemStyle:{color:palette[i%palette.length]}})),radius:["30%","74%"],roam:false,nodeClick:false,breadcrumb:{show:false},label:{show:true,fontSize:10,color:view==="pie"?colors.fg:"#fff",overflow:"truncate"}}]};
   if(view==="scatter")return {tooltip:tip,grid:{left:48,right:15,top:12,bottom:34},xAxis:{...axis,type:"value",name:measured?"Post":"Post distinti"},yAxis:{...axis,type:"value",name:measured?"Coseno":"Osservazioni"},series:[{type:"scatter",symbolSize:10,data:rows.map(r=>({value:[r.posts,r.value??r.count],row:r,itemStyle:{color:palette[0]}}))}]};
   const seriesKeys=paired?right:[["",""]];
   const categories=view==="line"?[...left].sort((a,b)=>a[0].localeCompare(b[0])):left;
   return {tooltip:tip,legend:paired?{type:"scroll",bottom:0,textStyle:{color:colors.fg,fontSize:10}}:undefined,grid:{left:45,right:15,top:8,bottom:paired?70:48},xAxis:{...axis,type:"category",data:categories.map(x=>trim(x[1])),axisLabel:{...axis.axisLabel,rotate:28}},yAxis:{...axis,type:"value"},series:seriesKeys.map(([s,label],i)=>({name:label,type:view==="line"?"line":"bar",itemStyle:{color:palette[i%palette.length]},data:categories.map(([k])=>{const r=rows.find(r=>r.key===k&&(!paired||r.split_key===s));return r?{value:r.count,row:r}:null;})}))};
 },[rows,view]);
 if(data.atlas&&view!=="table")return <AtlasVisual data={data.atlas} view={({heatmap:"matrix",line:"timeline"}[view as "heatmap"|"line"]??view) as AtlasView} color="cluster" focus={null} brushActive={view==="map"} onPoint={onPoint} onSelect={onAtlas} onRegion={onRegion} compact/>;
 if(data.concept&&view==="concept")return <ConceptGraph data={data.concept} relation="both" color="hate" layout="local" onNavigate={onConcept}/>;
 if(view==="table"||!rows.length)return <div className="canvas-table nowheel nodrag">{data.concept&&!rows.length?<>{data.concept.related.map(r=><button key={r.id} onClick={()=>onConcept(r.id,r.text)}><span>{r.text}</span><b>{r.posts}</b></button>)}</>:data.atlas?<>{data.atlas.clusters.map(r=><button key={r.id} onClick={()=>onAtlas({cluster:r.id})}><span>{r.label}</span><b>{r.count}</b></button>)}</>:rows.length?rows.map((r,i)=><button key={i} onClick={()=>onRow(r)}><span>{r.label}{r.split_label&&" · "+r.split_label}</span><b>{r.value!=null?r.value.toFixed(3):r.count.toLocaleString("it")}</b></button>):<p className="meta p-2">Nessun dato nell’intersezione.</p>}</div>;
 return <div className="nodrag nowheel"><Chart build={build} height={205} label="Visualizzazione della selezione" onSelect={e=>{const point=e.data as {row?:Row;facets?:Facet[];display?:string}|undefined;if(point?.row)onRow(point.row);else if(point?.facets?.length)onFacet?.(point.facets,point.display??e.name);}}/></div>;
}
