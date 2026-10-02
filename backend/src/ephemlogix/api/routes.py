from typing import Annotated, Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from ephemlogix.api.schemas import (
    ChatQueryRequest,
    ChatQueryResponse,
    CitationItem,
    DocumentMetadata,
    PurgeResponse,
    SessionStatsResponse,
    StudioRequest,
    StudioResponse,
    UploadResponse,
)
from ephemlogix.core.config import settings
from ephemlogix.core.memory_store import InMemorySessionStore
from ephemlogix.rag.engine import GroundedRagEngine
from ephemlogix.rag.studio import StudioSynthesizer

router = APIRouter(prefix="/api")

# Central volatile session instance bound to lifespan
session_store = InMemorySessionStore(
    dimension=settings.EMBEDDING_DIMENSION,
    chunk_size=settings.MAX_CHUNK_SIZE_CHARS,
    chunk_overlap=settings.CHUNK_OVERLAP_CHARS,
    scrub_pii=settings.ENABLE_PREFLIGHT_PII_REDACTION,
)
rag_engine = GroundedRagEngine(session_store=session_store)
studio_synthesizer = StudioSynthesizer(session_store=session_store, rag_engine=rag_engine)


class RawTextInput(BaseModel):
    """Raw text upload model."""

    title: str
    content: str


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Health and status check."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "mode": "zero-persistence-ephemeral",
        "airgap_mode": settings.AIRGAP_MODE,
    }


@router.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: Annotated[UploadFile, File(...)]) -> UploadResponse:
    """Stream file bytes directly into RAM with zero disk persistence."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    # Read bytes into RAM
    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB.",
        )

    parsed = session_store.ingest_document(raw_bytes=contents, filename=file.filename)
    redaction_count = sum(parsed.redaction_summary.values())

    meta = DocumentMetadata(
        document_id=parsed.document_id,
        filename=parsed.filename,
        file_type=parsed.file_type,
        page_count=parsed.page_count,
        char_count=parsed.char_count,
        chunk_count=len(parsed.chunks),
        redactions_count=redaction_count,
    )

    return UploadResponse(
        status="success",
        document=meta,
        message="Document parsed and indexed in RAM; zero disk write occurred.",
    )


@router.post("/documents/text", response_model=UploadResponse)
async def upload_text_note(payload: RawTextInput) -> UploadResponse:
    """Ingest a raw text note or pasted snippet into memory."""
    if not payload.title or not payload.content:
        raise HTTPException(status_code=400, detail="Title and content are required.")

    raw_bytes = payload.content.encode("utf-8")
    filename = f"{payload.title}.txt" if not payload.title.endswith(".txt") else payload.title
    parsed = session_store.ingest_document(raw_bytes=raw_bytes, filename=filename)
    redaction_count = sum(parsed.redaction_summary.values())

    meta = DocumentMetadata(
        document_id=parsed.document_id,
        filename=parsed.filename,
        file_type=parsed.file_type,
        page_count=parsed.page_count,
        char_count=parsed.char_count,
        chunk_count=len(parsed.chunks),
        redactions_count=redaction_count,
    )

    return UploadResponse(status="success", document=meta)


@router.get("/documents", response_model=list[DocumentMetadata])
async def list_documents() -> list[DocumentMetadata]:
    """List all documents currently held in volatile memory."""
    docs = []
    for doc in session_store.documents.values():
        redaction_count = sum(doc.redaction_summary.values())
        docs.append(
            DocumentMetadata(
                document_id=doc.document_id,
                filename=doc.filename,
                file_type=doc.file_type,
                page_count=doc.page_count,
                char_count=doc.char_count,
                chunk_count=len(doc.chunks),
                redactions_count=redaction_count,
            )
        )
    return docs


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str) -> dict[str, str]:
    """Delete a specific document and its vectors from memory."""
    success = session_store.remove_document(document_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document ID not found in active session.")
    return {"status": "deleted", "document_id": document_id}


@router.post("/chat/query", response_model=ChatQueryResponse)
async def query_documents(payload: ChatQueryRequest) -> ChatQueryResponse:
    """Grounded query execution with citations against active documents."""
    result = await rag_engine.query(
        user_query=payload.query,
        top_k=payload.top_k,
        filter_document_ids=payload.filter_document_ids,
    )

    citations = [
        CitationItem(
            index=c.index,
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            source_name=c.source_name,
            page_number=c.page_number,
            snippet=c.snippet,
            similarity_score=c.similarity_score,
        )
        for c in result.citations
    ]

    return ChatQueryResponse(
        answer=result.answer,
        citations=citations,
        confidence_score=result.confidence_score,
        model_used=result.model_used,
        latency_ms=result.latency_ms,
    )


@router.post("/studio/synthesize", response_model=StudioResponse)
async def synthesize_studio_artifact(payload: StudioRequest) -> StudioResponse:
    """Synthesize executive briefs, study guides, technical FAQs, or podcast scripts."""
    if not session_store.documents:
        raise HTTPException(
            status_code=400,
            detail="Studio synthesis requires at least one active document in memory.",
        )

    artifact = await studio_synthesizer.generate_artifact(
        artifact_type=payload.artifact_type,
        filter_document_ids=payload.filter_document_ids,
    )

    return StudioResponse(
        artifact_type=artifact.artifact_type,
        title=artifact.title,
        content_markdown=artifact.content_markdown,
        sources_used=artifact.sources_used,
        structured_data=artifact.structured_data,
    )


@router.get("/session/stats", response_model=SessionStatsResponse)
async def get_session_stats() -> SessionStatsResponse:
    """Get real-time RAM usage and redactions metrics."""
    stats = session_store.get_session_stats()
    return SessionStatsResponse(
        active_documents=stats["active_documents"],
        total_chunks=stats["total_chunks"],
        total_characters=stats["total_characters"],
        total_redactions=stats["total_redactions"],
        estimated_ram_kb=stats["estimated_ram_kb"],
        documents=[DocumentMetadata(**d) for d in stats["documents"]],
    )


@router.post("/session/purge", response_model=PurgeResponse)
async def purge_session() -> PurgeResponse:
    """Zero out all memory buffers and vector indexes immediately."""
    session_store.purge()
    return PurgeResponse()
