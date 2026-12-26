import os
import logging
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
logging.getLogger("asyncio").setLevel(logging.CRITICAL)
import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "app_pro")]

st.set_page_config(page_title="AGESENSE AI", page_icon="🩺", layout="wide", initial_sidebar_state="expanded")

class _Halt(Exception):
    pass

def _local_stop():
    raise _Halt()

def run(rel):
    path = ROOT / rel
    real_cfg, real_stop = st.set_page_config, st.stop
    st.set_page_config = lambda *a, **k: None
    st.stop = _local_stop
    try:
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"),
             {"__name__": "__main__", "__file__": str(path)})
    except BaseException as e:
        if type(e).__name__ not in ("_Halt", "StopException"):
            raise
    finally:
        st.set_page_config, st.stop = real_cfg, real_stop

from themes import apply_theme, THEMES
from auth_simple import gate
from sidebar_ui import render_sidebar
from dashboard.home import render_overview

_c1, _c2 = st.columns([5, 1])
with _c2:
    _theme = st.selectbox("Design", list(THEMES), key="ui_theme", label_visibility="collapsed")
apply_theme(_theme)
with _c1:
    st.markdown('<div class="brand"><b>AGESENSE AI</b><span>Face, skin and health analysis</span></div>',
                unsafe_allow_html=True)

user = gate()
if not user:
    st.stop()

with st.sidebar:
    st.markdown("## AGESENSE AI")
    page = st.radio(
        "Navigation",
        ["Overview", "Face Analysis", "AI Assistant"],
        key="main_navigation"
    )

render_sidebar(user)

if page == "Overview":
    render_overview(user)
elif page == "Face Analysis":
    run("src/pages/1_Live_Multi_Face.py")
elif page == "AI Assistant":
    run("src/pages/2_AI_Assistant.py")
