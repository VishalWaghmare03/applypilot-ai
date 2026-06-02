"""ChromaDB vector store for resume and job embeddings.

Two logical namespaces share one collection via a `kind` metadata field:
  kind="resume"  -> resume documents
  kind="job"     -> job documents
"""
from __future__ import annotations

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.core.logging import logger

_collection = None


def _client():
    return chromadb.HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def collection():
    global _collection
    if _collection is None:
        _collection = _client().get_or_create_collection(
            name=settings.CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def upsert(doc_id: str, embedding: list[float], metadata: dict, document: str) -> str:
    collection().upsert(
        ids=[doc_id],
        embeddings=[embedding],
        metadatas=[{k: v for k, v in metadata.items() if v is not None}],
        documents=[document[:8000]],
    )
    logger.debug(f"Upserted vector {doc_id} ({metadata.get('kind')})")
    return doc_id


def delete(doc_id: str) -> None:
    collection().delete(ids=[doc_id])


def similarity(embedding_a: list[float], embedding_b: list[float]) -> float:
    """Cosine similarity in [0, 1] (clamped)."""
    import math

    dot = sum(x * y for x, y in zip(embedding_a, embedding_b))
    na = math.sqrt(sum(x * x for x in embedding_a))
    nb = math.sqrt(sum(y * y for y in embedding_b))
    if na == 0 or nb == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


def query_resumes(job_embedding: list[float], n: int = 1) -> list[dict]:
    """Return the top-n resume docs most similar to a job embedding."""
    res = collection().query(
        query_embeddings=[job_embedding],
        n_results=n,
        where={"kind": "resume"},
    )
    out: list[dict] = []
    ids = res.get("ids", [[]])[0]
    dists = res.get("distances", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    for i, _id in enumerate(ids):
        out.append(
            {
                "id": _id,
                "similarity": 1.0 - dists[i],  # cosine distance -> similarity
                "metadata": metas[i],
            }
        )
    return out
