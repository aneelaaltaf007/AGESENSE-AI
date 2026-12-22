from pathlib import Path

p = Path(__file__).resolve().parent / "src" / "pages" / "2_AI_Assistant.py"
text = p.read_text(encoding="utf-8")
Path(str(p) + ".bak").write_text(text, encoding="utf-8")

old1 = 'key = os.environ.get("ANTHROPIC_API_KEY") or st.sidebar.text_input("Anthropic API key", type="password")'
new1 = '''key = os.environ.get("ANTHROPIC_API_KEY") or st.session_state.get("api_key", "")
if not key:
    entered = st.text_input("Anthropic API key", type="password", key="api_key_box")
    if entered:
        st.session_state["api_key"] = entered
        st.rerun()'''
old2 = "add an Anthropic API key in the sidebar"
new2 = "enter an Anthropic API key in the box above"

for name, old, new in (("key box", old1, new1), ("message", old2, new2)):
    if old in text:
        text = text.replace(old, new, 1)
        print("OK:", name)
    else:
        print("NOT FOUND:", name)
p.write_text(text, encoding="utf-8")