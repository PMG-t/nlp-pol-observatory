// Validate the event contract at the HTTP/browser boundary.
// A root created by an older agent may not carry the default parents=[].
import type {Item,Result} from "./canvas-model";

export type AgentNode=Pick<Item,"id"|"title"|"parents"|"operation"|"input"|"view"|"agentReport">;
export type AgentPatch=
 | {seq:number;kind:"patch";op:"upsert";node:AgentNode;result:Result;before?:AgentNode}
 | {seq:number;kind:"patch";op:"delete";ids:string[];before?:AgentNode[]};

function record(value:unknown):value is Record<string,unknown>{
 return typeof value==="object"&&value!==null&&!Array.isArray(value);
}
function ids(value:unknown):value is string[]{
 return Array.isArray(value)&&value.every(id=>typeof id==="string"&&id.length>0);
}
export function normalizeAgentNode(value:unknown):AgentNode{
 if(!record(value)||typeof value.id!=="string"||!value.id||typeof value.title!=="string"||
    !record(value.operation)||typeof value.operation.kind!=="string"){
  throw Error("Contratto del nodo AI non valido: mancano ID, titolo o operazione.");
 }
 // Missing is the only backward-compatible default. Null, strings and other
 // malformed lists remain errors; do not silently disconnect an existing branch.
 const parents=value.parents===undefined?[]:value.parents;
 if(!ids(parents)||parents.includes(value.id)||new Set(parents).size!==parents.length){
  throw Error("Contratto del nodo AI non valido: dipendenze del nodo "+value.id+".");
 }
 return {...value,parents:[...parents]} as AgentNode;
}
export function normalizeAgentPatch(value:unknown):AgentPatch{
 if(!record(value)||value.kind!=="patch"||typeof value.seq!=="number"){
  throw Error("Evento Canvas AI non valido.");
 }
 if(value.op==="upsert"){
  if(!record(value.result))throw Error("Risultato del nodo AI assente.");
  return {...value,node:normalizeAgentNode(value.node),
    ...(value.before===undefined?{}:{before:normalizeAgentNode(value.before)})} as AgentPatch;
 }
 if(value.op==="delete"&&ids(value.ids)){
  return {...value,ids:[...value.ids]} as AgentPatch;
 }
 throw Error("Operazione del nodo AI non valida.");
}
