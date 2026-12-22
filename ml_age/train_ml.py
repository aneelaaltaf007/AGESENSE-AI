"""python ml_age/train_ml.py   -> trains classic ML models on the features and compares them."""
import argparse
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, balanced_accuracy_score,
                             classification_report, confusion_matrix, f1_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from features import GROUPS, ROOT, get_features

REPORTS = ROOT / "reports" / "ml_age"
MODELS = ROOT / "models"

CLASSIFIERS = {
    "logreg": lambda: LogisticRegression(max_iter=2000, class_weight="balanced"),
    "svm_rbf": lambda: SVC(C=10, kernel="rbf", class_weight="balanced"),
    "random_forest": lambda: RandomForestClassifier(400, class_weight="balanced_subsample",
                                                    n_jobs=-1, random_state=42),
    "hist_gb": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08,
                                                      class_weight="balanced", random_state=42),
}


def make(clf, feat):
    steps = [("scale", StandardScaler())]
    if feat == "handcrafted":               # many numbers per face, so shrink them first
        steps.append(("pca", PCA(0.95, svd_solver="full", random_state=0)))
    return Pipeline(steps + [("clf", CLASSIFIERS[clf]())])


def score(true, pred):
    return {"accuracy": accuracy_score(true, pred),
            "balanced_acc": balanced_accuracy_score(true, pred),
            "macro_f1": f1_score(true, pred, average="macro", zero_division=0),
            "one_off": float(np.mean(np.abs(true - pred) <= 1)),
            "mean_group_error": float(np.mean(np.abs(true - pred)))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", default="handcrafted,mobilenetv2,vit,vit+mobilenetv2")
    ap.add_argument("--clfs", default="logreg,svm_rbf,random_forest", help="also available: hist_gb (slow)")
    ap.add_argument("--limit", type=int, help="use fewer images for a quick test")
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--no-pretrained", action="store_true", help="code test only")
    a = ap.parse_args()
    pre = not a.no_pretrained
    REPORTS.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(exist_ok=True)

    rows, test_preds = [], {}
    for feat in a.features.split(","):
        print(f"\n### Features: {feat}")
        Xtr, ytr = get_features(feat, "train", a.limit, pre, a.flip)
        Xva, yva = get_features(feat, "val", a.limit, pre, a.flip)
        Xte, yte = get_features(feat, "test", a.limit, pre, a.flip)
        for c in a.clfs.split(","):
            t = time.time()
            pipe = make(c, feat).fit(Xtr, ytr)
            pv, pt = pipe.predict(Xva), pipe.predict(Xte)
            row = {"features": feat, "classifier": c, "val_macro_f1": f1_score(yva, pv, average="macro")}
            row.update({f"test_{k}": v for k, v in score(yte, pt).items()})
            row["seconds"] = time.time() - t
            rows.append(row)
            test_preds[(feat, c)] = (yte, pt)
            print(f"{feat:>18} + {c:<13} val F1 {row['val_macro_f1']:.3f} | test acc "
                  f"{row['test_accuracy']:.3f} | F1 {row['test_macro_f1']:.3f} | {row['seconds']:.0f}s", flush=True)

    table = pd.DataFrame(rows).sort_values("val_macro_f1", ascending=False).round(3)
    table.to_csv(REPORTS / "comparison.csv", index=False)
    print("\n" + table.to_string(index=False))

    best = table.iloc[0]
    feat, c = best["features"], best["classifier"]
    yte, pt = test_preds[(feat, c)]
    print(f"\nBest by validation F1: {feat} + {c}")
    print(classification_report(yte, pt, labels=range(len(GROUPS)), target_names=GROUPS, zero_division=0))
    ConfusionMatrixDisplay(confusion_matrix(yte, pt, labels=range(len(GROUPS))),
                           display_labels=GROUPS).plot(cmap="Blues", values_format="d")
    plt.title(f"{feat} + {c}")
    plt.tight_layout()
    plt.savefig(REPORTS / "confusion_best.png", dpi=150)

    # Final model: refit on train + val (more data). Test images are never used for training.
    Xtr, ytr = get_features(feat, "train", a.limit, pre, a.flip)
    Xva, yva = get_features(feat, "val", a.limit, pre, a.flip)
    final = make(c, feat)
    if c == "svm_rbf":
        final.set_params(clf__probability=True)     # so the live app can show confidence
    final.fit(np.vstack([Xtr, Xva]), np.concatenate([ytr, yva]))
    joblib.dump({"pipeline": final, "features": feat, "groups": GROUPS, "flip": a.flip,
                 "pretrained": pre, "classifier": c}, MODELS / "agegroup_ml.joblib")
    print("Saved", MODELS / "agegroup_ml.joblib")


if __name__ == "__main__":
    main()