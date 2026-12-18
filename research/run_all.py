#!/usr/bin/env python3
"""Run the whole PhiUSIIL overlap audit: E1 through E7, in order.

Loads the dataset once, computes descriptors once, and continues past any single
experiment's failure, logging the traceback into that experiment's CSV.
Exit code 0 if at least E1-E6 completed.
"""
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

from phishlens_audit.config import (DATASET_PATH, FIGURES_DIR, MANIFESTS_DIR,
                                    RESULTS_DIR, feature_sets)
from phishlens_audit.descriptors import descriptors
from phishlens_audit.loader import load
from phishlens_audit.experiments import (e1_baseline, e2_decomposition, e3_support,
                                         e4_matched, e5_corrections,
                                         e6_metric_sensitivity, e7_external)

EXPERIMENTS = [
    ("E1", e1_baseline, "e1_baseline.csv"),
    ("E2", e2_decomposition, "e2_decomposition.csv"),
    ("E3", e3_support, "e3_support.csv"),
    ("E4", e4_matched, "e4_matched.csv"),
    ("E5", e5_corrections, "e5_corrections.csv"),
    ("E6", e6_metric_sensitivity, "e6_metric_sensitivity.csv"),
    ("E7", e7_external, "e7_external.csv"),
]
REQUIRED = {"E1", "E2", "E3", "E4", "E5", "E6"}


def header(text):
    print("\n" + "=" * 78)
    print(text)
    print("=" * 78, flush=True)


def main():
    for p in (RESULTS_DIR, MANIFESTS_DIR, FIGURES_DIR):
        os.makedirs(p, exist_ok=True)

    header("LOAD  %s" % DATASET_PATH)
    t0 = time.time()
    df = load()
    print("shape %r  labels %r  nulls %d"
          % (df.drop(columns=['reg']).shape, df.label.value_counts().to_dict(),
             int(df.isna().sum().sum())))
    fs = feature_sets(df)
    print("feature sets %r" % {k: len(v) for k, v in fs.items()})
    d = descriptors(df)
    print("descriptors %r in %.1fs" % (list(d.columns), time.time() - t0))

    completed, failed = [], []
    for eid, mod, fallback_csv in EXPERIMENTS:
        header("%s  %s" % (eid, mod.NAME))
        t = time.time()
        try:
            mod.run(df, d, RESULTS_DIR)
            completed.append(eid)
            print("\n%s completed in %.1fs" % (eid, time.time() - t), flush=True)
        except Exception:  # noqa: BLE001
            tb = traceback.format_exc()
            print(tb, file=sys.stderr, flush=True)
            path = os.path.join(RESULTS_DIR, fallback_csv)
            pd.DataFrame([{"experiment": eid, "status": "failed",
                           "traceback": tb}]).to_csv(path, index=False)
            failed.append(eid)

    header("SUMMARY")
    print("completed: %s" % ", ".join(completed) if completed else "completed: none")
    print("failed:    %s" % (", ".join(failed) if failed else "none"))
    ok = REQUIRED.issubset(set(completed))
    print("exit: %d (E1-E6 %s)" % (0 if ok else 1, "all completed" if ok
                                   else "INCOMPLETE"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
