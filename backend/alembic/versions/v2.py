from alembic import op
from sqlalchemy import inspect, text
from app.models import Base

revision = "v2"
down_revision = None


def upgrade():
    conn = op.get_bind()
    existing = inspect(conn).has_table("skin_assessments")
    Base.metadata.create_all(conn)
    if existing:
        with op.batch_alter_table("skin_assessments") as batch:
            batch.alter_column("overall_clarity_score", nullable=True)
    if conn.dialect.name == "postgresql":
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS knowledge_chunks (id text primary key, body text, meta jsonb, embedding vector, model text)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS knowledge_fts ON knowledge_chunks USING gin(to_tsvector('english',body))"
            )
        )
