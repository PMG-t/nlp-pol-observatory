"""Saved analyses: create from a specification, annotate with evidence, verify."""

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from observatory.analyses import service, store
from observatory.analyses.db import Database
from observatory.api import schemas
from observatory.api.corpus import Engine
from observatory.corpus.engine import CorpusEngine

router = APIRouter(prefix="/analyses", tags=["analyses"])


def database_dependency(request: Request) -> Database:
    return request.app.state.database


Db = Annotated[Database, Depends(database_dependency)]


def complete_engine(engine: Engine) -> CorpusEngine:
    # Results include reaction aggregates, so every stage must be loaded to be reproducible.
    engine.require("comments")
    return engine


FullEngine = Annotated[CorpusEngine, Depends(complete_engine)]


def _load(connection, analysis_id: str) -> dict:
    analysis = store.get_analysis(connection, analysis_id)
    if analysis is None:
        raise HTTPException(404, "Analisi non trovata")
    return analysis


def _detail(analysis: dict) -> dict:
    return {**analysis, "result": json.loads(analysis["result"]), "evidence_count": len(analysis["evidence"])}


@router.get("", response_model=list[schemas.AnalysisSummary])
def list_analyses(database: Db) -> list[dict]:
    with database.transaction() as connection:
        return store.list_analyses(connection)


@router.post("", status_code=201, response_model=schemas.AnalysisDetail)
def create_analysis(payload: schemas.AnalysisCreate, database: Db, engine: FullEngine) -> dict:
    spec = service.build_spec(payload.kind, payload.filters, payload.measure, payload.terms)
    computed = service.compute(engine, spec)
    with database.transaction() as connection:
        analysis_id = store.create_analysis(
            connection,
            {
                "title": payload.title,
                "note": payload.note,
                "kind": payload.kind,
                "spec": spec,
                "snapshot_core": engine.core.revision,
                "snapshot_embeddings": engine.embeddings.revision,
                "engine_version": service.ENGINE_VERSION,
                **computed,
            },
        )
        return _detail(_load(connection, analysis_id))


@router.get("/{analysis_id}", response_model=schemas.AnalysisDetail)
def get_analysis(analysis_id: str, database: Db) -> dict:
    with database.transaction() as connection:
        return _detail(_load(connection, analysis_id))


@router.patch("/{analysis_id}", response_model=schemas.AnalysisDetail)
def update_analysis(analysis_id: str, payload: schemas.AnalysisUpdate, database: Db) -> dict:
    with database.transaction() as connection:
        values = payload.model_dump(exclude_none=True)
        if values and not store.update_analysis(connection, analysis_id, values):
            raise HTTPException(404, "Analisi non trovata")
        return _detail(_load(connection, analysis_id))


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: str, database: Db) -> Response:
    with database.transaction() as connection:
        if not store.delete_analysis(connection, analysis_id):
            raise HTTPException(404, "Analisi non trovata")
    return Response(status_code=204)


@router.post("/{analysis_id}/evidence", status_code=201, response_model=schemas.AnalysisDetail)
def add_evidence(analysis_id: str, payload: schemas.EvidenceCreate, database: Db, engine: FullEngine) -> dict:
    with database.transaction() as connection:
        analysis = _load(connection, analysis_id)
        post = service.cite(engine, analysis["spec"], payload.post_id)
        if post is None:
            raise HTTPException(404, "Post non presente nello snapshot")
        try:
            store.add_evidence(
                connection, {**post, "analysis_id": analysis_id, "role": payload.role, "note": payload.note}
            )
        except store.DuplicateEvidence as exc:
            raise HTTPException(409, str(exc)) from exc
        return _detail(_load(connection, analysis_id))


@router.delete("/{analysis_id}/evidence/{evidence_id}", response_model=schemas.AnalysisDetail)
def delete_evidence(analysis_id: str, evidence_id: str, database: Db) -> dict:
    with database.transaction() as connection:
        if not store.delete_evidence(connection, analysis_id, evidence_id):
            raise HTTPException(404, "Evidenza non trovata")
        return _detail(_load(connection, analysis_id))


@router.post("/{analysis_id}/verify", response_model=schemas.Verification)
def verify_analysis(analysis_id: str, database: Db, engine: FullEngine) -> dict:
    with database.transaction() as connection:
        analysis = _load(connection, analysis_id)
    return service.verify(engine, analysis)
