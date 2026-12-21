import json
from functools import lru_cache
from app.core.config import settings


@lru_cache
def encoder(path):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(path, device="cpu", local_files_only=True)


def embedding(text):
    if (
        settings.EMBEDDING_PROVIDER == "sentence_transformers"
        and settings.EMBEDDING_MODEL
    ):
        return json.dumps(
            encoder(settings.EMBEDDING_MODEL)
            .encode(text, normalize_embeddings=True)
            .tolist()
        )
