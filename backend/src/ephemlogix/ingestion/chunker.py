"""In-memory recursive text chunker with source and page attribution."""

from dataclasses import dataclass
from uuid import uuid4


@dataclass
class DocumentChunk:
    """A granular chunk of document text preserved in RAM."""

    chunk_id: str
    document_id: str
    source_name: str
    page_number: int
    text: str
    token_estimate: int


class RecursiveTextChunker:
    """Splits text into contextually bounded chunks without exceeding token thresholds."""

    def __init__(self, chunk_size: int = 750, chunk_overlap: int = 150):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_page(
        self,
        document_id: str,
        source_name: str,
        page_number: int,
        raw_text: str,
    ) -> list[DocumentChunk]:
        """Split a single page text into rich, coherent paragraphs."""
        text = raw_text.strip()
        if not text:
            return []

        chunks: list[DocumentChunk] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            target_end = min(start + self.chunk_size, text_length)

            if target_end < text_length:
                boundary = self._find_natural_break(text, start, target_end)
                end = boundary if boundary > start else target_end
            else:
                end = target_end

            chunk_content = text[start:end].strip()
            if chunk_content and len(chunk_content) > 30:
                token_estimate = max(1, len(chunk_content) // 4)
                chunk = DocumentChunk(
                    chunk_id=f"chk_{uuid4().hex[:10]}",
                    document_id=document_id,
                    source_name=source_name,
                    page_number=page_number,
                    text=chunk_content,
                    token_estimate=token_estimate,
                )
                chunks.append(chunk)

            if end >= text_length:
                break

            # Guarantee meaningful forward advance to prevent microscopic sliding
            advance = max(self.chunk_size - self.chunk_overlap, (end - start) // 2)
            start += max(1, advance)

        return chunks

    def _find_natural_break(self, text: str, start: int, end: int) -> int:
        """Find the nearest paragraph or sentence boundary in the upper 40% of the window."""
        min_acceptable = start + int((end - start) * 0.55)

        # 1. Try paragraph break (\n\n)
        para = text.rfind("\n\n", min_acceptable, end)
        if para != -1:
            return para + 2

        # 2. Try sentence breaks (. / ! / ?)
        sentence_end = -1
        for punct in [". ", "? ", "! "]:
            idx = text.rfind(punct, min_acceptable, end)
            if idx > sentence_end:
                sentence_end = idx + len(punct)

        if sentence_end != -1:
            return sentence_end

        # 3. Fallback to word boundary
        space = text.rfind(" ", min_acceptable, end)
        if space != -1:
            return space + 1

        return end
