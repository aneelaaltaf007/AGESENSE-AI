import time
from pathlib import Path

import cv2

from face_utils import crop_face, detect_faces, load_model, predict_age_gender
from skin_analysis import skin_tone

ROOT = Path(__file__).resolve().parent.parent
TEAL = (177, 163, 15)      # BGR version of #0FA3B1
PREDICT_EVERY = 5          # run the CNN every N frames (keeps video smooth)
SMOOTH = 0.7               # higher = steadier age number, slower to react


def draw_label(frame, x, y, lines):
    for i, text in enumerate(lines):
        yy = y - 10 - (len(lines) - 1 - i) * 24
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(frame, (x, yy - th - 6), (x + tw + 8, yy + 6), TEAL, -1)
        cv2.putText(frame, text, (x + 4, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)


def main():
    print("Loading model...")
    model = load_model()

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)   # CAP_DSHOW is faster on Windows
    if not cap.isOpened():
        print("Cannot open webcam. Close other apps using it (Zoom, Teams) and try again.")
        return

    frame_no, results, prev_t = 0, [], time.time()
    show_skin = False
    print("Keys: q = quit | s = save screenshot | k = toggle skin tone")

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)             # mirror view
        faces = detect_faces(frame)

        if frame_no % PREDICT_EVERY == 0:
            new = []
            for i, box in enumerate(faces[:4]):          # max 4 faces
                face = crop_face(frame, box)
                if face.size == 0:
                    continue
                gender, conf, age = predict_age_gender(model, face)
                # smooth age against the previous result for the same face slot
                if i < len(results) and len(results) == len(faces[:4]):
                    age = SMOOTH * results[i]["age"] + (1 - SMOOTH) * age
                tone = skin_tone(face) if show_skin else None
                new.append(dict(age=age, gender=gender, conf=conf, tone=tone))
            results = new

        for box, r in zip(faces[:4], results):
            x, y, w, h = box
            cv2.rectangle(frame, (x, y), (x + w, y + h), TEAL, 2)
            lines = [f"{r['gender']} {r['conf'] * 100:.0f}%", f"Age ~{r['age']:.0f}"]
            if r["tone"]:
                lines.append(f"Skin: {r['tone']['category']}")
            draw_label(frame, x, y, lines)

        now = time.time()
        fps = 1 / max(now - prev_t, 1e-6)
        prev_t = now
        cv2.putText(frame, f"FPS {fps:.0f} | q quit | s save | k skin", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow("HealthLens - Live", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("s"):
            out = ROOT / "reports" / f"live_{int(time.time())}.png"
            cv2.imwrite(str(out), frame)
            print("Saved", out)
        if key == ord("k"):
            show_skin = not show_skin
        frame_no += 1

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()