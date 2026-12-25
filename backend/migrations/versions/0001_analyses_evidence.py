"""Saved analyses and cited evidence.

Revision ID: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(JSONB, "postgresql")
    op.create_table(
        "analyses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("spec", json_type, nullable=False),
        sa.Column("snapshot_core", sa.String(64), nullable=False),
        sa.Column("snapshot_embeddings", sa.String(64), nullable=False),
        sa.Column("engine_version", sa.String(20), nullable=False),
        # Stored as canonical text so the hash can be checked byte for byte.
        sa.Column("result", sa.Text, nullable=False),
        sa.Column("result_hash", sa.String(64), nullable=False),
        sa.Column("population", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "evidence",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("analysis_id", sa.String(36), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("post_id", sa.String(64), nullable=False),
        sa.Column("role", sa.String(10), nullable=False),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("snapshot_core", sa.String(64), nullable=False),
        sa.Column("author_name", sa.String(200), nullable=False),
        sa.Column("party", sa.String(100), nullable=False),
        sa.Column("published_at", sa.DateTime, nullable=False),
        sa.Column("uri", sa.Text, nullable=False),
        sa.Column("quotation", sa.Text, nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("in_population", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("analysis_id", "post_id", name="uq_evidence_analysis_post"),
    )


def downgrade() -> None:
    op.drop_table("evidence")
    op.drop_table("analyses")
