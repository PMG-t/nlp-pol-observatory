"""Short polling API: long AI/data steps stay off the Next.js proxy request."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from observatory.api.corpus import PostsEngine
from observatory.investigation.agent_models import RunRequest

router=APIRouter(prefix='/investigation/agent',tags=['canvas-agent'])

class Approval(BaseModel):
    approval_id: str
    allow: bool

@router.get('/status')
def status(request:Request):
    return request.app.state.analyst.status()

@router.post('/runs',status_code=202)
def start(payload:RunRequest,request:Request,engine:PostsEngine):
    return request.app.state.canvas_agent.start(payload,engine,request.app.state).poll()

def find(request,id):
    run=request.app.state.canvas_agent.get(id)
    if run is None:raise HTTPException(404,'Indagine non più in memoria. I nodi ricevuti restano nel browser; avvia una nuova richiesta senza reinviare quella precedente.')
    return run

@router.get('/runs/{id}')
def poll(id:str,request:Request,after:int=0):
    return find(request,id).poll(max(0,after))

@router.post('/runs/{id}/stop')
def stop(id:str,request:Request):
    run=find(request,id);run.cancel();return {'accepted':True}

@router.post('/runs/{id}/approval')
def approval(id:str,payload:Approval,request:Request):
    run=find(request,id);run.approve(payload.approval_id,payload.allow);return {'accepted':True}

@router.get('/lookup')
def lookup(workspace_id:str,request_id:str,request:Request):
    run=request.app.state.canvas_agent.lookup(workspace_id,request_id)
    if run is None:raise HTTPException(404,'Esecuzione non trovata.')
    return run.poll()
