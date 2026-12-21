from app.rag.vector_store import search
import json, re
from pathlib import Path
from app.rag.embeddings import embedding
from app.core.config import settings


class Retriever:
    @property
    def pg(self):
        return settings.DATABASE_URL.startswith("postgresql+psycopg")

    def connect(self):
        import psycopg

        return psycopg.connect(
            settings.DATABASE_URL.replace("+psycopg", ""),
            connect_timeout=5,
            prepare_threshold=None,
        )

    def ingest_documents(self):
        docs = json.loads(
            (Path(__file__).resolve().parents[3] / "data/reviewed.json").read_text(
                encoding="utf8"
            )
        )
        for doc in docs:
            if (
                not doc["source"].startswith(
                    (
                        "https://www.aad.org/public/",
                        "https://www.who.int/",
                        "https://www.nhs.uk/",
                        "https://www.mayoclinic.org/",
                        "https://iris.who.int/",
                    )
                )
                or not doc["review_date"]
                or not doc["evidence"]
            ):
                raise ValueError("Review source metadata before indexing")
        if self.pg:
            with self.connect() as db:
                db.execute("SELECT pg_advisory_xact_lock(58102)")
                db.execute(
                    "DELETE FROM knowledge_chunks WHERE NOT (id=ANY(%s))",
                    ([d["id"] for d in docs],),
                )
                for d in docs:
                    text = d["keywords"] + " " + d["body"]
                    model = settings.EMBEDDING_PROVIDER + ":" + settings.EMBEDDING_MODEL
                    old = db.execute(
                        "SELECT meta,model FROM knowledge_chunks WHERE id=%s",
                        (d["id"],),
                    ).fetchone()
                    if old == (d, model):
                        continue
                    db.execute(
                        """INSERT INTO knowledge_chunks VALUES (%s,%s,%s,%s::vector,%s)
                    ON CONFLICT(id) DO UPDATE SET body=excluded.body,meta=excluded.meta,embedding=excluded.embedding,model=excluded.model""",
                        (d["id"], text, json.dumps(d), embedding(text), model),
                    )
        if not self.pg and settings.EMBEDDING_PROVIDER in {
            "minilm",
            "sentence_transformers",
        }:
            self.vectors = {
                d["id"]: json.loads(embedding(d["keywords"] + " " + d["body"]))
                for d in docs
            }
        else:
            self.vectors = {}
        self.docs = docs
        return dict(
            status="success",
            documents_ingested=len(docs),
            chunks_created=len(docs),
            vector_store="postgres" if self.pg else "lexical",
        )

    def retrieve(self, query, top_k=3, category=None):
        if not hasattr(self, "docs"):
            self.ingest_documents()
        tokens = set(re.findall(r"[\w\u0900-\u097f]+", query.lower())) - {
            "skin",
            "care",
            "acid",
            "my",
            "the",
            "for",
            "and",
            "a",
            "is",
            "what",
            "of",
            "how",
            "to",
            "can",
            "i",
        }
        scores = {
            d["id"]: len(tokens.intersection(d["keywords"].split())) for d in self.docs
        }
        if self.vectors:
            import numpy as np

            query_vec = json.loads(embedding(query))
            for key, vec in self.vectors.items():
                similarity = float(np.dot(vec, query_vec))
                if similarity >= 0.55 or scores[key]:
                    scores[key] += max(0, similarity)
        if self.pg:
            try:
                vector = embedding(query)
                with self.connect() as db:
                    for key, rank, sim in search(
                        db,
                        tokens,
                        settings.EMBEDDING_PROVIDER + ":" + settings.EMBEDDING_MODEL,
                        vector,
                    ):
                        if key in scores and (
                            scores[key] or rank > 0 or (sim or 0) > 0.55
                        ):
                            scores[key] += rank + (sim or 0)
            except Exception:
                import logging

                logging.warning("Postgres retrieval unavailable, using lexical results")
        selected = sorted(
            [
                d
                for d in self.docs
                if scores[d["id"]] > 0
                and (not category or d.get("category") == category)
            ],
            key=lambda d: -scores[d["id"]],
        )[:top_k]
        return [d["body"] for d in selected], [
            dict(**d, snippet=d["body"]) for d in selected
        ]


retriever = Retriever()
