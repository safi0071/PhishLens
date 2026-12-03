"""Hand-built URLs exercising each descriptor."""
import pandas as pd
import pytest

from phishlens_audit.descriptors import (DEGENERATE_ZERO_COLS, descriptors,
                                         host_of, is_degenerate, is_ip_literal)
from phishlens_audit.loader import registrable

CONTENT_ZERO = {c: 0 for c in DEGENERATE_ZERO_COLS}


def frame(urls):
    df = pd.DataFrame({"URL": urls, "LineOfCode": [100] * len(urls)})
    for c in DEGENERATE_ZERO_COLS:
        df[c] = 1
    df["reg"] = registrable(urls)
    return df


def test_bare_https_www_homepage():
    d = descriptors(frame(["https://www.example.com"])).iloc[0]
    assert d.bare_home and d.https and d.www
    assert not d.has_path and not d.has_query and not d.is_ip
    assert d.path_depth == 0


def test_ip_literal_with_path_and_query():
    d = descriptors(frame(["http://1.2.3.4/login?x=1"])).iloc[0]
    assert d.is_ip and d.has_path and d.has_query
    assert not d.https and not d.bare_home and not d.www


def test_free_host_and_path_depth():
    d = descriptors(frame(["https://foo.web.app/a/b"])).iloc[0]
    assert d.free_host
    assert d.path_depth == 2


def test_trailing_slash_counts_as_path():
    d = descriptors(frame(["https://www.example.com/"])).iloc[0]
    assert d.has_path and not d.bare_home and d.path_depth == 1


def test_host_parsing():
    assert host_of("https://user:pw@www.a.co.uk:8443/x") == "www.a.co.uk"
    assert host_of("http://[2001:db8::1]/x") == "[2001:db8::1]"
    assert host_of("https://example.com?q=1") == "example.com"


def test_ipv6_literal_detected():
    d = descriptors(frame(["http://[2001:db8::1]/x"])).iloc[0]
    assert d.is_ip


def test_registrable_uses_public_suffix_list():
    # the two-label shortcut would yield "co.uk" / "com.au" and break grouping
    assert registrable(["https://www.bbc.co.uk/news"]) == ["bbc.co.uk"]
    assert registrable(["http://shop.example.com.au/x"]) == ["example.com.au"]


def test_degenerate_requires_all_zero_resources():
    df = pd.DataFrame({"URL": ["https://a.com"], "LineOfCode": [0], **
                       {c: [0] for c in DEGENERATE_ZERO_COLS}})
    assert bool(is_degenerate(df).iloc[0])
    df2 = df.copy()
    df2["NoOfJS"] = [1]
    assert not bool(is_degenerate(df2).iloc[0])
    df3 = df.copy()
    df3["LineOfCode"] = [6]
    assert not bool(is_degenerate(df3).iloc[0])


@pytest.mark.parametrize("host,expected", [
    ("1.2.3.4", True), ("[::1]", True), ("example.com", False),
    ("999.1.1.1", False)])
def test_is_ip_literal(host, expected):
    assert is_ip_literal(host) is expected
