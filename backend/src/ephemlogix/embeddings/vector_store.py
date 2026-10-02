"""Volatile in-memory vector store using NumPy for fast cosine similarity."""

import gc
import threading

import numpy as np

from ephemlogix.ingestion.chunker import DocumentChunk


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
    ) -> list[tuple[DocumentChunk, float]]:
        """Compute cosine similarity via dot product against normalized vectors."""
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
