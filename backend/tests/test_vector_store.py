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


def test_embedder_and_vector_store_edge_cases():
    embedder = FastHashEmbedder(dimension=256)
    # Empty/punctuation-only text returns zero vector
    zero_vec = embedder.embed_text("... !!! ---")
    assert np.all(zero_vec == 0.0)

    # Empty batch returns empty (0, dimension) array
    empty_batch = embedder.embed_batch([])
    assert empty_batch.shape == (0, 256)

    store = EphemeralVectorStore(dimension=256)
    # Search and remove on empty store
    assert store.similarity_search(zero_vec, top_k=2) == []
    assert store.remove_document("missing") == 0

    # Add empty chunks list is a no-op
    store.add_chunks([], np.empty((0, 256), dtype=np.float32))
    assert store.get_stats()["chunk_count"] == 0

    c1 = DocumentChunk(
        chunk_id="c1",
        document_id="d1",
        source_name="doc1.txt",
        page_number=1,
        text="All rights reserved. Printed in the United States.",
        token_estimate=10,
    )
    c2 = DocumentChunk(
        chunk_id="c2",
        document_id="d2",
        source_name="doc2.txt",
        page_number=2,
        text="Compounding velocity framework drives superior alpha outcomes.",
        token_estimate=10,
    )

    # Shape mismatch raises ValueError
    with pytest.raises(ValueError, match="Vector count must match chunk count"):
        store.add_chunks([c1], np.zeros((2, 256), dtype=np.float32))

    # Incremental add_chunks hits np.vstack branch
    v1 = embedder.embed_batch([c1.text])
    v2 = embedder.embed_batch([c2.text])
    store.add_chunks([c1], v1)
    store.add_chunks([c2], v2)
    assert store.get_stats()["chunk_count"] == 2

    # Query with zero vector + query_text exercising boilerplate penalty and keyword bonus
    results = store.similarity_search(
        zero_vec,
        top_k=2,
        query_text="Compounding velocity framework",
    )
    assert results[0][0].chunk_id == "c2"
    assert results[1][1] < 0  # Boilerplate chunk penalized

    # Filter matching only d1
    filtered = store.similarity_search(v1[0], top_k=2, filter_document_ids=["d1"])
    assert len(filtered) == 1
    assert filtered[0][0].document_id == "d1"

    # Filter matching no documents returns empty list
    assert store.similarity_search(v1[0], top_k=2, filter_document_ids=["none"]) == []

    # Remove all remaining documents clears _vectors
    store.remove_document("d1")
    store.remove_document("d2")
    assert store.get_stats()["chunk_count"] == 0
