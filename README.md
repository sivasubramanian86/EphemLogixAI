# EphemLogixAI

> **Privacy-First Zero-Persistence Document Intelligence & Research Studio**  
> *Engineered for memory-constrained environments (Intel Core i3, 8GB RAM) with true zero-disk footprint.*

---

## 1. Architectural Philosophy

EphemLogixAI delivers the comprehensive analytical capabilities of **Google NotebookLM** and **Open Notebook** while providing strict, verifiable privacy guarantees:

1. **Zero Disk Persistence:** Uploaded PDFs, notes, text chunks, and embedding vectors exist exclusively in volatile host RAM. No files or local databases are ever written to disk.
2. **Pre-Flight Client PII Redaction:** Sensitive credentials, emails, phone numbers, credit card numbers, SSNs, and IP addresses are scrubbed in RAM prior to chunk indexing or inference.
3. **Hardware Budgeted for 8GB i3 Machines:** Entire operational footprint requires **< 400MB total host RAM**, preventing Windows paging thrashing and CPU starvation.
4. **Instant Session Purge:** A single action zero-fills all NumPy vector arrays, destroys in-memory document buffers, and triggers immediate garbage collection.

---

## 2. NotebookLM Feature Parity Matrix

| Capability | Google NotebookLM | Open Notebook (lfnovo) | EphemLogixAI |
|---|---|---|---|
| **Multi-Source Ingestion** | Yes | Yes | Yes (PDF, TXT, MD, Code) |
| **Verifiable Citations** | Yes (inline pills) | Partial | Yes (Strict citation verification) |
| **Executive Briefing** | Yes | Manual Prompt | Yes (Automated Studio synthesis) |
| **Study Guide & Quiz** | Yes | No | Yes (Key concepts + Quiz) |
| **Technical FAQ** | Yes | No | Yes (Grounded Q&A pairs) |
| **Audio Overview Script** | 2-Speaker Audio | 1-4 Speakers (API) | Yes (2-Host conversational script) |
| **Data At Rest** | Google Drive / Cloud | Local SurrealDB | **100% Volatile RAM Only** |
| **Host System Requirement**| Low (Cloud) | High (Docker + DB + GPU)| **Ultra-Low (< 400MB RAM, CPU)** |

---

## 3. Threat Model & Data Boundary

```
+─────────────────────────────────────────────────────────────────────────────+
| EPHEMERAL IN-MEMORY BOUNDARY (VOLATILE HOST RAM ONLY)                        |
|                                                                             |
|  [Uploaded Documents] ──► [In-Memory pypdf] ──► [PII Redaction Filter]      |
|                                                          │                  |
|  [Normalized Cosine Vector Store] ◄── [In-Memory Chunker]                   |
|         │                                                                   |
|         ▼ (Top-K Matched Snippets Only - Anonymized & Truncated)            |
+─────────┼───────────────────────────────────────────────────────────────────+
          ▼
+─────────────────────────────────────────────────────────────────────────────+
| ZERO DATA RETENTION (ZDR) INFERENCE BOUNDARY                                |
|                                                                             |
|  - Google Gemini API (Vertex AI zero-logging / Enterprise compliance)        |
|  - OpenAI API (Configured with "store": false header)                       |
|  - Local Offline Engine (Deterministic zero-network fallback)               |
+─────────────────────────────────────────────────────────────────────────────+
```

---

## 4. Quick Start Guide

### Prerequisites
- Python 3.12+ and Poetry
- Node.js 18+ and npm

### 4.1 Running the Backend
```bash
cd backend
poetry install
poetry run uvicorn ephemlogix.api.app:app --host 127.0.0.1 --port 8000 --reload
```

### 4.2 Running the Frontend Studio
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to launch the research studio.

### 4.3 Running via Standalone CLI (Headless)
Query files directly in volatile memory without starting the web server:
```bash
# Ingest PDF, ask question, output grounded citations
python ephemlogix_cli.py -f "path/to/paper.pdf" -q "What are the core findings?"

# Generate an Executive Brief or Audio Overview script
python ephemlogix_cli.py -f "path/to/paper.pdf" -s podcast
```

---

## 5. Automated Verification & Quality Gates

Run the backend verification suite:
```bash
cd backend
poetry run pytest
```
- **13/13 unit and integration tests passing**
- **> 90% statement coverage**
- Complete PII redactor validation, in-memory cosine ranking checks, and FastAPI lifecycle tests.
