"""PhishLens API.

One model is served: the URL-only classifier in predict.py, trained by
research/train_and_save.py on features recomputed from the raw URL string by
research/phishlens_audit/urlfeatures.py. Its blueprint owns every route that
returns a prediction.

The full-feature path that used to live here was removed on 2026-12-09. It
could not be served honestly:

  - URLSimilarityIndex needs the PhiUSIIL authors' private whitelist;
  - TLDLegitimateProb and URLCharProb need their training-set statistics;
  - the 26 content features need the page fetched and rendered;
  - E8 shows the stored columns cannot be reproduced from the URL column
    without the label.

What remains of the audit's findings is enforced inside predict.py: a URL with
a path or a query gets a warning rather than a verdict, because PhiUSIIL's
legitimate class is entirely bare homepages, and content features are never
imputed as zeros, because an all-zero content vector is the dataset's phishing
signature.
"""
import os
import sys
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

# predict.py imports the one extractor in the repository,
# research/phishlens_audit/urlfeatures.py. Put research/ on the path so that
# import resolves from a source checkout; the image copies the package in at
# the same relative location. Appended, not prepended: research/ also contains
# a tests/ directory, and it must not shadow anything already on the path.
_RESEARCH = Path(__file__).resolve().parents[1] / "research"
if _RESEARCH.is_dir() and str(_RESEARCH) not in sys.path:
    sys.path.append(str(_RESEARCH))

# Tolerant of both launch styles: "app:app" with backend/ on the path, and
# "backend.app:app" from the repository root, which the Dockerfile's CMD uses.
try:
    from predict import bp as predict_bp
except ImportError:  # pragma: no cover - depends on how the app is launched
    from backend.predict import bp as predict_bp

app = Flask(__name__)
# Browser clients are cross-origin: the Angular dev server and GitHub Pages are
# both a different origin from this API. ALLOWED_ORIGIN names the one origin the
# browser may call from; it defaults to the Angular dev server. In production set
#   ALLOWED_ORIGIN=https://safi0071.github.io
# (the GitHub Pages origin). It is deliberately not "*": the default should be
# the narrow one, so a missing env var in production fails closed rather than
# opening the API to every origin on the web.
DEV_ORIGIN = "http://localhost:4200"
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", DEV_ORIGIN)
CORS(app, resources={r"/*": {"origins": ALLOWED_ORIGIN}})

ENDPOINTS = ["/health", "/model-card", "/predict"]


@app.get("/")
def index():
    return jsonify({
        "name": "PhishLens API",
        "model": "url_only",
        "endpoints": ENDPOINTS,
        "note": ("Only URL-only predictions are served. A URL with a path or a "
                 "query returns a warning, not a verdict: the training data "
                 "contains no legitimate deep links."),
    })


# GET /health, GET /model-card and POST /predict all come from predict.py.
# /health is the blueprint's: it loads the model and answers 503 if
# url_only.joblib will not load, which is what render.yaml's health check needs
# to see. This module no longer defines a competing /health rule.
app.register_blueprint(predict_bp)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
