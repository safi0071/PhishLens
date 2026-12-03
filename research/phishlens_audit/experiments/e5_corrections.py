"""E5 - audit each published correction against the matched-support baseline."""
import os
import pandas as pd

from ..config import feature_sets
from ..evaluate import evaluate
from ..rebuild import REBUILT_COLS, host_only_features
from ..restrictions import restriction_masks

NAME = "e5_corrections"

MATCHED_LEVEL = "4_full_template"
CHANCE_BAND = 0.70       # "near chance" ceiling for the matched contrast


def corrections(df):
    fs = feature_sets(df)
    return [
        # name, citation, cols, grouped, X_override_builder
        ("drop_label_derived", "Prasad & Chandra critiques / leakage hygiene",
         fs["no_leak"], False, None),
        ("drop_content_too", "URL-only evaluation protocol",
         fs["url_only"], False, None),
        ("host_only_normalisation", "Sanchez-Paniagua et al. 2022 (surface parity)",
         REBUILT_COLS, False, host_only_features),
        ("domain_grouped_split", "Pendlebury et al. TESSERACT 2019",
         fs["all"], True, None),
        ("all_combined", "url_only + host-only + grouped",
         REBUILT_COLS, True, host_only_features),
    ]


def run(df, d, outdir):
    masks = restriction_masks(df, d)
    matched_mask = masks[MATCHED_LEVEL]
    cache = {}
    rows = []
    for name, cite, cols, grouped, builder in corrections(df):
        if builder is None:
            Xo = None
        else:
            key = builder.__name__
            if key not in cache:
                cache[key] = builder(df)
            Xo = cache[key]
        full = evaluate(df, cols, grouped=grouped, model="XGBoost", X_override=Xo)
        matched = evaluate(df, cols, mask=matched_mask, grouped=True,
                           model="XGBoost", X_override=Xo)
        row = {"experiment": "E5", "correction": name, "citation": cite,
               "n_features": len(cols), "grouped_split": grouped,
               "full_n": full["n"], "full_acc": full.get("acc"),
               "full_acc_sd": full.get("acc_sd"),
               "full_bal_acc": full.get("bal_acc"),
               "full_roc_auc": full.get("roc_auc"),
               "full_phish_recall": full.get("phish_recall"),
               "matched_level": MATCHED_LEVEL,
               "matched_n": matched["n"], "matched_n_phish": matched["n_phish"],
               "matched_underpowered": matched["underpowered"],
               "matched_acc": matched.get("acc"),
               "matched_bal_acc": matched.get("bal_acc"),
               "matched_bal_acc_sd": matched.get("bal_acc_sd"),
               "matched_roc_auc": matched.get("roc_auc"),
               "matched_phish_recall": matched.get("phish_recall")}
        row["full_acc_exceeds_99"] = bool(
            full.get("acc") is not None and full["acc"] >= 0.99)
        mba = matched.get("bal_acc")
        row["matched_bal_acc_near_chance"] = bool(
            mba is not None and mba <= CHANCE_BAND)
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(outdir, "e5_corrections.csv"), index=False)
    print(out[["correction", "full_n", "full_acc", "full_acc_exceeds_99",
               "matched_n", "matched_bal_acc",
               "matched_bal_acc_near_chance"]].to_string(index=False))
    return {"e5_corrections.csv": out}
