from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple
import numpy as np

from .embeddings import embed_texts
from .config import settings

def cosine_scores(vec: np.ndarray, mat: np.ndarray) -> np.ndarray:
    # vec and mat are already normalized -> dot product
    return (mat @ vec).astype(np.float32)

def softmax(x: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = x / max(temperature, 1e-6)
    z = z - np.max(z)
    e = np.exp(z)
    return e / np.sum(e)

@dataclass
class ClassificationResult:
    predicted: str
    is_undefined: bool
    max_similarity: float
    top_n: List[Dict[str, Any]]
    threshold: float

def classify(
    email_text: str,
    categories: List[str],
    top_n: int | None = None,
    threshold: float | None = None,
) -> ClassificationResult:
    if not categories:
        return ClassificationResult(
            predicted="Не определена",
            is_undefined=True,
            max_similarity=0.0,
            top_n=[],
            threshold=threshold if threshold is not None else settings.THRESHOLD_UNDEFINED,
        )

    top_n = int(top_n or settings.TOP_N_DEFAULT)
    threshold = float(threshold if threshold is not None else settings.THRESHOLD_UNDEFINED)

    # Embed email as query, categories as passages (E5)
    email_vec = embed_texts([email_text], kind="query")[0]
    cat_vecs = embed_texts(categories, kind="passage")

    sims = cosine_scores(email_vec, cat_vecs)
    order = np.argsort(-sims)
    top_idx = order[:top_n]
    top = []
    probs = softmax(sims[top_idx], temperature=settings.SOFTMAX_TEMPERATURE)
    for rank, (i, p) in enumerate(zip(top_idx.tolist(), probs.tolist()), start=1):
        top.append({
            "rank": rank,
            "category": categories[i],
            "similarity": float(sims[i]),
            "confidence": float(p),
        })

    best_i = int(order[0])
    best_sim = float(sims[best_i])
    is_undef = best_sim < threshold
    predicted = "Не определена" if is_undef else categories[best_i]

    return ClassificationResult(
        predicted=predicted,
        is_undefined=is_undef,
        max_similarity=best_sim,
        top_n=top,
        threshold=threshold,
    )
