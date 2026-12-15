"""BUG-10 (audit 2026-12-08; D-RS-AUD-01): the cores' pre-t=0 cohort weights are (1 + g dt)^-k (china.py, bchina.py, west.py, bwest.py), not
(1 + g)^(-k dt); the two agree only at dt = 1. The grid is built on the quarterly grid only: grid.build refuses any other."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import yaml

from grid import build

ROOT = Path(__file__).resolve().parents[1]
H = {"start": "2027Q1", "end": "2035Q4"}


def test_the_canonical_horizon_is_quarterly():
    h = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())["horizon"]
    assert int(h.get("steps_per_quarter", 1)) == 1
    assert build.quarterly_grid(h).spq == 1


@pytest.mark.parametrize("spq", [2, 4])
def test_grid_build_refuses_a_sub_stepped_grid(spq):
    with pytest.raises(SystemExit, match="quarterly grid only"):
        build.quarterly_grid(dict(H, steps_per_quarter=spq))


def test_the_linear_weight_is_exact_at_one_step_a_quarter():
    g, k, dt = np.array([0.0, 0.01, 0.05, 0.1, 0.2]), np.arange(40, dtype=float), 1.0
    assert np.array_equal((1 + g[:, None] * dt) ** -k, (1 + g[:, None]) ** (-k * dt))
    assert not np.allclose((1 + 0.1 * 0.25) ** -k, (1 + 0.1) ** (-k * 0.25))  # and not at dt = 0.25
