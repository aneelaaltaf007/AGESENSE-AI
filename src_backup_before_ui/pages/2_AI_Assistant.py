import os
import streamlit as st

st.set_page_config(page_title="AI Assistant", layout="wide")
S = st.session_state
st.title("AI Assistant")
st.caption("Ask questions about your face, skin and health results. Estimates only, not medical advice.")

def build_context():
    lines = []
    scan = S.get("scan")
    if scan:
        lines.append(f"HealthLens face scan: apparent age {scan['age']:.0f}, real age {scan['actual']}, "
                     f"gap {scan['gap']:+.0f} years, gender {scan['gender']} ({scan['conf'] * 100:.0f}% confidence).")
        if scan.get("tone"):
            lines.append(f"Skin tone: {scan['tone']['category']}.")
        lines.append("Skin concerns: " + ", ".join(f"{k} {lvl} ({sc:.0f}/100)" for k, (sc, lvl) in scan["concerns"].items()))
        lines.append(f"Undertone: {scan['under']}. Best colours: {', '.join(scan['best'])}.")
    hl = S.get("health_result")
    if hl:
        risks = "".join(f", {k} risk {v * 100:.0f}%" for k, v in hl.get("risk", {}).items())
        lines.append(f"HealthLens health check: BMI {hl['bmi']:.1f} ({hl['cat']}), about {hl['cal']:.0f} kcal/day, "
                     f"water {hl['water']} L, sleep goal {hl['sleep'][0]}-{hl['sleep'][1]} h (sleeps {hl['sleep'][2]} h){risks}.")
    for tag, name in (("cam", "Photo from camera"), ("photo", "Uploaded photo"), ("live", "Live capture"), ("video", "Video")):
        data = S.get(tag)
        if not data:
            continue
        for r in data[1]:
            lines.append(f"{name}, person {r['id']}: age group {r['age']} ({r['conf']}% confident), "
                         f"gender {r['gender']} ({r['gconf']}% confident).")
            h = S.get(f"{tag}_h{r['id']}_result")
            if h:
                lines.append(f"  Their health: BMI {h['bmi']:.1f} ({h['cat']}), {h['cal']:.0f} kcal/day, water {h['water']} L.")
    return "\n".join(lines)

context = build_context()
with st.expander("What the assistant knows about you", expanded=not context):
    st.text(context or "Nothing yet. Run Face & Skin Scan, Health Check, or Live Multi Face first.")

key = os.environ.get("ANTHROPIC_API_KEY") or st.sidebar.text_input("Anthropic API key", type="password")
if not key:
    st.info("To chat, add an Anthropic API key in the sidebar (get one at console.anthropic.com). "
            "Only the text summary above is sent, never your photos.")
    st.stop()

SYSTEM = ("You are a friendly wellness assistant inside an app called HealthLens. Explain the user's results in "
          "simple words. Age group, gender, skin and health numbers are estimates from computer models and can be "
          "wrong. Never diagnose. For any health worry, suggest seeing a doctor. Keep answers short and practical.\n\n"
          "Results so far:\n" + (context or "No results yet."))

S.setdefault("chat", [])
for m in S["chat"]:
    st.chat_message(m["role"]).write(m["content"])

q = st.chat_input("Ask about your results...")
if q:
    S["chat"].append({"role": "user", "content": q})
    st.chat_message("user").write(q)
    try:
        import anthropic
        reply = anthropic.Anthropic(api_key=key).messages.create(
            model="claude-sonnet-5-5", max_tokens=700, system=SYSTEM, messages=S["chat"])
        text = "".join(b.text for b in reply.content if b.type == "text")
    except Exception as err:
        text = f"The assistant could not answer: {err}"
    S["chat"].append({"role": "assistant", "content": text})
    st.chat_message("assistant").write(text)