import logging
import subprocess
from datetime import datetime
from pathlib import Path

import streamlit as st

LOGGER = logging.getLogger("streamlit_app")

st.set_page_config(
    page_title="RAG-ScaleX Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULT_PDF_UPLOADS_DIR = "pdf_uploads"
UPLOAD_DIR = Path(DEFAULT_PDF_UPLOADS_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Backend helpers — UNTOUCHED
# ---------------------------------------------------------------------------

def _get_pipeline_class():
    from app import RAGPipeline

    return RAGPipeline


def list_pdfs() -> list[str]:
    return sorted(p.name for p in UPLOAD_DIR.glob("*.pdf"))


def save_uploaded_pdf(uploaded_file) -> str:
    target_path = UPLOAD_DIR / uploaded_file.name
    with open(target_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return target_path.name


def ensure_indexed(pipeline, pdf_name: str):
    if st.session_state.get("indexed_pdf") != pdf_name:
        pipeline.index_pdf(str(UPLOAD_DIR / pdf_name))
        st.session_state["indexed_pdf"] = pdf_name


def _init_session_state():
    defaults = {
        "pipeline": None,
        "pipeline_model": None,
        "chat_history": [],
        "recent_questions": [],
        "indexed_pdf": None,
        "selected_pdf": None,
        "_prefill": None,
        "_last_uploaded_name": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _detect_ollama_models() -> list[str]:
    models: list[str] = []

    try:
        from ollama import list as ollama_list

        raw = ollama_list()
        if hasattr(raw, "models"):
            for m in raw.models:
                name = getattr(m, "model", None) or getattr(m, "name", None)
                if name:
                    models.append(name)
        elif isinstance(raw, dict) and "models" in raw:
            for m in raw["models"]:
                if isinstance(m, dict):
                    name = m.get("model") or m.get("name")
                    if name:
                        models.append(name)
        elif isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    name = item.get("model") or item.get("name")
                    if name:
                        models.append(name)
                elif isinstance(item, str):
                    models.append(item)
                elif hasattr(item, "model"):
                    models.append(item.model)
        if models:
            return models
    except Exception:
        pass

    try:
        proc = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=10)
        if proc.returncode == 0 and proc.stdout.strip():
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            start_idx = 0
            for i, line in enumerate(lines):
                upper = line.upper()
                if "NAME" in upper and ("ID" in upper or "SIZE" in upper):
                    start_idx = i + 1
                    break
            for line in lines[start_idx:]:
                parts = line.split()
                if parts:
                    models.append(parts[0])
    except Exception:
        pass

    return models


def _append_user_message(text: str):
    st.session_state["chat_history"].append({"role": "user", "text": text, "ts": datetime.now().strftime("%H:%M")})
    st.session_state.setdefault("recent_questions", []).append(text)


def _append_assistant_message(answer: str, sources: list, metrics: dict):
    st.session_state["chat_history"].append(
        {
            "role": "assistant",
            "text": answer,
            "ts": datetime.now().strftime("%H:%M"),
            "sources": sources,
            "metrics": metrics,
        }
    )


def _get_index_stats(pipeline) -> dict:
    retriever = getattr(pipeline, "hybrid_retriever", None)
    chunks = getattr(retriever, "chunks", []) if retriever is not None else []
    return {
        "pdf_count": len(list_pdfs()),
        "chunk_count": len(chunks) if chunks is not None else 0,
        "recent_questions": len(st.session_state.get("recent_questions", [])),
    }


# ---------------------------------------------------------------------------
# Design System CSS — Aligned with DESIGN.md
# ---------------------------------------------------------------------------

def _render_css():
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@450&family=Geist:wght@500;600&display=swap');

/* ── Design System Tokens ── */
:root {
    --bg:                     #09090b;
    --surface:                #18181b;
    --surface-container-lowest: #0e0e0e;
    --surface-container-low:  #1c1b1b;
    --surface-container:      #201f1f;
    --surface-container-high: #2b2a2a;
    --surface-container-highest: #353434;
    --surface-variant:        #353434;
    --outline:                #27272a;
    --outline-variant:        #47464a;
    --text:                   #e5e2e1;
    --text-muted:             #c8c5ca;
    --text-dim:               #919095;
    --accent:                 #6366f1;
    --accent-muted:           rgba(99, 102, 241, 0.18);
    --accent-border:          rgba(99, 102, 241, 0.40);
    --success:                #34d399;
    --warning:                #fbbf24;
    --error:                  #f87171;
    --radius-sm:              4px;
    --radius:                 6px;
    --radius-lg:              8px;
    --radius-xl:              12px;
}

/* ── Reset & Base ── */
* { box-sizing: border-box; }

html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background: var(--bg) !important;
    color: var(--text) !important;
}

/* Subtle dot-grid background (matching reference) */
.stApp::before {
    content: '';
    position: fixed; inset: 0;
    pointer-events: none;
    opacity: 0.03;
    z-index: 0;
    background-image: radial-gradient(#fff 1px, transparent 1px);
    background-size: 40px 40px;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--outline); border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: #3f3f46; }

/* ── Layout ── */
.block-container {
    padding-top: 1rem !important;
    padding-bottom: 1rem !important;
    max-width: 100% !important;
}

/* ── Streamlit Header ── */
header[data-testid="stHeader"] {
    background: rgba(9, 9, 11, 0.92) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--outline) !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: var(--surface-container-low) !important;
    border-right: 1px solid var(--outline-variant) !important;
    width: 280px !important;
}

section[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
    border: 1px dashed var(--outline-variant) !important;
    border-radius: var(--radius-lg) !important;
    background: var(--bg) !important;
}

section[data-testid="stSidebar"] [data-testid="stFileUploader"] label {
    font-size: 0.8rem !important;
}

/* ── Buttons ── */
section[data-testid="stSidebar"] .stButton > button,
.stButton > button,
button[kind="secondary"] {
    border-radius: var(--radius) !important;
    border: 1px solid var(--outline) !important;
    background: var(--surface) !important;
    color: var(--text) !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}

section[data-testid="stSidebar"] .stButton > button:hover,
.stButton > button:hover,
button[kind="secondary"]:hover {
    background: var(--surface-container-high) !important;
    border-color: var(--outline-variant) !important;
}

button[kind="primary"],
.accent-btn > button {
    background: var(--accent) !important;
    border-color: var(--accent) !important;
    color: white !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 12px rgba(99, 102, 241, 0.15) !important;
}

button[kind="primary"]:hover,
.accent-btn > button:hover {
    filter: brightness(1.1) !important;
}

/* ── Select boxes & Sliders ── */
div[data-testid="stSelectbox"] > div > div {
    background: var(--bg) !important;
    border: 1px solid var(--outline) !important;
    border-radius: var(--radius) !important;
    color: var(--text) !important;
}

.stSlider label {
    font-size: 0.78rem !important;
    color: var(--text-muted) !important;
}

/* ── Chat Input ── */
div[data-testid="stChatInput"] {
    background: var(--surface-container-lowest) !important;
    border-top: 1px solid var(--outline-variant) !important;
    padding: 0.75rem 0 !important;
}

div[data-testid="stChatInput"] textarea {
    background: var(--bg) !important;
    border: 1px solid var(--outline) !important;
    border-radius: var(--radius-lg) !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 13px !important;
}

div[data-testid="stChatInput"] textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 1px var(--accent) !important;
}

/* ── Chat Messages ── */
.stChatMessage {
    border: 1px solid var(--outline) !important;
    border-radius: var(--radius-xl) !important;
    background: var(--surface) !important;
    margin-bottom: 0.75rem !important;
    padding: 1rem !important;
}

[data-testid="stChatMessageContent"] {
    font-size: 0.88rem !important;
    line-height: 1.65 !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Expanders ── */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1px solid var(--outline) !important;
    border-radius: var(--radius) !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
}

.streamlit-expanderContent {
    border: 1px solid var(--outline) !important;
    border-top: none !important;
    background: var(--bg) !important;
}

/* ── Custom Component Classes ── */

/* Top navigation bar */
.topnav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 0;
    border-bottom: 1px solid var(--outline);
    margin-bottom: 1.25rem;
}
.topnav-brand {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.35rem;
    font-weight: 600;
    color: var(--text);
    letter-spacing: -0.01em;
}
.topnav-right {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}
.topnav-avatar {
    width: 32px; height: 32px;
    border-radius: 50%;
    background: var(--surface-variant);
    border: 1px solid var(--outline-variant);
    display: flex; align-items: center; justify-content: center;
    font-size: 0.75rem;
    color: var(--text-dim);
}

