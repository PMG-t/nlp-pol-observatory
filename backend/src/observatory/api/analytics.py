"""Read-only analytics over AnalysisSpec. No AI calls and no spending."""

from fastapi import APIRouter, Request

from observatory.analytics import engine as analytics
from observatory.analytics.spec import AnalysisSpec, PointQuery
from observatory.api import schemas
from observatory.api.corpus import PostsEngine

router = APIRouter(prefix="/query", tags=["analytics"])


def labels_for(request: Request, spec: AnalysisSpec) -> analytics.LabelSet | None:
    return request.app.state.lab.label_set(spec.run_id) if spec.run_id else None


@router.post("", response_model=schemas.AnalysisResult)
def query(spec: AnalysisSpec, request: Request, engine: PostsEngine) -> dict:
    return analytics.compute(engine, spec, labels_for(request, spec))


@router.post("/posts", response_model=schemas.PointPosts)
def posts(payload: PointQuery, request: Request, engine: PostsEngine) -> dict:
    return analytics.point_posts(
        engine, payload.spec, payload.selection, payload.page, payload.size, labels_for(request, payload.spec)
    )
