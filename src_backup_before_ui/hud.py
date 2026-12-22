"""Futuristic HUD renderer for FaceInsight AI (OpenCV only)."""
import cv2
import numpy as np

TEAL = (212, 234, 94)
CYAN = (248, 189, 56)
WHITE = (255, 255, 255)
MUTED = (184, 170, 148)
PANEL = (92, 56, 26)
EDGE = (150, 120, 50)
GOOD, WARN, BAD = (129, 185, 16), (11, 158, 245), (68, 68, 239)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def _level(score):
    return GOOD if score >= 65 else WARN if score >= 40 else BAD


def _text(img, txt, org, scale, color, th=1):
    cv2.putText(img, txt, org, FONT, scale, color, th, cv2.LINE_AA)


def _ctext(img, txt, cx, y, scale, color, th=1):
    (tw, _), _ = cv2.getTextSize(txt, FONT, scale, th)
    _text(img, txt, (int(cx - tw / 2), int(y)), scale, color, th)


def _rrect(img, x1, y1, x2, y2, color, r=14, th=-1):
    r = max(1, min(r, (y2 - y1) // 2, (x2 - x1) // 2))
    if th < 0:
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r), (x1 + r, y2 - r), (x2 - r, y2 - r)):
            cv2.circle(img, (cx, cy), r, color, -1)
    else:
        cv2.line(img, (x1 + r, y1), (x2 - r, y1), color, th, cv2.LINE_AA)
        cv2.line(img, (x1 + r, y2), (x2 - r, y2), color, th, cv2.LINE_AA)
        cv2.line(img, (x1, y1 + r), (x1, y2 - r), color, th, cv2.LINE_AA)
        cv2.line(img, (x2, y1 + r), (x2, y2 - r), color, th, cv2.LINE_AA)
        for cx, cy, a in ((x1 + r, y1 + r, 180), (x2 - r, y1 + r, 270),
                          (x1 + r, y2 - r, 90), (x2 - r, y2 - r, 0)):
            cv2.ellipse(img, (cx, cy), (r, r), 0, a, a + 90, color, th, cv2.LINE_AA)


def _brackets(img, x1, y1, x2, y2, L, color, th):
    for px, py, dx, dy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
        cv2.line(img, (px, py), (px + dx * L, py), color, th, cv2.LINE_AA)
        cv2.line(img, (px, py), (px, py + dy * L), color, th, cv2.LINE_AA)


def _panels(canvas, rows, x, y0, cw, chh, gap, s):
    """rows = [(label, value_text, (percent, color) or None)]"""
    ov = canvas.copy()
    for i in range(len(rows)):
        y = y0 + i * (chh + gap)
        _rrect(ov, x, y, x + cw, y + chh, PANEL, int(14 * s))
    canvas = cv2.addWeighted(ov, 0.75, canvas, 0.25, 0)
    for i, (label, value, bar) in enumerate(rows):
        y = y0 + i * (chh + gap)
        _rrect(canvas, x, y, x + cw, y + chh, EDGE, int(14 * s), 1)
        _text(canvas, label, (x + int(14 * s), y + int(20 * s)), 0.42 * s, MUTED, 1)
        _text(canvas, value, (x + int(14 * s), y + int(44 * s)), 0.64 * s, WHITE, 2)
        if bar is not None:
            pct, col = bar
            bx1, bx2, by = x + int(14 * s), x + cw - int(14 * s), y + chh - int(9 * s)
            t = max(1, int(4 * s))
            cv2.line(canvas, (bx1, by), (bx2, by), (80, 60, 40), t)
            cv2.line(canvas, (bx1, by), (bx1 + int((bx2 - bx1) * min(max(pct, 0), 100) / 100), by), col, t)
    return canvas


