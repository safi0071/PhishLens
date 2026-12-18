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

### 2026-12-08 — three corrections to E5

9. **FIX 1 (measurement bug): the matched-support evaluation ignored the row's
   split policy.** Found after the first E5 run under the two-split table.
   `e5_corrections.run` evaluated the matched-support baseline with
   `grouped=True` hard-coded and wrote `matched_split="domain_disjoint"` as a
   literal, so each correction's `matched_*` columns were computed once and
   emitted against both the `random` and the `domain_disjoint` row. In
   `e5_corrections.csv` every `matched_bal_acc` was byte-identical across the
   two splits (e.g. `drop_content_too` 0.654865 twice) while `full_acc`
   correctly differed — that asymmetry is what exposed it. The matched call now
   passes `grouped=grouped` and `matched_split` records `split_name`, so the
   matched evaluation follows the row's own split policy, the same way the
   full-dataset evaluation already did. E5 was re-run.

   **Conclusions are unchanged, and the reason is that the reused values were
   the grouped-split ones.** The new `domain_disjoint` rows are byte-identical
   to the old (verified column by column across all five corrections), so every
   number previously published was the honest, domain-disjoint measurement; the
   error was one of attribution, printing it a second time under the `random`
   label. Of the newly measured random-split matched balanced accuracies, three
   are lower than their grouped counterpart and two are equal, those two being
   the rows already saturated at 1.0; none is higher, so no claim weakens.
   (This holds for balanced accuracy, the metric the claims rest on, not for
   every metric in the panel: `host_only_normalisation` matched ROC-AUC rises
   slightly, 0.740081 grouped to 0.741635 random.)

   | correction | matched bal. acc., random | matched bal. acc., grouped |
   |---|---|---|
   | drop_label_derived | 0.988800 | 0.994546 |
   | drop_content_too | 0.641511 | 0.654865 |
   | host_only_normalisation | 0.637489 | 0.647646 |
   | host_only_with_content (control) | 1.000000 | 1.000000 |
   | domain_grouped_split | 1.000000 | 1.000000 |

   Three of the five corrections now differ between the two splits. The other
   two cannot: `host_only_with_content` and `domain_grouped_split` are
   saturated at exactly 1.0 with sd 0.0 under both policies, so equal values
   there are the measurement, not the bug recurring. That the evaluation really
   does run differently for them is visible in the per-seed test folds in
   `e5_perfect_cells.csv`. Under the random split the fold's *class counts* are
   125 legitimate / 26,971 phishing for every seed, because stratification pins
   each class at 20% of its matched-support total (627 and 135,477); the rows
   selected still differ from seed to seed. Under the grouped split the class
   counts themselves vary per seed — 133/26,986, 108/26,943, 129/27,103,
   136/26,902, 119/27,148 — because whole registrable domains move together.

   This is a deviation from the protocol as well as a bug fix. Section 6 ties
   E5 to "the E4 matched baseline", and E4 is domain-disjoint throughout, so
   the five random-split matched cells are a new measurement outside the
   preregistered protocol. They are reported alongside the grouped ones rather
   than replacing them; the domain-disjoint column above remains the one the
   claims rest on.

10. **FIX 2: assertion (c) of
    `test_only_surface_parity_correction_reduces_inflation` widened to exempt
    the content block as well as the label-derived block.** The assertion
    required every correction to fall below 0.75 balanced accuracy under
    matched support unless it retained the label-derived features. That is too
    narrow: the 26 CONTENT features are a second route to the same inflation,
    independent of the label-derived block. `drop_label_derived` drops the
    label-derived block in full and still scores 0.994546 domain-disjoint
    (0.988800 random) on the matched sample. A `RETAINS_CONTENT` set now sits
    beside `RETAINS_LABEL_DERIVED` and (c) exempts the union of the two. No
    expected value in the test was changed.

    The controlled comparison that isolates the content route is
    `drop_content_too` (19 features, `url_only`, 0.654865) against
    `drop_label_derived` (45 features, `no_leak`, 0.994546), both
    domain-disjoint on the same matched subset: those feature sets differ by
    exactly the 26 CONTENT columns and by nothing else.

    The `host_only_normalisation` (14 features, 0.6476) vs
    `host_only_with_content` (45 features, 1.0000) pair was considered for this
    role and rejected as confounded. Both rows sit at the host-only
    normalisation, and the 45-feature one reaches 45 as 5 + 26 + 14:
    `host_only_with_content_frame` keeps `LABEL_DERIVED` and `CONTENT` beside
    the 14 rebuilt host columns. The two rows therefore differ by the
    label-derived block and the content block together, not by content alone,
    and `host_only_with_content` is itself already in `RETAINS_LABEL_DERIVED`.
    The confound is recorded in the test docstring so the pair is not read as
    an isolating contrast later.

    Scope of the "independently sufficient" claim: E5 shows the content route
    sufficient on its own (`drop_label_derived`, no label-derived feature,
    0.9945 matched). It holds no row carrying the label-derived block *without*
    content, so label-derived is exempted in (c) as the originally identified
    route rather than demonstrated sufficient on its own by this experiment.
    The nearest evidence is E2e's leave-one-artifact-in cell for
    `label_derived` (5 features, 0.995741 balanced accuracy), but that is
    measured on the full dataset, not under matched support, so it does not
    close the gap.

