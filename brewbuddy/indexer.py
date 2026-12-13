"""Embeds KB entries into the vector store. Only new/changed entries are re-embedded."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from brewbuddy.kb import KBEntry
from brewbuddy.retrieval.vector_store import VectorStore


@dataclass
class IndexReport:
    embedded: list[str]
    unchanged: list[str]
    deleted: list[str]


def entry_hash(e: KBEntry) -> str:
    return hashlib.sha256(f"{e.topic}|{e.text}".encode("utf-8")).hexdigest()[:16]


def sync_index(entries: list[KBEntry], store: VectorStore, embed_docs) -> IndexReport:
    """embed_docs(texts) -> list of vectors."""
    existing = store.hashes()
    changed = [e for e in entries if existing.get(e.id) != entry_hash(e)]
    current_ids = {e.id for e in entries}
    stale = [i for i in existing if i not in current_ids]

    if changed:
        vectors = embed_docs([e.text for e in changed])
        store.upsert(
            ids=[e.id for e in changed],
            documents=[e.text for e in changed],
            embeddings=vectors,
            metadatas=[{"topic": e.topic, "hash": entry_hash(e)} for e in changed],
        )
    store.delete(stale)
    return IndexReport(
        embedded=[e.id for e in changed],
        unchanged=[e.id for e in entries if e not in changed],
        deleted=stale,
    )
