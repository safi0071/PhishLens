"""E7 - train URL-only on PhiUSIIL, test on an independent corpus.

Degrades gracefully: with no corpus present it writes a single skipped row.
"""
import os
import numpy as np
import pandas as pd

from ..config import EXTERNAL_DIR, LEGIT, PHISH, SEEDS
from ..descriptors import host_of, strip_scheme
from ..external.loaders import find_corpus, load_external
from ..metrics import panel
from ..models import build
from ..rebuild import URL_SURFACE_COLS, url_surface_features

NAME = "e7_external"

README = """# External corpus for E7

Drop **one** CSV in this directory. It is gitignored; nothing here is committed
except this README.

The file needs a URL column (`url` / `URL` / `link`) and a binary label column
(`label` / `Label` / `class` / `result`). Label values may be words
(`phishing` / `legitimate`, `benign` / `malicious`) or 0/1 — a bare 0/1 column
is read as `1 = phishing` and flipped to this study's convention
(`1 = legitimate`, `0 = phishing`); the assumption is recorded in
`research/results/e7_external.csv`.

Preferred corpora:

1. **PILU-90K** — Sanchez-Paniagua et al., *Phishing URL Detection: A Real-Case
   Scenario Through Login URLs*, IEEE Access 10 (2022) 42949-42960. Preferred,
   because it contains legitimate login and deep-link URLs, which is exactly
   the region PhiUSIIL omits.
2. Any public multi-class URL corpus containing legitimate deep links, as a
   robustness check.

Where the corpus distinguishes legitimate homepages from legitimate
login/deep-link pages, E7 reports FPR separately for each. That split is the
most useful number in the study for the PhishLens deployment.
"""


def _write_readme():
    os.makedirs(EXTERNAL_DIR, exist_ok=True)
    p = os.path.join(EXTERNAL_DIR, "README.md")
    with open(p, "w") as fh:
        fh.write(README)


def _deep_link(urls):
    out = []
    for u in urls:
        host = host_of(str(u)).lower()
        tail = strip_scheme(str(u))[len(host):]
        out.append(("?" in tail) or (tail.strip("/") != ""))
    return np.array(out)


def run(df, d, outdir):
    _write_readme()
    path = find_corpus(EXTERNAL_DIR)
    outpath = os.path.join(outdir, "e7_external.csv")
    if path is None:
        row = {"experiment": "E7", "status": "skipped",
               "reason": "no external corpus in research/data/external/"}
        out = pd.DataFrame([row])
        out.to_csv(outpath, index=False)
        print(out.to_string(index=False))
        return {"e7_external.csv": out}

    try:
        ext, notes = load_external(path)
    except Exception as exc:  # noqa: BLE001
        out = pd.DataFrame([{"experiment": "E7", "status": "error",
                             "reason": "%s: %s" % (type(exc).__name__, exc),
                             "source_file": os.path.basename(path)}])
        out.to_csv(outpath, index=False)
        print(out.to_string(index=False))
        return {"e7_external.csv": out}

    Xtr = url_surface_features(df["URL"].tolist()).to_numpy(dtype=float)
    ytr = df["label"].to_numpy()
    Xte = url_surface_features(ext["url"].tolist()).to_numpy(dtype=float)
    yte = ext["label"].to_numpy()
    deep = _deep_link(ext["url"].tolist())

    legit = yte == LEGIT
    seg = {"all": np.ones(len(yte), bool),
           "legit_homepage": legit & (~deep),
           "legit_deep_link": legit & deep,
           "phishing": yte == PHISH}

    rows = []
    for seed in SEEDS:
        clf = build("XGBoost", seed)
        clf.fit(Xtr, ytr)
        pred = clf.predict(Xte)
        score = clf.predict_proba(Xte)[:, list(clf.classes_).index(1)]
        pan = panel(yte, pred, score)
        base = {"experiment": "E7", "status": "ok", "seed": seed,
                "model": "XGBoost", "features": "url_surface(%d)"
                % len(URL_SURFACE_COLS),
                "train_n": len(ytr), "test_n": len(yte), **notes}
        rows.append({**base, "segment": "all_panel", "n": len(yte), **pan})
        for sname, m in seg.items():
            if sname == "all":
                continue
            n = int(m.sum())
            if n == 0:
                rows.append({**base, "segment": sname, "n": 0,
                             "note": "segment empty"})
                continue
            if sname == "phishing":
                rate = float((pred[m] == LEGIT).mean())   # missed phishing
                rows.append({**base, "segment": sname, "n": n,
                             "fnr_phishing_missed": rate,
                             "phish_recall_segment": 1.0 - rate})
            else:
                rows.append({**base, "segment": sname, "n": n,
                             "fpr_flagged_phishing": float((pred[m] == PHISH).mean())})
    out = pd.DataFrame(rows)
    out.to_csv(outpath, index=False)
    summary = out[out.segment != "all_panel"].groupby("segment")[
        [c for c in ("fpr_flagged_phishing", "fnr_phishing_missed") if c in out]
    ].agg(["mean", "std"])
    print(out[out.segment == "all_panel"][["seed", "acc", "bal_acc", "roc_auc",
                                           "phish_recall"]].to_string(index=False))
    print(summary.to_string())
    return {"e7_external.csv": out}
