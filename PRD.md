Project: RAG-ScaleX — Retrieval-Augmented Generation Platform

1. Document Purpose

This Product Requirements Document (PRD) describes the objectives, scope, functional and non-functional requirements, architecture, deployment, testing, and roadmap for RAG-ScaleX — a modular retrieval-augmented generation (RAG) system for ingestion, embeddings, retrieval, reranking, and evaluation.

2. Project Summary

- Short description: RAG-ScaleX provides tools and services to ingest documents (PDF and other sources), build vector embeddings, run retrieval (BM25, vector, hybrid), rerank results with cross-encoders, and orchestrate RAG flows for downstream apps (e.g., Streamlit UI).
- Primary repo entry points: [app.py](app.py), [streamlit_app.py](streamlit_app.py)
- Key modules: `ingestion` (parser, chunker, deduplicator), `embeddings` (`embedder.py`), `retrieval` (`vector_search.py`, `bm25.py`, `hybrid.py`, `rrf.py`), `reranker` (`cross_encoder.py`), `context` (compressor, mmr), `cache` (redis_cache), and `evaluation` (ragas_eval).

3. Goals and Success Metrics

- Goals:
  - Provide high-quality, scalable document retrieval for LLM prompts.
  - Modular pipelines for ingestion → embedding → retrieval → rerank.
  - Low-latency retrieval suitable for interactive apps.
  - Extensible evaluation and metrics collection for relevance and faithfulness.
- Success metrics:
  - 95th percentile retrieval latency < 300ms for cached vector queries (target environment).
  - Mean reciprocal rank (MRR@10) and nDCG improvements after reranker: +15% vs baseline.
  - Ingestion throughput: 100 MB/min for text PDF processing on a modest VM.
  - Test coverage: 80% for core modules.

4. Stakeholders

- Product Owner: project maintainer
- Engineers: ingestion, embeddings, retrieval, evaluation
- Data scientists: reranker and evaluation tuning
- Ops: deployment and monitoring
- Users: analysts using Streamlit UI and downstream apps using `app.py` API

5. User Personas

- Research Analyst: uploads PDFs, searches knowledge, iterates prompts.
- Developer/Integrater: uses APIs to fetch context for LLM prompts.
- Data Scientist: tunes reranker, evaluates retrieval quality.

6. Primary Use Cases

- UC1 — Document ingestion: Upload PDF(s) → parse → chunk → dedupe → index embeddings.
- UC2 — Search & RAG in UI: User enters query → retrieval (BM25 + vectors) → rerank → return top contexts for LLM.
- UC3 — Batch evaluation: Run scripted evaluation of model responses using `evaluation/ragas_eval.py`.
- UC4 — Cache-backed low-latency serving: Use `cache/redis_cache.py` for frequent queries and to store embeddings metadata.

7. Features & Prioritization

- Must Have:
  - Document ingestion pipeline (parser, chunker, deduplicator). See [ingestion/parser.py](ingestion/parser.py) and [ingestion/chunker.py](ingestion/chunker.py).
  - Embedding generation with pluggable embedder ([embeddings/embedder.py](embeddings/embedder.py)).
  - Vector store and BM25 retrieval ([retrieval/vector_search.py](retrieval/vector_search.py), [retrieval/bm25.py](retrieval/bm25.py)).
  - Reranker integration using cross-encoder ([reranker/cross_encoder.py](reranker/cross_encoder.py)).
  - Streamlit UI for interactive exploration ([streamlit_app.py](streamlit_app.py)).
- Should Have:
  - Hybrid retrieval combining BM25 + vector fusion ([retrieval/hybrid.py](retrieval/hybrid.py), [retrieval/rrf.py](retrieval/rrf.py)).
  - Caching layer via Redis ([cache/redis_cache.py](cache/redis_cache.py)).
  - MMR and context compression utilities ([context/mmr.py](context/mmr.py), [context/compressor.py](context/compressor.py)).
- Nice to Have:
  - Automated ingestion scheduler; UI for ingestion management.
  - CI checks and integration tests around evaluation metrics.

8. Functional Requirements (FR)

FR-1 Ingest and parse documents
- The system shall accept PDF uploads and plain text sources.
- The parser shall extract text, metadata, and page boundaries. (ingestion/parser.py)

FR-2 Chunk documents
- The system shall chunk text with configurable chunk size and overlap. (ingestion/chunker.py)

FR-3 Deduplicate content
- The system shall detect and remove duplicate chunks prior to embedding. (ingestion/deduplicator.py)

FR-4 Generate embeddings
- The system shall produce embeddings via a pluggable embedder interface. (embeddings/embedder.py)
- Embeddings must be normalized and optionally cached.

