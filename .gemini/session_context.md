# EphemLogixAI — Local Session Context

## 1. Project Overview
- **Project:** EphemLogixAI
- **Status:** Verified (13/13 Pytest, Live API Verified)
- **Latest Commit:** `0fc62b6`
- **Core Architecture:** 100% In-Memory Ephemeral Document Intelligence with zero disk persistence (< 400MB host RAM allocation).

## 2. Implemented Features
1. **Dynamic Studio Generation:** Detailed Analysis, Interactive Flashcards (3D flip), Mastery Quiz (dynamic distractors), 2-Host Audio Overview (Alex & Sam Web Speech API), Infographic Flowchart.
2. **Structural Chapter Intelligence:** Table of Contents (TOC) extraction, chapter page ranges, chapter-by-chapter summaries.
3. **Intent-Driven RAG Router:**
   - `chapter_list`: Answers chapter count and chapter names in Markdown table.
   - `chapter_summary`: Answers chapter-by-chapter summaries.
   - `evaluation`: Evaluative verdict answering "is this book worth reading".
   - `takeaways`: Executive key takeaways with 80/20 leverage rule.
   - `factual`: Grounded factual retrieval with inline citations [1], [2], filtering out copyright and publisher boilerplate.

## 3. Test Coverage & Verification
- 13/13 passing in `poetry run pytest -v`.
- Live API tested on `Rewire Your Brain.pdf`:
  - 9 chapters detected and mapped to page bounds.
  - Accurate intent classification and synthesis.

## 4. Surgical Analysis Script
- `.\scripts\run_surgical_analysis.ps1 -FilePath "path/to/book.pdf" -Mode quick`
- Modes: `quick`, `full`, `interactive`, `list-prompts`.
