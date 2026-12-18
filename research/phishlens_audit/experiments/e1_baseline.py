"""E1 - reproduce the published setup: all 50 features, random 80/20 split."""
import os
import pandas as pd

from ..config import feature_sets
from ..evaluate import evaluate
from ..models import MODELS

NAME = "e1_baseline"


def run(df, d, outdir):
    cols = feature_sets(df)["all"]
    rows = []
    for model in MODELS:
        res = evaluate(df, cols, grouped=False, model=model)
        rows.append({"experiment": "E1", "feature_set": "all",
                     "n_features": len(cols), "split": "random",
                     "model": model, **res})
    out = pd.DataFrame(rows)
    path = os.path.join(outdir, "e1_baseline.csv")
    out.to_csv(path, index=False)
    print(out[["model", "n", "acc", "acc_sd", "bal_acc", "roc_auc",
               "phish_recall"]].to_string(index=False))
    return {"e1_baseline.csv": out}
