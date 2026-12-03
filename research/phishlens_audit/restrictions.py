"""The restriction sequence shared by E3, E4 and E6."""
import pandas as pd

RESTRICTION_ORDER = [
    "1_none",
    "2_no_path_no_query",
    "3_plus_https",
    "4_full_template",
    "5_full_template_rendered",
]

RESTRICTION_LABELS = {
    "1_none": "none (full dataset)",
    "2_no_path_no_query": "no path and no query",
    "3_plus_https": "+ https",
    "4_full_template": "+ www. (full template)",
    "5_full_template_rendered": "+ page actually rendered",
}


def restriction_masks(df, d):
    """Nested masks, each a strict subset of the previous one."""
    base = pd.Series(True, index=df.index)
    m2 = base & d["bare_home"]
    m3 = m2 & d["https"]
    m4 = m3 & d["www"]
    m5 = m4 & (~d["degenerate"])
    return {
        "1_none": base,
        "2_no_path_no_query": m2,
        "3_plus_https": m3,
        "4_full_template": m4,
        "5_full_template_rendered": m5,
    }
