# Security Policy — EphemLogixAI

EphemLogixAI is engineered from the ground up on the principle of **ephemeral, privacy-first, zero-persistence document intelligence**. This policy outlines our security architecture, data governance guarantees, and vulnerability reporting procedures.

---

## Supported Versions

Only the current active release line receives security updates and vulnerability patches.

| Version | Supported | Notes |
|:---|:---:|:---|
| 1.0.x | Yes | Current active release branch (`master` / `main`) |
| < 1.0.0 | No | Pre-release experimental builds |

---

## Zero-Persistence Architecture & Security Model

EphemLogixAI is designed to operate safely on sensitive, proprietary, or regulated documents (financial disclosures, internal research, legal filings) by enforcing strict volatile memory boundaries:

### 1. Zero Disk Persistence Guarantee
- Uploaded file bytes are held strictly in process RAM buffers.
- Document chunks, metadata, and embeddings are stored exclusively in an in-memory dictionary-backed vector index.
- No temporary cache files, SQLite databases, or disk-backed scratch files are ever created during ingestion or inference.
- Calling `/api/session/purge` or issuing `SIGTERM` instantly zeroes out all vectors, documents, and chat history.

### 2. Pre-Flight PII Redaction Pipeline
Prior to chunking, tokenization, or vector embedding generation, every ingested document text passes through a deterministic regex-based PII scrubber:
- **Social Security Numbers (SSN):** Scrubbed and replaced with `[REDACTED_SSN]`.
- **Payment Card Numbers (PAN):** Scrubbed and replaced with `[REDACTED_CARD]`.
- **Email Addresses:** Scrubbed and replaced with `[REDACTED_EMAIL]`.
- **IPv4 Addresses:** Scrubbed and replaced with `[REDACTED_IP]`.
- **API Keys & Credentials:** Scrubbed and replaced with `[REDACTED_API_KEY]`.

### 3. Cloud Vertex AI Least-Privilege & Stateless Inference
- When running in online mode (`AIRGAP_MODE=false`), EphemLogixAI streams document bytes to Google Cloud Vertex AI via the `google-genai` SDK using Application Default Credentials (ADC) or Workload Identity Federation (WIF).
- No static API keys are required in production Google Cloud Run deployments.
- No files are saved to Google Drive, NotebookLM web workspaces, or Cloud Storage buckets.
- To enforce complete data isolation with 0 network egress, toggle to `AIRGAP_MODE=true` to run 100% locally on host CPU RAM with $0.00 cloud credits.

### 4. Hardware Memory Bounds
- Memory allocation is strictly bounded to prevent host Out-Of-Memory (OOM) exhaustion or denial-of-service on low-resource environments (tested for 8GB RAM host environments).
- Maximum documents in memory: 20.
- Maximum file size per payload: 25MB.
- Automatic document eviction policies enforced if RAM limits are reached.

---

## Automated DevSecOps & Quality Gates

Every code contribution must pass automated security audits in the CI/CD pipeline (`.github/workflows/ci.yml`):
- **Secret Scanning (Gitleaks):** Scans git history and pull requests for leaked API keys, tokens, or private certificates.
- **Static Application Security Testing (Bandit):** AST vulnerability analysis on Python source files with 0 tolerance for high/medium severity findings.
- **Linting & Code Quality (Ruff):** Enforces modern type-checked syntax and safe coding patterns.
- **Automated Regression Suite:** 100% test pass rate in isolated offline air-gapped test environments.

---

## Reporting a Vulnerability

If you discover a security vulnerability, flaw, or data leakage vector within EphemLogixAI, **please do not open a public GitHub issue.**

### Reporting Channels
- Submit a detailed report via GitHub Private Vulnerability Reporting under the **Security** tab of this repository.
- Alternatively, email: `security@ephemlogix.ai` or contact the project maintainers directly.

### SLA & Disclosure Commitments
- **Initial Response & Triage:** Within **48 hours** of report receipt.
- **Status Update & Remediation Plan:** Within **5 business days**.
- **Fix & Coordinated Disclosure:** Within **14 business days** for high or critical severity vulnerabilities.

Please include:
1. Steps to reproduce the issue (proof-of-concept scripts or curl commands).
2. Assessment of exploitability and impact on memory isolation or data persistence.
3. Relevant environment information (OS, Python version, configuration flags).

We appreciate responsible disclosure and will credit security researchers in our release notes.