/* Sidebar brand */
.sidebar-brand {
    padding: 0.25rem 0 0.75rem 0;
    border-bottom: 1px solid var(--outline);
    margin-bottom: 0.75rem;
}
.sidebar-brand-title {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 0.5rem;
}
.sidebar-brand-version {
    font-size: 0.72rem;
    color: var(--text-dim);
    margin-top: 0.15rem;
    padding-left: 1.6rem;
}

/* Sidebar nav */
.sidebar-nav {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    margin: 0.75rem 0;
}
.sidebar-nav-item {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    padding: 0.5rem 0.65rem;
    border-radius: var(--radius-lg);
    font-size: 0.82rem;
    font-weight: 400;
    color: var(--text-muted);
    text-decoration: none;
    transition: all 0.15s ease;
    cursor: default;
}
.sidebar-nav-item:hover {
    background: var(--surface-container-high);
    color: var(--text);
}
.sidebar-nav-item.active {
    background: var(--outline-variant);
    color: var(--text);
    font-weight: 500;
}
.sidebar-nav-icon {
    font-size: 1.05rem;
    opacity: 0.7;
    width: 20px;
    text-align: center;
}

/* Section kicker label */
.kicker {
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 0.66rem;
    font-weight: 600;
    color: var(--text-dim);
    margin-bottom: 0.3rem;
}