def render_hud(bgr, items):
    """items: list of dicts with box, gender, conf, age, skin. Returns a BGR HUD image."""
    H, W = bgr.shape[:2]
    s = float(np.clip(H / 600.0, 0.75, 1.6))
    pad, top, bottom = int(250 * s), int(52 * s), int(84 * s)
    CW, CH = W + 2 * pad, H + top + bottom

    grad = np.linspace(0, 1, CH, dtype=np.float32)[:, None, None]
    bg = np.array([58, 31, 11], np.float32) * (1 - grad) + np.array([20, 10, 4], np.float32) * grad
    canvas = np.repeat(bg, CW, axis=1).astype(np.uint8)
    canvas[top:top + H, pad:pad + W] = bgr

    # glow rings
    glow = np.zeros_like(canvas)
    for it in items:
        x, y, w, h = [int(v) for v in it["box"]]
        cx, cy, r = x + w // 2 + pad, y + h // 2 + top, int(max(w, h) * 0.78)
        cv2.circle(glow, (cx, cy), r, TEAL, max(2, int(6 * s)))
        cv2.circle(glow, (cx, cy), int(r * 0.88), CYAN, max(2, int(3 * s)))
    glow = cv2.GaussianBlur(glow, (0, 0), 9 * s)
    canvas = cv2.add(canvas, glow)

    # crisp ring, brackets, scan line, tag
    for n, it in enumerate(items, 1):
        x, y, w, h = [int(v) for v in it["box"]]
        x1, y1, x2, y2 = x + pad, y + top, x + w + pad, y + h + top
        cx, cy, r = (x1 + x2) // 2, (y1 + y2) // 2, int(max(w, h) * 0.78)
        cv2.circle(canvas, (cx, cy), r, TEAL, 2, cv2.LINE_AA)
        cv2.circle(canvas, (cx, cy), int(r * 0.88), CYAN, 1, cv2.LINE_AA)
        for a in (20, 140, 260):
            cv2.ellipse(canvas, (cx, cy), (r + int(10 * s),) * 2, 0, a, a + 28, WHITE, 3, cv2.LINE_AA)
        _brackets(canvas, x1, y1, x2, y2, int(min(w, h) * 0.2), TEAL, max(2, int(3 * s)))
        cv2.line(canvas, (x1, cy), (x2, cy), CYAN, 1, cv2.LINE_AA)
        _text(canvas, f"FACE {n}", (x1, max(int(14 * s), y1 - int(10 * s))), 0.5 * s, TEAL, 1)

    _ctext(canvas, "FACEINSIGHT AI   |   LIVE ANALYSIS", CW / 2, top * 0.62, 0.62 * s, WHITE, 1)

    # side panels (first face)
    cw, chh, gap = pad - int(36 * s), int(64 * s), int(14 * s)
    if items:
        it = items[0]
        sk = it.get("skin")
        left = [("ESTIMATED AGE", f"{it['age']:.0f} yrs", None),
                ("GENDER", it["gender"], None)]
        right = [("GENDER CONFIDENCE", f"{it['conf'] * 100:.0f}%", (it["conf"] * 100, _level(it["conf"] * 100)))]
        if sk:
            left += [("SKIN TONE", sk["tone"], None),
                     ("SKIN SCORE", f"{sk['overall']:.0f} / 100", (sk["overall"], _level(sk["overall"])))]
            right += [("EVENNESS", f"{sk['evenness']:.0f}%", (sk["evenness"], _level(sk["evenness"]))),
                      ("SMOOTHNESS", f"{sk['smoothness']:.0f}%", (sk["smoothness"], _level(sk["smoothness"]))),
                      ("REDNESS", f"{sk['redness']:.0f}%", (sk["redness"], _level(100 - sk["redness"])))]
        for rows, x in ((left, int(18 * s)), (right, pad + W + int(18 * s))):
            total = len(rows) * chh + (len(rows) - 1) * gap
            canvas = _panels(canvas, rows, x, top + max(0, (H - total) // 2), cw, chh, gap, s)
    else:
        _ctext(canvas, "SCANNING... no face detected", CW / 2, top + H / 2, 0.8 * s, TEAL, 2)

    # bottom feature strip
    sx1, sx2 = pad // 2, CW - pad // 2
    sy1, sy2 = top + H + int(16 * s), CH - int(14 * s)
    ov = canvas.copy()
    _rrect(ov, sx1, sy1, sx2, sy2, PANEL, int(16 * s))
    canvas = cv2.addWeighted(ov, 0.75, canvas, 0.25, 0)
    _rrect(canvas, sx1, sy1, sx2, sy2, EDGE, int(16 * s), 1)
    labels = ["FACE DETECTION", "AGE ESTIMATION", "GENDER ANALYSIS", "SKIN ANALYSIS"]
    step = (sx2 - sx1) / len(labels)
    for i, lab in enumerate(labels):
        cx = sx1 + step * (i + 0.5)
        cv2.circle(canvas, (int(cx), int(sy1 + (sy2 - sy1) * 0.33)), int(5 * s), TEAL, -1, cv2.LINE_AA)
        _ctext(canvas, lab, cx, sy1 + (sy2 - sy1) * 0.72, 0.42 * s, MUTED, 1)
    return canvas