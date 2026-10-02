"""Tests for EphemeralVectorStore and Embedder."""

import numpy as np
import pytest

from ephemlogix.embeddings.embedder import FastHashEmbedder, UnifiedEmbedder
from ephemlogix.embeddings.vector_store import EphemeralVectorStore
from ephemlogix.ingestion.chunker import DocumentChunk


def test_embedder_deterministic_generation():
    embedder = FastHashEmbedder(dimension=256)
    vec1 = embedder.embed_text("ephemeral zero-persistence privacy")
    vec2 = embedder.embed_text("ephemeral zero-persistence privacy")

    assert vec1.shape == (256,)
    assert np.allclose(vec1, vec2)
    # Check normalized
    norm = np.linalg.norm(vec1)
    assert pytest.approx(norm, rel=1e-3) == 1.0


def test_vector_store_add_search_and_purge():
    store = EphemeralVectorStore(dimension=256)
    embedder = UnifiedEmbedder(dimension=256)

    chunk1 = DocumentChunk(
        chunk_id="c1",
        document_id="d1",
        source_name="guide.txt",
        page_number=1,
        text="FastAPI runs in memory without disk persistence.",
        token_estimate=10,
    )
    chunk2 = DocumentChunk(
        chunk_id="c2",
        document_id="d2",
        source_name="notes.txt",
        page_number=1,
        text="Cooking recipes for Italian pizza with cheese.",
        token_estimate=10,
    )

    vecs = embedder.embed_chunks([chunk1.text, chunk2.text])
    store.add_chunks([chunk1, chunk2], vecs)

    stats = store.get_stats()
    assert stats["chunk_count"] == 2
    assert stats["document_count"] == 2

    # Query matching chunk1
    q_vec = embedder.embed_query("memory persistence")
    results = store.similarity_search(q_vec, top_k=2)

    assert len(results) == 2
    top_chunk, top_score = results[0]
    assert top_chunk.chunk_id == "c1"
    assert top_score > results[1][1]

    # Test remove document
    removed = store.remove_document("d2")
    assert removed == 1
    assert store.get_stats()["chunk_count"] == 1

    # Test purge
    store.purge()
    assert store.get_stats()["chunk_count"] == 0
