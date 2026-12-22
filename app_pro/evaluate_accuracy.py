"""Measure age-group accuracy on photos named like UTKFace: 25_0_1_xxx.jpg (age first)."""
import glob, os, random, sys
from collections import Counter
import cv2
from app_live import AgeEngine

LIMITS = [2, 9, 19, 29, 39, 49, 59, 69, 200]
NAMES = ["0-2", "3-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70+"]

def group_of(age):
    return next(i for i, top in enumerate(LIMITS) if age <= top)

def main(folder, limit=500):
    files = glob.glob(os.path.join(folder, "**", "*.*"), recursive=True)
    labelled = []
    for p in files:
        try:
            labelled.append((p, int(os.path.basename(p).split("_")[0])))
        except ValueError:
            pass
    if not labelled:
        sys.exit("No images named like 25_0_1_xxx.jpg were found in that folder.")
    print("Labelled photos found:", len(labelled))
    print("Photos per age group:", dict(sorted(Counter(NAMES[group_of(a)] for _, a in labelled).items())))
    random.seed(0)
    random.shuffle(labelled)
    engine = AgeEngine()
    total = exact = near = 0
    per = {n: [0, 0] for n in NAMES}
    for path, age in labelled[:limit]:
        img = cv2.imread(path)
        if img is None:
            continue
        boxes = engine.detect(img)
        if boxes:
            x1, y1, x2, y2 = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            img = img[y1:y2, x1:x2]
        pred, true = int(engine.classify([img])[0].argmax()), group_of(age)
        total += 1
        exact += pred == true
        near += abs(pred - true) <= 1
        per[NAMES[true]][0] += pred == true
        per[NAMES[true]][1] += 1
        if total % 100 == 0:
            print(total, "images done...")
    print(f"\nImages tested: {total}")
    print(f"Exact age group: {100 * exact / total:.1f}%")
    print(f"Within one group: {100 * near / total:.1f}%")
    print("\nAccuracy for each true age group:")
    for n, (ok, cnt) in per.items():
        if cnt:
            print(f"  {n:>6}: {100 * ok / cnt:5.1f}%  ({cnt} photos)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python app_pro\\evaluate_accuracy.py FOLDER [NUMBER_OF_PHOTOS]")
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 500)