"""Hill-climb D-HC-13 (block RS; D215, D216): model.leak_runoff. step (default): a mirror lever's start leakage gets through in full until
its grandfather window (leak_window_q: ally.leakage.window_q) ends, then not at all, the step in which the window ends letting through
the share of the step inside it; exponential (variant leak_runoff_exponential, the rule before): 1 - leak x exp(-t / leak_decay_q).
The per-draw code (china.simulate) and the batch (bchina) agree draw for draw under both (tests/test_batch_china.py, the default and
robustness leak_runoff_exponential); C-A's own layer has no run-off under either (tests/test_cert.py)."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]


def _after_hb(cfg):
    """The variants of block HB's chain step and every step after it (hill-climb MT's rule steps and D-HC-42's values follow HB's)."""
    chain = cfg["phase8b"]["chain"]
    return tuple(dict.fromkeys(st["variant"] for st in chain[[st["step"] for st in chain].index("hbm binding headroom") :]))


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _bite(c, c_A, **over):
    """The batch cut machinery's bite on NL's tools (one draw at the central values, with `over`), and the step's quarters since the
    lever's start."""
    _, table, grid = _setup()
    p = values(table, over)
    cuts = bchina._Cuts(p, c, grid, c_A, 1)
    on = cuts.win("NL")[0] if np.ndim(cuts.win("NL")) == 2 else cuts.win("NL")
    since = np.maximum(0, np.cumsum(on) - 1) * grid.dt_q
    return np.asarray(cuts.bite("tool", "NL"))[0], on, since


NL_ONLY = {
    "US": 0,
    "NL": 1,
    "JP": 0,
    "sunset": False,
    "leak:NL": "ally.leakage.NL",
    "lag:NL": 0.0,
    "leak_decay_q": "ally.leakage.decay_q",
    "leak_window_q": "ally.leakage.window_q",
    "cert_scenario": "legacy",
    "realloc": "none",
}


def test_switch_variant_robustness_and_chains():
    c6, table, _ = _setup()
    assert c6["model"]["leak_runoff"] == "step"
    assert c6["variants"]["leak_runoff_exponential"] == {"leak_runoff": "exponential"}
    assert "leak_runoff_exponential" in c6["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "leak_runoff_exponential" in plan["robustness_rule"]["specs"]
    # every earlier chain step runs the rule before, so each keeps reproducing its run; D-HC-13's step runs on chain8b_rs (block TS's
    # split at its rule before), block TS's on chain8b_ts (block MG's split at its rule before) and block MG's on chain8b_mg (block DY's
    # split, the chain's last step, at its rule before)
    for k in (
        k
        for k in c6["variants"]
        if k.startswith(("chain7_", "chain8_", "chain8b_"))
        and k not in ("chain8b_rs", "chain8b_ts", "chain8b_mg", "chain8b_dy", "chain8b_fix051", "chain8b_so", "chain8b_cs") + _after_hb(c6)
    ):
        assert variant_cfg(c6, k)["model"]["leak_runoff"] == "exponential", k
    assert variant_cfg(c6, "chain8b_rs")["model"]["leak_runoff"] == "step"
    assert {"step": "D-HC-13", "variant": "chain8b_rs", "changes": ["D-HC-13"]} in c6["phase8b"]["chain"]
    # the window row: drawn, with the ally group, and carried by every mirror scenario that carries a decay
    assert [float(table.loc["ally.leakage.window_q", k]) for k in ("value_low", "value_central", "value_high")] == [1.0, 1.3, 4.0]
    assert "ally.leakage.window_q" in c6["stochastic"]["common"]["ally"]["up"]
    for block in ("phase4", "phase5", "phase6"):
        for a, c_A in phase2.specs(dict(c6, phase2=c6[block]))[0].items():
            if "leak_decay_q" in c_A:
                assert c_A["leak_window_q"] == "ally.leakage.window_q", (block, a)


@pytest.mark.parametrize("window", [0.0, 0.5, 1.0, 1.3, 2.0, 4.0])
def test_step_bite_is_one_minus_leak_inside_the_window_and_one_after(window):
    c6, _, grid = _setup()
    b, on, since = _bite(c6, NL_ONLY, **{"ally.leakage.window_q": window})
    leak = values(_setup()[1])["ally.leakage.NL"]
    dt = grid.dt_q
    inside, after = on & (since + dt <= window), on & (since >= window)
    assert inside.sum() == int(window // dt) and after.any()
    assert np.array_equal(b[inside], np.full(inside.sum(), 1 - leak))
    assert np.array_equal(b[after], np.ones(after.sum()))
    edge = on & ~inside & ~after  # the step the window ends in: its share inside
    assert np.allclose(b[edge], 1 - leak * (window - since[edge]) / dt, rtol=0, atol=1e-15)
    # the decay row is not read under step
    assert np.array_equal(b, _bite(c6, NL_ONLY, **{"ally.leakage.window_q": window, "ally.leakage.decay_q": 0.3})[0])


@pytest.mark.parametrize("decay", [0.5, 2.0, 20.0])
def test_exponential_is_the_rule_before(decay):
    c6, table, _ = _setup()
    ex = variant_cfg(c6, "leak_runoff_exponential")
    b, on, since = _bite(ex, NL_ONLY, **{"ally.leakage.decay_q": decay})
    leak = values(table)["ally.leakage.NL"]
    assert np.array_equal(b[on], (1 - leak * np.exp(-since / max(decay, 1e-12)))[on])
    # the window row is not read under exponential
    assert np.array_equal(b, _bite(ex, NL_ONLY, **{"ally.leakage.decay_q": decay, "ally.leakage.window_q": 0.2})[0])


def _run(c, c_A, **over):
    _, table, grid = _setup()
    p = values(table, over)
    return china.simulate(p, c, grid, c_A, base=china.simulate(p, c, grid))


def test_limits_per_draw():
    """china.simulate on the S. 4281 mirror scenario (M, every ally, the default certification): a window of 0 cuts in full from the
    start, as no leakage does; a window longer than the horizon lets the start share through throughout, as the exponential with no
    decay; the exponential reads the decay row and not the window row, the step the reverse."""
    c6, _, _ = _setup()
    M = phase2.specs(c6)[0]["M"]
    ex = variant_cfg(c6, "leak_runoff_exponential")
    zero = {k: 0.0 for k in ("ally.leakage.NL", "ally.leakage.JP", "ally.leakage.KR", "ally.imposed_extra.NL", "ally.imposed_extra.JP")}
    a, b = _run(c6, M, **{"ally.leakage.window_q": 0.0}), _run(ex, M, **zero)
    assert np.array_equal(a["C"], b["C"])
    a, b = _run(c6, M, **{"ally.leakage.window_q": 1e9}), _run(ex, M, **{"ally.leakage.decay_q": 1e15})
    assert np.allclose(a["C"], b["C"], rtol=1e-12, atol=0)
    assert np.array_equal(_run(ex, M)["C"], _run(ex, M, **{"ally.leakage.window_q": 3.0})["C"])
    assert np.array_equal(_run(c6, M)["C"], _run(c6, M, **{"ally.leakage.decay_q": 7.0})["C"])
    assert not np.array_equal(_run(c6, M)["C"], _run(ex, M)["C"])  # the two rules differ at the centrals
