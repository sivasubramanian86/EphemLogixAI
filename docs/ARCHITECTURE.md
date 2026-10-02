# EphemLogixAI: System Architecture & Design Specification

## 1. Executive Summary & Domain Definition
**EphemLogixAI** is a privacy-first, zero-persistence document intelligence and research workspace engineered as a high-performance alternative to Google NotebookLM. Designed specifically for memory-constrained environments (Intel Core i3, 8GB RAM), EphemLogixAI guarantees that research materials, extracted text, and query embeddings never touch persistent disk storage.

---

## 2. Hardware Resource Budgeting (Target: 8GB RAM, Dual-Core i3)

Host environment allocation on an 8GB physical host with ~3.0GB available RAM:

| Subsystem | Max RAM Budget | Optimization Strategy |
|---|---|---|
| **OS + IDE Headroom** | 5.2 GB | Protected baseline for host stability |
| **Backend Runtime (FastAPI)** | ~80 MB | Async Uvicorn, zero heavy ML runtime |
| **Volatile Document Store** | ~60 MB | Raw buffer decoded directly into RAM strings |
| **Local In-Memory Vector Store** | ~40 MB | NumPy FP32 cosine similarity matrix |
| **Local Embedder (ONNX / Fallback)** | ~90 MB | Quantized INT8 MiniLM or Stateless API streaming |
| **Frontend Web App (Vite/React)** | ~40 MB | Virtualized document viewer, zero heavy canvas |
| **Total EphemLogixAI Footprint** | **~310 MB** | **Zero disk thrashing; leaves 2.5GB+ system buffer** |

---

## 3. Threat Model & Data Boundary

```
+-------------------------------------------------------------------------------+
| LOCAL CLIENT & APPLICATION MEMORY BOUNDARY (VOLATILE RAM ONLY)                 |
|                                                                               |
|  [Uploaded PDF / Text]                                                        |
|         |                                                                     |
|         v                                                                     |
|  [Streaming In-Memory Parser (pypdf)]  --> Never written to disk              |
|         |                                                                     |
|         v                                                                     |
|  [Pre-Flight PII Redactor]              --> Strips Emails, Phones, SSNs, IPs   |
|         |                                                                     |
|         v                                                                     |
|  [In-Memory Chunker (400-tok)]         --> Sliding window with metadata       |
|         |                                                                     |
|         v                                                                     |
|  [Volatile NumPy Vector Index]         --> In-RAM dot-product cosine rank     |
+---------------------------------------+---------------------------------------+
                                        | Top-K Matched Snippets Only
                                        | (Anonymized & Truncated)
                                        v
+-------------------------------------------------------------------------------+
| ZERO DATA RETENTION (ZDR) INFERENCE BOUNDARY                                  |
|                                                                               |
|  - Google Gemini API (Vertex AI zero-logging / Enterprise compliance)          |
|  - OpenAI API (Configured with "store": false header)                         |
|  - Or Local Micro-Runtime (if provisioned)                                    |
|                                                                               |
|  [Forward Pass Only in GPU/TPU RAM] --> Flushed immediately; Zero disk write |
+-------------------------------------------------------------------------------+
```

---

## 4. NotebookLM Functional Parity Matrix

| Feature | Google NotebookLM | Open Notebook (lfnovo) | EphemLogixAI |
|---|---|---|---|
| **Multi-Source Ingestion** | Yes | Yes | Yes (PDF, TXT, MD, Code) |
| **Grounded Citations** | Yes (inline pills) | Partial | Yes (Strict citation verification) |
| **Studio Synthesis** | Brief, FAQ, Study Guide | Limited | Yes (Brief, FAQ, Guide, Podcast) |
| **Audio Overview Script** | 2-Speaker Audio | 1-4 Speakers (API) | Yes (2-Host conversational script) |
| **Persistence Model** | Persistent (Google Cloud) | Persistent (SurrealDB) | **100% Ephemeral (RAM only)** |
| **Hardware Overhead** | Zero (Cloud) | High (Docker + DB + GPU) | **Ultra-Low (< 400MB RAM, CPU)** |
| **Session Wipe** | Manual file deletion | Database wipe | **Single-click instant RAM flush** |

---

## 5. Component Breakdown

### 5.1 Ingestion & Parsing
- `InMemoryDocumentStore`: Holds document blobs in-memory indexed by `source_id`.
- `PiiScrubber`: Regular expression and heuristics engine that scrubs personally identifiable information before embedding or query submission.
- `RecursiveCharacterChunker`: Splits text into 350-500 character chunks with 50-character overlap, attaching page numbers and section titles.

### 5.2 Retrieval & Grounding
- `EphemeralVectorStore`: Pure NumPy matrix store calculating normalized inner products. No SQLite or Faiss disk index files.
- `GroundingEngine`: Verifies generated answers against retrieved source chunks; flags any assertion lacking direct source attribution.

### 5.3 Studio Synthesizer
- Generates 4 tailored research deliverables:
  1. **Executive Brief:** High-level executive synthesis with strategic takeaways.
  2. **Study Guide:** Key concepts, glossary of terms, and comprehension questions.
  3. **Technical FAQ:** Top 10 queries answered with page-referenced citations.
  4. **Audio Overview Podcast Script:** Two-host conversational script (Host 1: Analyst, Host 2: Inquisitive Peer).