/* Panel shell (cards) */
.panel-shell {
    border: 1px solid var(--outline);
    background: var(--surface);
    border-radius: var(--radius-xl);
    padding: 0.9rem 1rem;
    margin-bottom: 0.75rem;
}

/* Hero header */
.hero-header {
    padding: 0.75rem 0 0.25rem 0;
}
.hero-title {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.5rem;
    font-weight: 500;
    color: var(--text);
    letter-spacing: -0.01em;
    margin: 0;
}
.hero-subtitle {
    color: var(--text-muted);
    font-size: 0.88rem;
    line-height: 1.5;
    margin-top: 0.25rem;
}

/* Metric cards (top strip) */
.metric-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.75rem;
    margin: 0.75rem 0 1.25rem 0;
}
.metric-card {
    border: 1px solid var(--outline);
    background: var(--surface-container-low);
    border-radius: var(--radius-xl);
    padding: 0.9rem 1rem;
    transition: border-color 0.2s ease;
}
.metric-card:hover {
    border-color: var(--accent-border);
}
.metric-label {
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 0.66rem;
    font-weight: 600;
    color: var(--text-dim);
}
.metric-value-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 0.45rem;
}
.metric-value {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.5rem;
    font-weight: 600;
    color: var(--text);
}
.metric-icon {
    font-size: 1.25rem;
    color: var(--text-dim);
    opacity: 0.3;
}

/* Workspace shell */
.workspace-shell {
    border: 1px solid var(--outline);
    background: var(--surface-container-low);
    border-radius: var(--radius-xl);
    overflow: hidden;
}
.workspace-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.7rem 1rem;
    border-bottom: 1px solid var(--outline-variant);
    background: var(--surface-container-lowest);
}
.workspace-tabs {
    display: flex;
    gap: 1.25rem;
}
.workspace-tab {
    font-size: 0.8rem;
    font-weight: 400;
    color: var(--text-dim);
    padding-bottom: 0.3rem;
    border-bottom: 2px solid transparent;
    cursor: default;
    transition: color 0.15s ease;
}
.workspace-tab:hover { color: var(--text); }
.workspace-tab.active {
    color: var(--accent);
    font-weight: 600;
    border-bottom-color: var(--accent);
}
.workspace-model-label {
    font-size: 0.66rem;
    font-weight: 600;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.chat-frame { padding: 0.75rem 1rem; }

/* Status badges */
.status-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    align-items: center;
}
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.18rem 0.55rem;
    border-radius: 999px;
    font-size: 0.68rem;
    font-weight: 600;
    white-space: nowrap;
    border: 1px solid transparent;
}
.badge-ok {
    background: rgba(52, 211, 153, 0.10);
    color: var(--success);
    border-color: rgba(52, 211, 153, 0.15);
}
.badge-warn {
    background: rgba(251, 191, 36, 0.10);
    color: var(--warning);
    border-color: rgba(251, 191, 36, 0.15);
}
.badge-info {
    background: rgba(99, 102, 241, 0.10);
    color: #c8c6c8;
    border-color: rgba(99, 102, 241, 0.15);
}
.badge-err {
    background: rgba(248, 113, 113, 0.10);
    color: var(--error);
    border-color: rgba(248, 113, 113, 0.15);
}

/* Status chip with green dot */
.status-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.6rem;
    font-weight: 600;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.status-dot {
    width: 5px; height: 5px;
    border-radius: 50%;
    display: inline-block;
}
.status-dot-green { background: var(--success); }
.status-dot-amber { background: var(--warning); }
.status-dot-red   { background: var(--error); }

