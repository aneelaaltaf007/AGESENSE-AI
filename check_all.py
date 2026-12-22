import glob, os, sys, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app_pro")]
results = []

def test(name, fn):
    try:
        out = fn()
        results.append((name, "PASS", out or ""))
    except Exception as e:
        results.append((name, "FAIL", f"{type(e).__name__}: {e}"))
        traceback.print_exc(limit=1)

import cv2, numpy as np
imgs = glob.glob(str(ROOT / "dataset" / "**" / "*.jpg"), recursive=True)
img = cv2.imread(imgs[0]) if imgs else None
face = {}

def t_data():
    assert img is not None, "no .jpg found in dataset folder"
    return imgs[0]
def t_engine():
    from app_live import AgeEngine
    e = AgeEngine(); face["e"] = e
    boxes = e.detect(cv2.resize(img, (400, 400)))
    return f"{len(boxes)} face(s) found"
def t_age():
    e = face["e"]; p = e.classify([img])[0]
    return f"{e.labels[int(p.argmax())]} ({float(p.max())*100:.0f}%)"
def t_gender():
    from face_utils import load_model, predict_age_gender
    g, c, a = predict_age_gender(load_model(), img); face["g"] = (g, c)
    return f"{g} ({float(c)*100:.0f}%)"
def t_skin():
    from skin_extra import skin_tone, texture_score
    from skin_advice import skin_concerns, undertone, color_advice
    tone = skin_tone(img); u = undertone(img); c = skin_concerns(img)
    color_advice(tone["ita"] if tone else None, u); texture_score(img)
    return f"tone={tone['category'] if tone else None}, undertone={u}, {len(c)} concerns"
def t_health():
    from health_rules import bmi, bmi_category, daily_calories, sleep_range, water_litres, age_group_tips
    from skin_advice import exercise_plan
    b = bmi(65, 170); daily_calories(65, 170, 25, "Male", "Light"); sleep_range(25); water_litres(65)
    age_group_tips(25); exercise_plan(25, b, "Light")
    return f"BMI {b:.1f} {bmi_category(b)}"
def t_pdf():
    from report_pdf import make_pdf
    d = make_pdf({"name": "Test", "sections": {"A": ["line"]}})
    return f"{len(d)} bytes"
def t_cam():
    import av, streamlit_webrtc
    cap = cv2.VideoCapture(0); ok, _ = cap.read(); cap.release()
    assert ok, "OpenCV could not read the camera (close other apps using it)"
    return "camera opens"
def t_ai():
    import anthropic
    return "key found" if os.environ.get("ANTHROPIC_API_KEY") else "library OK, but ANTHROPIC_API_KEY not set (chat will be disabled)"

for n, f in [("Dataset photo", t_data), ("Face detector + age transformer", t_engine), ("Age prediction", t_age),
             ("Gender model", t_gender), ("Skin analysis", t_skin), ("Health rules", t_health),
             ("PDF report", t_pdf), ("Webcam libraries + camera", t_cam), ("AI assistant", t_ai)]:
    test(n, f)

print("\n===== RESULT =====")
for n, s, o in results:
    print(f"{s:5} {n}: {o}")