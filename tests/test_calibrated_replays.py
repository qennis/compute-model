"""The batched YMTC replays (perf plan 2026-10-29, items 2 and 12) give what the per-draw replays gave, column for column: the
reference below is the code before the change (EPISODES['ymtc'].simulate on scenarios.run_scenarios, China and West, draw by draw)."""

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.validation import calibrated as c
from pipeline.validation.episodes import EPISODES, YMTC

N = 50


def _old_simulate(p, ctx):
    """YMTC.simulate as it was: every scenario of run_scenarios, the West included."""
    from model.scenarios import run_scenarios

    table, cfg, grid = ctx
    res = run_scenarios(p, cfg, grid)
    qs = grid.quarter_steps
    base = res["0"]["china"]["chip_rate"][qs]
    out = res["US_only"]["china"]["chip_rate"][qs]
    vs_base, vs_start = out / np.maximum(base, 1e-12), out / max(base[0], 1e-12)
    out_ = dict(year1_loss=float(1 - vs_base[4]), collapse=float(vs_start.min() < 0.5), dip=float(vs_start.min() < 0.98), min_vs_start=float(vs_start.min()))
    return out_ | YMTC.held_out_quantities(res, qs, base, vs_start, vs_base)


def _old_replay(spec, bottleneck, pre_ymtc, n):
    """calibrated._replay as it was."""
    from model.core import make_grid, values

    ymtc = yaml.safe_load(open(c.ROOT / EPISODES["ymtc"].config))
    toy = yaml.safe_load(open(c.ROOT / "configs" / "toy.yaml"))
    cfg = c.spec_cfg(ymtc, toy, spec, bottleneck)
    table = c._table(pre_ymtc)
    names, X = c.draws_for(cfg, pre_ymtc, n)
    ctx = (table, cfg, make_grid(cfg["horizon"]))
    fi = names.index(c.FACTOR)
    rows, status = [], "ok"
    try:
        for i in range(n):
            r = _old_simulate(values(table, dict(zip(names, X[i]))), ctx)
            rows.append(dict(draw=i, factor=float(X[i, fi]), year1_loss=r["year1_loss"], min_vs_start=r["min_vs_start"]))
    except Exception as e:
        rows, status = [], f"replay failed: {type(e).__name__}: {e}"[:200]
    d = pd.DataFrame(rows, columns=["draw", "factor", "year1_loss", "min_vs_start"])
    return d.assign(spec=spec, bottleneck_mode=bottleneck, pre_ymtc=pre_ymtc, status=status)


def _same(new: pd.DataFrame, old: pd.DataFrame):
    assert list(new.columns) == list(old.columns)
    for col in old.columns:
        assert new[col].dtype == old[col].dtype, col
        a, b = new[col].to_numpy(), old[col].to_numpy()
        if a.dtype.kind == "f":
            assert np.array_equal(a, b, equal_nan=True), col  # bit for bit (NaN equal to NaN)
        else:
            assert (a == b).all(), col


# the default under each bottleneck rule; plan specs with YMTC variants of their own (spec_v1, no_leak) and toy ones (tool_vendors_lever,
# esc_origin_lever, service_all_vendors); the pre-D056 table; eta_vintage, a YMTC variant the batch twin does not run (the per-draw path)
CASES = [
    ("default", "min", True),
    ("default", "ces", True),
    ("default", "yield", True),
    ("spec_v1", "yield", True),
    ("no_leak", "ces", True),
    ("tool_vendors_lever", "min", True),
    ("esc_origin_lever", "min", True),
    ("service_all_vendors", "ces", True),
    ("default", "min", False),
    ("eta_vintage", "min", True),
]


@pytest.mark.parametrize("spec,bottleneck,pre", CASES)
def test_the_batched_replay_is_the_per_draw_replay(spec, bottleneck, pre):
    new = c._replay((spec, bottleneck, pre, N))
    old = _old_replay(spec, bottleneck, pre, N)
    assert (old.status == "ok").all() and len(old) == N
    _same(new, old)


def test_the_batch_path_runs_where_the_twin_does_and_falls_back_where_not():
    assert c._replay_batch("default", "min", True, 5) is not None
    assert c._replay_batch("eta_vintage", "min", True, 5) is None


def test_a_batch_run_that_raises_falls_back_to_the_per_draw_replay(monkeypatch):
    import model.bchina

    def boom(*a, **k):
        raise ValueError("batch")

    monkeypatch.setattr(model.bchina, "simulate", boom)
    _same(c._replay(("default", "min", True, 4)), _old_replay("default", "min", True, 4))


def test_a_replay_that_fails_is_flagged_as_before(monkeypatch):
    import model.china

    def boom(*a, **k):
        raise ValueError("no such group")

    monkeypatch.setattr(model.china, "simulate", boom)
    new, old = c._replay(("eta_vintage", "min", True, 3)), _old_replay("eta_vintage", "min", True, 3)
    assert len(new) == len(old) == 0
    _same(new, old)


def test_the_episode_without_the_west_runs_gives_the_same_observables():
    ep = EPISODES["ymtc"]
    ctx = ep.setup()
    from model.core import values

    names, X = ep.draws(8)
    for i in range(8):
        p = values(ctx[0], dict(zip(names, X[i])))
        new, old = ep.simulate(p, ctx), _old_simulate(p, ctx)
        assert new.keys() == old.keys()
        assert all(new[k] == old[k] or (np.isnan(new[k]) and np.isnan(old[k])) for k in old), i
