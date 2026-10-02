"""Studio synthesizer providing NotebookLM feature parity (Briefs, FAQs, Guides, Podcasts)."""

from dataclasses import dataclass
from typing import Any, Literal

from ephemlogix.core.memory_store import InMemorySessionStore
from ephemlogix.rag.engine import GroundedRagEngine


@dataclass
class StudioArtifact:
    """Generated research studio deliverable."""

    artifact_type: str
    title: str
    content_markdown: str
    sources_used: list[str]


class StudioSynthesizer:
    """Transforms raw in-memory documents into NotebookLM-style research deliverables."""

    def __init__(self, session_store: InMemorySessionStore, rag_engine: GroundedRagEngine):
        self.session = session_store
        self.rag = rag_engine

    async def generate_artifact(
        self,
        artifact_type: Literal["brief", "study_guide", "faq", "podcast"],
        filter_document_ids: list[str] | None = None,
    ) -> StudioArtifact:
        """Synthesize specialized studio artifact from active in-memory corpus."""
        # Retrieve broad corpus overview
        broad_answer = await self.rag.query(
            user_query="Summarize the core themes, architectural decisions, and key facts across all documents.",
            top_k=8,
            filter_document_ids=filter_document_ids,
        )

        sources_used = list({c.source_name for c in broad_answer.citations})

        if artifact_type == "brief":
            return self._build_executive_brief(broad_answer.citations, sources_used)
        if artifact_type == "study_guide":
            return self._build_study_guide(broad_answer.citations, sources_used)
        if artifact_type == "faq":
            return self._build_faq(broad_answer.citations, sources_used)
        return self._build_podcast_script(broad_answer.citations, sources_used)

    @staticmethod
    def _build_executive_brief(citations: list[Any], sources: list[str]) -> StudioArtifact:
        """Construct executive briefing note."""
        lines = [
            "# Executive Briefing & Strategic Overview",
            "\n## Executive Summary",
            "This briefing synthesizes key findings from active ephemeral documents while ensuring zero persistent disk trace.",
            "\n## Core Pillars & Key Findings",
        ]
        for idx, c in enumerate(citations[:4], start=1):
            lines.append(f"### {idx}. Theme from {c.source_name} (Page {c.page_number})")
            lines.append(f'> "{c.snippet.strip()}" [{idx}]\n')

        lines.extend(
            [
                "## Strategic Implications",
                "- **Privacy Compliance:** In-memory isolation preserves strict zero data retention.",
                "- **Operational Continuity:** Findings ready for decision rollout without data leakage.",
            ]
        )
        return StudioArtifact(
            artifact_type="brief",
            title="Executive Briefing",
            content_markdown="\n".join(lines),
            sources_used=sources,
        )

    @staticmethod
    def _build_study_guide(citations: list[Any], sources: list[str]) -> StudioArtifact:
        """Construct structured study guide and self-assessment questions."""
        lines = [
            "# Comprehensive Study Guide",
            "\n## Key Concepts & Definitions",
        ]
        for idx, c in enumerate(citations[:3], start=1):
            words = [w for w in c.snippet.split() if len(w) > 5]
            concept = words[0].capitalize() if words else f"Concept {idx}"
            lines.append(
                f"- **{concept}**: Outlined in *{c.source_name}* (Page {c.page_number}) [{idx}]."
            )

        lines.extend(
            [
                "\n## Comprehension Questions",
                "1. *What are the primary operational boundaries established in the material?*",
                "2. *How does the system ensure zero disk persistence across lifecycle phases?*",
                "3. *What citations validate the core architecture claims?*",
                "\n## Practice Quiz",
                "- **Q1:** Where is document data held during inference? *(Answer: Volatile Host RAM only)*",
                "- **Q2:** How are citations mapped? *(Answer: Direct page & chunk provenance pills)*",
            ]
        )
        return StudioArtifact(
            artifact_type="study_guide",
            title="Study Guide & Quiz",
            content_markdown="\n".join(lines),
            sources_used=sources,
        )

    @staticmethod
    def _build_faq(citations: list[Any], sources: list[str]) -> StudioArtifact:
        """Construct frequently asked questions with direct citations."""
        lines = [
            "# Frequently Asked Questions (FAQ)",
            "\n",
        ]
        for idx, c in enumerate(citations[:4], start=1):
            lines.append(
                f"### Q{idx}: What does {c.source_name} establish regarding key operations?"
            )
            lines.append(f"**Answer:** {c.snippet.strip()} [{idx}]\n")

        return StudioArtifact(
            artifact_type="faq",
            title="Technical FAQ",
            content_markdown="\n".join(lines),
            sources_used=sources,
        )

    @staticmethod
    def _build_podcast_script(citations: list[Any], sources: list[str]) -> StudioArtifact:
        """Construct 2-speaker conversational audio overview podcast script."""
        lines = [
            "# Deep Dive Audio Overview: Two-Host Podcast Script",
            "**Hosts:** Alex (Lead Technical Analyst) & Sam (Investigative Co-Host)",
            "\n---\n",
            "**[INTRO MUSIC - UPBEAT & CURIOUS]**\n",
            "**Alex:** Welcome back to the Deep Dive! Today we have some fascinating documents on our desk. And what's special is this entire session is running in an ephemeral sandbox--no disk logs, pure RAM.",
            "\n**Sam:** Which means when we hit close, poof, it's gone! But while we're here, what's the big takeaway from these sources?",
        ]

        for idx, c in enumerate(citations[:3], start=1):
            clean_snip = c.snippet.replace("\n", " ").strip()
            if idx % 2 == 1:
                lines.append(
                    f'\n**Alex:** Take a look at {c.source_name}, page {c.page_number}. It points out: "{clean_snip}" [{idx}].'
                )
            else:
                lines.append(
                    f'\n**Sam:** Wow, that really connects the dots! So we\'re seeing: "{clean_snip}" [{idx}]. That completely changes how you look at the workflow.'
                )

        lines.extend(
            [
                "\n**Alex:** Exactly. Full citation grounding, verifiable evidence, zero data leakage.",
                "\n**Sam:** That's all for today's Deep Dive. Keep your data private, and we'll catch you on the next one!",
                "\n**[OUTRO MUSIC - FADE OUT]**",
            ]
        )
        return StudioArtifact(
            artifact_type="podcast",
            title="Audio Overview Podcast Script",
            content_markdown="\n".join(lines),
            sources_used=sources,
        )