11. **FIX 3: the `all_combined` row is dropped, not redefined.** It carried the
    same 14 features and metrics identical to `host_only_normalisation` to
    every digit, in both the full-sample and the matched columns — an exact
    duplicate, which must not stand in a published table.

    *Chosen: drop it.* The reason is that the combination it was meant to
    report is already in the table. Section 6 defines "all of the above
    combined" as `url_only` + host-only + grouped, and since deviation #2's
    second revision `host_only_normalisation` *is* host-only applied to the
    `url_only` set (14 rebuilt columns, content and label-derived both gone).
    Once the split became a column varied for every row, the
    `host_only_normalisation` row at `split=domain_disjoint` became exactly
    `url_only` + host-only + grouped. Redefining `all_combined` as some other
    stack would have invented a configuration section 6 does not list, so
    dropping the duplicate loses no measurement: the combination is read off
    `host_only_normalisation` / `domain_disjoint` (full_acc 0.804390 ±0.015963,
    matched bal. acc. 0.647646). E5 now writes 10 rows instead of 12.

    This supersedes three earlier passages: the sentence in deviation #3
    reading "`all_combined` applies the grouped split together with the other
    two"; the clause in deviation #2 reading "`all_combined` is unchanged"; and
    the sentence in the 2026-12-04 second-revision block reading "The earlier
    80.44% attributed to `all_combined` was host-only doing the work" — that
    reading stands, but the row it names is gone, and 80.44% is now reported
    only as `host_only_normalisation` / `domain_disjoint`. All three describe a
    row that no longer exists; they are left in place unedited, as the other
    superseded text is.

### 2026-12-09 — the serving path, an `IsIP` fix, and the IP-hosting dimension

#12 changes the serving path only. #13 and #14 change experiment code:
`rebuild.py` is imported by E5 and E7, and #14 touches E2, E3 and E8.

