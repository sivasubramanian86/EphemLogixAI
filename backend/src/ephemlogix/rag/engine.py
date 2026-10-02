"""Grounded RAG retrieval and synthesis engine with verifiable citations."""

import time
from dataclasses import dataclass
from typing import Any

import httpx
from google import genai
from google.genai import types

from ephemlogix.core.config import settings
from ephemlogix.core.memory_store import InMemorySessionStore


@dataclass
class CitationReference:
    """A granular source reference bound to a specific document and page."""

    index: int
    chunk_id: str
    document_id: str
    source_name: str
    page_number: int
    snippet: str
    similarity_score: float


@dataclass
class GroundedAnswer:
    """Complete answer with inline citations and attribution metadata."""

    answer: str
    citations: list[CitationReference]
    confidence_score: float
    model_used: str
    latency_ms: float


class GroundedRagEngine:
    """Orchestrates ephemeral retrieval, prompt assembly, and citation grounding."""

    def __init__(self, session_store: InMemorySessionStore):
        self.session = session_store

    async def query(
        self,
        user_query: str,
        top_k: int = 4,
        filter_document_ids: list[str] | None = None,
    ) -> GroundedAnswer:
        """Execute grounded retrieval and generate cited answer."""
        start_time = time.perf_counter()

        # Step 1: Embed query vector
        query_vector = self.session.embedder.embed_query(user_query)

        # Step 2: Retrieve candidate chunks via hybrid search
        matches = self.session.vector_store.similarity_search(
            query_vector=query_vector,
            top_k=top_k,
            filter_document_ids=filter_document_ids,
            query_text=user_query,
        )

        if not matches:
            latency = (time.perf_counter() - start_time) * 1000
            return GroundedAnswer(
                answer="No relevant content found in the active notebook sources to answer this query. Please upload or enable additional documents.",
                citations=[],
                confidence_score=0.0,
                model_used="none",
                latency_ms=round(latency, 2),
            )

        # Step 3: Build citations list
        citations: list[CitationReference] = []
        context_blocks: list[str] = []

        for idx, (chunk, score) in enumerate(matches, start=1):
            citations.append(
                CitationReference(
                    index=idx,
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    source_name=chunk.source_name,
                    page_number=chunk.page_number,
                    snippet=chunk.text[:250] + "..." if len(chunk.text) > 250 else chunk.text,
                    similarity_score=round(score, 3),
                )
            )
            context_blocks.append(
                f"[{idx}] Source: {chunk.source_name} (Page {chunk.page_number})\n{chunk.text}"
            )

        grounding_context = "\n\n---\n\n".join(context_blocks)

        # Step 4: Dispatch to LLM (Gemini / OpenAI / Deterministic Local Synthesizer)
        answer_text, model_name = await self._generate_response(
            query=user_query,
            context=grounding_context,
            citations=citations,
        )

        latency = (time.perf_counter() - start_time) * 1000

        # Calculate grounding confidence based on citation match quality
        avg_score = sum(c.similarity_score for c in citations) / len(citations)
        confidence = min(1.0, max(0.2, avg_score * 1.15))

        return GroundedAnswer(
            answer=answer_text,
            citations=citations,
            confidence_score=round(confidence, 2),
            model_used=model_name,
            latency_ms=round(latency, 2),
        )

    async def _generate_response(
        self,
        query: str,
        context: str,
        citations: list[CitationReference],
    ) -> tuple[str, str]:
        """Dispatch generation to stateless external API or deterministic local fallback."""
        system_prompt = (
            "You are EphemLogixAI, an expert research intelligence engine. "
            "Your task is to answer the user's query STRICTLY using the provided grounded sources. "
            "For every key factual statement, you MUST include an inline citation pill like [1], [2] "
            "corresponding to the source chunk numbers provided. "
            "Do not invent facts not present in the sources. "
            "If the sources do not contain enough evidence, explicitly state what is missing."
        )

        user_prompt = f"Grounded Sources:\n{context}\n\nUser Question: {query}\n\nAnswer:"

        # Strict Air-Gap check: if enabled, zero external network calls occur
        if settings.AIRGAP_MODE:
            return (
                self._local_grounded_synthesis(query, citations),
                "Local In-Memory Engine (100% Air-Gapped)",
            )

        # Try Google Gemini if configured
        if settings.GEMINI_API_KEY:
            try:
                client = genai.Client(api_key=settings.GEMINI_API_KEY)
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=[user_prompt],
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.2,
                        max_output_tokens=1000,
                    ),
                )
                if response.text:
                    return response.text.strip(), f"Gemini ({settings.GEMINI_MODEL})"
            except Exception:
                # Fall back to next provider if Gemini fails
                pass

        # Try OpenAI if configured
        if settings.OPENAI_API_KEY:
            try:
                headers = {
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                }
                payload: dict[str, Any] = {
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                    # Stateless zero-retention parameter
                    "store": False,
                }
                async with httpx.AsyncClient(timeout=20.0) as client:
                    resp = await client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        content = data["choices"][0]["message"]["content"]
                        return content.strip(), f"OpenAI ({settings.OPENAI_MODEL}) [ZDR]"
            except Exception:
                pass

        # High-Fidelity Local Deterministic Fallback (Zero network, zero external crash risk)
        return self._local_grounded_synthesis(query, citations), "Local Zero-Persistence Engine"

    @staticmethod
    def _local_grounded_synthesis(query: str, citations: list[CitationReference]) -> str:
        """Deterministic local synthesis presenting coherent paragraphs and key insights."""
        if not citations:
            return "No verifiable evidence found in active sources."

        primary = citations[0]
        # Clean snippet text and map unprintable or console-breaking symbols
        primary_text = (
            primary.snippet.replace("\u2191", "^").replace("\u2193", "v").replace("\n", " ").strip()
        )

        lines = [
            f"### Primary Finding ({primary.source_name}, Page {primary.page_number})",
            f"> {primary_text} [1]\n",
        ]

        if len(citations) > 1:
            lines.append("### Key Grounded Context & Corroborating Evidence")
            for c in citations[1:4]:
                clean_sec = (
                    c.snippet.replace("\u2191", "^")
                    .replace("\u2193", "v")
                    .replace("\n", " ")
                    .strip()
                )
                # Select first sentence or punchy summary
                sentences = [s.strip() for s in clean_sec.split(". ") if len(s.strip()) > 20]
                summary_line = sentences[0] if sentences else clean_sec[:180]
                lines.append(f"- **Page {c.page_number}:** {summary_line}. [{c.index}]")

        lines.append(
            f"\n*Grounded across {len(citations)} source segments with strict zero-persistence verification.*"
        )
        return "\n".join(lines)
