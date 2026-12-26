"""Server-side computation, citation and verification. Clients send specifications, never numbers."""

import hashlib
import json

from observatory.analytics import engine as analytics
from observatory.analytics.spec import AnalysisSpec
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter

# Bump when the meaning of a computation changes (projections, dedup, filters, metrics).
ENGINE_VERSION = "1"
SPEC_VERSION = "1"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      default=lambda item: item.isoformat())


def build_spec(
    kind: str, filters: FilterSpec, measure: str, terms: list[str], query: AnalysisSpec | None = None
) -> dict:
    if query is not None:
        filters = query.filters
    spec = {
        "spec_version": SPEC_VERSION,
        "kind": kind,
        "unit": "post",
        "dedup_policy": "canonical_post_v1",
        "filters": filters.model_dump(mode="json"),
    }
    if query is not None:
        spec["query"] = query.persisted()
    if kind == "compare":
        spec["measure"] = measure
        spec["terms"] = [term.strip() for term in terms if term.strip()] if measure == "terms" else []
        spec["denominator"] = "tutti i post del partito che soddisfano i filtri"
    return spec


def _membership(engine: CorpusEngine, filters: FilterSpec) -> dict:
    where, params = compile_filter(filters)
    count, digest = engine.cursor().execute(
        f"SELECT count(*), sha256(coalesce(string_agg(p.id, ',' ORDER BY p.id), '')) FROM posts p WHERE {where}",
        params,
    ).fetchone()
    return {"count": count, "hash": digest, "completeness": "exact"}


def compute(engine: CorpusEngine, spec: dict, labels: analytics.LabelSet | None = None) -> dict:
    """Run a stored specification on the loaded snapshot."""
    filters = FilterSpec(**spec["filters"])
    members = None
    if spec["kind"] == "query":
        query = AnalysisSpec(**spec["query"])
        data = analytics.compute(engine, query, labels)
        members = analytics.membership(engine, query, labels)
    elif spec["kind"] == "compare":
        data = queries.compare(engine, filters, spec["measure"], spec["terms"])
    else:
        data = queries.overview(engine, filters)
    result = _canonical({"data": data, "membership": members or _membership(engine, filters)})
    return {"result": result, "result_hash": _sha256(result), "population": data["meta"]["population"]}


def _current_post(engine: CorpusEngine, post_id: str, filters: FilterSpec) -> dict | None:
    where, params = compile_filter(filters)
    cursor = engine.cursor()
    row = cursor.execute(
        f"""
        SELECT p.id, coalesce(pr.name, p.author), p.party, p.published_at, p.uri, p.caption,
               coalesce(({where}), false)
        FROM posts p LEFT JOIN profiles pr ON pr.id = p.profile_id
        WHERE p.id = ? OR list_contains(p.observation_ids, ?) LIMIT 1
        """,
        [*params, post_id, post_id],
    ).fetchone()
    if row is None:
        return None
    keys = ("post_id", "author_name", "party", "published_at", "uri", "quotation", "in_population")
    post = dict(zip(keys, row))
    post["content_hash"] = _sha256(post["quotation"])
    return post


def cite(engine: CorpusEngine, spec: dict, post_id: str, labels: analytics.LabelSet | None = None) -> dict | None:
    post = _current_post(engine, post_id, FilterSpec(**spec["filters"]))
    if post is None:
        return None
    if spec["kind"] == "query":
        post["in_population"] = analytics.population_contains(engine, AnalysisSpec(**spec["query"]), post["post_id"], labels)
    return {**post, "snapshot_core": engine.core.revision}


def verify(engine: CorpusEngine, analysis: dict, labels: analytics.LabelSet | None = None) -> dict:
    """Recompute the analysis and check every cited post against the current data."""
    filters = FilterSpec(**analysis["spec"]["filters"])
    same_snapshot = analysis["snapshot_core"] == engine.core.revision
    same_version = analysis["engine_version"] == ENGINE_VERSION
    current = compute(engine, analysis["spec"], labels)
    stored_intact = _sha256(analysis["result"]) == analysis["result_hash"]

    differences: list[str] = []
    if current["result_hash"] != analysis["result_hash"]:
        old, new = json.loads(analysis["result"]), json.loads(current["result"])
        differences = sorted(
            key for key in {*old["data"], *new["data"]} if old["data"].get(key) != new["data"].get(key)
        )
        if old["membership"] != new["membership"]:
            differences.append("membership")

    checks = []
    for item in analysis["evidence"]:
        post = _current_post(engine, item["post_id"], filters)
        checks.append(
            {
                "evidence_id": item["id"],
                "found": post is not None,
                "text_unchanged": post is not None and post["content_hash"] == item["content_hash"],
                "in_population": post is not None and (analytics.population_contains(engine, AnalysisSpec(**analysis["spec"]["query"]), post["post_id"], labels) if analysis["spec"]["kind"] == "query" else post["in_population"]),
            }
        )
    return {
        "reproduced": current["result_hash"] == analysis["result_hash"],
        "stored_result_intact": stored_intact,
        "same_snapshot": same_snapshot,
        "same_engine_version": same_version,
        "current_snapshot": engine.core.revision,
        "current_population": current["population"],
        "differences": differences,
        "evidence": checks,
    }
