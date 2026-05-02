# RAG ScaleX

<p align="center">
	<img src="https://readme-typing-svg.demolab.com/?font=Inter&size=20&duration=2800&pause=900&center=true&vCenter=true&width=780&lines=Parse+PDFs;Chunk+%2B+Deduplicate;Hybrid+Retrieve+%2B+Rerank;Compress+Context;Generate+Grounded+Answers" alt="Animated pipeline summary" />
</p>

<p align="center">
	<img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" />
	<img src="https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit UI" />
	<img src="https://img.shields.io/badge/Ollama-Local%20LLM-000000?logo=ollama&logoColor=white" alt="Ollama Local LLM" />
	<img src="https://img.shields.io/badge/Qdrant-Vector%20Store-DC382D?logo=qdrant&logoColor=white" alt="Qdrant Vector Store" />
	<img src="https://img.shields.io/badge/RAG-Hybrid%20Pipeline-0A66C2" alt="Hybrid RAG Pipeline" />
</p>

<p align="center">
	Local-first Retrieval-Augmented Generation over PDFs with hybrid retrieval, reranking, context compression, and end-to-end latency visibility.
</p>

## What It Does

RAG ScaleX turns a PDF into a grounded question-answering system in two phases:

1. It indexes the document by parsing pages, chunking the text, removing exact duplicates, embedding the chunks, and storing them in a hybrid retriever.
2. It answers a query by retrieving candidates with BM25 plus vector search, fusing the results with RRF, reranking them with a cross-encoder, compressing the context, and sending the final prompt to a local Ollama model.

The result includes the answer, source metadata, and stage-level latency metrics.

## Pipeline Map

```mermaid
flowchart LR
		A[PDF input] --> B[Parse pages]
		B --> C[Chunk text]
		C --> D[Deduplicate]
		D --> E[Embed chunks]
		E --> F[Hybrid index]
		F --> G[Query]
		G --> H[BM25 search]
		G --> I[Vector search]
		H --> J[RRF fusion]
		I --> J
		J --> K[Cross-encoder rerank]
		K --> L[Context compression]
		L --> M[Ollama answer]
		M --> N[Answer + sources + metrics]
```

## End-to-End Logic

### 1. Indexing

The `RAGPipeline.index_pdf()` flow in [app.py](app.py) performs the full document build:

- `parse_pdf()` extracts page text and page-level metadata such as `doc_id` and `page_num`.
- `split_into_chunks()` creates chunk records with chunk metadata.
- `deduplicate_chunks()` removes exact duplicates using SHA-256 matching.
- `TextEmbedder.embed_texts()` converts chunk text into vectors.
- `HybridRetriever(...)` receives the unique chunks and the query embedding function.
- `VectorSearch.insert_embeddings()` stores the embedded chunks in Qdrant when available, otherwise it keeps an in-memory fallback index.

### 2. Querying

The `RAGPipeline.answer()` flow does the retrieval and generation work:

- It rejects requests if no PDF has been indexed yet.
- It retrieves candidates with hybrid search:
	- BM25 lexical search
	- vector search with the query embedding
	- reciprocal rank fusion to combine both lists
- It reranks the candidates with `CrossEncoderReranker`.
- It compresses the reranked context to keep the final prompt small and grounded.
- It calls Ollama for the final answer.

### 3. Output

Every response returns:

- `answer`: the generated answer text
- `sources`: metadata from the reranked chunks
- `metrics`: latency timings for retrieval, rerank, LLM response, and total runtime

## Why This Design Works

- Hybrid retrieval balances exact keyword matches with semantic matching.
- RRF fusion avoids over-trusting a single retrieval strategy.
- Cross-encoder reranking sharpens the final evidence set before generation.
- Context compression keeps prompts focused and reduces noise.
- Local Ollama generation keeps the workflow self-contained.
- Qdrant fallback to in-memory cosine search keeps the app usable even without a running vector service.

## Observability

The pipeline records and surfaces these metrics on every query:

- `retrieval_time_ms`
- `rerank_time_ms`
- `llm_response_time_ms`
- `total_latency_ms`

These values are returned in the response object and emitted through the app logger.

## Run the CLI

```bash
python app.py --query "What is this document about?"
```

By default, the CLI reads PDFs from the project-level `pdf_uploads` folder and uses the first `.pdf` file it finds.

To target a specific file inside `pdf_uploads`:

```bash
python app.py --pdf my_file.pdf --query "What is this document about?"
```

You can also pass a full PDF path:

```bash
python app.py --pdf D:/data/my_file.pdf --query "What is this document about?"
```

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
