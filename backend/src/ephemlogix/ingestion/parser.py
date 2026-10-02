"""In-memory document parsers for PDF, Markdown, and Text formats."""

import io
import re
from dataclasses import dataclass
from uuid import uuid4

from pypdf import PdfReader

from ephemlogix.core.pii_scrubber import PiiScrubber, RedactionReport
from ephemlogix.ingestion.chunker import DocumentChunk, RecursiveTextChunker

LIGATURE_MAP = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "--",
    "\u2191": "^",
    "\u2193": "v",
}


def clean_extracted_text(raw_text: str) -> str:
    """Normalize PDF extracted text: expand ligatures, de-hyphenate, and unwrap lines."""
    text = raw_text
    for lig, rep in LIGATURE_MAP.items():
        text = text.replace(lig, rep)
    # De-hyphenate broken words across linebreaks: e.g. "para-\n graph" -> "paragraph"
    text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", text)
    # Merge single newlines into a space, preserve double newlines
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    # Filter unprintable control characters while preserving standard whitespace
    return "".join(ch for ch in text if ch.isprintable() or ch in "\n\t").strip()


@dataclass
class ParsedDocument:
    """Document parsed in volatile RAM with full chunk provenance."""

    document_id: str
    filename: str
    file_type: str
    page_count: int
    char_count: int
    chunks: list[DocumentChunk]
    redaction_summary: dict[str, int]


class DocumentParser:
    """Zero-disk parser converting in-memory bytes into attributed chunks."""

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 80, scrub_pii: bool = True):
        self.chunker = RecursiveTextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.scrub_pii = scrub_pii

    def parse_bytes(self, raw_bytes: bytes, filename: str) -> ParsedDocument:
        """Parse raw file bytes without saving to disk."""
        doc_id = f"doc_{uuid4().hex[:10]}"
        lower_name = filename.lower()

        if lower_name.endswith(".pdf"):
            return self._parse_pdf(doc_id, filename, raw_bytes)
        return self._parse_plaintext(doc_id, filename, raw_bytes)

    def _parse_pdf(self, doc_id: str, filename: str, raw_bytes: bytes) -> ParsedDocument:
        """Extract text page by page from an in-memory PDF stream."""
        pdf_stream = io.BytesIO(raw_bytes)
        reader = PdfReader(pdf_stream)
        page_count = len(reader.pages)

        all_chunks: list[DocumentChunk] = []
        total_chars = 0
        aggregated_redactions: dict[str, int] = {}

        for page_idx, page in enumerate(reader.pages, start=1):
            raw_text = clean_extracted_text(page.extract_text() or "")
            total_chars += len(raw_text)

            if self.scrub_pii:
                report: RedactionReport = PiiScrubber.scrub(raw_text)
                cleaned_text = report.cleaned_text
                for k, v in report.entity_counts.items():
                    aggregated_redactions[k] = aggregated_redactions.get(k, 0) + v
            else:
                cleaned_text = raw_text

            page_chunks = self.chunker.chunk_page(
                document_id=doc_id,
                source_name=filename,
                page_number=page_idx,
                raw_text=cleaned_text,
            )
            all_chunks.extend(page_chunks)

        return ParsedDocument(
            document_id=doc_id,
            filename=filename,
            file_type="application/pdf",
            page_count=page_count,
            char_count=total_chars,
            chunks=all_chunks,
            redaction_summary=aggregated_redactions,
        )

    def _parse_plaintext(self, doc_id: str, filename: str, raw_bytes: bytes) -> ParsedDocument:
        """Extract and chunk plaintext, markdown, or code file bytes."""
        try:
            raw_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = raw_bytes.decode("latin-1", errors="replace")

        total_chars = len(raw_text)
        aggregated_redactions: dict[str, int] = {}

        if self.scrub_pii:
            report = PiiScrubber.scrub(raw_text)
            cleaned_text = report.cleaned_text
            aggregated_redactions = report.entity_counts
        else:
            cleaned_text = raw_text

        chunks = self.chunker.chunk_page(
            document_id=doc_id,
            source_name=filename,
            page_number=1,
            raw_text=cleaned_text,
        )

        file_type = "text/markdown" if filename.endswith((".md", ".markdown")) else "text/plain"

        return ParsedDocument(
            document_id=doc_id,
            filename=filename,
            file_type=file_type,
            page_count=1,
            char_count=total_chars,
            chunks=chunks,
            redaction_summary=aggregated_redactions,
        )
