"""Persist care plans, reviews and operational events for existing installations."""

from alembic import op
import sqlalchemy as sa
from app.models import ProductNote, Activity, WeeklyMenu, Routine

revision = "v21"
down_revision = "v2"


def upgrade():
    conn = op.get_bind()
    if "care_preferences" not in {
        c["name"] for c in sa.inspect(conn).get_columns("user_profiles")
    }:
        op.add_column(
            "user_profiles", sa.Column("care_preferences", sa.JSON(), nullable=True)
        )
    for cls in (ProductNote, Activity, WeeklyMenu, Routine):
        cls.__table__.create(conn, checkfirst=True)
