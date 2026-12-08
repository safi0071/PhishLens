# PhishLens — Project Status

**Read this file first in every session, before touching anything.**
Then read `research/PREREGISTRATION.md` for the committed hypotheses and the
deviation log. Update the tables below when state changes; append to the
deviation log in PREREGISTRATION.md, never edit its original hypotheses.

Last updated: 2026-12-08
Owner: Muhammad Safi Ur Rehman (231987), BS Software Engineering, Air University Islamabad

---

## 1. The claim this project exists to support

> PhiUSIIL's phishing and legitimate classes barely overlap in URL surface form
> (0.62%), so corrections acting on the feature matrix or the data split cannot
> remove the confound. Only a surface-parity intervention reduces the inflation,
> and even that does not recover discriminative power. The dataset is not
> repairable from within.

This is a **measurement and meta-evaluation** study. It does not propose a new
detector. Success means honest numbers and a reproducible protocol, never a
higher score. If a change makes a score go up, that is a reason for suspicion,
not celebration.

**Novelty status: NOT confirmed, and cannot be.** Artifacts 1–3 below are
previously documented and must be cited as prior work. Artifacts 4–5, the
graded overlap measurement, the correction audit, and the non-repairability
conclusion are this project's contribution.

---

## 2. Hard rules — never violate

1. **Never fabricate, estimate or carry forward a number.** Every figure in
   every results file comes from a run that happened.
2. **Never report accuracy alone.** Accuracy moved 0.12 points while PR-AUC fell
   63 on the same data. Accuracy is what hid this defect from the field for two
   years. Full panel every time.
3. **Every split is registrable-domain-disjoint**, except the one baseline that
   deliberately reproduces the literature's random split.
4. **Five seeds minimum**, mean and standard deviation reported.
5. **Mark subsets with fewer than 200 phishing rows as underpowered** and do not
   interpret their metrics.
6. **Use `tldextract` with the Public Suffix List** for registrable domains.
   Never the last two dot-separated labels.
7. **Never use PhiUSIIL's stored feature columns for a served model.** See
   artifact 4. Recompute with `research/phishlens_audit/urlfeatures.py`.
8. **Never change an expected value in `test_regression.py` to make a test
   pass.** If a test fails, the finding changed — record it as a deviation and
   revise the claim.
9. **Run tests with `python -m pytest`**, not bare `pytest` (repo root must be
   on `sys.path`).

---

## 3. Verified measurements — the evidence base

All from `PhiUSIIL_Phishing_URL_Dataset.csv`, UCI id 967: 235,795 rows,
56 columns, 134,850 legitimate (label 1), 100,945 phishing (label 0), 0 nulls.
**Note: label 1 = legitimate, label 0 = phishing.** Phishing metrics need
`pos_label=0`. Getting this wrong inverts everything.

### The five artifacts

| # | Artifact | Measurement | Prior work? |
|---|---|---|---|
| 1 | `URLSimilarityIndex` restates the label | ==100 for 134,850/134,850 legit, 786/100,945 phish. Bare rule: 99.67% acc | **Yes — cite** |
| 2 | URL template | 100% of legit are bare `https://www.` homepages; 0.62% of phish match. Bare rule: 99.73% acc | **Yes — cite** |
| 3 | Content availability | Degenerate content vector in 23,085 phish rows, 0 legit rows | **Yes — cite** |
| 4 | Class-dependent preprocessing | `URLLength == len(URL)-1` for 100.00% of legit, 51.81% of phish | **Ours** |
| 5 | No legitimate deep links | 0 in the dataset, so deployment FPR is unmeasurable from it | **Ours** |

### The overlap collapse (E3) — the paper's central table

| Restriction | Legit | Phish | Phish retained |
|---|---|---|---|
| none | 134,850 | 100,945 | 100.00% |
| no path and no query | 134,850 | 40,514 | 40.13% |
| + https | 134,850 | 2,252 | 2.23% |
| + `www.` (full template) | 134,850 | **627** | **0.62%** |
| + page rendered | 134,850 | 379 | 0.38% |

### What survives under matched support (E4, url_only, domain-disjoint, 5 seeds)

