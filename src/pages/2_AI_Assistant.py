import streamlit as st

from assistant_chat import answer_question, build_context
from runtime_config import get_setting

state = st.session_state
st.subheader("AI Assistant")
st.caption("Ask questions about your face, skin and health results. Estimates only, not medical advice.")

context = build_context()
with st.expander("What the assistant knows", expanded=not context):
    st.text(context or "Nothing yet. Analyse a photo first (Live Multi-Face tab).")

key = get_setting("GROQ_API_KEY") or state.get("groq_key", "")
if not key:
    entered = st.text_input("Groq API key (free, from console.groq.com)", type="password", key="groq_box")
    if entered:
        state["groq_key"] = entered.strip()
        st.rerun()
    st.info("Get a free key at console.groq.com (API Keys, then Create). Only a text summary is sent, never photos.")
    st.stop()

state.setdefault("chat", [])
for message in state["chat"]:
    st.chat_message(message["role"]).write(message["content"])

question = st.chat_input("Ask about your results...")
if question:
    answer_question(question)
    st.rerun()
