import requests
import streamlit as st

import history_store as hs
from runtime_config import get_setting

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]


def build_context():
    state = st.session_state
    lines = []
    try:
        from auth_simple import get_profile
        profile = get_profile()
        if profile:
            lines.append("Profile: " + ", ".join(f"{key} {value}" for key, value in profile.items()))
    except Exception:
        pass
    for tag, name in (("cam", "Photo from camera"), ("photo", "Uploaded photo"), ("live", "Live capture"), ("video", "Video")):
        data = state.get(tag)
        if not data:
            continue
        for result in data[1]:
            lines.append(f"{name}, person {result['id']}: age group {result['age']} ({result['conf']}% confident), "
                         f"gender {result['gender']} ({result['gconf']}% confident).")
            health = state.get(f"{tag}_h{result['id']}_result")
            if health:
                lines.append(f"  Health: BMI {health['bmi']:.1f} ({health['cat']}), {health['cal']:.0f} kcal/day, water {health['water']} L, "
                             f"sleep goal {health['sleep'][0]}-{health['sleep'][1]} h. Age gap {health.get('gap', 0):+.0f} years.")
                for key, value in health.get("risk", {}).items():
                    lines.append(f"  {key} risk estimate {value * 100:.0f}%")
    user = state.get("user")
    if user:
        latest = next((scan for scan in hs.load(user) if not scan.get("archived", False)), None)
        if latest:
            lines.append("Most recent saved scan:")
            for person in latest.get("people", []):
                lines.append(
                    f"Person {person.get('id', 'unknown')}: age group {person.get('age', 'unavailable')} "
                    f"({person.get('conf', 'unavailable')}% confident), "
                    f"gender {person.get('gender', 'unavailable')} "
                    f"({person.get('gconf', 'unavailable')}% confident)."
                )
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


def answer_question(question):
    state = st.session_state
    history = state.setdefault("chat", [])
    history.append({"role": "user", "content": question})
    key = get_setting("GROQ_API_KEY") or state.get("groq_key", "")
    if not key:
        response = "Add your Groq API key on the AI Assistant page to chat."
    else:
        context = build_context()
        system = ("You are a friendly wellness assistant inside an app called AGESENSE AI. Explain the user's results in simple "
                  "words. Age group, gender, skin and health numbers are estimates from computer models and can be wrong. "
                  "Never diagnose. For any health worry, suggest seeing a doctor. Keep answers short and practical.\n\n"
                  "Results so far:\n" + (context or "No results yet."))
        try:
            response = ask_groq(key, system, history[-10:])
        except Exception as err:
            response = f"The assistant could not answer: {err}"
    history.append({"role": "assistant", "content": response})
    return response
