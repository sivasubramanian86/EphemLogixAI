# EphemLogixAI — Local Session Context

## 1. Project Overview
- **Project:** EphemLogixAI
- **Status:** Verified (13/13 Pytest, Live API Verified)
- **GitHub Remote:** `https://github.com/sivasubramanian86/EphemLogixAI` (Visibility: PRIVATE)
- **Latest Commit:** `69d6b38`
- **Core Architecture:** 100% In-Memory Ephemeral Document Intelligence with zero disk persistence (< 400MB host RAM allocation).
- **Active Gemini Tier:** `gemini-2.5-flash` with dynamic fallback across `gemini-2.5-flash-lite` and `gemini-2.5-pro` on Vertex AI (`genai-apac-2026-491004` / `us-central1`). Deprecated 1.5/2.0 models handled gracefully.

## 2. Implemented Features
1. **Dynamic Multimodal Studio Generation:** Detailed Analysis, Interactive Flashcards (3D flip), Mastery Quiz (dynamic distractors), 2-Host Audio Overview (Alex & Sam dialogue script), Infographic Flowchart (Mermaid), Google Veo Cinematic Blueprint (scene storyboards & directing prompts).
2. **Universal Dynamic Chapter Intelligence:** Multi-strategy TOC extractor (PDF outline, dot-leader scanner, numbered section scanner, semantic cluster fallback). Works across any domain (Finance, Neuroscience, Tech, Medicine). Tesseract OCR fallback for scanned pages.
3. **Intent-Driven RAG Router & Zero-Persistence Multimodal Engine:**
   - Multimodal PDF byte-streaming via Google GenAI SDK (0 KB disk write).
   - `chapter_list`: Answers chapter count and chapter names in Markdown table.
   - `chapter_summary`: Answers chapter-by-chapter summaries.
   - `evaluation`: Evaluative verdict answering "is this book worth reading".
   - `takeaways`: Executive key takeaways with SQGLP & Pareto analysis.
   - `factual`: Grounded factual retrieval with exact page citations (Page X), filtering out disclaimers and boilerplate.

## 3. Test Coverage & Verification
- 13/13 passing in `poetry run pytest -v` (100% air-gapped test fixture).
- Live API and CLI tested on `100_baggers_Motilal_Oswal_2014.pdf`:
  - 8 sections and 3 appendices detected and mapped.
  - Accurate SQGLP financial synthesis with exact page citations.

## 4. Surgical Analysis Script
- `.\scripts\run_surgical_analysis.ps1 -FilePath "path/to/book.pdf" -Mode quick -Engine auto`
- Modes: `quick`, `full`, `interactive`, `list-prompts`.
- Engines: `auto` (Gemini Flash on Vertex AI with fallback), `gemini` (force Gemini), `local` (100% offline RAM RAG).
