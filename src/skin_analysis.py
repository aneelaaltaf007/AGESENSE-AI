"""Lightweight OpenCV skin analysis (heuristics, NOT a medical diagnosis)."""
import cv2
import numpy as np

SIZE = 200


def _skin_mask(face_bgr):
    h, w = face_bgr.shape[:2]
    ycrcb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2YCrCb)
    mask = cv2.inRange(ycrcb, (0, 133, 77), (255, 173, 127))
    ellipse = np.zeros((h, w), np.uint8)
    cv2.ellipse(ellipse, (w // 2, int(h * 0.55)), (int(w * 0.38), int(h * 0.42)), 0, 0, 360, 255, -1)
    mask = cv2.bitwise_and(mask, ellipse)
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def _tone_label(ita):
    if ita > 55: return "Very light"
    if ita > 41: return "Light"
    if ita > 28: return "Intermediate"
    if ita > 10: return "Tan"
    if ita > -30: return "Brown"
    return "Dark"


def _clip(v, lo=0.0, hi=100.0):
    return float(max(lo, min(hi, v)))


def analyze_skin(face_bgr):
    if face_bgr is None or face_bgr.size == 0:
        return None
    face = cv2.resize(face_bgr, (SIZE, SIZE))
    mask = _skin_mask(face)
    px = mask > 0
    if px.sum() < 0.08 * SIZE * SIZE:
        return None

    lab = cv2.cvtColor(face, cv2.COLOR_BGR2LAB).astype("float32")
    L = lab[..., 0] * 100.0 / 255.0
    a = lab[..., 1] - 128.0
    b = lab[..., 2] - 128.0
    hsv = cv2.cvtColor(face, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)

    L_s, a_s, b_s = L[px], a[px], b[px]
    mean_L, std_L = float(L_s.mean()), float(L_s.std())

    ita = float(np.degrees(np.arctan2(mean_L - 50.0, float(b_s.mean()) + 1e-6)))
    tone = _tone_label(ita)

    evenness = _clip(100 - std_L * 3.5)
    lap = cv2.Laplacian(cv2.GaussianBlur(gray, (3, 3), 0), cv2.CV_32F)
    smoothness = _clip(100 - float(lap[px].var()) / 4.0)
    redness = _clip((float(a_s.mean()) - 8.0) * 8.0)
    shine_frac = float(((hsv[..., 2] > 235) & (hsv[..., 1] < 45))[px].mean())
    oiliness = _clip(shine_frac * 400.0)
    spots = float((L_s < np.median(L_s) - 12).mean() * 100.0)

    overall = _clip(0.35 * evenness + 0.25 * smoothness + 0.20 * (100 - redness)
                    + 0.10 * (100 - oiliness) + 0.10 * (100 - min(100.0, spots * 5)))

    return {
        "overall": overall, "tone": tone, "ita": ita, "evenness": evenness,
        "smoothness": smoothness, "redness": redness, "oiliness": oiliness,
        "spots": spots, "brightness": mean_L, "skin_coverage": float(px.mean() * 100),
    }


def skin_tips(m):
    tips = []
    if m["oiliness"] > 40:
        tips.append("Shine is high: use a gentle, oil-free cleanser and a lightweight moisturiser.")
    if m["redness"] > 55:
        tips.append("Noticeable redness: avoid harsh scrubs; consider soothing products (niacinamide, aloe).")
    if m["spots"] > 8:
        tips.append("Uneven dark areas: daily SPF 30+ sunscreen helps stop pigmentation getting worse.")
    if m["smoothness"] < 55:
        tips.append("Texture looks rough: regular hydration and gentle exfoliation (1-2x/week) may help.")
    if m["evenness"] < 55:
        tips.append("Tone looks uneven: check lighting first, then consider vitamin C in the morning.")
    if not tips:
        tips.append("Skin looks balanced. Keep up cleansing, moisturising and daily sunscreen.")
    tips.append("Drink enough water, sleep well, and see a dermatologist for any persistent concern.")
    return tips
