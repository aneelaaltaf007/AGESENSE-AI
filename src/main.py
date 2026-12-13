import cv2
import numpy as np
import streamlit as st

from auth import require_login, logout_button, save_history, history_panel
from dashboard import render_dashboard
from hud import render_hud
from predictor import crop_face, detect_faces, load_model, predict_age_gender
from skin_analysis import analyze_skin
from theme import theme_toggle

st.set_page_config(page_title="FaceInsight AI", layout="wide")
require_login()

st.markdown(
    """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.4rem; max-width: 1280px;}
.hero {background: linear-gradient(135deg,#0B1F3A 0%,#12325C 55%,#0E7490 100%);
       border-radius:22px; padding:28px 40px; margin-bottom:22px;
       box-shadow:0 10px 30px rgba(11,31,58,.25);}
.eyebrow {color:#5EEAD4; font-size:.75rem; font-weight:700; letter-spacing:.18em;}
.hero h1 {color:#fff !important; font-size:2.3rem; font-weight:800; margin:6px 0 8px; padding:0;}
.hero p {color:#CBD5E1 !important; font-size:1rem; margin:0;}
.card {background:#fff; border:1px solid #E2E8F0; border-radius:16px; padding:18px 20px;
       box-shadow:0 2px 10px rgba(15,23,42,.05); margin-bottom:14px;}
.step-num {display:inline-flex; width:34px; height:34px; border-radius:50%; background:#0FB5AE; color:#fff;
           align-items:center; justify-content:center; font-weight:700; margin-bottom:10px;}
.step-title {color:#0B1F3A; font-weight:700; font-size:1.05rem; margin-bottom:4px;}
.step-text {color:#64748B; font-size:.9rem;}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><span class="eyebrow">AI FACE ANALYTICS</span><h1>FaceInsight AI</h1>'
    "<p>Age, gender and skin insights from a single photo, with an AI assistant you can ask about your results.</p></div>",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Loading model...")
def get_model():
    return load_model()


def decode(file):
    arr = np.frombuffer(file.getvalue(), np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


with st.sidebar:
    logout_button()
    theme_toggle()
    st.header("Settings")
    margin = st.slider("Face crop margin", 0.0, 0.4, 0.1, 0.05)
    max_faces = st.slider("Max faces to analyse", 1, 5, 1)
    do_skin = st.toggle("Enable skin analysis", value=True)
    st.divider()
    st.caption("For best results: front-facing, evenly lit, no filters, no heavy makeup.")

tab_up, tab_cam = st.tabs(["Upload photo", "Use camera"])
with tab_up:
    up = st.file_uploader("Upload a face photo", type=["jpg", "jpeg", "png", "webp"])
with tab_cam:
    cam = st.camera_input("Take a picture")

source = up or cam
if source is None:
    steps = [
        ("1", "Provide a photo", "Upload an image or take one with your camera."),
        ("2", "AI analysis", "Age, gender and skin condition are estimated."),
        ("3", "Dashboard + AI chat", "Review results, then ask the assistant about your photo."),
    ]
    for col, (n, t, d) in zip(st.columns(3), steps):
        col.markdown(
            f'<div class="card"><div class="step-num">{n}</div><div class="step-title">{t}</div>'
            f'<div class="step-text">{d}</div></div>',
            unsafe_allow_html=True,
        )
    history_panel()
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
    st.image(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), width="stretch")
    st.stop()

results = []
for box in faces:
    face = crop_face(bgr, box, margin)
    gender, conf, age = predict_age_gender(model, face)
    skin = analyze_skin(face) if do_skin else None
    results.append((face, gender, conf, age, skin))

save_history(results)

annotated = render_hud(
    bgr,
    [dict(box=b, gender=r[1], conf=r[2], age=r[3], skin=r[4]) for b, r in zip(faces, results)],
)

render_dashboard(results, annotated)
history_panel()