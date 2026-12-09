"""Binary churn metrics with churn encoded as 1."""

import numpy as np
import pandas as pd
from sklearn.metrics import (
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)


def evaluate_binary(y_true, scores, threshold=0.5):
    """Compute ranking and classification metrics at an explicit threshold."""
    scores = np.asarray(scores)
    predicted = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, predicted, labels=[0, 1]).ravel()
    return {
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "precision": float(precision_score(y_true, predicted, zero_division=0)),
        "recall": float(recall_score(y_true, predicted, zero_division=0)),
        "f1": float(f1_score(y_true, predicted, zero_division=0)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def threshold_costs(y_true, scores, false_negative_cost=5, false_positive_cost=1):
    """Evaluate a fixed threshold grid on a validation cohort."""
    target = np.asarray(y_true)
    scores = np.asarray(scores, dtype=float)
    if target.ndim != 1 or scores.shape != target.shape or not len(target):
        raise ValueError("Labels and scores must be nonempty vectors of equal length.")
    if not np.isin(target, [0, 1]).all():
        raise ValueError("Labels must be binary.")
    if not np.isfinite(scores).all() or ((scores < 0) | (scores > 1)).any():
        raise ValueError("Scores must be finite and between zero and one.")
    if not (false_negative_cost > 0 and false_positive_cost > 0):
        raise ValueError("Both error costs must be positive.")
    # Include the option to flag nobody, even if a model returns a score of 1.
    thresholds = np.append(np.linspace(0, 1, 101), np.nextafter(1.0, 2.0))
    flagged = scores[:, None] >= thresholds
    fp = (flagged & (target[:, None] == 0)).sum(axis=0)
    fn = (~flagged & (target[:, None] == 1)).sum(axis=0)
    return pd.DataFrame({
        "threshold": thresholds, "fp": fp, "fn": fn,
        "flagged": flagged.sum(axis=0),
        "cost": false_negative_cost * fn + false_positive_cost * fp,
    })
