# Dataset

## Source

**PhiUSIIL Phishing URL Dataset** — Prasad, A. & Chandra, S. (2024).
UCI Machine Learning Repository, dataset 967. DOI `10.1016/j.cose.2023.103545`.
Licence: CC BY 4.0.

Introductory paper: Prasad, A. & Chandra, S., *PhiUSIIL: A diverse security
profile empowered phishing URL detection framework based on similarity index
and incremental learning*, Computers & Security **136**:103545, 2024.

## Contents

| File | Rows | Purpose |
|---|---|---|
| `PhiUSIIL_Phishing_URL_Dataset.csv` | 235,795 | Full release (~54 MB) |
| `phiusiil_sample_5k.csv` | 5,000 | Stratified sample for CI and quick runs |
| `data_dictionary.csv` | 56 | Per-column type, nulls, range, example |
| `make_sample.py` | — | Regenerates both derived files |

## Shape

235,795 rows, 56 columns (54 features plus `FILENAME` and `label`).
134,850 legitimate, 100,945 phishing. No missing values.

**`label` 1 = legitimate, 0 = phishing.** This is inverted relative to most
phishing datasets. Every phishing metric in this project uses `pos_label=0`;
getting it wrong silently inverts all results.

## Feature groups

- **Label-derived (5)** — `URLSimilarityIndex`, `TLDLegitimateProb`,
  `URLCharProb`, `URLTitleMatchScore`, `DomainTitleMatchScore`. The dataset
  authors describe several of these as derived from existing features. Excluded
  from the served model.
- **URL lexical (19)** — length, character counts and ratios, subdomain count,
  obfuscation, `IsHTTPS`, `IsDomainIP`. These are the served feature set.
- **Webpage-derived (26)** — `LineOfCode`, `NoOfImage`, `NoOfJS`, `HasTitle`,
  `HasSocialNet` and similar. Excluded from the served model: they require the
  page to be fetched, and an unavailable page is recorded as a row of zeros
  rather than as missing.

## Preprocessing

The served model does **not** use the stored feature columns. All features are
recomputed from the raw `URL` column by a single extractor shared between
training and serving (`research/phishlens_audit/urlfeatures.py`).

The reason is a class-dependent preprocessing asymmetry in the release:
`URLLength` equals the stored URL's length minus one for 100.00% of legitimate
rows but only 51.81% of phishing rows. The stored values therefore cannot be
reproduced from the released URLs without knowing the label, and a model fitted
on them cannot be served. See the manuscript in `paper/` for the measurement.

## Regenerating the derived files

```bash
python3 dataset/make_sample.py data/PhiUSIIL_Phishing_URL_Dataset.csv
```
