"""E4 - every model x {url_only, no_leak} x every restriction level, grouped."""
import os
import pandas as pd

from ..config import feature_sets
from ..evaluate import evaluate
from ..models import MODELS
from ..restrictions import RESTRICTION_LABELS, RESTRICTION_ORDER, restriction_masks

NAME = "e4_matched"


def run(df, d, outdir):
    fs = feature_sets(df)
    masks = restriction_masks(df, d)
    rows = []
    for level in RESTRICTION_ORDER:
        for fs_name in ("url_only", "no_leak"):
            for model in MODELS:
                res = evaluate(df, fs[fs_name], mask=masks[level],
                               grouped=True, model=model)
                rows.append({"experiment": "E4", "level": level,
                             "restriction": RESTRICTION_LABELS[level],
                             "feature_set": fs_name,
                             "n_features": len(fs[fs_name]),
                             "split": "domain_disjoint", "model": model, **res})
                print("  %-26s %-8s %-13s n=%-7d bal_acc=%s"
                      % (level, fs_name, model, res["n"],
                         "underpowered" if res["underpowered"]
                         else "%.4f" % res["bal_acc"]))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(outdir, "e4_matched.csv"), index=False)
    return {"e4_matched.csv": out}
