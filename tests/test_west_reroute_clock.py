"""model.west_reroute (D360, W2-10; D-HC-88): the rerouting clock. clock (the default): the share of a cut that still arrives
through third countries ramps in, R_j(w) = clip((w - west.<j>.reroute_lag_q) / max(west.<j>.reroute_q, 1e-6), 0, 1), w the quarters
since the cut at the step's midpoint (west.reroute_clock; the toolmakers' parts form plus a lag). instant (variant
west_reroute_instant): the rule before, the full share from the cut's first step. Bars (D360): the batch equals the per-draw path;
instant is the rule before bit for bit; a lag of 0 and a ramp of 0 give the instant rule; the v4 twin (1 - reach) is not gated."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from model import batch, bwest, phase2, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]
CLOCKED = ("tungsten", "inp", "hf", "wf6", "neon", "electronics", "ai_board", "optics_module")
TEXTS = ("C1", "C2", "TAI", "R4", "TC")
N = 8


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    cfg["model"]["west_case_texts"] = "on"  # D333: C1 and C2 need it (as the article's cells run them)
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    names, X = sample(table, N, 1, *sampling_args(cfg))
    pc = cfg["phase6"]
    raw = {**pc["retaliation"], **(pc.get("retaliation_c") or {})}
    _, ret, _ = phase2.specs(dict(cfg, phase2=dict(pc, retaliation=raw)))
    return cfg, batch.values_batch(table, names, X), ret, make_grid(cfg["horizon"])


def mode(cfg, m):
    return cfg | {"model": cfg["model"] | {"west_reroute": m}}


def zero_clock(P):
    """The clock rows at a lag of 0 and a ramp of 0 (R = 1 from the first step)."""
    return P | {f"west.{j}.{k}": np.zeros_like(np.asarray(P[f"west.{j}.{k}"], dtype=float)) for j in CLOCKED for k in ("reroute_lag_q", "reroute_q")}


def differ(a, b, path=""):
    """The leaves of two outputs (dicts of arrays) that are not equal bit for bit (NaN equals NaN)."""
    if isinstance(a, dict):
        return [x for k in a if k not in ("_P", "_flags") for x in differ(a[k], b.get(k), f"{path}.{k}")] + [
            f"{path}.{k}: only in one" for k in b if k not in a
        ]
    try:
        x, y = np.asarray(a), np.asarray(b)
        ok = x.shape == y.shape and (np.array_equal(x, y, equal_nan=True) if x.dtype.kind in "fc" else np.array_equal(x, y))
    except (TypeError, ValueError):
        ok = a == b
    return [] if ok else [path]


def test_the_default_is_the_clock_and_instant_is_the_named_variant():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    assert cfg["model"]["west_reroute"] == "clock"
    assert cfg["variants"]["west_reroute_instant"] == {"west_reroute": "instant"}
    assert cfg["variants"]["west_reroute_clock"] == {"west_reroute": "clock"}
    # every historical chain step runs the rule before (D360), so the chains reproduce the runs made before it
    steps = [n for n in cfg["variants"] if n.startswith(("chain7_", "chain8_", "chain8b_"))]
    assert len(steps) == 70 and all(cfg["variants"][n]["west_reroute"] == "instant" for n in steps)


def test_the_clock_form_at_the_centrals():
    """lag 1, ramp 2 (the bulk class's centrals): at the steps' midpoints 0.5, 1.5, 2.5, 3.5 quarters R = 0, 0.25, 0.75, 1."""
    grid = SimpleNamespace(dt_q=1.0)
    cfg = {"model": {"west_reroute": "clock", "west_v4": []}}
    row = {"west.neon.reroute_lag_q": 1.0, "west.neon.reroute_q": 2.0}.get
    R = west.reroute_clock(cfg, ["neon", "magnet"], row, grid, 2, 7)
    assert list(R) == ["neon"]  # an input with no clock rows is not gated
    assert np.array_equal(R["neon"], [0, 0, 0, 0.25, 0.75, 1, 1])
    assert west.reroute_clock(mode(cfg, "instant"), ["neon"], row, grid, 2, 7) is None
    assert west.reroute_clock({"model": {}}, ["neon"], row, grid, 2, 7) is None  # no key: the rule before


def test_the_v4_twin_is_not_gated(setup):
    """west.optics_module.reroute.v4 is 1 - reach (supply never interrupted): read from the twin, the row takes no clock."""
    cfg, P, _, grid = setup
    row = lambda k: P.get(k)  # noqa: E731
    with_twin = west.reroute_clock(cfg, list(CLOCKED), row, grid, np.zeros(N, dtype=int), grid.n)
    assert "optics" in cfg["model"]["west_v4"] and "optics_module" not in with_twin
    base_row = west.reroute_clock(cfg | {"model": cfg["model"] | {"west_v4": []}}, list(CLOCKED), row, grid, np.zeros(N, dtype=int), grid.n)
    assert "optics_module" in base_row and set(base_row) == set(CLOCKED)


def test_batch_equals_per_draw(setup):
    cfg, P, ret, grid = setup
    assert bwest.supports(cfg)
    bb = bwest.simulate(P, cfg, grid)
    bases = [west.simulate(batch.draw(P, i), cfg, grid) for i in range(N)]
    assert batch.compare(bb, bases) == []
    for name in TEXTS:
        sb = bwest.simulate(P, cfg, grid, ret[name], base=bb)
        assert batch.compare(sb, [west.simulate(batch.draw(P, i), cfg, grid, ret[name], base=bases[i]) for i in range(N)]) == [], name


def test_instant_is_the_rule_before_and_a_zero_clock_is_instant(setup):
    """instant takes the old line (c x (1 - reroute)) for every input; the clock at lag 0 and ramp 0 has R = 1 from the first step, so
    it gives the same numbers bit for bit, per draw and in the batch."""
    cfg, P, ret, grid = setup
    inst, P0 = mode(cfg, "instant"), zero_clock(P)
    for name in TEXTS:
        b_i, b_0 = bwest.simulate(P, inst, grid), bwest.simulate(P0, cfg, grid)
        s_i, s_0 = bwest.simulate(P, inst, grid, ret[name], base=b_i), bwest.simulate(P0, cfg, grid, ret[name], base=b_0)
        assert differ(s_0, s_i) == [] and differ(b_0, b_i) == [], name
        p, p0 = batch.draw(P, 0), batch.draw(P0, 0)
        w_i, w_0 = west.simulate(p, inst, grid), west.simulate(p0, cfg, grid)
        assert batch.compare(west.simulate(p0, cfg, grid, ret[name], base=w_0), [west.simulate(p, inst, grid, ret[name], base=w_i)]) == [], name


def test_the_clock_lets_more_of_the_cut_through_early(setup):
    """Rerouting that ramps in leaves more of the cut in force early on: the West's compute under C2 is never above the instant rule's
    in the first quarters after the cut, and below it in some draw."""
    cfg, P, ret, grid = setup
    out = {}
    for m in ("clock", "instant"):
        c = mode(cfg, m)
        out[m] = np.asarray(bwest.simulate(P, c, grid, ret["C2"], base=bwest.simulate(P, c, grid))["C"])
    early = slice(0, 8 * grid.spq)
    diff = out["clock"][..., early] - out["instant"][..., early] if out["clock"].shape[-1] == grid.n else out["clock"][early] - out["instant"][early]
    assert (diff <= 1e-9 * np.abs(out["instant"]).max()).all() and (diff < 0).any()
