"""The E7 loader against synthetic 20-row files. Demonstrates the adapter only;
the real external corpus never arrived, so no result is implied."""
import pandas as pd
import pytest

from phishlens_audit.external.loaders import load_external

LEGIT = ["https://www.site%d.com/" % i for i in range(10)]
PHISH = ["http://bad%d.example.net/login?id=%d" % (i, i) for i in range(10)]


def _write(tmp_path, ucol, lcol, lab_legit, lab_phish):
    df = pd.DataFrame({ucol: LEGIT + PHISH, lcol: [lab_legit] * 10 + [lab_phish] * 10})
    p = tmp_path / "corpus.csv"
    df.to_csv(p, index=False)
    return p


@pytest.mark.parametrize("ucol,lcol,legit,phish", [
    ("url", "label", "legitimate", "phishing"),
    ("URL", "class", "benign", "malicious"),
    ("Website", "Status", "good", "bad"),
    ("url", "label", 0, 1),
])
def test_adapter_handles_varied_columns(tmp_path, ucol, lcol, legit, phish):
    out, notes = load_external(_write(tmp_path, ucol, lcol, legit, phish))
    assert len(out) == 20
    assert out.label.sum() == 10                       # 1 = legitimate
    assert set(out[out.label == 1].url) == set(LEGIT)
    assert notes["url_column"] == ucol and notes["label_column"] == lcol


def test_unknown_label_values_raise(tmp_path):
    with pytest.raises(ValueError):
        load_external(_write(tmp_path, "url", "label", "fine", "weird"))
