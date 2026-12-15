"""Comprehensive tests for DocumentParser, text cleaning, OCR fallback, and chapter extraction."""

import io
from types import SimpleNamespace

import pytest
from PIL import Image
from pypdf import PdfWriter

from ephemlogix.ingestion.chunker import DocumentChunk
from ephemlogix.ingestion.parser import DocumentParser, clean_extracted_text


def test_clean_extracted_text_ligatures_and_dehyphenation():
    raw = "\ufb01nance para-\n graph \uf0d8 \u201cquote\u201d \u2014 dash \x00"
    cleaned = clean_extracted_text(raw)
    assert "finance" in cleaned
    assert "paragraph" in cleaned
    assert '"quote"' in cleaned
    assert "-- dash" in cleaned
    assert "\x00" not in cleaned


def test_parse_plaintext_latin1_no_scrub_and_chapters():
    parser = DocumentParser(chunk_size=300, chunk_overlap=30, scrub_pii=False)
    raw = (
        "# Chapter 1: Foundations\n"
        "EphemLogixAI processes data strictly in RAM with caf\xe9 latin-1 bytes.\n"
        "Chapter 2: Execution\n"
        "Detailed operational protocol for user@example.com without scrubbing."
    ).encode("latin-1")

    doc = parser.parse_bytes(raw, "notes.txt")
    assert doc.file_type == "text/plain"
    assert doc.redaction_summary == {}
    assert "user@example.com" in doc.chunks[0].text
    assert len(doc.chapters) == 2
    assert doc.chapters[0].title == "Foundations"
    assert doc.chapters[1].number == 2


def test_parse_pdf_with_bookmarks_and_pii(monkeypatch: pytest.MonkeyPatch):
    writer = PdfWriter()
    for _ in range(4):
        writer.add_blank_page(width=300, height=300)
    writer.add_outline_item("Introduction", 0)
    writer.add_outline_item("Core Architecture", 1)
    writer.add_outline_item("Evaluation", 2)

    buf = io.BytesIO()
    writer.write(buf)
    pdf_bytes = buf.getvalue()

    parser = DocumentParser(chunk_size=300, chunk_overlap=30, scrub_pii=True)
    doc = parser.parse_bytes(pdf_bytes, "bookmarks.pdf")
    assert doc.file_type == "application/pdf"
    assert doc.page_count == 4
    assert len(doc.chapters) == 3
    assert doc.chapters[0].title == "Introduction"


def test_parse_pdf_ocr_fallback_and_no_scrub(monkeypatch: pytest.MonkeyPatch):
    img_buf = io.BytesIO()
    Image.new("RGB", (20, 20), color="white").save(img_buf, format="PNG")
    img_bytes = img_buf.getvalue()

    fake_pages = [
        SimpleNamespace(
            extract_text=lambda: "tiny",
            images=[SimpleNamespace(data=img_bytes)],
        ),
        SimpleNamespace(
            extract_text=lambda: "tiny",
            images=[SimpleNamespace(data=b"not_an_image")],
        ),
    ]

    class FakeReader:
        def __init__(self, _stream):
            self.pages = fake_pages
            self.outline = []

    import pytesseract

    monkeypatch.setattr("ephemlogix.ingestion.parser.PdfReader", FakeReader)
    monkeypatch.setattr(pytesseract, "image_to_string", lambda _img: "Contact admin@corp.org for OCR details.")
    monkeypatch.setattr("os.path.exists", lambda p: p.endswith("tesseract.exe"))

    parser_scrub = DocumentParser(chunk_size=300, chunk_overlap=30, scrub_pii=True)
    doc_scrub = parser_scrub.parse_bytes(b"%PDF-fake", "scan.pdf")
    assert doc_scrub.redaction_summary.get("EMAIL", 0) >= 1

    parser_raw = DocumentParser(chunk_size=300, chunk_overlap=30, scrub_pii=False)
    doc_raw = parser_raw.parse_bytes(b"%PDF-fake", "scan_raw.pdf")
    assert doc_raw.redaction_summary == {}


def test_extract_chapters_strategies_toc_headings_and_fallback():
    # Strategy 1: outline raises and <3 valid items fallback
    class OutlinePartialReader:
        pages = [SimpleNamespace(extract_text=lambda: "Page body")] * 2
        outline = [
            SimpleNamespace(title="Only One"),
            SimpleNamespace(title="Two"),
            SimpleNamespace(title="Three"),
        ]

        def get_destination_page_number(self, _item):
            raise RuntimeError("bad dest")

    assert DocumentParser._extract_chapters_from_pdf(OutlinePartialReader(), "a.pdf", []) == []

    class OutlineErrorReader:
        pages = [SimpleNamespace(extract_text=lambda: "Page body")] * 2

        @property
        def outline(self):
            raise RuntimeError("corrupt outline")

    assert DocumentParser._extract_chapters_from_pdf(OutlineErrorReader(), "a.pdf", []) == []

    # Strategy 2: TOC scanning (dot leaders, numbered TOC, skip lines, early break >= 4)
    toc_text = (
        "Table of Contents\n"
        "Description\n"
        "x\n"
        "1. Executive Overview ..... 1\n"
        "2. Memory Enclave .... 3-4\n"
        "Chapter 3: Vector Search 5\n"
        "Chapter 4: Grounded Synthesis 6\n"
    )
    toc_pages = [
        SimpleNamespace(extract_text=lambda: toc_text),
        SimpleNamespace(extract_text=lambda: "Filler page"),
        SimpleNamespace(extract_text=lambda: "Memory enclave details. Copyright reserved."),
        SimpleNamespace(extract_text=lambda: "More memory enclave text."),
        SimpleNamespace(extract_text=lambda: "Vector search section."),
        SimpleNamespace(extract_text=lambda: "Synthesis section."),
    ]
    toc_reader = SimpleNamespace(pages=toc_pages, outline=[])
    chunks = [
        DocumentChunk(
            chunk_id="c1",
            document_id="d1",
            source_name="book.pdf",
            page_number=1,
            text="This chapter explains executive overview methodology in full detail for practitioners.",
            token_estimate=15,
        )
    ]
    toc_chapters = DocumentParser._extract_chapters_from_pdf(toc_reader, "book.pdf", chunks)
    assert len(toc_chapters) == 4
    assert toc_chapters[0].title == "Executive Overview"
    assert toc_chapters[0].end_page == 2
    assert "executive overview methodology" in toc_chapters[0].summary
    assert "Covers core methodologies" in toc_chapters[3].summary

    # Strategy 3: Heading scan across document
    heading_pages = [
        SimpleNamespace(extract_text=lambda: "Chapter 1: Awakening\nBody text here."),
        SimpleNamespace(extract_text=lambda: "Chapter 1: Awakening\nDuplicate heading."),
        SimpleNamespace(extract_text=lambda: "Chapter 2: Consolidation\nMore body text."),
    ]
    heading_reader = SimpleNamespace(pages=heading_pages, outline=[])
    h_chapters = DocumentParser._extract_chapters_from_pdf(heading_reader, "h.pdf", [])
    assert len(h_chapters) == 2
    assert h_chapters[0].title == "Chapter 1: Awakening"

    # Strategy 4: Balanced fallback for > 4 pages with no headings
    plain_pages = [SimpleNamespace(extract_text=lambda: "Plain content without headings.")] * 6
    plain_reader = SimpleNamespace(pages=plain_pages, outline=[])
    f_chapters = DocumentParser._extract_chapters_from_pdf(plain_reader, "plain.pdf", [])
    assert len(f_chapters) >= 1
    assert f_chapters[0].title == "Section 1"
