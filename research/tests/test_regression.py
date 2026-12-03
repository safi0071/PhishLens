"""Section 9 acceptance checks.

Exact checks are measured directly on the UCI release (id 967). A failure here
means the loader or the descriptors are wrong - fix those, never the expected
value.

Directional checks read the committed result CSVs, so `python3 research/run_all.py`
must have been run first.
"""
import os
import numpy as np
import pandas as pd
import pytest

from phishlens_audit.config import LEGIT, PHISH, RESULTS_DIR, feature_sets
from phishlens_audit.descriptors import descriptors, is_degenerate
from phishlens_audit.loader import load

PCT = 1e-4          # tolerance on percentages stated to 2dp


@pytest.fixture(scope="module")
def data():
    df = load()
    return df, descriptors(df)


# ---------------------------------------------------------------- exact checks

def test_dataset_shape(data):
    df, _ = data
    assert df.drop(columns=["reg"]).shape == (235795, 56)


def test_label_counts(data):
    df, _ = data
    assert int((df.label == LEGIT).sum()) == 134850
    assert int((df.label == PHISH).sum()) == 100945


def test_no_nulls(data):
    df, _ = data
    assert int(df.isna().sum().sum()) == 0


def test_feature_set_sizes(data):
    df, _ = data
    assert {k: len(v) for k, v in feature_sets(df).items()} == {
        "all": 50, "no_leak": 45, "url_only": 19}


def test_url_similarity_index_100_by_class(data):
    df, _ = data
    m = df.URLSimilarityIndex == 100
    assert int(m[df.label == LEGIT].sum()) == 134850
    assert int(m[df.label == PHISH].sum()) == 786
    assert float(m[df.label == LEGIT].mean()) * 100 == pytest.approx(100.00, abs=PCT)
    assert float(m[df.label == PHISH].mean()) * 100 == pytest.approx(0.78, abs=0.005)


def test_full_template_by_class(data):
    df, d = data
    m = d.bare_home & d.https & d.www
    assert int(m[df.label == LEGIT].sum()) == 134850
    assert int(m[df.label == PHISH].sum()) == 627
    assert float(m[df.label == PHISH].mean()) * 100 == pytest.approx(0.62, abs=0.005)


def test_phish_bare_home_ladder(data):
    df, d = data
    P = df.label == PHISH
    assert int(d.bare_home[P].sum()) == 40514
    assert float(d.bare_home[P].mean()) * 100 == pytest.approx(40.13, abs=0.005)
    m = d.bare_home & d.https
    assert int(m[P].sum()) == 2252
    assert float(m[P].mean()) * 100 == pytest.approx(2.23, abs=0.005)


def test_degenerate_counts(data):
    df, d = data
    assert int(d.degenerate[df.label == LEGIT].sum()) == 0
    assert int(d.degenerate[df.label == PHISH].sum()) == 23085
    assert float(d.degenerate[df.label == PHISH].mean()) * 100 == pytest.approx(
        22.87, abs=0.005)


def test_exact_duplicate_urls(data):
    df, _ = data
    assert int(df.URL.duplicated().sum()) == 425


def test_no_duplicate_feature_rows_with_conflicting_labels(data):
    df, _ = data
    cols = feature_sets(df)["all"]
    g = df.groupby(cols, sort=False)["label"].nunique()
    assert int((g > 1).sum()) == 0


def test_rule_url_similarity_index(data):
    df, _ = data
    pred = np.where(df.URLSimilarityIndex == 100, LEGIT, PHISH)
    acc = float((pred == df.label.to_numpy()).mean()) * 100
    assert acc == pytest.approx(99.67, abs=0.005)


def test_rule_template(data):
    df, d = data
    pred = np.where((d.bare_home & d.https & d.www).to_numpy(), LEGIT, PHISH)
    acc = float((pred == df.label.to_numpy()).mean()) * 100
    assert acc == pytest.approx(99.73, abs=0.005)


def test_degenerate_threshold_sweep_monotone(data):
    df, _ = data
    prev = -1
    for t in (0, 2, 5, 10, 20):
        n = int(is_degenerate(df, loc_threshold=t)[df.label == PHISH].sum())
        assert n >= prev
        prev = n
        assert int(is_degenerate(df, loc_threshold=t)[df.label == LEGIT].sum()) == 0


# ---------------------------------------------------------- directional checks

def _results(name):
    p = os.path.join(RESULTS_DIR, name)
    if not os.path.exists(p):
        pytest.fail("%s missing - run `python3 research/run_all.py` first" % name)
    df = pd.read_csv(p)
    if "status" in df.columns and (df.status == "failed").any():
        pytest.fail("%s records a failed run" % name)
    return df


def test_e1_random_split_accuracy_at_least_999():
    e1 = _results("e1_baseline.csv")
    assert float(e1.acc.max()) >= 0.999, e1[["model", "acc"]].to_string()


def test_url_only_full_dataset_balanced_accuracy_at_least_99():
    e4 = _results("e4_matched.csv")
    m = e4[(e4.feature_set == "url_only") & (e4.level == "1_none")]
    assert not m.empty
    assert float(m.bal_acc.max()) >= 0.99, m[["model", "bal_acc"]].to_string()


def test_url_only_full_template_balanced_accuracy_at_most_70():
    e4 = _results("e4_matched.csv")
    m = e4[(e4.feature_set == "url_only") & (e4.level == "4_full_template")
           & (~e4.underpowered.astype(bool))]
    assert not m.empty, "full-template cell underpowered or missing"
    assert float(m.bal_acc.max()) <= 0.70, m[["model", "bal_acc"]].to_string()


def test_url_only_full_template_roc_auc_at_most_80():
    e4 = _results("e4_matched.csv")
    m = e4[(e4.feature_set == "url_only") & (e4.level == "4_full_template")
           & (~e4.underpowered.astype(bool))]
    assert not m.empty
    assert float(m.roc_auc.max()) <= 0.80, m[["model", "roc_auc"]].to_string()


def test_accuracy_moves_at_most_one_point_to_full_template():
    e4 = _results("e4_matched.csv")
    for fs in ("url_only", "no_leak"):
        a = e4[(e4.feature_set == fs) & (e4.level == "1_none")]
        b = e4[(e4.feature_set == fs) & (e4.level == "4_full_template")
               & (~e4.underpowered.astype(bool))]
        if b.empty:
            continue
        for model in a.model.unique():
            av = a[a.model == model].acc
            bv = b[b.model == model].acc
            if av.empty or bv.empty:
                continue
            delta = abs(float(av.iloc[0]) - float(bv.iloc[0])) * 100
            assert delta <= 1.0, "%s/%s accuracy moved %.3f pp" % (fs, model, delta)


def test_individual_corrections_above_99_but_combination_is_not():
    """Each correction applied alone still looks excellent; stacking them all
    is the only configuration that does not, and it still fails under matched
    support."""
    e5 = _results("e5_corrections.csv")
    individual = ["drop_label_derived", "drop_content_too",
                  "host_only_normalisation", "domain_grouped_split"]
    ind = e5[e5.correction.isin(individual)]
    assert set(ind.correction) == set(individual), sorted(set(ind.correction))
    bad = ind[ind.full_acc < 0.99]
    assert bad.empty, bad[["correction", "split", "full_acc"]].to_string(
        index=False)

    comb = e5[e5.correction == "all_combined"]
    assert not comb.empty
    assert (comb.full_acc < 0.99).all(), comb[
        ["correction", "split", "full_acc"]].to_string(index=False)
    assert (comb.matched_bal_acc < 0.75).all(), comb[
        ["correction", "split", "matched_bal_acc"]].to_string(index=False)
