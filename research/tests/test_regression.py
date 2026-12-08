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


# Corrections whose feature set still contains the label-derived block.
# `domain_grouped_split` uses all 50 features; `host_only_with_content` is the
# control that keeps LABEL_DERIVED + CONTENT alongside the rebuilt host features.
RETAINS_LABEL_DERIVED = {"domain_grouped_split", "host_only_with_content"}

# Corrections whose feature set still contains the 26 CONTENT features.
# `drop_label_derived` is `no_leak`, i.e. content + url_only; `domain_grouped_split`
# uses all 50; `host_only_with_content` keeps CONTENT beside the rebuilt host
# features. The content block is a second route to inflated matched-support
# performance, independent of the label-derived block, so it has to be exempted
# from (c) in the same way.
RETAINS_CONTENT = {"drop_label_derived", "domain_grouped_split",
                   "host_only_with_content"}

FEATURE_OR_SPLIT_LEVEL = ["drop_label_derived", "drop_content_too",
                          "domain_grouped_split"]


def test_only_surface_parity_correction_reduces_inflation():
    """Corrections acting on the feature matrix or the split leave inflation
    intact; only surface-parity normalisation reduces it, and none recovers
    discriminative power under matched support.

    (a) drop_label_derived, drop_content_too and domain_grouped_split all stay
        at or above 0.99 full-dataset accuracy under both split policies, so
        feature-level and split-level fixes do not deflate the headline number.
    (b) host_only_normalisation falls below 0.90 under both split policies: the
        surface-parity fix is the only one that bites.
    (c) Every correction sits below 0.75 balanced accuracy under matched
        support unless it still carries the label-derived block or the 26
        content features. The two artifact families are independent routes to
        the same inflation, and the content route needs no label-derived
        feature at all: `drop_label_derived` drops that block entirely and
        still scores 0.9945 domain-disjoint (0.9888 random) on the matched
        sample.

        The controlled comparison that isolates the content route is
        `drop_content_too` (19 features, `url_only`, 0.6549) against
        `drop_label_derived` (45 features, `no_leak`, 0.9945), both
        domain-disjoint on the same matched subset: those two feature sets
        differ by exactly the 26 CONTENT columns and by nothing else.

        The `host_only_normalisation` (14 features, 0.6476) vs
        `host_only_with_content` (45 features, 1.0000) pair is *not* that
        comparison. `host_only_with_content` keeps LABEL_DERIVED and CONTENT
        alongside the rebuilt host features, so the two rows differ by both
        artifact blocks at once and the contrast is confounded.

        E5 holds no row carrying the label-derived block without content, so
        label-derived is exempted here as the originally identified route, not
        shown sufficient on its own by this experiment.
    """
    e5 = _results("e5_corrections.csv")

    # (a) feature-level and split-level fixes leave inflation intact
    fs = e5[e5.correction.isin(FEATURE_OR_SPLIT_LEVEL)]
    assert set(fs.correction) == set(FEATURE_OR_SPLIT_LEVEL), sorted(
        set(fs.correction))
    assert set(fs.split) == {"random", "domain_disjoint"}, sorted(set(fs.split))
    bad_a = fs[fs.full_acc < 0.99]
    assert bad_a.empty, "(a) " + bad_a[
        ["correction", "split", "full_acc"]].to_string(index=False)

    # (b) surface-parity normalisation is the only correction that deflates it
    ho = e5[e5.correction == "host_only_normalisation"]
    assert set(ho.split) == {"random", "domain_disjoint"}, sorted(set(ho.split))
    bad_b = ho[ho.full_acc >= 0.90]
    assert bad_b.empty, "(b) " + bad_b[
        ["correction", "split", "full_acc"]].to_string(index=False)

    # (c) no correction recovers discriminative power under matched support
    exempt = RETAINS_LABEL_DERIVED | RETAINS_CONTENT
    bad_c = e5[(e5.matched_bal_acc >= 0.75) & (~e5.correction.isin(exempt))]
    assert bad_c.empty, "(c) " + bad_c[
        ["correction", "split", "matched_bal_acc"]].to_string(index=False)
