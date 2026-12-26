"""Compare the transformer and your classical ML model on the same photos (UTKFace names: 25_0_1_xxx.jpg)."""
import csv, glob, os, random, re, sys
from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "app_pro"), str(ROOT / "src")]
from app_live import AgeEngine

def span(label):
    nums = [int(n) for n in re.findall(r"\d+", str(label))]
    low = str(label).lower()
    if len(nums) >= 2:
        return nums[0], nums[1]
    if nums and ("+" in low or "more" in low or "over" in low or "above" in low):
        return nums[0], 200
    if nums:
        return nums[0], nums[0]
    return 0, 200

def main(folder, limit=300):
    files = []
    for p in glob.glob(os.path.join(folder, "**", "*.*"), recursive=True):
        try:
            files.append((p, int(os.path.basename(p).split("_")[0])))
        except ValueError:
            pass
    if not files:
        sys.exit("No images named like 25_0_1_xxx.jpg found.")
    random.seed(0)
    random.shuffle(files)
    engine = AgeEngine()
    try:
        from second_opinion import classical_age
        have_ml = True
    except Exception:
        have_ml = False
    vit_ok = ml_ok = n = 0
    ml_n = 0
    for path, age in files[:limit]:
        img = cv2.imread(path)
        if img is None:
            continue
        boxes = engine.detect(img)
        if boxes:
            x1, y1, x2, y2 = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            img = img[y1:y2, x1:x2]
        n += 1
        lo, hi = span(engine.labels[int(engine.classify([img])[0].argmax())])
        vit_ok += lo <= age <= hi
        if have_ml:
            try:
                lo, hi = span(classical_age(img)[0])
                ml_ok += lo <= age <= hi
                ml_n += 1
            except Exception as err:
                print("Classical model error:", err)
                have_ml = False
        if n % 50 == 0:
            print(n, "photos done...")
    rows = [("Vision Transformer (ViT)", n, round(100 * vit_ok / n, 1))]
    if ml_n:
        rows.append(("Classical ML (your agegroup_ml.joblib)", ml_n, round(100 * ml_ok / ml_n, 1)))
    print("\nModel comparison (true age falls inside the predicted age group):")
    for name, cnt, acc in rows:
        print(f"  {name}: {acc}% on {cnt} photos")
    out = ROOT / "reports" / "model_comparison.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "photos", "accuracy_percent"])
        w.writerows(rows)
    print("Saved:", out)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python compare_models.py FOLDER [NUMBER_OF_PHOTOS]")
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300)