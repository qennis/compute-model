"""The grid's China timing (D-RS-GRID-36 after D-RS-D1T-01): China's levels are start-of-quarter, so the grid's end-of-quarter cells
read step j + 1 for label j. These tests pin indices and dates, not values (D1t's rows may shift again), and fail on the old
end-of-quarter reading of D-RS-GRID-18 (end-2026 = step 0 less step 0's flows, end of 2027Q1 = step 0, end-2027 = step 3, 2027's
additions = step 0's flows + steps 0-2)."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from grid import build as b

ROOT = Path(__file__).resolve().parents[1]


def _labels():
    from model.core import make_grid

    grid = make_grid(yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())["horizon"])
    return grid, [grid.labels[s] for s in grid.quarter_steps]


def _synthetic(labels, n=3):
    """scope[:, t] = 100 + t (each step its own value); domestic flows 2**q (each set of quarters its own sum), other sources 0."""
    T = len(labels)
    scope = np.tile(100.0 + np.arange(T), (n, 1))
    added = {k: np.zeros((n, T)) for k in b.CN_FLOW_SOURCES}
    added["domestic"] = np.tile(2.0 ** np.arange(T), (n, 1))
    return scope, added


def test_model_calendar_t0_is_the_start_of_2027q1():
    grid, labels = _labels()
    assert grid.spq == 1 and labels[0] == "2027Q1" and grid.year[0] == 2027.0  # step j starts quarter j: the end of j is step j + 1
    assert b.LAST_LABEL == labels[-1]


def test_cts_china_points_pin_steps():
    _, labels = _labels()
    scope, added = _synthetic(labels)
    pts = b.china_cts_points(scope, added, labels)
    assert set(pts) == {"china|end2026_equivalent", "china|t0_2027Q1", "china|end2027", "china|added_2027"}
    np.testing.assert_array_equal(pts["china|end2026_equivalent"], 100.0)  # step 0
    np.testing.assert_array_equal(pts["china|t0_2027Q1"], 101.0)  # step 1 = end of 2027Q1
    np.testing.assert_array_equal(pts["china|end2027"], 104.0)  # step 4 = end of 2027Q4
    np.testing.assert_array_equal(pts["china|added_2027"], 1 + 2 + 4 + 8)  # flows of steps 0-3
    # the old reading (D-RS-GRID-18) gives other numbers on these arrays, so a merge that restores it fails here
    old = {"china|end2026_equivalent": 100.0 - 1, "china|t0_2027Q1": 100.0, "china|end2027": 103.0, "china|added_2027": 1 + (1 + 2 + 4)}
    assert all(not np.allclose(pts[k], v) for k, v in old.items())


def test_tier2_and_calendar_cells_read_step_j_plus_1():
    _, labels = _labels()
    assert b.CN_EOQ == 1
    assert b.cn_level_step(labels.index("2027Q4")) == 4  # tier 2's 2027Q4 cell = end-2027 = step 4
    assert b.cn_level_step(labels.index("2027Q1")) == 1  # tier 2's 2027Q1 cell = end of 2027Q1 = step 1
    assert {"2027Q1", "2027Q4"} <= set(b.CAL)
    cut = np.array([0, 2, 5])
    np.testing.assert_array_equal(b.cn_level_step(cut + 16), cut + 17)  # q<k> cells the same
    rule = b.TIER_RULE[2]
    assert "END of that quarter" in rule and "step 1" in rule and "step 4" in rule


def test_points_match_d1t_gate_dates():
    """D1t's gate (validation/restructure/d1t/gate.csv) dates t=0 at end-2026 (label 2027Q1) and step 1 at the end of 2027Q1; the CTS
    points read the same steps."""
    g = pd.read_csv(ROOT / "validation" / "restructure" / "d1t" / "gate.csv")
    _, labels = _labels()
    steps = {}
    for d in g.date.unique():
        lab = re.search(r"label (\d{4}Q\d)", d).group(1)
        if d.startswith("end-2026"):
            assert "t=0" in d
            steps["end2026"] = labels.index(lab)
        elif d.startswith("end of 2027Q1"):
            m = re.search(r"step (\d+)", d)
            assert m and int(m.group(1)) == labels.index(lab)
            steps["end2027Q1"] = labels.index(lab)
    assert steps == {"end2026": 0, "end2027Q1": 1}
    scope, added = _synthetic(labels)
    pts = b.china_cts_points(scope, added, labels)
    np.testing.assert_array_equal(pts["china|end2026_equivalent"], scope[:, steps["end2026"]])
    np.testing.assert_array_equal(pts["china|t0_2027Q1"], scope[:, steps["end2027Q1"]])
    np.testing.assert_array_equal(pts["china|end2027"], scope[:, steps["end2027Q1"] + 3])  # three quarters after the end of 2027Q1
