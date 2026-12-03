"""PhishLens API.

Three explicit response paths, chosen by what the caller could actually
extract. The audit in research/ found that PhiUSIIL's legitimate class consists
entirely of bare `https://www.<host>` homepages (134,850 of 134,850), that only
0.62% of phishing rows share that surface form, and that 22.87% of phishing
rows are pages that never rendered. Three consequences are enforced here:

1. Missing page features are never imputed as zeros. An all-zero page vector is
   the dataset's phishing signature, so imputing zeros on failed extraction
   manufactures a phishing verdict. Instead the request falls back to the
   URL-only model and the response is flagged.
2. A URL with a path or a query is outside the training distribution: the
   training data contains no legitimate deep links at all. Such a request gets
   a warning, not a verdict.
3. Every response carries `extraction_status` and `model_used`.
"""
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request
from flask_cors import CORS

import urlfeatures

app = Flask(__name__)
# Set ALLOWED_ORIGIN to the deployed frontend origin in production; it defaults
# to "*" for local development only.
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
CORS(app, resources={r"/*": {"origins": ALLOWED_ORIGIN}})

MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"
_bundle = None

# Response path names, carried in `extraction_status`.
OK = "extraction_ok"
FAILED = "extraction_failed"
DEGENERATE = "degenerate_page"
OOD = "out_of_distribution"

OOD_NOTE = ("The training data contains no legitimate deep links: every "
            "legitimate row in PhiUSIIL is a bare https://www. homepage. A URL "
            "with a path or a query therefore sits outside the region the "
            "model was fitted on, and any verdict would be extrapolation.")
NO_IMPUTE_NOTE = ("Page features were not imputed. An all-zero page vector is "
                  "the dataset's phishing signature, so filling missing "
                  "extraction with zeros would manufacture a phishing verdict.")


def get_bundle():
    global _bundle
    if _bundle is None and MODEL_PATH.exists():
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def _has_url_model(bundle):
    return bool(bundle) and bundle.get("url_pipeline") is not None


def _predict_with(pipeline, X):
    """Return (label, category, confidence, class_probabilities)."""
    label = str(pipeline.predict(X)[0])
    probs = None
    confidence = None
    if hasattr(pipeline, "predict_proba"):
        p = pipeline.predict_proba(X)[0]
        classes = [str(c) for c in pipeline.classes_]
        probs = {c: float(v) for c, v in zip(classes, p)}
        confidence = float(max(p))
    # PhiUSIIL convention: label 0 = phishing, 1 = legitimate.
    category = {"0": "Phishing", "1": "Legitimate"}.get(
        label, "Predicted class: %s" % label)
    return label, category, confidence, probs