FR-5 Index and retrieve
- The system shall support vector nearest-neighbor search and BM25 retrieval.
- Support hybrid retrieval (rank fusion) and configurable retrieval thresholds.

FR-6 Rerank results
- The system shall support a cross-encoder reranker to refine ordering.
- Reranker should expose batch inference mode for efficiency.

FR-7 Serve contexts for LLMs
- The system shall return concatenated top-k contexts with provenance and token accounting.

FR-8 Evaluation and metrics
- The system shall provide scripts to evaluate retrieval and RAG results (evaluation/ragas_eval.py).
- Store evaluation outputs for trend analysis.

FR-9 Caching
- The system shall optionally cache embeddings and retrieval results (cache/redis_cache.py).

9. Non-Functional Requirements (NFR)

NFR-1 Performance
- Target latency: median < 100ms; 95th percentile < 300ms for cached vector lookups.
- Indexing throughput: configurable parallel workers.

NFR-2 Scalability
- Support sharding or external vector DB integration (e.g., FAISS, Milvus) as scale increases.

NFR-3 Reliability
- Ingestion operations should be retryable and idempotent.

NFR-4 Observability
- Emit metrics: query latency, QPS, embedding success rate, MRR, nDCG.
- Log processing steps with structured logs.

NFR-5 Security
- Secure upload endpoints; validate file types; scan for large or malicious files.
- Secrets stored in environment variables; no secret checked into repo.

NFR-6 Portability
- Compatible with local dev, Docker-based deployments, and cloud VMs.

10. Architecture & Data Flow

- High-level flow:
  1. Ingestion: file upload → [ingestion/parser.py] → chunks → dedupe.
  2. Embedding: call [embeddings/embedder.py] to produce vectors; store in vector index or Redis cache.
  3. Retrieval: query hits BM25 ([retrieval/bm25.py]) and vector search ([retrieval/vector_search.py]).
  4. Fusion: combine signals via hybrid/rrf ([retrieval/hybrid.py], [retrieval/rrf.py]).
  5. Rerank: re-score top-N with cross-encoder ([reranker/cross_encoder.py]).
  6. Context assembly: apply `context/compressor.py` and `context/mmr.py` for diversity and token budget.
  7. Return to UI or API (app.py / streamlit_app.py).

- Data stores:
  - Vector index: in-memory FAISS or external vector DB adapter.
  - Metadata store: lightweight DB (SQLite, Postgres) for provenance.
  - Cache: Redis for embeddings & results.

11. API & Interfaces

- `app.py` exposes programmatic endpoints for ingestion, search, and admin tasks. Define route signatures and request/response JSON shapes.
- Streamlit UI (`streamlit_app.py`) for interactive queries and ingestion.
- Embedding interface: functions in `embeddings/embedder.py` with standardized input (text, metadata) and output (vector, dims).
- Reranker interface: `reranker/cross_encoder.py` should accept batches of (query, doc) and return scores.

12. Data Model

- Chunk record: id, source_id, text, offset, length, embedding_vector, metadata (source, page, hash), timestamp.
- Evaluation record: run_id, dataset, metrics (MRR, nDCG), notes.

13. Security & Privacy

- Validate and sanitize uploaded files.
- Optionally support encryption at rest for sensitive documents.
- Maintain an access control layer if multi-user usage is introduced.

14. Deployment & Operations

- Provide Dockerfile and compose (recommended). If not present, add minimal Dockerfile next.
- Environment variables for secrets: `REDIS_URL`, `EMBEDDING_API_KEY`, `VECTOR_DB_URL`.
- Recommended deployment: containerized service + Redis + vector DB + optional Postgres for metadata.

15. Monitoring & Alerting

- Instrument with Prometheus-compatible metrics.
- Alert on ingestion failures, high query latency, or failed reranker runs.

16. Testing Strategy

- Unit tests for all core modules: ingestion parsing, chunking, embedding adapter, retrieval ranking.
- Integration tests: full ingest → index → query → rerank pipeline using small fixture dataset.
- Performance tests: measure latency and throughput using synthetic loads.

17. Roadmap and Milestones

- M1 (0–2 weeks): Core ingestion, embedder adapter, basic vector search, minimal Streamlit UI.
- M2 (2–6 weeks): BM25 + hybrid retrieval, reranker integration, caching layer.
- M3 (6–10 weeks): Evaluation harness, metrics, CI, Dockerization, small-scale deployment.
- M4 (10–16 weeks): Production readiness: external vector DB, sharding, advanced monitoring, access control.

18. Risks & Mitigations

