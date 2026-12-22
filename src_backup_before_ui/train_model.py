from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

ROOT = Path.cwd()
HDIR, MDIR, RDIR = ROOT / "dataset" / "health", ROOT / "models", ROOT / "reports"
MDIR.mkdir(exist_ok=True); RDIR.mkdir(exist_ok=True)

# Only features a normal user can enter in the app
TASKS = {
    "diabetes": dict(file="diabetes.csv", target=["Outcome"],
                     features=["Pregnancies", "Glucose", "BloodPressure", "BMI", "Age"],
                     zero_as_nan=["Glucose", "BloodPressure", "BMI"]),
    "heart": dict(file="heart.csv", target=["target", "HeartDisease", "num"],
                  features=["age", "sex", "cp", "trestbps", "chol", "fbs", "exang"],
                  zero_as_nan=["trestbps", "chol"]),
}

def candidates():
    return {
        "LogisticRegression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "RandomForest": RandomForestClassifier(300, class_weight="balanced", random_state=42),
        "XGBoost": XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, eval_metric="logloss"),
        "SVM": SVC(probability=True, class_weight="balanced", random_state=42),
    }

rows = []
for name, cfg in TASKS.items():
    df = pd.read_csv(HDIR / cfg["file"])
    tcol = next(c for c in cfg["target"] if c in df.columns)
    y = (df[tcol] > 0).astype(int)
    X = df[cfg["features"]].copy()
    for c in cfg["zero_as_nan"]:
        X[c] = X[c].replace(0, np.nan)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    best = None
    for mname, clf in candidates().items():
        pipe = Pipeline([("imp", SimpleImputer(strategy="median")),
                         ("sc", StandardScaler()), ("clf", clf)])
        pipe.fit(Xtr, ytr)
        proba = pipe.predict_proba(Xte)[:, 1]
        pred = (proba >= 0.5).astype(int)
        m = dict(task=name, model=mname, accuracy=accuracy_score(yte, pred),
                 recall=recall_score(yte, pred), f1=f1_score(yte, pred),
                 roc_auc=roc_auc_score(yte, proba))
        rows.append(m)
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()})
        if best is None or m["roc_auc"] > best[1]["roc_auc"]:
            best = (pipe, m)
    joblib.dump({"model": best[0], "features": cfg["features"], "metrics": best[1]}, MDIR / f"{name}.joblib")
    print(f"--> saved best {name} model: {best[1]['model']}\n")

pd.DataFrame(rows).to_csv(RDIR / "health_model_comparison.csv", index=False)