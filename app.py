"""
Build and run an end-to-end RAG pipeline with observability.

Flow:
1. Parse PDF
2. Chunk + deduplicate
3. Embed and index
4. On query:
   - Hybrid retrieval
   - Rerank
   - Context compression
   - Send to Ollama

Returns:
- Final answer
- Source citations
- Stage latency metrics
"""

import argparse
import logging
import os
import re
import time
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

from context.compressor import compress_context
from embeddings.embedder import TextEmbedder
from ingestion.chunker import split_into_chunks
from ingestion.deduplicator import deduplicate_chunks
from ingestion.parser import parse_pdf
from reranker.cross_encoder import CrossEncoderReranker
from retrieval.hybrid import HybridRetriever

try:
    from ollama import chat
except Exception:  # pragma: no cover
    chat = None


LOGGER = logging.getLogger("rag_pipeline")
DEFAULT_PDF_UPLOADS_DIR = "pdf_uploads"

# ---------------------------------------------------------------------------
# Broad-query detection
# ---------------------------------------------------------------------------
_BROAD_QUERY_PATTERNS = re.compile(
    r"\b(summarize|summarise|summary|overview|all\s+tasks|what\s+are\s+the\s+tasks"
    r"|what\s+topics|topics\s+covered|explain\s+(the\s+)?document|what\s+is\s+this\s+about"
    r"|list\s+(all|every|the)\s+\w+|everything|entire|full\s+document"
    r"|important\s+points|key\s+(points|takeaways|deadlines)"
    r"|main\s+(points|topics|sections)|describe\s+(the\s+)?document)\b",
    re.IGNORECASE,
)


def _is_broad_query(query: str) -> bool:
    """Return True if the query is a broad/summary-style question."""
    return bool(_BROAD_QUERY_PATTERNS.search(query))


def _diversify_by_page(chunks: list, max_per_page: int = 3) -> list:
    """Re-order chunks so no single page/section dominates the context.

    Keeps chunk relevance order within each page but interleaves pages
    so the LLM sees content from across the document.
    """
    from collections import OrderedDict

    page_buckets: OrderedDict[int, list] = OrderedDict()
    for chunk in chunks:
        page = -1
        if isinstance(chunk, dict):
            meta = chunk.get("metadata", {})
            if isinstance(meta, dict):
                page = meta.get("page_num", meta.get("page", -1))
        page_buckets.setdefault(page, []).append(chunk)

    # Round-robin across pages, up to max_per_page from each
    diversified: list = []
    for _ in range(max_per_page):
        for page, bucket in page_buckets.items():
            if bucket:
                diversified.append(bucket.pop(0))

    return diversified


@dataclass
class LatencyMetrics:
    retrieval_time_ms: float = 0.0
    rerank_time_ms: float = 0.0
    llm_response_time_ms: float = 0.0
    total_latency_ms: float = 0.0


