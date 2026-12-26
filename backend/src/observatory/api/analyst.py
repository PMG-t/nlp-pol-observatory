"""AI analyst. Asking spends money, so it is a JSON POST that other websites cannot trigger."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from observatory.analyst.service import AnalystService
from observatory.api import schemas
from observatory.api.corpus import PostsEngine

router = APIRouter(prefix="/analyst", tags=["analyst"])


def analyst_dependency(request: Request) -> AnalystService:
    return request.app.state.analyst


Analyst = Annotated[AnalystService, Depends(analyst_dependency)]


@router.get("/status", response_model=schemas.AnalystStatus)
def status(analyst: Analyst) -> dict:
    return analyst.status()


@router.post("/ask", response_model=schemas.Answer)
def ask(payload: schemas.Question, analyst: Analyst, engine: PostsEngine) -> dict:
    return analyst.ask(engine, payload.question, payload.previous, payload.history)
