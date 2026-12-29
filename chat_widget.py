import streamlit as st

from assistant_chat import answer_question

CHAT_SUGGESTIONS = (
    "What are the age groups?",
    "How does it work?",
    "Skin tips",
    "Explain my last scan",
)


def _send(question):
    if question.strip():
        answer_question(question.strip())
        st.rerun()


def render_floating_chat():
    state = st.session_state
    with st.container(key="chat_float"):
        if not state.get("chat_open", False):
            if st.button(
                ":material/chat:",
                key="chat_launcher",
                help="Open AI Assistant",
                type="primary",
            ):
                state["chat_open"] = True
                st.rerun()
            return

        with st.container(key="chat_header"):
            title, close = st.columns([5, 1], vertical_alignment="center")
            title.markdown(":material/smart_toy: **AI Assistant**")
            if close.button(":material/close:", key="chat_close", help="Close chat"):
                state["chat_open"] = False
                st.rerun()

        with st.container(key="chat_messages"):
            st.chat_message("assistant").write("Hi! How can I help you?")
            for message in state.setdefault("chat", []):
                st.chat_message(message["role"]).write(message["content"])

        with st.container(key="chat_chips"):
            first, second = st.columns(2)
            third, fourth = st.columns(2)
            for index, (column, question) in enumerate(
                zip((first, second, third, fourth), CHAT_SUGGESTIONS)
            ):
                if column.button(question, key=f"chat_chip_{index}", use_container_width=True):
                    _send(question)

        with st.container(key="chat_controls"):
            with st.form("floating_chat_form", clear_on_submit=True):
                input_col, send_col = st.columns([5, 1], vertical_alignment="center")
                question = input_col.text_input(
                    "Message",
                    key="floating_chat_message",
                    label_visibility="collapsed",
                    placeholder="Ask about your results...",
                )
                sent = send_col.form_submit_button(
                    ":material/send:",
                    help="Send",
                    use_container_width=True,
                )
        if sent:
            _send(question)
