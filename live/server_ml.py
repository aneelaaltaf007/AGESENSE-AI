"""python live/server_ml.py   then open http://localhost:8000 (uses live/index.html)"""
import io
import sys
from pathlib import Path

import joblib
import uvicorn
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "ml_age"))
from features import Encoder, ROOT

saved = joblib.load(ROOT / "models" / "agegroup_ml.joblib")
enc = Encoder(saved["features"], saved["pretrained"], saved["flip"])
app = FastAPI()


@app.get("/")
def home():
    return FileResponse(HERE / "index.html")


@app.post("/predict")
def predict(faces: list[UploadFile] = File(...)):
    imgs = [Image.open(io.BytesIO(f.file.read())).convert("RGB") for f in faces[:6]]
    probs = saved["pipeline"].predict_proba(enc.encode(imgs)).tolist()
    return {"groups": saved["groups"], "probs": probs}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")