"""Train/serve parity and serving-path tests. These catch the failure mode where
a deployed model returns confident nonsense."""
import math
import os
import sys
import pytest

_ML = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "ml-service")
if _ML not in sys.path:
    sys.path.insert(0, _ML)

try:
    from phishlens_audit.urlfeatures import extract, extract_frame, describe, FEATURE_NAMES
except ImportError:
    from urlfeatures import extract, extract_frame, describe, FEATURE_NAMES


def test_feature_count_and_order_is_fixed():
    assert list(extract("https://www.example.com").keys()) == FEATURE_NAMES
    assert len(FEATURE_NAMES) == 19


def test_extraction_is_deterministic():
    u = "https://sub.foo.co.uk/a/b?x=1&y=2"
    assert extract(u) == extract(u)


def test_frame_matches_scalar_extraction():
    """The bulk path used in training must equal the scalar path used in serving."""
    urls = ["https://www.a.com", "http://1.2.3.4/login?x=1", "https://b.web.app/p"]
    frame = extract_frame(urls)
    for i, u in enumerate(urls):
        scalar = extract(u)
        for name in FEATURE_NAMES:
            assert math.isclose(frame.iloc[i][name], scalar[name], rel_tol=1e-12), name


def test_extractor_takes_no_label():
    import inspect
    assert list(inspect.signature(extract).parameters) == ["url"]


def test_scheme_is_added_when_missing():
    assert extract("example.com")["IsHTTPS"] == 0.0
    assert extract("https://example.com")["IsHTTPS"] == 1.0


def test_describe_flags_deep_links():
    assert describe("https://www.a.com")["is_bare_homepage"] is True
    assert describe("https://www.a.com/login")["is_bare_homepage"] is False
    assert describe("https://www.a.com/?q=1")["is_bare_homepage"] is False


def test_ratios_are_bounded():
    for u in ["https://www.a.com", "http://1.2.3.4/x?y=%41%42&z=1",
              "https://a.b.c.d.e.f.com/"]:
        f = extract(u)
        for k in ("LetterRatioInURL", "DegitRatioInURL", "SpacialCharRatioInURL",
                  "ObfuscationRatio", "CharContinuationRate"):
            assert 0.0 <= f[k] <= 1.0, (u, k, f[k])


def test_empty_url_rejected():
    with pytest.raises(ValueError):
        extract("")


@pytest.fixture(scope="module")
def client():
    pytest.importorskip("flask")
    import os
    from flask import Flask
    mdir = os.environ.get("PHISHLENS_MODEL_DIR", "ml-service/models")
    if not os.path.exists(os.path.join(mdir, "url_only.joblib")):
        pytest.skip("no trained model; run train_and_save.py first")
    from predict import bp
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app.test_client()


def test_deep_link_returns_warning_not_verdict(client):
    body = client.post("/predict", json={"url": "https://www.paypal.com/signin"}).get_json()
    assert body["result"] == "warning"
    assert body["confidence"] == "none"
    assert body["safe_to_block"] is False


def test_bare_homepage_returns_verdict(client):
    body = client.post("/predict", json={"url": "https://www.google.com"}).get_json()
    assert body["result"] in ("legitimate", "phishing")
    assert body["confidence"] == "normal"


def test_degraded_path_never_blocks(client):
    from predict import classify_degraded
    out = classify_degraded("https://www.example.com", "timeout")
    assert out["extraction_status"] == "failed"
    assert out["confidence"] == "reduced"
    assert out["safe_to_block"] is False


def test_missing_url_rejected(client):
    assert client.post("/predict", json={}).status_code == 400


def test_health_and_model_card(client):
    assert client.get("/health").status_code == 200
    assert "known_limitations" in client.get("/model-card").get_json()


def test_every_response_declares_provenance(client):
    for u in ["https://www.a.com", "https://www.a.com/b"]:
        body = client.post("/predict", json={"url": u}).get_json()
        assert "extraction_status" in body and "model_used" in body
