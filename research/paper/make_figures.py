#!/usr/bin/env python3
"""Regenerate every figure in the paper from research/results/*.csv.

Companion to build_tables.py: no number in any figure is typed by hand. Every
value is read from a committed results CSV, and the only literals here are
layout constants (inches, points, tick positions).

Outputs vector PDF into research/paper/figures/:
    fig1_support_collapse.pdf    (single column)  <- e3_support.csv
    fig2_metric_divergence.pdf   (double column)  <- e4_matched.csv
    fig3_correction_audit.pdf    (single column)  <- e5_corrections.csv

Every input is validated before anything is drawn, so a bad results file
leaves no half-regenerated figure directory behind.

Run:  python3 research/paper/make_figures.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
RESULTS = os.path.join(RESEARCH, "results")
FIGURES = os.path.join(HERE, "figures")

# ---------------------------------------------------------------- style -----
# Okabe-Ito: colour-blind safe. Greyscale readability does NOT rely on it --
# every series also carries a distinct linestyle+marker (lines) or hatch
# (bars) / marker shape and fill (dumbbells). Value labels are ink, not
# series colour, because each already sits beside the mark it belongs to.
BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PURPLE = "#CC79A7"
INK = "#222222"
GREY = "#808080"

# matplotlib is NOT in usetex mode here: write "%", never "\%".
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "Nimbus Roman", "serif"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "legend.fontsize": 7,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "lines.linewidth": 1.1,
    "lines.markersize": 3.5,
    "hatch.linewidth": 0.5,
    "pdf.fonttype": 42,          # TrueType, embeddable / searchable
    "ps.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "figure.dpi": 300,
})

PAD_IN = 0.02        # savefig.pad_inches, per side
LBL_PAD = 3.0        # dot/bar label offset, points
MIN_GAP_PT = 7.0     # minimum separation between right-end line labels
VAL_FS = 6.0         # value annotations (not axis/tick text: spec allows 6)

# Target page sizes, inches. IEEE: single column ~3.5 in, double ~7.16 in.
F1_SIZE = (3.4, 2.2)
F2_SIZE = (7.0, 2.6)
F3_SIZE = (3.4, 2.1)

SCALE_LOG = []       # the "column mismatch" report, printed at the end
NOTES = []

F1_SRC = "e3_support.csv"
F1_NEED = ["level", "restriction", "nested", "n_legit", "n_phish",
           "retained_legit_pct", "retained_phish_pct"]
F2_METRICS = [("acc", "Accuracy", BLUE, "-", "o"),
              ("bal_acc", "Balanced acc.", ORANGE, "--", "s"),
              ("roc_auc", "ROC-AUC", GREEN, "-.", "^"),
              ("pr_auc", "PR-AUC", PURPLE, ":", "D")]
F2_SRC = "e4_matched.csv"
F2_NEED = (["level", "restriction", "feature_set", "split", "model",
            "underpowered"] + [m[0] for m in F2_METRICS])
F3_SRC = "e5_corrections.csv"
F3_NEED = ["correction", "role", "split", "matched_split",
           "full_acc", "matched_bal_acc"]


# ------------------------------------------------------------- plumbing -----
def die(msg):
    sys.stderr.write("make_figures.py: " + msg + "\n")
    sys.exit(1)


def load(name, needed):
    """Read a results CSV, or exit naming the file and the columns it has."""
    path = os.path.join(RESULTS, name)
    if not os.path.exists(path):
        die("required input not found: %s" % path)
    df = pd.read_csv(path)
    missing = [c for c in needed if c not in df.columns]
    if missing:
        die("%s is missing required column(s) %s.\n  columns found (%d): %s"
            % (path, ", ".join(missing), len(df.columns),
               ", ".join(map(str, df.columns))))
    return df


def as_bool(col):
    """CSV booleans arrive as 'True'/'False' strings or as real bools."""
    return col.astype(str).str.strip().str.lower().isin({"true", "1", "yes", "t"})


def to_percent(df, col, src):
    """Return `col` on a 0-100 scale.

    Some metric columns in results/ are 0-1 fractions and some are already
    0-100 percentages. The decision is made ONCE PER COLUMN, from the whole
    unfiltered column -- never per value. A per-value `v*100 if v<=1` rule
    would silently rescale e3's genuinely tiny percentages (0.62, 0.38) into
    62 and 38 and destroy the very finding Figure 1 reports.
    """
    s = pd.to_numeric(df[col], errors="coerce")
    hi = s.max(skipna=True)
    if col.endswith(("_pct", "_percent", "_pc")):
        scale, why = 1.0, "already percent (name suffix); max=%.6g" % hi
    elif pd.notna(hi) and hi > 1.0 + 1e-9:
        scale, why = 1.0, "already percent (max=%.6g > 1)" % hi
    else:
        scale, why = 100.0, "0-1 fraction, scaled x100 (max=%.6g <= 1)" % hi
    SCALE_LOG.append((src, col, scale, why))
    return s * scale


def level_key(s):
    """Sort '1_none' < '2_no_path_no_query' ... by the integer prefix."""
    return pd.to_numeric(s.astype(str).str.split("_").str[0], errors="coerce")


def short_labels():
    """Reuse build_tables.py's restriction labels when importable."""
    try:
        sys.path.insert(0, HERE)
        from build_tables import RESTRICTION_SHORT  # has a __main__ guard
        return dict(RESTRICTION_SHORT)
    except Exception as exc:                        # fall back to the CSV text
        NOTES.append("could not import build_tables.RESTRICTION_SHORT (%s); "
                     "using the CSV's own `restriction` text" % exc)
        return {}