- Risk: Embedding API costs/latency — mitigate with batching, caching, and open-source local embedding models.
- Risk: Retrieval accuracy — mitigate by evaluation loop and reranker tuning.
- Risk: Scale limitations — mitigate by pluggable vector DB and async ingestion.

19. Open Questions

- Target vector DB choice (FAISS vs Milvus vs commercial SaaS)?
- Multi-user access control and tenancy requirements?
- Expected dataset sizes for production (GBs vs TBs)?

20. Appendix

- Key files:
  - [app.py](app.py)
  - [streamlit_app.py](streamlit_app.py)
  - [ingestion/parser.py](ingestion/parser.py)
  - [ingestion/chunker.py](ingestion/chunker.py)
  - [ingestion/deduplicator.py](ingestion/deduplicator.py)
  - [embeddings/embedder.py](embeddings/embedder.py)
  - [retrieval/vector_search.py](retrieval/vector_search.py)
  - [retrieval/bm25.py](retrieval/bm25.py)
  - [retrieval/hybrid.py](retrieval/hybrid.py)
  - [retrieval/rrf.py](retrieval/rrf.py)
  - [reranker/cross_encoder.py](reranker/cross_encoder.py)
  - [cache/redis_cache.py](cache/redis_cache.py)
  - [evaluation/ragas_eval.py](evaluation/ragas_eval.py)

-- End of PRD --

  21. Implementation Details

  - Tech stack and core libs:
    - Embeddings: `sentence-transformers` (local models like `all-MiniLM-L6-v2` or BGE).
    - Reranker: `sentence-transformers` CrossEncoder (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`).
    - Parser: `PyMuPDF` (import name `fitz`) for PDF extraction.
    - Vector store: Qdrant via `qdrant-client` with an in-memory fallback implemented in `retrieval/vector_search.py`.
    - BM25: `rank-bm25` for keyword retrieval.
    - Cache: `redis` python client for TTL-backed query/result caching.
    - Local LLM serving: Ollama (Python package and CLI fallbacks supported).

  - Default models and configuration found in code:
    - Embedding model default: `all-MiniLM-L6-v2` (see `embeddings/embedder.py`).
    - Reranker default: `cross-encoder/ms-marco-MiniLM-L-6-v2` (see `reranker/cross_encoder.py`).
    - Ollama LLM defaults: `llama3.1` / `llama3:latest` as selectable in `streamlit_app.py` and `app.py`.

  - Run locally (development):
  ```powershell
  # Activate virtualenv (Windows example)
  (Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& .venv\Scripts\Activate.ps1)

  # Install deps
  pip install -r requirements.txt

  # Run Streamlit UI
  streamlit run streamlit_app.py

  # Run the CLI pipeline (index + query)
  python app.py --pdf path/to/file.pdf --query "What is the main topic?"
  ```

  - API and CLI contracts (current code):
    - `app.py` (CLI / library):
      - `index_pdf(pdf_path: str) -> None` — parse, chunk, dedupe, embed, index to vector store (`RAGPipeline.index_pdf`).
      - `answer(query: str, top_k: int = 20, rerank_top_k: int = 5, filters: Optional[Dict] = None) -> Dict` — returns `{query, answer, sources, metrics}`.
    - `streamlit_app.py` exposes an interactive UI that uses the same pipeline class (`RAGPipeline`) and supports uploading PDFs, model selection, and chat-style queries.

  - Vector DB and scaling notes:
    - The repo defaults to Qdrant (host: `localhost:6333`) when available; otherwise an in-memory index is used for quick demos (`retrieval/vector_search.py`).
    - To scale, replace `VectorSearch` with an adapter to FAISS, Milvus, or a managed vector DB.

  - Dockerization (suggested minimal Dockerfile):
    - Build image including Python, required wheels for `sentence-transformers`, `qdrant-client`, `redis`.
    - Run a stack: app container, Redis, Qdrant (or connect to managed services).

  - Testing & CI:
    - Unit tests: add pytest suites for `ingestion`, `embeddings`, `retrieval`, `reranker`.
    - Integration test: fixture PDF → `RAGPipeline.index_pdf` → `RAGPipeline.answer` asserting non-empty sources and metrics structure.

  - Notes on observability found in code:
    - `app.py` emits latency metrics (`retrieval_time_ms`, `rerank_time_ms`, `llm_response_time_ms`, `total_latency_ms`) returned in the API result and surfaced in the Streamlit UI.

  22. Quick Maintenance Checklist

  - Ensure `pdf_uploads/` exists in project root for CLI default behavior.
  - Confirm Ollama is installed or provide an LLM endpoint alternative in `RAGPipeline._generate_answer`.
  - If using Qdrant, ensure the service is running and accessible on configured host/port.

  -- End of PRD --