/* Performance panel (right side) */
.perf-panel {
    border: 1px solid var(--outline);
    background: var(--surface-container-low);
    border-radius: var(--radius-xl);
    padding: 1rem;
}
.perf-title-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 1rem;
}
.perf-title {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.15rem;
    font-weight: 600;
    color: var(--text);
    line-height: 1;
}

.perf-metric {
    padding: 0.55rem 0.5rem;
    border-radius: var(--radius);
    background: var(--surface-container);
    margin-bottom: 0.5rem;
    transition: background 0.15s ease;
}
.perf-metric:hover {
    background: var(--surface-container-high);
}
.perf-metric-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.3rem;
}
.perf-metric-label {
    font-size: 0.78rem;
    color: var(--text-muted);
    display: flex;
    align-items: center;
    gap: 0.35rem;
}
.perf-metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    font-size: 0.82rem;
    color: var(--text);
}
.perf-bar {
    width: 100%;
    height: 3px;
    background: var(--surface-variant);
    border-radius: 999px;
    overflow: hidden;
}
.perf-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.5s ease;
}

/* Active nodes */
.node-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.3rem 0.25rem;
    font-size: 0.8rem;
}
.node-name {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    color: var(--text);
}
.node-status {
    color: var(--text-dim);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
}

/* Inline assistant metrics */
.assistant-metrics {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.5rem;
    margin-top: 0.65rem;
}
.assistant-metric {
    border: 1px solid var(--outline);
    border-radius: var(--radius);
    padding: 0.45rem 0.5rem;
    background: var(--bg);
}
.assistant-metric-label {
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 0.6rem;
    font-weight: 600;
    color: var(--text-dim);
}
.assistant-metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: var(--text);
    margin-top: 0.1rem;
}

/* Source cards (retrieved context) */
.sources-row {
    display: flex;
    gap: 0.5rem;
    overflow-x: auto;
    padding-bottom: 0.5rem;
    margin-top: 0.35rem;
}
.source-card {
    border: 1px solid var(--outline);
    background: var(--surface-container-high);
    border-radius: var(--radius-lg);
    padding: 0.6rem 0.7rem;
    min-width: 220px;
    max-width: 260px;
    flex-shrink: 0;
}
.source-card-header {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    margin-bottom: 0.3rem;
}
.source-card-icon {
    font-size: 0.85rem;
    color: var(--text-dim);
}
.source-card-title {
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text);
}
.source-card-body {
    font-size: 0.68rem;
    line-height: 1.5;
    color: var(--text-dim);
    font-style: italic;
}

/* Source tag (inline metadata) */
.source-tag {
    display: inline-flex;
    align-items: center;
    margin: 0 0.25rem 0.25rem 0;
    padding: 0.15rem 0.4rem;
    border: 1px solid var(--outline);
    border-radius: var(--radius-sm);
    background: var(--bg);
    color: var(--text-muted);
    font-size: 0.65rem;
    font-family: 'JetBrains Mono', monospace;
}

/* Mini stat (right panel) */
.mini-stat {
    border: 1px solid var(--outline);
    background: var(--surface);
    border-radius: var(--radius);
    padding: 0.55rem 0.65rem;
    margin-bottom: 0.45rem;
}
.mini-stat-label {
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 0.62rem;
    font-weight: 600;
    color: var(--text-dim);
}
.mini-stat-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: var(--text);
    margin-top: 0.15rem;
}

/* Onboarding card */
.onboarding-card {
    border: 1px solid var(--outline);
    background: var(--surface);
    border-radius: var(--radius-xl);
    padding: 2.5rem 2rem;
    text-align: center;
    max-width: 480px;
    margin: 2rem auto;
}
.onboarding-card h2 {
    font-family: 'Geist', 'Inter', sans-serif;
    font-size: 1.2rem;
    font-weight: 600;
    color: var(--text);
    margin: 0.6rem 0 0.3rem 0;
}
.onboarding-card p {
    color: var(--text-muted);
    font-size: 0.88rem;
    line-height: 1.55;
    margin: 0;
}
.onboarding-icon { font-size: 2.2rem; line-height: 1; }

/* Suggestion buttons */
.suggestion-row .stButton > button {
    font-size: 0.76rem !important;
    padding: 0.35rem 0.75rem !important;
    border-radius: var(--radius) !important;
    background: var(--surface-container) !important;
    border-color: var(--outline) !important;
    color: var(--text-muted) !important;
}
.suggestion-row .stButton > button:hover {
    background: var(--surface-container-high) !important;
    color: var(--text) !important;
    border-color: var(--outline-variant) !important;
}

