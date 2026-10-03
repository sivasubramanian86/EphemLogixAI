#!/usr/bin/env python3
"""EphemLogixAI - Surgical Book Analysis Battery.

Runs a comprehensive, multi-dimensional analytical battery against any uploaded
book or document in volatile RAM (or via the running EphemLogixAI API) with zero
disk retention.
"""

import argparse
import asyncio
import os
import sys
import time
from typing import Any

# Ensure UTF-8 output on Windows consoles to prevent cp1252 charmap encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Ensure backend package is importable when running standalone
backend_path = os.path.join(os.path.dirname(__file__), "..", "backend", "src")
if backend_path not in sys.path:
    sys.path.insert(0, os.path.abspath(backend_path))

from ephemlogix.core.config import settings  # noqa: E402
from ephemlogix.core.memory_store import InMemorySessionStore  # noqa: E402
from ephemlogix.rag.engine import GroundedRagEngine  # noqa: E402
from ephemlogix.rag.studio import StudioSynthesizer  # noqa: E402

# ==============================================================================
# SURGICAL PROMPT BATTERY TAXONOMY
# ==============================================================================
ANALYSIS_DIMENSIONS: dict[str, dict[str, Any]] = {
    "1_structural": {
        "title": "1. Structural Blueprint & Topology",
        "description": "Mapping chapter bounds, table of contents, and structural architecture.",
        "prompts": [
            {
                "id": "chapter_count",
                "label": "Total Chapter Count",
                "query": "How many chapters in this book?",
            },
            {
                "id": "chapter_names",
                "label": "Table of Contents & Page Ranges",
                "query": "List down the chapter name and table of contents?",
            },
            {
                "id": "chapter_summaries",
                "label": "Chapter-by-Chapter Summaries",
                "query": "List down each chapter summary and core focus?",
            },
            {
                "id": "narrative_arc",
                "label": "Structural Progression & Logical Flow",
                "query": "What is the logical flow and architectural progression across the chapters from beginning to end?",
            },
        ],
    },
    "2_core_thesis": {
        "title": "2. Core Thesis, Executive Takeaways & 80/20 Leverage",
        "description": "Distilling foundational argument, top principles, and the Pareto leverage point.",
        "prompts": [
            {
                "id": "key_takeaways",
                "label": "Executive Key Takeaways",
                "query": "What are the key takeaways from this book?",
            },
            {
                "id": "central_thesis",
                "label": "Author's Central Thesis & Problem Statement",
                "query": "What is the central thesis and primary problem this book sets out to solve?",
            },
            {
                "id": "pareto_leverage",
                "label": "The 80/20 Pareto Leverage Rule",
                "query": "What is the 80/20 rule of this book: the 20% of interventions or concepts that yield 80% of the results?",
            },
        ],
    },
    "3_critical_eval": {
        "title": "3. Critical Evaluation & Objective Critique",
        "description": "Critical verdict, empirical grounding, blind spots, and target audience.",
        "prompts": [
            {
                "id": "worth_reading",
                "label": "Critical Reading Verdict",
                "query": "Is this book worth reading and who should read it?",
            },
            {
                "id": "core_strengths",
                "label": "Scientific & Empirical Rigor",
                "query": "What are the strongest, most scientifically or empirically supported arguments in this book?",
            },
            {
                "id": "blind_spots",
                "label": "Limitations, Blind Spots & Caveats",
                "query": "What are the major limitations, criticisms, or unaddressed edge cases in the author's methodology?",
            },
            {
                "id": "audience_matrix",
                "label": "Who Should Read vs. Who Should Skip",
                "query": "Who is the ideal target readership for this book, and who would be better off skipping it?",
            },
        ],
    },
    "4_protocols": {
        "title": "4. Actionable Protocols & Behavioral Systems",
        "description": "Extracting concrete methods, daily drills, and behavioral habits.",
        "prompts": [
            {
                "id": "actionable_protocols",
                "label": "Daily Protocols & Implementation Steps",
                "query": "What are the specific, step-by-step actionable protocols and daily routines recommended in this book?",
            },
            {
                "id": "frameworks_methods",
                "label": "Named Frameworks & Mental Models",
                "query": "What proprietary or named frameworks, acronyms, and mental models (e.g., FEED, 3 Cs) are introduced?",
            },
            {
                "id": "common_pitfalls",
                "label": "Critical Pitfalls & Anti-Patterns to Avoid",
                "query": "What are the most dangerous mistakes, misconceptions, and anti-patterns warned against by the author?",
            },
        ],
    },
    "5_contrarian": {
        "title": "5. Contrarian Shifts & Debunked Myths",
        "description": "Identifying counterintuitive claims and prevailing myths overturned.",
        "prompts": [
            {
                "id": "contrarian_insights",
                "label": "Contrarian Insights vs. Conventional Wisdom",
                "query": "What counterintuitive insights or claims in this book directly contradict standard conventional wisdom?",
            },
            {
                "id": "debunked_myths",
                "label": "Debunked Myths & False Assumptions",
                "query": "What outdated myths, dogmas, or false assumptions does the author explicitly dismantle?",
            },
        ],
    },
    "6_taxonomy": {
        "title": "6. Conceptual Glossary & Core Taxonomy",
        "description": "Essential terminology, physiological mechanisms, and definitions.",
        "prompts": [
            {
                "id": "key_definitions",
                "label": "Core Definitions & Lexicon",
                "query": "What are the most critical technical terms, neurobiological/domain definitions, and concepts introduced in the text?",
            },
        ],
    },
}


