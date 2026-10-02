"""Pre-flight PII scrubber for client-side / in-memory text redaction."""

import re
from dataclasses import dataclass, field


@dataclass
class RedactionReport:
    """Report of redacted sensitive entities."""

    cleaned_text: str
    redactions_count: int
    entity_counts: dict[str, int] = field(default_factory=dict)


class PiiScrubber:
    """Deterministic regex-based PII scrubber for zero-leakage pre-processing."""

    # Patterns optimized for high precision and minimal false positives
    PATTERNS: dict[str, re.Pattern[str]] = {
        "EMAIL": re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b",
            re.IGNORECASE,
        ),
        "IPV4": re.compile(
            r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b",
        ),
        "CREDIT_CARD": re.compile(
            r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12}|(?:2131|1800|35\d{3})\d{11})\b",
        ),
        "SSN": re.compile(
            r"\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b",
        ),
        "API_KEY": re.compile(
            r"\b(?:sk-[a-zA-Z0-9]{20,48}|AIzaSy[a-zA-Z0-9_-]{33}|ghp_[a-zA-Z0-9]{36})\b",
        ),
        "PHONE": re.compile(
            r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}\b",
        ),
    }

    @classmethod
    def scrub(cls, text: str) -> RedactionReport:
        """Sanitize text by replacing sensitive PII with type-specific tokens."""
        if not text:
            return RedactionReport(cleaned_text="", redactions_count=0, entity_counts={})

        scrubbed = text
        entity_counts: dict[str, int] = {}
        total_redactions = 0

        for entity_type, pattern in cls.PATTERNS.items():
            matches = list(pattern.finditer(scrubbed))
            count = len(matches)
            if count > 0:
                entity_counts[entity_type] = count
                total_redactions += count
                replacement = f"[REDACTED_{entity_type}]"
                scrubbed = pattern.sub(replacement, scrubbed)

        return RedactionReport(
            cleaned_text=scrubbed,
            redactions_count=total_redactions,
            entity_counts=entity_counts,
        )
