"""Tests for GeminiNotebookEngine client initialization, fallback, and multimodal methods."""

from types import SimpleNamespace

import pytest

from ephemlogix.core.config import settings
from ephemlogix.rag.gemini_notebook import GeminiNotebookEngine


def test_gemini_client_initialization_paths(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "AIRGAP_MODE", False)

    # 1. Vertex AI path succeeds
    monkeypatch.setattr(settings, "USE_VERTEX_AI", True)
    monkeypatch.setattr(settings, "GCP_PROJECT_ID", "proj-123")
    monkeypatch.setattr("ephemlogix.rag.gemini_notebook.genai.Client", lambda **kw: SimpleNamespace(kw=kw))
    eng = GeminiNotebookEngine()
    assert eng.is_available is True

    # 2. Vertex AI fails -> falls back to API key
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")

    def client_fail_vertex(**kw):
        if kw.get("vertexai"):
            raise RuntimeError("vertex unavailable")
        return SimpleNamespace(kw=kw)

    monkeypatch.setattr("ephemlogix.rag.gemini_notebook.genai.Client", client_fail_vertex)
    eng2 = GeminiNotebookEngine()
    assert eng2.is_available is True

    # 3. API key client also fails -> unavailable
    monkeypatch.setattr(settings, "USE_VERTEX_AI", False)

    def client_always_fail(**_kw):
        raise RuntimeError("bad api key")

    monkeypatch.setattr("ephemlogix.rag.gemini_notebook.genai.Client", client_always_fail)
    eng3 = GeminiNotebookEngine()
    assert eng3.is_available is False

    # 4. No credentials at all, and lazy _initialized=False path
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    eng4 = GeminiNotebookEngine()
    eng4._initialized = False
    assert eng4.is_available is False


@pytest.mark.asyncio
async def test_gemini_fallback_and_multimodal_operations(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "AIRGAP_MODE", False)
    monkeypatch.setattr(settings, "USE_VERTEX_AI", False)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "dummy-key")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(settings, "GEMINI_FALLBACK_MODELS", ["gemini-2.5-flash", "gemini-2.5-flash-lite"])

    calls: list[str] = []

    def generate_content_404_then_ok(model, contents, config=None):
        calls.append(model)
        if model == "gemini-2.5-flash":
            raise RuntimeError("404 NOT_FOUND model deprecated")
        return SimpleNamespace(text="Answer grounded on (Page 12) and (Page 12) plus (Page 15-16).")

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content_404_then_ok))
    monkeypatch.setattr("ephemlogix.rag.gemini_notebook.genai.Client", lambda **_kw: fake_client)

    eng = GeminiNotebookEngine()
    answer, citations = await eng.query_multimodal_document(
        raw_bytes=b"hello",
        filename="report.pdf",
        user_query="Summarize findings",
        file_type="application/pdf",
    )
    assert "Page 12" in answer
    assert len(citations) == 2
    assert citations[0].page_number == 12
    assert citations[1].page_number == 15
    assert eng._active_model == "gemini-2.5-flash-lite"
    assert calls == ["gemini-2.5-flash", "gemini-2.5-flash-lite"]

    # Extract chapters JSON
    fake_client.models.generate_content = lambda **_kw: SimpleNamespace(
        text='[{"number": 1, "title": "Intro", "start_page": 1, "end_page": 5, "summary": "Overview."}]'
    )
    chapters = await eng.extract_chapters_multimodal(b"%PDF", "book.pdf")
    assert len(chapters) == 1
    assert chapters[0].title == "Intro"

    # Studio artifact generation
    fake_client.models.generate_content = lambda **_kw: SimpleNamespace(text="# Generated Artifact")
    studio_md = await eng.generate_studio_artifact_multimodal(b"%PDF", "book.pdf", "quiz")
    assert studio_md == "# Generated Artifact"

    # Extract chapters exception returns []
    def raise_bad_json(**_kw):
        return SimpleNamespace(text="not-json")

    fake_client.models.generate_content = raise_bad_json
    assert await eng.extract_chapters_multimodal(b"%PDF", "book.pdf") == []

    # Non-404 error re-raises immediately from _generate_content_with_fallback & query
    def raise_auth_err(**_kw):
        raise RuntimeError("500 internal server error")

    fake_client.models.generate_content = raise_auth_err
    with pytest.raises(RuntimeError, match="500 internal"):
        await eng.query_multimodal_document(b"%PDF", "book.pdf", "q")

    # All models exhausted with 404 raises RuntimeError
    def raise_always_404(**_kw):
        raise RuntimeError("NOT_FOUND")

    fake_client.models.generate_content = raise_always_404
    with pytest.raises(RuntimeError, match="All Gemini models exhausted"):
        eng._generate_content_with_fallback(contents=["hi"])


@pytest.mark.asyncio
async def test_gemini_unavailable_guards(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "AIRGAP_MODE", True)
    eng = GeminiNotebookEngine()
    assert eng.is_available is False

    with pytest.raises(RuntimeError, match="unavailable"):
        await eng.query_multimodal_document(b"x", "a.pdf", "q")

    assert await eng.extract_chapters_multimodal(b"x", "a.pdf") == []

    with pytest.raises(RuntimeError, match="unavailable"):
        await eng.generate_studio_artifact_multimodal(b"x", "a.pdf", "brief")
