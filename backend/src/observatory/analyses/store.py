"""Table definitions matching backend/migrations and the queries on them."""

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData()
_json = sa.JSON().with_variant(JSONB, "postgresql")

analyses = sa.Table(
    "analyses",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("title", sa.String(200)),
    sa.Column("note", sa.Text),
    sa.Column("kind", sa.String(20)),
    sa.Column("spec", _json),
    sa.Column("snapshot_core", sa.String(64)),
    sa.Column("snapshot_embeddings", sa.String(64)),
    sa.Column("engine_version", sa.String(20)),
    sa.Column("result", sa.Text),
    sa.Column("result_hash", sa.String(64)),
    sa.Column("population", sa.Integer),
    sa.Column("created_at", sa.DateTime(timezone=True)),
)

evidence = sa.Table(
    "evidence",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("analysis_id", sa.String(36)),
    sa.Column("post_id", sa.String(64)),
    sa.Column("role", sa.String(10)),
    sa.Column("note", sa.Text),
    sa.Column("snapshot_core", sa.String(64)),
    sa.Column("author_name", sa.String(200)),
    sa.Column("party", sa.String(100)),
    sa.Column("published_at", sa.DateTime),
    sa.Column("uri", sa.Text),
    sa.Column("quotation", sa.Text),
    sa.Column("content_hash", sa.String(64)),
    sa.Column("in_population", sa.Boolean),
    sa.Column("created_at", sa.DateTime(timezone=True)),
)


class DuplicateEvidence(ValueError):
    pass


def _new_row(values: dict) -> dict:
    return {**values, "id": str(uuid.uuid4()), "created_at": datetime.now(timezone.utc)}


def create_analysis(connection: sa.Connection, values: dict) -> str:
    row = _new_row(values)
    connection.execute(analyses.insert().values(row))
    return row["id"]


def list_analyses(connection: sa.Connection) -> list[dict]:
    count = (
        sa.select(sa.func.count())
        .select_from(evidence)
        .where(evidence.c.analysis_id == analyses.c.id)
        .scalar_subquery()
    )
    columns = [c for c in analyses.c if c.name != "result"]
    query = sa.select(*columns, count.label("evidence_count")).order_by(analyses.c.created_at.desc())
    return [dict(row) for row in connection.execute(query).mappings()]


def get_analysis(connection: sa.Connection, analysis_id: str) -> dict | None:
    row = connection.execute(sa.select(analyses).where(analyses.c.id == analysis_id)).mappings().first()
    if row is None:
        return None
    cited = connection.execute(
        sa.select(evidence).where(evidence.c.analysis_id == analysis_id).order_by(evidence.c.created_at)
    ).mappings()
    return {**row, "evidence": [dict(item) for item in cited]}


def update_analysis(connection: sa.Connection, analysis_id: str, values: dict) -> bool:
    result = connection.execute(analyses.update().where(analyses.c.id == analysis_id).values(values))
    return result.rowcount > 0


def delete_analysis(connection: sa.Connection, analysis_id: str) -> bool:
    connection.execute(evidence.delete().where(evidence.c.analysis_id == analysis_id))
    result = connection.execute(analyses.delete().where(analyses.c.id == analysis_id))
    return result.rowcount > 0


def add_evidence(connection: sa.Connection, values: dict) -> str:
    exists = connection.execute(
        sa.select(evidence.c.id).where(
            evidence.c.analysis_id == values["analysis_id"], evidence.c.post_id == values["post_id"]
        )
    ).first()
    if exists:
        raise DuplicateEvidence("Questo post è già citato nell'analisi")
    row = _new_row(values)
    connection.execute(evidence.insert().values(row))
    return row["id"]


def delete_evidence(connection: sa.Connection, analysis_id: str, evidence_id: str) -> bool:
    result = connection.execute(
        evidence.delete().where(evidence.c.analysis_id == analysis_id, evidence.c.id == evidence_id)
    )
    return result.rowcount > 0
