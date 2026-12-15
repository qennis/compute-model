"""Lens ageing on the scanner's use (model.ageing_basis pulses, D259; block PAP2): the use factor, the rule's limits, and the per-draw
and batched paths equal."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def test_use_is_one_to_the_cut_then_the_lagged_kept_uptime():
    k = np.arange(-2, 5) * 0.5
    u = china.ageing_use(np.full(7, 0.2), k, 0.5)
    assert np.allclose(u[:3], 1.0)  # before and at the cut
    assert np.allclose(u[3:], np.exp(-0.2 * 0.5 * np.arange(1, 5)))  # lagged one step
    U = china.ageing_use(np.full((2, 7), 0.2), np.vstack([k, k + 0.5]), 0.5)
    assert np.allclose(U[0], u) and np.allclose(U[1, 1:], np.exp(-0.2 * 0.5 * np.arange(0, 6)))  # its cut a step earlier


def test_ageing_rows_follow_the_flag():
    cfg, _, _ = _setup()
    assert cfg["model"]["ageing_basis"] == "pulses" and china.ageing_rows(cfg, "scanner_q1") == ("lens_ageing",)
    assert china.ageing_rows(cfg, "etch") == () and china.ageing_rows(variant_cfg(cfg, "ageing_calendar"), "scanner_q1") == ()


def _groups(p, c, grid):
    cut = lambda lever, item, kind=None: np.where(np.arange(grid.n) >= 3, 1.0, 0.0)  # noqa: E731
    return china._groups(p, china.active(c), grid, cut, first=3)


def test_pulses_age_no_faster_than_the_calendar_and_equal_it_without_lost_uptime():
    cfg, table, grid = _setup()
    names, X = sample(table, 3, 9, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    cal = variant_cfg(cfg, "ageing_calendar")
    up = [e[0] for e in cfg["china"]["subsystems"]["scanner_q1"] if e[1] == "uptime"]
    for i in range(3):
        p = batch.draw(P, i)
        a, b = _groups(p, cfg, grid)["litho"], _groups(p, cal, grid)["litho"]
        assert np.all(a["svc"]["ai"] >= b["svc"]["ai"] - 1e-12)  # less ageing, less fade
        q = dict(p)
        for s in up:  # no uptime lost, the set-up event's included
            q[f"svc.scanner_q1.{s}.drift_q"] = 0.0
        q["svc.scanner_q1.setup.hours"] = 0.0
        q["_rows"] = {**p["_rows"], **{f"svc.scanner_q1.{s}.drift_q": (0.0, 0.0, 0.0) for s in up}}
        assert np.allclose(_groups(q, cfg, grid)["litho"]["svc"]["ai"], _groups(q, cal, grid)["litho"]["svc"]["ai"], rtol=1e-12)


def test_batch_equals_per_draw():
    cfg, table, grid = _setup()
    names, X = sample(table, 3, 13, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for c in (cfg, variant_cfg(cfg, "ageing_calendar")):
        M = phase2.specs(c)[0]["M"]
        bb = bchina.simulate(P, c, grid)
        bc = bchina.simulate(P, c, grid, M, base=bb)
        for i in range(3):
            p = batch.draw(P, i)
            z = china.simulate(p, c, grid, M, base=china.simulate(p, c, grid))
            assert np.allclose(bc["C"][i], z["C"], rtol=1e-9, atol=0), i
