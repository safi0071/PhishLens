"""E3 - graded common-support table, with a row-index manifest per subset."""
import os
import pandas as pd

from ..config import LEGIT, MANIFESTS_DIR, MIN_MINORITY, PHISH
from ..restrictions import RESTRICTION_LABELS, RESTRICTION_ORDER, restriction_masks

NAME = "e3_support"


def run(df, d, outdir):
    os.makedirs(MANIFESTS_DIR, exist_ok=True)
    masks = restriction_masks(df, d)
    nL = int((df["label"] == LEGIT).sum())
    nP = int((df["label"] == PHISH).sum())
    rows = []
    for key in RESTRICTION_ORDER:
        m = masks[key]
        sub = df[m]
        kL = int((sub["label"] == LEGIT).sum())
        kP = int((sub["label"] == PHISH).sum())
        manifest = os.path.join(MANIFESTS_DIR, "e3_%s.csv" % key)
        pd.DataFrame({"row_index": sub.index.to_numpy(),
                      "label": sub["label"].to_numpy(),
                      "reg": sub["reg"].to_numpy()}).to_csv(manifest, index=False)
        rows.append({
            "level": key, "restriction": RESTRICTION_LABELS[key],
            "n_total": int(len(sub)),
            "n_legit": kL, "n_phish": kP,
            "retained_legit_pct": kL / nL * 100,
            "retained_phish_pct": kP / nP * 100,
            "phish_share_of_subset_pct": (kP / len(sub) * 100) if len(sub) else 0.0,
            "n_reg_domains": int(sub["reg"].nunique()),
            "underpowered": bool(kP < MIN_MINORITY),
            "manifest": os.path.relpath(manifest, os.path.dirname(outdir)),
        })
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(outdir, "e3_support.csv"), index=False)
    print(out[["level", "restriction", "n_total", "n_legit", "n_phish",
               "retained_legit_pct", "retained_phish_pct",
               "underpowered"]].to_string(index=False))
    return {"e3_support.csv": out}
