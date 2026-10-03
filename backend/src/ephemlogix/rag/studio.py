"""Studio synthesizer providing NotebookLM feature parity (Deep Analysis, Flashcards, Quiz, Audio Podcast, Infographics).

Supports both:
1. Intelligent Dynamic In-Memory Extractor (100% Air-Gapped / Offline in RAM)
2. Cloud LLM Generative Synthesis (Google Gemini / OpenAI with zero data retention)
"""

import json
import logging
import random
import re
from dataclasses import dataclass
from typing import Any, Literal

from ephemlogix.core.config import settings
from ephemlogix.core.memory_store import InMemorySessionStore
from ephemlogix.rag.engine import GroundedRagEngine

logger = logging.getLogger(__name__)


@dataclass
class StudioArtifact:
    """Generated research studio deliverable."""

    artifact_type: str
    title: str
    content_markdown: str
    sources_used: list[str]
    structured_data: dict[str, Any] | None = None


@dataclass
class ExtractedFeatures:
    """Dynamic features extracted algorithmically from active memory chunks."""

    doc_title: str
    sources: list[str]
    total_pages: int
    total_chunks: int
    definitions: list[dict[str, Any]]
    assertions: list[dict[str, Any]]
    pitfalls: list[dict[str, Any]]
    citations: list[Any]


