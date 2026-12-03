"""Backend tests: the three explicit response paths, plus the no-impute rule.

The audit in research/ is what these tests encode:
  - every legitimate PhiUSIIL row is a bare https://www. homepage, so a URL
    with a path or query is out of distribution;
  - an all-zero page vector is the dataset's phishing signature, so a failed
    extraction must never be imputed as zeros.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import DEGENERATE, FAILED, OK, OOD, app, get_bundle  # noqa: E402
import urlfeatures  # noqa: E402


@pytest.fixture
def client():
    return app.test_client()


@pytest.fixture(scope="module")
def bundle():
    b = get_bundle()
    if b is None:
        pytest.skip("model.pkl absent - run python backend/train.py")
    return b


def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json["status"] == "ok"
    for key in ("model_ready", "full_model_ready", "url_model_ready"):
        assert key in r.json


def test_index_advertises_the_response_paths(client):
    r = client.get("/")
    assert r.status_code == 200
    assert set(r.json["response_paths"]) == {OK, FAILED, DEGENERATE, OOD}


# ----------------------------------------------------------------- path 1

def test_path1_extraction_ok_uses_full_model(client, bundle):
    """A complete, non-degenerate page vector gets a verdict from the full model."""
    feats = {name: 1 for name in bundle["features"]}
    feats.update({"LineOfCode": 400, "NoOfImage": 12, "NoOfJS": 9,
                  "NoOfCSS": 4, "NoOfExternalRef": 20, "NoOfSelfRef": 30})
    r = client.post("/predict", json={"url": "https://www.example.com",
                                      "features": feats})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["extraction_status"] == OK
    assert body["model_used"] == "full_feature_model"
    assert body["reduced_confidence"] is False
    assert body["prediction"] in ("0", "1")
    assert body["verdict"] in ("Phishing", "Legitimate")
    assert 0.0 <= body["confidence"] <= 1.0


# ----------------------------------------------------------------- path 2

def test_path2_failed_extraction_falls_back_to_url_model(client, bundle):
    """No page features at all: URL-only model, flagged reduced_confidence."""
    if bundle.get("url_pipeline") is None:
        pytest.skip("bundle has no url_pipeline - retrain")
    r = client.post("/predict", json={"url": "https://www.example.com"})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["extraction_status"] == FAILED
    assert body["model_used"] == "url_only_model"
    assert body["reduced_confidence"] is True
    assert body["reason"]
    assert body["missing_feature_count"] == len(bundle["features"])
    assert body["prediction"] in ("0", "1")


def test_path2_degenerate_page_falls_back_to_url_model(client, bundle):
    """An all-zero page vector is crawl failure, not content."""
    if bundle.get("url_pipeline") is None:
        pytest.skip("bundle has no url_pipeline - retrain")
    feats = {name: 0 for name in bundle["features"]}
    r = client.post("/predict", json={"url": "https://www.example.com",
                                      "features": feats})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["extraction_status"] == DEGENERATE
    assert body["model_used"] == "url_only_model"
    assert body["reduced_confidence"] is True
    assert "unrendered" in body["reason"]


def test_zeros_are_never_imputed_for_missing_features(client, bundle):
    """The no-impute rule: a partial vector must not be completed with zeros.

    If zeros were imputed, the partial request would be scored by the
    full-feature model. It must switch models instead.
    """
    if bundle.get("url_pipeline") is None:
        pytest.skip("bundle has no url_pipeline - retrain")
    partial = {bundle["features"][0]: 5}
    r = client.post("/predict", json={"url": "https://www.example.com",
                                      "features": partial})
    assert r.status_code == 200, r.json
    assert r.json["model_used"] == "url_only_model"
    assert r.json["extraction_status"] == FAILED
    assert r.json["missing_feature_count"] == len(bundle["features"]) - 1


# ----------------------------------------------------------------- path 3

@pytest.mark.parametrize("url", [
    "https://www.paypal.com/signin",
    "http://example.com/login?next=/account",
    "https://www.google.com/search?q=x",
])
def test_path3_deep_link_gets_a_warning_not_a_verdict(client, bundle, url):
    r = client.post("/predict", json={"url": url})
    assert r.status_code == 200, r.json
    body = r.json
    assert body["extraction_status"] == OOD
    assert body["model_used"] is None
    assert body["verdict"] is None
    assert body["prediction"] is None
    assert body["warning"]
    assert "no legitimate deep links" in body["note"]


def test_bare_homepage_is_not_treated_as_out_of_distribution(client, bundle):
    for url in ("https://www.example.com", "https://www.example.com/"):
        r = client.post("/predict", json={"url": url})
        assert r.json["extraction_status"] != OOD, url


# ----------------------------------------------------------------- contract

def test_every_response_carries_status_and_model_fields(client, bundle):
    payloads = [
        {"url": "https://www.example.com"},
        {"url": "https://www.example.com/deep/link"},
        {"url": "https://www.example.com",
         "features": {n: 0 for n in bundle["features"]}},
    ]
    for p in payloads:
        body = client.post("/predict", json=p).json
        assert "extraction_status" in body, p
        assert "model_used" in body, p


def test_predict_rejects_invalid_payload(client):
    assert client.post("/predict", json={"wrong": "shape"}).status_code in (400, 503)
    assert client.post("/predict", json={"features": "notanobject"}).status_code in (400, 503)


def test_predict_rejects_non_numeric_feature(client, bundle):
    feats = {name: 1 for name in bundle["features"]}
    feats[bundle["features"][0]] = "abc"
    r = client.post("/predict", json={"url": "https://www.example.com",
                                      "features": feats})
    assert r.status_code == 400


def test_url_feature_extractor_matches_the_research_definition():
    """The backend extractor must agree with research/phishlens_audit/rebuild."""
    research = Path(__file__).resolve().parents[2] / "research"
    if not research.exists():
        pytest.skip("research tree not present")
    sys.path.insert(0, str(research))
    from phishlens_audit.rebuild import URL_SURFACE_COLS, url_surface_features

    assert list(urlfeatures.URL_FEATURES) == list(URL_SURFACE_COLS)
    urls = ["https://www.example.com", "http://1.2.3.4/login?x=1",
            "https://foo.web.app/a/b", "https://a-b.co.uk/"]
    expected = url_surface_features(urls)
    for i, u in enumerate(urls):
        got = urlfeatures.extract(u)
        for c in URL_SURFACE_COLS:
            assert got[c] == pytest.approx(float(expected.iloc[i][c])), (u, c)
