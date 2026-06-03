
# RAG ScaleX

RAG ScaleX is a local-first Retrieval-Augmented Generation (RAG) system that converts PDFs into a grounded, explainable question-answering service. It combines lexical and semantic retrieval, reciprocal-rank fusion, cross-encoder reranking, and context compression to produce concise, source-backed answers with per-stage latency observability.

![pipeline](https://readme-typing-svg.demolab.com/?font=Inter&size=18&duration=2600&pause=800&center=true&vCenter=true&width=780&lines=Parse+%2F+Chunk+%2F+Dedup;Index+%2F+Embed;Hybrid+Retrieve+%2B+Rerank;Compress+Context;Local+LLM+Answer)

**Key goals**
- Local-first: run retrieval and generation on a developer machine.
- Grounded answers: include source snippets and metadata for traceability.
- Modular design: swap components (vector store, embedder, reranker, LLM).
- Observability: measure and return per-stage latency for performance tuning.

## Repository layout and component responsibilities

- `app.py` — CLI and core pipeline orchestrator. Indexes PDFs and answers queries.
- `streamlit_app.py` — lightweight Streamlit-based UI for interactive usage.
- `pdf_uploads/` — default location for source PDF files used by the CLI and UI.
- `cache/redis_cache.py` — optional caching layer (e.g., for embeddings or model responses).
- `context/` — context handling utilities:
	- `compressor.py` — compresses and summarizes evidence to fit prompt budgets.
	- `mmr.py` — Maximal Marginal Relevance utilities used for redundancy reduction.
- `embeddings/embedder.py` — wrappers for text embedding providers.
- `ingestion/` — PDF ingestion helpers:
	- `parser.py` — extracts text + page metadata from PDFs.
	- `chunker.py` — splits page text into overlapping chunks with metadata.
	- `deduplicator.py` — canonicalizes and drops exact-duplicate chunks.
- `retrieval/` — retrieval implementations:
	- `bm25.py` — lexical BM25-based search over chunk text.
	- `vector_search.py` — vector index and search (Qdrant or in-memory fallback).
	- `hybrid.py` — combines BM25 + vector results and exposes a unified API.
	- `rrf.py` — Reciprocal Rank Fusion implementation for list fusion.
- `reranker/cross_encoder.py` — cross-encoder model wrapper for fine-grained reranking.
- `evaluation/ragas_eval.py` — evaluation harness and metrics for benchmarking.

## High-level pipeline (two phases)

1) Indexing (preprocessing)
	- Parse PDF pages and extract text + metadata (`doc_id`, `page_num`, offsets).
	- Chunk text into overlapping segments to preserve local context.
	- Deduplicate chunk texts (SHA-256 fingerprinting) to avoid redundant embeddings.
	- Create embeddings for unique chunks via `embeddings.embedder`.
	- Store chunks and vectors in a hybrid index (BM25 + vector store).

2) Querying (runtime)
	- Receive user query and embed it using the same embedder.
	- Retrieve two ranked candidate lists:
		- BM25 lexical results (fast and precise for keywords)
		- Vector similarity results (semantic matching)
	- Fuse results with Reciprocal Rank Fusion (RRF) to combine strengths.
	- Rerank the fused set with a cross-encoder for high-precision ordering.
	- Compress the top-k evidence (using `context/compressor.py`) to respect token budgets.
	- Build a grounded prompt including compressed evidence and source attributions.
	- Send the prompt to a local LLM (Ollama by default) and return:
		- `answer`: final generated text
		- `sources`: list of chunk metadata (document, page, offsets, score)
		- `metrics`: timings for retrieval, rerank, compression, LLM response, and total time

## Detailed data flow

1. PDF -> `ingestion.parser` -> pages
2. pages -> `ingestion.chunker` -> chunks with metadata
3. chunks -> `ingestion.deduplicator` -> unique chunks
4. unique chunks -> `embeddings.embedder` -> vectors
5. chunks + vectors -> `retrieval.vector_search` and `retrieval.bm25` -> indexes
6. user query -> embed -> `hybrid.retrieval` -> BM25 + vector lists
7. lists -> `rrf` -> fused list -> `reranker.cross_encoder` -> final ranked list
8. top results -> `context.compressor` -> prompt -> LLM

