import base64

import cv2
import numpy as np
import streamlit as st

from predictor import crop_face, detect_faces, load_model, predict_age_gender
from skin_analysis import analyze_skin, skin_tips
from theme import theme_toggle
from dashboard import render_dashboard
from hud import render_hud

from auth import require_login, logout_button, save_history, history_panel
st.set_page_config(page_title="FaceInsight AI", layout="wide")
require_login()

# ---------- Hero illustration (inline SVG, no external files needed) ----------
SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 360 300'>
<defs><radialGradient id='g' cx='50%' cy='50%' r='50%'><stop offset='0' stop-color='#38BDF8' stop-opacity='.35'/><stop offset='1' stop-color='#38BDF8' stop-opacity='0'/></radialGradient></defs>
<circle cx='180' cy='150' r='140' fill='url(#g)'/>
<g fill='none' stroke='#5EEAD4' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'>
<ellipse cx='180' cy='150' rx='72' ry='96'/>
<path d='M140 128q14-10 28 0M192 128q14-10 28 0'/>
<path d='M180 134v38q-9 7 0 9'/>
<path d='M156 207q24 18 48 0'/>
</g>
<g stroke='#38BDF8' stroke-width='1' opacity='.6'>
<path d='M180 54L140 128M180 54L220 128M140 128L156 207M220 128L204 207M156 207L180 246M204 207L180 246M140 128L220 128M168 128L180 172M192 128L180 172M108 150L140 128M252 150L220 128'/>
</g>
<g fill='#5EEAD4'>
<circle cx='180' cy='54' r='3.5'/><circle cx='140' cy='128' r='3.5'/><circle cx='220' cy='128' r='3.5'/>
<circle cx='156' cy='207' r='3.5'/><circle cx='204' cy='207' r='3.5'/><circle cx='180' cy='246' r='3.5'/>
<circle cx='108' cy='150' r='3'/><circle cx='252' cy='150' r='3'/><circle cx='180' cy='172' r='3'/>
</g>
<g fill='none' stroke='#E0F2FE' stroke-width='3' stroke-linecap='round'>
<path d='M70 70V40h30M290 70V40h-30M70 230v30h30M290 230v30h-30'/>
</g>
<g font-family='Segoe UI,Arial,sans-serif' font-size='13' font-weight='600'>
<rect x='262' y='72' width='84' height='28' rx='14' fill='#0FB5AE'/><text x='304' y='91' text-anchor='middle' fill='#fff'>AGE  27</text>
<rect x='14' y='118' width='88' height='28' rx='14' fill='#38BDF8'/><text x='58' y='137' text-anchor='middle' fill='#0B1F3A'>FEMALE</text>
<rect x='256' y='196' width='92' height='28' rx='14' fill='#fff'/><text x='302' y='215' text-anchor='middle' fill='#0B1F3A'>SKIN  82</text>
</g>
</svg>"""
HERO_IMG = "data:image/svg+xml;base64," + base64.b64encode(SVG.encode()).decode()

# ---------- Styling: navy + teal + cyan on a soft blue-grey background ----------
st.markdown(
    """
