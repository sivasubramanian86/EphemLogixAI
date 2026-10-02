#!/usr/bin/env python3
"""EphemLogixAI - Standalone CLI for Zero-Persistence Document Intelligence.

Runs directly in volatile memory on low-spec hardware without writing data to disk.
"""

import argparse
import asyncio
import os
import sys

# Ensure backend package can be imported directly
backend_path = os.path.join(os.path.dirname(__file__), "backend", "src")
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from ephemlogix.core.config import settings  # noqa: E402
from ephemlogix.core.memory_store import InMemorySessionStore  # noqa: E402
from ephemlogix.rag.engine import GroundedRagEngine  # noqa: E402
from ephemlogix.rag.studio import StudioSynthesizer  # noqa: E402


async def run_cli(args: argparse.Namespace) -> None:
    """Execute CLI operations."""
    airgap_status = "ENABLED (100% Offline / Zero Egress)" if settings.AIRGAP_MODE else "OFF (Cloud API Allowed)"
    print("=" * 70)
    print("  EphemLogixAI: Privacy-First Zero-Persistence Document Engine")
    print("  Host RAM Sandbox: Volatile In-Memory Mode (Zero Disk Write)")
    print(f"  Air-Gap Mode:    {airgap_status}")
    print("=" * 70)

    session = InMemorySessionStore(dimension=256)
    rag_engine = GroundedRagEngine(session_store=session)
    studio = StudioSynthesizer(session_store=session, rag_engine=rag_engine)

    # Ingest provided files
    for file_path in args.files:
        if not os.path.exists(file_path):
            print(f"[-] Error: File not found: {file_path}")
            continue

        filename = os.path.basename(file_path)
        with open(file_path, "rb") as f:
            raw_bytes = f.read()

        doc = session.ingest_document(raw_bytes=raw_bytes, filename=filename)
        redactions = sum(doc.redaction_summary.values())
        print(
            f"[+] Ingested in RAM: {filename} ({doc.page_count} pages, {len(doc.chunks)} chunks, {redactions} PII scrubbed)"
        )

    stats = session.get_session_stats()
    print(
        f"[*] Memory State: {stats['active_documents']} docs, {stats['total_chunks']} chunks, ~{stats['estimated_ram_kb']} KB RAM footprint.\n"
    )

    if args.query:
        print(f"[?] Query: {args.query}\n")
        answer = await rag_engine.query(args.query, top_k=args.top_k)
        print("--- Answer ---")
        print(answer.answer)
        print("\n--- Grounded Citations ---")
        for c in answer.citations:
            print(
                f"  [{c.index}] {c.source_name} (Page {c.page_number}) - Similarity: {c.similarity_score}"
            )
            print(f"      \"{c.snippet.strip()}\"")
        print(f"\n[i] Confidence: {answer.confidence_score} | Engine: {answer.model_used}")

    if args.studio:
        print(f"\n[*] Synthesizing Studio Artifact: {args.studio.upper()}...")
        artifact = await studio.generate_artifact(args.studio)
        print(f"\n--- {artifact.title} ---")
        print(artifact.content_markdown)

    # Clean exit: zero out RAM
    session.purge()
    print("\n[OK] Session Purged: All in-memory vectors and buffers flushed to zeroes.")


def main() -> None:
    """CLI Argument Parser Entrypoint."""
    parser = argparse.ArgumentParser(
        description="EphemLogixAI - Ephemeral Document Intelligence CLI"
    )
    parser.add_argument(
        "--files",
        "-f",
        nargs="+",
        required=True,
        help="One or more PDF/TXT/MD files to load into volatile RAM",
    )
    parser.add_argument("--query", "-q", help="Question to ask against the loaded documents")
    parser.add_argument(
        "--studio",
        "-s",
        choices=["brief", "study_guide", "faq", "podcast"],
        help="Generate a specialized NotebookLM-style studio deliverable",
    )
    parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=4,
        help="Number of grounded context chunks to retrieve",
    )

    parsed_args = parser.parse_args()
    asyncio.run(run_cli(parsed_args))


if __name__ == "__main__":
    main()
