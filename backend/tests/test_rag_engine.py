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


@pytest.mark.asyncio
async def test_rag_engine_intents_filters_and_gemini_paths(monkeypatch: pytest.MonkeyPatch):
    from ephemlogix.api.schemas import CitationItem
    from ephemlogix.core.config import settings
    from ephemlogix.ingestion.parser import ChapterInfo
    from ephemlogix.rag.engine import CitationReference

    session = InMemorySessionStore(dimension=256)
    rich_text = (
        "# Chapter 1: Core Architecture\n"
        "EphemLogixAI is defined as a volatile zero-persistence memory system for privacy. "
        "The crucial strategy relies on a fundamental framework across multiple pages. "
        "This essential methodology provides deterministic results without disk writes. "
        "Avoid the common pitfall of caching unencrypted buffers on disk.\n"
        "# Chapter 2: Verification\n"
        "Key takeaway: citation verification ensures every claim maps to source pages. "
        "All rights reserved. Printed in the United States."
    )
    doc = session.ingest_document(rich_text.encode("utf-8"), "handbook.md")
    doc.chapters = [
        ChapterInfo(number=1, title="Core Architecture", start_page=1, end_page=2, summary="A" * 90 + ". Second sentence."),
        ChapterInfo(number=2, title="Verification", start_page=3, end_page=3, summary=""),
    ]

    engine = GroundedRagEngine(session_store=session)

    # Filter matching nothing -> No relevant content found
    no_match = await engine.query("RAM architecture?", filter_document_ids=["missing_doc"])
    assert no_match.answer == "No relevant content found in active sources."
    assert no_match.confidence_score == 0.0

    # Intent: chapter_list (with chapters and with filter)
    ch_list = await engine.query("How many chapters in this book?", filter_document_ids=[doc.document_id])
    assert "Core Architecture" in ch_list.answer
    assert "Pages 1-2" in ch_list.answer
    assert "Page 3" in ch_list.answer

    # Intent: chapter_summary
    ch_sum = await engine.query("Give a chapter summary")
    assert "Detailed Chapter-by-Chapter Summaries" in ch_sum.answer

    # Intent: evaluation (with assertions)
    eval_res = await engine.query("Is this book worth reading?")
    assert "Highly Recommended" in eval_res.answer

    # Intent: takeaways (hits both >=5 takeaways in chunks and >=5 citations fallback)
    take_res = await engine.query("What are the key takeaways from this book?")
    assert "Executive Key Takeaways" in take_res.answer

    many_takeaway_sents = " ".join(
        [
            f"The crucial principle number {i} establishes a superior framework for growth."
            for i in range(1, 7)
        ]
    )
    doc_take = session.ingest_document(many_takeaway_sents.encode("utf-8"), "takeaways.md")
    take_full = engine._synthesize_takeaways(doc_take, "Takeaways", [])
    assert "5. **Finding" in take_full

    from types import SimpleNamespace

    many_cits = [
        CitationReference(i, f"c{i}", doc.document_id, "t.txt", i, f"Valid fallback citation sentence number {i} exceeding thirty characters.", 0.9)
        for i in range(1, 7)
    ]
    empty_kw_doc = SimpleNamespace(chunks=[SimpleNamespace(text="No keywords here at all.", page_number=1)], page_count=1)
    take_cit_fb = engine._synthesize_takeaways(empty_kw_doc, "Fallback", many_cits)
    assert "5. **Finding" in take_cit_fb

    # Intent: evaluation & chapter_list & chapter_summary when doc has no chapters/assertions
    doc.chapters = []
    doc.chunks[0].text = "Short plain chunk without keywords."
    assert "continuous sections" in engine._synthesize_chapter_list(doc, "Handbook")
    assert "continuously across volatile RAM" in engine._synthesize_chapter_summaries(doc, "Handbook")
    eval_fallback = engine._synthesize_evaluation(None, "Empty", [])
    assert "rigorous principles" in eval_fallback

    # _synthesize_factual edge cases: empty, all boilerplate, multiple valid citations
    assert engine._synthesize_factual("q", []) == "No verifiable evidence found in active sources."
    bp_cit = [
        CitationReference(1, "c1", doc.document_id, "bp.txt", 1, "All rights reserved.", 0.9),
    ]
    assert "Primary Finding" in engine._synthesize_factual("q", bp_cit)

    multi_cits = [
        CitationReference(1, "c1", doc.document_id, "a.txt", 1, "First valid evidence sentence.", 0.9),
        CitationReference(2, "c2", doc.document_id, "a.txt", 2, "Second corroborating detail is long enough for sentence split. Extra info.", 0.8),
        CitationReference(3, "c3", doc.document_id, "a.txt", 3, "Short", 0.7),
    ]
    factual_multi = engine._synthesize_factual("q", multi_cits)
    assert "Corroborating Evidence" in factual_multi

    # Online Mode A: Gemini multimodal success (populating empty citations) + exception fallback
    monkeypatch.setattr(settings, "AIRGAP_MODE", False)
    monkeypatch.setattr(type(engine.gemini_engine), "is_available", property(lambda _self: True))

    async def fake_query_mm(**_kw):
        return "Gemini grounded answer (Page 1).", [
            CitationItem(index=1, chunk_id="g1", document_id=doc.document_id, source_name="handbook.md", page_number=1, snippet="Evidence", similarity_score=0.99)
        ]

    monkeypatch.setattr(engine.gemini_engine, "query_multimodal_document", fake_query_mm)
    cits_empty: list[CitationReference] = []
    ans, model_used = await engine._generate_response("q", "ctx", cits_empty, "factual", [doc.document_id])
    assert "Gemini grounded answer" in ans
    assert "Google Gemini Notebook" in model_used
    assert len(cits_empty) == 1

    async def fake_query_mm_fail(**_kw):
        raise RuntimeError("API transient error")

    monkeypatch.setattr(engine.gemini_engine, "query_multimodal_document", fake_query_mm_fail)
    ans_fb, model_fb = await engine._generate_response("q", "ctx", cits_empty, "factual")
    assert model_fb == "Local Zero-Persistence Engine"


