"use client";

import { useMemo } from "react";
import { usePreferences } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { partyColor } from "@/lib/palette";
import Chart, { type ChartColors, type ChartOption, type ChartPointEvent } from "./Chart";

type Result = Schemas["AtlasResult"];
export type AtlasView = "map" | "network" | "timeline" | "treemap" | "matrix" | "sankey";
export type AtlasColor = "cluster" | "party" | "subcluster";
const PALETTE = ["#397995","#b96338","#77874c","#a65478","#7464af","#287c70","#ab8a40","#4772bf","#a45446","#7b8d9e","#c17a96","#6b925f","#b9552f","#5268a1","#b28b24","#43744b","#9660a4","#b64a5c","#247d96","#7d6346","#5b8d89","#a26f91","#487bba","#8b713a","#7f5787","#368a7a","#b4774e","#646d9e","#a44e83","#6a7c43","#8a655d","#478aab","#b98231"];
export const clusterColor = (id: number) => id < 0 ? "#92918d" : PALETTE[id % PALETTE.length];
type Selection = {cluster?:number; subcluster?:number; parties?:string[]; profiles?:string[]; month?:string};
export const viewDescriptions:Record<AtlasView,string> = {
  map:"Ogni punto è un post. Clicca per i vicini semantici; seleziona un’area per filtrare tutti i post al suo interno, non solo i punti disegnati.",
  network:"Archi: i due baricentri di tema più vicini per coseno nello spazio originale. Clicca un nodo per esplorare il tema.",
  treemap:"Area proporzionale ai post. Clicca un tema o un sottotema per restringere tutte le viste.",
  matrix:"Coseno tra baricentri dei soggetti (minimo 5 post; scala adattata al minimo osservato). Clicca una cella per confrontare i due soggetti; non misura accordo ideologico.",
  sankey:"Flussi dai principali partiti ai principali temi, larghezza proporzionale ai post. Clicca un nodo o un arco per filtrare.",
  timeline:"Conteggi mensili dei primi sei temi assegnati. Clicca una data per filtrare mese e tema.",
};

