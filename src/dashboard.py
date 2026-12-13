"""Professional dashboard for FaceInsight AI (Streamlit + HTML/CSS)."""
import base64
import math
from datetime import datetime

import cv2
import streamlit as st

from insights import (QUICK, age_group, age_note, ai_mode, answer, care_plan,
                      find_issues, intro_message, lifestyle_tips)

CSS = """
<style>
.d-head{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
 background:linear-gradient(135deg,#0B1F3A 0%,#12325C 55%,#0E7490 100%);border-radius:20px;
 padding:22px 28px;margin-bottom:18px;box-shadow:0 10px 30px rgba(11,31,58,.25);}
.d-htitle{color:#fff !important;font-size:1.6rem;font-weight:800;}
.d-hsub{color:#CBD5E1 !important;font-size:.92rem;margin-top:4px;}
.d-chip{display:inline-block;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);
 color:#CFFAFE !important;border-radius:999px;padding:4px 14px;font-size:.8rem;margin-left:8px;}
.d-kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-bottom:18px;}
@media(max-width:900px){.d-kpis{grid-template-columns:repeat(2,1fr);}}
.d-kpi{background:var(--card,#fff);border:1px solid var(--border,#E2E8F0);border-radius:16px;
 padding:16px 18px;box-shadow:0 2px 10px rgba(15,23,42,.05);border-top:4px solid var(--accent,#0FB5AE);}
.d-kpi .l{color:var(--muted,#64748B);font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;font-weight:600;}
.d-kpi .v{color:var(--text,#0B1F3A);font-size:1.9rem;font-weight:800;line-height:1.25;}
.d-kpi .s{color:var(--muted,#64748B);font-size:.8rem;}
.d-card{background:var(--card,#fff);border:1px solid var(--border,#E2E8F0);border-radius:16px;
 padding:18px 20px;box-shadow:0 2px 10px rgba(15,23,42,.05);margin-bottom:14px;}
.d-ct{color:var(--text,#0B1F3A);font-weight:700;font-size:1.02rem;margin-bottom:10px;}
.d-row{display:flex;align-items:center;justify-content:space-between;gap:10px;}
.d-pill{display:inline-block;padding:3px 12px;border-radius:999px;font-size:.78rem;font-weight:700;}
.d-txt{color:var(--text2,#334155);font-size:.9rem;margin:8px 0;line-height:1.5;}
.d-txt b{color:var(--text,#0B1F3A);}
.d-note{color:var(--muted,#64748B);font-size:.8rem;margin-top:8px;}
.d-bar{margin:10px 0;}
.d-bh{display:flex;justify-content:space-between;font-size:.88rem;color:var(--text2,#334155);margin-bottom:5px;}
.d-bg{background:var(--barbg,#E8EEF4);height:9px;border-radius:99px;overflow:hidden;}
.d-fill{height:100%;border-radius:99px;}
.d-grid2{display:grid;grid-template-columns:1fr 1fr;gap:4px 28px;}
@media(max-width:900px){.d-grid2{grid-template-columns:1fr;}}
.d-g{display:flex;align-items:center;gap:20px;}
.d-gauge{width:118px;height:118px;border-radius:50%;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.d-gin{width:90px;height:90px;border-radius:50%;background:var(--card,#fff);display:flex;flex-direction:column;
 align-items:center;justify-content:center;}
.d-gin b{color:var(--text,#0B1F3A);font-size:1.7rem;line-height:1;}
.d-gin span{color:var(--muted,#64748B);font-size:.7rem;}
.d-lab{color:var(--muted,#64748B);font-size:.74rem;text-transform:uppercase;letter-spacing:.08em;font-weight:600;}
.d-tone{color:var(--text,#0B1F3A);font-size:1.25rem;font-weight:700;margin-bottom:6px;}
.d-step{display:flex;gap:10px;align-items:flex-start;margin:9px 0;color:var(--text2,#334155);font-size:.9rem;line-height:1.45;}
.d-n{flex-shrink:0;width:24px;height:24px;border-radius:50%;background:var(--accent,#0FB5AE);color:#fff;
 font-size:.75rem;font-weight:700;display:flex;align-items:center;justify-content:center;}
</style>
"""


def _good(score):
    return "#10B981" if score >= 65 else "#F59E0B" if score >= 40 else "#EF4444"


def _rating(v):
    if v >= 75:
        return "Excellent", "#D1FAE5", "#047857"
    if v >= 60:
        return "Good", "#CCFBF1", "#0F766E"
    if v >= 45:
        return "Fair", "#FEF3C7", "#B45309"
    return "Needs care", "#FEE2E2", "#B91C1C"


