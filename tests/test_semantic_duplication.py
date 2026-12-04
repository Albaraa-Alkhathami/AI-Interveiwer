"""Semantic duplication: star rule versus union-find, on synthetic vectors."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import measure_semantic_duplication as msd  # noqa: E402


def unit(x: float, y: float) -> np.ndarray:
    v = np.array([x, y], dtype=np.float32)
    return v / np.linalg.norm(v)


def vectors(*angles: float) -> np.ndarray:
    """Unit vectors on the plane, so each cosine is the cosine of a known angle."""
    return np.array([unit(np.cos(a), np.sin(a)) for a in angles], dtype=np.float32)


def test_scan_ignores_the_row_itself_and_records_each_pair_once():
    v = vectors(0.0, 0.0, np.pi / 2)  # 0 and 1 identical, 2 orthogonal
    nearest, left, right, sims = msd.scan(v, 0.9)
    assert nearest[0] == pytest.approx(1.0, abs=1e-6), "a row's nearest neighbour is not itself"
    assert nearest[2] == pytest.approx(0.0, abs=1e-6)
    assert [(int(i), int(j)) for i, j in zip(left, right)] == [(0, 1)], "each pair once"


def test_star_rule_keeps_the_first_of_a_duplicate_group():
    v = vectors(0.0, 0.0, 0.0)
    _, left, right, sims = msd.scan(v, 0.9)
    assert msd.star_rule(3, left, right, sims, 0.9).tolist() == [True, False, False]


def test_union_find_chains_where_the_star_rule_does_not():
    """B sits between A and C at 0.707: one group of three, but only B is redundant."""
    v = np.array([unit(1, 0), unit(1, 1), unit(0, 1)], dtype=np.float32)
    _, left, right, sims = msd.scan(v, 0.5)
    assert msd.components(3, left, right, sims, 0.7) == [3], "B links A and C"
    assert int((~msd.star_rule(3, left, right, sims, 0.7)).sum()) == 1, \
        "A stands; C is only 0.0 from A, not within 0.7 of the kept row"


def test_measure_reports_the_threshold_table():
    # 0 and 1 identical; 2 at 25 degrees, cosine 0.906 to both
    v = vectors(0.0, 0.0, np.radians(25))
    stats = msd.measure(v, thresholds=(0.8, 0.99))
    assert stats["rows"] == 3
    loose, strict = stats["thresholds"]
    assert loose["pairs"] == 3 and loose["star_rule_deletable"] == 2
    assert loose["groups"] == 1 and loose["rows_in_groups"] == 3
    assert strict["pairs"] == 1 and strict["star_rule_deletable"] == 1
    assert stats["nearest"]["max"] == pytest.approx(1.0, abs=1e-5)
