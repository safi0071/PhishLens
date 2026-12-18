# Non-repairable by construction: a common-support audit of the PhiUSIIL phishing URL dataset

Author: Muhammad Safi Ur Rehman (231987), BS Software Engineering,
Air University Islamabad.

---

## Abstract

*Placeholder.* One paragraph, to be written only once every number in
`research/results/` is final. Must state: the measured overlap in URL surface
form between the two classes; that the feature-level and split-level
corrections proposed in the literature each still report >99% accuracy on the
uncorrected sample; and that no correction recovers a valid estimate because
the matched-support subset is too small to support one. No claim in the
abstract may exceed what a committed CSV shows.

---

## 1. Introduction

- Phishing URL detection reports near-perfect accuracy on public benchmarks
  while deployed detectors do not behave that way.
- PhiUSIIL (235,795 rows, 56 columns, UCI id 967) is a recent and widely used
  example. Published results on it approach 100%.
- Prior work treats this as a *leakage* problem, fixable by dropping offending
  features or changing the split. This paper measures whether that is true.
- Contribution: a measurement, not a detector. The classes are shown to share
  almost no common support in URL surface form; therefore the published
  corrections are not merely insufficient, they are inapplicable — there is no
  matched sample left to correct on.
- Contributions, stated precisely:
  1. A verified inventory of independently sufficient artifacts (E1, E2).
  2. A graded common-support measurement with retained sample sizes (E3).
  3. A matched-support evaluation showing discriminative power collapse (E4, E6).
  4. A sufficiency audit of every published correction (E5).
  5. An external-corpus check of transfer, with FPR reported separately for
     legitimate homepages and legitimate deep links (E7).

## 2. Related Work

### 2.1 Dataset critiques

- TODO Sánchez-Paniagua, M., Fidalgo, E., Alegre, E., Alaiz-Rodríguez, R.
  *Phishing URL Detection: A Real-Case Scenario Through Login URLs.*
  IEEE Access 10 (2022) 42949–42960. — named this exact sampling flaw
  (legitimate homepages vs. phishing deep links) and built PILU-90K to fix it.
  This paper's E7 uses PILU-90K as the external corpus for exactly that reason.
- TODO Prasad, A., Chandra, S. *PhiUSIIL: A diverse security profile empowered
  phishing URL detection framework.* Computers & Security 136 (2024) 103545. —
  the dataset under audit.
- TODO Northcutt, C. G., Athalye, A., Mueller, J. *Pervasive Label Errors in
  Test Sets Destabilize Machine Learning Benchmarks.* NeurIPS Datasets and
  Benchmarks 2021. — precedent for auditing and correcting a standing benchmark.

### 2.2 Evaluation methodology

- TODO Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F.,
  Wressnegger, C., Cavallaro, L., Rieck, K. *Dos and Don'ts of Machine Learning
  in Computer Security.* USENIX Security 2022. — sampling bias and spurious
  correlations as named pitfalls; this work is an instance of both.
- TODO Pendlebury, F., Pierazzi, F., Jordaney, R., Kinder, J., Cavallaro, L.
  *TESSERACT: Eliminating Experimental Bias in Malware Classification across
  Space and Time.* USENIX Security 2019. — experimental bias as the object of
  study; source of the grouped/temporal split correction audited in E5.
- TODO Kapoor, S., Narayanan, A. *Leakage and the Reproducibility Crisis in
  Machine-Learning-Based Science.* Patterns 4(9) 2023. — the genre template for
  this paper, and the taxonomy of leakage the E5 corrections come from.
- TODO D'Amour, A., Ding, P., Feller, A., Lei, L., Sekhon, J. *Overlap in
  Observational Studies with High-Dimensional Covariates.* Journal of
  Econometrics 221(2) 2021. — the common-support framing that E3 operationalises;
  the reason insufficient overlap is a property of the design, not of the model.

### 2.3 Positioning

State plainly what is and is not new here. The individual artifacts have been
noted before in public repositories, notebooks and preprints. What this paper
adds is the *overlap measurement*, the *sufficiency audit of published
corrections* against a matched baseline, and the *non-repairability*
conclusion that follows from the retained sample sizes.

## 3. Dataset and Verified Artifacts

- Provenance, shape and integrity: `(235795, 56)`, 134,850 legitimate /
  100,945 phishing, zero nulls, 425 exact duplicate URLs, zero duplicate
  feature rows carrying conflicting labels. Read-only throughout.
- Registrable domains via `tldextract` and the Public Suffix List; why the
  two-label shortcut breaks grouped splits (`co.uk`, `com.au`).
