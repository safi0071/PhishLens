"""
Train the served model on RECOMPUTED URL features and save it with provenance.

Run:
    python3 research/train_and_save.py data/PhiUSIIL_Phishing_URL_Dataset.csv

Writes ml-service/models/url_only.joblib plus a model card. The model is trained on
features from urlfeatures.extract(), the same function the backend calls at
request time, so train/serve skew is impossible by construction.

It deliberately does NOT use PhiUSIIL's stored feature columns. See the module
docstring in urlfeatures.py for why they cannot be served.
"""
from __future__ import annotations

import argparse, json, os, platform, subprocess, sys, time
import numpy as np, pandas as pd
from joblib import dump
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, roc_auc_score,
                             average_precision_score, precision_score, recall_score,
                             confusion_matrix)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from phishlens_audit.urlfeatures import extract_frame, FEATURE_NAMES, describe
except ImportError:
    from urlfeatures import extract_frame, FEATURE_NAMES, describe

SEED = 0
LEGIT, PHISH = 1, 0


def _git_rev():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "unknown"


def main(csv_path: str, out_dir: str):
    t0 = time.time()
    print(f"reading {csv_path}")
    df = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    print(f"  {df.shape[0]} rows")

    print("recomputing URL features (ignoring the dataset's stored columns)")
    X = extract_frame(df.URL.astype(str).tolist())
    y = df.label.values

    print("deriving registrable domains for grouped split")
    groups = np.array([describe(u)["registrable_domain"] for u in df.URL.astype(str)])

    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2,
                                   random_state=SEED).split(X, y, groups))
    print(f"  train={len(tr)} test={len(te)} "
          f"(domain-disjoint: {len(set(groups[tr]) & set(groups[te]))} shared domains)")

    clf = RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=SEED)
    clf.fit(X.iloc[tr], y[tr])

    p = clf.predict(X.iloc[te])
    pr = clf.predict_proba(X.iloc[te])[:, 1]
    tn, fp, fn, tp = confusion_matrix(y[te], p, labels=[PHISH, LEGIT]).ravel()
    metrics = {
        "accuracy": float(accuracy_score(y[te], p)),
        "balanced_accuracy": float(balanced_accuracy_score(y[te], p)),
        "roc_auc": float(roc_auc_score(y[te], pr)),
        "pr_auc": float(average_precision_score(y[te], pr)),
        "phishing_precision": float(precision_score(y[te], p, pos_label=PHISH, zero_division=0)),
        "phishing_recall": float(recall_score(y[te], p, pos_label=PHISH)),
        "confusion_matrix": {"phish_caught": int(tn), "phish_missed": int(fp),
                             "legit_flagged": int(fn), "legit_ok": int(tp)},
    }

    # False-positive rate on legitimate DEEP LINKS -- the number that matters in
    # deployment and that PhiUSIIL cannot estimate, because it contains none.
    d = pd.DataFrame([describe(u) for u in df.URL.astype(str).iloc[te]])
    legit_mask = (y[te] == LEGIT)
    deep = legit_mask & (~d.is_bare_homepage.values)
    metrics["legit_deep_links_in_test"] = int(deep.sum())
    metrics["fpr_on_legit_deep_links"] = (
        float((p[deep] == PHISH).mean()) if deep.sum() else None)
    metrics["fpr_on_legit_homepages"] = float(
        (p[legit_mask & d.is_bare_homepage.values] == PHISH).mean())

    os.makedirs(out_dir, exist_ok=True)
    model_path = os.path.join(out_dir, "url_only.joblib")
    dump({"model": clf, "feature_names": FEATURE_NAMES,
          "labels": {"legitimate": LEGIT, "phishing": PHISH}}, model_path)

    card = {
        "name": "phishlens-url-only",
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_rev": _git_rev(),
        "python": platform.python_version(),
        "training_data": {
            "file": os.path.basename(csv_path),
            "rows": int(len(df)),
            "features": "recomputed by urlfeatures.extract(), NOT the stored columns",
            "n_features": len(FEATURE_NAMES),
        },
        "split": "registrable-domain-disjoint, 80/20, seed 0",
        "metrics_on_held_out_phiusiil": metrics,
        "known_limitations": [
            "Trained on PhiUSIIL, whose legitimate class is 100% bare https://www "
            "homepages. The model has never seen a legitimate deep link.",
            "Held-out metrics on PhiUSIIL overstate real performance: the classes "
            "share almost no common support in URL surface form (0.62% of phishing "
            "rows match the legitimate template).",
            "Content/webpage features are NOT used. URLSimilarityIndex, "
            "TLDLegitimateProb and URLCharProb are not computable at serving time.",
            "Any URL with a path or query is outside the training distribution of "
            "the legitimate class; the API returns a warning, not a verdict.",
        ],
    }
    with open(os.path.join(out_dir, "model_card.json"), "w") as fh:
        json.dump(card, fh, indent=2)

    print(f"\nsaved {model_path}")
    print(json.dumps(metrics, indent=2))
    print(f"\ndone in {time.time()-t0:.1f}s")
    print("NOTE: held-out PhiUSIIL metrics are inflated by the dataset's sampling "
          "design. The deep-link FPR above is the honest signal.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="ml-service/models")
    a = ap.parse_args()
    main(a.csv, a.out)
