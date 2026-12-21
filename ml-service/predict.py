"""
PhishLens prediction service -- three explicit response paths, no imputed zeros.

Mount in your Flask app:

    from predict import bp as predict_bp
    app.register_blueprint(predict_bp)

It owns GET /health, GET /model-card and POST /predict. /health loads the model
and answers 503 when url_only.joblib will not load, so a deployment health
check can see a missing or unreadable model.

Every response carries extraction_status and model_used so the frontend can show
what the system actually knows, rather than a bare verdict the data cannot support.
"""
from __future__ import annotations

import os, json, logging
from typing import Any, Dict

from flask import Blueprint, jsonify, request
from joblib import load
import pandas as pd

# One extractor in the repository, imported from one place. There used to be a
# second copy at backend/urlfeatures.py, and the image copied this module in
# over it; two same-named modules computing different features is how a serving
# path silently diverges from the trained model, so the copy is gone and the
# fallbacks with it. app.py puts research/ on sys.path; the image ships
# research/phishlens_audit at the same relative location.
from phishlens_audit.urlfeatures import extract, describe, FEATURE_NAMES

log = logging.getLogger(__name__)
bp = Blueprint("predict", __name__)

MODEL_DIR = os.environ.get("PHISHLENS_MODEL_DIR", "ml-service/models")
_STATE: Dict[str, Any] = {}


def _state():
    if not _STATE:
        bundle = load(os.path.join(MODEL_DIR, "url_only.joblib"))
        if bundle["feature_names"] != FEATURE_NAMES:
            raise RuntimeError(
                "Feature-name mismatch between saved model and urlfeatures.py. "
                "Retrain with train_and_save.py -- serving a mismatched model "
                "produces confident nonsense."
            )
        card_path = os.path.join(MODEL_DIR, "model_card.json")
        card = json.load(open(card_path)) if os.path.exists(card_path) else {}
        _STATE.update(model=bundle["model"], labels=bundle["labels"], card=card)
    return _STATE


def classify(url: str) -> Dict[str, Any]:
    """Return a verdict, a reduced-confidence verdict, or a warning -- never a
    bare verdict for input the training data cannot speak to."""
    st = _state()
    ctx = describe(url)
    # describe() and extract() prepend "http://" to scheme-less input, so the
    # context's `scheme` cannot tell "http://x" from "x". Record what was typed.
    ctx["scheme_supplied"] = "://" in (url or "").strip()
    feats = extract(url)
    X = pd.DataFrame([feats], columns=FEATURE_NAMES)

    proba = st["model"].predict_proba(X)[0]
    classes = list(st["model"].classes_)
    p_phish = float(proba[classes.index(st["labels"]["phishing"])])

    out: Dict[str, Any] = {
        "url": url,
        "context": ctx,
        "phishing_probability": round(p_phish, 4),
        "model_used": "url_only",
        "extraction_status": "ok",
        "features_used": len(FEATURE_NAMES),
    }

    # PATH 3 -- outside the training distribution of the legitimate class.
    # PhiUSIIL's legitimate class is 100% bare https://www homepages and contains
    # zero legitimate deep links, so the model has no basis for a verdict here.
    if not ctx["is_bare_homepage"]:
        out.update(
            result="warning",
            confidence="none",
            explanation=(
                "This URL has a path or query string. The training data contains "
                "no legitimate URLs of this shape, so the model cannot distinguish "
                "a legitimate deep link from a phishing page. Treat this as "
                "unclassified, not as a detection."
            ),
            safe_to_block=False,
        )
        return out

    # PATH 3, scheme-less -- the model never sees a missing scheme; the extractor
    # supplies "http://", and IsHTTPS=0 alone pushes a bare homepage to phishing
    # (www.google.com scores 1.0, https://www.google.com 0.0019). The verdict
    # would describe the extractor's guess, not the URL, so withhold it.
    if not ctx["scheme_supplied"]:
        out.update(
            result="warning",
            confidence="none",
            explanation=(
                "This URL has no scheme (http:// or https://). The scheme is one "
                "of the model's strongest signals, and guessing it decides the "
                "verdict, so none is given. Re-scan with the full URL, including "
                "its scheme. Treat this as unclassified, not as a detection."
            ),
            safe_to_block=False,
        )
        return out

    # PATH 1 -- in-distribution: a bare homepage, which is what the model saw.
    out.update(
        result="phishing" if p_phish >= 0.5 else "legitimate",
        confidence="normal",
        explanation=(
            "URL is a bare homepage, matching the shape of the training data's "
            "legitimate class. Verdict is within distribution."
        ),
        safe_to_block=bool(p_phish >= 0.9),
    )
    return out


def classify_degraded(url: str, reason: str) -> Dict[str, Any]:
    """PATH 2 -- page fetch or content extraction failed.

    Never impute zeros for missing content features. On PhiUSIIL an all-zero
    content vector separates 23,085 phishing rows from 0 legitimate rows with
    perfect precision, so a model fed zeros on fetch failure will flag every
    slow, bot-blocking or JavaScript-rendered site as phishing.
    """
    out = classify(url)
    out["extraction_status"] = "failed"
    out["extraction_failure_reason"] = reason
    out["confidence"] = "reduced"
    out["safe_to_block"] = False
    out["explanation"] = (
        f"Page content could not be retrieved ({reason}). Content features were "
        "NOT imputed as zeros, because an empty content vector is a near-perfect "
        "proxy for 'phishing' in the training data and would produce a false "
        "detection. Falling back to URL-only analysis. "
    ) + out.get("explanation", "")
    return out


@bp.get("/health")
def health():
    try:
        st = _state()
        return jsonify(status="ok", model="url_only",
                       trained_at=st["card"].get("trained_at"))
    except Exception as exc:
        return jsonify(status="error", detail=str(exc)), 503


@bp.get("/model-card")
def model_card():
    return jsonify(_state()["card"])


@bp.post("/predict")
def predict():
    body = request.get_json(silent=True) or {}
    url = (body.get("url") or "").strip()
    if not url:
        return jsonify(error="missing 'url'"), 400
    if len(url) > 2048:
        return jsonify(error="url too long"), 400
    try:
        return jsonify(classify(url))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        log.exception("prediction failed")
        return jsonify(error="internal error"), 500
