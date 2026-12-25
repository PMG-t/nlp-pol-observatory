"""Semantic search. Searching spends money, so it is a POST that other websites cannot trigger."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from observatory.api import schemas
from observatory.api.corpus import PostsEngine
from observatory.semantic.service import SemanticService

router = APIRouter(prefix="/semantic", tags=["semantic"])


def semantic_dependency(request: Request) -> SemanticService:
    return request.app.state.semantic


Semantic = Annotated[SemanticService, Depends(semantic_dependency)]


@router.get("/status", response_model=schemas.SemanticStatus)
def status(semantic: Semantic) -> dict:
    return semantic.status()


@router.post("/search", response_model=schemas.SemanticResults)
def search(payload: schemas.SemanticQuery, semantic: Semantic, engine: PostsEngine) -> dict:
    return semantic.search(engine, payload.q, payload.filters, payload.limit)


@router.get("/similar/{post_id}", response_model=schemas.SemanticResults)
def similar(
    post_id: str, semantic: Semantic, engine: PostsEngine, limit: Annotated[int, Query(ge=1, le=20)] = 6
) -> dict:
    return semantic.similar(engine, post_id, limit)
