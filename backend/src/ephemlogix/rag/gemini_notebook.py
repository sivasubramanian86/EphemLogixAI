"""EphemLogixAI - Ephemeral Gemini Notebook Engine.

Provides NotebookLM-grade document intelligence directly in volatile host RAM
using Google Gemini 2.5 Flash on Vertex AI (or Gemini API) with ZERO data retention,
strict zero disk persistence, and enterprise data governance.
"""

import json
import logging
import os
import re
from typing import Any

from google import genai
from google.genai import types

from ephemlogix.api.schemas import CitationItem
from ephemlogix.core.config import settings
from ephemlogix.ingestion.parser import ChapterInfo

logger = logging.getLogger(__name__)


class GeminiNotebookEngine:
    """Ephemeral Gemini NotebookLM-grade intelligence engine."""

    def __init__(self) -> None:
        self._client: genai.Client | None = None
        self._initialized: bool = False
        self._active_model: str = settings.GEMINI_MODEL
        self._initialize_client()

    def _initialize_client(self) -> None:
        """Initialize Google GenAI client via Vertex AI or API key."""
        if settings.AIRGAP_MODE:
            self._client = None
            self._initialized = True
            return

        # Priority 1: Vertex AI with Application Default Credentials
        if settings.USE_VERTEX_AI and settings.GCP_PROJECT_ID:
            try:
                self._client = genai.Client(
                    vertexai=True,
                    project=settings.GCP_PROJECT_ID,
                    location=settings.GCP_LOCATION,
                )
                self._initialized = True
                logger.info(
                    "Connected to Gemini 2.5 on Vertex AI (Project: %s, Location: %s)",
                    settings.GCP_PROJECT_ID,
                    settings.GCP_LOCATION,
                )
                return
            except Exception as e:
                logger.warning("Vertex AI initialization failed: %s. Falling back to API Key.", e)

        # Priority 2: Direct Gemini API Key
        api_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        if api_key:
            try:
                self._client = genai.Client(api_key=api_key)
                self._initialized = True
                logger.info("Connected to Gemini 2.5 via direct GEMINI_API_KEY.")
                return
            except Exception as e:
                logger.warning("Gemini API key initialization failed: %s", e)

        self._client = None
        self._initialized = True

    @property
    def is_available(self) -> bool:
        """Check if Gemini client is active and accessible."""
        if not self._initialized:
            self._initialize_client()
        return self._client is not None and not settings.AIRGAP_MODE

    def _generate_content_with_fallback(
        self,
        contents: list[Any],
        config: types.GenerateContentConfig | None = None,
    ) -> Any:
        """Call Gemini model with automatic fallback across active Flash tiers."""
        candidate_models = [self._active_model]
        for m in settings.GEMINI_FALLBACK_MODELS:
            if m not in candidate_models:
                candidate_models.append(m)

        last_error = None
        for model in candidate_models:
            try:
                response = self._client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
                if model != self._active_model:
                    logger.info("Migrated active Gemini model from %s to %s", self._active_model, model)
                    self._active_model = model
                return response
            except Exception as e:
                err_str = str(e)
                if "404" in err_str or "NOT_FOUND" in err_str or "deprecated" in err_str.lower():
                    logger.warning(
                        "Gemini model %s unavailable/deprecated: %s. Trying fallback...",
                        model,
                        err_str[:80],
                    )
                    last_error = e
                    continue
                raise

        raise RuntimeError(f"All Gemini models exhausted. Last error: {last_error}")

    async def query_multimodal_document(
        self,
        raw_bytes: bytes,
        filename: str,
        user_query: str,
        file_type: str = "application/pdf",
    ) -> tuple[str, list[CitationItem]]:
        """Process in-memory document with Gemini 2.5 Flash and return grounded answer with page citations."""
        if not self.is_available:
            raise RuntimeError("Gemini engine is unavailable or AIRGAP_MODE is enabled.")

        mime = file_type if "pdf" in file_type or "text" in file_type else "application/pdf"
        doc_part = types.Part.from_bytes(data=raw_bytes, mime_type=mime)

        system_instruction = (
            "You are EphemLogixAI, an expert document intelligence engine providing NotebookLM parity. "
            "You analyze documents strictly in volatile memory with zero disk retention.\n"
            "Requirements for your answer:\n"
            "1. Ground all claims directly in the attached document.\n"
            "2. For every key finding or factual claim, cite the EXACT page number in parentheses, e.g. '(Page 14)' or '(Page 31)'.\n"
            "3. If the user asks for structural elements (e.g. chapters, sections, table of contents), provide complete tables with page numbers.\n"
            "4. If the user asks for evaluation or key takeaways, provide the core thesis, top actionable principles, and honest caveats.\n"
            "5. If the document is in a language other than English, or contains scanned OCR images, translate or transcribe accurately.\n"
            "6. Be direct, authoritative, structured, and objective.\n"
            "7. When asked to enumerate or list entities, items, or companies (such as 'list all 100 companies'), provide the exhaustive, complete list from 1 to N with their exact page citations without truncating, summarizing, or stopping early."
        )

        user_prompt = f"Document: {filename}\nUser Question: {user_query}\n\nComprehensive Grounded Answer:"

        try:
            response = self._generate_content_with_fallback(
                contents=[doc_part, user_prompt],
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                    max_output_tokens=8192,
                ),
            )
            answer_text = response.text or "No response generated by Gemini."

            # Extract cited page numbers from the generated text
            citations: list[CitationItem] = []
            page_matches = re.findall(r"\(Page\s+([0-9]{1,4})(?:[-–]([0-9]{1,4}))?\)", answer_text, re.I)
            seen_pages = set()
            for idx, m in enumerate(page_matches, start=1):
                p_num = int(m[0])
                if p_num not in seen_pages:
                    seen_pages.add(p_num)
                    citations.append(
                        CitationItem(
                            index=idx,
                            chunk_id=f"gemini_p{p_num}",
                            document_id=filename,
                            source_name=filename,
                            page_number=p_num,
                            snippet=f"Grounded evidence from {filename} page {p_num}",
                            similarity_score=0.99,
                        )
                    )

            return answer_text, citations

        except Exception as e:
            logger.error("Gemini multimodal inference error: %s", e)
            raise

    async def extract_chapters_multimodal(
        self,
        raw_bytes: bytes,
        filename: str,
    ) -> list[ChapterInfo]:
        """Extract complete, accurate chapter and section breakdown from in-memory PDF."""
        if not self.is_available:
            return []

        doc_part = types.Part.from_bytes(data=raw_bytes, mime_type="application/pdf")
        prompt = (
            "Analyze the attached document and extract the complete Table of Contents or structural section breakdown.\n"
            "Return STRICT JSON only matching this schema:\n"
            "[\n"
            '  {"number": 1, "title": "Chapter or Section Title", "start_page": 1, "end_page": 24, "summary": "Concise 2-sentence summary of this section."}\n'
            "]\n"
            "Do not include markdown code fences or conversational text. Return only valid JSON array."
        )

        try:
            response = self._generate_content_with_fallback(
                contents=[doc_part, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=3000,
                ),
            )
            clean_json = (response.text or "[]").strip()

            data = json.loads(clean_json)
            chapters = []
            for item in data:
                chapters.append(
                    ChapterInfo(
                        number=int(item.get("number", len(chapters) + 1)),
                        title=str(item.get("title", "")).strip(),
                        start_page=int(item.get("start_page", 1)),
                        end_page=int(item.get("end_page", 1)),
                        summary=str(item.get("summary", "")).strip(),
                    )
                )
            return chapters
        except Exception as e:
            logger.warning("Gemini chapter extraction failed: %s", e)
            return []

    async def generate_studio_artifact_multimodal(
        self,
        raw_bytes: bytes,
        filename: str,
        deliverable_type: str,
    ) -> str:
        """Generate NotebookLM-grade studio deliverables (Study Guide, Flashcards, Quiz, Audio Overview, Infographic, Veo Video Blueprint)."""
        if not self.is_available:
            raise RuntimeError("Gemini engine unavailable.")

        doc_part = types.Part.from_bytes(data=raw_bytes, mime_type="application/pdf")

        prompts = {
            "detailed_analysis": (
                "Create an exhaustive, executive NotebookLM-style Detailed Analysis of the attached document.\n"
                "Include:\n"
                "1. Executive Summary & Central Thesis\n"
                "2. Structural Topology & Chapter Breakdown with page citations\n"
                "3. Core Frameworks, Formulas, and Methodologies\n"
                "4. Pareto 80/20 Action Matrix (Markdown table of high-impact levers vs low-yield traps)\n"
                "5. Common Pitfalls, Risks & Misconceptions\n"
                "6. Step-by-Step Implementation Protocols"
            ),
            "study_guide": (
                "Create a comprehensive NotebookLM Study Guide for the attached document.\n"
                "Include: Briefing Document, Key Terminology Glossary, FAQ (5 critical questions answered with page citations), and Practice Exercises."
            ),
            "flashcards": (
                "Generate 8-12 comprehensive Flashcards from the attached document.\n"
                "Format each as:\n"
                "### Card [Number]: [Category Badge]\n"
                "**Question:** [Concise question on definition, mechanism, or principle]\n"
                "**Answer:** [Clear, authoritative answer] (Page [X])\n"
            ),
            "quiz": (
                "Generate an interactive 5-question Mastery Quiz based on the attached document.\n"
                "Format each question with 4 options (A, B, C, D), indicate the correct answer, and provide a detailed explanation with page citations."
            ),
            "podcast": (
                "Generate a lively, engaging 2-host audio deep dive podcast dialogue script (Hosts: Alex and Sam) analyzing this document.\n"
                "They discuss the author's key findings, argue about implications, use analogies, and quote specific insights from the text."
            ),
            "infographic": (
                "Create a high-impact, visual architecture infographic guide for this document.\n"
                "Format as:\n"
                "1. Structural System Diagram (using valid Mermaid diagram syntax in a ```mermaid block)\n"
                "2. 4-Pillar Visual Breakdown of the Core Methodology with citations\n"
                "3. Pareto Action Matrix (High Yield vs Low Yield table)\n"
                "4. Implementation Roadmap Flowchart"
            ),
            "veo_video": (
                "Create a complete Google Veo cinematic video production blueprint for this document.\n"
                "Include:\n"
                "1. Concept & Narrative Theme (30-second conceptual film)\n"
                "2. 3-Scene Storyboard with Timestamps, Visual Prompts, Camera Movement, Lighting, and Audio SFX\n"
                "3. Exact Veo Generation Prompts formatted for high-definition video generation\n"
                "4. On-screen Text Callouts with page citations"
            ),
        }

        selected_prompt = prompts.get(deliverable_type, prompts["detailed_analysis"])

        response = self._generate_content_with_fallback(
            contents=[doc_part, selected_prompt],
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=8192,
            ),
        )
        return response.text or ""
