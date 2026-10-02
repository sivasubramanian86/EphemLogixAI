"""Tests for GroundedRagEngine and StudioSynthesizer."""

import pytest

from ephemlogix.core.memory_store import InMemorySessionStore
from ephemlogix.rag.engine import GroundedRagEngine
from ephemlogix.rag.studio import StudioSynthesizer


@pytest.mark.asyncio
async def test_rag_engine_with_ingested_content(sample_clean_text: str):
    session = InMemorySessionStore(dimension=256)
    doc = session.ingest_document(sample_clean_text.encode("utf-8"), "architecture.md")

    assert len(doc.chunks) > 0
    assert doc.page_count == 1

    engine = GroundedRagEngine(session_store=session)
    res = await engine.query("What is the RAM footprint?", top_k=2)

    assert res.confidence_score > 0
    assert len(res.citations) > 0
    assert "architecture.md" in res.citations[0].source_name
    assert res.latency_ms >= 0


@pytest.mark.asyncio
async def test_rag_engine_empty_sources():
    session = InMemorySessionStore(dimension=256)
    engine = GroundedRagEngine(session_store=session)
    res = await engine.query("Any question?", top_k=2)

    assert "No relevant content found" in res.answer
    assert len(res.citations) == 0
    assert res.confidence_score == 0.0


@pytest.mark.asyncio
async def test_studio_synthesizer_generates_all_formats(sample_clean_text: str):
    session = InMemorySessionStore(dimension=256)
    session.ingest_document(sample_clean_text.encode("utf-8"), "spec.md")

    engine = GroundedRagEngine(session_store=session)
    studio = StudioSynthesizer(session_store=session, rag_engine=engine)

    brief = await studio.generate_artifact("brief")
    assert brief.artifact_type == "brief"
    assert "Executive Briefing" in brief.title
    assert "spec.md" in brief.sources_used

    guide = await studio.generate_artifact("study_guide")
    assert guide.artifact_type == "study_guide"
    assert "Comprehension Questions" in guide.content_markdown

    faq = await studio.generate_artifact("faq")
    assert faq.artifact_type == "faq"
    assert "Frequently Asked Questions" in faq.content_markdown

    podcast = await studio.generate_artifact("podcast")
    assert podcast.artifact_type == "podcast"
    assert "Alex:" in podcast.content_markdown
    assert "Sam:" in podcast.content_markdown