def _kpi(label, value, sub, accent):
    return (f'<div class="d-kpi" style="--accent:{accent}"><div class="l">{label}</div>'
            f'<div class="v">{value}</div><div class="s">{sub}</div></div>')


def _bar(label, value, good_high=True):
    score = value if good_high else 100 - value
    w = min(100, max(0, value))
    return (f'<div class="d-bar"><div class="d-bh"><span>{label}</span><span><b>{value:.0f}</b>/100</span></div>'
            f'<div class="d-bg"><div class="d-fill" style="width:{w:.0f}%;background:{_good(score)}"></div></div></div>')


def _gauge(v):
    return (f'<div class="d-gauge" style="background:conic-gradient({_good(v)} {v * 3.6:.0f}deg,#CBD5E1 0)">'
            f'<div class="d-gin"><b>{v:.0f}</b><span>/ 100</span></div></div>')


def _radar(vals, labels):
    cx, cy, R, n = 170, 128, 82, len(vals)

    def pt(i, r):
        a = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * math.cos(a), cy + r * math.sin(a)

    def poly(radii):
        return " ".join("%.1f,%.1f" % pt(i, r) for i, r in enumerate(radii))

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 260">']
    for f in (0.25, 0.5, 0.75, 1.0):
        svg.append('<polygon points="%s" fill="none" stroke="#94A3B8" stroke-opacity="0.35"/>' % poly([R * f] * n))
    for i in range(n):
        x, y = pt(i, R)
        svg.append('<line x1="%d" y1="%d" x2="%.1f" y2="%.1f" stroke="#94A3B8" stroke-opacity="0.35"/>' % (cx, cy, x, y))
    radii = [R * max(4, min(100, v)) / 100 for v in vals]
    svg.append('<polygon points="%s" fill="#0FB5AE" fill-opacity="0.28" stroke="#0FB5AE" stroke-width="2.5"/>' % poly(radii))
    for i, r in enumerate(radii):
        x, y = pt(i, r)
        svg.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#0FB5AE"/>' % (x, y))
    for i, lab in enumerate(labels):
        x, y = pt(i, R + 16)
        anchor = "middle" if abs(x - cx) < 8 else ("start" if x > cx else "end")
        svg.append('<text x="%.1f" y="%.1f" text-anchor="%s" font-family="Segoe UI,Arial,sans-serif" '
                   'font-size="12" font-weight="600" fill="#94A3B8">%s</text>' % (x, y + 4, anchor, lab))
    svg.append("</svg>")
    b64 = base64.b64encode("".join(svg).encode()).decode()
    return ('<img src="data:image/svg+xml;base64,%s" '
            'style="width:100%%;max-width:360px;display:block;margin:0 auto"/>' % b64)


def _steps_card(title, items, accent):
    rows = "".join(f'<div class="d-step"><span class="d-n">{n}</span><span>{t}</span></div>'
                   for n, t in enumerate(items, 1))
    return (f'<div class="d-card" style="--accent:{accent};border-top:4px solid {accent}">'
            f'<div class="d-ct">{title}</div>{rows}</div>')


def _issue_card(i):
    c = i["color"]
    return (f'<div class="d-card" style="border-left:5px solid {c}">'
            f'<div class="d-row"><div class="d-ct" style="margin:0">{i["title"]}</div>'
            f'<span class="d-pill" style="background:{c}22;color:{c}">{i["severity"]}</span></div>'
            f'<div class="d-bar"><div class="d-bg"><div class="d-fill" style="width:{i["amount"]:.0f}%;background:{c}"></div></div></div>'
            f'<div class="d-txt"><b>What we see:</b> {i["meaning"]}</div>'
            f'<div class="d-txt"><b>What to do:</b> {i["advice"]}</div>'
            f'<div class="d-txt"><b>Look for:</b> {i["look_for"]}</div></div>')


def _quality_note(skin):
    if not skin:
        return "Skin analysis is off or not enough skin was visible."
    if skin["brightness"] < 35:
        return "The photo looks dark. Retake it in softer, brighter light for better accuracy."
    if skin["brightness"] > 85:
        return "The photo is very bright. Strong light or flash can exaggerate shine and redness."
    if skin["skin_coverage"] < 25:
        return "Only a small part of the face skin was visible. Move closer and face the camera."
    return "Lighting looks fine for analysis."


