"""The single evaluation entry point used by every experiment."""
import numpy as np

from .config import MIN_MINORITY, PHISH, SEEDS
from .metrics import PANEL_KEYS, panel
from .models import build
from .splits import make_split


def _importances(clf, cols):
    """Mean feature importance for whichever model family was fitted."""
    import numpy as _np
    est = clf
    if hasattr(clf, "steps"):
        est = clf.steps[-1][1]
    if hasattr(est, "feature_importances_"):
        vals = _np.asarray(est.feature_importances_, dtype=float)
    elif hasattr(est, "coef_"):
        vals = _np.abs(_np.asarray(est.coef_, dtype=float)).ravel()
    else:
        return {}
    if len(vals) != len(cols):
        return {}
    return {c: float(v) for c, v in zip(cols, vals)}


def evaluate(df, cols, mask=None, grouped=True, model="XGBoost",
             seeds=SEEDS, min_minority=MIN_MINORITY, X_override=None,
             collect=False):
    """Fit `model` on `cols` over `df[mask]` across `seeds`; return mean/sd panel.

    X_override lets a correction supply a rebuilt feature matrix (aligned to
    df.index) instead of reading columns off df; `cols` then names its columns.
    """
    sub = df if mask is None else df[np.asarray(mask)]
    n = int(len(sub))
    n_phish = int((sub["label"] == PHISH).sum())
    out = {"n": n, "n_phish": n_phish, "n_legit": int(n - n_phish),
           "underpowered": bool(n_phish < min_minority)}
    if out["underpowered"]:
        out["note"] = "underpowered: n_phish < %d" % min_minority
        return out

    if X_override is None:
        X = sub[list(cols)].to_numpy(dtype=float)
    else:
        X = np.asarray(X_override.loc[sub.index, list(cols)], dtype=float)
    y = sub["label"].to_numpy()
    groups = sub["reg"].to_numpy()

    runs, errors = [], []
    per_seed, imps = [], []
    for seed in seeds:
        try:
            tr, te = make_split(X, y, groups, seed, grouped=grouped)
            clf = build(model, seed)
            clf.fit(X[tr], y[tr])
            pred = clf.predict(X[te])
            if hasattr(clf, "predict_proba"):
                score = clf.predict_proba(X[te])[:, list(clf.classes_).index(1)]
            else:                                     # pragma: no cover
                score = clf.decision_function(X[te])
            pan = panel(y[te], pred, score)
            runs.append(pan)
            if collect:
                per_seed.append({"seed": seed, "tn": pan["tn"], "fp": pan["fp"],
                                 "fn": pan["fn"], "tp": pan["tp"],
                                 "acc": pan["acc"], "bal_acc": pan["bal_acc"]})
                imps.append(_importances(clf, list(cols)))
        except Exception as exc:  # noqa: BLE001
            errors.append("seed %s: %s: %s" % (seed, type(exc).__name__, exc))

    out["n_seeds_ok"] = len(runs)
    if not runs:
        out["note"] = "all seeds failed | " + " | ".join(errors)
        return out
    if errors:
        out["note"] = " | ".join(errors)
    for k in PANEL_KEYS:
        vals = np.array([r[k] for r in runs], dtype=float)
        out[k] = float(np.nanmean(vals))
        out[k + "_sd"] = float(np.nanstd(vals, ddof=0))
    if collect:
        out["_per_seed"] = per_seed
        merged = {}
        for d in imps:
            for c, v in d.items():
                merged.setdefault(c, []).append(v)
        out["_importances"] = {c: float(np.mean(v)) for c, v in merged.items()}
    return out
