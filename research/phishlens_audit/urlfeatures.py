"""
Canonical URL feature extraction for PhishLens.

ONE module, imported by BOTH training and serving. This is the only place URL
features are defined. If training and serving ever disagree, it is because
something bypassed this module.

Why this exists
---------------
PhiUSIIL's own stored feature columns CANNOT be reproduced from its URL column:

  * Features were computed on  URL - scheme - leading "www."
  * with the final character dropped -- but only for SOME rows:
        legitimate rows truncated: 134850/134850 = 100.00%
        phishing   rows truncated:  52299/100945 =  51.81%
  * and a few percent of long URLs disagree even then, because the released
    URL column is itself truncated relative to what was measured.

The truncation is CLASS-DEPENDENT. At serving time a URL has no label, so there
is no rule that reproduces training-time values. A model trained on the stored
columns therefore has irreducible train/serve skew.

The fix: ignore the stored feature columns entirely. Recompute from the raw URL
with `extract()` at BOTH train and serve time.

`legacy_phiusiil()` reproduces the dataset's own rule and exists only so the
research code can quantify the artifact. Never serve a model trained on it.
"""
from __future__ import annotations

import ipaddress
import re
from typing import Dict
from urllib.parse import urlsplit

import tldextract

_EXTRACT = None


def _extractor():
    """tldextract with the live Public Suffix List, falling back to the bundled snapshot."""
    global _EXTRACT
    if _EXTRACT is None:
        try:
            ex = tldextract.TLDExtract()
            ex("example.co.uk")
            _EXTRACT = ex
        except Exception:
            _EXTRACT = tldextract.TLDExtract(suffix_list_urls=())
    return _EXTRACT


# The 19 features, in a FIXED order. Model input columns are built from this.
FEATURE_NAMES = [
    "URLLength", "DomainLength", "IsDomainIP", "CharContinuationRate", "TLDLength",
    "NoOfSubDomain", "HasObfuscation", "NoOfObfuscatedChar", "ObfuscationRatio",
    "NoOfLettersInURL", "LetterRatioInURL", "NoOfDegitsInURL", "DegitRatioInURL",
    "NoOfEqualsInURL", "NoOfQMarkInURL", "NoOfAmpersandInURL",
    "NoOfOtherSpecialCharsInURL", "SpacialCharRatioInURL", "IsHTTPS",
]

_FREE_HOSTS = frozenset({
    "web.app", "firebaseapp.com", "repl.co", "weeblysite.com", "ipfs.io",
    "000webhostapp.com", "glitch.me", "netlify.app", "vercel.app", "github.io",
    "pages.dev", "r2.dev", "blogspot.com", "wixsite.com", "herokuapp.com",
    "duckdns.org", "serveo.net", "ngrok.io", "trycloudflare.com",
})


def _is_ip(host: str) -> bool:
    h = host.strip("[]")
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def _char_continuation_rate(s: str) -> float:
    """Longest run of consecutive same-class characters, over the string length.

    Classes: letters, digits, everything else. PhiUSIIL does not document its
    definition and we do not reproduce it -- this is OUR definition, applied
    identically at train and serve time, which is what matters.
    """
    if not s:
        return 0.0
    best = run = 1

    def cls(c):
        return 0 if c.isalpha() else 1 if c.isdigit() else 2

    for i in range(1, len(s)):
        if cls(s[i]) == cls(s[i - 1]):
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best / len(s)


