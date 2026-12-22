"""Trains a gender and age model and saves models/age_gender_v2.keras."""
import random
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

SIZE, BATCH = 160, 32
OUT = Path(__file__).resolve().parent.parent / "models"
OUT.mkdir(exist_ok=True)

if len(sys.argv) < 2:
    sys.exit("Give the dataset folder, e.g. python src/train_v2.py <folder>")

rows = []
for f in Path(sys.argv[1]).glob("*.jpg"):
    p = f.name.split("_")
    if len(p) < 4:
        continue
    try:
        age, gender = int(p[0]), int(p[1])
    except ValueError:
        continue
    if gender in (0, 1) and 1 <= age <= 100:
        rows.append((str(f), gender, age))
if not rows:
    sys.exit("No labelled images found. Check the folder path.")
random.seed(42)
random.shuffle(rows)
n_val = int(len(rows) * 0.15)
val, train = rows[:n_val], rows[n_val:]
print(f"Train {len(train)}  Val {len(val)}  Female share {np.mean([r[1] for r in rows]):.2f}")


def make_ds(items, training):
    paths = [r[0] for r in items]
    g = np.array([r[1] for r in items], np.float32).reshape(-1, 1)
    a = (np.array([r[2] for r in items], np.float32) / 100.0).reshape(-1, 1)
    ds = tf.data.Dataset.from_tensor_slices((paths, g, a))
    if training:
        ds = ds.shuffle(len(items), seed=42)

    def load(path, gg, aa):
        img = tf.io.decode_jpeg(tf.io.read_file(path), channels=3)
        img = tf.image.resize(img, (SIZE, SIZE))
        return img, {"gender": gg, "age": aa}

    return ds.map(load, num_parallel_calls=tf.data.AUTOTUNE).batch(BATCH).prefetch(tf.data.AUTOTUNE)


train_ds, val_ds = make_ds(train, True), make_ds(val, False)

inp = keras.Input((SIZE, SIZE, 3))
x = layers.RandomFlip("horizontal")(inp)
x = layers.RandomRotation(0.06)(x)
x = layers.RandomZoom((-0.2, 0.2))(x)
x = layers.RandomContrast(0.25)(x)
x = layers.RandomBrightness(0.25, value_range=(0, 255))(x)
x = layers.Rescaling(1 / 127.5, offset=-1)(x)
base = keras.applications.MobileNetV2(input_shape=(SIZE, SIZE, 3), include_top=False, weights="imagenet")
x = base(x, training=False)
x = layers.GlobalAveragePooling2D()(x)
x = layers.Dropout(0.3)(x)
gender = layers.Dense(1, activation="sigmoid", name="gender")(x)
age = layers.Dense(1, name="age")(layers.Dense(64, activation="relu")(x))
model = keras.Model(inp, [gender, age])


def compile_model(lr):
    model.compile(optimizer=keras.optimizers.Adam(lr),
                  loss={"gender": "binary_crossentropy", "age": "mae"},
                  loss_weights={"gender": 1.0, "age": 3.0},
                  metrics={"gender": ["accuracy"], "age": ["mae"]})


cbs = [keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True),
       keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=1)]

print("Phase 1: training the new heads")
base.trainable = False
compile_model(1e-3)
model.fit(train_ds, validation_data=val_ds, epochs=5, callbacks=cbs)

print("Phase 2: fine-tuning the top of the network")
base.trainable = True
for l in base.layers[:-40]:
    l.trainable = False
for l in base.layers:
    if isinstance(l, layers.BatchNormalization):
        l.trainable = False
compile_model(1e-4)
model.fit(train_ds, validation_data=val_ds, epochs=8, callbacks=cbs)

model.save(OUT / "age_gender_v2.keras")

pg, pa = model.predict(val_ds, verbose=0)
pred = pg.ravel() >= 0.5
true = np.array([r[1] for r in val]) == 1
print(f"\nVALIDATION gender accuracy: {(pred == true).mean() * 100:.1f}%")
print(f"Age error (MAE): {np.abs(pa.ravel() * 100 - np.array([r[2] for r in val])).mean():.1f} years")
print(f"Male correct {((~pred) & (~true)).sum()}, Male called Female {(pred & ~true).sum()}, "
      f"Female correct {(pred & true).sum()}, Female called Male {((~pred) & true).sum()}")
print("Saved:", OUT / "age_gender_v2.keras")