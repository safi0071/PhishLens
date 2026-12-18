# PhishLens Research Build Spec

**For: Claude Code (VS Code terminal). Read this whole file, then build and run everything it specifies.**

Author: Muhammad Safi Ur Rehman (231987), BS Software Engineering, Air University Islamabad.
Platform: Pop!_OS (Linux). Python 3.10+.

---

## 0. What you are building, in one sentence

A reproducible audit proving that **PhiUSIIL's phishing and legitimate classes barely overlap in URL surface form (0.62%), so the feature-level and split-level corrections proposed in the literature cannot remove the confound, and the dataset is not repairable from within.**

This is a *measurement* study, not a new detector. Your job is to produce honest numbers and tables, not to maximise accuracy.

---

## 1. Hard rules — do not violate these

1. **Never fabricate, estimate, or carry forward a number.** Every figure in every output file must come from a run that happened. If something fails, write the error into the results file and move on.
2. **Never report accuracy alone.** Every evaluation emits the full panel: accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, PR-AUC, phishing precision, phishing recall, confusion matrix. The entire point of this study is that accuracy hides the defect.
3. **Every split is registrable-domain-disjoint** (`GroupShuffleSplit` / `GroupKFold` on the registrable domain), except the single baseline configuration that explicitly reproduces the literature's random split.
4. **Five seeds minimum** per configuration: `[0, 1, 2, 3, 4]`. Report mean and standard deviation.
5. **Mark underpowered cells.** If a subset has fewer than 200 phishing rows, set `underpowered=True` and do not interpret its metrics. The absence of a usable subset is the finding.
6. **Use `tldextract` with the Public Suffix List** for registrable domains. Never take the last two dot-separated labels — that produces `co.uk` and `com.au` as domains and silently breaks the grouped splits.
7. **Write results as CSV files, committed to the repo.** No numbers that exist only in stdout.
8. **Do not modify the dataset file.** Read-only. Never write back to it.

---

## 2. Environment setup

Run these exactly:

```bash
cd ~/Documents/devops/devops/PhishLens
sudo apt update && sudo apt install -y python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install pandas numpy scikit-learn xgboost tldextract matplotlib pytest
pip freeze > research/requirements.txt
```

Verify the dataset is present and has the expected shape before building anything:

```bash
python3 -c "
import pandas as pd
df = pd.read_csv('data/PhiUSIIL_Phishing_URL_Dataset.csv', encoding='utf-8-sig', low_memory=False)
print(df.shape)                      # must be (235795, 56)
print(df.label.value_counts().to_dict())   # must be {1: 134850, 0: 100945}
print('nulls:', int(df.isna().sum().sum()))  # must be 0
"
```

If the dataset path differs, find it and use the real path — do not guess. If the shape does not match the values above, **stop and report it**; the rest of the spec assumes the UCI release (id 967).

---

## 3. Repository layout to create

```
PhishLens/
  data/                                  # already gitignored, dataset lives here
  research/
    PREREGISTRATION.md                   # write this FIRST, content in section 4
    requirements.txt
    Makefile
    run_all.py
    phishlens_audit/
      __init__.py
      config.py                          # paths, seeds, feature groups
      loader.py                          # load dataset + registrable domains
      descriptors.py                     # template + availability descriptors
      splits.py                          # grouped / random split helpers
      metrics.py                         # the full metric panel
      models.py                          # the four model factories
      evaluate.py                        # the single evaluation entry point
      experiments/
        __init__.py
        e1_baseline.py
        e2_decomposition.py
        e3_support.py
        e4_matched.py
        e5_corrections.py
        e6_metric_sensitivity.py
        e7_external.py
      external/
        __init__.py
        loaders.py                       # external corpus adapters
    data/external/                       # user drops external corpus here (gitignored)
    results/                             # one CSV per experiment (committed)
    manifests/                           # row-index CSVs per subset (committed)
    figures/                             # PNGs (committed)
    tests/
      test_descriptors.py
      test_splits.py
      test_regression.py                 # acceptance checks, section 9
    paper/
      outline.md
```

Add to the existing root `.gitignore`:

```
data/*.csv
research/data/external/*
.venv/
__pycache__/
*.pyc
```

---

## 4. `research/PREREGISTRATION.md` — write this file FIRST, before any experiment code

Commit it before running anything. Content:

```markdown
# Pre-registration — PhiUSIIL overlap audit
Date: <today's date>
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
```

---

## 5. Module specifications

### `config.py`