12. **The full-feature serving path was removed; the API serves the URL-only
    model only.** Not a change to any measurement. It makes the served system
    match what the audit concluded, and it is recorded here because the
    deleted endpoint is what earlier sessions described as the deployment.

    `backend/app.py` carried a full-feature endpoint over a 50-column
    `model.pkl` trained by `backend/train.py`. It could not be served honestly:
    `URLSimilarityIndex` needs the PhiUSIIL authors' private whitelist,
    `TLDLegitimateProb` and `URLCharProb` need their training-set statistics,
    the 26 content features need the page fetched and rendered, and E8 shows
    the stored columns are not reproducible from the released `URL` column
    without the label. The endpoint was reachable and the Angular app did send
    it feature vectors, which is what made it dishonest: nothing a caller can
    obtain at serving time fills those columns.

    Removed: `POST /predict-full`, `GET /sample`, the `model.pkl` loader
    (`get_bundle`, `MODEL_PATH`, `_predict_with`, `_has_url_model`, `_coerce`),
    `backend/urlfeatures.py`, `backend/train.py` (it imported that module and
    trained that model) and `backend/Dockerfile` (unreferenced once
    `render.yaml` moved, and it copied deleted files). `backend/model.pkl` was
    already gitignored. The nine `/predict-full` tests went with the endpoint,
    and `test_url_feature_extractor_matches_the_research_definition` with the
    second extractor: it compared `backend/urlfeatures.py` against
    `rebuild.url_surface_features`, and both sides of that comparison are now
    gone or fixed (see #13). It had been failing since before this session.

    **One extractor.** `backend/predict.py` now imports
    `research/phishlens_audit/urlfeatures.py` and nothing else. There had been
    two modules named `urlfeatures` computing different features — one in
    `backend/`, one in `research/phishlens_audit/` — and the container image
    copied the second over the first. Two same-named extractors is how a
    serving path silently diverges from the model it serves, which is the
    failure mode this study is about.

    **`/health`.** `app.py` defined a `/health` that shadowed the blueprint's,
    so the deployment health check always returned 200 and could not see a
    missing model. There is now one rule, the blueprint's, which loads the
    model and returns 503 when `url_only.joblib` will not load.

    `render.yaml` now builds the repository-root `Dockerfile` with the whole
    repository as context, because the service needs `backend/` and
    `research/phishlens_audit/` and a context of `./backend` cannot reach the
    second. The image copies only `__init__.py` and `urlfeatures.py` from that
    package, so it does not pull the experiment code or xgboost.

13. **`IsIP` is now computed from the host in `rebuild.py`. The bug was in the
    E7 feature set, not the E5 one, and no reported number moves.**

    `rebuild.surface_features` took `IsIP` from whatever string it was given.
    `url_surface_features` (E7's transferable representation) passed the whole
    URL, scheme included, so `is_ip_literal` was asked whether
    `"http://1.2.3.4/login"` is an IP address: it is not, and `IsIP` came out
    **identically 0 on all 235,795 rows**, not merely on the ones with a path.
    (The brief described the old input as the URL minus its scheme; it was the
    full URL. Either way the answer is 0 whenever a path follows the host.)
    `host_only_features` (E5's representation) passed the www-stripped host, so
    its `IsIP` was already the host-based value. The fix
    gives `surface_features` an explicit `host` argument and makes
    `url_surface_features` pass it; `host_only_features` passes the host it
    already had. The definition now matches `urlfeatures.extract()`'s
    `IsDomainIP`, which is the canonical one.

    Measured on all 235,795 rows, against `urlfeatures.extract()` itself:

    | feature set | rows differing from canonical | by class |
    |---|---|---|
    | `host_only_features` (E5) | **0** | — |
    | `url_surface_features` (E7) | **608** | 608 phishing, 0 legitimate |
    | PhiUSIIL's stored `IsDomainIP` column | 30 | 30 phishing, 0 legitimate |

    PhiUSIIL contains 608 IP-hosted URLs and every one of them is phishing
    (label 0); no legitimate row is IP-hosted. The 30 stored-column
    disagreements run the other way — PhiUSIIL recorded `IsDomainIP = 1` for
    hostnames that merely *embed* an IP and resolve by DNS, e.g.
    `64.47.167.72.host.secureserver.net` and
    `38.49.145.34.bc.googleusercontent.com`. The canonical definition calls
    those not-an-IP, which is correct, so this is a further small instance of
    the stored columns not being reproducible; it is not corrected here.

    **E5 is unaffected, verified three ways.** `host_only_features(df)` built
    with the pre-fix and post-fix module compares `.equals() == True` (235,795
    × 14). The frame already carried 608 `IsIP == 1` rows, all phishing. E5 was
    re-run on its own after the fix and `e5_corrections.csv` is identical in
    every column of all 10 rows — `host_only_normalisation` / `domain_disjoint`
    stays at `full_acc` 0.804390 and `matched_bal_acc` 0.647646. **The 80.44%
    headline number does not move.** No expected value in
    `tests/test_regression.py` was changed, and all 56 research tests pass.

    **Nothing published was computed with the broken value.** E7 is the only
    consumer of `url_surface_features`, and E7 has never run: `e7_external.csv`
    holds a single `skipped — no external corpus` row and there is no E7 table
    in `paper/tables/`. The fix is therefore entirely forward-looking — it
    stops E7 from being run with an `IsIP` that is 0 for all 608 IP-hosted
    phishing URLs once an external corpus arrives. E7 was not re-run, as
    instructed; there is nothing to re-run.

14. **IP-hosting recorded as a fourth zero-overlap surface dimension (E2b, E3),
    and the stored `IsDomainIP` column shown to be wrong (E8).** A new
    measurement, outside the preregistered protocol: E3's chain as preregistered
    restricts on path/query, scheme and `www.` only. It is **not** a novelty
    claim — an IP literal in the URL is a long-standing feature in this
    literature (e.g. `having_IP_Address` in the UCI Phishing Websites set), so
    it attaches to artifact 2 and its prior-work column, and needs a citation
    check before the paper.

    Canonical host-based `IsDomainIP` — `urlfeatures.extract()`'s definition,
    already present in the descriptor frame as `is_ip` — is true for **608
    phishing rows and 0 legitimate rows**: precision 1.0 for the phishing
    class, covering 0.6023% of it. It is the same kind of fact as the three
    template dimensions, so it is now reported beside them:
    `descriptors.TEMPLATE_DIMENSIONS` names all four, E2b carries a fourth
    zero-parameter rule (`host is an IP literal -> phish`), and E3 carries a
    sixth row.

    **E3's new row is deliberately not part of the nested chain.** The five
    existing levels are strict subsets of one another, walking toward the
    legitimate template; an IP-hosted URL cannot carry a `www.` label and none
    of the 608 is https, so `6_ip_hosted` is **disjoint from levels 3, 4 and
    5** and meets level 2 in exactly 8 rows (all phishing; measured, not
    assumed). Adding it to `RESTRICTION_ORDER` would have broken the
    strict-subset invariant that E4 and E6 rely on when they walk that list as
    a monotone sequence, and would have silently changed their output without
    a re-run. It therefore lives in a separate `UNNESTED_ORDER`, and E3 gained
    a `nested` column so the two kinds of row cannot be read as one sequence:

    | level | n_total | n_legit | n_phish | retained_phish_pct | nested |
    |---|---|---|---|---|---|
    | `4_full_template` | 135,477 | 134,850 | 627 | 0.6211 | True |
    | `5_full_template_rendered` | 135,229 | 134,850 | 379 | 0.3755 | True |
    | `6_ip_hosted` | 608 | **0** | 608 | 0.6023 | False |

    E4, E5 and E6 are unchanged and were not re-run: `RESTRICTION_ORDER` is
    untouched and E5 keys off `4_full_template` by name.

    One caveat on the new row: E3's `underpowered` flag counts phishing rows
    only, so `6_ip_hosted` reads `underpowered=False` on 608 phishing and 0
    legitimate rows. Harmless here, because no metric is computed on that row —
    it is a support count, not an evaluation — but a single-class subset is not
    a thing to fit a model on, and the flag does not say so.

    **E2b, the fourth zero-parameter rule.** `e2b_rules.csv` also gained two
    columns, `precision_for_predicted_class` and
    `coverage_of_predicted_class`, because precision is the property that makes
    a dimension zero-overlap and the table previously only implied it through
    `fires_on_legit_frac`. The three existing rules keep identical values in
    every pre-existing column:

    | rule | predicts | accuracy | precision | coverage |
    |---|---|---|---|---|
    | `URLSimilarityIndex == 100 -> legit` | legit | 0.996667 | 0.994205 | 1.000000 |
    | `https + www + no path -> legit` | legit | 0.997341 | 0.995372 | 1.000000 |
    | `degenerate page -> phish` | phish | 0.669798 | 1.000000 | 0.228689 |
    | **`host is an IP literal -> phish`** | phish | 0.574474 | **1.000000** | **0.006023** |

    The new rule fires on 608 rows and is right on all 608 (`fn = 0`: no
    legitimate row is flagged). Its accuracy is low — 0.5745, barely above the
    57.19% majority-class rate — precisely because its coverage is 0.60% of the
    phishing class. That is the point of recording precision and coverage
    separately: a dimension can be perfectly non-overlapping and still say
    almost nothing about the bulk of the data, and hard rule 2 applies here as
    much as to a model.

    E2a (50 rows), E2c (26), E2d (5) and E2e (13 ablation rows) are all
    unchanged, to `0.000e+00` on every metric — the new rule and the two new
    columns are the only differences in E2.

    **E8: PhiUSIIL's stored `IsDomainIP` is wrong on 30 rows, all phishing**
    (stored 1, canonical 0; legitimate rows agree 134,850/134,850 = 100%,
    phishing 100,915/100,945 = 99.9703%). The dataset flags hostnames that
    merely *embed* an IP and resolve by DNS as IP literals, e.g.
    `64.47.167.72.host.secureserver.net` and
    `244.33.109.208.host.secureserver.net`. Unlike the truncation artifact this
    is not class-dependent preprocessing but a plain error; it has the same
    consequence, that the stored value cannot be reproduced from the released
    `URL` column by any correct rule, and it is one more reason hard rule 7
    exists. The stored column is not used anywhere in the study, so no result
    depends on it; the E2b rule and the E3 level both use the canonical
    host-based definition.



