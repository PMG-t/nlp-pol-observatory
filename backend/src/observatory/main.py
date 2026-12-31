"""API application factory. No network calls or data ingestion until the first data request."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from observatory.analyses.db import Database, DatabaseUnavailable
from observatory.analyst.service import AnalystService, AnalystUnavailable
from observatory.api.atlas import router as atlas_router
from observatory.api.investigation import router as investigation_router
from observatory.api.canvas_agent import router as canvas_agent_router
from observatory.investigation.agent import CanvasAgentService
from observatory.api.concepts import router as concepts_router
from observatory.semantic.concepts import ConceptIndex, CommentSaliency
from observatory.semantic.atlas import AtlasService
from observatory.semantic.layers import LayerAtlas, LAYERS
from threading import Lock
from observatory.api.analyses import router as analyses_router
from observatory.api.analyst import router as analyst_router
from observatory.api.analytics import router as analytics_router
from observatory.api.corpus import router as corpus_router
from observatory.api.health import router as health_router
from observatory.api.lab import router as lab_router
from observatory.api.semantic import router as semantic_router
from observatory.config import Settings, get_settings
from observatory.corpus.engine import CorpusEngine, CorpusNotReady
from observatory.corpus.sources import HubSource
from observatory.lab.service import LabBusy, LabNotFound, LabService, LabUnavailable
from observatory.semantic.ledger import BudgetExceeded
from observatory.semantic.service import SemanticService, SemanticUnavailable


def build_engine(settings: Settings) -> CorpusEngine:
    token = (settings.hf_token.get_secret_value() if settings.hf_token else "") or None
    manifests = settings.data_root / "manifests"
    return CorpusEngine(
        HubSource(settings.obs_core_repo, settings.obs_core_revision, manifests, token),
        HubSource(settings.obs_embeddings_repo, settings.obs_embeddings_revision, manifests, token),
        memory_limit=settings.obs_duckdb_memory_limit,
        hf_token=token,
    )


def create_app(
    engine: CorpusEngine | None = None,
    database: Database | None = None,
    semantic: SemanticService | None = None,
    lab: LabService | None = None,
    analyst: AnalystService | None = None,
) -> FastAPI:
    app = FastAPI(title="Osservatorio NLP-POL", version="0.1.0")
    app.state.engine = engine or build_engine(get_settings())
    app.state.database = database or Database(get_settings().database_url)
    app.state.semantic = semantic or SemanticService.from_settings(get_settings(), app.state.database)
    app.state.lab = lab or LabService.from_settings(get_settings(), app.state.database, app.state.semantic)
    app.state.analyst = analyst or AnalystService.from_settings(get_settings(), app.state.database, app.state.lab)
    app.state.atlas = AtlasService(get_settings().data_root)
    app.state.atlas_layers = {layer: LayerAtlas(get_settings().data_root, layer) for layer in LAYERS}
    app.state.atlas_build_lock = Lock()
    app.state.investigation_lock = Lock()
    app.state.canvas_agent = CanvasAgentService()
    app.state.concepts = {mode: ConceptIndex(get_settings().data_root, mode == "preview") for mode in ("preview", "full")}
    app.state.comment_saliency = CommentSaliency(get_settings().data_root)
    app.include_router(investigation_router, prefix="/api/v1")
    app.include_router(canvas_agent_router, prefix="/api/v1")
    app.include_router(concepts_router, prefix="/api/v1")
    app.include_router(atlas_router, prefix="/api/v1")
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(corpus_router, prefix="/api/v1")
    app.include_router(analyses_router, prefix="/api/v1")
    app.include_router(semantic_router, prefix="/api/v1")
    app.include_router(lab_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(analyst_router, prefix="/api/v1")

    def error(status_code: int, code: str, exc: Exception) -> JSONResponse:
        return JSONResponse({"code": code, "message": str(exc), "retryable": False}, status_code=status_code)

    app.add_exception_handler(LabNotFound, lambda _, exc: error(404, "not_found", exc))
    app.add_exception_handler(LabBusy, lambda _, exc: error(409, "lab_busy", exc))
    app.add_exception_handler(LabUnavailable, lambda _, exc: error(503, "lab_unavailable", exc))
    app.add_exception_handler(AnalystUnavailable, lambda _, exc: error(503, "analyst_unavailable", exc))

    @app.exception_handler(SemanticUnavailable)
    @app.exception_handler(BudgetExceeded)
    def semantic_unavailable(_: Request, exc: RuntimeError) -> JSONResponse:
        code = "budget_exceeded" if isinstance(exc, BudgetExceeded) else "semantic_unavailable"
        return JSONResponse({"code": code, "message": str(exc), "retryable": False}, status_code=503)

    @app.exception_handler(DatabaseUnavailable)
    def database_unavailable(_: Request, exc: DatabaseUnavailable) -> JSONResponse:
        return JSONResponse(
            {"code": "database_unavailable", "message": str(exc), "retryable": True}, status_code=503
        )

    @app.exception_handler(CorpusNotReady)
    def corpus_not_ready(_: Request, exc: CorpusNotReady) -> JSONResponse:
        return JSONResponse(
            {
                "code": "corpus_error" if exc.error else "corpus_loading",
                "message": exc.error or str(exc),
                "retryable": True,
                "stage": exc.stage,
            },
            status_code=503,
        )

    @app.exception_handler(ValueError)
    def invalid_request(_: Request, exc: ValueError) -> JSONResponse:
        if isinstance(exc, ValidationError):
            message = "; ".join(error["msg"] for error in exc.errors())
        else:
            message = str(exc)
        return JSONResponse({"code": "invalid_request", "message": message, "retryable": False}, status_code=422)

    return app


app = create_app()
