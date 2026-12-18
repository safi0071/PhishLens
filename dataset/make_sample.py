#!/usr/bin/env python3
"""
Produce a committable stratified sample of the PhiUSIIL dataset.

The full release is ~54 MB, which is under GitHub's 100 MB file limit and can
be committed directly. This script additionally produces a 5,000-row stratified
sample so that CI, the E2E pipeline and a reviewer cloning the repository do not
have to pull 54 MB to run anything.

    python3 dataset/make_sample.py data/PhiUSIIL_Phishing_URL_Dataset.csv

Writes dataset/phiusiil_sample_5k.csv and dataset/data_dictionary.csv.
"""
import sys
import pandas as pd

SAMPLE_ROWS = 5000
SEED = 0


def main(src: str) -> None:
    df = pd.read_csv(src, encoding="utf-8-sig", low_memory=False)
    print(f"source: {df.shape[0]:,} rows x {df.shape[1]} columns")

    # Stratify on the label so class proportions survive the sample.
    frac = SAMPLE_ROWS / len(df)
    sample = (df.groupby("label", group_keys=False)
                .apply(lambda g: g.sample(frac=frac, random_state=SEED)))
    sample = sample.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    out = "dataset/phiusiil_sample_5k.csv"
    sample.to_csv(out, index=False)
    print(f"wrote {out}: {len(sample):,} rows, "
          f"{(sample.label == 1).sum():,} legitimate / "
          f"{(sample.label == 0).sum():,} phishing")

    # Machine-readable data dictionary generated from the data itself.
    rows = []
    for col in df.columns:
        s = df[col]
        rows.append({
            "column": col,
            "dtype": str(s.dtype),
            "nulls": int(s.isna().sum()),
            "unique": int(s.nunique()),
            "min": s.min() if pd.api.types.is_numeric_dtype(s) else "",
            "max": s.max() if pd.api.types.is_numeric_dtype(s) else "",
            "example": str(s.iloc[0])[:60],
        })
    dd = "dataset/data_dictionary.csv"
    pd.DataFrame(rows).to_csv(dd, index=False)
    print(f"wrote {dd}: {len(rows)} columns described")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
