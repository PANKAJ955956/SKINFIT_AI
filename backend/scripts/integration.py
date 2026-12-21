"""Run on a dedicated test database with pgvector."""

from alembic.config import Config
from alembic import command
from app.rag.retriever import retriever
from app.rag.embeddings import embedding
from app.rag.vector_store import search
from app.core.config import settings
import json

if __name__ == "__main__":
    assert retriever.pg and settings.EMBEDDING_PROVIDER == "minilm"
    command.upgrade(Config("alembic.ini"), "head")
    print(retriever.ingest_documents())
    retriever.ingest_documents()
    vec = embedding("sun protection")
    assert len(json.loads(vec)) == 384
    with retriever.connect() as db:
        assert db.execute(
            "SELECT count(*) FROM knowledge_chunks WHERE embedding IS NOT NULL"
        ).fetchone()[0] == len(retriever.docs)
        scores = search(
            db, ["sunscreen"], "minilm:" + settings.EMBEDDING_MODEL, vec
        ).fetchall()
        print(scores)
        assert any(
            key == "sunscreen" and rank > 0 and sim > 0 for key, rank, sim in scores
        )
    assert retriever.retrieve("sunscreen")[1][0]["id"] == "sunscreen"
    print("Hybrid retrieval passed")
