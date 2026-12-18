"""URL surface-form descriptors, recomputed from the raw URL string.

Nothing here depends on the dataset's own derived features, except the
page-availability `degenerate` signature, which is by definition a statement
about the crawled page.
"""
import ipaddress
import re
import pandas as pd

# Auditable free-hosting suffix list (registrable domains).
FREE_HOSTS = (
    "web.app",
    "firebaseapp.com",
    "repl.co",
    "weeblysite.com",
    "ipfs.io",
    "000webhostapp.com",
    "glitch.me",
    "netlify.app",
    "vercel.app",
    "github.io",
    "pages.dev",
    "r2.dev",
    "blogspot.com",
    "wixsite.com",
)

# The surface dimensions on which the two classes have zero overlap, i.e. the
# template descriptor. Each is a column of the descriptor frame below, computed
# from the raw URL string only.
#
#   bare_home  no path and no query     every legitimate row is a bare homepage
#   https      scheme is https          every legitimate row is https
#   www        host starts "www."       every legitimate row has the www. label
#   is_ip      host is an IP literal    608 phishing rows, 0 legitimate rows
#
# The first three are nested restrictions toward the legitimate template and
# are walked in that order by restrictions.py. `is_ip` is the fourth dimension
# and points the other way: it selects rows the template excludes, and is
# reported beside the nested chain rather than inside it. Not a novelty claim:
# an IP literal in the URL is a long-standing feature in this literature, and
# the dimension attaches to artifact 2. Host-based, which
# is the canonical definition (urlfeatures.extract()'s IsDomainIP); PhiUSIIL's
# own stored IsDomainIP column disagrees on 30 rows, see E8.
TEMPLATE_DIMENSIONS = ("bare_home", "https", "www", "is_ip")

DEGENERATE_LOC_THRESHOLDS = (0, 2, 5, 10, 20)
DEGENERATE_ZERO_COLS = ("NoOfImage", "NoOfJS", "NoOfCSS",
                        "NoOfExternalRef", "NoOfSelfRef")

_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")


def strip_scheme(url):
    m = _SCHEME.match(url)
    return url[m.end():] if m else url


def host_of(url):
    """Host portion of a URL: after the scheme, before the first / ? or #."""
    rest = strip_scheme(url)
    rest = re.split(r"[/?#]", rest, maxsplit=1)[0]
    if "@" in rest:
        rest = rest.rsplit("@", 1)[1]
    if rest.startswith("["):                     # bracketed IPv6 literal
        return rest.split("]", 1)[0] + "]"
    if rest.count(":") == 1:                     # host:port
        rest = rest.split(":", 1)[0]
    return rest


def is_ip_literal(host):
    h = host.strip("[]")
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def is_degenerate(df, loc_threshold=5):
    """Page did not render: no code and no referenced resources at all."""
    m = df["LineOfCode"] <= loc_threshold
    for c in DEGENERATE_ZERO_COLS:
        m &= df[c] == 0
    return m


def descriptors(df):
    """Boolean/int descriptor frame aligned to `df.index`."""
    urls = df["URL"].astype(str)
    after = urls.map(strip_scheme)
    hosts = urls.map(host_of)
    tail = [a[len(h):] for a, h in zip(after, hosts)]

    https = urls.str.startswith("https://")
    www = hosts.str.startswith("www.")
    has_path = pd.Series([("/" in t) for t in tail], index=df.index)
    has_query = pd.Series([("?" in t) for t in tail], index=df.index)
    path_depth = pd.Series([t.split("?", 1)[0].split("#", 1)[0].count("/")
                            for t in tail], index=df.index)
    is_ip = hosts.map(is_ip_literal)

    reg = df["reg"] if "reg" in df.columns else hosts
    free_host = reg.isin(FREE_HOSTS)

    out = pd.DataFrame({
        "https": https.values,
        "www": www.values,
        "has_path": has_path.values,
        "has_query": has_query.values,
        "bare_home": (~has_path.values) & (~has_query.values),
        "is_ip": is_ip.values,
        "path_depth": path_depth.values,
        "free_host": free_host.values,
        "degenerate": is_degenerate(df).values,
    }, index=df.index)
    return out
