
from pathlib import Path

import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
)
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports" / "age_group"


# --------------------------------------------------
# 2. AGE GROUP CLASSES
# --------------------------------------------------

GROUPS = [
    "0-6",
    "7-12",
    "13-19",
    "20-25",
    "26-32",
    "33-45",
    "46-60",
    "61+",
]

UPPER = [6, 12, 19, 25, 32, 45, 60]

NUM_CLASSES = len(GROUPS)
SIZE = 224

# ImageNet normalization
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


# --------------------------------------------------
# 3. MODEL ARCHITECTURES
# --------------------------------------------------

ARCHS = {
    "custom_cnn": None,
    "mobilenetv2": "mobilenetv2_100",
    "resnet50": "resnet50",
    "vit": "vit_small_patch16_224",
}


# --------------------------------------------------
# 4. CUSTOM CNN MODEL
# --------------------------------------------------

class CustomCNN(nn.Module):

    def __init__(self, num_classes=NUM_CLASSES):
        super().__init__()

        self.features = nn.Sequential(

            # Block 1
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            # Block 2
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            # Block 3
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            # Block 4
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            # Reduce feature-map size
            nn.AdaptiveAvgPool2d((1, 1)),
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.4),
            nn.Linear(128, num_classes),
        )

    def forward(self, x):
        x = self.features(x)
        return self.classifier(x)

    def get_classifier(self):
        return self.classifier


# --------------------------------------------------
# 5. CONVERT AGE INTO AGE-GROUP LABEL
# --------------------------------------------------

def to_group(age):
    return int(np.searchsorted(UPPER, age))


# --------------------------------------------------
# 6. LOAD TRAIN / VALIDATION / TEST DATA
# --------------------------------------------------

def read_split(name):

    image_root = DATA / "UTKFace"

    files = {
        p.name: p
        for p in image_root.rglob("*.jpg")
    }

    csv_path = DATA / "eight_class" / f"{name}.csv"

    df = pd.read_csv(csv_path)

    df["file"] = df["path"].map(
        lambda p: files.get(
            Path(str(p).replace("\\", "/")).name
        )
    )

    missing = int(df["file"].isna().sum())

    if missing:
        print(
            f"Warning: {missing} images from {name}.csv "
            "not found, skipped"
        )

    df = df.dropna(subset=["file"]).reset_index(drop=True)

    if df.empty:
        raise SystemExit(
            f"No images found for {name}.csv under {image_root}"
        )

    df["label"] = df["age"].map(to_group)

    if (
        df["label"].isna().any()
        or not df["label"].between(0, NUM_CLASSES - 1).all()
    ):
        raise ValueError(
            f"Invalid age-group labels found in {name}.csv"
        )

    df["label"] = df["label"].astype(int)

    return df


# --------------------------------------------------
# 7. IMAGE TRANSFORMATIONS
# --------------------------------------------------

def transform(mean=MEAN, std=STD, train=False):

    if train:

        aug = [
            T.RandomResizedCrop(
                SIZE,
                scale=(0.75, 1.0),
                ratio=(0.9, 1.1),
            ),
            T.RandomHorizontalFlip(),
            T.RandomRotation(10),
            T.ColorJitter(
                brightness=0.3,
                contrast=0.3,
                saturation=0.2,
            ),
            T.RandomApply(
                [T.GaussianBlur(5)],
                p=0.2,
            ),
            T.RandomGrayscale(p=0.05),
        ]

    else:

        aug = [
            T.Resize((SIZE, SIZE)),
        ]

    return T.Compose(
        aug + [
            T.ToTensor(),
            T.Normalize(mean, std),
        ]
    )


# --------------------------------------------------
# 8. CUSTOM IMAGE DATASET
# --------------------------------------------------

class Faces(Dataset):

    def __init__(self, df, tf):

        self.files = df["file"].tolist()
        self.labels = df["label"].tolist()
        self.tf = tf

    def __len__(self):
        return len(self.files)

    def __getitem__(self, i):

        image = Image.open(
            self.files[i]
        ).convert("RGB")

        image = self.tf(image)

        label = int(self.labels[i])

        return image, label


# --------------------------------------------------
# 9. DATA LOADER
# --------------------------------------------------

def loader(df, tf, batch, train=False):

    return DataLoader(
        Faces(df, tf),
        batch_size=batch,
        shuffle=train,
        num_workers=0,
        pin_memory=torch.cuda.is_available(),
    )


# --------------------------------------------------
# 10. BUILD ANY OF THE FOUR MODELS
# --------------------------------------------------

def build(arch, pretrained=False):

    if arch not in ARCHS:
        raise ValueError(
            f"Unknown architecture: {arch}. "
            f"Available models: {list(ARCHS)}"
        )

    if arch == "custom_cnn":

        if pretrained:
            print(
                "Custom CNN uses random initialization; "
                "it has no pretrained weights."
            )

        return CustomCNN(num_classes=NUM_CLASSES)

    return timm.create_model(
        ARCHS[arch],
        pretrained=pretrained,
        num_classes=NUM_CLASSES,
    )


# --------------------------------------------------
# 11. LOAD A TRAINED MODEL CHECKPOINT
# --------------------------------------------------

def load_checkpoint(arch, device="cpu"):

    if arch not in ARCHS:
        raise ValueError(f"Unknown architecture: {arch}")

    checkpoint_path = MODELS / f"agegroup_{arch}.pt"

    if not checkpoint_path.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {checkpoint_path}"
        )

    ck = torch.load(
        checkpoint_path,
        map_location=device,
        weights_only=True,
    )

    model = build(arch, pretrained=False)

    model.load_state_dict(ck["state"])

    model = model.to(device).eval()

    image_transform = transform(
        ck["mean"],
        ck["std"],
    )

    return model, image_transform


# --------------------------------------------------
# 12. PREDICT ALL SAMPLES
# --------------------------------------------------

@torch.no_grad()
def predict_all(model, dl, device):

    model.eval()

    predictions = []
    targets = []

    for x, y in dl:

        x = x.to(device)

        outputs = model(x)

        pred = outputs.argmax(dim=1)

        predictions.append(pred.cpu())
        targets.append(y.cpu())

    return (
        torch.cat(predictions).numpy(),
        torch.cat(targets).numpy(),
    )


# --------------------------------------------------
# 13. MODEL EVALUATION METRICS
# --------------------------------------------------

def metrics(true, pred):

    labels = list(range(NUM_CLASSES))

    return {

        "accuracy": accuracy_score(true, pred),

        "balanced_accuracy": balanced_accuracy_score(
            true,
            pred,
        ),

        "macro_f1": f1_score(
            true,
            pred,
            labels=labels,
            average="macro",
            zero_division=0,
        ),

        "one_off_accuracy": float(
            np.mean(np.abs(true - pred) <= 1)
        ),
    }