def _coerce(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError("not numeric")


@app.get("/")
def index():
    return jsonify({
        "name": "PhishLens API",
        "endpoints": ["/health", "/sample", "/predict"],
        "response_paths": [OK, FAILED, DEGENERATE, OOD],
    })


@app.get("/health")
def health():
    bundle = get_bundle()
    return jsonify({
        "status": "ok",
        "model_ready": bundle is not None,
        "full_model_ready": bool(bundle) and bundle.get("pipeline") is not None,
        "url_model_ready": _has_url_model(bundle),
    })


@app.get("/sample")
def sample():
    bundle = get_bundle()
    if bundle is None:
        return jsonify({"error": "Model not trained yet. Run python backend/train.py"}), 503
    return jsonify({
        "url": "https://www.example.com",
        "features": {name: 0 for name in bundle["features"]},
        "note": ("Example feature vector only, not extracted from a real URL. "
                 "Sending it as-is will be read as a degenerate page."),
    })


@app.post("/predict")
def predict():
    bundle = get_bundle()
    if bundle is None:
        return jsonify({"error": "Model not trained yet. Run python backend/train.py"}), 503

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Send a JSON object with a 'url' and/or a 'features' object."}), 400

    url = body.get("url")
    supplied = body.get("features")
    if supplied is not None and not isinstance(supplied, dict):
        return jsonify({"error": "'features' must be an object."}), 400
    if not url and not supplied:
        return jsonify({"error": "Send at least one of 'url' or 'features'."}), 400

    # ---------------------------------------------------- path 3: out of distribution
    if url and urlfeatures.has_path_or_query(url):
        return jsonify({
            "url": url,
            "extraction_status": OOD,
            "model_used": None,
            "verdict": None,
            "prediction": None,
            "category": None,
            "confidence": None,
            "warning": ("This URL has a path or a query, so it lies outside the "
                        "training distribution. No verdict is returned."),
            "reason": "url_has_path_or_query",
            "note": OOD_NOTE,
        }), 200

    expected = list(bundle["features"])
    url_only_expected = list(bundle.get("url_features") or [])

    # Did the caller actually supply a usable page vector?
    missing, bad = [], []
    row = {}
    if supplied:
        for name in expected:
            try:
                v = _coerce(supplied.get(name))
            except ValueError:
                bad.append(name)
                continue
            if v is None:
                missing.append(name)
            else:
                row[name] = v
    else:
        missing = expected

    if bad:
        return jsonify({"error": "Non-numeric values for: %s" % ", ".join(sorted(bad)[:10])}), 400

    degenerate = bool(supplied) and urlfeatures.is_degenerate(row)
    extraction_ok = (not missing) and not degenerate

    # ---------------------------------------------------- path 1: full extraction
    if extraction_ok:
        X = pd.DataFrame([row], columns=expected)
        label, category, confidence, probs = _predict_with(bundle["pipeline"], X)
        return jsonify({
            "url": url,
            "extraction_status": OK,
            "model_used": "full_feature_model",
            "n_features_used": len(expected),
            "verdict": category,
            "prediction": label,
            "category": category,
            "confidence": confidence,
            "class_probabilities": probs,
            "reduced_confidence": False,
        }), 200

    # ------------------------------- path 2: failed extraction or degenerate page
    status = DEGENERATE if degenerate else FAILED
    if degenerate:
        reason = ("The supplied page vector carries the unrendered signature "
                  "(LineOfCode <= %d with no images, scripts, stylesheets or "
                  "references). 22.87%% of PhiUSIIL phishing rows and 0 "
                  "legitimate rows match it, so the full-feature model would be "
                  "reading crawl failure, not page content."
                  % urlfeatures.DEGENERATE_LOC_MAX)
    else:
        reason = ("Page features were not supplied or were incomplete (%d of %d "
                  "missing), so the full-feature model cannot be used. %s"
                  % (len(missing), len(expected), NO_IMPUTE_NOTE))

    if not url:
        return jsonify({
            "extraction_status": status,
            "model_used": None,
            "verdict": None,
            "prediction": None,
            "confidence": None,
            "error": ("Cannot fall back to the URL-only model without a 'url'. "
                      + reason),
        }), 400
    if not _has_url_model(bundle):
        return jsonify({
            "url": url,
            "extraction_status": status,
            "model_used": None,
            "verdict": None,
            "prediction": None,
            "confidence": None,
            "error": ("URL-only model unavailable in this bundle. Retrain with "
                      "python backend/train.py. " + reason),
        }), 503

    feats = urlfeatures.extract(url)
    X = pd.DataFrame([[feats[c] for c in url_only_expected]],
                     columns=url_only_expected)
    label, category, confidence, probs = _predict_with(bundle["url_pipeline"], X)
    return jsonify({
        "url": url,
        "extraction_status": status,
        "model_used": "url_only_model",
        "n_features_used": len(url_only_expected),
        "verdict": category,
        "prediction": label,
        "category": category,
        "confidence": confidence,
        "class_probabilities": probs,
        "reduced_confidence": True,
        "reason": reason,
        "missing_feature_count": len(missing),
        "note": NO_IMPUTE_NOTE,
    }), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