export default function AtlasVisual({ data, view, color, focus, brushActive, onPoint, onSelect, onRegion, compact=false, matrixMode="party" }:{
  data: Result; view: AtlasView; color: AtlasColor; focus: string | null; brushActive: boolean;
  onPoint:(id:string)=>void; onSelect:(selection:Selection)=>void; onRegion:(range:number[])=>void; compact?:boolean; matrixMode?:"party"|"profile";
}) {
  const { theme } = usePreferences();
  const plotted = useMemo(() => data.points.map(p => ({
    name: p.name, value: [p.x,p.y,p.id],
    itemStyle: {color: color === "party" ? partyColor(p.party,theme) : clusterColor(color==="subcluster"?p.subcluster:p.cluster),
      opacity: p.id === focus ? 1 : .65, borderColor: p.id === focus ? "#fff" : "transparent", borderWidth: p.id===focus ? 2 : 0},
    symbolSize: p.id === focus ? 12 : data.points.length>5000?4:5,
  })),[data.points,color,theme,focus]);
  const nodes=useMemo(()=>data.clusters.filter(c=>c.id!==-1),[data.clusters]);
  const top=nodes.slice(0,6);
  const matrix=matrixMode==="party"?data.similarities:data.profile_similarities;
  const keys=[...new Set(matrix.map(p=>p.left))];
  const matrixMin=matrix.length?Math.max(-1,Math.min(.95,Math.floor(Math.min(...matrix.map(s=>s.similarity))*20)/20)):0;
  const names=keys.map(k=>matrixMode==="party"?k:data.profiles.find(p=>p.id===k)?.name??k);

  const flowParties=data.parties.slice(0,10);
  const flowThemes=data.clusters.slice(0,12);
  const flowCells=data.flows.filter(f=>flowParties.some(p=>p.party===f.party)&&flowThemes.some(c=>c.id===f.cluster));
  const graphNodes=[
    ...flowParties.filter(p=>flowCells.some(f=>f.party===p.party)).map(p=>({name:"p:"+p.party,display:p.party,value:flowCells.filter(f=>f.party===p.party).reduce((a,f)=>a+f.count,0),parties:[p.party],itemStyle:{color:partyColor(p.party,theme)}})),
    ...flowThemes.filter(c=>flowCells.some(f=>f.cluster===c.id)).map(c=>({name:"c:"+c.id,display:c.label,value:flowCells.filter(f=>f.cluster===c.id).reduce((a,f)=>a+f.count,0),cluster:c.id,itemStyle:{color:clusterColor(c.id)}})),
  ];
  const build=useMemo(()=>(colors: ChartColors):ChartOption=>{
    const tip={trigger:"item",renderMode:"richText",backgroundColor:colors.surface,textStyle:{color:colors.fg},borderColor:colors.line};
    if(view==="treemap"){
      return {tooltip:{...tip,formatter:(p:any)=>`${p.name}\n${p.value} post`},
        series:[{type:"treemap",roam:false,nodeClick:false,breadcrumb:{show:false},left:5,right:5,top:5,bottom:5,
          upperLabel:{show:true,height:22,color:"#fff",fontSize:11},label:{show:true,color:"#fff",fontSize:11,overflow:"truncate"},
          levels:[{itemStyle:{borderColor:colors.surface,borderWidth:3,gapWidth:3}},{itemStyle:{borderColor:colors.surface,borderWidth:2,gapWidth:1}}],
          data:data.clusters.map(c=>({name:c.label,value:c.count,cluster:c.id,itemStyle:{color:clusterColor(c.id)},
            children:data.subclusters.filter(s=>s.parent===c.id).map(s=>({name:s.label,value:s.count,cluster:c.id,subcluster:s.id,itemStyle:{color:clusterColor(s.id)}}))}))}]};
    }
    if(view==="matrix"){
      return {tooltip:{...tip,formatter:(e:any)=>`${names[e.value[0]]} / ${names[e.value[1]]}\nCoseno: ${Number(e.value[2]).toFixed(3)}`},
        grid:{left:Math.min(150,colors.width*.25),right:20,top:20,bottom:Math.min(150,colors.width*.25)},
        xAxis:{type:"category",data:names,axisLabel:{color:colors.muted,rotate:40,interval:0,fontSize:10,overflow:"truncate",width:115}},
        yAxis:{type:"category",data:names,axisLabel:{color:colors.muted,fontSize:10,overflow:"truncate",width:115}},
        visualMap:{min:matrixMin,max:1,orient:"horizontal",calculable:false,left:"center",bottom:5,text:[ "1.00", matrixMin.toFixed(2) ],textStyle:{color:colors.fg},inRange:{color:["#f0e2d4","#a6c4c6","#3b8c96"]}},
        series:[{type:"heatmap",data:matrix.map(s=>[keys.indexOf(s.left),keys.indexOf(s.right),s.similarity]),
          label:{show:keys.length<=9,formatter:(p:any)=>Number(p.value[2]).toFixed(2),fontSize:10,color:"#222"},itemStyle:{borderColor:colors.surface,borderWidth:1}}]};
    }
    if(view==="sankey"){
      return {animation:false,tooltip:{...tip,formatter:(p:any)=>p.dataType==="edge"?`${p.data.parties[0]} → ${data.clusters.find(c=>c.id===p.data.cluster)?.label}\n${p.data.value} post`:`${p.data.display}\n${p.data.value} post`},
        series:[{type:"sankey",left:10,right:Math.min(205,colors.width*.31),top:15,bottom:15,nodeWidth:14,nodeGap:10,draggable:false,
          label:{color:colors.fg,fontSize:10,width:Math.min(190,colors.width*.29),overflow:"truncate",formatter:(p:any)=>String(p.data.display)},emphasis:{focus:"adjacency"},
          data:graphNodes,links:flowCells.map(f=>({source:"p:"+f.party,target:"c:"+f.cluster,value:f.count,parties:[f.party],cluster:f.cluster})),
          lineStyle:{color:"source",opacity:.28,curveness:.45}}]};
    }
    if(view==="network"){
      return {tooltip:{...tip,formatter:(p:any)=>p.dataType==="edge" ? `Coseno tra baricentri: ${Number(p.data.value).toFixed(3)}` : `${p.name}\n${p.data.count} post`},
        series:[{type:"graph",layout:"none",roam:true,left:"7%",right:"7%",top:"8%",bottom:"9%",
          data:nodes.map(c=>({id:String(c.id),name:c.label,x:c.x,y:-c.y,value:c.count,count:c.count,cluster:c.id,
            symbolSize:Math.min(58,12+Math.sqrt(c.count)*1.1),itemStyle:{color:clusterColor(c.id)},label:{show:nodes.length<=18,position:"bottom",fontSize:11,color:colors.fg}})),
          links:data.links.map(e=>({source:String(e.source),target:String(e.target),value:e.similarity,lineStyle:{width:1+Math.max(0,e.similarity)*2,opacity:.55}})),
          lineStyle:{color:colors.muted},emphasis:{focus:"adjacency",label:{show:true}}}]};
    }
    if(view==="timeline"){
      const keys=[...new Set(data.months.map(p=>p.month))].sort();
      const months:string[]=[];
      if(keys.length){const d=new Date(keys[0]+"-01T00:00:00Z");while(d.toISOString().slice(0,7)<=keys[keys.length-1]){months.push(d.toISOString().slice(0,7));d.setUTCMonth(d.getUTCMonth()+1);}}
      const counts=new Map(data.months.map(p=>[p.month+":"+p.cluster,p.count]));
      return {tooltip:{...tip,trigger:"axis"},legend:{type:"scroll",bottom:0,textStyle:{color:colors.fg}},grid:{left:46,right:24,top:25,bottom:78},
        xAxis:{type:"category",data:months,axisLabel:{color:colors.muted}},yAxis:{type:"value",minInterval:1,axisLabel:{color:colors.muted},splitLine:{lineStyle:{color:colors.line}}},
        dataZoom:[{type:"inside"},{type:"slider",bottom:34,height:17}],series:top.map(c=>({type:"line",name:c.label,showSymbol:true,symbolSize:4,smooth:false,
          areaStyle:{opacity:.12},itemStyle:{color:clusterColor(c.id)},data:months.map(m=>({value:counts.get(m+":"+c.id)??0,month:m,cluster:c.id}))}))};
    }
    const [minX,maxX,minY,maxY]=data.bounds;
    const px=(maxX-minX)*.03||1,py=(maxY-minY)*.03||1;
    return {animation:false,tooltip:{...tip,formatter:(e:any)=>{
      const p=data.points[e.dataIndex];if(!p)return "";
      const c=data.clusters.find(c=>c.id===p.cluster);
      return `${p.name} · ${p.party}\n${p.date??"Data non indicata"}\n${c?.label??""}`;
    }},grid:{left:12,right:12,top:28,bottom:12},
      xAxis:{type:"value",min:minX-px,max:maxX+px,show:false},yAxis:{type:"value",min:minY-py,max:maxY+py,show:false},
      dataZoom:[{type:"inside",xAxisIndex:0,filterMode:"none"},{type:"inside",yAxisIndex:0,filterMode:"none"}],
      toolbox:{top:0,right:8,feature:{brush:{type:["rect","clear"],title:{rect:"Seleziona una regione",clear:"Pulisci selezione grafica"}},restore:{title:"Ripristina zoom"}},iconStyle:{borderColor:colors.muted}},
      brush:{toolbox:["rect","clear"],seriesIndex:0,xAxisIndex:0,yAxisIndex:0,brushMode:"single",brushStyle:{borderColor:colors.accent,color:"rgba(170,100,100,.10)"},outOfBrush:{opacity:.15}},
      series:[{type:"scatter",data:plotted,progressive:0,emphasis:{scale:2}},
        ...(color==="cluster"?[{type:"scatter",silent:true,symbolSize:0,z:5,tooltip:{show:false},
          data:nodes.slice(0,12).map(c=>({name:c.keywords.slice(0,2).join(" · ")||c.label,value:[c.x,c.y]})),
          label:{show:true,position:"top",formatter:"{b}",color:colors.fg,backgroundColor:colors.surface,padding:[2,4],borderRadius:3,fontSize:10},
          labelLayout:{hideOverlap:true}}]:[])]};
  // Every option comes from the same server result.
  },[data,view,plotted,nodes,color,theme,matrixMode]); // eslint-disable-line react-hooks/exhaustive-deps
  function select(e:ChartPointEvent){
    if(view==="map"){if(e.seriesIndex===0&&data.points[e.dataIndex])onPoint(data.points[e.dataIndex].id);return;}
    if(view==="matrix"){const v=e.value as number[];if(v&&keys[v[0]]&&keys[v[1]]){const selected=[...new Set([keys[v[0]],keys[v[1]]])];onSelect(matrixMode==="party"?{parties:selected}:{profiles:selected});}return;}
    if(view==="network"&&e.dataType==="edge")return;
    const d=e.data as Selection|undefined;
    if(d&&(d.cluster!==undefined||d.parties||d.month))onSelect(d);
  }
  if(view==="matrix"&&!matrix.length)return <div className="min-h-48 grid place-content-center p-4 text-muted">Nessun soggetto con almeno cinque post nel perimetro.</div>;
  if(view==="sankey"&&!flowCells.length)return <div className="min-h-48 grid place-content-center p-4 text-muted">Nessun flusso nel perimetro.</div>;
  return <Chart build={build} height={compact?340:500} label={viewDescriptions[view]} onSelect={select}
    brushActive={view==="map"?brushActive:undefined} onBrushRange={view==="map"?onRegion:undefined}/>;
}
