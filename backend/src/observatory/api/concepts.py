from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from observatory.api.corpus import PostsEngine
from observatory.corpus.filters import FilterSpec

router=APIRouter(prefix="/concepts",tags=["concepts"])
Mode=Literal["preview","full"]
Kind=Literal["keyphrase","sentence"]
Hate=Literal["acceptable","inappropriate","offensive","violent"]
SaliencyKind=Literal["sentiment","hate_speech"]


class JobStatus(BaseModel):
    state:Literal["idle","loading","ready","error"]
    phase:str
    error:str|None
    done:int
    total:int
    cached:bool


class ConceptStatus(JobStatus):
    mode:Mode
    keyphrases:int
    sentences:int
    indexed_posts:int


class ConceptPin(BaseModel):
    anchor:str=Field(max_length=100)
    threshold:float=Field(default=.65,ge=-1,le=1)
    exact:bool=False


class WordFilter(BaseModel):
    source:Literal["post","comments"]="post"
    kind:SaliencyKind
    term:str=Field(min_length=1,max_length=512)


class ConceptQuery(ConceptPin):
    mode:Mode="preview"
    filters:FilterSpec=Field(default_factory=FilterSpec)
    hate:Hate|None=None
    pins:list[ConceptPin]=Field(default_factory=list,max_length=8)
    saliency_filter:WordFilter|None=None
    evidence_kind:Kind="sentence"
    evidence_scope:Literal["similar","context"]="similar"
    page:int=Field(default=1,ge=1,le=100000)


class ConceptSearch(BaseModel):
    mode:Mode="preview"
    filters:FilterSpec=Field(default_factory=FilterSpec)
    q:str=Field(default="",max_length=300)
    kind:Kind="keyphrase"


class ConceptHit(BaseModel):
    id:str
    text:str
    kind:Kind
    posts:int


class LabelCounts(BaseModel):
    sentiment:dict[str,int]
    hate:dict[str,int]
    sentiment_unknown:int
    hate_unknown:int


class ConceptGroup(LabelCounts):
    id:str
    text:str
    similarity:float
    posts:int
    occurrences:int


class SubjectGroup(LabelCounts):
    id:str
    name:str
    party:str
    posts:int


class Anchor(BaseModel):
    id:str
    kind:Kind
    text:str
    post_id:str


class WordAttribution(BaseModel):
    term:str
    score:float
    in_unit:bool


class ConceptEvidence(Anchor):
    profile_id:str|None
    name:str
    party:str
    sentiment:str|None
    hate:str|None
    date:str|None
    sentiment_scores:dict[str,float|None]
    hate_scores:dict[str,float|None]
    position:int|None
    similarity:float
    semantic_match:bool
    saliency:dict[str,list[WordAttribution]]


class WordAggregate(BaseModel):
    term:str
    posts:int
    score:float
    mean_abs:float


class ConceptPosition(BaseModel):
    x:float
    y:float


class ConceptRelation(BaseModel):
    source:str
    target:str
    kind:Literal["similar","cooccurrence"]
    value:float


class ConceptResult(LabelCounts):
    anchor:Anchor
    index_id:str
    model:str
    dataset_version:str
    snapshot:str
    embedding_snapshot:str
    mode:Mode
    excluded:int
    scope_posts:int
    population:int
    indexed_posts:int
    matched_posts:int
    keyphrases:int
    sentences:int
    context_keyphrases:int
    context_sentences:int
    related:list[ConceptGroup]
    cooccurring:list[ConceptGroup]
    positions:dict[str,ConceptPosition]
    relations:list[ConceptRelation]
    authors:list[SubjectGroup]
    parties:list[SubjectGroup]
    evidence:list[ConceptEvidence]
    evidence_total:int
    page:int
    saliency:dict[str,list[WordAggregate]]
    saliency_coverage:dict[str,int]


def service(request:Request,mode:Mode):
    return request.app.state.concepts[mode]


def check_busy(request:Request,selected):
    state=request.app.state
    services=[state.atlas,*state.atlas_layers.values(),*state.concepts.values(),state.comment_saliency]
    if any(s is not selected and s.state=="loading" for s in services):
        raise HTTPException(409,"È già in costruzione un altro indice semantico.")


@router.get("/status",response_model=ConceptStatus)
def status(request:Request,engine:PostsEngine,mode:Mode="preview"):
    return service(request,mode).status(engine)


@router.post("/start",response_model=ConceptStatus)
def start(request:Request,engine:PostsEngine,mode:Mode="preview"):
    with request.app.state.atlas_build_lock:
        selected=service(request,mode)
        check_busy(request,selected)
        return selected.start(engine)


@router.get("/comment-saliency/status",response_model=JobStatus)
def comment_status(request:Request,engine:PostsEngine):
    return request.app.state.comment_saliency.status(engine)


@router.post("/comment-saliency/start",response_model=JobStatus)
def comment_start(request:Request,engine:PostsEngine):
    with request.app.state.atlas_build_lock:
        selected=request.app.state.comment_saliency
        check_busy(request,selected)
        return selected.start(engine)


@router.post("/search",response_model=list[ConceptHit])
def search(payload:ConceptSearch,request:Request,engine:PostsEngine):
    return service(request,payload.mode).search(engine,payload.filters,payload.q,payload.kind)


@router.post("/query",response_model=ConceptResult)
def query(payload:ConceptQuery,request:Request,engine:PostsEngine):
    word=payload.saliency_filter
    return service(request,payload.mode).query(engine,payload.filters,payload.anchor,payload.threshold,payload.exact,
            [p.model_dump() for p in payload.pins],payload.hate,
            (word.source,word.kind,word.term) if word else None,payload.page,payload.evidence_kind,
            request.app.state.comment_saliency.data,payload.evidence_scope)
