from __future__ import annotations
from functools import lru_cache
from typing import List
import numpy as np

from .config import settings

def _e5_format(text: str, kind: str) -> str:
    # E5 recommends prefixes: "query:" / "passage:"
    prefix = "query:" if kind == "query" else "passage:"
    return f"{prefix} {text}".strip()

@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME, device=settings.DEVICE)
    return model

def embed_texts(texts: List[str], kind: str = "passage") -> np.ndarray:
    model = get_model()
    formatted = [_e5_format(t, kind) for t in texts]
    emb = model.encode(formatted, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(emb, dtype=np.float32)
