"""Registry tables of the lab (see migration 0003)."""

import sqlalchemy as sa

from observatory.analyses.db import Database


def _table(name: str, *columns: str, times: tuple[str, ...] = ("created_at",)) -> sa.TableClause:
    return sa.table(
        name,
        *(sa.column(column) for column in columns),
        *(sa.column(column, sa.DateTime(timezone=True)) for column in times),
    )


definitions = _table("lab_definitions", "id")
versions = _table("lab_versions", "id", "definition_id", "number", "name", "criterion", "include", "exclude")
runs = _table(
    "lab_runs", "id", "version_id", "kind", "scope", "config", "config_hash", "snapshot_core", "status", "error",
    "cost_usd", times=("created_at", "updated_at"),
)
items = _table("lab_run_items", "run_id", "post_id", "input_hash", "stratum", times=())
annotations = _table(
    "lab_annotations", "config_hash", "input_hash", "label", "quote", "quote_ok", "reason", "run_id"
)
reviews = _table("lab_reviews", "config_hash", "input_hash", "label")


def rows(database: Database, query) -> list[dict]:
    with database.transaction() as connection:
        return [dict(row) for row in connection.execute(query).mappings()]


def one(database: Database, query) -> dict | None:
    found = rows(database, query.limit(1))
    return found[0] if found else None


def execute(database: Database, statement, parameters: list[dict] | None = None) -> None:
    with database.transaction() as connection:
        if parameters is None:
            connection.execute(statement)
        else:
            connection.execute(statement, parameters)


def run_items() -> sa.Join:
    """Items with their run, annotation and manual check, if any."""
    annotated = sa.and_(
        annotations.c.config_hash == runs.c.config_hash, annotations.c.input_hash == items.c.input_hash
    )
    checked = sa.and_(reviews.c.config_hash == runs.c.config_hash, reviews.c.input_hash == items.c.input_hash)
    return (
        items.join(runs, runs.c.id == items.c.run_id)
        .outerjoin(annotations, annotated)
        .outerjoin(reviews, checked)
    )
