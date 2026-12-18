"""Dataset loading plus registrable-domain extraction via the Public Suffix List."""
import sys
import pandas as pd
import tldextract

from .config import DATASET_PATH, REPO_ROOT
import os

_EXTRACTOR = None


def get_extractor():
    """Return a tldextract extractor, preferring the live Public Suffix List.

    Falls back to the bundled snapshot on any network failure, with a note on
    stderr. Never raises for want of a network.
    """
    global _EXTRACTOR
    if _EXTRACTOR is not None:
        return _EXTRACTOR
    try:
        ex = tldextract.TLDExtract()
        ex.update(fetch_now=True)
        ex("https://www.example.co.uk")
        _EXTRACTOR = ex
    except Exception as exc:  # noqa: BLE001 - any network/IO failure
        print("note: live Public Suffix List unavailable (%s); "
              "falling back to the bundled snapshot" % type(exc).__name__,
              file=sys.stderr)
        _EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=())
    return _EXTRACTOR


def registrable(urls):
    """Registrable domain (top domain under the public suffix) for each URL."""
    ex = get_extractor()
    cache = {}
    out = []
    for u in urls:
        host = str(u).split("://", 1)[-1].split("/", 1)[0].split("?", 1)[0]
        host = host.split("@")[-1].split(":")[0].lower()
        if host not in cache:
            r = ex("http://" + host)
            reg = r.top_domain_under_public_suffix or host
            cache[host] = reg
        out.append(cache[host])
    return out


def resolve_path(path=DATASET_PATH):
    if os.path.isabs(path) and os.path.exists(path):
        return path
    for base in (os.getcwd(), REPO_ROOT):
        p = os.path.join(base, path)
        if os.path.exists(p):
            return p
    raise FileNotFoundError("dataset not found at %r (cwd=%s, repo=%s)"
                            % (path, os.getcwd(), REPO_ROOT))


def load(path=DATASET_PATH):
    """Load the PhiUSIIL CSV read-only and add a `reg` registrable-domain column."""
    p = resolve_path(path)
    df = pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
    df["reg"] = registrable(df["URL"].tolist())
    return df