def pct_str(v):
    """Enough precision to keep a near-zero value legible, never more."""
    if v >= 99.995:
        return "100%"
    if v >= 10:
        return "%.1f%%" % v
    return "%.2f%%" % v


def despine(ax, keep=("left", "bottom")):
    for side, spine in ax.spines.items():
        spine.set_visible(side in keep)
        spine.set_color(INK)


def fit(fig, size, passes=6):
    """Make the SAVED page exactly `size`, not just the figsize.

    savefig(bbox='tight') sets the page to the tight bounding box, so wide
    tick labels and overhanging annotations push the PDF past its target.
    LaTeX then scales it down to \\columnwidth and takes the 7-8 pt type with
    it, below the size the paper specifies. Solve instead for the figsize
    whose tight bbox IS the target. Text is laid out in points, so shrinking
    the canvas does not shrink the labels and this converges in a few passes.
    """
    tw, th = size[0] - 2 * PAD_IN, size[1] - 2 * PAD_IN
    for _ in range(passes):
        fig.canvas.draw()
        bb = fig.get_tightbbox(fig.canvas.get_renderer())
        w, h = fig.get_size_inches()
        dw, dh = tw - bb.width, th - bb.height
        if abs(dw) < 0.004 and abs(dh) < 0.004:
            break
        fig.set_size_inches(max(w + dw, 0.8), max(h + dh, 0.6))
    return fig


def finish(fig, name, size):
    fit(fig, size)
    os.makedirs(FIGURES, exist_ok=True)
    out = os.path.join(FIGURES, name)
    fig.savefig(out)                 # .pdf -> vector
    plt.close(fig)
    print("wrote %s" % out)
    return out


