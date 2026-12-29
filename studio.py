import os
import logging
os.environ.setdefault("HF_HUB_OFFLINE", "0")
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

from themes import apply_theme
from auth_simple import gate
from sidebar_ui import render_sidebar
from dashboard.home import render_overview
from chat_widget import render_floating_chat

def _set_page(page_name):
    st.session_state["main_navigation"] = page_name

apply_theme("Clean medical")

user = gate()
if not user:
    st.stop()

with st.sidebar:
    st.markdown("## :material/face_retouching_natural: AGESENSE AI")
    if "main_navigation" not in st.session_state:
        st.session_state["main_navigation"] = "Overview"
    page = st.session_state["main_navigation"]
    st.button(
        ":material/dashboard: Overview",
        key="nav_overview",
        type="primary" if page == "Overview" else "secondary",
        on_click=_set_page,
        args=("Overview",),
        use_container_width=True,
    )
    st.button(
        ":material/face: Face Analysis",
        key="nav_face",
        type="primary" if page == "Face Analysis" else "secondary",
        on_click=_set_page,
        args=("Face Analysis",),
        use_container_width=True,
    )
    st.button(
        ":material/monitoring: Analytics",
        key="nav_analytics",
        type="primary" if page == "Analytics" else "secondary",
        on_click=_set_page,
        args=("Analytics",),
        use_container_width=True,
    )
    st.button(
        ":material/chat: AI Assistant",
        key="nav_chat",
        type="primary" if page == "AI Assistant" else "secondary",
        on_click=_set_page,
        args=("AI Assistant",),
        use_container_width=True,
    )
    st.button(
        ":material/history: Scan History",
        key="nav_history",
        type="primary" if page == "Scan History" else "secondary",
        on_click=_set_page,
        args=("Scan History",),
        use_container_width=True,
    )
    st.button(
        ":material/person: Profile",
        key="nav_profile",
        type="primary" if page == "Profile" else "secondary",
        on_click=_set_page,
        args=("Profile",),
        use_container_width=True,
    )

render_sidebar(user)

if page == "Overview":
    render_overview(user)
elif page == "Analytics":
    from dashboard.analytics import render_analytics
    render_analytics(user)
elif page == "Scan History":
    from sidebar_ui import render_history
    render_history(user)
elif page == "Face Analysis":
    run("src/pages/1_Live_Multi_Face.py")
elif page == "AI Assistant":
    run("src/pages/2_AI_Assistant.py")
elif page == "Profile":
    from auth_simple import profile_page
    profile_page(user)

render_floating_chat()
