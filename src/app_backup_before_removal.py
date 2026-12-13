import sys
from pathlib import Path
import cv2
import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
sys.path.append(str(ROOT / "src"))
from face_utils import crop_face, detect_faces, load_model, predict_age_gender
from health_rules import (age_gap_message, age_group_tips, bmi, bmi_category,
                          daily_calories, sleep_range, water_litres)
from report_pdf import make_pdf
from skin_advice import color_advice, exercise_plan, skin_concerns, undertone
from skin_analysis import skin_tone, texture_score

MODEL_MAE = 8.0  # replace with the MAE printed by evaluate_model.py
TEAL, DARK = "#0FA3B1", "#0B5560"
CP_OPTIONS = ["None / asymptomatic", "Atypical angina", "Non-anginal pain", "Typical angina"]  # dataset codes 0..3

st.set_page_config(page_title="HealthLens", page_icon=":stethoscope:", layout="wide")

st.markdown(f"""
<style>
.block-container {{padding-top: 1.5rem; max-width: 1200px;}}
#MainMenu, footer {{visibility: hidden;}}
section[data-testid="stSidebar"] {{background: linear-gradient(180deg, {DARK}, #0a7683);}}
section[data-testid="stSidebar"] * {{color: #eafcfd !important;}}
.hero {{background: linear-gradient(120deg, {DARK}, {TEAL}); color: white; padding: 34px 38px;
        border-radius: 22px; margin-bottom: 22px;}}
.hero h1 {{color: white; margin: 0 0 6px 0; font-size: 2.3rem;}}
.hero p {{color: #dff7f9; margin: 0; font-size: 1.05rem;}}
.card {{background: white; border: 1px solid #d9eef1; border-radius: 18px; padding: 20px 22px;
        box-shadow: 0 4px 14px rgba(15,163,177,0.08); margin-bottom: 14px;}}
.card h4 {{margin: 0 0 8px 0; color: {DARK};}}
.kpi {{background: white; border: 1px solid #d9eef1; border-radius: 16px; padding: 16px 18px;
       box-shadow: 0 4px 14px rgba(15,163,177,0.08);}}
.kpi .l {{font-size: 0.78rem; text-transform: uppercase; letter-spacing: .06em; color: #5b8189;}}
.kpi .v {{font-size: 1.8rem; font-weight: 700; color: {DARK}; line-height: 1.2;}}
.kpi .s {{font-size: 0.85rem; color: #5b8189;}}
.bar {{background: #e6f3f5; border-radius: 10px; height: 12px; overflow: hidden;}}
.bar > div {{height: 100%; border-radius: 10px;}}
.sw {{display: inline-block; width: 92px; margin: 4px 8px 10px 0; text-align: center; font-size: 0.8rem;}}
.sw span {{display: block; height: 54px; border-radius: 12px; border: 1px solid #00000022; margin-bottom: 4px;}}
.pill {{display: inline-block; padding: 3px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 600;}}
.disc {{font-size: 0.8rem; color: #6b8f96; border-top: 1px solid #d9eef1; padding-top: 10px; margin-top: 26px;}}
</style>""", unsafe_allow_html=True)


# ---------------- helpers ----------------
@st.cache_resource
def get_model():
    return load_model()


def kpi(label, value, sub=""):
    return f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>'


