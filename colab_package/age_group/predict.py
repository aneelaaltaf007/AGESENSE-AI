import sys
from pathlib import Path

import cv2
import torch
from PIL import Image

from common import GROUPS, REPORTS, load_checkpoint

MARGIN = 0.2


def main():
    if len(sys.argv) != 3:
        raise SystemExit("python age_group/predict.py resnet50 my_photos")
    model, tf = load_checkpoint(sys.argv[1])
    src, out = Path(sys.argv[2]), REPORTS / "predictions"
    out.mkdir(parents=True, exist_ok=True)
    files = [src] if src.is_file() else [p for p in src.iterdir()
                                         if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    for f in files:
        img = cv2.imread(str(f))
        if img is None:
            print(f.name, "could not be read")
            continue
        faces = detector.detectMultiScale(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(60, 60))
        shown = img.copy()
        for x, y, w, h in faces:
            m = int(MARGIN * w)
            crop = img[max(0, y - m):y + h + m, max(0, x - m):x + w + m]
            rgb = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
            with torch.no_grad():
                prob = model(tf(rgb)[None]).softmax(1)[0]
            i = int(prob.argmax())
            text = f"Age {GROUPS[i]} ({prob[i] * 100:.0f}%)"
            print(f.name, "->", text)
            cv2.rectangle(shown, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(shown, text, (x, max(20, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        if len(faces) == 0:
            print(f.name, "-> no face found")
        cv2.imwrite(str(out / f"{f.stem}_result.jpg"), shown)
    print("Saved in", out)


if __name__ == "__main__":
    main()