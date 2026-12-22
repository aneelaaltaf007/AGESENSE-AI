import argparse
import random

import numpy as np
import torch
from timm.data import resolve_model_data_config

from common import (ARCHS, GROUPS, MODELS, build, loader, metrics, predict_all,
                    read_split, transform)

ap = argparse.ArgumentParser()
ap.add_argument("arch", choices=ARCHS)
ap.add_argument("--epochs", type=int, default=20)
ap.add_argument("--batch", type=int, default=32)
args = ap.parse_args()


def main():
    random.seed(42); np.random.seed(42); torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Device:", device)

    model = build(args.arch, True).to(device)
    cfg = resolve_model_data_config(model)
    mean, std = list(cfg["mean"]), list(cfg["std"])
    tr, va = read_split("train"), read_split("val")
    train_dl = loader(tr, transform(mean, std, train=True), args.batch, train=True)
    val_dl = loader(va, transform(mean, std), args.batch)

    counts = np.bincount(tr["label"], minlength=len(GROUPS))
    w = np.sqrt(counts.sum() / np.maximum(counts, 1))
    loss_fn = torch.nn.CrossEntropyLoss(
        weight=torch.tensor(w / w.mean(), dtype=torch.float32, device=device),
        label_smoothing=0.05)

    head = list(model.get_classifier().parameters())
    head_ids = {id(p) for p in head}
    body = [p for p in model.parameters() if id(p) not in head_ids]
    lr = 1e-4 if args.arch in ("resnet50", "mobilenetv2") else 3e-5
    opt = torch.optim.AdamW([{"params": body, "lr": lr}, {"params": head, "lr": 1e-3}],
                            weight_decay=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, args.epochs)
    scaler = torch.amp.GradScaler(enabled=device == "cuda")

    MODELS.mkdir(exist_ok=True)
    best, bad = -1.0, 0
    for epoch in range(args.epochs):
        frozen = epoch < 2
        for p in body:
            p.requires_grad = not frozen
        model.train()
        if frozen:
            model.eval(); model.get_classifier().train()
        total = 0.0
        for x, y in train_dl:
            x, y = x.to(device), y.to(device)
            opt.zero_grad()
            with torch.autocast(device, enabled=device == "cuda"):
                loss = loss_fn(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt); scaler.update()
            total += loss.item() * len(y)
        sched.step()
        pred, true = predict_all(model, val_dl, device)
        m = metrics(true, pred)
        print(f"Epoch {epoch + 1}: loss {total / len(tr):.3f} | val acc {m['accuracy']:.3f} "
              f"| macro F1 {m['macro_f1']:.3f} | one-off {m['one_off_accuracy']:.3f}")
        if m["macro_f1"] > best:
            best, bad = m["macro_f1"], 0
            torch.save({"state": model.state_dict(), "mean": mean, "std": std,
                        "val_macro_f1": float(best)}, MODELS / f"agegroup_{args.arch}.pt")
        else:
            bad += 1
            if bad >= 5:
                print("No improvement for 5 epochs, stopping.")
                break
    print(f"Best val macro F1: {best:.3f}")


if __name__ == "__main__":
    main()