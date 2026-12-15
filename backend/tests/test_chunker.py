"""Tests for RecursiveTextChunker."""

from ephemlogix.ingestion.chunker import RecursiveTextChunker


def test_chunker_empty_string():
    chunker = RecursiveTextChunker(chunk_size=200, chunk_overlap=20)
    chunks = chunker.chunk_page("doc_1", "test.txt", 1, "")
    assert chunks == []


def test_chunker_creates_bounded_chunks():
    chunker = RecursiveTextChunker(chunk_size=100, chunk_overlap=20)
    long_text = "This is a detailed paragraph explaining ephemeral computing. " * 10
    chunks = chunker.chunk_page("doc_1", "test.txt", 1, long_text)

    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.document_id == "doc_1"
        assert chunk.page_number == 1
        assert chunk.source_name == "test.txt"
        assert chunk.token_estimate > 0
        assert len(chunk.text) <= 150  # Allows boundary padding


def test_chunker_paragraph_and_unbroken_boundaries():
    chunker = RecursiveTextChunker(chunk_size=100, chunk_overlap=20)
    # Paragraph break (\n\n) inside upper 45% of [0..100] window (pos >= 55)
    para_text = ("A" * 70) + "\n\n" + ("B" * 80)
    chunks = chunker.chunk_page("doc_p", "para.txt", 1, para_text)
    assert len(chunks) >= 2
    assert chunks[0].text == "A" * 70

    # Unbroken token with no spaces/punctuation falls back to hard window end
    solid = "X" * 160
    solid_chunks = chunker.chunk_page("doc_s", "solid.txt", 1, solid)
    assert len(solid_chunks) >= 2
    assert len(solid_chunks[0].text) == 100
