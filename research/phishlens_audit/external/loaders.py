"""External corpus adapters. Flexible column names, normalised output."""
import glob
import os
import pandas as pd

URL_CANDIDATES = ("url", "urls", "link", "website", "domain")
LABEL_CANDIDATES = ("label", "class", "result", "type", "status", "target",
                    "phishing", "is_phishing", "category")

# How a raw label value maps to our convention: 1 = legitimate, 0 = phishing.
PHISH_TOKENS = {"phishing", "phish", "malicious", "bad", "1", "true", "yes",
                "defacement", "malware", "spam"}
LEGIT_TOKENS = {"legitimate", "legit", "benign", "good", "0", "false", "no",
                "safe"}


def find_corpus(external_dir):
    files = sorted(glob.glob(os.path.join(external_dir, "*.csv")) +
                   glob.glob(os.path.join(external_dir, "*.CSV")))
    return files[0] if files else None


def _pick(cols, candidates):
    low = {c.lower().strip(): c for c in cols}
    for cand in candidates:
        if cand in low:
            return low[cand]
    for c in cols:
        if any(cand in c.lower() for cand in candidates):
            return c
    return None


def normalise_labels(series):
    """Return (normalised 0/1 Series, mapping description). 1=legit, 0=phish."""
    s = series.astype(str).str.strip().str.lower()
    uniq = set(s.unique())
    if uniq <= {"0", "1"}:
        # Ambiguous by convention; the majority of public URL corpora use
        # 1 = phishing. Record the assumption explicitly.
        return (1 - s.astype(int)), "assumed source 1=phishing -> flipped to 1=legit"
    mapped = s.map(lambda v: 0 if v in PHISH_TOKENS
                   else (1 if v in LEGIT_TOKENS else None))
    if mapped.isna().any():
        bad = sorted(set(s[mapped.isna()].unique()))[:5]
        raise ValueError("unrecognised label values: %r" % bad)
    return mapped.astype(int), "token map (phish/legit vocabulary)"


def load_external(path):
    """Return (DataFrame[url, label, is_deep_link], notes dict)."""
    df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    ucol = _pick(df.columns, URL_CANDIDATES)
    lcol = _pick(df.columns, LABEL_CANDIDATES)
    if ucol is None or lcol is None:
        raise ValueError("could not find url/label columns in %r (have %r)"
                         % (os.path.basename(path), list(df.columns)[:12]))
    lab, how = normalise_labels(df[lcol])
    out = pd.DataFrame({"url": df[ucol].astype(str), "label": lab})
    out = out.dropna().drop_duplicates(subset="url").reset_index(drop=True)
    notes = {"source_file": os.path.basename(path), "url_column": ucol,
             "label_column": lcol, "label_mapping": how}
    return out, notes
