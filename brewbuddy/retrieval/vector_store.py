"""Vector half of hybrid retrieval. ChromaDB behind a small interface so it can be swapped."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import chromadb


class VectorStore(Protocol):
    def upsert(self, ids: list[str], documents: list[str], embeddings: list[list[float]],
               metadatas: list[dict]) -> None: ...
    def delete(self, ids: list[str]) -> None: ...
    def query(self, embedding: list[float], top_k: int) -> list[tuple[str, float]]: ...
    def hashes(self) -> dict[str, str]: ...
    def count(self) -> int: ...


class ChromaVectorStore:
    """Persistent local Chroma collection. We supply Gemini embeddings ourselves
    (embedding_function=None), so Chroma's default local embedding model is never used."""

    def __init__(self, path: Path, collection: str = "kb_entries") -> None:
        self._client = chromadb.PersistentClient(path=str(path))
        self._col = self._client.get_or_create_collection(
            name=collection,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )

    def upsert(self, ids, documents, embeddings, metadatas) -> None:
        self._col.upsert(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)

    def delete(self, ids: list[str]) -> None:
        if ids:
            self._col.delete(ids=ids)

    def query(self, embedding: list[float], top_k: int) -> list[tuple[str, float]]:
        res = self._col.query(query_embeddings=[embedding], n_results=min(top_k, self.count()))
        # Chroma returns cosine *distance*; similarity = 1 - distance (1.0 = identical).
        return [(i, 1.0 - d) for i, d in zip(res["ids"][0], res["distances"][0])]

    def hashes(self) -> dict[str, str]:
        got = self._col.get(include=["metadatas"])
        return {i: (m or {}).get("hash", "") for i, m in zip(got["ids"], got["metadatas"])}

    def count(self) -> int:
        return self._col.count()