```python
DATASET_PATH   = "data/PhiUSIIL_Phishing_URL_Dataset.csv"
SEEDS          = [0, 1, 2, 3, 4]
TEST_SIZE      = 0.2
MIN_MINORITY   = 200          # below this, a subset is underpowered

# Verified against the UCI release (id 967). Do not alter without checking.
LABEL_DERIVED = ["URLSimilarityIndex", "TLDLegitimateProb", "URLCharProb",
                 "URLTitleMatchScore", "DomainTitleMatchScore"]

CONTENT = ["LineOfCode", "LargestLineLength", "HasTitle", "HasFavicon", "Robots",
           "IsResponsive", "NoOfURLRedirect", "NoOfSelfRedirect", "HasDescription",
           "NoOfPopup", "NoOfiFrame", "HasExternalFormSubmit", "HasSocialNet",
           "HasSubmitButton", "HasHiddenFields", "HasPasswordField", "Bank", "Pay",
           "Crypto", "HasCopyrightInfo", "NoOfImage", "NoOfCSS", "NoOfJS",
           "NoOfSelfRef", "NoOfEmptyRef", "NoOfExternalRef"]

NON_FEATURE = ("FILENAME", "URL", "Domain", "TLD", "Title", "label", "reg")
```

Feature sets, resolved at runtime from the dataframe:
- `all` — every numeric column not in `NON_FEATURE` (expect 50)
- `no_leak` — `all` minus `LABEL_DERIVED` (expect 45)
- `url_only` — `all` minus `LABEL_DERIVED` minus `CONTENT` (expect 19)

Assert those three counts on load. If they differ, stop and report.

### `loader.py`

`load(path) -> DataFrame`. Reads with `encoding="utf-8-sig"` (the file has a BOM) and `low_memory=False`. Adds a `reg` column holding the registrable domain via `tldextract`, using `top_domain_under_public_suffix`. Try the live Public Suffix List first; on any network exception fall back to `tldextract.TLDExtract(suffix_list_urls=())` and print a one-line note to stderr. Never crash on a missing network.

### `descriptors.py`

`descriptors(df) -> DataFrame` with boolean columns, all recomputed from the raw `URL` string so nothing depends on the dataset's own derived features:

| Column | Definition |
|---|---|
| `https` | URL starts with `https://` |
| `www` | host (URL with scheme stripped) starts `www.` |
| `has_path` | a `/` appears after the scheme |
| `has_query` | a `?` appears after the scheme |
| `bare_home` | `not has_path and not has_query` |
| `is_ip` | host is an IPv4/IPv6 literal |
| `path_depth` | count of `/` after the host |
| `free_host` | registrable domain in a free-hosting suffix list |
| `degenerate` | `LineOfCode <= 5` and `NoOfImage == 0` and `NoOfJS == 0` and `NoOfCSS == 0` and `NoOfExternalRef == 0` and `NoOfSelfRef == 0` |

For `free_host`, use at minimum: `web.app`, `firebaseapp.com`, `repl.co`, `weeblysite.com`, `ipfs.io`, `000webhostapp.com`, `glitch.me`, `netlify.app`, `vercel.app`, `github.io`, `pages.dev`, `r2.dev`, `blogspot.com`, `wixsite.com`. Keep it in a module-level constant so it is auditable.

For `degenerate`, also emit a threshold-sensitivity table at `LineOfCode <= {0, 2, 5, 10, 20}` so no single hand-picked cutoff carries the argument.

### `splits.py`

`make_split(X, y, groups, seed, grouped=True)` returning `(train_idx, test_idx)`. Grouped uses `GroupShuffleSplit`. Random uses `train_test_split` stratified on `y`. Raise if the test fold contains only one class.

### `metrics.py`

`panel(y_true, y_pred, y_score) -> dict` with: `acc`, `bal_acc`, `precision`, `recall`, `f1`, `roc_auc`, `pr_auc`, `phish_precision`, `phish_recall`, `tn`, `fp`, `fn`, `tp`. Note that **label 1 = legitimate and label 0 = phishing** in this dataset, so phishing metrics use `pos_label=0`. Get this wrong and every number inverts.

### `models.py`

Four factories taking a seed:
- `DecisionTree` — `DecisionTreeClassifier(random_state=seed)`
- `RandomForest` — `RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=seed)`
- `XGBoost` — `XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, n_jobs=-1, random_state=seed, eval_metric="logloss")`
- `LogReg` — `make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=seed))`

### `evaluate.py`

One entry point used by every experiment:

