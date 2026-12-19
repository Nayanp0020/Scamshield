import numpy as np
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score, roc_curve


def fpr_at_recall(y, s, target=0.95):
    """Lowest false-positive rate reachable while catching at least `target` of the scams."""
    fpr, tpr, _ = roc_curve(y, s)
    ok = np.where(tpr >= target)[0]
    return float(fpr[ok[0]]) if len(ok) else 1.0


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))


def summarize(y, s, thr=0.5):
    y = np.asarray(y); s = np.asarray(s)
    pred = (s >= thr).astype(int)
    neg = (y == 0).sum()
    fp = int(((pred == 1) & (y == 0)).sum())
    out = {
        "n": int(len(y)), "n_scam": int(y.sum()),
        "pr_auc": float(average_precision_score(y, s)),
        "roc_auc": float(roc_auc_score(y, s)) if len(set(y)) > 1 else float("nan"),
        "fpr_at_95recall": fpr_at_recall(y, s, 0.95),
        "precision@thr": float(precision_score(y, pred, zero_division=0)),
        "recall@thr": float(recall_score(y, pred, zero_division=0)),
        "fpr@thr": float(fp / neg) if neg else float("nan"),
    }
    return out
