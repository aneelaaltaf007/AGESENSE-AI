import sys
from pathlib import Path
import cv2, joblib, streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ml_age"))

@st.cache_resource(show_spinner="Loading the classical ML model...")
def _load():
    from features import Encoder
    saved = joblib.load(ROOT / "models" / "agegroup_ml.joblib")
    enc = Encoder(saved["features"], saved["pretrained"], saved["flip"])
    return enc, saved["groups"], saved["pipeline"]

def classical_age(face_bgr):
    """Returns (age group label, confidence percent) from your trained classical ML model."""
    enc, groups, pipe = _load()
    face = Image.fromarray(cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB))
    prob = pipe.predict_proba(enc.encode([face]))[0]
    i = int(prob.argmax())
    return str(groups[i]), round(float(prob[i]) * 100)