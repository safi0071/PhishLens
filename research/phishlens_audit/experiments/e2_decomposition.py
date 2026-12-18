"""E2 - decompose the separation into independently sufficient artifacts."""
import os
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score

from ..config import CONTENT, LABEL_DERIVED, PHISH, LEGIT, feature_sets
from ..descriptors import DEGENERATE_LOC_THRESHOLDS, is_degenerate
from ..evaluate import evaluate

NAME = "e2_decomposition"

# Artifact groups for the ablation ladders.
def artifact_groups(df, d):
    allf = feature_sets(df)["all"]
    return {
        "URLSimilarityIndex": ["URLSimilarityIndex"],
        "label_derived": [c for c in LABEL_DERIVED if c in allf],
        "content": [c for c in CONTENT if c in allf],
        "degenerate_signature": ["LineOfCode", "NoOfImage", "NoOfJS", "NoOfCSS",
                                 "NoOfExternalRef", "NoOfSelfRef"],
        "template_IsHTTPS": ["IsHTTPS"],
        "url_lexical": [c for c in feature_sets(df)["url_only"]],
    }


def _e2a(df):
    y = (df["label"] == LEGIT).astype(int).to_numpy()
    rows = []
    for c in feature_sets(df)["all"]:
        v = df[c].to_numpy(dtype=float)
        if np.nanstd(v) == 0:
            auc = 0.5
        else:
            auc = roc_auc_score(y, v)
        rows.append({"feature": c, "auc_raw": auc,
                     "auc_adjusted": max(auc, 1.0 - auc),
                     "direction": "higher=legit" if auc >= 0.5 else "higher=phish",
                     "label_derived": c in LABEL_DERIVED,
                     "content": c in CONTENT})
    out = pd.DataFrame(rows).sort_values("auc_adjusted", ascending=False)
    out.insert(0, "rank", range(1, len(out) + 1))
    return out


def _rule_row(name, rule, predicts, y):
    """rule: boolean Series; predicts: label predicted when rule is True."""
    other = LEGIT if predicts == PHISH else PHISH
    pred = np.where(rule.to_numpy(), predicts, other)
    tn, fp, fn, tp = (
        int(((y == 0) & (pred == 0)).sum()), int(((y == 0) & (pred == 1)).sum()),
        int(((y == 1) & (pred == 0)).sum()), int(((y == 1) & (pred == 1)).sum()))
    legit_cov = float(rule[y == LEGIT].mean()) if (y == LEGIT).any() else float("nan")
    phish_cov = float(rule[y == PHISH].mean()) if (y == PHISH).any() else float("nan")
    # Precision and coverage of the class the rule asserts when it fires: a
    # zero-overlap dimension is one where precision is exactly 1.0, however
    # little of the class it covers.
    fired = rule.to_numpy()
    precision = float((y[fired] == predicts).mean()) if fired.any() else float("nan")
    coverage = phish_cov if predicts == PHISH else legit_cov
    return {"rule": name, "parameters": 0, "predicts_when_true":
            "legit" if predicts == LEGIT else "phish",
            "accuracy": accuracy_score(y, pred),
            "precision_for_predicted_class": precision,
            "coverage_of_predicted_class": coverage,
            "fires_on_legit_frac": legit_cov, "fires_on_phish_frac": phish_cov,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp}


def _e2b(df, d):
    y = df["label"].to_numpy()
    rules = [
        ("URLSimilarityIndex == 100 -> legit", df["URLSimilarityIndex"] == 100, LEGIT),
        ("https + www + no path -> legit", d["bare_home"] & d["https"] & d["www"], LEGIT),
        ("degenerate page -> phish", d["degenerate"], PHISH),
        # The fourth zero-overlap surface dimension. Host-based IsDomainIP, the
        # canonical definition; the stored column is wrong on 30 rows (see E8).
        ("host is an IP literal -> phish", d["is_ip"], PHISH),
    ]
    return pd.DataFrame([_rule_row(n, r, p, y) for n, r, p in rules])


def _e2c(df):
    L, P = df["label"] == LEGIT, df["label"] == PHISH
    rows = []
    for c in CONTENT:
        if c not in df.columns:
            continue
        rows.append({
            "feature": c,
            "mean_legit": float(df.loc[L, c].mean()),
            "mean_phish": float(df.loc[P, c].mean()),
            "pct_zero_legit": float((df.loc[L, c] == 0).mean() * 100),
            "pct_zero_phish": float((df.loc[P, c] == 0).mean() * 100),
        })
    return pd.DataFrame(rows)


def _e2d(df):
    L, P = df["label"] == LEGIT, df["label"] == PHISH
    nL, nP = int(L.sum()), int(P.sum())
    rows = []
    for t in DEGENERATE_LOC_THRESHOLDS:
        m = is_degenerate(df, loc_threshold=t)
        rows.append({
            "loc_threshold": t,
            "degenerate_legit": int(m[L].sum()),
            "degenerate_legit_pct": float(m[L].mean() * 100),
            "degenerate_phish": int(m[P].sum()),
            "degenerate_phish_pct": float(m[P].mean() * 100),
            "n_legit": nL, "n_phish": nP,
        })
    return pd.DataFrame(rows)


def _e2e(df, d):
    groups = artifact_groups(df, d)
    allf = feature_sets(df)["all"]
    rows = []
    for name, cols in groups.items():
        cols_in = [c for c in cols if c in df.columns]
        res = evaluate(df, cols_in, grouped=True, model="XGBoost")
        rows.append({"ladder": "leave_one_artifact_in", "artifact": name,
                     "n_features": len(cols_in), **res})
    for name, cols in groups.items():
        cols_out = [c for c in allf if c not in set(cols)]
        res = evaluate(df, cols_out, grouped=True, model="XGBoost")
        rows.append({"ladder": "leave_one_artifact_out", "artifact": name,
                     "n_features": len(cols_out), **res})
    rows.append({"ladder": "reference", "artifact": "all_features",
                 "n_features": len(allf),
                 **evaluate(df, allf, grouped=True, model="XGBoost")})
    return pd.DataFrame(rows)


def run(df, d, outdir):
    tables = {}
    for fname, tbl in [("e2a_single_feature_auc.csv", _e2a(df)),
                       ("e2b_rules.csv", _e2b(df, d)),
                       ("e2c_content.csv", _e2c(df)),
                       ("e2d_degenerate.csv", _e2d(df)),
                       ("e2e_ablation.csv", _e2e(df, d))]:
        tbl.to_csv(os.path.join(outdir, fname), index=False)
        tables[fname] = tbl
        print("\n-- %s" % fname)
        if fname == "e2a_single_feature_auc.csv":
            print(tbl.head(12).to_string(index=False))
        elif fname == "e2e_ablation.csv":
            print(tbl[["ladder", "artifact", "n_features", "acc", "bal_acc",
                       "roc_auc"]].to_string(index=False))
        else:
            print(tbl.to_string(index=False))
    return tables
