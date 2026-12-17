"""Preserve PHIVOLCS magnitude scales and intensity reports."""

from alembic import op
import sqlalchemy as sa


revision = "0002_phivolcs_magnitude_fields"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("earthquake_events", sa.Column("magnitude_ml", sa.Float(), nullable=True))
    op.add_column("earthquake_events", sa.Column("magnitude_mb", sa.Float(), nullable=True))
    op.add_column("earthquake_events", sa.Column("magnitude_ms", sa.Float(), nullable=True))
    op.add_column("earthquake_events", sa.Column("magnitude_mw", sa.Float(), nullable=True))
    op.add_column("earthquake_events", sa.Column("intensity_reports", sa.Text(), nullable=True))
    op.add_column(
        "earthquake_events",
        sa.Column("source_event_id_is_derived", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "earthquake_events",
        sa.Column("source_event_id_derivation", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("earthquake_events", "source_event_id_derivation")
    op.drop_column("earthquake_events", "source_event_id_is_derived")
    op.drop_column("earthquake_events", "intensity_reports")
    op.drop_column("earthquake_events", "magnitude_mw")
    op.drop_column("earthquake_events", "magnitude_ms")
    op.drop_column("earthquake_events", "magnitude_mb")
    op.drop_column("earthquake_events", "magnitude_ml")
