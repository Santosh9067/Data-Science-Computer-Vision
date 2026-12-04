"""Persistent local ChromaDB memory for completed data-science runs."""

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import chromadb

from config import BASE_DIR
from tools.audit_tool import log_tool_result

VECTOR_SIZE = 256


def _vectorize(text: str) -> list[float]:
    """Create a small deterministic token-hash vector without remote embedding services."""
    vector = [0.0] * VECTOR_SIZE
    for token in re.findall(r"[a-z0-9_]+", text.lower()):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % VECTOR_SIZE
        vector[index] += 1.0 if digest[4] % 2 else -1.0
    magnitude = sum(value * value for value in vector) ** 0.5
    return [value / magnitude for value in vector] if magnitude else vector


def store_successful_run(entry: dict[str, Any]) -> str:
    """Persist a successful run locally and return the Chroma record ID."""
    memory_dir = BASE_DIR / "memory" / "chroma"
    memory_dir.mkdir(parents=True, exist_ok=True)
    document = json.dumps(entry, ensure_ascii=True, sort_keys=True, default=str)
    record_id = str(uuid4())
    client = chromadb.PersistentClient(path=str(memory_dir))
    collection = client.get_or_create_collection(
        name="successful_runs", metadata={"hnsw:space": "cosine"}
    )
    collection.add(
        ids=[record_id],
        embeddings=[_vectorize(document)],
        metadatas=[
            {
                "dataset_type": str(entry.get("dataset_type", "unknown")),
                "problem_type": str(entry.get("problem_type", "unknown")),
                "best_model": str(entry.get("best_model", "unknown")),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        ],
        documents=[document],
    )
    log_tool_result("store_successful_run", {"record_id": record_id})
    return record_id


def search_memory(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Retrieve similar past run summaries from local ChromaDB."""
    if not query.strip():
        return []
    memory_dir = BASE_DIR / "memory" / "chroma"
    if not memory_dir.exists():
        return []
    client = chromadb.PersistentClient(path=str(memory_dir))
    collection = client.get_or_create_collection(
        name="successful_runs", metadata={"hnsw:space": "cosine"}
    )
    result = collection.query(
        query_embeddings=[_vectorize(query)],
        n_results=max(1, min(limit, 20)),
        include=["documents", "metadatas", "distances"],
    )
    matches = []
    for document, metadata, distance in zip(
        result.get("documents", [[]])[0],
        result.get("metadatas", [[]])[0],
        result.get("distances", [[]])[0],
    ):
        matches.append(
            {"document": json.loads(document), "metadata": metadata, "distance": distance}
        )
    return matches
