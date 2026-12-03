"""Rebuild URL-structural features from an arbitrary surface string.

Used by the host-only normalisation correction in E5: both classes are reduced
to the same surface form (host, every `www.` label removed) and features are
recomputed from that string alone, so no template artifact can survive.
"""
import math
import pandas as pd

from .descriptors import host_of, is_ip_literal

SPECIALS = set("-_~!$&'()*+,;=:%@[]")

REBUILT_COLS = ["Length", "NoOfDots", "NoOfSubDomain", "NoOfLetters",
                "LetterRatio", "NoOfDigits", "DigitRatio", "NoOfHyphen",
                "NoOfSpecial", "SpecialRatio", "LongestLabel", "ShannonEntropy",
                "IsIP", "TLDLength"]


def strip_www(host):
    parts = host.split(".")
    parts = [p for p in parts if p != "www"]
    return ".".join(parts) if parts else host


def _entropy(s):
    if not s:
        return 0.0
    n = len(s)
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def surface_features(s):
    n = len(s) or 1
    letters = sum(ch.isalpha() for ch in s)
    digits = sum(ch.isdigit() for ch in s)
    special = sum(ch in SPECIALS for ch in s)
    labels = s.split(".")
    return {
        "Length": len(s),
        "NoOfDots": s.count("."),
        "NoOfSubDomain": max(len(labels) - 2, 0),
        "NoOfLetters": letters,
        "LetterRatio": letters / n,
        "NoOfDigits": digits,
        "DigitRatio": digits / n,
        "NoOfHyphen": s.count("-"),
        "NoOfSpecial": special,
        "SpecialRatio": special / n,
        "LongestLabel": max((len(x) for x in labels), default=0),
        "ShannonEntropy": _entropy(s),
        "IsIP": int(is_ip_literal(s)),
        "TLDLength": len(labels[-1]) if len(labels) > 1 else 0,
    }


def host_only_features(df):
    """Feature frame rebuilt from the www-stripped host, aligned to df.index."""
    hosts = [strip_www(host_of(str(u)).lower()) for u in df["URL"]]
    rows = [surface_features(h) for h in hosts]
    return pd.DataFrame(rows, index=df.index, columns=REBUILT_COLS)


URL_SURFACE_COLS = REBUILT_COLS + ["IsHTTPS", "HasPath", "HasQuery", "PathDepth",
                                   "NoOfSlash", "HostLength"]


def url_surface_features(urls):
    """Transferable URL-only features computed identically on any corpus.

    Needed for E7: PhiUSIIL's own 19 URL features come from the authors'
    extractor, which is not distributed, so a cross-corpus test must recompute
    one representation from the raw URL string on both sides.
    """
    from .descriptors import strip_scheme

    rows = []
    for u in urls:
        u = str(u)
        host = host_of(u).lower()
        tail = strip_scheme(u)[len(host):]
        f = surface_features(u)
        f.update({
            "IsHTTPS": int(u.startswith("https://")),
            "HasPath": int("/" in tail),
            "HasQuery": int("?" in tail),
            "PathDepth": tail.split("?", 1)[0].split("#", 1)[0].count("/"),
            "NoOfSlash": u.count("/"),
            "HostLength": len(host),
        })
        rows.append(f)
    return pd.DataFrame(rows, columns=URL_SURFACE_COLS)
