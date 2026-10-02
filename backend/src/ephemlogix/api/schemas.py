"""Pydantic schemas for the EphemLogixAI REST API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """Metadata representing an in-memory document."""

    document_id: str
    filename: str
    file_type: str
    page_count: int
    char_count: int
    chunk_count: int
    redactions_count: int


class UploadResponse(BaseModel):
    """Response returned upon in-memory document ingestion."""

    status: str = "success"
    document: DocumentMetadata
    message: str = "Document loaded into volatile memory with zero disk persistence."


class ChatQueryRequest(BaseModel):
    """Request payload for grounded RAG query."""

    query: str = Field(..., min_length=2, description="User question to answer against sources")
    top_k: int = Field(default=4, ge=1, le=10)
    filter_document_ids: list[str] | None = None


class CitationItem(BaseModel):
    """Citation reference returned with a grounded answer."""

    index: int
    chunk_id: str
    document_id: str
    source_name: str
    page_number: int
    snippet: str
    similarity_score: float


class ChatQueryResponse(BaseModel):
    """Response returned from grounded query execution."""

    answer: str
    citations: list[CitationItem]
    confidence_score: float
    model_used: str
    latency_ms: float


class StudioRequest(BaseModel):
    """Request payload for studio synthesis."""

    artifact_type: Literal[
        "brief",
        "detailed_analysis",
        "flashcards",
        "quiz",
        "infographic",
        "podcast",
        "study_guide",
        "faq",
    ] = "detailed_analysis"
    filter_document_ids: list[str] | None = None


class StudioResponse(BaseModel):
    """Response returned from studio synthesis."""

    artifact_type: str
    title: str
    content_markdown: str
    sources_used: list[str]
    structured_data: dict[str, Any] | None = None


class SessionStatsResponse(BaseModel):
    """Metrics and statistics for current in-memory session."""

    active_documents: int
    total_chunks: int
    total_characters: int
    total_redactions: int
    estimated_ram_kb: int
    documents: list[DocumentMetadata]


class PurgeResponse(BaseModel):
    """Confirmation of complete RAM wipe."""

    status: str = "purged"
    message: str = "All in-memory vectors, documents, and caches have been zeroed and flushed."
