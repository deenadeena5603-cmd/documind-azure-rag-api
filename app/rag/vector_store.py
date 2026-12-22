from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np

from app.core.config import Settings
from app.ingestion.chunker import DocumentChunk

LOCAL_DIM = 128


def _local_embed(text: str) -> list[float]:
    """Deterministic lightweight local embedding using hashed token projections."""
    vec = np.zeros(LOCAL_DIM, dtype=np.float32)
    tokens = [t.strip(".,!?;:\"'()[]{}").lower() for t in text.split() if t.strip()]
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "little") % LOCAL_DIM
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


class VectorStore:
    """Unified vector store supporting local JSON/NumPy or Azure AI Search."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.backend = settings.ai_backend.lower()
        self.index_file = settings.local_index_dir / "index.json"
        self._records: list[dict] = []

        if self.backend == "local":
            self._load_local()
        elif self.backend == "azure":
            from azure.core.credentials import AzureKeyCredential
            from azure.search.documents import SearchClient
            from openai import AzureOpenAI

            self._openai = AzureOpenAI(
                azure_endpoint=settings.azure_openai_endpoint,
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
            )
            self._search = SearchClient(
                endpoint=settings.azure_search_endpoint,
                index_name=settings.azure_search_index_name,
                credential=AzureKeyCredential(settings.azure_search_api_key),
            )
        else:
            raise ValueError(f"Unsupported ai_backend: {self.backend}")

    def _load_local(self) -> None:
        if self.index_file.exists():
            self._records = json.loads(self.index_file.read_text(encoding="utf-8"))
        else:
            self._records = []

    def _save_local(self) -> None:
        self.index_file.parent.mkdir(parents=True, exist_ok=True)
        self.index_file.write_text(json.dumps(self._records, indent=2), encoding="utf-8")

    def embed(self, text: str) -> list[float]:
        if self.backend == "local":
            return _local_embed(text)
        resp = self._openai.embeddings.create(
            input=text,
            model=self.settings.azure_openai_embedding_deployment,
        )
        return resp.data[0].embedding

    def upsert_chunks(self, chunks: list[DocumentChunk]) -> int:
        if not chunks:
            return 0

        if self.backend == "local":
            existing_ids = {r["chunk_id"]: i for i, r in enumerate(self._records)}
            for chunk in chunks:
                record = {
                    "chunk_id": chunk.chunk_id,
                    "source": chunk.source,
                    "index": chunk.index,
                    "text": chunk.text,
                    "vector": self.embed(chunk.text),
                }
                if chunk.chunk_id in existing_ids:
                    self._records[existing_ids[chunk.chunk_id]] = record
                else:
                    self._records.append(record)
            self._save_local()
            return len(chunks)

        docs = [
            {
                "id": c.chunk_id.replace("#", "_").replace(".", "_"),
                "chunk_id": c.chunk_id,
                "source": c.source,
                "content": c.text,
                "contentVector": self.embed(c.text),
            }
            for c in chunks
        ]
        self._search.upload_documents(documents=docs)
        return len(docs)

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        if self.backend == "local":
            if not self._records:
                return []
            q_vec = np.array(self.embed(query), dtype=np.float32)
            q_terms = set(query.lower().split())
            scored: list[tuple[float, dict]] = []
            for rec in self._records:
                v = np.array(rec["vector"], dtype=np.float32)
                cos_sim = float(np.dot(q_vec, v))
                text_terms = set(rec["text"].lower().split())
                overlap = len(q_terms & text_terms) / max(1, len(q_terms))
                score = 0.7 * cos_sim + 0.3 * overlap
                scored.append((score, rec))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [
                {
                    "chunk_id": rec["chunk_id"],
                    "source": rec["source"],
                    "text": rec["text"],
                    "score": round(score, 4),
                }
                for score, rec in scored[:top_k]
            ]

        from azure.search.documents.models import VectorizedQuery

        vector_query = VectorizedQuery(
            vector=self.embed(query),
            k_nearest_neighbors=top_k,
            fields="contentVector",
        )
        results = self._search.search(
            search_text=query,
            vector_queries=[vector_query],
            top=top_k,
        )
        return [
            {
                "chunk_id": r["chunk_id"],
                "source": r["source"],
                "text": r["content"],
                "score": r.get("@search.score", 0.0),
            }
            for r in results
        ]
