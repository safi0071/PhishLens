"""E6 - does accuracy hold while discriminative power collapses?"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from ..config import FIGURES_DIR, feature_sets
from ..evaluate import evaluate
from ..restrictions import RESTRICTION_LABELS, RESTRICTION_ORDER, restriction_masks

NAME = "e6_metric_sensitivity"

TRACKED = ["acc", "bal_acc", "roc_auc", "pr_auc", "phish_recall"]
PRETTY = {"acc": "accuracy", "bal_acc": "balanced accuracy",
          "roc_auc": "ROC-AUC", "pr_auc": "PR-AUC",
          "phish_recall": "phishing recall"}


def run(df, d, outdir):
    os.makedirs(FIGURES_DIR, exist_ok=True)
    fs = feature_sets(df)
    masks = restriction_masks(df, d)
    rows = []
    for level in RESTRICTION_ORDER:
        for fs_name in ("url_only", "no_leak"):
            res = evaluate(df, fs[fs_name], mask=masks[level], grouped=True,
                           model="XGBoost")
            rows.append({"experiment": "E6", "level": level,
                         "restriction": RESTRICTION_LABELS[level],
                         "feature_set": fs_name, "model": "XGBoost", **res})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(outdir, "e6_metric_sensitivity.csv"), index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    xs = list(range(len(RESTRICTION_ORDER)))
    for ax, fs_name in zip(axes, ("url_only", "no_leak")):
        sub = out[out.feature_set == fs_name].set_index("level")
        for m in TRACKED:
            ys = [sub.loc[l, m] if (l in sub.index and m in sub.columns
                                    and pd.notna(sub.loc[l, m])) else float("nan")
                  for l in RESTRICTION_ORDER]
            sds = [sub.loc[l, m + "_sd"] if (l in sub.index
                                             and (m + "_sd") in sub.columns
                                             and pd.notna(sub.loc[l, m + "_sd"]))
                   else 0.0 for l in RESTRICTION_ORDER]
            ax.errorbar(xs, ys, yerr=sds, marker="o", capsize=3, label=PRETTY[m])
        ax.axhline(0.5, ls=":", lw=1, color="grey")
        ax.set_xticks(xs)
        ax.set_xticklabels([RESTRICTION_LABELS[l] for l in RESTRICTION_ORDER],
                           rotation=30, ha="right", fontsize=8)
        ax.set_title("%s features, domain-disjoint, XGBoost" % fs_name)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("metric value (mean over seeds 0-4)")
    axes[1].legend(fontsize=8, loc="lower left")
    fig.suptitle("Accuracy holds while discriminative power collapses "
                 "(PhiUSIIL, restriction sequence)")
    fig.tight_layout()
    figpath = os.path.join(FIGURES_DIR, "e6_metric_collapse.png")
    fig.savefig(figpath, dpi=150)
    plt.close(fig)
    print(out[["level", "feature_set", "n", "n_phish", "acc", "bal_acc",
               "roc_auc", "pr_auc", "phish_recall",
               "underpowered"]].to_string(index=False))
    print("figure: %s" % figpath)
    return {"e6_metric_sensitivity.csv": out}