class RAGPipeline:
    def __init__(
        self,
        collection_name: str = "rag_scalex_collection",
        embedding_model: str = "all-MiniLM-L6-v2",
        reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        llm_model: str = "llama3.1",
    ):
        self.collection_name = collection_name
        self.embedder = TextEmbedder(model_name=embedding_model)
        self.reranker = CrossEncoderReranker(model_name=reranker_model)
        self.llm_model = llm_model
        self.hybrid_retriever: Optional[HybridRetriever] = None

    def index_pdf(self, pdf_path: str):
        """Parse, chunk, deduplicate, embed, and index a single PDF."""
        LOGGER.info("Indexing document: %s", pdf_path)

        parsed = parse_pdf(pdf_path)
        pages = parsed["pages"]

        chunks = split_into_chunks(pages)
        unique_chunks = deduplicate_chunks(chunks)

        texts = [chunk["text"] for chunk in unique_chunks]
        vectors = self.embedder.embed_texts(texts)
        embedded = [
            {
                "embedding": vectors[idx],
                "text": chunk["text"],
                "metadata": chunk["metadata"],
            }
            for idx, chunk in enumerate(unique_chunks)
        ]

        self.hybrid_retriever = HybridRetriever(
            chunks=unique_chunks,
            collection_name=self.collection_name,
            embed_query_fn=self.embedder.embed_query,
        )
        self.hybrid_retriever.vector_search.insert_embeddings(embedded)

        LOGGER.info(
            "Indexing completed: %s pages -> %s chunks -> %s unique chunks",
            len(pages),
            len(chunks),
            len(unique_chunks),
        )

    def _generate_answer(self, query: str, context: str) -> str:
        """Generate answer from local Ollama model or return fallback message."""
        if chat is None:
            return "Ollama package is not available. Install 'ollama' and ensure server is running."

        # Defensive validation: ensure strings
        if context is None:
            context = ""
        if not isinstance(context, str):
            context = str(context)
        if query is None or (isinstance(query, str) and not query.strip()):
            LOGGER.warning("Empty query passed to _generate_answer")
            return "No query provided."

        is_broad = _is_broad_query(query)

        prompt = (
            "You are an AI FAQ assistant.\n"
            "Answer ONLY using the provided document context below.\n"
            "Do NOT invent, assume, or add any information beyond what is explicitly stated in the context.\n"
            "Keep your answer concise, factual, and directly relevant to the question.\n"
        )
        if is_broad:
            prompt += (
                "The question asks for an overview, summary, or complete listing.\n"
                "Include EVERY major section, task, or topic found in the context.\n"
                "Do NOT omit any items — list all of them.\n"
            )
        prompt += (
            "If the answer is not present in the context, respond exactly with:\n"
            "'I could not find that information in the document.'\n"
            "\n"
            "Context:\n"
            f"{context}\n"
            "\n"
            "Question:\n"
            f"{query}\n"
            "\n"
            "Answer:"
        )

        # Log prompt preview and length for debugging
        try:
            preview = prompt[:1000].replace('\n', ' ') if prompt else ''
            LOGGER.debug("Final prompt preview: %s", preview)
            LOGGER.debug("Final prompt length: %d", len(prompt))
        except Exception:
            LOGGER.debug("Could not compute prompt preview/length")

        try:
            response = chat(
                model=self.llm_model,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:
            LOGGER.error("Ollama chat call failed: %s", exc)
            return f"LLM call failed: {exc}"

        # Support both newer ollama (attribute access) and older (dict access)
        try:
            return response.message.content
        except AttributeError:
            return response["message"]["content"]

    def answer(
        self,
        query: str,
        top_k: int = 20,
        rerank_top_k: int = 5,
        filters: Optional[Dict] = None,
    ) -> Dict:
        """Run retrieval, reranking, compression, and LLM answer generation with metrics."""
        if self.hybrid_retriever is None:
            raise RuntimeError("No index found. Call index_pdf() before answering queries.")

        # Boost retrieval breadth for broad / summary-style queries
        broad = _is_broad_query(query)
        if broad:
            top_k = max(top_k, 40)
            rerank_top_k = max(rerank_top_k, 12)
            LOGGER.info("Broad query detected — boosted top_k=%s, rerank_top_k=%s", top_k, rerank_top_k)

        metrics = LatencyMetrics()
        total_start = time.perf_counter()

        retrieval_start = time.perf_counter()
        candidates = self.hybrid_retriever.retrieve(query=query, top_k=top_k, filters=filters)
        metrics.retrieval_time_ms = (time.perf_counter() - retrieval_start) * 1000
        LOGGER.info("Retrieval completed in %.2f ms (%s candidates)", metrics.retrieval_time_ms, len(candidates))

        rerank_start = time.perf_counter()
        reranked = self.reranker.rerank(query=query, candidate_chunks=candidates, top_k=rerank_top_k)
        metrics.rerank_time_ms = (time.perf_counter() - rerank_start) * 1000
        LOGGER.info("Rerank completed in %.2f ms (%s chunks)", metrics.rerank_time_ms, len(reranked))
        LOGGER.info("Retrieved candidates: %s, Reranked chunks: %s", len(candidates), len(reranked))

        # Diversify reranked chunks for broad queries so multiple pages are represented
        if broad:
            reranked = _diversify_by_page(reranked, max_per_page=3)
            LOGGER.info("Post-diversification chunks: %s", len(reranked))

        # Safely extract text from reranked chunks
        valid_texts = []
        for chunk in reranked:
            text = ""
            if isinstance(chunk, dict):
                text = chunk.get("text") or chunk.get("content") or ""
            else:
                try:
                    text = str(chunk or "")
                except Exception:
                    text = ""
            if text and isinstance(text, str) and text.strip():
                valid_texts.append(text.strip())

        LOGGER.info("Valid reranked text chunks: %s", len(valid_texts))

        if not valid_texts:
            LOGGER.warning("No valid context extracted from reranked chunks")
            answer_text = "No relevant information was found in the indexed document."
            metrics.llm_response_time_ms = 0.0
            metrics.total_latency_ms = (time.perf_counter() - total_start) * 1000

            sources = [chunk.get("metadata", {}) for chunk in reranked]
            return {
                "query": query,
                "answer": answer_text,
                "sources": sources,
                "metrics": asdict(metrics),
            }

        # normalize for compressor — broader context budget for broad queries
        normalized_chunks = [{"text": t} for t in valid_texts]
        max_words = 2000 if broad else 1200
        context = compress_context(normalized_chunks, max_words=max_words) or ""

        LOGGER.info("Compressed context length: %s", len(context))

        llm_start = time.perf_counter()
        answer_text = self._generate_answer(query=query, context=context)
        metrics.llm_response_time_ms = (time.perf_counter() - llm_start) * 1000
        LOGGER.info("LLM completed in %.2f ms", metrics.llm_response_time_ms)

        metrics.total_latency_ms = (time.perf_counter() - total_start) * 1000
        LOGGER.info("Total latency: %.2f ms", metrics.total_latency_ms)

        sources = [chunk.get("metadata", {}) for chunk in reranked]

        return {
            "query": query,
            "answer": answer_text,
            "sources": sources,
            "metrics": asdict(metrics),
        }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the RAG ScaleX pipeline")
    parser.add_argument("--pdf", required=False, help="PDF filename in pdf_uploads or full path")
    parser.add_argument("--query", required=True, help="Query to answer")
    parser.add_argument("--collection", default="rag_scalex_collection", help="Vector collection name")
    parser.add_argument("--top-k", type=int, default=20, help="Number of candidates to retrieve")
    parser.add_argument("--rerank-top-k", type=int, default=5, help="Number of chunks after rerank")
    parser.add_argument("--llm-model", default="llama3.1", help="Ollama model name")
    return parser


def _resolve_pdf_path(pdf_arg: Optional[str]) -> str:
    """Resolve PDF path from explicit value or from default pdf_uploads folder."""
    uploads_dir = os.path.join(os.getcwd(), DEFAULT_PDF_UPLOADS_DIR)

    if pdf_arg:
        if os.path.isabs(pdf_arg):
            candidate = pdf_arg
        else:
            local_candidate = os.path.join(uploads_dir, pdf_arg)
            candidate = local_candidate if os.path.exists(local_candidate) else pdf_arg
        if not os.path.exists(candidate):
            raise FileNotFoundError(
                f"PDF not found: {candidate}. Place files in '{DEFAULT_PDF_UPLOADS_DIR}' or pass a valid --pdf path."
            )
        return candidate

    if not os.path.isdir(uploads_dir):
        raise FileNotFoundError(
            f"'{DEFAULT_PDF_UPLOADS_DIR}' folder not found in project root. "
            "Create it and add a PDF, or pass --pdf with a valid path."
        )

    pdf_files = sorted(
        [name for name in os.listdir(uploads_dir) if name.lower().endswith(".pdf")]
    )
    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in '{DEFAULT_PDF_UPLOADS_DIR}'. "
            "Add a PDF or pass --pdf with a valid path."
        )

    selected = os.path.join(uploads_dir, pdf_files[0])
    LOGGER.info("No --pdf provided. Using first PDF from %s: %s", DEFAULT_PDF_UPLOADS_DIR, pdf_files[0])
    return selected


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    args = build_arg_parser().parse_args()

    pdf_path = _resolve_pdf_path(args.pdf)

    pipeline = RAGPipeline(collection_name=args.collection, llm_model=args.llm_model)
    pipeline.index_pdf(pdf_path)
    result = pipeline.answer(query=args.query, top_k=args.top_k, rerank_top_k=args.rerank_top_k)

    LOGGER.info("Answer:\n%s", result["answer"])
    LOGGER.info("Sources: %s", result["sources"])
    LOGGER.info("Metrics: %s", result["metrics"])


if __name__ == "__main__":
    main()
