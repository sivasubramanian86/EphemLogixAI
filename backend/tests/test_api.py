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

        # Studio synthesis
        studio_resp = await client.post(
            "/api/studio/synthesize",
            json={"artifact_type": "brief"},
        )
        assert studio_resp.status_code == 200
        s_data = studio_resp.json()
        assert s_data["artifact_type"] == "brief"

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
