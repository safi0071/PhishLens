"""ml-service tests for the URL-only prediction service.

One model is served, so there is one set of response paths. The audit in
research/ is what these tests encode:
  - every legitimate PhiUSIIL row is a bare https://www. homepage, so a URL
    with a path or query is out of distribution and must get a warning rather
    than a verdict;
  - content features are never imputed as zeros, because an all-zero content
    vector is the dataset's phishing signature.

The full-feature endpoint and its tests were removed on 2026-12-09 along with
model.pkl: the features it required cannot be obtained at serving time. The
extractor-agreement test went with them, since it compared two extractors and
only one now exists.
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app  # noqa: E402


@pytest.fixture
def client():
    return app.test_client()


# ===========================================================================
# The URL-only prediction service, mounted from predict.py as a blueprint.
# ===========================================================================

def test_health_returns_200(client):
    """The deployment health check (render.yaml healthCheckPath) must answer."""
    assert client.get("/health").status_code == 200


def test_health_reports_the_served_model(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json["status"] == "ok"
    assert r.json["model"] == "url_only"
    assert r.json["trained_at"], "health should report when the model was trained"


def test_health_is_503_when_the_model_will_not_load(client, tmp_path, monkeypatch):
    """The reason the two /health rules were merged into the blueprint's.

    app.py used to define its own /health, which shadowed this one and always
    answered 200, so Render could not tell a deploy with no usable model from a
    working one. A missing url_only.joblib must fail the health check.
    """
    import predict as predict_module

    monkeypatch.setattr(predict_module, "MODEL_DIR", str(tmp_path))
    monkeypatch.setattr(predict_module, "_STATE", {})
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json["status"] == "error"
    assert r.json["detail"]


def test_index_advertises_the_served_endpoints(client):
    r = client.get("/")
    assert r.status_code == 200
    assert set(r.json["endpoints"]) == {"/health", "/model-card", "/predict"}
    assert r.json["model"] == "url_only"


def test_model_card_reports_known_limitations(client):
    """The model card is served, and it carries the limitations.

    This is the key the frontend reads to show what the model has not seen:
    PhiUSIIL's legitimate class is all bare homepages, so the limitations are
    part of the contract, not documentation.
    """
    r = client.get("/model-card")
    assert r.status_code == 200
    assert "known_limitations" in r.json
    assert r.json["known_limitations"], "known_limitations must not be empty"


def test_predict_bare_homepage_gives_a_verdict_at_normal_confidence(client):
    """In distribution: a bare homepage is the shape the model was fitted on."""
    r = client.post("/predict", json={"url": "https://www.example.com"})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["result"] in ("phishing", "legitimate")
    assert body["confidence"] == "normal"
    assert body["model_used"] == "url_only"
    assert body["extraction_status"] == "ok"
    assert 0.0 <= body["phishing_probability"] <= 1.0


@pytest.mark.parametrize("url", [
    "https://www.paypal.com/signin",
    "http://example.com/login?next=/account",
    "https://www.google.com/search?q=x",
])
def test_predict_url_with_a_path_warns_instead_of_deciding(client, url):
    """Out of distribution: no legitimate deep link exists in the training data,
    so the service must withhold a verdict and must not invite a block."""
    r = client.post("/predict", json={"url": url})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["result"] == "warning"
    assert body["confidence"] == "none"
    assert body["safe_to_block"] is False
    assert body["explanation"]


@pytest.mark.parametrize("url", [
    "www.google.com",
    "google.com",
    "www.paypa1-secure.com",
    "  www.example.com  ",
])
def test_predict_scheme_less_url_warns_instead_of_deciding(client, url):
    """No scheme: the extractor would guess http://, and that guess alone
    decides the verdict (www.google.com scored 1.0 phishing). Withhold it."""
    r = client.post("/predict", json={"url": url})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["result"] == "warning"
    assert body["confidence"] == "none"
    assert body["safe_to_block"] is False
    assert body["context"]["scheme_supplied"] is False
    assert "scheme" in body["explanation"]


@pytest.mark.parametrize("url", ["https://www.google.com", "http://www.example.com"])
def test_predict_url_with_a_scheme_still_gets_a_verdict(client, url):
    r = client.post("/predict", json={"url": url})
    assert r.status_code == 200, r.json
    assert r.json["result"] in ("phishing", "legitimate")
    assert r.json["confidence"] == "normal"
    assert r.json["context"]["scheme_supplied"] is True


def test_predict_without_a_url_is_a_400(client):
    assert client.post("/predict", json={}).status_code == 400
    assert client.post("/predict", json={"url": "   "}).status_code == 400


# --------------------------------------------------------------- wiring itself

def test_blueprint_owns_every_route_that_predicts(client):
    """The endpoints resolve to predict.py's blueprint, and app.py defines no
    competing rule: one /health, one /predict, no /predict-full, no /sample."""
    rules = [(r.rule, r.endpoint) for r in app.url_map.iter_rules()]
    by_rule = dict(rules)
    assert by_rule.get("/model-card") == "predict.model_card"
    assert by_rule.get("/predict") == "predict.predict"
    assert by_rule.get("/health") == "predict.health"
    assert [r for r, _ in rules].count("/health") == 1
    assert "/predict-full" not in by_rule
    assert "/sample" not in by_rule


def test_one_extractor_is_importable_and_it_is_the_research_one():
    """predict.py must use research/phishlens_audit/urlfeatures.py, and the old
    ml-service/urlfeatures.py copy must be gone: two same-named extractors is how
    serving silently diverges from training."""
    import predict as predict_module
    from phishlens_audit import urlfeatures as canonical

    assert predict_module.extract is canonical.extract
    assert not (Path(__file__).resolve().parents[1] / "urlfeatures.py").exists()


def test_model_features_match_the_extractor():
    """The bundle is validated against FEATURE_NAMES at load; pin it here too."""
    import predict as predict_module
    from phishlens_audit.urlfeatures import FEATURE_NAMES

    assert predict_module._state()["model"]
    assert len(FEATURE_NAMES) == 19


def test_default_model_dir_resolves_from_the_repository_root():
    """PHISHLENS_MODEL_DIR's default is relative, so it only resolves when the
    process runs from the repository root. Pin that, since the deployment sets
    the variable explicitly and a source checkout relies on the default."""
    import predict as predict_module

    model_dir = Path(os.environ.get("PHISHLENS_MODEL_DIR",
                                    predict_module.MODEL_DIR))
    assert model_dir.is_dir(), f"{model_dir} not found from cwd {Path.cwd()}"
    assert (model_dir / "url_only.joblib").is_file()
    assert (model_dir / "model_card.json").is_file()


def test_cors_allows_the_configured_origin(client):
    """Browser clients are cross-origin; the dev server is the default."""
    from app import ALLOWED_ORIGIN, DEV_ORIGIN

    assert ALLOWED_ORIGIN == os.environ.get("ALLOWED_ORIGIN", DEV_ORIGIN)
    r = client.get("/health", headers={"Origin": ALLOWED_ORIGIN})
    assert r.headers.get("Access-Control-Allow-Origin") == ALLOWED_ORIGIN
