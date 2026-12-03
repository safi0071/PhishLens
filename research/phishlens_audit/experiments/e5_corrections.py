"""E5 - audit each published correction against the matched-support baseline.

Every correction is evaluated under both splits (random and domain-disjoint),
so the table shows each one both ways. The matched-support baseline is always
domain-disjoint, as specified for the restriction sequence in E4.
"""
import os
import pandas as pd

from ..config import CONTENT, LABEL_DERIVED, PANEL_SCAN, feature_sets
from ..evaluate import evaluate
from ..rebuild import REBUILT_COLS, host_only_features
from ..restrictions import restriction_masks

NAME = "e5_corrections"

MATCHED_LEVEL = "4_full_template"
CHANCE_BAND = 0.70       # "near chance" ceiling for the matched contrast
SPLITS = (("random", False), ("domain_disjoint", True))

# The four corrections each applied on its own, plus one control and the
# stacked combination. `role` is carried into the CSV.
INDIVIDUAL = ("drop_label_derived", "drop_content_too",
              "host_only_normalisation", "domain_grouped_split")


def host_only_with_content_frame(df):
    """CONTROL. Host-only normalisation with the content block left in.

    Content features are measured from the fetched page, not from the URL, so
    URL normalisation cannot touch them. This row exists to show that they
    bypass the correction entirely.
    """
    kept = [c for c in (LABEL_DERIVED + CONTENT) if c in df.columns]
    return pd.concat([df[kept], host_only_features(df)], axis=1)


def host_only_with_content_cols(df):
    kept = [c for c in (LABEL_DERIVED + CONTENT) if c in df.columns]
    return kept + list(REBUILT_COLS)


def corrections(df):
    fs = feature_sets(df)
    return [
        # name, citation, cols, builder, role, note
        ("drop_label_derived", "Prasad & Chandra critiques / leakage hygiene",
         fs["no_leak"], None, "correction", ""),
        ("drop_content_too", "URL-only evaluation protocol",
         fs["url_only"], None, "correction", ""),
        ("host_only_normalisation",
         "Sanchez-Paniagua et al. 2022 (surface parity)",
         list(REBUILT_COLS), host_only_features, "correction",
         "host-only applied to the url_only feature set"),
        ("host_only_with_content",
         "Sanchez-Paniagua et al. 2022 (surface parity) - control",
         host_only_with_content_cols(df), host_only_with_content_frame,
         "control",
         "CONTROL: content features come from the page, not the URL, so URL "
         "normalisation cannot affect them and they bypass the correction"),
        ("domain_grouped_split", "Pendlebury et al. TESSERACT 2019",
         fs["all"], None, "correction", ""),
        ("all_combined", "url_only + host-only + grouped",
         list(REBUILT_COLS), host_only_features, "combination",
         "same feature set as host_only_normalisation; differs only by the "
         "split, which the split column now varies for every row"),
    ]


def _perfect_cells(label, res, cols):
    """Rows explaining any cell whose metric is exactly 1.0 with sd 0.0."""
    rows = []
    imps = res.get("_importances", {})
    top = sorted(imps.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_str = "; ".join("%s=%.6f" % (c, v) for c, v in top)
    for metric in PANEL_SCAN:
        if metric not in res:
            continue
        val, sd = res[metric], res.get(metric + "_sd")
        if sd is None or not (val == 1.0 and sd == 0.0):
            continue
        for ps in res.get("_per_seed", []):
            rows.append({**label, "metric": metric, "metric_value": val,
                         "metric_sd": sd, "n": res["n"],
                         "n_phish": res["n_phish"], "n_features": len(cols),
                         "seed": ps["seed"], "tn": ps["tn"], "fp": ps["fp"],
                         "fn": ps["fn"], "tp": ps["tp"],
                         "seed_acc": ps["acc"], "seed_bal_acc": ps["bal_acc"],
                         "top5_features_by_importance": top_str})
    return rows


def run(df, d, outdir):
    masks = restriction_masks(df, d)
    matched_mask = masks[MATCHED_LEVEL]
    cache = {}
    rows, perfect = [], []

    for (name, cite, cols, builder, role, note) in corrections(df):
        if builder is None:
            Xo = None
        else:
            key = builder.__name__
            if key not in cache:
                cache[key] = builder(df)
            Xo = cache[key]

        for split_name, grouped in SPLITS:
            full = evaluate(df, cols, grouped=grouped, model="XGBoost",
                            X_override=Xo, collect=True)
            # the matched baseline is always domain-disjoint (see E4)
            matched = evaluate(df, cols, mask=matched_mask, grouped=True,
                               model="XGBoost", X_override=Xo, collect=True)
            rows.append({
                "experiment": "E5", "correction": name, "role": role,
                "citation": cite, "note": note,
                "n_features": len(cols), "split": split_name,
                "full_n": full["n"], "full_acc": full.get("acc"),
                "full_acc_sd": full.get("acc_sd"),
                "full_bal_acc": full.get("bal_acc"),
                "full_bal_acc_sd": full.get("bal_acc_sd"),
                "full_roc_auc": full.get("roc_auc"),
                "full_pr_auc": full.get("pr_auc"),
                "full_phish_recall": full.get("phish_recall"),
                "matched_level": MATCHED_LEVEL,
                "matched_split": "domain_disjoint",
                "matched_n": matched["n"],
                "matched_n_phish": matched["n_phish"],
                "matched_underpowered": matched["underpowered"],
                "matched_acc": matched.get("acc"),
                "matched_bal_acc": matched.get("bal_acc"),
                "matched_bal_acc_sd": matched.get("bal_acc_sd"),
                "matched_roc_auc": matched.get("roc_auc"),
                "matched_phish_recall": matched.get("phish_recall"),
                "full_acc_exceeds_99": bool(full.get("acc") is not None
                                            and full["acc"] >= 0.99),
                "matched_bal_acc_near_chance": bool(
                    matched.get("bal_acc") is not None
                    and matched["bal_acc"] <= CHANCE_BAND),
            })
            base = {"correction": name, "role": role, "split": split_name}
            perfect += _perfect_cells({**base, "scope": "full"}, full, cols)
            perfect += _perfect_cells({**base, "scope": "matched"}, matched, cols)

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(outdir, "e5_corrections.csv"), index=False)

    pcols = ["correction", "role", "split", "scope", "metric", "metric_value",
             "metric_sd", "n", "n_phish", "n_features", "seed", "tn", "fp",
             "fn", "tp", "seed_acc", "seed_bal_acc",
             "top5_features_by_importance"]
    pdf = pd.DataFrame(perfect, columns=pcols)
    pdf.to_csv(os.path.join(outdir, "e5_perfect_cells.csv"), index=False)

    print(out[["correction", "role", "split", "n_features", "full_acc",
               "full_acc_exceeds_99", "matched_bal_acc",
               "matched_bal_acc_near_chance"]].to_string(index=False))
    print("\nperfect cells (metric == 1.0, sd == 0.0): %d rows across %d cells"
          % (len(pdf), 0 if pdf.empty else
             pdf.groupby(["correction", "split", "scope", "metric"]).ngroups))
    if not pdf.empty:
        print(pdf.groupby(["correction", "split", "scope", "metric"])
              .size().to_string())
    return {"e5_corrections.csv": out, "e5_perfect_cells.csv": pdf}