<style>
#MainMenu, footer {visibility: hidden;}
.stApp {background: #F3F7FA;}
.block-container {padding-top: 1.4rem; max-width: 1280px;}
[data-testid="stSidebar"] {background:#FFFFFF; border-right:1px solid #E2E8F0;}
.hero {display:flex; align-items:center; justify-content:space-between; gap:24px;
       background: linear-gradient(135deg,#0B1F3A 0%,#12325C 55%,#0E7490 100%);
       border-radius:22px; padding:30px 42px; margin-bottom:22px;
       box-shadow:0 10px 30px rgba(11,31,58,.25);}
.hero-text {max-width:620px;}
.eyebrow {color:#5EEAD4; font-size:.75rem; font-weight:700; letter-spacing:.18em;}
.hero h1 {color:#fff !important; font-size:2.4rem; font-weight:800; margin:6px 0 8px; padding:0;}
.hero p {color:#CBD5E1 !important; font-size:1.02rem; margin:0 0 16px;}
.chips span {display:inline-block; background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.22);
             color:#CFFAFE; border-radius:999px; padding:4px 14px; margin:0 8px 6px 0; font-size:.8rem;}
.hero-img {height:210px; width:auto;}
.card {background:#fff; border:1px solid #E2E8F0; border-radius:16px; padding:18px 20px;
       box-shadow:0 2px 10px rgba(15,23,42,.05); margin-bottom:14px;}
.kpi-label {color:#64748B; font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; font-weight:600;}
.kpi-value {color:#0B1F3A; font-size:2rem; font-weight:800; line-height:1.2;}
.kpi-sub {color:#64748B; font-size:.82rem;}
.step-num {display:inline-flex; width:34px; height:34px; border-radius:50%; background:#0FB5AE; color:#fff;
           align-items:center; justify-content:center; font-weight:700; margin-bottom:10px;}
.step-title {color:#0B1F3A; font-weight:700; font-size:1.05rem; margin-bottom:4px;}
.step-text {color:#64748B; font-size:.9rem;}
.skin-top {display:flex; align-items:center; gap:20px; margin-bottom:8px;}
.gauge {width:118px; height:118px; border-radius:50%; display:flex; align-items:center; justify-content:center; flex-shrink:0;}
.gauge-in {width:90px; height:90px; border-radius:50%; background:#fff; display:flex; flex-direction:column;
           align-items:center; justify-content:center;}
.gauge-in b {color:#0B1F3A; font-size:1.7rem; line-height:1;}
.gauge-in span {color:#64748B; font-size:.7rem;}
.tone {color:#0B1F3A; font-size:1.25rem; font-weight:700; display:flex; align-items:center; gap:10px;}
.swatch {display:inline-block; width:26px; height:26px; border-radius:50%; border:2px solid #fff; box-shadow:0 0 0 1px #CBD5E1;}
.rating {display:inline-block; margin-top:6px; padding:3px 12px; border-radius:999px; font-size:.78rem; font-weight:700;}
.bar-wrap {margin: 12px 0;}
.bar-head {display:flex; justify-content:space-between; font-size:.88rem; color:#334155; margin-bottom:5px;}
.bar-bg {background:#E8EEF4; height:9px; border-radius:99px; overflow:hidden;}
.bar-fill {height:100%; border-radius:99px;}
.note {color:#64748B; font-size:.8rem; margin-top:10px;}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><div class="hero-text"><span class="eyebrow">AI FACE ANALYTICS</span>'
    "<h1>FaceInsight AI</h1>"
    "<p>Estimate age and gender and get a clear skin-health overview from a single photo.</p>"
    '<div class="chips"><span>Age estimation</span><span>Gender detection</span><span>Skin analysis</span></div></div>'
    f'<img class="hero-img" src="{HERO_IMG}"/></div>',
    unsafe_allow_html=True,
)


# ---------- Helpers ----------
@st.cache_resource(show_spinner="Loading model...")
def get_model():
    return load_model()


def kpi(label, value, sub=""):
    return (f'<div class="card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>')


def level_color(score):
    return "#10B981" if score >= 65 else "#F59E0B" if score >= 40 else "#EF4444"


def bar(label, value, good_high=True):
    score = value if good_high else 100 - value
    return (f'<div class="bar-wrap"><div class="bar-head"><span>{label}</span>'
            f'<span><b>{value:.0f}</b>/100</span></div>'
            f'<div class="bar-bg"><div class="bar-fill" style="width:{min(100, value):.0f}%;'
            f'background:{level_color(score)}"></div></div></div>')


def gauge(v):
    return (f'<div class="gauge" style="background:conic-gradient({level_color(v)} {v * 3.6:.0f}deg,#E2E8F0 0)">'
            f'<div class="gauge-in"><b>{v:.0f}</b><span>/ 100</span></div></div>')


def rating(v):
    if v >= 75: return "Excellent", "#D1FAE5", "#047857"
    if v >= 60: return "Good", "#CCFBF1", "#0F766E"
    if v >= 45: return "Fair", "#FEF3C7", "#B45309"
    return "Needs care", "#FEE2E2", "#B91C1C"


def age_group(age):
    if age < 13: return "Child"
    if age < 20: return "Teen"
    if age < 35: return "Young adult"
    if age < 55: return "Adult"
    return "Senior"


def skin_swatch(face):
    h, w = face.shape[:2]
    patch = face[int(h * 0.45):int(h * 0.75), int(w * 0.25):int(w * 0.75)]
    if patch.size == 0:
        return "#D2B48C"
    b, g, r = patch.reshape(-1, 3).mean(axis=0)
    return "#{:02X}{:02X}{:02X}".format(int(r), int(g), int(b))


def decode(file):
    arr = np.frombuffer(file.getvalue(), np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def annotate(img, box, text, color=(174, 181, 15)):  # teal in BGR
    x, y, w, h = box
    cv2.rectangle(img, (x, y), (x + w, y + h), color, 3)
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
    top = max(0, y - th - 14)
    cv2.rectangle(img, (x, top), (x + tw + 12, top + th + 14), color, -1)
    cv2.putText(img, text, (x + 6, top + th + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)


# ---------- Sidebar ----------
with st.sidebar:
    st.header("Settings")
    margin = st.slider("Face crop margin", 0.0, 0.4, 0.1, 0.05)
    max_faces = st.slider("Max faces to analyse", 1, 5, 1)
    do_skin = st.toggle("Enable skin analysis", value=True)
    st.divider()
    st.caption("For best results: front-facing, evenly lit, no filters, no heavy makeup.")

# ---------- Input ----------
tab_up, tab_cam = st.tabs(["Upload photo", "Use camera"])
with tab_up:
    up = st.file_uploader("Upload a face photo", type=["jpg", "jpeg", "png", "webp"])
with tab_cam:
    cam = st.camera_input("Take a picture")

source = up or cam
if source is None:
    steps = [
        ("1", "Provide a photo", "Upload an image or take one with your camera."),
        ("2", "AI analysis", "The face is detected, then age, gender and skin condition are estimated."),
        ("3", "Review results", "See scores, skin tone and tips, then download your report."),
    ]
    for col, (n, t, d) in zip(st.columns(3), steps):
        col.markdown(
            f'<div class="card"><div class="step-num">{n}</div><div class="step-title">{t}</div>'
            f'<div class="step-text">{d}</div></div>',
            unsafe_allow_html=True,
        )
    st.stop()

bgr = decode(source)
if bgr is None:
    st.error("Could not read that image. Try a different file.")
    st.stop()

scale = 1280 / max(bgr.shape[:2])
if scale < 1:
    bgr = cv2.resize(bgr, None, fx=scale, fy=scale)

model = get_model()
faces = detect_faces(bgr)[:max_faces]
if not faces:
    st.warning("No face detected. Try a clearer, front-facing photo with good lighting.")
    st.image(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), use_container_width=True)
    st.stop()

# ---------- Analyse ----------
annotated = bgr.copy()
results = []
for box in faces:
    face = crop_face(bgr, box, margin)
    gender, conf, age = predict_age_gender(model, face)
    skin = analyze_skin(face) if do_skin else None
    annotate(annotated, box, f"{gender}, ~{age:.0f}y")
    results.append((face, gender, conf, age, skin))

annotated = render_hud(bgr, [dict(box=b, gender=r[1], conf=r[2], age=r[3], skin=r[4]) for b, r in zip(faces, results)])
render_dashboard(results, annotated)
history_panel()
st.stop()

# ---------- Layout ----------
left, right = st.columns([1.1, 1])
with left:
    st.markdown("#### Detection")
    st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), use_container_width=True)

    csv = "face,gender,confidence_pct,age,skin_score,skin_tone\n"
    for i, (_, g, c, a, s) in enumerate(results, 1):
        csv += f"{i},{g},{c * 100:.0f},{a:.0f},{'' if not s else round(s['overall'])},{'' if not s else s['tone']}\n"
    d1, d2 = st.columns(2)
    d1.download_button("Download annotated image", cv2.imencode(".png", annotated)[1].tobytes(),
                       "faceinsight_result.png", "image/png", use_container_width=True)
    d2.download_button("Download report (CSV)", csv, "faceinsight_report.csv", "text/csv",
                       use_container_width=True)

with right:
    names = [f"Face {i + 1}" for i in range(len(results))]
    holder = st.tabs(names) if len(results) > 1 else [st.container()]
    for tab, (face, gender, conf, age, skin) in zip(holder, results):
        with tab:
            c1, c2 = st.columns(2)
            c1.markdown(kpi("Estimated age", f"{age:.0f}",
                            f"{age_group(age)} &middot; range {max(1, age - 5):.0f}-{age + 5:.0f}"),
                        unsafe_allow_html=True)
            c2.markdown(kpi("Gender", gender, f"{conf * 100:.0f}% confidence"), unsafe_allow_html=True)

            if do_skin:
                if skin is None:
                    st.warning("Not enough visible skin to analyse. Try better lighting or a closer photo.")
                else:
                    label, bg, fg = rating(skin["overall"])
                    st.markdown(
                        '<div class="card"><div class="skin-top">' + gauge(skin["overall"])
                        + '<div><div class="kpi-label">Skin tone</div>'
                        + f'<div class="tone"><span class="swatch" style="background:{skin_swatch(face)}"></span>{skin["tone"]}</div>'
                        + f'<span class="rating" style="background:{bg};color:{fg}">Skin health: {label}</span></div></div>'
                        + bar("Evenness", skin["evenness"])
                        + bar("Smoothness", skin["smoothness"])
                        + bar("Redness", skin["redness"], good_high=False)
                        + bar("Oiliness / shine", skin["oiliness"], good_high=False)
                        + bar("Dark spots", min(100, skin["spots"] * 5), good_high=False)
                        + "</div>",
                        unsafe_allow_html=True,
                    )
                    with st.expander("General skincare tips", expanded=True):
                        for t in skin_tips(skin):
                            st.write(f"- {t}")

st.markdown(
    '<p class="note">Estimates are AI and image-processing approximations for educational use only. '
    "Age and gender predictions can be wrong, and skin results are not a medical diagnosis.</p>",
    unsafe_allow_html=True,
)