def card(title, body):
    st.markdown(f'<div class="card"><h4>{title}</h4>{body}</div>', unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def swatches(colors):
    return "".join(f'<div class="sw"><span style="background:{h}"></span>{n}</div>' for n, h in colors)


def level_color(level):
    return {"Low": "#4cb782", "Moderate": "#f2b84b", "High": "#e66b6b"}[level]


def gauge(value, title, lo, hi, steps):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=value, title={"text": title},
                                 gauge={"axis": {"range": [lo, hi]}, "bar": {"color": DARK}, "steps": steps}))
    fig.update_layout(height=250, margin=dict(t=50, b=10, l=25, r=25), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def risk_gauge(p, title):
    return gauge(round(p * 100, 1), title, 0, 100,
                 [{"range": [0, 30], "color": "#b7e4c7"}, {"range": [30, 60], "color": "#ffe8a3"},
                  {"range": [60, 100], "color": "#f4a6a6"}])


def read_image(file):
    return cv2.imdecode(np.frombuffer(file.getvalue(), np.uint8), cv2.IMREAD_COLOR)


S = st.session_state

# ---------------- sidebar ----------------
st.sidebar.markdown("## HealthLens")
st.sidebar.caption("Age gap, skin, style and health in one place")
page = st.sidebar.radio("Navigate", ["Home", "Face & Skin Scan", "Health Check", "Report"], label_visibility="collapsed")
st.sidebar.markdown("---")
st.sidebar.caption("Wellness screening tool, not a medical diagnosis. Images are processed in memory and not stored.")

# ================= HOME =================
if page == "Home":
    hero("HealthLens", "Apparent age, skin analysis, colour matching and a personal health plan from one photo.")
    c1, c2, c3, c4 = st.columns(4)
    for col, t, d in [(c1, "Age gap", "Apparent age vs your real age"),
                      (c2, "Skin check", "Redness, dark circles, oil, spots"),
                      (c3, "Your colours", "Palette for your skin tone"),
                      (c4, "Health plan", "BMI, risk, exercise, sleep")]:
        col.markdown(kpi(t, "", d), unsafe_allow_html=True)
    st.write("")
    card("How to use it", "1. Open <b>Face &amp; Skin Scan</b> and upload a clear, front-facing photo in good light.<br>"
                          "2. Open <b>Health Check</b> and fill in your details.<br>"
                          "3. Open <b>Report</b> and download your PDF.")
    st.markdown('<div class="disc">HealthLens gives wellness estimates for education. It does not diagnose any condition. '
                'See a doctor or dermatologist for medical concerns.</div>', unsafe_allow_html=True)

# ================= FACE & SKIN =================
elif page == "Face & Skin Scan":
    hero("Face & Skin Scan", "Upload a photo or use your webcam. Use natural light, no filters, no heavy makeup.")
    t1, t2 = st.tabs(["Upload photo", "Webcam"])
    with t1:
        up = st.file_uploader("Front-facing photo", type=["jpg", "jpeg", "png"])
    with t2:
        cam = st.camera_input("Take a photo")
    file = cam or up
    actual = st.number_input("Your real age (to compute the age gap)", 1, 100, int(S.get("scan", {}).get("actual", 25)))

    if file:
        img = read_image(file)
        faces = detect_faces(img)
        if not faces:
            st.error("No face found. Use better light and face the camera directly.")
        else:
            x, y, w, h = faces[0]
            face = crop_face(img, faces[0])
            with st.spinner("Analysing your face and skin..."):
                gender, conf, age = predict_age_gender(get_model(), face)
                tone, tex = skin_tone(face), texture_score(face)
                concerns = skin_concerns(face)
                under = undertone(face)
                palette, depth_note = color_advice(tone["ita"] if tone else None, under)
            gap, msg = age_gap_message(age, actual, MODEL_MAE)
            S["scan"] = dict(age=age, gender=gender, conf=conf, actual=actual, gap=gap, msg=msg, tone=tone,
                             tex=tex, concerns={k: (v[0], v[1]) for k, v in concerns.items()}, under=under,
                             best=[n for n, _ in palette["best"]], avoid=[n for n, _ in palette["avoid"]])

            shown = img.copy()
            cv2.rectangle(shown, (x, y), (x + w, y + h), (177, 163, 15), 4)
            left, right = st.columns([1, 1.3])
            left.image(cv2.cvtColor(shown, cv2.COLOR_BGR2RGB), width="stretch")
            if len(faces) > 1:
                left.info(f"{len(faces)} faces found. Analysing the largest one.")
            with right:
                k1, k2, k3 = st.columns(3)
                k1.markdown(kpi("Apparent age", f"{age:.0f}", "years"), unsafe_allow_html=True)
                k2.markdown(kpi("Gender", gender, f"{conf * 100:.0f}% confidence"), unsafe_allow_html=True)
                k3.markdown(kpi("Age gap", f"{gap:+.0f}", "apparent - real"), unsafe_allow_html=True)
                st.write("")
                st.info(msg)

            a, b, c = st.tabs(["Skin check", "Colours for you", "Skin tone"])
            with a:
                cols = st.columns(2)
                for i, (name, (score, level, tip)) in enumerate(concerns.items()):
                    col = cols[i % 2]
                    col.markdown(
                        f'<div class="card"><h4>{name} <span class="pill" style="background:{level_color(level)}22;'
                        f'color:{level_color(level)}">{level}</span></h4>'
                        f'<div class="bar"><div style="width:{max(score, 3):.0f}%;background:{level_color(level)}"></div></div>'
                        f'<p style="margin:10px 0 0 0;font-size:0.9rem;color:#46666d">{tip}</p></div>',
                        unsafe_allow_html=True)
                st.caption("Scores come from image analysis of your cheeks, under-eyes and forehead. "
                           "Lighting and camera quality change them. This is a cosmetic estimate, not a diagnosis.")
            with b:
                card(f"Your undertone looks <b>{under}</b>", f"<p>{depth_note}</p>")
                card("Colours that suit you", swatches(palette["best"]))
                card("Colours to avoid near your face", swatches(palette["avoid"]))
            with c:
                if tone:
                    card(f"{tone['category']} (ITA {tone['ita']:.0f}&deg;)",
                         f'<span style="display:inline-block;width:60px;height:30px;border-radius:8px;background:{tone["hex"]};'
                         f'vertical-align:middle;margin-right:10px"></span>{tone["advice"]}')
                else:
                    st.warning("Not enough skin area detected for tone analysis.")
                st.write(f"Forehead texture score: **{tex:.0f}/100** (heuristic, higher means more fine lines)")

# ================= HEALTH CHECK =================
elif page == "Health Check":
    hero("Health Check", "Enter your details to get BMI, risk estimates, an exercise plan and daily targets.")
    scan = S.get("scan", {})

    def render(r):
        c1, c2, c3 = st.columns(3)
        c1.plotly_chart(gauge(round(r["bmi"], 1), f"BMI ({r['cat']})", 10, 45,
                              [{"range": [10, 18.5], "color": "#ffe8a3"}, {"range": [18.5, 25], "color": "#b7e4c7"},
                               {"range": [25, 30], "color": "#ffe8a3"}, {"range": [30, 45], "color": "#f4a6a6"}]),
                        width="stretch")
        for col, task in [(c2, "diabetes"), (c3, "heart")]:
            if task in r["risk"]:
                col.plotly_chart(risk_gauge(r["risk"][task], f"{task.title()} risk (%)"), width="stretch")
            else:
                col.warning(f"{task} model unavailable. Run train_health.py")
        k1, k2, k3 = st.columns(3)
        k1.markdown(kpi("Daily calories", f"{r['cal']:.0f}", "kcal to maintain weight"), unsafe_allow_html=True)
        k2.markdown(kpi("Water", f"{r['water']} L", "per day"), unsafe_allow_html=True)
        k3.markdown(kpi("Sleep goal", f"{r['sleep'][0]}-{r['sleep'][1]} h", f"you sleep {r['sleep'][2]} h"),
                    unsafe_allow_html=True)
        st.write("")
        if r["smoker"] == "Yes":
            st.warning("Smoking raises heart risk and speeds up skin ageing. Consider a quit program.")
        l, rr = st.columns(2)
        with l:
            card("Exercise plan for you", "<br>".join("&bull; " + p for p in r["exercise"]))
        with rr:
            card("Tips for your age group", "<br>".join("&bull; " + t for t in r["tips"]))
        st.caption("Risk percentages are screening hints from small public datasets, not a diagnosis.")

    with st.form("health_form"):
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
        fbs = n.selectbox("Fasting sugar above 120 mg/dL", ["No", "Yes"])
        cp = o.selectbox("Chest pain type", CP_OPTIONS)
        exang = st.selectbox("Chest pain during exercise", ["No", "Yes"])
        submit = st.form_submit_button("Analyse my health", type="primary")

    if submit:
        bm = bmi(weight, height)
        _, cal = daily_calories(weight, height, age, gender, activity)
        lo, hi = sleep_range(age)
        r = {"name": name, "age": age, "gender": gender, "bmi": bm, "cat": bmi_category(bm), "cal": cal,
             "water": water_litres(weight), "sleep": (lo, hi, sleep), "risk": {}, "smoker": smoker,
             "tips": age_group_tips(age), "exercise": exercise_plan(age, bm, activity)}
        inputs = {
            "diabetes": dict(Pregnancies=preg, Glucose=glucose, BloodPressure=dbp, BMI=bm, Age=age),
            "heart": dict(age=age, sex=1 if gender == "Male" else 0, cp=CP_OPTIONS.index(cp), trestbps=sbp,
                          chol=chol, fbs=int(fbs == "Yes"), exang=int(exang == "Yes")),
        }
        for task, vals in inputs.items():
            path = ROOT / "models" / f"{task}.joblib"
            if path.exists():
                try:
                    pack = joblib.load(path)
                    r["risk"][task] = float(pack["model"].predict_proba(pd.DataFrame([vals])[pack["features"]])[0][1])
                except Exception as err:
                    st.warning(f"{task} model error: {err}")
        S["health_result"] = r

    if S.get("health_result"):
        render(S["health_result"])

# ================= REPORT =================
elif page == "Report":
    hero("Your Report", "Download everything as a PDF.")
    scan, hl = S.get("scan"), S.get("health_result")
    if not scan or not hl:
        st.info("Complete Face & Skin Scan and Health Check first.")
    else:
        skin_lines = ([f"Skin tone: {scan['tone']['category']} (ITA {scan['tone']['ita']:.0f} deg)", scan["tone"]["advice"]]
                      if scan["tone"] else ["Skin tone: not enough skin area detected."])
        skin_lines += [f"{k}: {lvl} ({sc:.0f}/100)" for k, (sc, lvl) in scan["concerns"].items()]
        sec = {
            "Face analysis": [f"Apparent age {scan['age']:.0f} | Real age {scan['actual']} | Gap {scan['gap']:+.0f} years",
                              scan["msg"], f"Detected gender: {scan['gender']} ({scan['conf'] * 100:.0f}% confidence)"],
            "Skin": skin_lines,
            "Colours": [f"Undertone: {scan['under']}", "Best colours: " + ", ".join(scan["best"]),
                        "Avoid near face: " + ", ".join(scan["avoid"])],
            "Health": [f"BMI {hl['bmi']:.1f} ({hl['cat']})", f"Daily calories about {hl['cal']:.0f} kcal",
                       f"Water {hl['water']} L/day", f"Sleep goal {hl['sleep'][0]}-{hl['sleep'][1]} h"]
                      + [f"{k.title()} risk estimate: {v * 100:.0f}%" for k, v in hl["risk"].items()],
            "Exercise plan": hl["exercise"],
            "Tips": hl["tips"],
        }
        st.download_button("Download PDF report", make_pdf({"name": hl["name"], "sections": sec}),
                           file_name="healthlens_report.pdf", mime="application/pdf", type="primary")
        st.success("Your report is ready.")

st.markdown('<div class="disc">HealthLens is a wellness screening tool, not a medical diagnosis. '
            'Consult a qualified professional for health decisions.</div>', unsafe_allow_html=True)