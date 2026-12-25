"""Corpus endpoints: status, filtered analyses, records and physical dataset description."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from observatory.api import schemas
from observatory.corpus import dataset, quality, queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec

router = APIRouter()


def engine_dependency(request: Request) -> CorpusEngine:
    return request.app.state.engine


def posts_engine(engine: CorpusEngine = Depends(engine_dependency)) -> CorpusEngine:
    engine.require("posts")
    return engine


Engine = Annotated[CorpusEngine, Depends(engine_dependency)]
PostsEngine = Annotated[CorpusEngine, Depends(posts_engine)]


def filter_spec(
    q: str | None = None,
    party: Annotated[list[str] | None, Query()] = None,
    profile: Annotated[list[str] | None, Query()] = None,
    topic: Annotated[list[str] | None, Query()] = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sentiment: Literal["positive", "neutral", "negative"] | None = None,
    min_comments: int | None = None,
) -> FilterSpec:
    return FilterSpec(
        q=q, party=party or [], profile=profile or [], topic=topic or [], date_from=date_from,
        date_to=date_to, sentiment=sentiment, min_comments=min_comments,
    )


Filters = Annotated[FilterSpec, Depends(filter_spec)]


@router.get("/corpus/status", tags=["corpus"], response_model=schemas.CorpusStatus)
def status(engine: Engine) -> dict:
    engine.start()
    return engine.status()


@router.post("/corpus/reload", tags=["corpus"], response_model=schemas.CorpusStatus)
def reload(engine: Engine) -> dict:
    engine.start(retry=True)
    return engine.status()


@router.get("/corpus/quality", tags=["corpus"], response_model=schemas.QualityReport)
def quality_report(engine: PostsEngine) -> dict:
    return quality.report(engine)


@router.get("/corpus/dataset", tags=["dataset"], response_model=schemas.DatasetDescription)
def dataset_description(engine: Engine) -> dict:
    return dataset.describe(engine)


@router.get("/corpus/dataset/{table}/sample", tags=["dataset"], response_model=schemas.Sample)
def dataset_sample(table: str, engine: Engine) -> dict:
    try:
        return dataset.sample(engine, table)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.get("/facets", tags=["analytics"], response_model=schemas.Facets)
def facets(engine: PostsEngine) -> dict:
    return queries.facets(engine)


@router.get("/overview", tags=["analytics"], response_model=schemas.Overview)
def overview(engine: PostsEngine, spec: Filters) -> dict:
    return queries.overview(engine, spec)


@router.get("/compare", tags=["analytics"], response_model=schemas.Comparison)
def compare(
    engine: PostsEngine,
    spec: Filters,
    measure: Literal["topics", "terms"] = "topics",
    term: Annotated[list[str] | None, Query(max_length=6)] = None,
) -> dict:
    return queries.compare(engine, spec, measure, term or [])


@router.get("/posts", tags=["records"], response_model=schemas.PostPage)
def posts(
    engine: PostsEngine,
    spec: Filters,
    sort: Literal["recent", "oldest", "comments"] = "recent",
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict:
    return queries.search_posts(engine, spec, sort, page, size)


@router.get("/posts/{post_id}", tags=["records"], response_model=schemas.PostDetail)
def post(post_id: str, engine: PostsEngine, q: str | None = None) -> dict:
    result = queries.post_detail(engine, post_id, q)
    if result is None:
        raise HTTPException(404, "Post non presente nello snapshot")
    return result


@router.get("/profiles", tags=["entities"], response_model=schemas.ProfileList)
def profiles(engine: PostsEngine, date_from: date | None = None, date_to: date | None = None) -> dict:
    return queries.list_profiles(engine, date_from, date_to)


@router.get("/profiles/{profile_id}", tags=["entities"], response_model=schemas.ProfileDetail)
def profile(
    profile_id: str, engine: PostsEngine, date_from: date | None = None, date_to: date | None = None
) -> dict:
    result = queries.profile_detail(engine, profile_id, date_from, date_to)
    if result is None:
        raise HTTPException(404, "Profilo non presente nello snapshot")
    return result


@router.get("/suggest", tags=["records"], response_model=schemas.Suggestions)
def suggest(engine: PostsEngine, q: Annotated[str, Query(min_length=1, max_length=80)]) -> dict:
    return queries.suggest(engine, q)