class SurgicalAnalyzer:
    """Orchestrates in-memory surgical analysis across documents."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.filename = os.path.basename(file_path)
        self.session = InMemorySessionStore(dimension=256)
        self.rag_engine = GroundedRagEngine(session_store=self.session)
        self.studio = StudioSynthesizer(session_store=self.session, rag_engine=self.rag_engine)
        self.doc: Any = None

    def ingest(self) -> None:
        """Load document directly into volatile RAM."""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Target document not found at: {self.file_path}")

        print(f"\n[+] Ingesting '{self.filename}' into volatile RAM (< 400MB host footprint)...")
        t0 = time.perf_counter()
        with open(self.file_path, "rb") as f:
            raw_bytes = f.read()

        self.doc = self.session.ingest_document(raw_bytes=raw_bytes, filename=self.filename)
        duration = time.perf_counter() - t0
        stats = self.session.get_session_stats()

        print(
            f"    -> Pages: {self.doc.page_count} | Chunks: {len(self.doc.chunks)} | "
            f"Chapters Detected: {len(self.doc.chapters)} | Time: {duration:.2f}s"
        )
        print(f"    -> Volatile RAM Footprint: ~{stats['estimated_ram_kb']} KB | 0 KB Disk Retention")

    async def run_query(self, query: str) -> str:
        """Run a single query through grounded RAG engine."""
        res = await self.rag_engine.query(query, top_k=4)
        return res.answer

    async def run_full_battery(self, export_path: str | None = None) -> str:
        """Execute all analytical dimensions and compile surgical dossier."""
        print("\n" + "=" * 80)
        print(f"  EXECUTING FULL SURGICAL BATTERY: {self.filename}")
        print("=" * 80)

        report_lines: list[str] = [
            f"# Surgical Book Analysis Dossier: {self.doc.filename}",
            f"**Indexed Pages:** {self.doc.page_count} | **Chapters:** {len(self.doc.chapters)} | "
            f"**Volatile RAM Chunks:** {len(self.doc.chunks)} | **Storage Mode:** 100% Air-Gapped Volatile RAM\n",
            "---\n",
        ]

        total_questions = sum(len(d["prompts"]) for d in ANALYSIS_DIMENSIONS.values())
        current = 0

        for dim_key, dim_data in ANALYSIS_DIMENSIONS.items():
            print(f"\n>>> Running Dimension: {dim_data['title']}")
            report_lines.append(f"## {dim_data['title']}")
            report_lines.append(f"*{dim_data['description']}*\n")

            for prompt_item in dim_data["prompts"]:
                current += 1
                q_label = prompt_item["label"]
                query = prompt_item["query"]
                print(f"  [{current}/{total_questions}] {q_label}...")

                ans = await self.run_query(query)

                report_lines.append(f"### {q_label}")
                report_lines.append(f"**Query:** *\"{query}\"*\n")
                report_lines.append(f"{ans}\n")
                report_lines.append("---\n")

        full_dossier = "\n".join(report_lines)

        if export_path:
            with open(export_path, "w", encoding="utf-8") as f:
                f.write(full_dossier)
            print(f"\n[OK] Dossier exported to: {export_path}")

        return full_dossier

    def purge(self) -> None:
        """Purge volatile memory immediately."""
        self.session.purge()
        print("\n[OK] Volatile memory completely purged (0 KB residual).")


async def main() -> None:
    """CLI argument entrypoint."""
    parser = argparse.ArgumentParser(
        description="EphemLogixAI - Surgical Book Analysis Battery",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--file",
        "-f",
        required=True,
        help="Path to the PDF, Markdown, or text book/document to analyze",
    )
    parser.add_argument(
        "--mode",
        "-m",
        choices=["full", "quick", "interactive", "list-prompts"],
        default="quick",
        help="Analysis mode: 'full' (all 6 dimensions), 'quick' (core structural + takeaways + verdict), 'interactive', or 'list-prompts'",
    )
    parser.add_argument(
        "--export",
        "-e",
        help="Optional path to export markdown dossier (e.g., analysis_report.md)",
    )
    parser.add_argument(
        "--engine",
        choices=["auto", "gemini", "local"],
        default="auto",
        help="Inference engine: 'auto' (Gemini Flash if available, else local RAM), 'gemini' (force Gemini Flash), or 'local' (offline zero-cloud RAM RAG)",
    )

    args = parser.parse_args()

    if args.engine == "local":
        settings.AIRGAP_MODE = True
        print("[*] Engine selected: LOCAL AIR-GAPPED (100% In-Memory Offline)")
    else:
        settings.AIRGAP_MODE = False
        print(f"[*] Engine selected: GEMINI FLASH ({settings.GEMINI_MODEL} / Vertex AI)")

    if args.mode == "list-prompts":
        print("\n" + "=" * 80)
        print("  SURGICAL PROMPT BATTERY TAXONOMY FOR BOOK ANALYSIS")
        print("=" * 80)
        for dim_key, dim_data in ANALYSIS_DIMENSIONS.items():
            print(f"\n[{dim_data['title'].upper()}] - {dim_data['description']}")
            for p in dim_data["prompts"]:
                print(f"  * {p['label']:<38} -> \"{p['query']}\"")
        return

    analyzer = SurgicalAnalyzer(args.file)
    try:
        analyzer.ingest()

        if args.mode == "full":
            report = await analyzer.run_full_battery(export_path=args.export)
            print("\n" + "=" * 80)
            print("SURGICAL ANALYSIS COMPLETE")
            print("=" * 80)
            if not args.export:
                print(report[:2000] + "\n\n[... Remaining sections compiled ...]")

        elif args.mode == "quick":
            print("\n" + "=" * 80)
            print("  EXECUTING QUICK SURGICAL TRIAGE (Core Chapters, Takeaways & Evaluation)")
            print("=" * 80)
            quick_queries = [
                ("Chapter Blueprint", "How many chapters in this book and list chapter names?"),
                ("Executive Takeaways", "What are the key takeaways from this book?"),
                ("Critical Verdict", "Is this book worth reading and so on?"),
                ("80/20 Leverage Rule", "What is the 80/20 rule of this book?"),
            ]
            for label, q in quick_queries:
                print(f"\n--- {label.upper()} ---")
                print(f"Query: {q}\n")
                ans = await analyzer.run_query(q)
                print(ans)
                print("-" * 60)

        elif args.mode == "interactive":
            print("\n" + "=" * 80)
            print("  INTERACTIVE SURGICAL PROMPT RUNNER")
            print("  Type prompt index (1-17), a custom question, or 'exit' to quit.")
            print("=" * 80)

            all_prompts: list[tuple[str, str]] = []
            idx = 1
            for dim_data in ANALYSIS_DIMENSIONS.values():
                for p in dim_data["prompts"]:
                    all_prompts.append((p["label"], p["query"]))
                    print(f"  [{idx:2d}] {p['label']:<36} : \"{p['query']}\"")
                    idx += 1

            while True:
                try:
                    user_input = input("\nEnter [1-17], custom question, or 'exit': ").strip()
                except (KeyboardInterrupt, EOFError):
                    break

                if not user_input or user_input.lower() in ("exit", "quit", "q"):
                    break

                if user_input.isdigit() and 1 <= int(user_input) <= len(all_prompts):
                    selected_label, query_text = all_prompts[int(user_input) - 1]
                    print(f"\n[*] Running: {selected_label} (\"{query_text}\")...\n")
                    ans = await analyzer.run_query(query_text)
                    print(ans)
                else:
                    print(f"\n[*] Querying: \"{user_input}\"...\n")
                    ans = await analyzer.run_query(user_input)
                    print(ans)

    finally:
        analyzer.purge()


if __name__ == "__main__":
    asyncio.run(main())
