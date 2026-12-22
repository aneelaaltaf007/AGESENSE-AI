"""Feature extraction. Pretrained networks only READ features here, nothing is trained."""
import argparse
import os
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from timm.data import create_transform, resolve_data_config

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "dataset"
CACHE = Path(os.environ.get("ML_CACHE", HERE / "cache"))

GROUPS = ["0-6", "7-12", "13-19", "20-25", "26-32", "33-45", "46-60", "61+"]
UPPER = [6, 12, 19, 25, 32, 45, 60]
PARTS = {
    "handcrafted": None,                      # HOG + colour + LBP (no neural network)
    "mobilenetv2": "mobilenetv2_100",
    "resnet50": "resnet50",
    "vit": "vit_small_patch16_224",           # transformer
    "swin": "swin_tiny_patch4_window7_224",   # transformer
}


def read_split(name, limit=None):
    files = {p.name: p for p in (DATA / "UTKFace").rglob("*.jpg")}
    df = pd.read_csv(DATA / f"{name}.csv")
    df["file"] = df["path"].map(lambda p: files.get(Path(str(p).replace("\\", "/")).name))
    df = df.dropna(subset=["file"]).reset_index(drop=True)
    if "age_group" in df.columns and df["age_group"].isin(GROUPS).all():
        df["label"] = df["age_group"].map(GROUPS.index)
    else:
        df["label"] = np.searchsorted(UPPER, df["age"])
    if limit:
        df = df.sample(min(limit, len(df)), random_state=0).reset_index(drop=True)
    return df


_hog = cv2.HOGDescriptor((128, 128), (32, 32), (16, 16), (16, 16), 9)
OFFS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def handcrafted(im):
    bgr = cv2.resize(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR), (128, 128))
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hog = _hog.compute(gray).ravel()
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    col = np.concatenate([np.histogram(hsv[..., i], 16, (0, 180 if i == 0 else 256))[0]
                          for i in range(3)]) / 16384.0
    g = cv2.resize(gray, (64, 64)).astype(np.int16)
    c = g[1:-1, 1:-1]
    code = np.zeros_like(c)
    for k, (dy, dx) in enumerate(OFFS):
        code |= (g[1 + dy:63 + dy, 1 + dx:63 + dx] >= c).astype(np.int16) << k
    lbp = np.concatenate([np.histogram(code[i:i + 31, j:j + 31], 32, (0, 256))[0]
                          for i in (0, 31) for j in (0, 31)]) / 961.0
    return np.concatenate([hog, col, lbp]).astype(np.float32)


class Extractor:
    def __init__(self, part, pretrained=True, flip=False):
        self.part, self.flip = part, flip
        if part != "handcrafted":
            self.model = timm.create_model(PARTS[part], pretrained=pretrained, num_classes=0).eval()
            self.tf = create_transform(**resolve_data_config({}, model=self.model))

    @torch.no_grad()
    def encode(self, images):
        if self.part == "handcrafted":
            return np.stack([handcrafted(i) for i in images])
        x = torch.stack([self.tf(i) for i in images])
        f = self.model(x)
        if self.flip:                       # also look at the mirrored face and average
            f = (f + self.model(x.flip(3))) / 2
        return f.numpy()


class Encoder:
    """name can be one part or several joined by +, e.g. vit+mobilenetv2"""
    def __init__(self, name, pretrained=True, flip=False):
        self.parts = [Extractor(p, pretrained, flip) for p in name.split("+")]

    def encode(self, images):
        return np.concatenate([p.encode(images) for p in self.parts], 1)


def get_features(name, split, limit=None, pretrained=True, flip=False, batch=64):
    df = read_split(split, limit)
    mats = []
    for part in name.split("+"):
        tag = part + ("_flip" if flip and part != "handcrafted" else "") + \
              ("" if pretrained else "_np") + f"_{split}" + (f"_n{limit}" if limit else "")
        f = CACHE / (tag + ".npy")
        if not f.exists():
            CACHE.mkdir(exist_ok=True)
            ex, out = Extractor(part, pretrained, flip), []
            for i in range(0, len(df), batch):
                imgs = [Image.open(p).convert("RGB") for p in df["file"][i:i + batch]]
                out.append(ex.encode(imgs))
                if (i // batch) % 20 == 0:
                    print(f"  {part} {split}: {i}/{len(df)}", flush=True)
            np.save(f, np.concatenate(out))
        mats.append(np.load(f))
    return np.concatenate(mats, 1), df["label"].to_numpy()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="handcrafted | mobilenetv2 | resnet50 | vit | swin")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--no-pretrained", action="store_true", help="code test only")
    a = ap.parse_args()
    for s in ("train", "val", "test"):
        X, y = get_features(a.name, s, a.limit, not a.no_pretrained, a.flip)
        print(s, X.shape)