```python
def evaluate(df, cols, mask=None, grouped=True, model="XGBoost",
             seeds=SEEDS, min_minority=MIN_MINORITY) -> dict
```

Returns `n`, `n_phish`, `underpowered`, then every metric in the panel as `<metric>` (mean) and `<metric>_sd` (standard deviation across seeds). If `n_phish < min_minority`, return early with `underpowered=True` and no metrics.

---

## 6. Experiment specifications

Each experiment is a module with a `run(df, d, outdir)` function, writes exactly one CSV to `research/results/`, and prints its table to stdout.

| ID | File | What it does | Output |
|---|---|---|---|
| E1 | `e1_baseline.py` | All 50 features, **random** 80/20 split, all four models. Reproduces the published setup this study interrogates. | `e1_baseline.csv` |
| E2 | `e2_decomposition.py` | (a) Single-feature ROC-AUC for all 50 numeric features, direction-adjusted, ranked. (b) The three zero-parameter rules. (c) Content-feature means and percent-zero by class. (d) Degenerate-signature counts by class plus the threshold sweep. (e) Leave-one-artifact-in and leave-one-artifact-out ladders. | `e2a_single_feature_auc.csv`, `e2b_rules.csv`, `e2c_content.csv`, `e2d_degenerate.csv`, `e2e_ablation.csv` |
| E3 | `e3_support.py` | Graded common-support table: retained rows per class at each restriction level. Also writes a row-index manifest per subset to `research/manifests/`. | `e3_support.csv` |
| E4 | `e4_matched.py` | Every model × `url_only` and `no_leak` × every restriction level, domain-disjoint, five seeds. | `e4_matched.csv` |
| E5 | `e5_corrections.py` | Implement each published correction and evaluate all against the E4 matched baseline. See the list below. | `e5_corrections.csv` |
| E6 | `e6_metric_sensitivity.py` | Plot accuracy, balanced accuracy, ROC-AUC, PR-AUC and phishing recall across the restriction sequence. | `e6_metric_sensitivity.csv` + `figures/e6_metric_collapse.png` |
| E7 | `e7_external.py` | Train URL-only on PhiUSIIL, test on the external corpus. Report FPR separately for legitimate homepages and legitimate deep links. | `e7_external.csv` |

### Restriction sequence used by E3, E4 and E6

```
1. none (full dataset)
2. no path and no query
3. + https
4. + www.                      <- "full template"
5. + page actually rendered    <- full template and not degenerate
```

### Corrections to implement in E5 — each cites a real proposal

| Correction | Implementation |
|---|---|
| Drop label-derived features | feature set `no_leak` |
| Drop content features too | feature set `url_only` |
| Host-only normalisation | rebuild features from the host with every `www.` label removed, so both classes share one surface form |
| Domain-grouped split | `grouped=True` on the full feature set |
| All of the above combined | `url_only` + host-only + grouped |

For every row, report whether it exceeds 99% accuracy while its balanced accuracy under matched support is near chance. That contrast is the E5 result.

### E7 external corpus — must degrade gracefully

Check `research/data/external/` for a CSV with a URL column and a binary label column. Accept flexible column names (`url`/`URL`, `label`/`Label`/`class`/`result`) and normalise. **If no file is present, write `e7_external.csv` containing a single row stating `status=skipped, reason=no external corpus in research/data/external/` and continue.** Do not invent external results, and do not fail the whole run.

Write `research/data/external/README.md` telling the user to drop one of these in:
1. **PILU-90K** (Sánchez-Paniagua et al., IEEE Access 2022) — preferred, because it contains legitimate login and deep-link URLs, which is exactly the region PhiUSIIL omits.
2. Any public multi-class URL corpus containing legitimate deep links, as a robustness check.

Where the external corpus distinguishes legitimate homepages from legitimate login/deep-link pages, report FPR separately for each — that split is the most useful number in the whole study for the PhishLens deployment.

---

## 7. `run_all.py` and `Makefile`

`run_all.py` loads the dataset once, computes descriptors once, then runs E1 through E7 in order, printing a header per experiment and continuing past any single experiment's failure (log the traceback into that experiment's CSV). Exit code 0 if at least E1–E6 completed.

```makefile
.PHONY: setup run test clean
setup:
	pip install -r research/requirements.txt
run:
	python3 research/run_all.py
test:
	pytest research/tests -q
clean:
	rm -rf research/results/* research/figures/* research/manifests/*
```

Run the whole study with:

```bash
source .venv/bin/activate
make -C . run
```

---

## 8. Tests to write

