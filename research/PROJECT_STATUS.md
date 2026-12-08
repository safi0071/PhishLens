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

Artifact 2 has a fourth surface dimension beside path/query, scheme and `www.`:
host-based `IsDomainIP` is true for **608 phishing rows and 0 legitimate rows**
(precision 1.0, covering 0.6023% of the phishing class). Added to E2b and E3 on
2026-12-09 (deviation #14). **Not a novelty claim** — an IP literal in the URL
is one of the oldest features in this literature (e.g. `having_IP_Address` in
the UCI Phishing Websites set), so it belongs to artifact 2's prior-work column
and must be cited, not claimed. Needs a citation check before the paper.

### The overlap collapse (E3) — the paper's central table

| Restriction | Legit | Phish | Phish retained |
|---|---|---|---|
| none | 134,850 | 100,945 | 100.00% |
| no path and no query | 134,850 | 40,514 | 40.13% |
| + https | 134,850 | 2,252 | 2.23% |
| + `www.` (full template) | 134,850 | **627** | **0.62%** |
| + page rendered | 134,850 | 379 | 0.38% |

Reported beside that chain, not inside it (`nested=False` in `e3_support.csv`),
because an IP-hosted URL cannot carry a `www.` label — it is the complement of
a template step, not another step along it:

| Dimension | Legit | Phish | Phish covered |
|---|---|---|---|
| IP-hosted host | **0** | 608 | 0.6023% |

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
| `phishlens_audit/urlfeatures.py` — canonical extractor | done; **the only extractor in the repository** |
| `rebuild.py` — `IsIP` from the host | fixed 2026-12-09 (deviation #13); E5 unaffected, E7 had never run |
| `train_and_save.py` — model + model card | done, runs in ~32s |
| `experiments/e1`–`e8` | done; E2, E3 and E8 re-run 2026-12-09 for the IP-hosting dimension (deviation #14) |
| `tests/` — 56 passing under `pytest research/tests` | done |
| `tests/conftest.py` | present; bare `pytest research/tests` works |
| `backend/predict.py` — URL-only service (verdict / warning / degraded) | **wired into `app.py` as a blueprint** |
| `backend/app.py` | thin: CORS + `/` + the blueprint. Full-feature path deleted 2026-12-09 (deviation #12) |
| `backend/tests/` — 15 passing under `pytest backend/tests` | done; `conftest.py` added |
| `backend/models/url_only.joblib` + model card | generated, **committed to git** so the image carries it |
| `Dockerfile`, `render.yaml` | **built and tested**: image serves `/health`, `/model-card`, `/predict`; `/health` is 503 when the model will not load |
| `backend/urlfeatures.py`, `backend/train.py`, `backend/Dockerfile` | **deleted** 2026-12-09 |
| `backend/model.pkl` (50 MB) | nothing loads it; gitignored, local copy left on disk |
| `paper/` scaffold, `build_tables.py`, `refs.bib` | done |
| Angular — API base URL in environment files | done |
| Angular — render the three response paths | **not started**; the app does not match the API (posts a feature vector, calls `/sample`) and did not match the intended contract before this session either |
| Backend deployed | **not started**; `ALLOWED_ORIGIN` must be set on Render or Pages is blocked |

---

## 6. What's left, in order

1. **Write the paper Results and Methods sections.** Unblocked — every number
   except E7 exists. Leave E7 as a stub. **Author writes the prose.** This is
   the deliverable with a deadline; it stays first.
2. **Angular: move the app onto the URL-only contract.** `app.ts` posts
   `{"features": ...}` to `/predict` and reads `res.prediction`, and calls
   `/sample`. The API takes `{"url": ...}` and returns `result` /
   `confidence` / `safe_to_block` / `explanation`, and `/sample` is gone. The
   `warning` state needs its own UI — not a red or green badge. Note this was
   already broken against the intended contract before the endpoint was
   deleted, so nothing regressed when it went. 2–3h.
3. **Deploy the backend** to Render (blueprint now points at the root
   `Dockerfile`, context `.`), set `ALLOWED_ORIGIN=https://safi0071.github.io`,
   then put the live URL in `environment.prod.ts`. 1h.
4. **Figures** beyond E6: the support collapse, the metric divergence, the
   correction audit. 1–2h.
5. **CI**: add `pytest research/tests` and `pytest backend/tests`. CI is
   frontend-only today. The acceptance checks need the dataset (gitignored) —
   skip them in CI or commit a sampled fixture. 1h.
6. **Collaborator push test** — second account, trivial change, confirm Pages
   redeploys. 10 min.
7. **E7**, when the corpus arrives. Adapter exists but has never run on a real
   file; test it against a synthetic fixture first. Its `IsIP` was fixed on
   2026-12-09 before it ever ran (deviation #13).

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
- **`IsIP` was computed on the whole URL string in
  `rebuild.url_surface_features` until 2026-12-09**, making it 0 for all 608
  IP-hosted PhiUSIIL URLs (every one phishing). Closed, with no effect on any
  reported number: E5's `host_only_features` always used the host, and E7 — the
  only consumer of `url_surface_features` — has never run. Full accounting in
  `PREREGISTRATION.md` deviation #13.
- PhiUSIIL's stored `IsDomainIP` column marks 30 phishing rows as IP-hosted
  that are not: hostnames embedding an IP but resolving by DNS, e.g.
  `64.47.167.72.host.secureserver.net`. Now **measured in E8** as a check row
  (legit 100.0000%, phish 99.9703%) and recorded in deviation #14. Not
  corrected in the data, since the study never uses the stored column — E2b and
  E3 both use the canonical host-based definition. Worth a clause beside the
  `legacy_phiusiil` sentence, not a section.
- **The Angular app does not match the API.** It posts a feature vector and
  calls `/sample`; the full-feature endpoint and `/sample` were deleted on
  2026-12-09 (deviation #12). It was already broken against the URL-only
  contract before that, so the deletion regressed nothing. Nothing in the
  research depends on it; the demo needs the contract rewrite in section 6.
- The deployment allows exactly one browser origin, from `ALLOWED_ORIGIN`,
  defaulting to `http://localhost:4200`. Render's blueprint declares the
  variable with `sync: false`, so it must be set in the dashboard or the Pages
  frontend is blocked. Deliberate: the default fails closed rather than `"*"`.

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
- 2026-12-09 — Full paper draft assembled (8pp). PILU-60K request sent via supervisor.
