"""
E8 -- class-dependent preprocessing artifact (a fifth artifact, not in the
original proposal).

PhiUSIIL's stored URL features were computed on  URL - scheme - leading "www."
with the final character dropped. The truncation was applied to 100% of
legitimate rows but only ~52% of phishing rows, so URLLength alone carries
label information, and the stored feature values cannot be reproduced from the
released URL column without knowing the label.

Consequence: a model trained on the stored columns cannot be served, because at
serving time there is no label to decide whether to truncate. This is why
train_and_save.py recomputes every feature instead.

Run: python3 research/experiments/e8_preprocessing.py <csv> [outdir]
"""
from __future__ import annotations
import os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from phishlens_audit.urlfeatures import legacy_phiusiil, extract
except ImportError:
    from urlfeatures import legacy_phiusiil, extract

LEGIT, PHISH = 1, 0


def run(csv_path: str, outdir: str = "research/results"):
    df = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    U = df.URL.astype(str)
    trunc = (df.URLLength == U.str.len() - 1)
    L, P = df.label == LEGIT, df.label == PHISH

    rows = [{
        "check": "URLLength == len(URL) - 1",
        "legit_n": int(trunc[L].sum()), "legit_pct": round(100 * trunc[L].mean(), 4),
        "phish_n": int(trunc[P].sum()), "phish_pct": round(100 * trunc[P].mean(), 4),
    }, {
        "check": "URLLength == len(URL) exactly",
        "legit_n": int((df.URLLength[L] == U[L].str.len()).sum()),
        "legit_pct": round(100 * (df.URLLength[L] == U[L].str.len()).mean(), 4),
        "phish_n": int((df.URLLength[P] == U[P].str.len()).sum()),
        "phish_pct": round(100 * (df.URLLength[P] == U[P].str.len()).mean(), 4),
    }]

    # A stored column that is simply wrong, independent of the truncation.
    # IsDomainIP is a property of the host: canonical is _is_ip(hostname).
    # PhiUSIIL marks hostnames that merely embed an IP and resolve by DNS,
    # e.g. 64.47.167.72.host.secureserver.net, as IP literals. Unlike the
    # truncation this is not class-dependent preprocessing -- it is an error --
    # but it has the same consequence: the stored value cannot be reproduced
    # from the URL by any correct rule.
    canon_ip = U.map(lambda u: extract(u)["IsDomainIP"]).astype(int)
    ip_ok = (df.IsDomainIP.astype(int) == canon_ip)
    rows.append({
        "check": "stored IsDomainIP == canonical host-based IsDomainIP",
        "legit_n": int(ip_ok[L].sum()), "legit_pct": round(100 * ip_ok[L].mean(), 4),
        "phish_n": int(ip_ok[P].sum()), "phish_pct": round(100 * ip_ok[P].mean(), 4),
    })

    # how well the legacy rule reproduces the stored columns, given the label
    legacy = pd.DataFrame([legacy_phiusiil(u, t) for u, t in zip(U, trunc)])
    # Stored ratio columns are rounded to 3 decimal places in the released CSV,
    # so they need a looser tolerance than the integer counts. Using 1e-6 for
    # them would report a mismatch that is only rounding.
    for col in legacy.columns:
        tol = 5e-4 if "Ratio" in col else 1e-6
        ok = np.isclose(legacy[col].values, df[col].astype(float).values, atol=tol)
        rows.append({"check": f"legacy rule reproduces {col}"
                              + (" (3dp tol)" if "Ratio" in col else ""),
                     "legit_n": int(ok[L.values].sum()),
                     "legit_pct": round(100 * ok[L.values].mean(), 4),
                     "phish_n": int(ok[P.values].sum()),
                     "phish_pct": round(100 * ok[P.values].mean(), 4)})

    out = pd.DataFrame(rows)
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "e8_preprocessing.csv")
    out.to_csv(path, index=False)
    with pd.option_context("display.width", 200, "display.max_colwidth", 48):
        print(out.to_string(index=False))

    # the decisive statement
    rate = trunc.mean()
    print(f"\ntruncation is class-dependent: legit {100*trunc[L].mean():.2f}%, "
          f"phish {100*trunc[P].mean():.2f}%")
    print("A label-free serving-time rule cannot reproduce these values. Any model "
          "trained on the stored URL feature columns has irreducible train/serve "
          "skew. Recompute features instead (urlfeatures.extract).")

    n_bad = int((~ip_ok).sum())
    bad_legit = int((~ip_ok & L).sum())
    print(f"\nstored IsDomainIP is wrong on {n_bad} rows "
          f"({bad_legit} legitimate, {n_bad - bad_legit} phishing): hostnames "
          "that embed an IP but resolve by DNS are flagged as IP literals, e.g. "
          + ", ".join(U[~ip_ok].head(2).tolist()))
    print("Canonical host-based IsDomainIP is true for "
          f"{int(canon_ip[P].sum())} phishing and {int(canon_ip[L].sum())} "
          "legitimate rows: a fourth zero-overlap surface dimension (E2b, E3).")
    print(f"\nwrote {path}")
    return out


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "research/results")
