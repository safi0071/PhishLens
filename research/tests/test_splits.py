"""A grouped split must be registrable-domain-disjoint."""
import numpy as np
import pytest

from phishlens_audit.config import SEEDS
from phishlens_audit.splits import make_split


def _toy(n=600, n_groups=40, seed=7):
    rng = np.random.default_rng(seed)
    groups = np.array(["d%02d.com" % (i % n_groups) for i in range(n)])
    y = rng.integers(0, 2, n)
    X = rng.normal(size=(n, 3))
    return X, y, groups


@pytest.mark.parametrize("seed", SEEDS)
def test_grouped_split_is_domain_disjoint(seed):
    X, y, groups = _toy()
    tr, te = make_split(X, y, groups, seed, grouped=True)
    assert not set(groups[tr]) & set(groups[te])
    assert len(set(tr) & set(te)) == 0
    assert len(tr) + len(te) == len(y)


@pytest.mark.parametrize("seed", SEEDS)
def test_random_split_is_not_domain_disjoint_but_is_stratified(seed):
    X, y, groups = _toy()
    tr, te = make_split(X, y, groups, seed, grouped=False)
    assert set(groups[tr]) & set(groups[te])          # the literature's split
    assert abs(y[tr].mean() - y[te].mean()) < 0.05


def test_single_class_test_fold_raises():
    X = np.zeros((20, 2))
    y = np.array([0] * 18 + [1, 1])
    groups = np.array(["a"] * 18 + ["b", "b"])
    with pytest.raises(ValueError):
        make_split(X, y, groups, 0, grouped=True, test_size=0.5)
