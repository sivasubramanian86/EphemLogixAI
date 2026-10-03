"""In-memory document parsers for PDF, Markdown, and Text formats."""

import io
import os
import re
from dataclasses import dataclass, field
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
    """Normalize PDF extracted text: expand ligatures, de-hyphenate, scrub private Unicode, and unwrap lines."""
    text = raw_text
    # Scrub private-use Unicode (e.g. Wingdings bullets \uf0d8, custom font glyphs)
    text = re.sub(r"[\uf000-\uf8ff]", " ", text)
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
class ChapterInfo:
    """Document chapter or section structural metadata."""

    number: int
    title: str
    start_page: int
    end_page: int = 0
    summary: str = ""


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
    chapters: list[ChapterInfo] = field(default_factory=list)
    raw_bytes: bytes = b""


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

            # OCR fallback for scanned image PDFs or multi-language scans
            if len(raw_text) < 40 and hasattr(page, "images") and page.images:
                try:
                    import pytesseract
                    from PIL import Image

                    tess_bin = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
                    if os.path.exists(tess_bin):
                        pytesseract.pytesseract.tesseract_cmd = tess_bin
                    ocr_blocks = []
                    for img_file in page.images:
                        pil_img = Image.open(io.BytesIO(img_file.data))
                        ocr_txt = pytesseract.image_to_string(pil_img)
                        if ocr_txt.strip():
                            ocr_blocks.append(ocr_txt.strip())
                    if ocr_blocks:
                        raw_text = clean_extracted_text("\n".join(ocr_blocks))
                except Exception:
                    pass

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

        chapters = self._extract_chapters_from_pdf(reader, filename, all_chunks)

        return ParsedDocument(
            document_id=doc_id,
            filename=filename,
            file_type="application/pdf",
            page_count=page_count,
            char_count=total_chars,
            chunks=all_chunks,
            redaction_summary=aggregated_redactions,
            chapters=chapters,
            raw_bytes=raw_bytes,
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
        chapters = self._extract_chapters_from_text(raw_text, chunks)

        return ParsedDocument(
            document_id=doc_id,
            filename=filename,
            file_type=file_type,
            page_count=1,
            char_count=total_chars,
            chunks=chunks,
            redaction_summary=aggregated_redactions,
            chapters=chapters,
            raw_bytes=raw_bytes,
        )

    @staticmethod
    def _extract_chapters_from_pdf(
        reader: PdfReader, filename: str, all_chunks: list[DocumentChunk]
    ) -> list[ChapterInfo]:
        """Universal, document-agnostic chapter and section extractor."""
        total_pages = len(reader.pages)
        raw_items: list[tuple[str, int, int]] = []

        # Strategy 1: Check native PDF Bookmarks / Outline (must have >= 3 items)
        try:
            outline = reader.outline
            if outline and len(outline) >= 3:
                for item in outline:
                    title = getattr(item, "title", None)
                    if title and isinstance(title, str) and len(title.strip()) > 2:
                        try:
                            page_num = reader.get_destination_page_number(item) + 1
                            raw_items.append((title.strip(), page_num, page_num))
                        except Exception:
                            pass
                if len(raw_items) < 3:
                    raw_items = []
        except Exception:
            raw_items = []

        # Strategy 2: Scan for Table of Contents page (first 25 pages)
        if not raw_items:
            best_page_items: list[tuple[str, int, int]] = []
            for page_idx in range(min(25, total_pages)):
                raw_page_text = reader.pages[page_idx].extract_text() or ""
                page_text = re.sub(r"[\uf000-\uf8ff]", "", raw_page_text)
                lower_text = page_text.lower()

                if any(
                    k in lower_text
                    for k in [
                        "contents",
                        "table of contents",
                        "index",
                        "findings summary",
                        "study: objective",
                        "chapters",
                    ]
                ):
                    lines = page_text.split("\n")
                    page_items: list[tuple[str, int, int]] = []
                    for line in lines:
                        line_clean = line.strip()
                        if not line_clean or len(line_clean) < 4:
                            continue
                        if any(
                            skip in line_clean.lower()
                            for skip in ["table of contents", "abbreviations", "description", "page"]
                        ):
                            continue

                        # Clean internal spacing in page numbers like "39-4 0" -> "39-40"
                        line_clean = re.sub(r"(\d)\s+(\d)", r"\1\2", line_clean)

                        # Pattern 1: Dot leader (e.g., "Title ..... 1" or "Title .... 4-23")
                        m1 = re.search(
                            r"^(?:[0-9]{1,2}[.:\s]+)?(.+?)\s*(?:\.{2,}|\s{4,})\s*([0-9]{1,4})(?:\s*[-–]\s*([0-9]{1,4}))?$",
                            line_clean,
                        )
                        if m1:
                            title = m1.group(1).strip(" .:-*•\t")
                            sp = int(m1.group(2))
                            ep = int(m1.group(3)) if m1.group(3) else sp
                            if len(title) > 3:
                                page_items.append((title, sp, ep))
                            continue

                        # Pattern 2: Numbered TOC (e.g. "1 Firing Cells 1" or "Chapter 2: Amygdala 25")
                        m2 = re.match(
                            r"^(?:(?:Chapter\s+)?([0-9]{1,2}))[.:\s]+([A-Za-z\s:,&'\-]+?)\s+([0-9]{1,4})$",
                            line_clean,
                        )
                        if m2:
                            title = m2.group(2).strip(" .:-*•\t")
                            sp = int(m2.group(3))
                            if len(title) > 3:
                                page_items.append((title, sp, sp))
                            continue

                    if len(page_items) > len(best_page_items):
                        best_page_items = page_items
                        if len(best_page_items) >= 4:
                            break

            if len(best_page_items) >= 3:
                raw_items = best_page_items

        # Strategy 3: Heading scan across document if no TOC found
        if not raw_items:
            seen_headings = set()
            for p_idx in range(total_pages):
                text = reader.pages[p_idx].extract_text() or ""
                text_clean = re.sub(r"[\uf000-\uf8ff]", "", text)
                for line in text_clean.split("\n")[:4]:
                    line_s = line.strip()
                    m = re.match(
                        r"^(?:Chapter|Section|Part|Theme)\s+([0-9IVXLCDM]+)[:.\s]+([A-Za-z\s:,&'\-]{3,60})$",
                        line_s,
                        re.I,
                    )
                    if m:
                        heading_title = m.group(0).strip()
                        if heading_title.lower() not in seen_headings:
                            seen_headings.add(heading_title.lower())
                            raw_items.append((heading_title, p_idx + 1, p_idx + 1))

        # Strategy 4: Fallback to balanced logical parts if document has no headings
        if not raw_items and total_pages > 4:
            segment_size = max(5, total_pages // 6)
            for seg_idx, sp in enumerate(range(1, total_pages + 1, segment_size), start=1):
                ep = min(sp + segment_size - 1, total_pages)
                raw_items.append((f"Section {seg_idx}", sp, ep))

        # Build final ChapterInfo objects with dynamic summaries from chunks
        chapters: list[ChapterInfo] = []
        for idx, (title, sp, ep) in enumerate(raw_items, 1):
            if ep == sp and idx < len(raw_items):
                ep = max(sp, raw_items[idx][1] - 1)
            elif ep == sp:
                ep = min(sp + 20, total_pages)

            # Summarize actual text chunks in this chapter's page range
            ch_chunks = [c.text for c in all_chunks if sp <= c.page_number <= ep]
            if ch_chunks:
                clean_first = re.sub(r"\s+", " ", ch_chunks[0]).strip()
                sentences = [
                    s.strip()
                    for s in re.split(r"(?<=[.!?])\s+", clean_first)
                    if len(s.strip()) > 30 and not any(k in s.lower() for k in ["copyright", "reserved", "table of contents"])
                ]
                summary = " ".join(sentences[:2]) if sentences else clean_first[:150]
            else:
                summary = f"Covers core methodologies, concepts, and findings related to {title}."

            chapters.append(
                ChapterInfo(
                    number=idx,
                    title=title,
                    start_page=sp,
                    end_page=ep,
                    summary=summary,
                )
            )

        return chapters

    @staticmethod
    def _extract_chapters_from_text(raw_text: str, all_chunks: list[DocumentChunk]) -> list[ChapterInfo]:
        """Extract chapter headings from markdown or plaintext notes."""
        chapters = []
        pattern = re.compile(r"^(?:#+\s*)?(?:Chapter\s+([0-9]{1,2})[:\s]+)(.+?)$", re.MULTILINE | re.I)
        matches = list(pattern.finditer(raw_text))
        for idx, m in enumerate(matches, start=1):
            ch_num = int(m.group(1)) if m.group(1).isdigit() else idx
            ch_title = m.group(2).strip()
            chapters.append(
                ChapterInfo(
                    number=ch_num,
                    title=ch_title,
                    start_page=1,
                    end_page=1,
                    summary=f"Section covers key concepts and methodologies in {ch_title}.",
                )
            )
        return chapters
