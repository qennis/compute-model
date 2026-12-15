"""BUG-03 (audit 2026-12-08; D-RS-AUD-01): bwest._Pairwise sums at most 128 terms, so a sub-stepped grid (steps_per_quarter 4: a 40-quarter
hardware life is 160 steps) crashed inside it while bwest.supports said True. supports now refuses any grid other than the
quarterly one (the only grid the canonical run and grid.build use), so bseries falls back to west.simulate and a direct
bwest.simulate call fails on the supports assertion, not deep in the plan."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from model import batch, bwest
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]


def _cfg(spq=None):
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    if spq is not None:
        cfg["horizon"] = dict(cfg["horizon"], steps_per_quarter=spq)
    return cfg


def test_the_canonical_grid_is_quarterly_and_supported():
    cfg = _cfg()
    assert int(cfg["horizon"].get("steps_per_quarter", 1)) == 1
    assert bwest.supports(cfg)


@pytest.mark.parametrize("spq", [2, 4, 6])
def test_sub_stepped_grids_are_refused(spq):
    assert not bwest.supports(_cfg(spq))


def test_simulate_at_four_steps_fails_on_supports_not_in_pairwise():
    cfg = _cfg(4)
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    names, X = sample(table, 2, 1, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    with pytest.raises(AssertionError, match="not supported"):
        bwest.simulate(P, cfg, make_grid(cfg["horizon"]))
