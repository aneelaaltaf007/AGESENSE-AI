import ntpath, os
import pandas as pd

ROOT = "colab_package"
for s in ["train", "val", "test"]:
    p = f"{ROOT}/dataset/eight_class/{s}.csv"
    df = pd.read_csv(p)
    df["path"] = df["path"].apply(
        lambda x: "dataset/UTKFace/UTKFace/" + ntpath.basename(x)
    )
    missing = sum(not os.path.exists(os.path.join(ROOT, q)) for q in df["path"])
    df.to_csv(p, index=False)
    print(s, "| rows:", len(df), "| missing files:", missing)