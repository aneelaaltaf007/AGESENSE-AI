import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report, confusion_matrix)

ROOT = Path.cwd()
DATA = ROOT / "dataset"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

IMG, BATCH = 128, 64
TEAL = "#0FA3B1"
AGE_ORDER = ["1-12", "13-19", "20-29", "30-39", "40-49", "50-59", "60+"]

# ---------- 1. Load test data ----------
file_map = {p.name: str(p) for p in (DATA / "UTKFace").rglob("*.jpg")}
df = pd.read_csv(DATA / "test.csv")
df["file"] = df["path"].apply(lambda p: file_map[Path(p).name])
print("Test images:", len(df))


def load_img(path):
    img = tf.io.read_file(path)
    img = tf.image.decode_jpeg(img, channels=3)
    return tf.image.resize(img, (IMG, IMG))


ds = (tf.data.Dataset.from_tensor_slices(df["file"].values)
      .map(load_img, num_parallel_calls=tf.data.AUTOTUNE)
      .batch(BATCH).prefetch(tf.data.AUTOTUNE))

# ---------- 2. Predict ----------
model = tf.keras.models.load_model(ROOT / "models" / "age_gender_model.keras", compile=False)
preds = model.predict(ds, verbose=1)
if isinstance(preds, dict):
    g_prob, a_pred = preds["gender"], preds["age"]
else:
    g_prob, a_pred = preds[0], preds[1]

df["gender_prob"] = g_prob.ravel()
df["gender_pred"] = (df["gender_prob"] >= 0.5).astype(int)
df["age_pred"] = np.clip(a_pred.ravel() * 100, 1, 100)
df["age_error"] = (df["age_pred"] - df["age"]).abs()
df["gender_correct"] = (df["gender_pred"] == df["gender"]).astype(int)

# ---------- 3. Gender metrics ----------
acc = accuracy_score(df["gender"], df["gender_pred"])
print(f"\nGENDER accuracy: {acc * 100:.2f}%")
print(classification_report(df["gender"], df["gender_pred"], target_names=["Male", "Female"]))

cm = confusion_matrix(df["gender"], df["gender_pred"])
ConfusionMatrixDisplay(cm, display_labels=["Male", "Female"]).plot(cmap="Blues", values_format="d")
plt.title("Gender confusion matrix (test set)")
plt.tight_layout()
plt.savefig(REPORTS / "confusion_matrix.png", dpi=150)
plt.close()

# ---------- 4. Age metrics ----------
mae = df["age_error"].mean()
summary = {
    "test_images": int(len(df)),
    "gender_accuracy": round(float(acc), 4),
    "age_mae_years": round(float(mae), 2),
    "age_median_error_years": round(float(df["age_error"].median()), 2),
    "age_within_5_years_pct": round(float((df["age_error"] <= 5).mean() * 100), 1),
    "age_within_10_years_pct": round(float((df["age_error"] <= 10).mean() * 100), 1),
}
print("\nAGE:", json.dumps(summary, indent=2))

# ---------- 5. Fairness / bias breakdown ----------
by_age = (df.groupby("age_group", observed=True)
            .agg(images=("age", "size"), age_mae=("age_error", "mean"),
                 gender_acc=("gender_correct", "mean")).reindex(AGE_ORDER))
by_eth = (df.groupby("ethnicity_name")
            .agg(images=("age", "size"), age_mae=("age_error", "mean"),
                 gender_acc=("gender_correct", "mean")))
by_gender = (df.groupby("gender_name")
               .agg(images=("age", "size"), age_mae=("age_error", "mean"),
                    gender_acc=("gender_correct", "mean")))

for title, t in [("BY AGE GROUP", by_age), ("BY ETHNICITY", by_eth), ("BY GENDER", by_gender)]:
    print(f"\n{title}\n{t.round(3)}")

by_age.to_csv(REPORTS / "eval_by_age_group.csv")
by_eth.to_csv(REPORTS / "eval_by_ethnicity.csv")
by_gender.to_csv(REPORTS / "eval_by_gender.csv")
df.drop(columns=["file"]).to_csv(REPORTS / "test_predictions.csv", index=False)
with open(REPORTS / "evaluation_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

# ---------- 6. Charts ----------
fig, axes = plt.subplots(1, 3, figsize=(17, 4.5))
by_age["age_mae"].plot(kind="bar", ax=axes[0], color=TEAL)
axes[0].set_title("Age error (MAE, years) by age group")
axes[0].set_ylabel("years")
by_eth["age_mae"].plot(kind="bar", ax=axes[1], color=TEAL)
axes[1].set_title("Age error (MAE, years) by ethnicity")
(by_eth["gender_acc"] * 100).plot(kind="bar", ax=axes[2], color=TEAL)
axes[2].set_title("Gender accuracy (%) by ethnicity")
axes[2].set_ylim(50, 100)
for ax in axes:
    ax.tick_params(axis="x", rotation=30)
plt.tight_layout()
plt.savefig(REPORTS / "fairness_breakdown.png", dpi=150)
plt.close()

plt.figure(figsize=(6, 6))
plt.scatter(df["age"], df["age_pred"], s=6, alpha=0.3, color=TEAL)
plt.plot([0, 100], [0, 100], "r--", label="perfect prediction")
plt.xlabel("Actual age")
plt.ylabel("Predicted age")
plt.title(f"Predicted vs actual age (MAE {mae:.1f} years)")
plt.legend()
plt.tight_layout()
plt.savefig(REPORTS / "age_scatter.png", dpi=150)
plt.close()

print(f"\nDone. Set MODEL_MAE = {mae:.1f} in app.py. Charts and CSVs are in reports/")