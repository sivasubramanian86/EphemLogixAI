"""Tests for FastAPI HTTP endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from ephemlogix.api.app import app


@pytest.mark.asyncio
async def test_health_check_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["app"] == "EphemLogixAI"


@pytest.mark.asyncio
async def test_full_document_lifecycle_and_rag():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Ingest text document
        upload_resp = await client.post(
            "/api/documents/text",
            json={
                "title": "architecture_note",
                "content": "EphemLogixAI is designed with zero-disk persistence in RAM for low-spec 8GB hardware.",
            },
        )
        assert upload_resp.status_code == 200
        doc_data = upload_resp.json()["document"]
        doc_id = doc_data["document_id"]
        assert doc_data["filename"] == "architecture_note.txt"

        # List documents
        list_resp = await client.get("/api/documents")
        assert list_resp.status_code == 200
        docs = list_resp.json()
        assert any(d["document_id"] == doc_id for d in docs)

        # Query chat
        query_resp = await client.post(
            "/api/chat/query",
            json={"query": "How is EphemLogixAI designed?", "top_k": 2},
        )
        assert query_resp.status_code == 200
        q_data = query_resp.json()
        assert "zero-disk persistence" in q_data["answer"] or len(q_data["citations"]) > 0

        # Studio synthesis: brief
        studio_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "brief"},
        )
        assert studio_resp.status_code == 200
        assert studio_resp.json()["artifact_type"] == "brief"

        # Studio synthesis: flashcards
        fc_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "flashcards"},
        )
        assert fc_resp.status_code == 200
        fc_data = fc_resp.json()
        assert fc_data["artifact_type"] == "flashcards"
        assert fc_data["structured_data"] is not None
        assert "cards" in fc_data["structured_data"]
        assert len(fc_data["structured_data"]["cards"]) > 0

        # Studio synthesis: quiz
        quiz_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "quiz"},
        )
        assert quiz_resp.status_code == 200
        quiz_data = quiz_resp.json()
        assert quiz_data["artifact_type"] == "quiz"
        assert quiz_data["structured_data"] is not None
        assert "questions" in quiz_data["structured_data"]

        # Studio synthesis: podcast
        pod_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "podcast"},
        )
        assert pod_resp.status_code == 200
        pod_data = pod_resp.json()
        assert pod_data["artifact_type"] == "podcast"
        assert pod_data["structured_data"] is not None
        assert "dialogue" in pod_data["structured_data"]

        # Studio synthesis: infographic
        info_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "infographic"},
        )
        assert info_resp.status_code == 200
        info_data = info_resp.json()
        assert info_data["artifact_type"] == "infographic"
        assert info_data["structured_data"] is not None
        assert "mermaid" in info_data["structured_data"]

        # Studio synthesis: detailed_analysis
        da_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "detailed_analysis"},
        )
        assert da_resp.status_code == 200
        da_data = da_resp.json()
        assert da_data["artifact_type"] == "detailed_analysis"
        assert "Pareto 80/20" in da_data["content_markdown"]

        # Stats
        stats_resp = await client.get("/api/session/stats")
        assert stats_resp.status_code == 200
        assert stats_resp.json()["active_documents"] >= 1

        # Purge
        purge_resp = await client.post("/api/session/purge")
        assert purge_resp.status_code == 200
        assert purge_resp.json()["status"] == "purged"

        # Confirm empty
        list_after = await client.get("/api/documents")
        assert len(list_after.json()) == 0


@pytest.mark.asyncio
async def test_upload_pdf_file_endpoint(sample_pdf_bytes: bytes):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        files = {"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")}
        resp = await client.post("/api/documents/upload", files=files)
        assert resp.status_code == 200
        data = resp.json()
        doc_id = data["document"]["document_id"]
        assert data["status"] == "success"
        assert data["document"]["filename"] == "sample.pdf"
        assert data["document"]["page_count"] == 2

        # Delete document
        del_resp = await client.delete(f"/api/documents/{doc_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "deleted"

        # Delete non-existent doc
        del_404 = await client.delete("/api/documents/non_existent_id")
        assert del_404.status_code == 404

        # Clean up
        await client.post("/api/session/purge")


@pytest.mark.asyncio
async def test_api_validation_errors_and_settings(monkeypatch: pytest.MonkeyPatch):
    import io

    from fastapi import HTTPException, UploadFile

    from ephemlogix.api.app import lifespan
    from ephemlogix.api.routes import session_store, upload_document
    from ephemlogix.core.config import settings

    # Exercise lifespan startup & teardown purge
    session_store.ingest_document(b"Temporary lifespan document content for testing.", "temp.txt")
    async with lifespan(app):
        assert len(session_store.documents) >= 1
    assert len(session_store.documents) == 0

    # Direct test for missing filename (line 58)
    empty_file = UploadFile(file=io.BytesIO(b"abc"), filename="")
    with pytest.raises(HTTPException) as exc_info:
        await upload_document(empty_file)
    assert exc_info.value.status_code == 400

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # File exceeds MAX_FILE_SIZE_MB (413)
        monkeypatch.setattr(settings, "MAX_FILE_SIZE_MB", 0)
        resp_413 = await client.post(
            "/api/documents/upload",
            files={"file": ("oversize.txt", b"exceeds zero mb limit", "text/plain")},
        )
        assert resp_413.status_code == 413

        # Empty text note title/content (400)
        resp_400_text = await client.post(
            "/api/documents/text",
            json={"title": "", "content": "something"},
        )
        assert resp_400_text.status_code == 400

        # Studio synthesis with empty session (400)
        await client.post("/api/session/purge")
        resp_400_studio = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "brief"},
        )
        assert resp_400_studio.status_code == 400

        # Surgical prompts taxonomy
        prompts_resp = await client.get("/api/surgical/prompts")
        assert prompts_resp.status_code == 200
        assert len(prompts_resp.json()) >= 4

        # Settings engine GET and POST (local & gemini)
        eng_get = await client.get("/api/settings/engine")
        assert eng_get.status_code == 200
        assert eng_get.json()["engine"] == "local"

        eng_post_gemini = await client.post("/api/settings/engine", json={"engine": "gemini"})
        assert eng_post_gemini.status_code == 200
        assert eng_post_gemini.json()["airgap_mode"] is False

        eng_post_local = await client.post("/api/settings/engine", json={"engine": "local"})
        assert eng_post_local.status_code == 200
        assert eng_post_local.json()["airgap_mode"] is True
