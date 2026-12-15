> [!NOTE]
> **OFFICIAL PORTFOLIO SHOWCASE BY SIVASUBRAMANIAN**  
> **Original Author:** [Sivasubramanian](https://github.com/sivasubramanian86) | **Canonical Repo:** [`sivasubramanian86/EphemLogixAI`](https://github.com/sivasubramanian86/EphemLogixAI)  
> *Cloning or referencing requires prominent attribution to the original author and repository (see [NOTICE](NOTICE)). Unauthorized re-hosting, attribution stripping, or submission to hackathons/competitions is strictly prohibited under [LICENSE](LICENSE).*

# EphemLogixAI

> **Privacy-First Zero-Persistence Document Intelligence & Research Studio**  
> *NotebookLM feature parity engineered for memory-constrained hardware (Intel Core i3, 8GB RAM) with true zero-disk footprint.*

[![CI Pipeline](https://github.com/sivasubramanian86/EphemLogixAI/actions/workflows/ci.yml/badge.svg)](https://github.com/sivasubramanian86/EphemLogixAI/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![React: 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev)
[![Vertex AI: Gemini 2.5 Flash](https://img.shields.io/badge/Vertex%20AI-Gemini%202.5%20Flash-4285F4.svg)](https://cloud.google.com/vertex-ai)

---

## 1. Architectural Philosophy

EphemLogixAI delivers the comprehensive analytical capabilities of **Google NotebookLM** while providing strict, verifiable privacy guarantees:

1. **Zero Disk Persistence:** Uploaded PDFs, notes, text chunks, and embedding vectors exist exclusively in volatile host RAM. No files or local databases are ever written to disk.
2. **Pre-Flight Client PII Redaction:** Sensitive credentials, emails, phone numbers, credit card numbers, SSNs, and IP addresses are scrubbed in RAM prior to chunk indexing or inference.
3. **Universal Dynamic Extraction & OCR:** Multi-strategy TOC extractor (PDF outlines, dot-leader patterns, numbered sections, and balanced clustering) with Tesseract OCR fallback for scanned pages.
4. **Hardware Budgeted for 8GB i3 Machines:** Entire operational footprint requires **< 400MB total host RAM**, preventing Windows paging thrashing and CPU starvation.
5. **Multi-Tier Gemini Flash Resiliency:** Leverages active Google Gemini 2.5 Flash on Vertex AI with automatic fallback across `gemini-2.5-flash-lite` and `gemini-2.5-pro` with 8,192-token non-truncation guarantees.
6. **Dual Mode (Cloud vs. Air-Gapped):** Toggle seamlessly between Gemini Flash on Vertex AI and 100% Free Offline Local RAM RAG ($0.00 cloud credits).

---

## 2. NotebookLM Feature Parity Matrix

| Capability | Google NotebookLM | Open Notebook (lfnovo) | EphemLogixAI |
|:---|:---:|:---:|:---|
| **Multi-Source Ingestion** | Yes | Yes | Yes (PDF, TXT, MD, Code) |
| **Universal Dynamic TOC** | Partial | No | **Yes (Outlines + Regex + Tesseract OCR)** |
| **Grounded Citations** | Yes (inline pills) | Partial | **Yes (Exact `(Page X)` verification)** |
| **Executive Analysis** | Yes | Manual Prompt | **Yes (Automated Studio synthesis)** |
| **Interactive Flashcards** | Yes | No | **Yes (3D flip cards + citation pills)** |
| **Mastery Quiz** | Yes | No | **Yes (Dynamic options + instant grading)** |
| **Audio Deep Dive** | 2-Speaker Audio | 1-4 Speakers (API) | **Yes (2-Host dialogue script + Web Speech)** |
| **Infographic Flowcharts** | No | No | **Yes (Mermaid syntax visualization)** |
| **Google Veo Blueprints** | No | No | **Yes (3-scene storyboard + video prompts)** |
| **Data At Rest** | Google Drive / Cloud | Local SurrealDB | **100% Volatile RAM Only (0 KB disk)** |
| **Host System Budget** | Low (Cloud) | High (Docker + DB + GPU)| **Ultra-Low (< 400MB RAM, CPU)** |

---

## 3. Threat Model & Data Boundary

```
+─────────────────────────────────────────────────────────────────────────────+
| EPHEMERAL IN-MEMORY BOUNDARY (VOLATILE HOST RAM ONLY)                        |
|                                                                             |
|  [Uploaded Documents] ──► [In-Memory pypdf / OCR] ──► [PII Redaction Filter]|
|                                                                 │           |
|  [Normalized Cosine Vector Store] ◄────────────── [In-Memory Chunker]       |
|         │                                                                   |
|         ▼ (Top-K Matched Snippets Only - Anonymized & Page Cited)            |
+─────────┼───────────────────────────────────────────────────────────────────+
          ▼
+─────────────────────────────────────────────────────────────────────────────+
| ZERO DATA RETENTION (ZDR) INFERENCE BOUNDARY                                |
|                                                                             |
|  - Google Cloud Vertex AI (Direct In-Memory Byte Stream, ADC / WIF, 0 disk) |
|  - 100% Air-Gapped Local RAM Mode (Zero network egress, $0.00 cloud credits)|
+─────────────────────────────────────────────────────────────────────────────+
```

---

## 4. Quick Start Guide

### Prerequisites
- Python 3.12+ and Poetry
- Node.js 20+ and npm
- (Optional) Tesseract OCR for scanned physical documents

### 4.1 Running Backend
```bash
cd backend
poetry install
poetry run python -m ephemlogix.api.app
# Backend listens on http://127.0.0.1:8000
```

### 4.2 Running Frontend Studio
```bash
cd frontend
npm install
npm run dev
# Frontend runs on http://localhost:5173
```

### 4.3 Running Surgical Book Analysis Battery (Headless CLI)
Analyze any document in volatile RAM across 17 structured analytical prompts:
```powershell
# Quick Triage (Chapters, Takeaways, Verdict, 80/20 Rule)
.\scripts\run_surgical_analysis.ps1 -FilePath "path/to/book.pdf" -Mode quick -Engine auto

# Full Battery across all 6 analytical dimensions
.\scripts\run_surgical_analysis.ps1 -FilePath "path/to/book.pdf" -Mode full -Engine gemini -Export report.md

# Interactive Prompt Runner
.\scripts\run_surgical_analysis.ps1 -FilePath "path/to/book.pdf" -Mode interactive
```

---

## 5. Automated Verification & Quality Gates

Run the automated verification suite:
```bash
cd backend
poetry run pytest -v
# 13/13 passing in 100% offline air-gapped test fixture

cd ../frontend
npm run build
# TypeScript compilation & Vite production bundle built cleanly
```

---

## 6. Repository Governance & Security

- [Security Policy & Threat Model](SECURITY.md)
- [Contributing Guidelines & Quality Gates](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [License (MIT)](LICENSE)