# -------------------------------------------------- figure 1: e3 support ----
def figure1(df):
    """Support collapse: legitimate holds, phishing evaporates.

    Nested chain rows only. The IP-hosted row is a separate zero-overlap
    dimension, not a step in the chain (it retains 0 legitimate URLs), so
    including it would falsify the 'legitimate retained in full' reading.
    Selected by the file's own `nested` flag, not by level name.
    """
    src = F1_SRC
    df = df.copy()
    df["_legit"] = to_percent(df, "retained_legit_pct", src)
    df["_phish"] = to_percent(df, "retained_phish_pct", src)

    chain = df[as_bool(df["nested"])].copy()
    if chain.empty:
        die("%s: no rows with nested == True" % os.path.join(RESULTS, src))
    dropped = sorted(df.loc[~as_bool(df["nested"]), "level"].astype(str))
    if dropped:
        NOTES.append("fig1: excluded %d non-nested row(s) from %s: %s"
                     % (len(dropped), src, ", ".join(dropped)))

    chain["_k"] = level_key(chain["level"])
    chain = chain.sort_values("_k")
    smap = short_labels()
    chain["_lab"] = [smap.get(lv, rs) for lv, rs
                     in zip(chain["level"].astype(str), chain["restriction"])]

    n = len(chain)
    y = list(range(n))[::-1]                  # level 1 at the top
    h = 0.36

    fig, ax = plt.subplots(figsize=F1_SIZE)
    XMAX = 103.0
    series = [
        ("_legit", "n_legit", "Legitimate retained", BLUE, "////"),
        ("_phish", "n_phish", "Phishing retained", ORANGE, "\\\\\\\\"),
    ]
    for i, (vcol, ncol, label, colour, hatch) in enumerate(series):
        off = (0.5 - i) * h                   # legitimate on top of each pair
        pos = [yy + off for yy in y]
        ax.barh(pos, chain[vcol], height=h, label=label,
                color=colour, edgecolor=INK, linewidth=0.5, hatch=hatch,
                zorder=3)
        for yy, v, cnt in zip(pos, chain[vcol], chain[ncol]):
            txt = "%s (n=%s)" % (pct_str(v), format(int(cnt), ","))
            inside = v > 0.6 * XMAX           # long bar: label sits inside it
            ax.annotate(
                txt,
                xy=(v, yy),
                xytext=(-LBL_PAD if inside else LBL_PAD, 0),
                textcoords="offset points",
                ha="right" if inside else "left", va="center",
                fontsize=VAL_FS, zorder=5,
                color="white" if inside else INK)

    ax.set_yticks(y)
    ax.set_yticklabels(chain["_lab"])
    ax.set_xlim(0, XMAX)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("URLs retained (% of class)")
    ax.set_ylim(-0.6, n - 0.4)
    ax.xaxis.grid(True, linewidth=0.4, color="#DDDDDD", zorder=0)
    ax.set_axisbelow(True)
    despine(ax)
    # Legend above the axes: it cannot collide with the in-bar value labels.
    ax.legend(handles=[Patch(facecolor=c, edgecolor=INK, linewidth=0.5,
                             hatch=hh, label=lb)
                       for _, _, lb, c, hh in series],
              loc="lower center", bbox_to_anchor=(0.5, 1.01),
              ncol=2, frameon=False, handlelength=1.6, handleheight=0.9,
              columnspacing=1.2, borderpad=0.0, handletextpad=0.5)
    return finish(fig, "fig1_support_collapse.pdf", F1_SIZE)