- `test_descriptors.py` — hand-built URLs exercising each descriptor: `https://www.example.com` → `bare_home and https and www`; `http://1.2.3.4/login?x=1` → `is_ip and has_path and has_query and not https`; `https://foo.web.app/a/b` → `free_host and path_depth == 2`.
- `test_splits.py` — assert no registrable domain appears in both train and test under a grouped split.
- `test_regression.py` — the acceptance checks in section 9.

---

## 9. Acceptance checks — the build is not done until these pass

These were measured directly on the UCI release. Assert them in `test_regression.py`. If any fails, something is wrong with the loader or descriptors — **stop and report rather than adjusting the expected value.**

| Check | Expected |
|---|---|
| Dataset shape | `(235795, 56)` |
| Label counts | legitimate 134850, phishing 100945 |
| Null count | 0 |
| Feature set sizes | `all`=50, `no_leak`=45, `url_only`=19 |
| Legitimate rows with `URLSimilarityIndex == 100` | 134850 (100.00%) |
| Phishing rows with `URLSimilarityIndex == 100` | 786 (0.78%) |
| Legitimate rows that are `bare_home and https and www` | 134850 (100.00%) |
| Phishing rows that are `bare_home and https and www` | 627 (0.62%) |
| Phishing rows with `bare_home` | 40514 (40.13%) |
| Phishing rows with `bare_home and https` | 2252 (2.23%) |
| Degenerate rows, legitimate | 0 |
| Degenerate rows, phishing | 23085 (22.87%) |
| Exact duplicate URLs | 425 |
| Duplicate feature rows with conflicting labels | 0 |
| Rule `URLSimilarityIndex == 100 -> legit`, accuracy | 99.67% |
| Rule `https + www + no path -> legit`, accuracy | 99.73% |

Directional checks, tolerant of model and seed variation:

| Check | Expected |
|---|---|
| E1 all-features random split, accuracy | ≥ 99.9% |
| `url_only` full dataset, domain-disjoint, balanced accuracy | ≥ 99% |
| `url_only` full template subset, balanced accuracy | ≤ 70% |
| `url_only` full template subset, ROC-AUC | ≤ 80% |
| Accuracy change from full dataset to full template subset | ≤ 1 percentage point |
| Every E5 correction, accuracy on the full dataset | ≥ 99% |

That last pair is the paper's central claim: accuracy barely moves while discriminative power collapses, and every published correction still looks excellent on the uncorrected sample.

---

## 10. `paper/outline.md` — scaffold it with these sections

Title, abstract placeholder, then: Introduction; Related Work (split into *dataset critiques* and *evaluation methodology*); Dataset and Verified Artifacts; Common-Support Analysis; Audit of Published Corrections; External Validation; Threats to Validity; Conclusion; Reproducibility Statement.

Under Related Work, pre-seed these citations as TODO entries so they are not forgotten:
- Sánchez-Paniagua et al., *Phishing URL Detection: A Real-Case Scenario Through Login URLs*, IEEE Access 10 (2022) 42949–42960 — named this exact sampling flaw and built PILU-90K to fix it.
- Prasad & Chandra, *PhiUSIIL*, Computers & Security 136 (2024) 103545 — the dataset under audit.
- Arp et al., *Dos and Don'ts of Machine Learning in Computer Security*, USENIX Security 2022 — sampling bias and spurious correlations as named pitfalls.
- Kapoor & Narayanan, *Leakage and the Reproducibility Crisis in ML-based Science*, Patterns 2023 — the genre template.
- Pendlebury et al., *TESSERACT*, USENIX Security 2019 — experimental bias as the object of study.
- D'Amour et al., *Overlap in Observational Studies with High-Dimensional Covariates*, Journal of Econometrics 2021 — the common-support framing.
- Northcutt et al., *Pervasive Label Errors in Test Sets*, NeurIPS D&B 2021 — corrected-benchmark precedent.

Add a Threats to Validity section stub that states plainly: the individual artifacts were previously documented in public repositories and preprints, this work's contribution is the overlap measurement, the sufficiency audit of published corrections, and the non-repairability conclusion.

---

## 11. What to report back when you are done

1. Whether every acceptance check in section 9 passed, listing any that did not with the value you actually measured.
2. The E3 common-support table.
3. The E4 row for `url_only` at the full-template restriction, with its standard deviation.
4. Whether E7 ran or was skipped for want of an external corpus.
5. Any deviation you made from this spec, and why.

Do not summarise the findings as a success or a discovery. Report the numbers.
