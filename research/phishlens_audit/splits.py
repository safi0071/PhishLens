"""Split helpers. Grouped splits are registrable-domain-disjoint."""
import numpy as np
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from .config import TEST_SIZE


def make_split(X, y, groups, seed, grouped=True, test_size=TEST_SIZE):
    """Return (train_idx, test_idx) as positional index arrays."""
    y = np.asarray(y)
    n = len(y)
    if grouped:
        gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
        train_idx, test_idx = next(gss.split(np.zeros((n, 1)), y, np.asarray(groups)))
    else:
        train_idx, test_idx = train_test_split(
            np.arange(n), test_size=test_size, random_state=seed, stratify=y)
    if len(np.unique(y[test_idx])) < 2:
        raise ValueError("test fold contains a single class (seed=%r, grouped=%r)"
                         % (seed, grouped))
    return train_idx, test_idx
