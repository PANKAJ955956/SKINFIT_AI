import json
from functools import lru_cache
from app.core.config import settings


@lru_cache
def encoder(path):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(path, device="cpu", local_files_only=True)


@lru_cache(maxsize=1)
def minilm(path):
    from pathlib import Path
    import onnxruntime as ort
    from tokenizers import Tokenizer

    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    model = ort.InferenceSession(
        str(Path(path) / "minilm.onnx"), options, providers=["CPUExecutionProvider"]
    )
    tokenizer = Tokenizer.from_file(str(Path(path) / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    return model, tokenizer


def embedding(text):
    if settings.EMBEDDING_PROVIDER == "minilm":
        import numpy as np

        model, tokenizer = minilm(settings.MODEL_DIR)
        encoded = tokenizer.encode(text)
        values = {
            "input_ids": encoded.ids,
            "attention_mask": encoded.attention_mask,
            "token_type_ids": encoded.type_ids,
        }
        outputs = model.run(
            None,
            {
                i.name: np.array([values[i.name]], dtype=np.int64)
                for i in model.get_inputs()
            },
        )
        vector = np.average(outputs[0][0], axis=0, weights=encoded.attention_mask)
        return json.dumps((vector / np.linalg.norm(vector)).tolist(), allow_nan=False)

    if (
        settings.EMBEDDING_PROVIDER == "sentence_transformers"
        and settings.EMBEDDING_MODEL
    ):
        return json.dumps(
            encoder(settings.EMBEDDING_MODEL)
            .encode(text, normalize_embeddings=True)
            .tolist()
        )
