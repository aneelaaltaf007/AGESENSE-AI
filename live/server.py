import io
import sys
from pathlib import Path

import torch
import uvicorn
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "age_group"))
from common import ARCHS, GROUPS, load_checkpoint

if len(sys.argv) != 2 or sys.argv[1] not in ARCHS:
    raise SystemExit("Usage: python live/server.py resnet50")

device = "cuda" if torch.cuda.is_available() else "cpu"
model, tf = load_checkpoint(sys.argv[1], device)
app = FastAPI()


@app.get("/")
def home():
    return FileResponse(HERE / "index.html")


@app.post("/predict")
def predict(faces: list[UploadFile] = File(...)):
    batch = torch.stack([tf(Image.open(io.BytesIO(f.file.read())).convert("RGB")) for f in faces[:6]])
    with torch.no_grad():
        probs = model(batch.to(device)).softmax(1).cpu().tolist()
    return {"groups": GROUPS, "probs": probs}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")