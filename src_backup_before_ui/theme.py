"""Light / dark mode switch for FaceInsight AI (CSS variables)."""
import streamlit as st

PALETTES = {
    "light": {"bg": "#F3F7FA", "side": "#FFFFFF", "card": "#FFFFFF", "border": "#E2E8F0",
              "text": "#0B1F3A", "text2": "#334155", "muted": "#64748B",
              "barbg": "#E8EEF4", "input": "#F0F2F6"},
    "dark":  {"bg": "#0B1220", "side": "#0F172A", "card": "#131C2E", "border": "#243049",
              "text": "#E6EDF7", "text2": "#CBD5E1", "muted": "#94A3B8",
              "barbg": "#243049", "input": "#0F172A"},
}

BODY = """
.stApp {background: var(--bg) !important;}
[data-testid="stHeader"] {background: transparent !important;}
[data-testid="stSidebar"] {background: var(--side) !important; border-right: 1px solid var(--border) !important;}

/* text */
.stApp :is(h1,h2,h3,h4) {color: var(--text);}
[data-testid="stMarkdownContainer"] :is(p:not(.note), li) {color: var(--text);}
[data-testid="stWidgetLabel"] p, label p {color: var(--text) !important;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {color: var(--muted) !important;}

/* custom cards */
.card {background: var(--card) !important; border-color: var(--border) !important;}
.kpi-value, .step-title, .tone, .gauge-in b {color: var(--text) !important;}
.kpi-label, .kpi-sub, .step-text, .gauge-in span, .note {color: var(--muted) !important;}
.bar-head {color: var(--text2) !important;}
.bar-bg {background: var(--barbg) !important;}
.gauge-in {background: var(--card) !important;}
.swatch {border-color: var(--card) !important;}

/* inputs */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div {background: var(--input) !important; border-color: var(--border) !important;}
.stApp input, .stApp textarea, [data-baseweb="select"] * {
  color: var(--text) !important; -webkit-text-fill-color: var(--text) !important;}
[data-testid="stFileUploaderDropzone"] {background: var(--input) !important; border-color: var(--border) !important;}
[data-testid="stFileUploaderDropzone"] :is(div, span, small) {color: var(--muted) !important;}

/* tabs, expanders, buttons */
[data-baseweb="tab"] p {color: var(--muted) !important;}
[data-baseweb="tab"][aria-selected="true"] p {color: var(--text) !important;}
[data-testid="stExpander"] {background: var(--card) !important; border-color: var(--border) !important;}
[data-testid="stExpander"] summary * {color: var(--text) !important;}
[data-testid="stSidebar"] hr {border-color: var(--border) !important;}
.stButton > button, [data-testid="stDownloadButton"] > button {
  background: var(--card) !important; color: var(--text) !important; border: 1px solid var(--border) !important;}
"""

DARK_EXTRA = """
[data-testid="stAlert"] {background: var(--card) !important; border: 1px solid var(--border) !important;}
"""


def _css(mode: str) -> str:
    variables = ":root{" + "".join(f"--{k}:{v};" for k, v in PALETTES[mode].items()) + "}"
    extra = DARK_EXTRA if mode == "dark" else ""
    return f"<style>{variables}{BODY}{extra}</style>"


def theme_toggle():
    """Call inside `with st.sidebar:` in main.py, after the main CSS has been injected."""
    st.toggle("Dark mode", key="dark_mode")
    mode = "dark" if st.session_state.get("dark_mode") else "light"
    st.markdown(_css(mode), unsafe_allow_html=True)