def _report(prof, idx):
    s, issues = prof["skin"], prof["issues"]
    lines = ["FACEINSIGHT AI - ANALYSIS REPORT", datetime.now().strftime("%Y-%m-%d %H:%M"), "",
             f"Face {idx + 1}", f"Estimated age: {prof['age']:.0f} years (about +/- 5)",
             f"Gender: {prof['gender']} ({prof['conf'] * 100:.0f}% confidence)"]
    if s:
        lines += [f"Skin score: {s['overall']:.0f}/100", f"Skin tone: {s['tone']}", "",
                  f"Evenness {s['evenness']:.0f} | Smoothness {s['smoothness']:.0f} | Redness {s['redness']:.0f} | "
                  f"Oiliness {s['oiliness']:.0f} | Dark spots {min(100, s['spots'] * 5):.0f}", "", "CONCERNS"]
        if issues:
            for i in issues:
                lines += [f"- {i['title']} ({i['severity']})", f"  What to do: {i['advice']}",
                          f"  Look for: {i['look_for']}"]
        else:
            lines.append("- None flagged")
        plan = care_plan(issues, prof["age"])
        for key, title in (("am", "MORNING"), ("pm", "NIGHT"), ("weekly", "WEEKLY")):
            lines += ["", title] + [f"{n}. {t}" for n, t in enumerate(plan[key], 1)]
    lines += ["", "Estimates are image-based approximations for educational use only. Not a medical diagnosis."]
    return "\n".join(lines)