def extract(url: str) -> Dict[str, float]:
    """The canonical extractor. Deterministic, label-free, no network access.

    Every feature is computed over the FULL raw URL exactly as given. No
    truncation, no scheme stripping, no www stripping -- the three things that
    made PhiUSIIL's stored values irreproducible.
    """
    url = (url or "").strip()
    if not url:
        raise ValueError("empty url")
    if "://" not in url:
        url = "http://" + url

    parts = urlsplit(url)
    host = parts.hostname or ""
    ex = _extractor()(host)
    suffix = ex.suffix or ""

    n = len(url)
    letters = sum(c.isalpha() for c in url)
    digits = sum(c.isdigit() for c in url)
    pct = url.count("%")
    specials = sum(not c.isalnum() for c in url)

    # subdomain labels, excluding the registrable domain and its suffix
    sub = ex.subdomain
    n_sub = len([p for p in sub.split(".") if p]) if sub else 0

    return {
        "URLLength": float(n),
        "DomainLength": float(len(host)),
        "IsDomainIP": float(_is_ip(host)),
        "CharContinuationRate": _char_continuation_rate(url),
        "TLDLength": float(len(suffix)),
        "NoOfSubDomain": float(n_sub),
        "HasObfuscation": float(pct > 0),
        "NoOfObfuscatedChar": float(pct),
        "ObfuscationRatio": pct / n,
        "NoOfLettersInURL": float(letters),
        "LetterRatioInURL": letters / n,
        "NoOfDegitsInURL": float(digits),
        "DegitRatioInURL": digits / n,
        "NoOfEqualsInURL": float(url.count("=")),
        "NoOfQMarkInURL": float(url.count("?")),
        "NoOfAmpersandInURL": float(url.count("&")),
        "NoOfOtherSpecialCharsInURL": float(specials),
        "SpacialCharRatioInURL": specials / n,
        "IsHTTPS": float(parts.scheme == "https"),
    }


def extract_frame(urls):
    """Vectorised-enough wrapper: list/Series of URLs -> DataFrame in FEATURE_NAMES order."""
    import pandas as pd
    rows = [extract(u) for u in urls]
    return pd.DataFrame(rows, columns=FEATURE_NAMES)


# ---------------------------------------------------------------- provenance

def describe(url: str) -> Dict[str, object]:
    """Serving-time context the API returns alongside a prediction."""
    url = (url or "").strip()
    if "://" not in url:
        url = "http://" + url
    parts = urlsplit(url)
    host = parts.hostname or ""
    ex = _extractor()(host)
    has_path = bool(parts.path.strip("/"))
    return {
        "scheme": parts.scheme,
        "host": host,
        "registrable_domain": ex.top_domain_under_public_suffix or host,
        "starts_www": host.startswith("www."),
        "has_path": has_path,
        "has_query": bool(parts.query),
        "is_bare_homepage": not has_path and not parts.query,
        "is_free_host": (ex.top_domain_under_public_suffix or "") in _FREE_HOSTS,
        "is_ip": _is_ip(host),
    }


# ------------------------------------------------- the dataset's own rule

_WWW = re.compile(r"^www\.")
_SCHEME = re.compile(r"^https?://")


def legacy_phiusiil(url: str, truncate: bool) -> Dict[str, float]:
    """Reproduce PhiUSIIL's own preprocessing, for ARTIFACT MEASUREMENT ONLY.

    `truncate` has no label-free definition at serving time -- that is the whole
    point. This function exists so research/experiments/e8_preprocessing.py can
    quantify how well the stored columns are reproducible, and must never be
    used to build a served model.
    """
    s = _WWW.sub("", _SCHEME.sub("", url or ""))
    if truncate and s:
        s = s[:-1]
    n_full = len(url) - 1 if truncate else len(url)
    n_full = max(n_full, 1)
    letters = sum(c.isalpha() for c in s)
    digits = sum(c.isdigit() for c in s)
    pct = s.count("%")
    specials = sum(not c.isalnum() for c in s)
    return {
        "URLLength": float(n_full),
        "NoOfLettersInURL": float(letters),
        "LetterRatioInURL": letters / n_full,
        "NoOfDegitsInURL": float(digits),
        "DegitRatioInURL": digits / n_full,
        "NoOfEqualsInURL": float(s.count("=")),
        "NoOfQMarkInURL": float(s.count("?")),
        "NoOfAmpersandInURL": float(s.count("&")),
        "NoOfObfuscatedChar": float(pct),
        "ObfuscationRatio": pct / n_full,
        "NoOfOtherSpecialCharsInURL": float(specials),
        "SpacialCharRatioInURL": specials / n_full,
    }
