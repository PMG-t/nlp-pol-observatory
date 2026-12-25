"""Semantic lab. Actions that spend money need a JSON body, so other websites cannot trigger them."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from observatory.api import schemas
from observatory.api.corpus import PostsEngine
from observatory.lab.service import LabService

router = APIRouter(prefix="/lab", tags=["lab"])


def lab_dependency(request: Request) -> LabService:
    return request.app.state.lab


Lab = Annotated[LabService, Depends(lab_dependency)]


@router.get("/definitions", response_model=list[schemas.CriterionVersion])
def definitions(lab: Lab) -> list:
    return lab.definitions()


@router.post("/definitions", response_model=schemas.Definition, status_code=201)
def create_definition(payload: schemas.Criterion, lab: Lab) -> dict:
    return lab.create_definition(payload.model_dump())


@router.get("/definitions/{definition_id}", response_model=schemas.Definition)
def definition(definition_id: str, lab: Lab) -> dict:
    return lab.definition(definition_id)


@router.post("/definitions/{definition_id}/versions", response_model=schemas.Definition, status_code=201)
def add_version(definition_id: str, payload: schemas.Criterion, lab: Lab) -> dict:
    return lab.add_version(definition_id, payload.model_dump())


@router.post("/estimate", response_model=schemas.LabEstimate)
def estimate(payload: schemas.LabRequest, lab: Lab, engine: PostsEngine) -> dict:
    return lab.estimate(engine, payload.version_id, payload.kind, payload.filters, payload.sample_size)


@router.get("/runs", response_model=list[schemas.FullRun])
def full_runs(lab: Lab) -> list:
    return lab.full_runs()


@router.post("/runs", response_model=schemas.LabRun, status_code=201)
def start(payload: schemas.LabRequest, lab: Lab, engine: PostsEngine) -> dict:
    return lab.start(engine, payload.version_id, payload.kind, payload.filters, payload.sample_size)


@router.get("/runs/{run_id}", response_model=schemas.LabRun)
def run(run_id: str, lab: Lab, engine: PostsEngine) -> dict:
    return lab.run(engine, run_id)


@router.post("/runs/{run_id}/stop", response_model=schemas.LabRun)
def stop(run_id: str, payload: schemas.Confirmation, lab: Lab, engine: PostsEngine) -> dict:
    return lab.stop(engine, run_id)


@router.post("/runs/{run_id}/resume", response_model=schemas.LabRun)
def resume(run_id: str, payload: schemas.Confirmation, lab: Lab, engine: PostsEngine) -> dict:
    return lab.resume(engine, run_id)


@router.get("/runs/{run_id}/items", response_model=schemas.LabItems)
def items(
    run_id: str,
    lab: Lab,
    engine: PostsEngine,
    label: schemas.Label | None = None,
    stratum: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict:
    return lab.run_items(engine, run_id, label, stratum, page, size)


@router.put("/runs/{run_id}/reviews/{post_id}", status_code=204)
def review(run_id: str, post_id: str, payload: schemas.ReviewUpdate, lab: Lab) -> None:
    lab.review(run_id, post_id, payload.label)
