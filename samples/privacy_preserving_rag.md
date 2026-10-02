# Privacy-Preserving Ephemeral Retrieval Architecture

## 1. Abstract
Contemporary enterprise document retrieval architectures suffer from persistent storage vulnerabilities where proprietary intellectual property, employee identifiers, and financial data are cached indefinitely in unencrypted vector stores and logs. EphemLogixAI resolves this vulnerability by executing an entirely in-memory retrieval-augmented generation (RAG) pipeline designed specifically for low-specification host hardware (Intel Core i3, 8GB RAM).

## 2. In-Memory Lifecycle & Zero Disk Footprint
All ingested materials—including PDF binary streams, Markdown specifications, and raw text notes—are decoded directly into volatile host memory buffers. At no point during document parsing, chunking, or vector embedding are bytes written to local file systems, temporary directories, or persistent SQLite databases. When the session terminates or when the user invokes the purge command, all vector matrices are zero-filled, references unlinked, and garbage collection is immediately triggered.

## 3. Pre-Flight PII Redaction
Prior to segment chunking and semantic vector projection, all raw character streams pass through a deterministic pre-flight sanitizer. The engine intercepts and neutralizes:
- Personal and corporate email addresses (`[REDACTED_EMAIL]`)
- Government identity numbers and SSNs (`[REDACTED_SSN]`)
- Credit card and financial transaction identifiers (`[REDACTED_CREDIT_CARD]`)
- Telephone and teleconference contact numbers (`[REDACTED_PHONE]`)
- Internal IPv4 and IPv6 network gateway addresses (`[REDACTED_IPV4]`)

## 4. Hardware Optimization for 8GB Systems
By utilizing high-performance NumPy normalized dot-product operations instead of heavy local tensor libraries (such as unquantized PyTorch runtimes), EphemLogixAI operates within a strict sub-400MB host RAM allocation. This leaves more than 2.5GB of headroom on standard dual-core machines, preventing Windows paging thrashing and ensuring fluid UI responsiveness.

## 5. NotebookLM Parity & Grounded Citations
Every query generates an answer strictly attributed to source paragraphs. Inline citation pills (e.g. `[1]`, `[2]`) enable immediate provenance verification down to page and chunk indices. Furthermore, the Studio module synthesizes executive briefing memos, comprehension study guides, technical FAQs, and multi-speaker conversational audio overview podcast scripts.
