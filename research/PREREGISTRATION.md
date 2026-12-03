# Pre-registration — PhiUSIIL overlap audit
Date: 2026-12-04
Author: Muhammad Safi Ur Rehman (231987)

## Claim under test
PhiUSIIL's classes do not share common support in URL surface form, therefore
no feature-level or split-level correction can recover a valid estimate of
phishing detection performance from this dataset.

## Research questions
RQ1 Which independently sufficient artifacts separate the classes, and how much
    does each account for alone?
RQ2 How much common support do the classes share in URL surface form and page
    availability, and how does retained sample size shrink as matching tightens?
RQ3 Do the corrections proposed in the literature recover a valid estimate when
    measured against a matched-support baseline?
RQ4 Does accuracy stay stable while discriminative power collapses, and does a
    PhiUSIIL-trained model retain skill on an independent corpus?

## Expected findings, committed in advance
E1 reproduces ~100% accuracy, consistent with published work.
E2 finds at least three independently sufficient artifacts.
E3 finds retained phishing fraction below 1% at full template match.
E4 finds balanced accuracy near chance for URL-only models under matched support.
E5 finds every published correction still above 99% accuracy.
E6 finds accuracy varying under one point while ROC-AUC falls over 20 points.
E7 finds a materially elevated false-positive rate on legitimate deep links.

## Protocol fixed in advance
Splits: registrable-domain-disjoint, 80/20, five seeds [0,1,2,3,4].
Models: DecisionTree, RandomForest, XGBoost, LogisticRegression.
Metrics: accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, PR-AUC,
         phishing precision, phishing recall, confusion matrix.
Underpowered threshold: fewer than 200 phishing rows in a subset.

## Deviations
Any deviation from the above is recorded here with its date and reason.

### 2026-12-04 — recorded at build time, before any result was inspected

1. **E7 feature representation.** The spec says "train URL-only on PhiUSIIL,
   test on the external corpus". PhiUSIIL's own 19 URL features are produced by
   the authors' extractor, which is not distributed, so they cannot be
   recomputed on another corpus. E7 therefore recomputes a single transferable
   20-column surface representation (`phishlens_audit/rebuild.url_surface_features`)
   from the raw URL string on *both* sides. The in-dataset `url_only` set is
   still used everywhere else (E4, E5, E6) exactly as specified.

2. **E5 host-only normalisation redefined as a single intervention.**
   *Recorded 2026-12-04, after the first run, by the author's decision.* The
   first implementation replaced the entire feature set with 14 host-derived
   features, which also dropped the content and label-derived features. That
   measured 0.8184 accuracy on the full dataset and 0.6476 balanced accuracy
   under matched support — numerically identical to `all_combined` apart from
   the split, which showed the two rows had been conflated. Section 6 lists
   "all of the above combined" as a distinct correction, and the other three
   corrections are each a single intervention on the otherwise-full feature
   set. Host-only normalisation is therefore now implemented as surface-form
   normalisation alone: the 19 URL-structural features are replaced by features
   rebuilt from the `www.`-stripped host, while the content (26) and
   label-derived (5) features are retained, since dropping those is a separate
   correction. `all_combined` is unchanged. E5 was re-run under this
   definition; no other experiment's numbers are affected, because E5 is the
   only consumer of `rebuild.host_only_features`.

   The superseded measurement is retained here rather than discarded:
   host_only (aggressive reading) full_acc 0.818414 +- 0.000885,
   all_combined full_acc 0.804390 +- 0.015963.

3. **Split used by the feature-level corrections in E5.** Section 6 lists
   "domain-grouped split" as its own correction, so the two feature-level
   corrections (`drop_label_derived`, `drop_content_too`) are evaluated on the
   literature's random split, holding everything but the feature set fixed.
   `all_combined` applies the grouped split together with the other two.

4. **E2e artifact groups.** The spec asks for leave-one-artifact-in and
   leave-one-artifact-out ladders without enumerating the artifacts. Six groups
   are used, defined in `phishlens_audit/experiments/e2_decomposition.py`:
   `URLSimilarityIndex`, `label_derived`, `content`, `degenerate_signature`,
   `template_IsHTTPS`, `url_lexical`.

5. **E2b third zero-parameter rule.** Section 9 fixes two rules and their
   expected accuracies. The third is `degenerate page -> phish`, chosen because
   it is the one remaining artifact that is zero-parameter and independently
   sufficient.

6. **Makefile location.** Section 3 places the Makefile at `research/Makefile`
   while section 7's targets use `research/...` relative paths and are invoked
   as `make -C . run`. Both files exist with identical content; the repo-root
   copy is the one those paths resolve against.

7. **Environment setup.** `python3-venv`/`python3-pip` were already present and
   `.venv` already existed (Python 3.12.3), so the `apt install` and
   `python3 -m venv` steps were no-ops; the three missing packages (`xgboost`,
   `tldextract`, `matplotlib`) were installed into the existing venv and
   `research/requirements.txt` was written from `pip freeze`.

8. **PR-AUC convention.** The metric panel reports PR-AUC for the *phishing*
   class (average precision with `pos_label=0`), consistent with the spec's
   instruction that phishing metrics use `pos_label=0`. ROC-AUC is reported on
   the native `label == 1` score, which is symmetric anyway.

## Deviations
2026-12-04 — Expected finding for E5 was "every published correction still
above 99% accuracy". FALSIFIED. Four of five corrections applied individually
remain above 99.7%; the combination (url_only + host-only + domain-grouped,
14 features) falls to 80.44% on the full sample. However that configuration
still scores 64.76% balanced accuracy under matched support. Revised claim:
corrections reduce inflation on the full sample without recovering
discriminative power where the classes overlap. Original hypothesis retained
above, unedited.

### 2026-12-04 (second revision)

After fixing `host_only_normalisation` to apply to the `url_only` feature set,
host-only alone scores 80.44% domain-disjoint and 81.84% random. The earlier
80.44% attributed to `all_combined` was host-only doing the work. Final claim
recorded in test docstring.
