import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, confusion_matrix

from common import (ARCHS, GROUPS, MODELS, REPORTS, SIZE, load_checkpoint, loader, metrics,
                    predict_all, read_split, to_group)

LABELS = list(range(len(GROUPS)))


def report(name, true, pred):
    print(f"\n===== {name} =====")
    print(classification_report(true, pred, labels=LABELS, target_names=GROUPS, zero_division=0))
    ConfusionMatrixDisplay(confusion_matrix(true, pred, labels=LABELS),
                           display_labels=GROUPS).plot(cmap="Blues", values_format="d")
    plt.title(name); plt.tight_layout()
    plt.savefig(REPORTS / f"confusion_{name}.png", dpi=150); plt.close()


def current_model(df):
    import tensorflow as tf
    model = tf.keras.models.load_model(MODELS / "age_gender_model.keras", compile=False)

    def load(p):
        img = tf.image.decode_jpeg(tf.io.read_file(p), channels=3)
        return tf.image.resize(img, (128, 128))

    ds = tf.data.Dataset.from_tensor_slices([str(f) for f in df["file"]]).map(load).batch(64)
    out = model.predict(ds, verbose=0)
    age = out["age"] if isinstance(out, dict) else out[1]
    return np.array([to_group(int(round(a))) for a in np.clip(age.ravel() * 100, 1, 100)])


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    df = read_split("test")
    rows = []

    for arch in ARCHS:
        path = MODELS / f"agegroup_{arch}.pt"

        if not path.exists():
            continue

        try:
            model, tf = load_checkpoint(arch, device)
        except RuntimeError:
            print(f"Skipping {arch}: checkpoint does not match the current 8 age groups")
            continue
        pred, true = predict_all(model, loader(df, tf, 32), device)
        report(arch, true, pred)
        model = model.cpu()
        x = torch.zeros(1, 3, SIZE, SIZE)
        with torch.no_grad():
            model(x)
            t = time.perf_counter()
            for _ in range(20):
                model(x)
        ck = torch.load(path, map_location="cpu", weights_only=True)
        rows.append({"model": arch, "val_macro_f1": ck["val_macro_f1"], **metrics(true, pred),
                     "cpu_ms_per_face": (time.perf_counter() - t) / 20 * 1000,
                     "size_mb": path.stat().st_size / 1e6})
    if "--current" in sys.argv:
        true, pred = df["label"].to_numpy(), current_model(df)
        report("current_model", true, pred)
        rows.append({"model": "current_model", **metrics(true, pred)})
    if not rows:
        raise SystemExit("No trained models found. Run train.py first.")
    table = pd.DataFrame(rows).round(3)
    table.to_csv(REPORTS / "comparison.csv", index=False)
    print("\n" + table.to_string(index=False))


if __name__ == "__main__":
    main()