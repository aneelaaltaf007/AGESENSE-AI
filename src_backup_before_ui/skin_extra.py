import math
import cv2
import numpy as np

def _skin_pixels(face_bgr):
    ycc = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2YCrCb)
    mask = cv2.inRange(ycc, (0, 133, 77), (255, 173, 127)) > 0
    return mask

ADVICE = {
    "Very light": "Very light skin burns easily. Use SPF 50 and reapply every 2 hours outdoors.",
    "Light": "Light skin burns quickly. Use SPF 30-50 daily and wear a hat in strong sun.",
    "Intermediate": "Intermediate skin can burn and tan. Use SPF 30 daily.",
    "Tan": "Tan skin burns less often but still needs SPF 30 daily.",
    "Brown": "Brown skin burns rarely but can still be sun damaged. Use SPF 30 daily.",
    "Dark": "Dark skin has more natural protection, but SPF 30 is still recommended for the face.",
}

def _category(ita):
    if ita > 55: return "Very light"
    if ita > 41: return "Light"
    if ita > 28: return "Intermediate"
    if ita > 10: return "Tan"
    if ita > -30: return "Brown"
    return "Dark"

def skin_tone(face_bgr):
    """Returns a dict (category, ita, hex, advice) or None if not enough skin is visible."""
    mask = _skin_pixels(face_bgr)
    if mask.sum() < 0.05 * mask.size:
        return None
    lab = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = float(np.median(lab[..., 0][mask])) * 100.0 / 255.0
    b = float(np.median(lab[..., 2][mask])) - 128.0
    ita = math.degrees(math.atan2(L - 50.0, b))
    b_, g_, r_ = [int(np.median(face_bgr[..., i][mask])) for i in range(3)]
    cat = _category(ita)
    return {"category": cat, "ita": ita, "hex": f"#{r_:02x}{g_:02x}{b_:02x}", "advice": ADVICE[cat]}

def texture_score(face_bgr):
    """Rough 0-100 score for the forehead (higher = more fine lines). A heuristic, not a diagnosis."""
    face = cv2.resize(face_bgr, (200, 200))
    forehead = cv2.cvtColor(face[20:60, 50:150], cv2.COLOR_BGR2GRAY)
    forehead = cv2.GaussianBlur(forehead, (3, 3), 0)
    return float(np.clip(cv2.Laplacian(forehead, cv2.CV_64F).var() / 4.0, 0, 100))