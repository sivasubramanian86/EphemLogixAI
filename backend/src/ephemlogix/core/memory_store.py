"""Central volatile document repository managing in-memory lifecycle."""

import gc
import threading
from typing import Any

from ephemlogix.embeddings.embedder import UnifiedEmbedder
from ephemlogix.embeddings.vector_store import EphemeralVectorStore
from ephemlogix.ingestion.parser import DocumentParser, ParsedDocument


class InMemorySessionStore:
    """Thread-safe manager for volatile in-RAM document indexes."""

    def __init__(
        self,
        dimension: int = 256,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
        scrub_pii: bool = True,
    ):
        self._lock = threading.Lock()
        self.parser = DocumentParser(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            scrub_pii=scrub_pii,
        )
        self.vector_store = EphemeralVectorStore(dimension=dimension)
        self.embedder = UnifiedEmbedder(dimension=dimension)
        self.documents: dict[str, ParsedDocument] = {}

    def ingest_document(self, raw_bytes: bytes, filename: str) -> ParsedDocument:
        """Parse, vectorize, and register document completely in volatile RAM."""
        with self._lock:
            parsed = self.parser.parse_bytes(raw_bytes, filename)

            if parsed.chunks:
                texts = [c.text for c in parsed.chunks]
                vectors = self.embedder.embed_chunks(texts)
                self.vector_store.add_chunks(parsed.chunks, vectors)

            self.documents[parsed.document_id] = parsed
            return parsed

    def remove_document(self, document_id: str) -> bool:
        """Remove document and its vectors from memory."""
        with self._lock:
            if document_id not in self.documents:
                return False
            del self.documents[document_id]
            self.vector_store.remove_document(document_id)
            gc.collect()
            return True

    def purge(self) -> None:
        """Zero out all in-memory structures and force garbage collection."""
        with self._lock:
            self.documents.clear()
            self.vector_store.purge()
            gc.collect()

    def get_session_stats(self) -> dict[str, Any]:
        """Provide detailed memory and inventory metrics."""
        with self._lock:
            doc_stats = []
            total_chars = 0
            total_chunks = 0
            total_redactions = 0

            for doc in self.documents.values():
                redaction_count = sum(doc.redaction_summary.values())
                total_redactions += redaction_count
                total_chars += doc.char_count
                total_chunks += len(doc.chunks)
                doc_stats.append(
                    {
                        "document_id": doc.document_id,
                        "filename": doc.filename,
                        "file_type": doc.file_type,
                        "page_count": doc.page_count,
                        "char_count": doc.char_count,
                        "chunk_count": len(doc.chunks),
                        "redactions_count": redaction_count,
                    }
                )

            v_stats = self.vector_store.get_stats()
            # Rough memory footprint estimate: chars (2 bytes) + vectors (4 bytes each)
            estimated_ram_kb = (
                (total_chars * 2) + v_stats.get("vector_memory_bytes", 0) + (total_chunks * 256)
            ) // 1024

            return {
                "active_documents": len(self.documents),
                "total_chunks": total_chunks,
                "total_characters": total_chars,
                "total_redactions": total_redactions,
                "estimated_ram_kb": estimated_ram_kb,
                "documents": doc_stats,
            }
