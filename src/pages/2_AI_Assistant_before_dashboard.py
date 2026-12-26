import os
import requests
import streamlit as st

S = st.session_state
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]

st.subheader("AI Assistant")
st.caption("Ask questions about your face, skin and health results. Estimates only, not medical advice.")

def build_context():
    lines = []
    try:
        from auth_simple import get_profile
        p = get_profile()
        if p:
            lines.append("Profile: " + ", ".join(f"{k} {v}" for k, v in p.items()))
    except Exception:
        pass
    for tag, name in (("cam", "Photo from camera"), ("photo", "Uploaded photo"), ("live", "Live capture"), ("video", "Video")):
        data = S.get(tag)
        if not data:
            continue
        for r in data[1]:
            lines.append(f"{name}, person {r['id']}: age group {r['age']} ({r['conf']}% confident), "
                         f"gender {r['gender']} ({r['gconf']}% confident).")
            h = S.get(f"{tag}_h{r['id']}_result")
            if h:
                lines.append(f"  Health: BMI {h['bmi']:.1f} ({h['cat']}), {h['cal']:.0f} kcal/day, water {h['water']} L, "
                             f"sleep goal {h['sleep'][0]}-{h['sleep'][1]} h. Age gap {h.get('gap', 0):+.0f} years.")
                for k, v in h.get("risk", {}).items():
                    lines.append(f"  {k} risk estimate {v * 100:.0f}%")
    return "\n".join(lines)

def ask_groq(key, system, messages):
    last = ""
    for model in GROQ_MODELS:
        resp = requests.post(GROQ_URL, timeout=60,
                             headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                             json={"model": model, "max_tokens": 700,
                                   "messages": [{"role": "system", "content": system}] + messages})
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"] or "(empty answer)"
        if resp.status_code == 401:
            raise RuntimeError("The key was not accepted. Check that you copied it fully (it starts with gsk_).")
        if resp.status_code == 429:
            raise RuntimeError("Free limit reached for now. Wait a minute and try again.")
        last = f"{resp.status_code}: {resp.text[:200]}"
    raise RuntimeError("No model answered. Last reply was " + last)

context = build_context()
with st.expander("What the assistant knows", expanded=not context):
    st.text(context or "Nothing yet. Analyse a photo first (Live Multi-Face tab).")

key = os.environ.get("GROQ_API_KEY") or S.get("groq_key", "")
if not key:
    entered = st.text_input("Groq API key (free, from console.groq.com)", type="password", key="groq_box")
    if entered:
        S["groq_key"] = entered.strip()
        st.rerun()
    st.info("Get a free key at console.groq.com (API Keys, then Create). Only a text summary is sent, never photos.")
    st.stop()

SYSTEM = ("You are a friendly wellness assistant inside an app called AGESENSE AI. Explain the user's results in simple "
          "words. Age group, gender, skin and health numbers are estimates from computer models and can be wrong. "
          "Never diagnose. For any health worry, suggest seeing a doctor. Keep answers short and practical.\n\n"
          "Results so far:\n" + (context or "No results yet."))

S.setdefault("chat", [])
for m in S["chat"]:
    st.chat_message(m["role"]).write(m["content"])

q = st.chat_input("Ask about your results...")
if q:
    S["chat"].append({"role": "user", "content": q})
    st.chat_message("user").write(q)
    try:
        text = ask_groq(key, SYSTEM, S["chat"][-10:])
    except Exception as err:
        text = f"The assistant could not answer: {err}"
    S["chat"].append({"role": "assistant", "content": text})
    st.chat_message("assistant").write(text)