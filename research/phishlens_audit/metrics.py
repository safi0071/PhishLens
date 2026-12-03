"""The full metric panel. label 1 = legitimate, label 0 = phishing."""
import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score,
                             balanced_accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)

from .config import PHISH

PANEL_KEYS = ["acc", "bal_acc", "precision", "recall", "f1", "roc_auc", "pr_auc",
              "phish_precision", "phish_recall", "tn", "fp", "fn", "tp"]


def panel(y_true, y_pred, y_score):
    """y_score is P(label == 1), i.e. P(legitimate)."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    try:
        roc = roc_auc_score(y_true, y_score)
    except ValueError:
        roc = float("nan")
    try:
        # PR-AUC for the phishing class: score is P(phishing) = 1 - P(legit)
        pr = average_precision_score((y_true == PHISH).astype(int),
                                     1.0 - np.asarray(y_score))
    except ValueError:
        pr = float("nan")
    return {
        "acc": accuracy_score(y_true, y_pred),
        "bal_acc": balanced_accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, pos_label=1, zero_division=0),
        "recall": recall_score(y_true, y_pred, pos_label=1, zero_division=0),
        "f1": f1_score(y_true, y_pred, pos_label=1, zero_division=0),
        "roc_auc": roc,
        "pr_auc": pr,
        "phish_precision": precision_score(y_true, y_pred, pos_label=PHISH,
                                           zero_division=0),
        "phish_recall": recall_score(y_true, y_pred, pos_label=PHISH,
                                     zero_division=0),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
