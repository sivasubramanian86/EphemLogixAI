"""Volatile in-memory vector store using NumPy for fast cosine similarity."""

import gc
import re
import threading

import numpy as np

from ephemlogix.ingestion.chunker import DocumentChunk

STOP_WORDS = {
    "what",
    "how",
    "why",
    "when",
    "where",
    "who",
    "which",
    "does",
    "do",
    "did",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "have",
    "has",
    "had",
    "the",
    "and",
    "or",
    "for",
    "with",
    "about",
    "against",
    "between",
    "into",
    "through",
    "during",
    "before",
    "after",
    "above",
    "below",
    "to",
    "from",
    "up",
    "down",
    "in",
    "out",
    "on",
    "off",
    "over",
    "under",
    "again",
    "further",
    "then",
    "once",
    "here",
    "there",
    "all",
    "any",
    "both",
    "each",
    "few",
    "more",
    "most",
    "other",
    "some",
    "such",
    "no",
    "nor",
    "not",
    "only",
    "own",
    "same",
    "so",
    "than",
    "too",
    "very",
    "can",
    "will",
    "just",
    "should",
    "now",
    "tell",
    "explain",
    "describe",
    "give",
    "me",
    "you",
    "your",
    "they",
    "them",
    "this",
    "that",
    "these",
    "those",
    "work",
    "works",
    "worked",
    "book",
    "books",
    "read",
    "reading",
    "document",
    "documents",
    "paper",
    "text",
    "page",
    "pages",
    "chapter",
    "chapters",
    "author",
    "authors",
    "takeaway",
    "takeaways",
    "worth",
    "summary",
    "summarize",
    "overview",
    "like",
    "say",
    "said",
    "says",
    "mention",
    "mentions",
    "discussed",
    "discuss",
    "good",
    "bad",
    "recommend",
}


class EphemeralVectorStore:
    """Thread-safe, volatile vector database that operates strictly in host RAM."""

    def __init__(self, dimension: int = 256):
        self.dimension = dimension
        self._lock = threading.Lock()
        self._chunks: list[DocumentChunk] = []
        self._vectors: np.ndarray = np.empty((0, dimension), dtype=np.float32)

    def add_chunks(self, chunks: list[DocumentChunk], vectors: np.ndarray) -> None:
        """Add chunks and their corresponding normalized vectors into RAM."""
        if len(chunks) == 0:
            return

        if vectors.shape[0] != len(chunks):
            raise ValueError("Vector count must match chunk count.")

        with self._lock:
            # Ensure float32 and L2 normalized
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            normalized = (vectors / norms).astype(np.float32)

            self._chunks.extend(chunks)
            if self._vectors.shape[0] == 0:
                self._vectors = normalized
            else:
                self._vectors = np.vstack([self._vectors, normalized])

    def similarity_search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filter_document_ids: list[str] | None = None,
        query_text: str = "",
    ) -> list[tuple[DocumentChunk, float]]:
        """Compute hybrid similarity combining normalized cosine dot product and lexical keyword bonuses."""
        with self._lock:
            if self._vectors.shape[0] == 0:
                return []

            # Normalize query vector
            q_norm = np.linalg.norm(query_vector)
            if q_norm == 0:
                q_norm = 1.0
            q_normalized = (query_vector / q_norm).astype(np.float32)

            # Cosine similarity is the dot product of normalized vectors
            scores = np.dot(self._vectors, q_normalized).flatten()

            # Smart content keyword boost (filters stop words to prioritize rare domain terms)
            if query_text:
                q_words = [w.lower() for w in re.findall(r"\w+", query_text)]
                content_keywords = [w for w in q_words if w not in STOP_WORDS and len(w) > 2]
                q_lower = query_text.lower()
                for i, chk in enumerate(self._chunks):
                    c_lower = chk.text.lower()
                    # Penalize boilerplate notices and other-book bibliographies
                    if any(bp in c_lower for bp in [
                        "all rights reserved",
                        "printed in the united states",
                        "cataloging-in-publication",
                        "www.copyright.com",
                        "published eleven other books",
                        "nasd rule",
                        "nyse rule",
                        "finra",
                        "broker-dealer",
                        "disclaimer",
                        "general information only",
                        "no part of this publication",
                        "strictly confidential and may not be reproduced",
                    ]):
                        scores[i] -= 20.0

                    bonus = 0.0
                    if q_lower in c_lower:
                        bonus += 5.0
                    for kw in content_keywords:
                        matches = len(re.findall(r"\b" + re.escape(kw) + r"\b", c_lower))
                        if matches > 0:
                            weight = 3.0 if len(kw) >= 5 or kw.isupper() else 1.5
                            bonus += weight * min(matches, 3)
                    scores[i] += bonus

            # Apply document filtering if specified
            if filter_document_ids:
                allowed_set = set(filter_document_ids)
                candidate_indices = [
                    i for i, chk in enumerate(self._chunks) if chk.document_id in allowed_set
                ]
            else:
                candidate_indices = list(range(len(self._chunks)))

            if not candidate_indices:
                return []

            candidate_scores = scores[candidate_indices]
            # Get top indices
            sorted_relative_indices = np.argsort(candidate_scores)[::-1][:top_k]

            results: list[tuple[DocumentChunk, float]] = []
            for rel_idx in sorted_relative_indices:
                abs_idx = candidate_indices[rel_idx]
                results.append((self._chunks[abs_idx], float(scores[abs_idx])))

            return results

    def remove_document(self, document_id: str) -> int:
        """Remove all chunks and vector entries associated with a document ID."""
        with self._lock:
            if not self._chunks:
                return 0

            keep_indices = [
                i for i, chk in enumerate(self._chunks) if chk.document_id != document_id
            ]
            removed_count = len(self._chunks) - len(keep_indices)

            self._chunks = [self._chunks[i] for i in keep_indices]
            if keep_indices:
                self._vectors = self._vectors[keep_indices]
            else:
                self._vectors = np.empty((0, self.dimension), dtype=np.float32)

            gc.collect()
            return removed_count

    def purge(self) -> None:
        """Zero out and release all memory immediately."""
        with self._lock:
            if self._vectors.shape[0] > 0:
                # Explicit zero-fill before releasing
                self._vectors.fill(0)
            self._vectors = np.empty((0, self.dimension), dtype=np.float32)
            self._chunks.clear()
            gc.collect()

    def get_stats(self) -> dict[str, int]:
        """Return current in-memory store metrics."""
        with self._lock:
            vector_bytes = self._vectors.nbytes
            chunk_count = len(self._chunks)
            unique_docs = len({chk.document_id for chk in self._chunks})
            return {
                "chunk_count": chunk_count,
                "document_count": unique_docs,
                "vector_memory_bytes": vector_bytes,
            }