- Feature sets: `all` (50), `no_leak` (45), `url_only` (19).
- Table: E1 baseline — all features, random split, four models.
- Table: E2a single-feature direction-adjusted ROC-AUC, ranked.
- Table: E2b the zero-parameter rules and their accuracies.
- Table: E2c content-feature means and percent-zero by class.
- Table: E2d degenerate-page counts by class, with the `LineOfCode` threshold
  sweep so no hand-picked cutoff carries the argument.
- Table: E2e leave-one-artifact-in and leave-one-artifact-out ladders —
  the demonstration that the artifacts are *independently* sufficient, so
  removing any one of them changes nothing.

## 4. Common-Support Analysis

- Define the restriction sequence: none → no path/query → + https → + `www.`
  (full template) → + page actually rendered.
- Table E3: retained rows per class at each level, retained fraction, number of
  distinct registrable domains, and the underpowered flag (<200 phishing rows).
- The central number: the fraction of phishing rows sharing the legitimate
  class's full surface template.
- Table E4: every model × {`url_only`, `no_leak`} × every level,
  domain-disjoint, five seeds, mean ± sd.
- Interpretation in common-support terms: a treatment-effect estimate requires
  overlap; here overlap is near-absent, so the estimand is not identified from
  this sample at all. Row-index manifests in `research/manifests/` make every
  subset re-derivable.

## 5. Audit of Published Corrections

- Table E5: each correction, its citation, its accuracy on the uncorrected
  sample, and its balanced accuracy under matched support.
- The contrast is the result: every correction still looks excellent where it
  is normally reported, and none of them restores a usable matched sample.
- Why this is a design defect and not a modelling defect: the corrections act
  on features and on splits, and the defect is in the sampling frame.

## 6. External Validation

- Table E7: a PhiUSIIL-trained URL-only model tested on an independent corpus.
- FPR reported separately for legitimate homepages and legitimate deep links.
  The gap between those two numbers is the operationally important figure for
  the PhishLens deployment.
- Note the representation caveat: PhiUSIIL's own 19 URL features come from the
  authors' extractor, which is not distributed, so the cross-corpus test
  recomputes one transferable surface representation on both sides.
- If no corpus was present, say so and report the experiment as skipped. Do not
  substitute an estimate.

## 7. Threats to Validity

- **Novelty of the artifacts.** The individual artifacts (the near-perfect
  `URLSimilarityIndex` separation, the `https`/`www`/bare-homepage template,
  the unrendered phishing pages) were previously documented in public
  repositories and preprints. This work does not claim to have discovered
  them. Its contribution is the overlap measurement, the sufficiency audit of
  published corrections, and the non-repairability conclusion.
- **Descriptor construction.** Descriptors are recomputed from the raw URL
  string, so they cannot inherit the dataset's own derived features. The one
  exception, `degenerate`, is by definition a statement about the crawled page
  and is reported across a threshold sweep rather than at a single cutoff.
- **Underpowered cells.** Subsets below 200 phishing rows are flagged and not
  interpreted. The absence of a usable matched subset is itself the finding,
  not a gap in the analysis.
- **Free-hosting list.** Hand-maintained and non-exhaustive; it is a module
  constant so that it is auditable, and no headline claim depends on it.
- **Single dataset.** The conclusion is about PhiUSIIL, not about phishing
  detection in general. E7 bounds transfer but does not generalise the audit.
- **Model family.** Four standard classifiers; a stronger model cannot create
  overlap that the sample does not contain, so the conclusion is not expected
  to be sensitive to this choice.

## 8. Conclusion

- Restate the measured numbers, not an interpretation of them.
- The dataset is not repairable from within: corrections operate on features
  and splits, the defect is in the sampling frame, and the matched subset that
  a correction would have to be validated on does not exist at usable size.
- What a replacement sampling frame would have to satisfy, stated as a
  requirement on the frame rather than as a modelling recommendation.

## 9. Reproducibility Statement

- Pre-registration committed before any experiment code was written:
  `research/PREREGISTRATION.md`; deviations recorded in its Deviations section.
- `python3 research/run_all.py` reproduces every CSV in `research/results/`
  and the figure in `research/figures/`.
- `pytest research/tests -q` runs the section 9 acceptance checks.
- Five seeds `[0,1,2,3,4]` per configuration; mean and standard deviation
  reported for every metric.
- Pinned environment in `research/requirements.txt`.
- Row-index manifests for every subset in `research/manifests/`.
- The dataset file is never modified and is not redistributed here; it is the
  UCI release id 967.
