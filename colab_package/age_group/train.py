
import argparse
import random

import numpy as np
import torch
from timm.data import resolve_model_data_config

from common import (
    ARCHS, GROUPS, MODELS, build, loader, metrics, predict_all,
    read_split, transform
)


# -------------------- COMMAND-LINE ARGUMENTS --------------------

ap = argparse.ArgumentParser()

ap.add_argument("arch", choices=ARCHS)
ap.add_argument("--epochs", type=int, default=20)
ap.add_argument("--batch", type=int, default=32)

args = ap.parse_args()


# -------------------- MAIN TRAINING FUNCTION --------------------

def main():

    # 1. Reproducibility
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    # 2. Select training device
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Device:", device)
    print("Architecture:", args.arch)
    print("Epochs:", args.epochs)
    print("Batch size:", args.batch)

    # 3. Load the model
    pretrained = args.arch != "custom_cnn"

    model = build(args.arch, pretrained).to(device)

    # 4. Select image normalization values
    if args.arch == "custom_cnn":

        # Custom CNN uses ImageNet normalization values.
        mean = [0.485, 0.456, 0.406]
        std = [0.229, 0.224, 0.225]

    else:

        # Pretrained timm models provide their own data configuration.
        cfg = resolve_model_data_config(model)

        mean = list(cfg["mean"])
        std = list(cfg["std"])

    print("Normalization mean:", mean)
    print("Normalization std:", std)

    # 5. Load training and validation datasets
    tr, va = read_split("train"), read_split("val")

    print("Training images:", len(tr))
    print("Validation images:", len(va))
    print("Number of classes:", len(GROUPS))

    train_dl = loader(
        tr,
        transform(mean, std, train=True),
        args.batch,
        train=True
    )

    val_dl = loader(
        va,
        transform(mean, std),
        args.batch
    )

    # 6. Calculate class weights for imbalanced classes
    counts = np.bincount(
        tr["label"],
        minlength=len(GROUPS)
    )

    weights = np.sqrt(
        counts.sum() / np.maximum(counts, 1)
    )

    weights = weights / weights.mean()

    print("Class counts:", counts)
    print("Class weights:", np.round(weights, 3))

    loss_fn = torch.nn.CrossEntropyLoss(
        weight=torch.tensor(
            weights,
            dtype=torch.float32,
            device=device
        ),
        label_smoothing=0.05
    )

    # 7. Separate classifier and feature-extraction parameters
    head = list(model.get_classifier().parameters())

    head_ids = {id(p) for p in head}

    body = [
        p for p in model.parameters()
        if id(p) not in head_ids
    ]

    # 8. Set learning rates and weight decay
    if args.arch == "custom_cnn":

        # Custom CNN is trained from scratch.
        body_lr = 1e-3
        head_lr = 1e-3
        weight_decay = 1e-4

    elif args.arch in ("resnet50", "mobilenetv2"):

        # Fine-tuning pretrained CNN models.
        body_lr = 1e-4
        head_lr = 1e-3
        weight_decay = 0.05

    else:

        # Fine-tuning the pretrained Vision Transformer.
        body_lr = 3e-5
        head_lr = 1e-3
        weight_decay = 0.05

    opt = torch.optim.AdamW(
        [
            {"params": body, "lr": body_lr},
            {"params": head, "lr": head_lr}
        ],
        weight_decay=weight_decay
    )

    # 9. Learning-rate scheduler
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt,
        T_max=args.epochs
    )

    # 10. Mixed precision for GPU training
    scaler = torch.amp.GradScaler(
        "cuda",
        enabled=(device == "cuda")
    )

    # 11. Prepare model output directory
    MODELS.mkdir(exist_ok=True, parents=True)

    best = -1.0
    bad = 0

    # -------------------- TRAINING LOOP --------------------

    for epoch in range(args.epochs):

        # Freeze pretrained feature extractors for first 2 epochs.
        # Never freeze the randomly initialized Custom CNN.
        frozen = (
            args.arch != "custom_cnn"
            and epoch < 2
        )

        for p in body:
            p.requires_grad = not frozen

        model.train()

        # Keep pretrained backbone in evaluation mode while frozen.
        if frozen:
            model.eval()
            model.get_classifier().train()

        total = 0.0

        # -------------------- BATCH TRAINING --------------------

        for x, y in train_dl:

            x = x.to(device)
            y = y.to(device)

            opt.zero_grad(set_to_none=True)

            with torch.autocast(
                device_type=device,
                enabled=(device == "cuda")
            ):

                outputs = model(x)

                loss = loss_fn(outputs, y)

            scaler.scale(loss).backward()

            scaler.step(opt)
            scaler.update()

            total += loss.item() * len(y)

        # 12. Update learning rate
        sched.step()

        # 13. Evaluate using validation data
        pred, true = predict_all(
            model,
            val_dl,
            device
        )

        m = metrics(true, pred)

        average_loss = total / len(tr)

        print(
            f"Epoch {epoch + 1}/{args.epochs} | "
            f"Loss: {average_loss:.3f} | "
            f"Validation Accuracy: {m['accuracy']:.3f} | "
            f"Balanced Accuracy: {m['balanced_accuracy']:.3f} | "
            f"Macro F1: {m['macro_f1']:.3f} | "
            f"One-off Accuracy: {m['one_off_accuracy']:.3f}"
        )

        # 14. Save the best model using validation Macro F1
        if m["macro_f1"] > best:

            best = m["macro_f1"]
            bad = 0

            checkpoint_path = (
                MODELS / f"agegroup_{args.arch}.pt"
            )

            torch.save(
                {
                    "state": model.state_dict(),
                    "mean": mean,
                    "std": std,
                    "val_macro_f1": float(best)
                },
                checkpoint_path
            )

            print("Best model saved:", checkpoint_path)

        else:

            bad += 1

            # 15. Early stopping
            if bad >= 5:

                print("No improvement for 5 epochs. Early stopping.")
                break

    print("\nTraining completed.")
    print("Architecture:", args.arch)
    print(f"Best validation Macro F1: {best:.3f}")


# -------------------- PROGRAM ENTRY POINT --------------------

if __name__ == "__main__":
    main()