## Configuration & environment

- Python: 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

- Optional services:
	- Qdrant (recommended for large collections). If not present, the app falls back to an in-memory vector index.
	- Ollama or any local LLM endpoint. The code expects a local Ollama-compatible API; you can replace the call with another LLM adapter.

Environment variables (optional):
- `QDRANT_URL` — vector DB endpoint
- `OLLAMA_URL` — local LLM endpoint

## How to run

CLI (index then query):

```bash
# Index (implicit when answering if collection missing)
python app.py --pdf my_doc.pdf --collection rag_scalex_collection

# Query an indexed collection
python app.py --query "What is the document about?" --collection rag_scalex_collection
```

Streamlit UI (interactive):

```bash
streamlit run streamlit_app.py
```

The UI supports uploading PDFs into `pdf_uploads/`, selecting models and tuning retrieval parameters.

## Extending the system

- Swap the embedder: implement a new wrapper in `embeddings/embedder.py`.
- Add another vector store: implement the same `vector_search` interface and wire it into the hybrid retriever.
- Replace the reranker: implement a new cross-encoder wrapper in `reranker/` (must accept a list of (text, metadata) and return scores).

## Testing and evaluation

- Use `evaluation/ragas_eval.py` to run retrieval and generation experiments, measure precision/recall and groundedness.
- Unit tests should target `ingestion.*`, `retrieval.*`, and `reranker.*` for deterministic behavior.

## Observability and debugging

- Every query returns a `metrics` dict with stage-level timing. Use this to identify hot spots (retrieval vs rerank vs LLM).
- Log level can be increased to see intermediate candidate lists and compressed prompts.

## Troubleshooting

- No embeddings / empty results: confirm the collection was indexed and the embedder service is reachable.
- Slow reranking: reduce `--rerank-top-k` or use a smaller cross-encoder model for faster inference.
- Qdrant unavailable: the code falls back to an in-memory vector index but will be slower and memory bound.

## Contributing

- Fork, create a feature branch, and open a PR. Focused changes that add or replace pluggable components are welcome.

## Files to inspect first

- [app.py](app.py) — pipeline entrypoints and CLI
- [streamlit_app.py](streamlit_app.py) — UI wiring
- [ingestion/parser.py](ingestion/parser.py) — PDF parsing
- [ingestion/chunker.py](ingestion/chunker.py) — chunking strategy
- [retrieval/hybrid.py](retrieval/hybrid.py) — how BM25 + vector lists are fused

---
If you'd like, I can also:
- Add an architecture diagram file with a rendered SVG.
- Generate a short developer guide focused on adding new embedder/vector-store integrations.
- Create a `docs/` folder and split this README into separate, navigable pages.

---
Last updated: May 21, 2026

Common options:

- `--collection rag_scalex_collection`
- `--top-k 20`
- `--rerank-top-k 5`
- `--llm-model llama3.1`

## Run the Streamlit UI

```bash
streamlit run streamlit_app.py
```

The UI lets you:

- Upload PDFs into `pdf_uploads`
- Select an existing PDF
- Choose the Ollama model
- Tune retrieval and rerank depth
- View the answer, sources, and latency cards

## Runtime Notes

- Qdrant is optional. If it is unavailable, vector search falls back to in-memory cosine similarity.
- Ollama must be installed and running locally for model responses.
- The Streamlit app lazily imports the heavy pipeline so the UI loads quickly.

## Files To Know

- [app.py](app.py)
- [streamlit_app.py](streamlit_app.py)
- [RAG_WORKFLOW.mmd](RAG_WORKFLOW.mmd)
- [INTEGRATION_UPDATES.md](INTEGRATION_UPDATES.md)
