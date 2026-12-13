"""Usage: python this_file.py <dataset_folder>"""
import random
import sys
from pathlib import Path

import cv2

if len(sys.argv) > 2 and sys.argv[2] == "v2":
    from gender_model import load_model, predict_age_gender
else:
    from predictor import load_model, predict_age_gender

files = [f for f in Path(sys.argv[1]).glob("*.jpg") if f.name.count("_") >= 3]
random.seed(0)
random.shuffle(files)
model = load_model()

tp = tn = fp = fn = n = 0
for f in files[:600]:
    try:
        true_f = int(f.name.split("_")[1]) == 1
    except ValueError:
        continue
    img = cv2.imread(str(f))
    if img is None:
        continue
    pred_f = predict_age_gender(model, img)[0] == "Female"
    n += 1
    tp += true_f and pred_f
    tn += (not true_f) and (not pred_f)
    fp += (not true_f) and pred_f
    fn += true_f and (not pred_f)

acc = (tp + tn) / max(1, n)
print(f"Images tested: {n}")
print(f"Accuracy: {acc * 100:.1f}%   (if labels were flipped: {(1 - acc) * 100:.1f}%)")
print(f"Predicted Female: {(tp + fp) / max(1, n) * 100:.0f}%  (real share is about 48%)")
print(f"Male correct {tn}, Male called Female {fp}, Female correct {tp}, Female called Male {fn}")