| Metric | Full dataset | Full template |
|---|---|---|
| Accuracy | 99.78% | **99.66%** |
| Balanced accuracy | 99.74% | **65.49% ± 2.52** |
| ROC-AUC | 99.86% | **76.87%** |
| PR-AUC | 99.88% | **36.61%** |
| Phishing recall | 99.51% | **30.99%** |

Confusion matrix at matched support: **39 of 125 phishing URLs caught.**
Logistic regression catches 9.

### The correction audit (E5, 10 rows after FIX 3)

| Correction | Features | Full acc (dom-disj) | Matched bal acc |
|---|---|---|---|
| drop_label_derived | 45 | 0.9999 | 0.9945 |
| drop_content_too | 19 | 0.9976 | **0.6549** |
| host_only_normalisation | 14 | **0.8044** | **0.6476** |
| host_only_with_content *(control)* | 45 | 0.9999 | 1.0000 |
| domain_grouped_split | 50 | 1.0000 | 1.0000 |

**The controlled comparison:** `drop_content_too` (19 features, 0.6549) vs
`drop_label_derived` (45 features, 0.9945) — differ by exactly the 26 content
columns, same matched subset, same split. This isolates the content route.
Do **not** use host_only_normalisation vs host_only_with_content for this: they
differ by 31 features across both artifact families and isolate nothing.

**Two independently sufficient artifact families.** Content route: E5, above.
Label-derived route: **E2's bare rule** `URLSimilarityIndex == 100` at 99.67%.
E5 alone does not demonstrate the label-derived half — it holds no row with
label-derived and no content. Cite E2 for that.

### The served model

Trained on **recomputed** features (19 cols, `urlfeatures.extract`),
domain-disjoint, seed 0: accuracy 0.9921, balanced accuracy 0.9920,
`legit_deep_links_in_test: 0`, `fpr_on_legit_deep_links: null`.

That null is the thesis stated by the training script itself.

---

## 4. Experiment status

| ID | What | State | Output |
|---|---|---|---|
| E1 | Published baseline, random split | **done** | `e1_baseline.csv` |
| E2 | Artifact decomposition | **done** | `e2a`–`e2e` csv |
| E3 | Graded overlap collapse | **done** | `e3_support.csv` + manifests |
| E4 | Matched re-evaluation | **done** | `e4_matched.csv` |
| E5 | Correction audit, both splits | **done** (3 fixes applied) | `e5_corrections.csv`, `e5_perfect_cells.csv` |
| E6 | Metric sensitivity | **done** | `e6_metric_sensitivity.csv` + figure |
| E7 | External validation | **BLOCKED** — no corpus | `e7_external.csv` = skipped |
| E8 | Class-dependent preprocessing | **done** | `e8_preprocessing.csv` |

---

## 5. Code status

| Component | State |
|---|---|
| `phishlens_audit/` package, loader, descriptors, splits, metrics, models | done |
| `phishlens_audit/urlfeatures.py` — canonical extractor | done |
| `train_and_save.py` — model + model card | done, runs in ~32s |
| `experiments/e1`–`e8` | done |
| `tests/` — 56 passing under `python -m pytest` | done |
| `tests/test_parity.py` | passes; needs `conftest.py` repo-root insert for bare `pytest` |
| `backend/predict.py` — three response paths | in place, not yet wired into `app.py` |
| `backend/models/url_only.joblib` + model card | generated |
| `Dockerfile`, `render.yaml` | in place, untested |
| `paper/` scaffold, `build_tables.py`, `refs.bib` | done |
| Angular — API base URL in environment files | done |
| Angular — render the three response paths | **not started** |
| Backend deployed | **not started** |

---

## 6. What's left, in order

1. **`research/tests/conftest.py`** — one-line repo-root `sys.path` insert so bare
   `pytest` works. 5 min.
2. **Wire `predict.py` into `backend/app.py`** — register the blueprint, CORS for
   the Pages origin. Verify `/predict` on `https://www.paypal.com/signin`
   returns `"result": "warning"`, not a verdict. 30 min.
3. **Write the paper Results and Methods sections.** Unblocked — every number
   except E7 exists. Leave E7 as a stub. **Author writes the prose.**
4. **Angular: render `result`, `confidence`, `extraction_status`, `model_used`,
   `explanation`.** The `warning` state needs its own UI — not a red or green
   badge. 2–3h.
