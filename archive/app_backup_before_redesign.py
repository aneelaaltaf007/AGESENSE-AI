import sys
from pathlib import Path

import cv2
import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.append("src")
from health_predict import predict_diabetes, predict_heart

ROOT = Path(__file__).parent
sys.path.append(str(ROOT / "src"))
from face_utils import crop_face, detect_faces, load_model, predict_age_gender
from health_rules import *
from report_pdf import make_pdf
from skin_analysis import skin_tone, texture_score

MODEL_MAE = 8.0  # update with your test-set MAE after evaluation

st.set_page_config(page_title="HealthLens", page_icon="🩺", layout="wide")
st.markdown("""<style>
.block-container{padding-top:2rem}
div[data-testid="stMetric"]{background:#f1fafb;border:1px solid #cfeef1;border-radius:14px;padding:14px}
h1,h2,h3{color:#0b7a85}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def get_model():
    return load_model()


def gauge(value, title, lo, hi, steps):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=value, title={"text": title},
                                 gauge={"axis": {"range": [lo, hi]}, "bar": {"color": "#0b7a85"}, "steps": steps}))
    fig.update_layout(height=260, margin=dict(t=50, b=10, l=20, r=20))
    return fig


def risk_gauge(p, title):
    return gauge(round(p * 100, 1), title, 0, 100,
                 [{"range": [0, 30], "color": "#b7e4c7"}, {"range": [30, 60], "color": "#ffe8a3"},
                  {"range": [60, 100], "color": "#f4a6a6"}])


def read_image(file):
    return cv2.imdecode(np.frombuffer(file.getvalue(), np.uint8), cv2.IMREAD_COLOR)


st.sidebar.title("🩺 HealthLens")
page = st.sidebar.radio("Navigate", ["Home", "Face Scan", "Health Check", "Report"])
st.sidebar.caption("Wellness screening tool, not a medical diagnosis. Images are not stored.")
S = st.session_state

# ---------------- HOME ----------------
if page == "Home":
    st.title("HealthLens")
    st.subheader("Apparent age, skin analysis and personal health check in one app")
    st.write("1. **Face Scan**: predicts age and gender, compares with your real age, and analyses skin tone.\n\n"
             "2. **Health Check**: BMI, calories, sleep, water, and diabetes/heart risk.\n\n"
             "3. **Report**: download your PDF.")

# ---------------- FACE SCAN ----------------
elif page == "Face Scan":
    st.title("Face Scan")
    tab1, tab2 = st.tabs(["Upload photo", "Webcam"])
    with tab1:
        up = st.file_uploader("Upload a clear, front-facing photo", type=["jpg", "jpeg", "png"])
    with tab2:
        cam = st.camera_input("Take a photo")
    file = up or cam
    actual = st.number_input("Your real age (to compute the age gap)", 1, 100, 25)

    if file:
        img = read_image(file)
        faces = detect_faces(img)
        if not faces:
            st.error("No face found. Use better light and face the camera.")
        else:
            x, y, w, h = faces[0]
            face = crop_face(img, faces[0])
            with st.spinner("Analysing..."):
                gender, conf, age = predict_age_gender(get_model(), face)
                tone, tex = skin_tone(face), texture_score(face)
            shown = img.copy()
            cv2.rectangle(shown, (x, y), (x + w, y + h), (177, 163, 15), 3)
            c1, c2 = st.columns([1, 1.2])
            c1.image(cv2.cvtColor(shown, cv2.COLOR_BGR2RGB), use_container_width=True)
            if len(faces) > 1:
                c1.info(f"{len(faces)} faces found. Analysing the largest one.")
            with c2:
                m1, m2, m3 = st.columns(3)
                m1.metric("Apparent age", f"{age:.0f}")
                m2.metric("Gender", gender)
                m3.metric("Confidence", f"{conf * 100:.0f}%")
                gap, msg = age_gap_message(age, actual, MODEL_MAE)
                st.metric("Age gap (apparent - real)", f"{gap:+.0f} years")
                st.write(msg)
                if tone:
                    st.markdown(f"**Skin tone:** {tone['category']} (ITA {tone['ita']:.0f}°) "
                                f"<span style='background:{tone['hex']};padding:2px 18px;border-radius:6px'>&nbsp;</span>",
                                unsafe_allow_html=True)
                    st.write("☀️ " + tone["advice"])
                else:
                    st.warning("Not enough skin area detected for tone analysis.")
                st.write(f"**Skin texture score:** {tex:.0f}/100 (heuristic; higher means more fine lines/texture)")
            S["scan"] = dict(age=age, gender=gender, conf=conf, actual=actual, gap=gap, msg=msg,
                             tone=tone, tex=tex)

# ---------------- HEALTH CHECK ----------------
elif page == "Health Check":
    st.title("Health Check")
    scan = S.get("scan", {})
    with st.form("health"):
        a, b, c = st.columns(3)
        name = a.text_input("Name", "User")
        age = b.number_input("Age", 1, 100, int(scan.get("actual", 25)))
        gender = c.selectbox("Gender", ["Male", "Female"], index=0 if scan.get("gender", "Male") == "Male" else 1)
        d, e, f = st.columns(3)
        height = d.number_input("Height (cm)", 100, 220, 170)
        weight = e.number_input("Weight (kg)", 20, 250, 70)
        activity = f.selectbox("Activity level", ["Sedentary", "Light", "Moderate", "Active"], index=1)
        g, h, i = st.columns(3)
        sleep = g.slider("Sleep (hours)", 3.0, 12.0, 7.0, 0.5)
        smoker = h.selectbox("Smoker", ["No", "Yes"])
        glucose = i.number_input("Blood glucose (mg/dL)", 50, 300, 100)
        j, k, l = st.columns(3)
        sbp = j.number_input("Systolic BP (mmHg)", 80, 220, 120)
        dbp = k.number_input("Diastolic BP (mmHg)", 40, 140, 80)
        chol = l.number_input("Cholesterol (mg/dL)", 100, 600, 190)
        m, n, o = st.columns(3)
        preg = m.number_input("Pregnancies (0 if male)", 0, 15, 0)
        fbs = n.selectbox("Fasting sugar > 120 mg/dL", ["No", "Yes"])
        cp = o.selectbox("Chest pain type", ["Typical angina", "Atypical angina", "Non-anginal", "None/asymptomatic"], index=3)
        exang = st.selectbox("Chest pain during exercise", ["No", "Yes"])
        go_btn = st.form_submit_button("Analyse my health")

    if go_btn:
        bm = bmi(weight, height)
        bmr, cal = daily_calories(weight, height, age, gender, activity)
        lo, hi = sleep_range(age)
        r = {"name": name, "age": age, "gender": gender, "bmi": bm, "cat": bmi_category(bm),
             "cal": cal, "water": water_litres(weight), "sleep": (lo, hi, sleep), "risk": {}}

        c1, c2, c3 = st.columns(3)
        c1.plotly_chart(gauge(round(bm, 1), f"BMI ({r['cat']})", 10, 45,
                              [{"range": [10, 18.5], "color": "#ffe8a3"}, {"range": [18.5, 25], "color": "#b7e4c7"},
                               {"range": [25, 30], "color": "#ffe8a3"}, {"range": [30, 45], "color": "#f4a6a6"}]),
                        use_container_width=True)
        for col, task, vals in [
            (c2, "diabetes", dict(Pregnancies=preg, Glucose=glucose, BloodPressure=dbp, BMI=bm, Age=age)),
            (c3, "heart", dict(age=age, sex=1 if gender == "Male" else 0, cp=["Typical angina", "Atypical angina", "Non-anginal", "None/asymptomatic"].index(cp),
                               trestbps=sbp, chol=chol, fbs=int(fbs == "Yes"), exang=int(exang == "Yes"))),
        ]:
            path = ROOT / "models" / f"{task}.joblib"
            if path.exists():
                pack = joblib.load(path)
                p = float(pack["model"].predict_proba(pd.DataFrame([vals])[pack["features"]])[0][1])
                r["risk"][task] = p
                col.plotly_chart(risk_gauge(p, f"{task.title()} risk (%)"), use_container_width=True)
            else:
                col.warning(f"{task}.joblib missing. Run train_health.py")

        st.write(f"**Daily calories:** about {cal:.0f} kcal | **Water:** {r['water']} L | **Sleep goal:** {lo}-{hi} h (you: {sleep} h)")
        if smoker == "Yes":
            st.warning("Smoking raises heart and skin-ageing risk. Consider a quit program.")
        tips = age_group_tips(age)
        for t in tips:
            st.success(t)
        r["tips"] = tips
        r["smoker"] = smoker
        S["health_result"] = r

# ---------------- REPORT ----------------
elif page == "Report":
    st.title("Report")
    scan, hl = S.get("scan"), S.get("health_result") 
    if not scan or not hl:
        st.info("Complete Face Scan and Health Check first.")
    else:
        sec = {
            "Face analysis": [f"Apparent age: {scan['age']:.0f} | Real age: {scan['actual']} | Gap: {scan['gap']:+.0f} years",
                              scan["msg"], f"Detected gender: {scan['gender']} ({scan['conf'] * 100:.0f}% confidence)"],
            "Skin": ([f"Skin tone: {scan['tone']['category']} (ITA {scan['tone']['ita']:.0f})", scan["tone"]["advice"]]
                     if scan["tone"] else ["Not enough skin area detected."]) + [f"Texture score: {scan['tex']:.0f}/100"],
            "Health": [f"BMI: {hl['bmi']:.1f} ({hl['cat']})", f"Daily calories: {hl['cal']:.0f} kcal",
                       f"Water: {hl['water']} L/day", f"Sleep goal: {hl['sleep'][0]}-{hl['sleep'][1]} h"]
                      + [f"{k.title()} risk estimate: {v * 100:.0f}%" for k, v in hl["risk"].items()],
            "Tips": hl["tips"],
        }
        st.download_button("⬇️ Download PDF report", make_pdf({"name": hl["name"], "sections": sec}),
                           file_name="healthlens_report.pdf", mime="application/pdf")
        st.write("Report is ready.")