"""Confidence-quality metrics (pack sections 5.9 and 8.5).

ECE   = weighted average |mean confidence - accuracy| over equal-width bins.
Brier = mean of (p - outcome)^2.  0 is perfect; always answering 0.5 gives 0.25.
"""
import numpy as np


def _bin_index(p, bins):
    edges = np.linspace(0.0, 1.0, bins + 1)
    return np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)


def ece(p, y, bins=10):
    p, y = np.asarray(p, float), np.asarray(y, float)
    idx = _bin_index(p, bins)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(total)


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def reliability_bins(p, y, bins=10):
    """One row per non-empty bin: low, high, count, mean confidence, accuracy."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    idx = _bin_index(p, bins)
    rows = []
    for b in range(bins):
        m = idx == b
        if m.any():
            rows.append({"low": round(b / bins, 2), "high": round((b + 1) / bins, 2),
                         "count": int(m.sum()),
                         "mean_confidence": round(float(p[m].mean()), 4),
                         "accuracy": round(float(y[m].mean()), 4)})
    return rows