def render_dashboard(results, annotated):
    st.markdown(CSS, unsafe_allow_html=True)
    n = len(results)
    st.markdown(
        '<div class="d-head"><div><div class="d-htitle">Analysis dashboard</div>'
        '<div class="d-hsub">Age, gender and skin insights from your photo</div></div><div>'
        f'<span class="d-chip">{n} face(s) detected</span>'
        f'<span class="d-chip">{datetime.now().strftime("%d %b %Y, %H:%M")}</span></div></div>',
        unsafe_allow_html=True)

    idx = 0
    if n > 1:
        idx = st.selectbox("Analysed face", range(n), format_func=lambda i: f"Face {i + 1}")
    face, gender, conf, age, skin = results[idx]
    issues = find_issues(skin)
    prof = dict(age=age, gender=gender, conf=conf, skin=skin, issues=issues)

    if skin:
        label = _rating(skin["overall"])[0]
        skin_kpi = _kpi("Skin score", f"{skin['overall']:.0f}", f"{label} - out of 100", "#10B981")
        tone_kpi = _kpi("Skin tone", skin["tone"], f"ITA {skin['ita']:.0f} deg", "#F59E0B")
        cnt = len(issues)
        issue_kpi = _kpi("Concerns", cnt, "need attention" if cnt else "none flagged", "#EF4444" if cnt else "#10B981")
    else:
        skin_kpi = _kpi("Skin score", "N/A", "analysis off", "#94A3B8")
        tone_kpi = _kpi("Skin tone", "N/A", "analysis off", "#94A3B8")
        issue_kpi = _kpi("Concerns", "N/A", "analysis off", "#94A3B8")
    st.markdown(
        '<div class="d-kpis">'
        + _kpi("Estimated age", f"{age:.0f}", f"{age_group(age)} - range {max(1, age - 5):.0f}-{age + 5:.0f}", "#0FB5AE")
        + _kpi("Gender", gender, f"{conf * 100:.0f}% confidence", "#6366F1")
        + skin_kpi + tone_kpi + issue_kpi + "</div>",
        unsafe_allow_html=True)

    tab_ov, tab_sk, tab_care, tab_ai = st.tabs(["Overview", "Skin issues", "Care plan", "AI assistant"])

    # ---------------- Overview
    with tab_ov:
        c1, c2 = st.columns([1.15, 1])
        with c1:
            st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), width="stretch")
            d1, d2 = st.columns(2)
            d1.download_button("Download HUD image", cv2.imencode(".png", annotated)[1].tobytes(),
                               "faceinsight_result.png", "image/png", width="stretch", key="dl_png")
            d2.download_button("Download report (TXT)", _report(prof, idx), "faceinsight_report.txt",
                               "text/plain", width="stretch", key="dl_txt")
            st.markdown(f'<div class="d-card"><div class="d-ct">Photo quality</div>'
                        f'<div class="d-txt">{_quality_note(skin)}</div></div>', unsafe_allow_html=True)
        with c2:
            if skin:
                lab, bg, fg = _rating(skin["overall"])
                st.markdown(
                    '<div class="d-card"><div class="d-ct">Skin health</div><div class="d-g">'
                    + _gauge(skin["overall"])
                    + '<div><div class="d-lab">Skin tone</div>'
                    + f'<div class="d-tone">{skin["tone"]}</div>'
                    + f'<span class="d-pill" style="background:{bg};color:{fg}">Skin health: {lab}</span></div></div></div>',
                    unsafe_allow_html=True)
                vals = [skin["evenness"], skin["smoothness"], 100 - skin["redness"],
                        100 - skin["oiliness"], 100 - min(100, skin["spots"] * 5)]
                st.markdown('<div class="d-card"><div class="d-ct">Skin profile (outer edge is best)</div>'
                            + _radar(vals, ["Evenness", "Smoothness", "Calmness", "Oil balance", "Clarity"])
                            + "</div>", unsafe_allow_html=True)
            else:
                st.info("Skin analysis is turned off or not enough skin was visible. Turn it on in Settings.")
        if skin:
            st.markdown(
                '<div class="d-card"><div class="d-ct">Detailed metrics</div><div class="d-grid2"><div>'
                + _bar("Evenness", skin["evenness"]) + _bar("Smoothness", skin["smoothness"])
                + _bar("Brightness", skin["brightness"])
                + "</div><div>"
                + _bar("Redness", skin["redness"], False) + _bar("Oiliness / shine", skin["oiliness"], False)
                + _bar("Dark spots", min(100, skin["spots"] * 5), False)
                + "</div></div></div>", unsafe_allow_html=True)

    # ---------------- Skin issues
    with tab_sk:
        if not skin:
            st.info("Skin analysis is not available for this photo.")
        elif not issues:
            st.markdown('<div class="d-card" style="border-left:5px solid #10B981"><div class="d-ct">No concerns flagged</div>'
                        '<div class="d-txt">Nothing crossed the warning level. Keep up gentle cleansing, '
                        'moisturiser and daily SPF.</div></div>', unsafe_allow_html=True)
        else:
            for i in issues:
                st.markdown(_issue_card(i), unsafe_allow_html=True)
        st.markdown('<div class="d-note">These are image-based estimates, not a medical diagnosis. '
                    'This tool cannot detect acne, infections, moles or skin disease. '
                    'See a dermatologist for persistent or changing concerns.</div>', unsafe_allow_html=True)

    # ---------------- Care plan
    with tab_care:
        plan = care_plan(issues, age)
        cols = st.columns(3)
        for col, (title, items, accent) in zip(cols, [("Morning", plan["am"], "#F59E0B"),
                                                      ("Night", plan["pm"], "#6366F1"),
                                                      ("Weekly", plan["weekly"], "#0FB5AE")]):
            col.markdown(_steps_card(title, items, accent), unsafe_allow_html=True)
        e1, e2 = st.columns(2)
        e1.markdown(_steps_card("Lifestyle", lifestyle_tips(), "#10B981"), unsafe_allow_html=True)
        e2.markdown(f'<div class="d-card" style="border-top:4px solid #0E7490"><div class="d-ct">'
                    f'For your age group ({age_group(age)})</div><div class="d-txt">{age_note(age)}</div></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="d-note">General suggestions only. Introduce one new product at a time and '
                    'patch-test first. Ask a doctor if you are pregnant, have sensitive skin or a skin condition.</div>',
                    unsafe_allow_html=True)

    # ---------------- AI assistant
    with tab_ai:
        sig = f"{idx}|{age:.0f}|{gender}|{round(skin['overall']) if skin else 'x'}|{n}"
        if st.session_state.get("chat_sig") != sig:
            st.session_state.chat_sig = sig
            st.session_state.chat = [{"role": "assistant", "content": intro_message(prof)}]
        msgs = st.session_state.chat

        if ai_mode() == "Claude":
            st.caption("Powered by Claude. Only your scores are sent, never the photo.")
        else:
            st.caption("Offline assistant (built-in rules). Set ANTHROPIC_API_KEY to switch to Claude.")

        qcols = st.columns(3)
        for k, q in enumerate(QUICK):
            if qcols[k % 3].button(q, key=f"quick_{k}", width="stretch"):
                st.session_state.pending = q

        typed = st.chat_input("Ask about your age, skin problems, routine, ingredients...")
        question = typed or st.session_state.pop("pending", None)
        if question:
            msgs.append({"role": "user", "content": question})
            with st.spinner("Thinking..."):
                text, _src = answer(msgs, prof)
            msgs.append({"role": "assistant", "content": text})

        for m in msgs:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])