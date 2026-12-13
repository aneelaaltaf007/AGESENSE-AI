"""Live webcam HUD. Press Q to quit."""
import cv2

from hud import render_hud
from predictor import crop_face, detect_faces, load_model, predict_age_gender
from skin_analysis import analyze_skin


def analyse(model, frame, box):
    face = crop_face(frame, box, 0.1)
    gender, conf, age = predict_age_gender(model, face)
    return dict(box=box, gender=gender, conf=conf, age=age, skin=analyze_skin(face))


def main():
    model = load_model()
    cap = cv2.VideoCapture(0)
    cache, n = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        boxes = detect_faces(frame)[:3]
        if n % 10 == 0 or len(boxes) != len(cache):
            cache = [analyse(model, frame, b) for b in boxes]
        else:
            for it, b in zip(cache, boxes):
                it["box"] = b
        cv2.imshow("FaceInsight HUD", render_hud(frame, cache))
        n += 1
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()