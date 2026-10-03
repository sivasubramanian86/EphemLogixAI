"""Pytest fixtures for EphemLogixAI testing."""

import io

import pytest
from pypdf import PageObject, PdfWriter


@pytest.fixture
def sample_text_with_pii() -> str:
    """Sample text containing multiple sensitive PII entities."""
    return (
        "Confidential Project Alpha Report.\n"
        "Lead Researcher: John Doe (email: john.doe@enterprise.corp, phone: +1-555-019-2834).\n"
        "Social Security Number for verification: 000-12-3456.\n"
        "Corporate payment card: 4111111111111111 on gateway server 192.168.1.105.\n"
        "The primary architecture relies on ephemeral memory nodes to achieve high security."
    )


@pytest.fixture
def sample_clean_text() -> str:
    """Sample technical text without PII."""
    return (
        "EphemLogixAI leverages in-memory cosine vector search to operate without disk writes.\n\n"
        "The system achieves sub-400MB RAM footprint on dual-core hardware.\n"
        "Citation verification guarantees every answer points to exact source page numbers.\n"
        "Studio synthesis generates executive briefs, study guides, and audio overview podcast scripts."
    )


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    """Generate in-memory PDF bytes with 2 pages for testing."""
    writer = PdfWriter()
    # Page 1
    p1 = PageObject.create_blank_page(width=300, height=300)
    writer.add_page(p1)
    # Page 2
    p2 = PageObject.create_blank_page(width=300, height=300)
    writer.add_page(p2)

    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _force_airgap_mode_in_tests():
    """Ensure test suite runs 100% offline in airgap mode without external network latency."""
    from ephemlogix.core.config import settings

    orig_mode = settings.AIRGAP_MODE
    settings.AIRGAP_MODE = True
    try:
        yield
    finally:
        settings.AIRGAP_MODE = orig_mode
