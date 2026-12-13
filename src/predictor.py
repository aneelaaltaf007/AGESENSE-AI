from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "age_gender_model.keras"
IMG = 128
_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def load_model():
    return tf.keras.models.load_model(MODEL_PATH, compile=False)


def detect_faces(bgr):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    faces = _cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
    faces = sorted([tuple(int(v) for v in f) for f in faces], key=lambda f: f[2] * f[3], reverse=True)
    return faces  # largest face first


def crop_face(bgr, box, margin=0.1):
    x, y, w, h = box
    m = int(margin * w)
    x0, y0 = max(0, x - m), max(0, y - m)
    x1, y1 = min(bgr.shape[1], x + w + m), min(bgr.shape[0], y + h + m)
    return bgr[y0:y1, x0:x1]


def predict_age_gender(model, face_bgr):
    rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
    rgb = cv2.resize(rgb, (IMG, IMG)).astype("float32")
    gender_p, age = model.predict(rgb[None], verbose=0)
    p_female = float(gender_p[0][0])
    gender = "Female" if p_female >= 0.5 else "Male"
    confidence = p_female if p_female >= 0.5 else 1 - p_female
    return gender, confidence, max(1.0, float(age[0][0]) * 100)