@pytest.mark.asyncio
async def test_studio_synthesizer_all_branches_and_gemini(monkeypatch: pytest.MonkeyPatch):
    from ephemlogix.core.config import settings
    from ephemlogix.rag.engine import CitationReference
    from ephemlogix.rag.studio import ExtractedFeatures

    session = InMemorySessionStore(dimension=256)
    rich_doc = "\n".join(
        [
            "EphemLogix is defined as a volatile in-memory research enclave for document intelligence.",
            "Hebbian Learning: Neurons that fire together wire together across repeated practice sessions.",
            "Vector Cache refers to transient numerical arrays stored strictly in RAM without disk footprints.",
            "Zero Persistence means all data structures vanish immediately on session termination or purge.",
            "This crucial strategy enables deterministic citation verification across large documents.",
            "Avoid the common pitfall of persisting raw prompts or unredacted user data on disk.",
        ]
        + [f"Assertion {i}: The fundamental framework requires disciplined execution step {i}." for i in range(1, 18)]
        + [f"Pitfall {i}: Always avoid unverified mistake number {i} during production deployment." for i in range(1, 10)]
    )
    doc = session.ingest_document(rich_doc.encode("utf-8"), "master_guide.md")
    doc2 = session.ingest_document(b"Second document content for filter coverage.", "other.md")

    engine = GroundedRagEngine(session_store=session)
    studio = StudioSynthesizer(session_store=session, rag_engine=engine)

    # veo_video artifact + filter_document_ids
    veo = await studio.generate_artifact("veo_video", filter_document_ids=[doc.document_id])
    assert veo.artifact_type == "veo_video"
    assert "Scene 1" in veo.content_markdown

    # Detailed analysis + podcast with pitfalls and >80 char definition truncation
    da = await studio.generate_artifact("detailed_analysis", filter_document_ids=[doc.document_id])
    assert "Critical Implementation Pitfalls" in da.content_markdown
    assert doc2.filename not in da.sources_used

    pod_rich = await studio.generate_artifact("podcast", filter_document_ids=[doc.document_id])
    assert "specifically warns" in pod_rich.content_markdown

    # Online Gemini Studio branch (success + exception fallback)
    monkeypatch.setattr(settings, "AIRGAP_MODE", False)
    monkeypatch.setattr(type(engine.gemini_engine), "is_available", property(lambda _self: True))

    async def fake_studio_mm(**_kw):
        return "# Gemini Studio Markdown"

    monkeypatch.setattr(engine.gemini_engine, "generate_studio_artifact_multimodal", fake_studio_mm)
    online_da = await studio.generate_artifact("detailed_analysis")
    assert online_da.content_markdown == "# Gemini Studio Markdown"

    online_filtered = await studio.generate_artifact("brief", filter_document_ids=[doc.document_id])
    assert online_filtered.content_markdown == "# Gemini Studio Markdown"

    async def fake_studio_fail(**_kw):
        raise RuntimeError("Studio error")

    monkeypatch.setattr(engine.gemini_engine, "generate_studio_artifact_multimodal", fake_studio_fail)
    fb_brief = await studio.generate_artifact("brief")
    assert fb_brief.artifact_type == "brief"

    # Exercise fallback branches with empty / minimal ExtractedFeatures
    monkeypatch.setattr(settings, "AIRGAP_MODE", True)
    empty_feats = ExtractedFeatures(
        doc_title="EmptyDoc",
        sources=["EmptyDoc.txt"],
        total_pages=1,
        total_chunks=0,
        definitions=[],
        assertions=[],
        pitfalls=[],
        citations=[CitationReference(1, "c1", "d1", "EmptyDoc.txt", 1, "Fallback excerpt text.", 0.8)],
    )
    assert "Systemic Architecture" in studio._build_dynamic_detailed_analysis(empty_feats).content_markdown
    assert studio._build_dynamic_flashcards(empty_feats).structured_data["total_cards"] == 1
    assert "operational guidelines" in studio._build_dynamic_podcast(empty_feats).content_markdown
    assert "Core Paradigm" in studio._build_dynamic_infographic(empty_feats).content_markdown
    assert "operating assumptions" in studio._build_dynamic_study_guide(empty_feats).content_markdown
    assert "established on Page 1" in studio._build_dynamic_faq(empty_feats).content_markdown
    assert "Core thesis verified" in studio._build_dynamic_executive_brief(empty_feats).content_markdown

    # Assertions-only features (no definitions)
    assert_feats = ExtractedFeatures(
        doc_title="AssertDoc",
        sources=["AssertDoc.txt"],
        total_pages=2,
        total_chunks=3,
        definitions=[],
        assertions=[
            {"sentence": f"Key strategic assertion number {i} for synthesis.", "page": 1, "source": "AssertDoc.txt"}
            for i in range(1, 8)
        ],
        pitfalls=[],
        citations=[],
    )
    assert "Pillar 1" in studio._build_dynamic_detailed_analysis(assert_feats).content_markdown
    assert studio._build_dynamic_flashcards(assert_feats).structured_data["total_cards"] == 6
    assert "Key strategic assertion" in studio._build_dynamic_podcast(assert_feats).content_markdown
    assert "Pillar 1" in studio._build_dynamic_infographic(assert_feats).content_markdown
    assert "Takeaway 1" in studio._build_dynamic_executive_brief(assert_feats).content_markdown

    # Direct coverage of _extract_document_features with fallback loop >= 8 definitions in one chunk
    many_sentences = ". ".join([f"Alpha{i} beta gamma delta epsilon zeta" for i in range(1, 13)]) + "."
    doc_many = session.ingest_document(many_sentences.encode("utf-8"), "many.txt")
    feats_many = studio._extract_document_features([], filter_document_ids=[doc_many.document_id])
    assert len(feats_many.definitions) >= 8

    # _extract_document_features when filter matches nothing but citations exist
    feats_cits = studio._extract_document_features(
        [CitationReference(1, "c1", "d_x", "cited.txt", 1, "Snippet", 0.9)],
        filter_document_ids=["nonexistent"],
    )
    assert feats_cits.sources == ["cited.txt"]

    # Direct coverage of _generate_with_gemini helper
    assert await studio._generate_with_gemini("brief", empty_feats, empty_feats.citations) is None

    monkeypatch.setattr(settings, "AIRGAP_MODE", False)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    from types import SimpleNamespace

    monkeypatch.setattr(
        "google.genai.Client",
        lambda **_kw: SimpleNamespace(
            models=SimpleNamespace(
                generate_content=lambda **_gkw: SimpleNamespace(
                    text='```json\n{"markdown": "# OK", "structured_data": {"x": 1}}\n```'
                )
            )
        ),
    )
    gem_art = await studio._generate_with_gemini("brief", empty_feats, empty_feats.citations)
    assert gem_art is not None
    assert gem_art.content_markdown == "# OK"

    monkeypatch.setattr(
        "google.genai.Client",
        lambda **_kw: SimpleNamespace(
            models=SimpleNamespace(generate_content=lambda **_gkw: SimpleNamespace(text=""))
        ),
    )
    assert await studio._generate_with_gemini("brief", empty_feats, empty_feats.citations) is None

    def raise_client(**_kw):
        raise RuntimeError("boom")

    monkeypatch.setattr("google.genai.Client", raise_client)
    assert await studio._generate_with_gemini("brief", empty_feats, empty_feats.citations) is None