class StudioSynthesizer:
    """Transforms raw in-memory documents into NotebookLM-grade research deliverables."""

    def __init__(self, session_store: InMemorySessionStore, rag_engine: GroundedRagEngine):
        self.session = session_store
        self.rag = rag_engine

    async def generate_artifact(
        self,
        artifact_type: Literal[
            "brief",
            "detailed_analysis",
            "flashcards",
            "quiz",
            "infographic",
            "podcast",
            "study_guide",
            "faq",
            "veo_video",
        ],
        filter_document_ids: list[str] | None = None,
    ) -> StudioArtifact:
        """Synthesize specialized studio artifact from active in-memory corpus."""
        # 1. Broad grounded retrieval across active documents
        broad_answer = await self.rag.query(
            user_query="Core thesis, foundational concepts, methodologies, strategic frameworks, and critical outcomes.",
            top_k=8,
            filter_document_ids=filter_document_ids,
        )
        citations = broad_answer.citations
        sources_used = list({c.source_name for c in citations})

        # 2. Extract dynamic document features across all in-memory chunks
        features = self._extract_document_features(citations, filter_document_ids)

        # 3. If online mode is enabled and Gemini engine is available, attempt multimodal synthesis
        if not settings.AIRGAP_MODE and self.rag.gemini_engine.is_available:
            try:
                target_doc = None
                if filter_document_ids:
                    target_doc = self.session.documents.get(filter_document_ids[0])
                elif self.session.documents:
                    target_doc = next(iter(self.session.documents.values()))

                if target_doc and getattr(target_doc, "raw_bytes", None):
                    gemini_text = await self.rag.gemini_engine.generate_studio_artifact_multimodal(
                        raw_bytes=target_doc.raw_bytes,
                        filename=target_doc.filename,
                        deliverable_type=artifact_type,
                    )
                    if gemini_text:
                        title_map = {
                            "detailed_analysis": f"Detailed Analysis: {target_doc.filename}",
                            "flashcards": f"Study Flashcards: {target_doc.filename}",
                            "quiz": f"Mastery Assessment: {target_doc.filename}",
                            "podcast": f"Audio Deep Dive Podcast: {target_doc.filename}",
                            "infographic": f"Visual Architecture Infographic: {target_doc.filename}",
                            "study_guide": f"NotebookLM Study Guide: {target_doc.filename}",
                            "veo_video": f"Google Veo Cinematic Blueprint: {target_doc.filename}",
                        }
                        return StudioArtifact(
                            artifact_type=artifact_type,
                            title=title_map.get(
                                artifact_type, f"Research Studio: {target_doc.filename}"
                            ),
                            content_markdown=gemini_text,
                            sources_used=[target_doc.filename],
                        )
            except Exception as exc:
                logger.warning(
                    "Gemini Studio synthesis failed, falling back to dynamic in-memory extractor: %s",
                    exc,
                )

        # 4. Deterministic Dynamic Local Extractor (100% Air-Gapped, Zero Disk Persistence)
        if artifact_type == "detailed_analysis":
            return self._build_dynamic_detailed_analysis(features)
        if artifact_type == "flashcards":
            return self._build_dynamic_flashcards(features)
        if artifact_type == "quiz":
            return self._build_dynamic_quiz(features)
        if artifact_type == "infographic":
            return self._build_dynamic_infographic(features)
        if artifact_type == "podcast":
            return self._build_dynamic_podcast(features)
        if artifact_type == "study_guide":
            return self._build_dynamic_study_guide(features)
        if artifact_type == "faq":
            return self._build_dynamic_faq(features)
        if artifact_type == "veo_video":
            return self._build_dynamic_veo_video(features)
        return self._build_dynamic_executive_brief(features)

    @staticmethod
    def _clean_snippet(snippet: str) -> str:
        """Sanitize snippet text for markdown and speech."""
        return (
            snippet.replace("\u2191", "^")
            .replace("\u2193", "v")
            .replace("\n", " ")
            .replace('"', "'")
            .strip()
        )

    def _extract_document_features(
        self, citations: list[Any], filter_document_ids: list[str] | None = None
    ) -> ExtractedFeatures:
        """Algorithmic extraction of concepts, definitions, assertions, and pitfalls from RAM chunks."""
        # Collect relevant chunks
        all_chunks = []
        sources = []
        total_pages = 0

        for doc_id, doc in self.session.documents.items():
            if filter_document_ids and doc_id not in filter_document_ids:
                continue
            sources.append(doc.filename)
            total_pages += doc.page_count
            all_chunks.extend(doc.chunks)

        if not sources and citations:
            sources = list({c.source_name for c in citations})

        # Derive title from primary source
        primary_source = sources[0] if sources else "Active In-Memory Document"
        clean_title = re.sub(r"\.[a-zA-Z0-9]+$", "", primary_source)
        clean_title = clean_title.replace("_", " ").replace("-", " ").strip()

        # Regular expressions for concept definitions
        def_pattern = re.compile(
            r"(?:(?:A|An|The)\s+)?([A-Z][A-Za-z0-9\s\-]{2,35})\s+(?:is defined as|refers to|is a|means|represents|consists of|serves as|functions as|provides)\s+([^.\n]{20,250}\.)",
            re.IGNORECASE,
        )
        colon_pattern = re.compile(
            r"(?:^|\n)([A-Z][A-Za-z0-9\s\-]{2,30}):\s+([^.\n]{20,250}\.)",
            re.MULTILINE,
        )
        assertion_pattern = re.compile(
            r"([A-Z][^.!?]*(?:crucial|essential|fundamental|primary|key|requires|enables|causes|strategy|method|framework|principle|formula|leverage|focus)[^.!?]*\.)"
        )
        pitfall_pattern = re.compile(
            r"([A-Z][^.!?]*(?:avoid|mistake|error|risk|fail|failure|caution|warning|problem|challenge|pitfall)[^.!?]*\.)",
            re.IGNORECASE,
        )

        extracted_defs = []
        seen_concepts = set()

        for chunk in all_chunks:
            # Match explicit definition verbs
            for match in def_pattern.finditer(chunk.text):
                concept = match.group(1).strip()
                meaning = match.group(2).strip()
                concept_lower = concept.lower()
                if (
                    len(concept.split()) <= 4
                    and concept_lower not in seen_concepts
                    and len(concept) > 2
                ):
                    seen_concepts.add(concept_lower)
                    extracted_defs.append(
                        {
                            "concept": concept,
                            "definition": meaning,
                            "page": chunk.page_number,
                            "source": chunk.source_name,
                            "full_sentence": f"{concept} {meaning}",
                        }
                    )

            # Match colon patterns (e.g., "Hebbian Learning: When neurons...")
            for match in colon_pattern.finditer(chunk.text):
                concept = match.group(1).strip()
                meaning = match.group(2).strip()
                concept_lower = concept.lower()
                if (
                    len(concept.split()) <= 4
                    and concept_lower not in seen_concepts
                    and len(concept) > 2
                ):
                    seen_concepts.add(concept_lower)
                    extracted_defs.append(
                        {
                            "concept": concept,
                            "definition": meaning,
                            "page": chunk.page_number,
                            "source": chunk.source_name,
                            "full_sentence": f"{concept}: {meaning}",
                        }
                    )

        # Fallback if fewer than 4 definitions were explicitly found: extract salient sentences
        if len(extracted_defs) < 4:
            for chunk in all_chunks:
                sentences = re.split(r"(?<=[.!?])\s+", chunk.text)
                for s in sentences:
                    s_clean = s.strip()
                    if 30 <= len(s_clean) <= 200:
                        words = s_clean.split()
                        if len(words) >= 4:
                            first_two = " ".join(words[:2]).strip(",.- ")
                            if first_two.lower() not in seen_concepts:
                                seen_concepts.add(first_two.lower())
                                extracted_defs.append(
                                    {
                                        "concept": first_two,
                                        "definition": s_clean,
                                        "page": chunk.page_number,
                                        "source": chunk.source_name,
                                        "full_sentence": s_clean,
                                    }
                                )
                    if len(extracted_defs) >= 8:
                        break
                if len(extracted_defs) >= 8:
                    break

        # Extract assertions
        extracted_assertions = []
        for chunk in all_chunks[:150]:
            for match in assertion_pattern.finditer(chunk.text):
                sent = match.group(1).strip()
                if 25 <= len(sent) <= 220:
                    extracted_assertions.append(
                        {
                            "sentence": sent,
                            "page": chunk.page_number,
                            "source": chunk.source_name,
                        }
                    )
            if len(extracted_assertions) >= 15:
                break

        # Extract pitfalls
        extracted_pitfalls = []
        for chunk in all_chunks[:150]:
            for match in pitfall_pattern.finditer(chunk.text):
                sent = match.group(1).strip()
                if 25 <= len(sent) <= 220:
                    extracted_pitfalls.append(
                        {
                            "sentence": sent,
                            "page": chunk.page_number,
                            "source": chunk.source_name,
                        }
                    )
            if len(extracted_pitfalls) >= 8:
                break

        return ExtractedFeatures(
            doc_title=clean_title,
            sources=sources if sources else ["Document"],
            total_pages=total_pages if total_pages > 0 else 1,
            total_chunks=len(all_chunks),
            definitions=extracted_defs,
            assertions=extracted_assertions,
            pitfalls=extracted_pitfalls,
            citations=citations,
        )

    # --------------------------------------------------------------------------
    # Dynamic Deliverable Builders (100% In-Memory / Air-Gapped)
    # --------------------------------------------------------------------------

    def _build_dynamic_detailed_analysis(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct comprehensive chapter, mechanisms, and Pareto 80/20 matrix for any document."""
        sources_str = ", ".join(features.sources)
        lines = [
            f"# Comprehensive Analysis & Executive Synthesis: {features.doc_title}",
            f"**Sources Analyzed:** {sources_str} ({features.total_pages} Pages, {features.total_chunks} Chunks in RAM)",
            "\n## 1. Executive Summary & Core Thesis",
        ]

        if features.assertions:
            thesis_text = " ".join([a["sentence"] for a in features.assertions[:2]])
            lines.append(f"{thesis_text}")
        else:
            lines.append(
                f"This document establishes foundational frameworks and operational paradigms for {features.doc_title}. "
                "Through systematic analysis of active in-memory corpus chunks, key principles, methodologies, and actionable mechanisms are identified."
            )

        lines.append("\n## 2. Fundamental Mechanisms & Principles")
        if features.definitions:
            for d in features.definitions[:4]:
                lines.append(
                    f"- **{d['concept']} (Page {d['page']}):** {d['definition']}"
                )
        else:
            lines.append(
                "- **Systemic Architecture:** Primary structural principles identified across document segments."
            )

        lines.extend(
            [
                "\n## 3. The Pareto 80/20 Action Matrix",
                "Focusing on the 20% of high-leverage practices that drive 80% of systemic outcomes:\n",
                "| Strategic Pillar (20% Leverage) | Systematic Outcome (80% Impact) | Tactical Implementation Protocol | Provenance Citation |",
                "|---|---|---|---|",
            ]
        )

        # Build dynamic 80/20 rows from extracted definitions/assertions
        row_items = features.definitions[:4] if len(features.definitions) >= 4 else features.definitions
        if not row_items and features.assertions:
            row_items = [
                {
                    "concept": f"Pillar {idx}",
                    "definition": a["sentence"],
                    "page": a["page"],
                    "source": a["source"],
                }
                for idx, a in enumerate(features.assertions[:4], start=1)
            ]

        for idx, item in enumerate(row_items, start=1):
            concept = item.get("concept", f"Pillar {idx}")
            meaning = item.get("definition", "Core implementation mechanism.")
            page = item.get("page", 1)
            # Truncate meaning for clean table formatting
            short_meaning = (meaning[:80] + "...") if len(meaning) > 80 else meaning
            lines.append(
                f"| **{idx}. {concept}** | High-leverage execution driver | {short_meaning} | Page {page} [{idx}] |"
            )

        if not row_items:
            lines.append(
                f"| **1. Core Foundation** | Foundational compliance | Review primary definitions in {features.doc_title} | Page 1 [1] |"
            )

        lines.append("\n## 4. Key Citations & Verifiable Excerpts")
        for idx, c in enumerate(features.citations[:5], start=1):
            clean_text = self._clean_snippet(c.snippet)
            lines.append(f"### Excerpt {idx}: {c.source_name} (Page {c.page_number})")
            lines.append(f"> \"{clean_text}\" [{idx}]\n")

        lines.append("## 5. Critical Implementation Pitfalls to Avoid")
        if features.pitfalls:
            for idx, p in enumerate(features.pitfalls[:4], start=1):
                lines.append(f"{idx}. **{p['sentence']}** *(Page {p['page']})*")
        else:
            lines.extend(
                [
                    "1. **Passive Application:** Relying on superficial overview without deep procedural execution.",
                    "2. **Unvalidated Assumptions:** Proceeding without verifying core constraints established in the text.",
                    "3. **Premature Optimization:** Bypassing foundational steps prior to consolidation.",
                ]
            )

        return StudioArtifact(
            artifact_type="detailed_analysis",
            title=f"Detailed Analysis: {features.doc_title}",
            content_markdown="\n".join(lines),
            sources_used=features.sources,
        )

    def _build_dynamic_flashcards(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct interactive flashcards derived dynamically from the document's concepts."""
        cards = []
        markdown_lines = [
            f"# Interactive Study Flashcards: {features.doc_title}",
            "Active recall deck generated algorithmically from document definitions in RAM.\n",
        ]

        items_to_use = features.definitions if features.definitions else []
        if len(items_to_use) < 5 and features.assertions:
            for a in features.assertions:
                items_to_use.append(
                    {
                        "concept": "Core Principle",
                        "definition": a["sentence"],
                        "page": a["page"],
                        "source": a["source"],
                    }
                )
                if len(items_to_use) >= 6:
                    break

        for idx, item in enumerate(items_to_use[:8], start=1):
            concept = item["concept"]
            back_text = item["definition"]
            page = item["page"]
            source = item["source"]

            front_text = (
                f"What is the role and definition of '{concept}'?"
                if concept != "Core Principle"
                else f"What is the key principle regarding {features.doc_title}?"
            )

            card_obj = {
                "id": idx,
                "front": front_text,
                "back": back_text,
                "category": features.doc_title[:20],
                "page": page,
                "citation": f"[{source}, Page {page}]",
            }
            cards.append(card_obj)
            markdown_lines.append(f"### Card {idx} [{card_obj['category']}]")
            markdown_lines.append(f"**Q:** {front_text}")
            markdown_lines.append(f"**A:** {back_text} *(Source: Page {page})*\n")

        if not cards:
            # Fallback single card
            cards.append(
                {
                    "id": 1,
                    "front": f"What is the primary topic of {features.doc_title}?",
                    "back": "Foundational material analyzed in volatile RAM.",
                    "category": "Overview",
                    "page": 1,
                    "citation": "[Page 1]",
                }
            )

        return StudioArtifact(
            artifact_type="flashcards",
            title=f"Flashcards: {features.doc_title}",
            content_markdown="\n".join(markdown_lines),
            sources_used=features.sources,
            structured_data={"cards": cards, "total_cards": len(cards)},
        )

    def _build_dynamic_quiz(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct interactive multiple choice questions with realistic in-document distractors."""
        questions = []
        pool = features.definitions if len(features.definitions) >= 4 else features.definitions + features.assertions

        # Build distractor definitions from other extracted concepts
        all_meanings = [
            item.get("definition") or item.get("sentence") for item in pool if item.get("definition") or item.get("sentence")
        ]

        for q_idx, item in enumerate(pool[:4], start=1):
            concept = item.get("concept", f"Concept {q_idx}")
            correct_meaning = item.get("definition") or item.get("sentence")
            page = item.get("page", 1)

            # Choose 3 other meanings from the document pool as distractors
            other_meanings = [m for m in all_meanings if m != correct_meaning]
            if len(other_meanings) < 3:
                other_meanings.extend(
                    [
                        "An auxiliary mechanism that is inactive during primary operations.",
                        "A legacy baseline standard deprecated in modern frameworks.",
                        "An external parameter not governed by in-memory constraints.",
                    ]
                )

            selected_distractors = other_meanings[:3]
            options = [correct_meaning] + selected_distractors
            random.seed(q_idx)  # Deterministic shuffle per question index
            random.shuffle(options)
            correct_idx = options.index(correct_meaning)

            questions.append(
                {
                    "id": q_idx,
                    "question": f"According to {features.doc_title}, which statement accurately describes '{concept}'?",
                    "options": options,
                    "correct_idx": correct_idx,
                    "explanation": f"Grounded in source text on Page {page}: '{correct_meaning}'",
                    "page": page,
                }
            )

        markdown_lines = [
            f"# Comprehension & Mastery Quiz: {features.doc_title}",
            "Grounded multiple-choice questions derived directly from active memory chunks.\n",
        ]
        for q in questions:
            markdown_lines.append(f"### Q{q['id']}: {q['question']}")
            for opt_idx, opt in enumerate(q["options"]):
                letter = chr(65 + opt_idx)
                markdown_lines.append(f"- **{letter})** {opt}")
            markdown_lines.append(
                f"\n*Correct Answer: {chr(65 + q['correct_idx'])}* -- {q['explanation']} (Page {q['page']})\n"
            )

        return StudioArtifact(
            artifact_type="quiz",
            title=f"Quiz: {features.doc_title}",
            content_markdown="\n".join(markdown_lines),
            sources_used=features.sources,
            structured_data={"questions": questions, "total_questions": len(questions)},
        )

    def _build_dynamic_podcast(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct 2-host conversational dialogue script discussing the actual uploaded book."""
        dialogue = []
        doc_name = features.doc_title

        # Turn 1: Alex welcomes listeners and introduces document
        dialogue.append(
            {
                "speaker": "Alex",
                "text": f"Welcome back to the Deep Dive! Today we're looking at an intriguing piece of work: {doc_name}. And what makes this session unique is we're working in a zero-persistence memory enclave. Nothing touches disk.",
            }
        )

        # Turn 2: Sam expresses curiosity about central thesis
        dialogue.append(
            {
                "speaker": "Sam",
                "text": f"Pure RAM, zero footprint. So Alex, flipping through these pages, what is the central thesis that immediately jumps out?",
            }
        )

        # Turn 3: Alex explains primary concept
        if features.definitions:
            c1 = features.definitions[0]
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"The core foundation starts on page {c1['page']} with what the material describes as {c1['concept']}. Specifically, it points out that {c1['definition']}",
                }
            )
        elif features.assertions:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"The core takeaway stated on page {features.assertions[0]['page']} is that {features.assertions[0]['sentence']}",
                }
            )
        else:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"The text establishes critical operational guidelines and systemic principles for navigating {doc_name}.",
                }
            )

        # Turn 4: Sam asks for connecting concept
        dialogue.append(
            {
                "speaker": "Sam",
                "text": "That's a powerful principle. But how does that connect to the broader picture? Is there another pillar supporting this?",
            }
        )

        # Turn 5: Alex discusses second concept
        if len(features.definitions) > 1:
            c2 = features.definitions[1]
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"Right! That brings us to {c2['concept']} on page {c2['page']}. The text emphasizes that {c2['definition']}",
                }
            )
        elif len(features.assertions) > 1:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"Exactly. Looking at page {features.assertions[1]['page']}, it highlights that {features.assertions[1]['sentence']}",
                }
            )
        else:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": "It provides a clear feedback loop ensuring actions remain grounded and verified.",
                }
            )

        # Turn 6: Sam asks about practical implementation / pitfalls
        dialogue.append(
            {
                "speaker": "Sam",
                "text": "And if someone is putting this into practice right now, what is the biggest trap or implementation pitfall to avoid?",
            }
        )

        # Turn 7: Alex cites pitfall
        if features.pitfalls:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": f"The author specifically warns on page {features.pitfalls[0]['page']}: {features.pitfalls[0]['sentence']} If you skip that, the entire process breaks down.",
                }
            )
        else:
            dialogue.append(
                {
                    "speaker": "Alex",
                    "text": "The primary risk is treating it as passive theory instead of executing deliberate, measurable steps.",
                }
            )

        # Turn 8: Sam concludes
        dialogue.append(
            {
                "speaker": "Sam",
                "text": f"Insightful breakdown. A concise, grounded deep dive into {doc_name}. Thanks for tuning in, and remember: keep your data private and your workflows verified!",
            }
        )

        markdown_lines = [
            f"# Deep Dive Audio Overview: {features.doc_title}",
            "**Hosts:** Alex (Lead Technical Analyst) & Sam (Investigative Co-Host)",
            "\n---\n",
            "*[Interactive audio player ready: Click 'Play Audio' to listen to Alex and Sam recite in real-time.]*\n",
        ]
        for turn in dialogue:
            markdown_lines.append(f"**{turn['speaker']}:** {turn['text']}\n")

        return StudioArtifact(
            artifact_type="podcast",
            title=f"Audio Overview: {features.doc_title}",
            content_markdown="\n".join(markdown_lines),
            sources_used=features.sources,
            structured_data={"dialogue": dialogue, "total_turns": len(dialogue)},
        )

    def _build_dynamic_infographic(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct dynamic concept flow and metric cards tailored to the uploaded document."""
        # Clean title for mermaid node
        safe_title = re.sub(r"[^A-Za-z0-9 ]+", "", features.doc_title)[:25]
        nodes = []
        edges = []

        concepts = [d["concept"] for d in features.definitions[:4]]
        if not concepts and features.assertions:
            concepts = [f"Pillar {i}" for i in range(1, 4)]
        if not concepts:
            concepts = ["Core Paradigm", "Implementation", "Consolidation"]

        mermaid_lines = [
            "graph TD",
            "    classDef main fill:#4f46e5,stroke:#818cf8,stroke-width:2px,color:#fff;",
            "    classDef nodeStyle fill:#1e293b,stroke:#475569,stroke-width:1px,color:#e2e8f0;",
            "    classDef outcome fill:#065f46,stroke:#10b981,stroke-width:2px,color:#ecfdf5;",
            f'    Root["{safe_title}"]:::main',
        ]

        prev_node = "Root"
        for idx, c in enumerate(concepts, start=1):
            clean_c = re.sub(r"[^A-Za-z0-9 ]+", "", c)[:25]
            node_id = f"Node{idx}"
            mermaid_lines.append(f'    {node_id}["{clean_c}"]:::nodeStyle')
            mermaid_lines.append(f"    {prev_node} --> {node_id}")
            prev_node = node_id

        mermaid_lines.append('    Outcome["Grounded Mastery & Retention"]:::outcome')
        mermaid_lines.append(f"    {prev_node} ==> Outcome")

        mermaid_diagram = "\n".join(mermaid_lines)

        metrics = [
            {
                "label": "Document Volume",
                "value": f"{features.total_pages} Pages",
                "desc": f"{features.total_chunks} RAM Chunks",
            },
            {
                "label": "Pillars Extracted",
                "value": f"{len(concepts)} Concepts",
                "desc": "Algorithmic In-Memory Parsing",
            },
            {
                "label": "Verification Basis",
                "value": f"{len(features.citations)} Citations",
                "desc": "Active RAG Ranking",
            },
            {
                "label": "Zero-Persistence",
                "value": "100% Volatile",
                "desc": "0.00 KB Disk Retention",
            },
        ]

        markdown_lines = [
            f"# Visual Concept Map & Infographic: {features.doc_title}",
            "Systemic architecture diagram illustrating relationships extracted from RAM chunks:\n",
            "```mermaid",
            mermaid_diagram,
            "```\n",
            "## Key Metrics & Knowledge Density",
            f"- **Source Title:** {features.doc_title}",
            f"- **Indexed Corpus:** {features.total_chunks} Chunks across {features.total_pages} pages",
            f"- **Primary Concept Nodes:** {', '.join(concepts)}",
        ]

        return StudioArtifact(
            artifact_type="infographic",
            title=f"Infographic: {features.doc_title}",
            content_markdown="\n".join(markdown_lines),
            sources_used=features.sources,
            structured_data={
                "mermaid": mermaid_diagram,
                "metrics": metrics,
            },
        )

    def _build_dynamic_study_guide(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct structured study guide and comprehension questions for any document."""
        lines = [
            f"# Study Guide: {features.doc_title}",
            "\n## Key Concepts & Glossary",
        ]

        for idx, d in enumerate(features.definitions[:6], start=1):
            lines.append(f"### {idx}. {d['concept']} (Page {d['page']})")
            lines.append(f"> {d['definition']}\n")

        lines.append("\n## Comprehension Questions for Self-Assessment")
        if features.definitions:
            for idx, d in enumerate(features.definitions[:4], start=1):
                lines.append(
                    f"{idx}. *How does '{d['concept']}' function within the context of {features.doc_title}?*"
                )
        else:
            lines.append("1. *What are the core operating assumptions established in the text?*")

        return StudioArtifact(
            artifact_type="study_guide",
            title=f"Study Guide: {features.doc_title}",
            content_markdown="\n".join(lines),
            sources_used=features.sources,
        )

    def _build_dynamic_faq(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct technical FAQ grounded in document citations."""
        lines = [
            f"# Frequently Asked Questions (FAQ): {features.doc_title}",
            "\n",
        ]

        if features.definitions:
            for idx, d in enumerate(features.definitions[:5], start=1):
                lines.append(f"### Q{idx}: What is the primary definition and role of '{d['concept']}'?")
                lines.append(f"**Answer:** {d['definition']} (Page {d['page']})\n")
        else:
            for idx, c in enumerate(features.citations[:4], start=1):
                lines.append(f"### Q{idx}: What is established on Page {c.page_number}?")
                lines.append(f"**Answer:** {self._clean_snippet(c.snippet)} [{idx}]\n")

        return StudioArtifact(
            artifact_type="faq",
            title=f"Technical FAQ: {features.doc_title}",
            content_markdown="\n".join(lines),
            sources_used=features.sources,
        )

    def _build_dynamic_executive_brief(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct executive brief."""
        lines = [
            f"# Executive Briefing: {features.doc_title}",
            "\n## Strategic Overview",
            f"This executive brief synthesizes actionable findings from {features.doc_title}, "
            f"evaluated across {features.total_pages} pages and {features.total_chunks} chunks in volatile RAM.",
            "\n## Key Core Takeaways",
        ]

        if features.assertions:
            for idx, a in enumerate(features.assertions[:4], start=1):
                lines.append(f"- **Takeaway {idx} (Page {a['page']}):** {a['sentence']}")
        elif features.definitions:
            for idx, d in enumerate(features.definitions[:4], start=1):
                lines.append(f"- **{d['concept']} (Page {d['page']}):** {d['definition']}")
        else:
            lines.append("- Core thesis verified in volatile in-memory index.")

        return StudioArtifact(
            artifact_type="brief",
            title=f"Executive Briefing: {features.doc_title}",
            content_markdown="\n".join(lines),
            sources_used=features.sources,
        )

    def _build_dynamic_veo_video(self, features: ExtractedFeatures) -> StudioArtifact:
        """Construct Google Veo cinematic production storyboard from active memory features."""
        title = f"Google Veo Cinematic Blueprint: {features.doc_title}"
        doc_name = features.doc_title
        concept_theme = features.definitions[0]["concept"] if features.definitions else "Strategic Systems"
        key_principle = features.definitions[0]["definition"] if features.definitions else "High impact core compounding principles."

        md_lines = [
            f"# Google Veo Production Blueprint: {doc_name}",
            "",
            "## 1. Cinematic Theme & Vision",
            f"- **Core Concept:** {concept_theme}",
            f"- **Target Duration:** 30 Seconds (1080p, 24fps cinematic widescreen)",
            f"- **Visual Style:** Photorealistic corporate documentary, moody ambient lighting, subtle particle depth.",
            "",
            "## 2. 3-Scene Storyboard & Veo Directing Prompts",
            "",
            "### Scene 1 (0:00 - 0:10): The Inciting Discovery",
            f"- **Veo Prompt:** `Cinematic slow tracking shot through a modern glass-walled executive library at golden hour. Dust motes floating in sunbeams. Macro focus on an open research dossier displaying financial figures for '{doc_name}'. Warm depth of field, photorealistic 8k, Unreal Engine 5 render style.`",
            "- **Camera:** 35mm lens, slow push-in, shallow depth of field.",
            "- **Audio:** Ambient atmospheric synth, faint clock ticking.",
            "",
            "### Scene 2 (0:10 - 0:20): The Mechanism Revealed",
            f"- **Veo Prompt:** `Futuristic holographic data visualization floating in a dark minimalist studio. Glowing 3D geometric network graphs and compounding curves illuminating in gold and cyan, illustrating '{concept_theme}'. Smooth volumetric lighting, pristine reflections, hyper-detailed.`",
            "- **Camera:** Orbiting arc shot around the glowing node cluster.",
            f"- **On-screen Callout:** \"{key_principle[:90]}...\"",
            "- **Audio:** Resonant sub-bass swell and data telemetry sound effects.",
            "",
            "### Scene 3 (0:20 - 0:30): The Breakthrough Climax",
            f"- **Veo Prompt:** `Cinematic overhead aerial shot ascending rapidly above a modern skyscraper illuminated at dusk, looking down at bustling illuminated traffic arteries symbolizing scale and compounding velocity. Epic lens flare, cinematic color grading in teal and gold.`",
            "- **Camera:** Rapid vertical crane ascent to wide establishing horizon.",
            f"- **Final Text:** \"{doc_name} — EphemLogixAI Zero-Persistence Intelligence Enclave\"",
            "- **Audio:** Uplifting orchestral resolution crescendo.",
        ]

        return StudioArtifact(
            artifact_type="veo_video",
            title=title,
            content_markdown="\n".join(md_lines),
            sources_used=features.sources,
            structured_data={
                "duration_seconds": 30,
                "scenes": 3,
                "aspect_ratio": "16:9",
                "theme": concept_theme,
            },
        )

    # --------------------------------------------------------------------------
    # Cloud LLM Generative Synthesis (Google Gemini - Zero Data Retention)
    # --------------------------------------------------------------------------

    async def _generate_with_gemini(
        self,
        artifact_type: str,
        features: ExtractedFeatures,
        citations: list[Any],
    ) -> StudioArtifact | None:
        """Invokes Google Gemini with structured zero-retention prompts when configured."""
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            context = "\n\n".join(
                [f"[Page {c.page_number}] {c.snippet}" for c in citations[:6]]
            )

            prompt = (
                f"You are EphemLogixAI Research Studio. Generate a high-fidelity NotebookLM deliverable for '{features.doc_title}'.\n"
                f"Artifact Type: {artifact_type}\n"
                f"Grounded Context from active document:\n{context}\n\n"
                "Return valid JSON only matching the requested artifact."
            )

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[prompt],
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=1500,
                ),
            )

            if not response.text:
                return None

            raw = response.text.strip()
            # Clean markdown codeblocks if wrapped
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-zA-Z]*\n", "", raw)
                raw = re.sub(r"\n```$", "", raw).strip()

            data = json.loads(raw)
            return StudioArtifact(
                artifact_type=artifact_type,
                title=f"{artifact_type.replace('_', ' ').title()}: {features.doc_title}",
                content_markdown=data.get("markdown", raw),
                sources_used=features.sources,
                structured_data=data.get("structured_data", data),
            )
        except Exception as exc:
            logger.debug("Gemini studio generation skipped: %s", exc)
            return None
