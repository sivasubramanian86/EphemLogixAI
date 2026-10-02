"""Tests for PII Scrubber."""

from ephemlogix.core.pii_scrubber import PiiScrubber


def test_pii_scrubber_empty():
    report = PiiScrubber.scrub("")
    assert report.cleaned_text == ""
    assert report.redactions_count == 0


def test_pii_scrubber_redacts_all_types(sample_text_with_pii: str):
    report = PiiScrubber.scrub(sample_text_with_pii)
    assert report.redactions_count >= 5
    assert "john.doe@enterprise.corp" not in report.cleaned_text
    assert "[REDACTED_EMAIL]" in report.cleaned_text
    assert "000-12-3456" not in report.cleaned_text
    assert "[REDACTED_SSN]" in report.cleaned_text
    assert "4111111111111111" not in report.cleaned_text
    assert "[REDACTED_CREDIT_CARD]" in report.cleaned_text
    assert "192.168.1.105" not in report.cleaned_text
    assert "[REDACTED_IPV4]" in report.cleaned_text
    assert "[REDACTED_PHONE]" in report.cleaned_text


def test_pii_scrubber_preserves_clean_text(sample_clean_text: str):
    report = PiiScrubber.scrub(sample_clean_text)
    assert report.redactions_count == 0
    assert report.cleaned_text == sample_clean_text