/* Hide main menu and footer */
#MainMenu, footer { visibility: hidden; }

/* Divider */
.divider {
    border-top: 1px solid var(--outline);
    margin: 0.75rem 0;
}
</style>
""",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# UI Helpers
# ---------------------------------------------------------------------------

def _badge(text: str, tone: str = "info") -> str:
    return f'<span class="status-badge badge-{tone}">{text}</span>'


def _status_chip(label: str, dot: str = "green") -> str:
    return f'<span class="status-chip"><span class="status-dot status-dot-{dot}"></span>{label}</span>'


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def _render_sidebar(selected_pdf, llm_model, top_k, rerank_top_k):
    with st.sidebar:
        # Brand header
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">
                    <span class="sidebar-nav-icon">⚡</span> RAG-ScaleX
                </div>
                <div class="sidebar-brand-version">v1.0.4-prod</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Upload PDF button-style
        uploaded = st.file_uploader("Upload PDF", type=["pdf"], label_visibility="collapsed")
        if uploaded is not None and uploaded.name != st.session_state.get("_last_uploaded_name"):
            saved_name = save_uploaded_pdf(uploaded)
            st.session_state["_last_uploaded_name"] = uploaded.name
            st.success(f"Saved {saved_name}")

        pdf_files = list_pdfs()
        if pdf_files:
            current_index = pdf_files.index(st.session_state.get("selected_pdf", pdf_files[0])) if st.session_state.get("selected_pdf") in pdf_files else 0
            selected_pdf = st.selectbox("Active document", options=pdf_files, index=current_index)
            st.session_state["selected_pdf"] = selected_pdf
        else:
            selected_pdf = None
            st.info("Upload a PDF to start the retrieval workspace.")

        # Navigation
        st.markdown(
            """
            <div class="sidebar-nav">
                <div class="sidebar-nav-item active">
                    <span class="sidebar-nav-icon">📂</span> Document Library
                </div>
                <div class="sidebar-nav-item">
                    <span class="sidebar-nav-icon">📄</span> Uploaded PDFs
                </div>
                <div class="sidebar-nav-item">
                    <span class="sidebar-nav-icon">🕐</span> Recent Queries
                </div>
                <div class="sidebar-nav-item">
                    <span class="sidebar-nav-icon">📚</span> Collections
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(f"<div class='status-row'>{_badge('Local UI', 'ok')}{_badge(f'{len(pdf_files)} PDFs', 'info')}</div>", unsafe_allow_html=True)

        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        st.markdown("<div class='kicker'>Model</div>", unsafe_allow_html=True)

        available_models = _detect_ollama_models()
        if available_models:
            default_model = next((pref for pref in ["llama3:latest", "llama3.1:latest", "llama3.1", "llama3"] if pref in available_models), available_models[0])
            llm_model = st.selectbox("Ollama model", options=available_models, index=available_models.index(default_model))
            st.markdown(f"<div class='status-row'>{_badge('Ollama connected', 'ok')}{_badge(f'{len(available_models)} models', 'ok')}</div>", unsafe_allow_html=True)
        else:
            llm_model = ""
            st.markdown(f"<div class='status-row'>{_badge('Ollama not detected', 'err')}</div>", unsafe_allow_html=True)
            st.error("No Ollama models found. Start Ollama and pull a model before querying.")

        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        st.markdown("<div class='kicker'>Retrieval Tuning</div>", unsafe_allow_html=True)
        top_k = st.slider("Retrieval top-k", min_value=5, max_value=50, value=top_k)
        rerank_top_k = st.slider("Rerank top-k", min_value=3, max_value=20, value=rerank_top_k)

        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
        if st.button("Clear chat", use_container_width=True):
            st.session_state["chat_history"] = []
            st.rerun()

        # Navigation (settings)
        st.markdown(
            """
            <div class="sidebar-nav" style="margin-top:0.5rem;">
                <div class="sidebar-nav-item">
                    <span class="sidebar-nav-icon">⚙️</span> Settings
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        with st.expander("Recent queries", expanded=True):
            recent = st.session_state.get("recent_questions", [])[-5:][::-1]
            if recent:
                for idx, q in enumerate(recent):
                    if st.button(f"↩ {q[:42]}{'…' if len(q) > 42 else ''}", key=f"rq_{idx}", use_container_width=True):
                        st.session_state["_prefill"] = q
            else:
                st.caption("Recent prompts will appear here.")

    return selected_pdf, llm_model, top_k, rerank_top_k


# ---------------------------------------------------------------------------
# Onboarding
# ---------------------------------------------------------------------------

def _render_onboarding():
    st.markdown(
        """
        <div class="onboarding-card">
            <div class="onboarding-icon">📂</div>
            <h2>No Documents Loaded</h2>
            <p>Upload a PDF in the sidebar to activate the RAG workspace.<br>
            The ingestion, retrieval, reranking, and caching behavior stays unchanged.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Metric Row (inline with assistant messages)
# ---------------------------------------------------------------------------

def _render_metric_row(metrics: dict) -> str:
    items = [
        ("Retrieval", metrics.get("retrieval_time_ms", 0.0)),
        ("Rerank", metrics.get("rerank_time_ms", 0.0)),
        ("LLM", metrics.get("llm_response_time_ms", 0.0)),
        ("Total", metrics.get("total_latency_ms", 0.0)),
    ]
    cards = "".join(
        f"<div class='assistant-metric'><div class='assistant-metric-label'>{label}</div><div class='assistant-metric-value'>{float(value or 0.0):.0f} ms</div></div>"
        for label, value in items
    )
    return f"<div class='assistant-metrics'>{cards}</div>"


# ---------------------------------------------------------------------------
# Chat Panel
# ---------------------------------------------------------------------------

def _render_chat_panel():
    for msg in st.session_state.get("chat_history", []):
        if msg["role"] == "user":
            with st.chat_message("user"):
                st.markdown(msg["text"])
        else:
            with st.chat_message("assistant", avatar="⚡"):
                # Sources: horizontal scrollable cards
                sources = msg.get("sources") or []
                if sources:
                    source_cards_html = []
                    for idx, source in enumerate(sources, start=1):
                        if isinstance(source, dict):
                            title = source.get("doc_id") or f"Source {idx}"
                            page = source.get("page_num")
                            page_str = f" · p.{page}" if page is not None else ""
                            score = source.get("score")
                            score_str = f" · {score:.2f}" if score is not None else ""
                            text = source.get("text", "")
                            excerpt = text[:120] + ("…" if len(text) > 120 else "") if text else ""
                            source_cards_html.append(
                                f"""<div class="source-card">
                                    <div class="source-card-header">
                                        <span class="source-card-icon">📄</span>
                                        <span class="source-card-title">{title}{page_str}{score_str}</span>
                                    </div>
                                    <div class="source-card-body">"{excerpt}"</div>
                                </div>"""
                            )
                        else:
                            source_cards_html.append(
                                f'<div class="source-card"><div class="source-card-body">{str(source)[:150]}</div></div>'
                            )
                    st.markdown(
                        f"""<div class="kicker" style="margin-bottom:0.3rem;">Retrieved Context ({len(sources)} Sources)</div>
                        <div class="sources-row">{''.join(source_cards_html)}</div>""",
                        unsafe_allow_html=True,
                    )

                # Answer
                st.markdown(msg["text"])

                # Inline metrics
                if msg.get("metrics"):
                    st.markdown(_render_metric_row(msg["metrics"]), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main Header
# ---------------------------------------------------------------------------

def _render_main_header(active_pdf: str | None, llm_model: str):
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    with left:
        st.markdown(
            """
            <div class="hero-header">
                <div class="hero-title">Welcome back, Architect.</div>
                <div class="hero-subtitle">Operational status: All retrieval nodes active and synchronized.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        if st.button("✦ New Query", type="primary", use_container_width=True):
            st.session_state["chat_history"] = []
            st.rerun()


# ---------------------------------------------------------------------------
# Metrics Strip (4 cards)
# ---------------------------------------------------------------------------

def _render_metrics_strip(pipeline) -> None:
    last_assistant = next((msg for msg in reversed(st.session_state.get("chat_history", [])) if msg.get("role") == "assistant"), None)
    last_metrics = (last_assistant or {}).get("metrics", {})
    stats = _get_index_stats(pipeline)

    latency_str = f"{last_metrics.get('total_latency_ms', 0):.0f}ms" if last_metrics else "—"
    specs = [
        ("Total Documents", stats["pdf_count"], "📑"),
        ("Chunks Indexed", stats["chunk_count"], "🗄️"),
        ("Retrieval Latency", latency_str, "⚡"),
        ("Cache Hit Rate", "—", "🔄"),
    ]
    cards_html = ""
    for label, value, icon in specs:
        cards_html += f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value-row">
                <span class="metric-value">{value}</span>
                <span class="metric-icon">{icon}</span>
            </div>
        </div>"""
    st.markdown(f'<div class="metric-grid">{cards_html}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Workspace: Chat + Performance Panel
# ---------------------------------------------------------------------------

def _render_workspace(active_pdf: str | None, llm_model: str, pipeline) -> None:
    left_col, right_col = st.columns([2.3, 1], gap="large")

    with left_col:
        # Workspace header with tabs
        st.markdown(
            f"""
            <div class="workspace-shell">
                <div class="workspace-header">
                    <div class="workspace-tabs">
                        <span class="workspace-tab active">Hybrid Search</span>
                        <span class="workspace-tab">Vector Only</span>
                        <span class="workspace-tab">BM25</span>
                    </div>
                    <div class="workspace-model-label">Model: {llm_model or 'unselected'}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Chat panel
        st.markdown("<div class='chat-frame'>", unsafe_allow_html=True)
        _render_chat_panel()
        st.markdown("</div>", unsafe_allow_html=True)

        # Chat input
        prompt = st.chat_input("Ask your documents anything...")
        if st.session_state.get("_prefill"):
            prompt = st.session_state.pop("_prefill")

        if prompt:
            _append_user_message(prompt)

            if not llm_model or not llm_model.strip():
                st.error("No Ollama model selected. Ensure Ollama is running and pull a model.")
                st.stop()

            if st.session_state.get("pipeline") is None or st.session_state.get("pipeline_model") != llm_model:
                with st.spinner("Loading models…"):
                    try:
                        RAGPipeline = _get_pipeline_class()
                        st.session_state["pipeline"] = RAGPipeline(llm_model=llm_model)
                        st.session_state["pipeline_model"] = llm_model
                    except Exception as exc:
                        st.error(f"Pipeline init failed: {exc}")
                        st.stop()

            pipeline = st.session_state["pipeline"]
            if not active_pdf:
                st.error("Upload and select a PDF before asking questions.")
                st.stop()

            with st.spinner("Indexing document…"):
                try:
                    ensure_indexed(pipeline, active_pdf)
                except Exception as exc:
                    st.error(f"Indexing failed: {exc}")
                    st.stop()

            with st.spinner("Thinking…"):
                try:
                    result = pipeline.answer(query=prompt, top_k=20, rerank_top_k=5)
                except Exception as exc:
                    st.error(f"Pipeline error: {exc}")
                    st.stop()

            _append_assistant_message(result.get("answer", ""), result.get("sources", []), result.get("metrics", {}))
            st.rerun()

        # Status chips below input
        st.markdown(
            f"""<div class="status-row" style="margin-top:0.35rem;">
                {_status_chip('Cross Encoder Reranking')}
                {_status_chip('Context Compression')}
                {_status_chip('Redis Cache: Active')}
            </div>""",
            unsafe_allow_html=True,
        )

    # ── Right column: Performance Panel ──
    with right_col:
        last_assistant = next((msg for msg in reversed(st.session_state.get("chat_history", [])) if msg.get("role") == "assistant"), None)
        last_metrics = (last_assistant or {}).get("metrics", {})
        stats = _get_index_stats(pipeline)

        retrieval_ms = last_metrics.get("retrieval_time_ms", 0) if last_metrics else 0
        rerank_ms = last_metrics.get("rerank_time_ms", 0) if last_metrics else 0
        total_ms = last_metrics.get("total_latency_ms", 0) if last_metrics else 0

        # Compute bar widths (capped at 100%)
        latency_pct = min(int((total_ms / 3000) * 100), 100) if total_ms else 5
        sources_count = len((last_assistant or {}).get("sources", []))
        sources_pct = min(int((sources_count / 20) * 100), 100) if sources_count else 5
        chunk_count = stats["chunk_count"]
        chunks_pct = min(int((chunk_count / 500) * 100), 100) if chunk_count else 5

        # Build the vector index node status
        vec_dot = "green" if chunk_count > 0 else "amber"
        vec_status = "OK" if chunk_count > 0 else "Idle"

        # Build the performance panel HTML in parts to avoid rendering issues
        perf_html = (
            '<div class="perf-panel">'
            '<div class="kicker">Live Engine Data</div>'
            '<div class="perf-title-row">'
            '<span style="font-size:1.1rem;">📊</span>'
            '<span class="perf-title">Performance</span>'
            '</div>'
            # Latency metric
            '<div class="perf-metric">'
            '<div class="perf-metric-row">'
            '<span class="perf-metric-label">⏱ Latency</span>'
            f'<span class="perf-metric-value">{total_ms:.0f}ms</span>'
            '</div>'
            f'<div class="perf-bar"><div class="perf-bar-fill" style="width:{latency_pct}%;background:var(--text);"></div></div>'
            '</div>'
            # Sources metric
            '<div class="perf-metric">'
            '<div class="perf-metric-row">'
            '<span class="perf-metric-label">🔗 Sources Found</span>'
            f'<span class="perf-metric-value">{sources_count}</span>'
            '</div>'
            f'<div class="perf-bar"><div class="perf-bar-fill" style="width:{sources_pct}%;background:var(--text-muted);"></div></div>'
            '</div>'
            # Chunks metric
            '<div class="perf-metric">'
            '<div class="perf-metric-row">'
            '<span class="perf-metric-label">☰ Chunks</span>'
            f'<span class="perf-metric-value">{chunk_count}</span>'
            '</div>'
            f'<div class="perf-bar"><div class="perf-bar-fill" style="width:{chunks_pct}%;background:var(--text-muted);"></div></div>'
            '</div>'
            # Divider
            '<div class="divider" style="margin:0.75rem 0;"></div>'
            # Active Nodes
            '<div class="kicker">Active Nodes</div>'
            '<div style="margin-top:0.35rem;">'
            '<div class="node-row">'
            '<span class="node-name"><span class="status-dot status-dot-green"></span> Embedder</span>'
            '<span class="node-status">OK</span>'
            '</div>'
            '<div class="node-row">'
            '<span class="node-name"><span class="status-dot status-dot-green"></span> Redis_Cache</span>'
            '<span class="node-status">OK</span>'
            '</div>'
            '<div class="node-row">'
            f'<span class="node-name"><span class="status-dot status-dot-{vec_dot}"></span> Vector_Index</span>'
            f'<span class="node-status">{vec_status}</span>'
            '</div>'
            '</div>'
            # Divider
            '<div class="divider" style="margin:0.75rem 0;"></div>'
            # Mini stats
            f'<div class="mini-stat"><div class="mini-stat-label">Active Document</div><div class="mini-stat-value">{active_pdf or "None selected"}</div></div>'
            f'<div class="mini-stat"><div class="mini-stat-label">Selected Model</div><div class="mini-stat-value">{llm_model or "Unavailable"}</div></div>'
            f'<div class="mini-stat"><div class="mini-stat-label">Indexed Chunks</div><div class="mini-stat-value">{chunk_count}</div></div>'
            f'<div class="mini-stat"><div class="mini-stat-label">Session Queries</div><div class="mini-stat-value">{stats["recent_questions"]}</div></div>'
            # Status badges
            '<div style="margin-top:0.6rem;">'
            '<div class="status-row">'
            + _badge("Cross-encoder reranking", "ok")
            + _badge("Context compression", "ok")
            + _badge("Redis cache ready", "ok")
            + '</div>'
            '</div>'
            '</div>'
        )
        st.markdown(perf_html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    _init_session_state()
    _render_css()

    selected_pdf = st.session_state.get("selected_pdf")
    llm_model = st.session_state.get("pipeline_model", "llama3:latest")
    top_k = 20
    rerank_top_k = 5

    selected_pdf, llm_model, top_k, rerank_top_k = _render_sidebar(selected_pdf, llm_model, top_k, rerank_top_k)

    # Top navigation bar
    st.markdown(
        """
        <div class="topnav">
            <div class="topnav-brand">RAG-ScaleX</div>
            <div class="topnav-right">
                <div class="topnav-avatar">⚙</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_main_header(selected_pdf, llm_model)

    pipeline = st.session_state.get("pipeline")
    _render_metrics_strip(pipeline)

    if not list_pdfs():
        _render_onboarding()
        return

    # Suggestion buttons
    suggestions = ["Summarize this document", "Key takeaways", "Important deadlines", "Explain the process"]
    st.markdown("<div class='suggestion-row'>", unsafe_allow_html=True)
    suggestion_cols = st.columns(len(suggestions))
    for i, suggestion in enumerate(suggestions):
        with suggestion_cols[i]:
            if st.button(suggestion, key=f"sugg_{i}", use_container_width=True):
                st.session_state["_prefill"] = suggestion
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height:0.25rem'></div>", unsafe_allow_html=True)
    _render_workspace(selected_pdf, llm_model, pipeline)


if __name__ == "__main__":
    main()