5. **Deploy the backend** to Render, put the live URL in `environment.prod.ts`. 1h.
6. **Figures** beyond E6: the support collapse, the metric divergence, the
   correction audit. 1–2h.
7. **CI**: add `python -m pytest research/tests` and the backend tests. The
   acceptance checks need the dataset (gitignored) — skip them in CI or commit a
   sampled fixture. 1h.
8. **Collaborator push test** — second account, trivial change, confirm Pages
   redeploys. 10 min.
9. **E7**, when the corpus arrives. Adapter exists but has never run on a real
   file; test it against a synthetic fixture first.

---

## 7. Blocked on other people

**PILU-60K dataset request — the long pole.**
Email `gvis@unileon.es`. A student **cannot** request it; the supervisor must,
from an institutional address. Must include: institution name, project
description, objective of the specific research.

PILU-60K is the right corpus: 60,000 URLs in three balanced classes of 20,000 —
legitimate index URLs, legitimate login URLs, phishing URLs. The index/login
split is what lets E7 report FPR separately for homepages and deep links.
PhiUSIIL has only the first kind.

Status: **not yet sent as of 2026-12-08.** Expect one to two weeks to return.

---

## 8. Open issues

- `host_only_with_content` and `domain_grouped_split` saturate at exactly 1.0000
  with sd 0.0 under both split policies. Verified genuine (per-seed folds differ
  in `e5_perfect_cells.csv`), but the paper must explain why rather than just
  report it, or a reviewer will assume leakage.
- The five random-split matched cells added in FIX 1 are a new measurement
  outside the preregistered protocol, which tied E5's matched baseline to E4
  (domain-disjoint throughout). Noted in the deviation log; keep the
  domain-disjoint cells as the primary result.
- `legacy_phiusiil` reproduces stored columns at 93–100% given the label; the
  residual is long URLs where the released `URL` column is itself truncated
  relative to what was measured. Worth one sentence in the paper, not a section.

---

## 9. Citations that must appear

Prior work that found artifacts 1–3, and the paper that named the sampling flaw
before PhiUSIIL existed. Omitting these is the fastest route to rejection.

- Sánchez-Paniagua, Fidalgo, Alegre, Al-Nabki, González-Castro, *Phishing URL
  Detection: A Real-Case Scenario Through Login URLs*, IEEE Access 10 (2022)
  42949–42960. Named the homepage-only sampling flaw in 2022 and built PILU to
  fix it. **The framing anchor.**
- Prasad & Chandra, *PhiUSIIL*, Computers & Security 136 (2024) 103545. The
  dataset under audit.
- Arp et al., *Dos and Don'ts of Machine Learning in Computer Security*, USENIX
  Security 2022. Sampling bias and spurious correlations as named pitfalls.
- Kapoor & Narayanan, *Leakage and the Reproducibility Crisis in ML-based
  Science*, Patterns 2023. The genre template.
- Pendlebury et al., *TESSERACT*, USENIX Security 2019. Experimental bias as the
  object of study.
- D'Amour et al., *Overlap in Observational Studies with High-Dimensional
  Covariates*, J. Econometrics 2021. The common-support framing.
- Northcutt, Athalye, Mueller, *Pervasive Label Errors in Test Sets*, NeurIPS
  D&B 2021. Corrected-benchmark precedent.
- Public repositories documenting artifacts 1–3 (leakage audits, host-only
  normalisation, domain-grouped CV). Cite them; do not present their findings
  as new.

---

## 10. Session log

Append one line per working session. Newest last.

- 2026-12-03 — Literature sweep; four earlier ideas confirmed dead; overlap angle identified.
- 2026-12-04 — Audit built and run, E1–E7. E5 hypothesis falsified once (host-only works). Artifact 4 discovered. Canonical extractor, training script, parity tests, three-path backend written.
- 2026-12-08 — E5 three fixes: split-policy bug, assertion (c) widened to two artifact families, duplicate row dropped. E8 and training run in repo. 56 tests pass. Controlled-comparison pair corrected.
- 2026-12-08 (late) — Serving code placed, conftest fixed, 56 tests green under bare pytest.
