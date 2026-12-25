"""Semantic lab: versioned criteria, classification runs, annotations and manual checks.

Revision ID: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lab_definitions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    # Versions are immutable: editing a criterion adds a row.
    op.create_table(
        "lab_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("definition_id", sa.String(36), sa.ForeignKey("lab_definitions.id"), nullable=False),
        sa.Column("number", sa.Integer, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("criterion", sa.Text, nullable=False),
        sa.Column("include", sa.Text, nullable=False),
        sa.Column("exclude", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("definition_id", "number"),
    )
    op.create_table(
        "lab_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("version_id", sa.String(36), sa.ForeignKey("lab_versions.id"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("scope", sa.Text, nullable=False),
        sa.Column("config", sa.Text, nullable=False),
        sa.Column("config_hash", sa.String(64), nullable=False),
        sa.Column("snapshot_core", sa.String(64), nullable=False),
        # running | paused | completed | partial
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("error", sa.Text),
        sa.Column("cost_usd", sa.Float, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "lab_run_items",
        sa.Column("run_id", sa.String(36), sa.ForeignKey("lab_runs.id"), primary_key=True),
        sa.Column("post_id", sa.String(64), primary_key=True),
        sa.Column("input_hash", sa.String(64), nullable=False),
        # random | candidate (sample runs), all (full runs)
        sa.Column("stratum", sa.String(10), nullable=False),
    )
    # Keyed by configuration and text, so the same question about the same text is paid once.
    op.create_table(
        "lab_annotations",
        sa.Column("config_hash", sa.String(64), primary_key=True),
        sa.Column("input_hash", sa.String(64), primary_key=True),
        sa.Column("label", sa.String(10), nullable=False),
        sa.Column("quote", sa.Text, nullable=False),
        sa.Column("quote_ok", sa.Boolean, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("run_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    # A manual check never overwrites the model output.
    op.create_table(
        "lab_reviews",
        sa.Column("config_hash", sa.String(64), primary_key=True),
        sa.Column("input_hash", sa.String(64), primary_key=True),
        sa.Column("label", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in ("lab_reviews", "lab_annotations", "lab_run_items", "lab_runs", "lab_versions", "lab_definitions"):
        op.drop_table(table)
