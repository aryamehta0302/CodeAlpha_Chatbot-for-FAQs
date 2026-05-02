import os
import sys
from pathlib import Path

import streamlit as st


st.set_page_config(page_title="RAG ScaleX UI", page_icon="📄", layout="wide")

# ---------------------------------------------------------------------------
# Lazy import of the heavy pipeline module.
# By deferring the import until the user actually clicks "Run", the Streamlit
# script can render the UI immediately instead of blocking for 20-30 seconds
# while sentence-transformers / torch are loaded.
# ---------------------------------------------------------------------------

DEFAULT_PDF_UPLOADS_DIR = "pdf_uploads"
UPLOAD_DIR = Path(DEFAULT_PDF_UPLOADS_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _get_pipeline_class():
    """Import RAGPipeline lazily to avoid slow startup."""
    from app import RAGPipeline
    return RAGPipeline


def list_pdfs() -> list[str]:
    return sorted([p.name for p in UPLOAD_DIR.glob("*.pdf")])


def save_uploaded_pdf(uploaded_file) -> str:
    target_path = UPLOAD_DIR / uploaded_file.name
    with open(target_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return target_path.name


def ensure_indexed(pipeline, pdf_name: str):
    if st.session_state.get("indexed_pdf") != pdf_name:
        pipeline.index_pdf(str(UPLOAD_DIR / pdf_name))
        st.session_state["indexed_pdf"] = pdf_name


def main():
    st.title("RAG ScaleX")
    st.caption("Ask questions over PDFs using your integrated RAG pipeline.")

    with st.sidebar:
        st.header("Document")
        uploaded = st.file_uploader("Upload PDF", type=["pdf"])
        if uploaded is not None:
            saved_name = save_uploaded_pdf(uploaded)
            st.success(f"Uploaded: {saved_name}")

        pdf_files = list_pdfs()
        if not pdf_files:
            st.info("No PDFs found in pdf_uploads. Upload one to continue.")
            st.stop()

        selected_pdf = st.selectbox("Choose PDF", options=pdf_files)
        llm_model = st.selectbox(
            "Ollama model",
            options=["llama3", "phi3:mini", "llama3.1"],
            index=0,
        )
        top_k = st.slider("Retrieval top-k", min_value=5, max_value=30, value=20)
        rerank_top_k = st.slider("Rerank top-k", min_value=3, max_value=10, value=5)

    st.subheader("Ask a question")
    question = st.text_input(
        "Question", value="Give a short summary of this document."
    )

    if st.button("Run", type="primary"):
        # Build or reuse pipeline for the selected model (lazy init)
        if (
            st.session_state.get("pipeline") is None
            or st.session_state.get("pipeline_model") != llm_model
        ):
            with st.spinner("Loading models (first run may take a minute)..."):
                try:
                    RAGPipeline = _get_pipeline_class()
                    st.session_state["pipeline"] = RAGPipeline(llm_model=llm_model)
                    st.session_state["pipeline_model"] = llm_model
                except Exception as exc:
                    st.error(f"Failed to initialize pipeline: {exc}")
                    st.stop()

        pipeline = st.session_state["pipeline"]

        with st.spinner("Indexing and generating answer..."):
            try:
                ensure_indexed(pipeline, selected_pdf)
                result = pipeline.answer(
                    query=question, top_k=top_k, rerank_top_k=rerank_top_k
                )
            except Exception as exc:
                st.error(f"Failed to run pipeline: {exc}")
                st.stop()

        st.success("Done")

        st.subheader("Answer")
        st.write(result["answer"])

        st.subheader("Latency Metrics")
        metrics = result.get("metrics", {})
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Retrieval (ms)", f"{metrics.get('retrieval_time_ms', 0):.2f}")
        col2.metric("Rerank (ms)", f"{metrics.get('rerank_time_ms', 0):.2f}")
        col3.metric("LLM (ms)", f"{metrics.get('llm_response_time_ms', 0):.2f}")
        col4.metric("Total (ms)", f"{metrics.get('total_latency_ms', 0):.2f}")

        st.subheader("Sources")
        for src in result.get("sources", []):
            st.write(src)


if __name__ == "__main__":
    main()
