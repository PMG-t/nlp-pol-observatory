from typing import Literal

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field, model_validator

from observatory.api.corpus import PostsEngine
from observatory.api.schemas import PostItem
from observatory.corpus.filters import FilterSpec
from observatory.semantic.atlas import AtlasService, SAMPLE_SIZE

router = APIRouter(prefix="/semantic/atlas", tags=["semantic-atlas"])


class AtlasStatus(BaseModel):
    state: Literal["idle", "loading", "ready", "error"]
    phase: str
    error: str | None
    done: int
    total: int
    cached: bool
    sample_limit: int


Layer = Literal["caption_sample", "caption_full", "sentences", "keyphrases", "comments", "comment_keyphrases"]


class AtlasConstraint(BaseModel):
    layer: Layer
    cluster: int | None = None
    subcluster: int | None = None
    rectangle: list[float] | None = Field(default=None, min_length=4, max_length=4)

    @model_validator(mode="after")
    def check_rectangle(self):
        if self.rectangle is not None:
            import math
            a,b,c,d = self.rectangle
            if not all(map(math.isfinite, self.rectangle)) or a > b or c > d:
                raise ValueError("Regione non valida")
        return self


class AtlasQuery(BaseModel):
    layer: Layer = "caption_sample"
    subcluster: int | None = None
    rectangle: list[float] | None = Field(default=None, min_length=4, max_length=4)
    constraints: list[AtlasConstraint] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def check_rectangle(self):
        import math
        if self.rectangle is not None:
            a,b,c,d = self.rectangle
            if not all(map(math.isfinite, self.rectangle)) or a > b or c > d:
                raise ValueError("Regione non valida")
        return self

    filters: FilterSpec = Field(default_factory=FilterSpec)
    cluster: int | None = None
    region: list[str] | None = Field(default=None, max_length=SAMPLE_SIZE)
    focus: str | None = None
    page: int = Field(default=1, ge=1)


class AtlasPoint(BaseModel):
    id: str
    party: str
    profile_id: str | None
    name: str
    date: str | None
    cluster: int
    subcluster: int
    x: float
    y: float


class AtlasCluster(BaseModel):
    id: int
    count: int
    keywords: list[str]
    label: str
    representative: str
    x: float
    y: float


class AtlasLink(BaseModel):
    source: int
    target: int
    similarity: float


class AtlasEvidence(PostItem):
    similarity: float | None = None


class AtlasSubcluster(BaseModel):
    id: int
    parent: int
    count: int
    label: str


class AtlasParty(BaseModel):
    party: str
    count: int


class AtlasProfile(BaseModel):
    id: str
    name: str
    party: str
    count: int


class AtlasFlow(BaseModel):
    party: str
    cluster: int
    count: int


class AtlasMonth(BaseModel):
    month: str
    cluster: int
    count: int


class AtlasSimilarity(BaseModel):
    left: str
    right: str
    similarity: float


class AtlasResult(BaseModel):
    layer: Layer
    source_rows: int
    other_space_rows: int
    subclusters: list[AtlasSubcluster]
    parties: list[AtlasParty]
    profiles: list[AtlasProfile]
    flows: list[AtlasFlow]
    months: list[AtlasMonth]
    similarities: list[AtlasSimilarity]
    profile_similarities: list[AtlasSimilarity]

    atlas_id: str
    model: str
    dataset_version: str
    dimensions: int
    snapshot: str
    embedding_snapshot: str
    candidate_count: int
    method: str
    seed: int
    population: int
    atlas_count: int
    matched_count: int
    selected_count: int
    bounds: list[float]
    points: list[AtlasPoint]
    clusters: list[AtlasCluster]
    links: list[AtlasLink]
    evidence: list[AtlasEvidence]
    evidence_total: int
    page: int


def get_layer(request: Request, layer: Layer) -> AtlasService:
    return request.app.state.atlas if layer == "caption_sample" else request.app.state.atlas_layers[layer]


@router.get("/status", response_model=AtlasStatus)
def status(request: Request, engine: PostsEngine, layer: Layer = "caption_sample"):
    return get_layer(request, layer).status(engine)


@router.post("/start", response_model=AtlasStatus)
def start(request: Request, engine: PostsEngine, layer: Layer = "caption_sample"):
    # One expensive build at a time on the local workstation.
    with request.app.state.atlas_build_lock:
        atlas = get_layer(request, layer)
        services = [request.app.state.atlas, *request.app.state.atlas_layers.values(),
                    *request.app.state.concepts.values(), request.app.state.comment_saliency]
        if any(s is not atlas and s.state == "loading" for s in services):
            raise HTTPException(409, "È già in costruzione un altro livello semantico.")
        return atlas.start(engine)


@router.post("/query", response_model=AtlasResult)
def query(payload: AtlasQuery, request: Request, engine: PostsEngine):
    atlas = get_layer(request, payload.layer)
    allowed = None
    for selection in payload.constraints:
        parent = get_layer(request, selection.layer)
        ids = parent.membership(selection.cluster, selection.subcluster, selection.rectangle)
        allowed = ids if allowed is None else allowed & ids
    return atlas.query(engine, payload.filters, payload.cluster, payload.region, payload.focus, payload.page,
                       payload.subcluster, payload.rectangle, allowed)
