"""D-RS-PF206-01: phase2.ranged_cut_high in a process where ensemble() set nothing (a pool worker) reads the config's own table, not a
fixed 5.49 (F5); west_core._window refuses a text with chain keys and relief keys together (F4). No value changes."""

import multiprocessing as mp

import numpy as np
import pytest
import yaml

from model import phase2, west_core
from model.core import apply_overrides, load_params, make_grid, ranged


def _cfg(name="toy"):
    return yaml.safe_load(open(f"configs/{name}.yaml"))


def _ensemble_value(cfg):
    """The value phase2.ensemble sets from the table its callers build (core.load_params + the config's overrides)."""
    t = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return ranged(t).get("scenario.cut_start_q", (0, 0, float(t.value_central["scenario.cut_start_q"])))[2]


@pytest.mark.parametrize("name", ["toy", "smic", "ymtc", "lightsrc"])
def test_table_cut_high_is_the_value_ensemble_sets(name):
    cfg = _cfg(name)
    assert phase2.table_cut_high(cfg) == _ensemble_value(cfg)


def test_the_grids_value_is_unchanged():
    """The table's high is the old fallback on the default table: K = 36 - 1 - 5 = 30 as before."""
    assert phase2.table_cut_high(_cfg()) == 5.49
    from pipeline.restructure import policy_run as pr

    assert phase2.table_cut_high(pr.lead_cfg()) == 5.49
    assert phase2.table_cut_high(_cfg("smic")) == 0.0  # a config that fixes the row: 0, where the fallback gave 5.49


def test_set_value_first_else_the_table(monkeypatch):
    cfg = _cfg("smic")
    monkeypatch.setattr(phase2, "_CUT_HIGH", {})
    assert phase2.ranged_cut_high(cfg) == 0.0
    monkeypatch.setattr(phase2, "_CUT_HIGH", {"v": 3.0})
    assert phase2.ranged_cut_high(cfg) == 3.0


def _worker(cfg):
    from model import phase2 as p2

    return dict(p2._CUT_HIGH), p2.ranged_cut_high(cfg)


@pytest.mark.parametrize("name", ["toy", "smic"])
def test_a_spawned_worker_reads_the_table(name):
    """A spawned worker has no value set (the module global is per process); it reads the config's table, as the main process's
    ensemble() would."""
    cfg = _cfg(name)
    with mp.get_context("spawn").Pool(1) as p:
        set_, got = p.apply(_worker, (cfg,))
    assert set_ == {}
    assert got == _ensemble_value(cfg)


# --- F4 ------------------------------------------------------------------------------------------------------------------------------


def _P(N):
    return {"scenario.cut_start_q": np.full(N, 2.0), "scenario.sunset_q": np.full(N, 8.0)}


RELIEF = ("end_q", "relief", "end2_q", "relief2", "relief_u", "relief_prob")  # bwest._retaliation's relief keys, pinned
CHAIN = ("cowos", "hbm:skhynix", "hbm:samsung", "hbm:micron", "wafer:n3", "wafer:n4")


def test_guard_keys_pinned():
    assert west_core.RELIEF_KEYS == RELIEF and west_core.CHAIN_KEYS == CHAIN


@pytest.mark.parametrize("relief", RELIEF)
@pytest.mark.parametrize("chain", CHAIN)
def test_window_refuses_chain_with_relief(chain, relief):
    cfg, grid = _cfg(), make_grid(_cfg()["horizon"])
    with pytest.raises(ValueError, match="chain keys"):
        west_core._window(_P(3), cfg, grid, {chain: 0.3, relief: 0.5}, 3)


def test_window_unchanged_without_relief():
    cfg = _cfg()
    grid = make_grid(cfg["horizon"])
    t = np.arange(grid.n)
    for sunset, end in ((False, grid.n), (True, 10 * grid.spq)):  # start 2, sunset 8 quarters later
        w = west_core._window(_P(3), cfg, grid, {"cowos": 0.3, "sunset": sunset}, 3)
        assert np.array_equal(w, np.broadcast_to(((t >= 2 * grid.spq) & (t < end)).astype(float), w.shape))


def test_grid_texts_never_mix_chain_and_relief():
    """Every West text the grid runs (its retaliations and its chain cuts) passes the guard."""
    from grid import build as B

    cfg, _table, _grid, lib = B.setup()
    texts = list(B.west_texts(lib, cfg, B.plan(lib, cfg)).values()) + list(B.CHAIN.values())
    assert texts
    for c_Z in texts:
        assert not ({k for k in c_Z if k in west_core.CHAIN_KEYS} and {k for k in c_Z if k in west_core.RELIEF_KEYS}), c_Z