# -------------------------------------------------- figure 2: e4 matched ----
def figure2(df):
    """Metric divergence: accuracy flat on top, the other three fall away."""
    src = F2_SRC
    df = df.copy()
    for col, _, _, _, _ in F2_METRICS:
        df["_" + col] = to_percent(df, col, src)

    sub = df[(df["feature_set"].astype(str) == "url_only")
             & (df["split"].astype(str) == "domain_disjoint")
             & (~as_bool(df["underpowered"]))].copy()
    NOTES.append("fig2: feature_set=url_only, split=domain_disjoint; dropped "
                 "%d underpowered row(s)" % int(as_bool(df["underpowered"]).sum()))
    if sub.empty:
        die("%s: no rows with feature_set == 'url_only', split == "
            "'domain_disjoint' and underpowered false"
            % os.path.join(RESULTS, src))

    avail = sorted(sub["model"].astype(str).unique())
    model = "XGBoost" if "XGBoost" in avail else avail[0]
    NOTES.append("fig2: model=%s%s" % (model, "" if model == "XGBoost"
                 else " (XGBoost absent; models present: %s)" % ", ".join(avail)))
    sub = sub[sub["model"].astype(str) == model].copy()

    sub["_k"] = level_key(sub["level"])
    sub = sub.sort_values("_k")
    if sub["level"].duplicated().any():
        die("%s: more than one row per level for model=%s after filtering"
            % (os.path.join(RESULTS, src), model))
    smap = short_labels()
    xt = [smap.get(lv, rs) for lv, rs
          in zip(sub["level"].astype(str), sub["restriction"])]
    x = list(range(len(sub)))

    fig, ax = plt.subplots(figsize=F2_SIZE)
    ends = []
    for col, label, colour, ls, mk in F2_METRICS:
        yv = sub["_" + col].tolist()
        ax.plot(x, yv, color=colour, linestyle=ls, marker=mk,
                markerfacecolor="white", markeredgecolor=colour,
                markeredgewidth=1.0, clip_on=False, zorder=3)
        ends.append([yv[-1], yv[-1], label, colour])

    # Label each line at its right end instead of a legend; nudge apart so
    # two labels can never overlap. ONE y-axis -- no second scale, ever.
    YHI = 103.0
    ax.set_ylim(0, YHI)
    ax.set_xlim(-0.25, len(sub) - 1 + 0.02)
    min_gap = MIN_GAP_PT / 72.0 / F2_SIZE[1] * YHI    # points -> data units
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        if ends[i][1] - ends[i - 1][1] < min_gap:
            ends[i][1] = ends[i - 1][1] + min_gap
    for yv, ypos, label, colour in ends:
        ax.annotate("%s  %.1f" % (label, yv),
                    xy=(len(sub) - 1, ypos), xycoords="data",
                    xytext=(6, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=7, color=INK,
                    annotation_clip=False)
        if abs(ypos - yv) > 1e-9:          # nudged: leader back to the line
            ax.plot([len(sub) - 1, len(sub) - 1 + 0.03], [yv, ypos],
                    color=colour, linewidth=0.5, clip_on=False)

    ax.set_xticks(x)
    ax.set_xticklabels(xt)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Score (%)")
    ax.set_xlabel("Support-restriction level (nested)")
    ax.yaxis.grid(True, linewidth=0.4, color="#DDDDDD", zorder=0)
    ax.set_axisbelow(True)
    despine(ax)
    fig.subplots_adjust(right=0.84)        # room for the end labels
    return finish(fig, "fig2_metric_divergence.pdf", F2_SIZE)


# ---------------------------------------------- figure 3: e5 corrections ----
def figure3(df):
    """Correction audit: full-sample accuracy vs matched balanced accuracy.

    The gap between the two dots is the point, so they are joined.
    """
    src = F3_SRC
    df = df.copy()
    df["_full"] = to_percent(df, "full_acc", src)
    df["_matched"] = to_percent(df, "matched_bal_acc", src)

    splits = sorted(df["split"].astype(str).unique())
    pick = "domain_disjoint" if "domain_disjoint" in splits else splits[0]
    sub = df[(df["split"].astype(str) == pick)
             & (df["matched_split"].astype(str) == pick)].copy()
    if sub.empty:
        die("%s: no rows with split == matched_split == '%s' (splits present: "
            "%s)" % (os.path.join(RESULTS, src), pick, ", ".join(splits)))
    NOTES.append("fig3: split == matched_split == '%s' (splits present: %s)"
                 % (pick, ", ".join(splits)))

    before = len(sub)
    sub = sub.drop_duplicates(subset=["correction"], keep="first")
    NOTES.append("fig3: deduplicated %d duplicate correction row(s); %d "
                 "correction(s) plotted" % (before - len(sub), len(sub)))
    # Ties at 100.0 exist, so break them on the name to stay deterministic.
    sub = sub.sort_values(["_matched", "correction"]).reset_index(drop=True)

    def pretty(row):
        name = str(row["correction"]).replace("_", " ")
        role = str(row["role"]).strip().lower()
        return name + ("\n(control)" if role and role != "correction" else "")

    labels = [pretty(r) for _, r in sub.iterrows()]
    y = list(range(len(sub)))

    fig, ax = plt.subplots(figsize=F3_SIZE)
    CHANCE = 50.0
    XLO, XHI = 46.0, 103.0
    lo = min(sub["_matched"].min(), sub["_full"].min())
    if lo < XLO + 6.0:                     # keep room for a left-hand label
        XLO = lo - 6.0
    ax.set_xlim(XLO, XHI)
    span = XHI - XLO

    ax.axvline(CHANCE, color=GREY, linestyle=(0, (2, 2)), linewidth=0.8, zorder=1)
    ax.annotate("chance (%g)" % CHANCE, xy=(CHANCE, len(sub) - 0.55),
                xytext=(2, 0), textcoords="offset points",
                ha="left", va="center", fontsize=VAL_FS, color=GREY)

    for yy, (_, r) in zip(y, sub.iterrows()):
        a, b = float(r["_full"]), float(r["_matched"])
        ax.plot([a, b], [yy, yy], color=GREY, linewidth=1.4,
                solid_capstyle="round", zorder=2)
        # Square drawn first, circle last and smaller: where the two scores
        # coincide the circle nests inside the square instead of vanishing.
        ax.plot([b], [yy], marker="s", markersize=5.0,
                markerfacecolor="white", markeredgecolor=ORANGE,
                markeredgewidth=1.2, zorder=4)
        ax.plot([a], [yy], marker="o", markersize=3.2, color=BLUE,
                markeredgecolor=INK, markeredgewidth=0.3, zorder=5)
        # Value labels beside each dot. When the pair is too close to label
        # separately, one combined "full / matched" label goes to their left,
        # where those rows have no ink and the axis has room.
        if abs(a - b) < 0.035 * span:
            ax.annotate("%.2f / %.2f" % (a, b), xy=(min(a, b), yy),
                        xytext=(-LBL_PAD - 2, 0), textcoords="offset points",
                        ha="right", va="center", fontsize=VAL_FS, color=INK)
        else:
            ax.annotate("%.2f" % min(a, b), xy=(min(a, b), yy),
                        xytext=(-LBL_PAD - 1, 0), textcoords="offset points",
                        ha="right", va="center", fontsize=VAL_FS, color=INK)
            ax.annotate("%.2f" % max(a, b), xy=(max(a, b), yy),
                        xytext=(LBL_PAD + 1, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=VAL_FS, color=INK)

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_ylim(-0.6, len(sub) - 0.4)
    ax.set_xticks([50, 60, 70, 80, 90, 100])
    ax.set_xlabel("Score (%)")
    ax.xaxis.grid(True, linewidth=0.4, color="#DDDDDD", zorder=0)
    ax.set_axisbelow(True)
    despine(ax)
    ax.legend(handles=[
        Line2D([], [], marker="o", color="none", markerfacecolor=BLUE,
               markeredgecolor=INK, markeredgewidth=0.3, markersize=3.2,
               label="Full-sample accuracy"),
        Line2D([], [], marker="s", color="none", markerfacecolor="white",
               markeredgecolor=ORANGE, markeredgewidth=1.2, markersize=5.0,
               label="Matched balanced acc."),
    ], loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False,
        handlelength=1.0, columnspacing=1.2, borderpad=0.0, handletextpad=0.4)
    return finish(fig, "fig3_correction_audit.pdf", F3_SIZE)


def main():
    # Validate every input before drawing anything: a failing run must not
    # leave fresh and stale figures mixed together in figures/.
    frames = [(figure1, load(F1_SRC, F1_NEED), F1_SIZE),
              (figure2, load(F2_SRC, F2_NEED), F2_SIZE),
              (figure3, load(F3_SRC, F3_NEED), F3_SIZE)]
    out = [(fn(df), size) for fn, df, size in frames]

    print("\n-- column scale decisions (one per column, whole column) --")
    for src, col, scale, why in SCALE_LOG:
        print("  %-20s %-20s x%-5g %s" % (src, col, scale, why))
    print("\n-- row selection / notes --")
    for note in NOTES:
        print("  " + note)
    print("\n-- page size (pt), target vs actual --")
    for path, size in out:
        try:
            from pypdf import PdfReader
            box = PdfReader(path).pages[0].mediabox
            got = "%.1f x %.1f" % (float(box.width), float(box.height))
        except Exception:
            got = "(install pypdf to verify)"
        print("  %-28s target %.1f x %.1f   actual %s"
              % (os.path.basename(path), size[0] * 72, size[1] * 72, got))


if __name__ == "__main__":
    main()
