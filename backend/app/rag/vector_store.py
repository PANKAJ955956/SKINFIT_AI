"""PostgreSQL search over the current approved index."""


def search(db, tokens, model, vector):
    return db.execute(
        """SELECT id,ts_rank(to_tsvector('english',body),plainto_tsquery('english',%s)),
                    CASE WHEN model=%s THEN 1-(embedding <=> %s::vector) END FROM knowledge_chunks""",
        (" ".join(tokens), model, vector),
    )
