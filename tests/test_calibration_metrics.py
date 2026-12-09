"""T-10: ECE example = 0.108, Brier example = 0.295."""
import numpy as np
import pytest

from codeverdict.calibration.metrics import brier, ece, reliability_bins


def _ece_example():
    # 40 alerts at 0.92 (28 real), 40 at 0.50 (18 real), 20 at 0.10 (2 real)
    p = [0.92] * 40 + [0.50] * 40 + [0.10] * 20
    y = [1] * 28 + [0] * 12 + [1] * 18 + [0] * 22 + [1] * 2 + [0] * 18
    return np.array(p), np.array(y)


def test_T10_ece_example():
    p, y = _ece_example()
    assert ece(p, y) == pytest.approx(0.108, abs=1e-9)


def test_T10_brier_example():
    assert brier([0.9, 0.3, 0.2, 0.8], [1, 1, 0, 0]) == pytest.approx(0.295, abs=1e-9)


def test_perfect_and_constant_scores():
    assert ece([1, 1, 0, 0], [1, 1, 0, 0]) == 0.0
    assert brier([0.5] * 4, [1, 0, 1, 0]) == pytest.approx(0.25)


def test_reliability_bins_counts():
    p, y = _ece_example()
    rows = reliability_bins(p, y)
    assert sum(r["count"] for r in rows) == 100
    assert [r["count"] for r in rows] == [20, 40, 40]