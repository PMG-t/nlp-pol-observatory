"""Embedding spend ledger, runs and vector tables.

Revision ID: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_usage",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("purpose", sa.String(20), nullable=False),
        sa.Column("space_id", sa.String(100), nullable=False),
        sa.Column("tokens", sa.Integer, nullable=False),
        sa.Column("cost_usd", sa.Float, nullable=False),
        # pending | ok | failed (not billed) | uncertain (counted against the budget)
        sa.Column("status", sa.String(10), nullable=False),
    )
    op.create_table(
        "embedding_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("space_id", sa.String(100), nullable=False),
        sa.Column("snapshot_core", sa.String(64), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("done", sa.Integer, nullable=False),
        sa.Column("tokens", sa.Integer, nullable=False),
        sa.Column("error", sa.Text),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    postgres = op.get_bind().dialect.name == "postgresql"
    if postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        # Untyped vector column: several spaces with different dimensions can coexist.
        op.execute(
            "CREATE TABLE embeddings (space_id varchar(100) NOT NULL, post_id varchar(64) NOT NULL, "
            "input_hash varchar(64) NOT NULL, embedding vector NOT NULL, PRIMARY KEY (space_id, post_id))"
        )
    # Query vectors are cached so that repeating a search costs nothing.
    op.create_table(
        "query_embeddings",
        sa.Column("space_id", sa.String(100), primary_key=True),
        sa.Column("query_hash", sa.String(64), primary_key=True),
        sa.Column("embedding", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("query_embeddings")
    op.execute("DROP TABLE IF EXISTS embeddings")
    op.drop_table("embedding_runs")
    op.drop_table("ai_usage")
