"""URL-only feature extraction.

Definitions are kept identical to
`research/phishlens_audit/rebuild.url_surface_features`, so the backend's
URL-only model is trained and served on the same representation the audit
measured. Nothing here touches the network or the page.
"""
import ipaddress
import math
import re

SPECIALS = set("-_~!$&'()*+,;=:%@[]")

URL_FEATURES = [
    "Length", "NoOfDots", "NoOfSubDomain", "NoOfLetters", "LetterRatio",
    "NoOfDigits", "DigitRatio", "NoOfHyphen", "NoOfSpecial", "SpecialRatio",
    "LongestLabel", "ShannonEntropy", "IsIP", "TLDLength", "IsHTTPS",
    "HasPath", "HasQuery", "PathDepth", "NoOfSlash", "HostLength",
]

# Page features whose all-zero signature means the crawl returned nothing.
DEGENERATE_ZERO_COLS = ("NoOfImage", "NoOfJS", "NoOfCSS",
                        "NoOfExternalRef", "NoOfSelfRef")
DEGENERATE_LOC_MAX = 5

_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")


def strip_scheme(url):
    m = _SCHEME.match(url)
    return url[m.end():] if m else url


def host_of(url):
    rest = re.split(r"[/?#]", strip_scheme(url), maxsplit=1)[0]
    if "@" in rest:
        rest = rest.rsplit("@", 1)[1]
    if rest.startswith("["):
        return rest.split("]", 1)[0] + "]"
    if rest.count(":") == 1:
        rest = rest.split(":", 1)[0]
    return rest


def is_ip_literal(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def _entropy(s):
    if not s:
        return 0.0
    n = len(s)
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def tail_of(url):
    """The part after the host: path, query and fragment."""
    host = host_of(url)
    return strip_scheme(url)[len(host):]


def has_path_or_query(url):
    """True when the URL addresses anything deeper than a bare host.

    This is the out-of-distribution test: PhiUSIIL's legitimate class contains
    only bare `https://www.<host>` homepages, so a URL with a path or a query
    sits outside the region the training data covers.
    """
    tail = tail_of(str(url))
    return ("?" in tail) or (tail.strip("/") != "")


def extract(url):
    """URL-only feature dict. Never raises for a malformed URL."""
    url = str(url)
    host = host_of(url).lower()
    tail = tail_of(url)
    n = len(url) or 1
    letters = sum(ch.isalpha() for ch in url)
    digits = sum(ch.isdigit() for ch in url)
    special = sum(ch in SPECIALS for ch in url)
    labels = url.split(".")
    return {
        "Length": len(url),
        "NoOfDots": url.count("."),
        "NoOfSubDomain": max(len(labels) - 2, 0),
        "NoOfLetters": letters,
        "LetterRatio": letters / n,
        "NoOfDigits": digits,
        "DigitRatio": digits / n,
        "NoOfHyphen": url.count("-"),
        "NoOfSpecial": special,
        "SpecialRatio": special / n,
        "LongestLabel": max((len(x) for x in labels), default=0),
        "ShannonEntropy": _entropy(url),
        "IsIP": int(is_ip_literal(host)),
        "TLDLength": len(labels[-1]) if len(labels) > 1 else 0,
        "IsHTTPS": int(url.startswith("https://")),
        "HasPath": int("/" in tail),
        "HasQuery": int("?" in tail),
        "PathDepth": tail.split("?", 1)[0].split("#", 1)[0].count("/"),
        "NoOfSlash": url.count("/"),
        "HostLength": len(host),
    }


def is_degenerate(features):
    """True when the supplied page features carry the unrendered signature."""
    try:
        loc = float(features.get("LineOfCode"))
    except (TypeError, ValueError):
        return False
    if loc > DEGENERATE_LOC_MAX:
        return False
    for c in DEGENERATE_ZERO_COLS:
        v = features.get(c)
        if v is None:
            return False
        try:
            if float(v) != 0:
                return False
        except (TypeError, ValueError):
            return False
    return True
