"""Paths, seeds and feature groups for the PhiUSIIL overlap audit."""
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESEARCH_ROOT = os.path.join(REPO_ROOT, "research")

DATASET_PATH = "data/PhiUSIIL_Phishing_URL_Dataset.csv"
SEEDS = [0, 1, 2, 3, 4]
TEST_SIZE = 0.2
MIN_MINORITY = 200          # below this, a subset is underpowered

RESULTS_DIR = os.path.join(RESEARCH_ROOT, "results")
MANIFESTS_DIR = os.path.join(RESEARCH_ROOT, "manifests")
FIGURES_DIR = os.path.join(RESEARCH_ROOT, "figures")
EXTERNAL_DIR = os.path.join(RESEARCH_ROOT, "data", "external")

# Verified against the UCI release (id 967). Do not alter without checking.
LABEL_DERIVED = ["URLSimilarityIndex", "TLDLegitimateProb", "URLCharProb",
                 "URLTitleMatchScore", "DomainTitleMatchScore"]

CONTENT = ["LineOfCode", "LargestLineLength", "HasTitle", "HasFavicon", "Robots",
           "IsResponsive", "NoOfURLRedirect", "NoOfSelfRedirect", "HasDescription",
           "NoOfPopup", "NoOfiFrame", "HasExternalFormSubmit", "HasSocialNet",
           "HasSubmitButton", "HasHiddenFields", "HasPasswordField", "Bank", "Pay",
           "Crypto", "HasCopyrightInfo", "NoOfImage", "NoOfCSS", "NoOfJS",
           "NoOfSelfRef", "NoOfEmptyRef", "NoOfExternalRef"]

NON_FEATURE = ("FILENAME", "URL", "Domain", "TLD", "Title", "label", "reg")

EXPECTED_SIZES = {"all": 50, "no_leak": 45, "url_only": 19}

# Rate metrics scanned by the E5 perfect-cell diagnostic (counts excluded).
PANEL_SCAN = ["acc", "bal_acc", "precision", "recall", "f1", "roc_auc",
              "pr_auc", "phish_precision", "phish_recall"]

# label semantics in this dataset: 1 = legitimate, 0 = phishing
LEGIT, PHISH = 1, 0


def feature_sets(df):
    """Resolve the three feature sets from a loaded dataframe.

    Raises ValueError if the resolved sizes differ from the verified counts.
    """
    import pandas.api.types as ptypes

    allf = [c for c in df.columns
            if c not in NON_FEATURE and ptypes.is_numeric_dtype(df[c])]
    no_leak = [c for c in allf if c not in LABEL_DERIVED]
    url_only = [c for c in no_leak if c not in CONTENT]
    sets = {"all": allf, "no_leak": no_leak, "url_only": url_only}
    got = {k: len(v) for k, v in sets.items()}
    if got != EXPECTED_SIZES:
        raise ValueError(
            "feature set sizes %r do not match verified %r" % (got, EXPECTED_SIZES))
    return sets
