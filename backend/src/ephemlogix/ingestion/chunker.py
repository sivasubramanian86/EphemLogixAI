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

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 80):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_page(
        self,
        document_id: str,
        source_name: str,
        page_number: int,
        raw_text: str,
    ) -> list[DocumentChunk]:
        """Split a single page text into overlapping granular chunks."""
        text = raw_text.strip()
        if not text:
            return []

        chunks: list[DocumentChunk] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(start + self.chunk_size, text_length)

            # If not at the end of the text, try to break on a natural sentence or word boundary
            if end < text_length:
                boundary = self._find_natural_break(text, start, end)
                if boundary > start:
                    end = boundary

            chunk_content = text[start:end].strip()
            if chunk_content:
                # Approximate 4 characters per token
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

            # Advance with overlap
            advance = max(1, end - start - self.chunk_overlap)
            start += advance

        return chunks

    @staticmethod
    def _find_natural_break(text: str, start: int, end: int) -> int:
        """Find the nearest paragraph, sentence, or word boundary."""
        # Try paragraph break
        para = text.rfind("\n\n", start, end)
        if para != -1 and para > start + 50:
            return para + 2

        # Try sentence break (. / ! / ?)
        for sep in [". ", "! ", "? ", "\n"]:
            idx = text.rfind(sep, start, end)
            if idx != -1 and idx > start + 50:
                return idx + len(sep)

        # Fallback to word space
        space = text.rfind(" ", start, end)
        if space != -1 and space > start + 30:
            return space + 1

        return end
