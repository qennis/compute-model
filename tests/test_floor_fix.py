"""D-RS-FLT-03 fix (1), pinned (D-RS-FLT-03c). Under model.litho_uptime_floor record, inside the floor window, the rest's wear rule
reads the litho group's rest throughput from the UNFLOORED count (the record's fabs ran on supply outside the modelled channels, so
the rest's held output wears no cut pool), while the reported out["rest"] and the AI chain keep the floored count. The three engines
agree, and a mutant that reverts the fix fails. tests/test_qv.py is separate."""

import inspect
import textwrap

import numpy as np
import pytest

from model import batch, bchina, bchina_jit, china, phase2
from tests.test_qv import FLOOR, FLOOR_Q, _hard, _P, _setup, _with

SEED, N, DRAW = 3, 12, 2  # seed 3 draw 2 of the _hard sweep: the floor holds the rest up while etch binds (D-RS-FLT-01a)


def _runs(simulate):
    """Floor on and off, draw DRAW; with the raw_rest the wear rule read at each step (china._wear_consistent wrapped)."""
    cfg, table, grid = _setup()
    on = _with(cfg, litho_uptime_floor="record")
    S = phase2.specs(cfg)[0]["M"]
    P = _hard(_P(table, cfg, N, SEED), N)
    p = batch.draw(P, DRAW)
    G = simulate.__globals__  # china's own namespace, or the mutant's copy of it
    seen, orig = {}, G["_wear_consistent"]

    def rec(groups, util, t, realloc, base, room, cap):
        seen[t] = realloc["raw_rest"][on["china"]["litho_group"]][t]
        return orig(groups, util, t, realloc, base, room, cap)

    G["_wear_consistent"] = rec
    try:
        z1 = simulate(p, on, grid, S, base=simulate(p, on, grid))
        w1 = dict(seen)
        seen.clear()
        z0 = simulate(p, cfg, grid, S, base=simulate(p, cfg, grid))
    finally:
        G["_wear_consistent"] = orig
    end = grid.cut_step(p) + grid.steps(p[FLOOR_Q])
    return dict(p=p, on=on, cfg=cfg, grid=grid, S=S, P=P, z1=z1, z0=z0, w1=w1, end=end, lg=on["china"]["litho_group"])


def _check(r):
    z1, z0, lg, end = r["z1"], r["z0"], r["lg"], r["end"]
    n, u1, u0 = z1["N"][lg]["W"], z1["U"][lg]["W"], z0["U"][lg]["W"]
    held = [t for t in range(end) if u1[t] > u0[t] + 1e-9 and abs(u1[t] - r["p"][FLOOR] * n[t]) <= 1e-9 * n[t]]
    assert held, "the floor holds no scanner up on this draw"
    stored = z1["realloc"]["raw_rest"][lg]
    for t in held:  # inside the window, where the floor binds: the wear rule reads less than the floored throughput
        assert r["w1"][t] < stored[t] * (1 - 1e-9), ("the rest's wear reads the floored count", t)
    for t in range(end, len(stored)):  # after the window: the same number
        assert r["w1"][t] == stored[t], ("after the window the wear input differs", t)
    t0 = held[0]  # first held step: every state before it is the off run's, so U_parts = the off run's U, raw_rest likewise
    assert np.isclose(r["w1"][t0], z0["realloc"]["raw_rest"][lg][t0], rtol=1e-12, atol=0), "the wear input is not the unfloored count"
    assert np.isclose(z1["wear_util"]["etch"][t0], z0["wear_util"]["etch"][t0], rtol=1e-12, atol=0), "the rest's etch wear is lifted"
    # out["rest"] keeps the floored count: min over the logic groups of the stored (floored) raw_rest over the baseline's, capped
    logic = [g for g in z1["realloc"]["raw_rest"] if g in ("litho", "etch", "track")]
    base = china.simulate(r["p"], r["on"], r["grid"])["realloc"]["raw_rest"]
    room = 1 + r["p"]["fleet.rest.headroom"]
    x = np.min([z1["realloc"]["raw_rest"][g] / np.maximum(base[g], china.EPS) for g in logic], axis=0)
    assert np.array_equal(z1["rest"], np.minimum(1.0, room * x)), "out['rest'] does not keep the floored count"
    assert z1["rest"][t0] > z0["rest"][t0] + 1e-9, "the floor does not lift the rest's reported output"


def test_the_rest_wears_on_the_unfloored_count_and_reports_the_floored_one():
    _check(_runs(china.simulate))


@pytest.mark.parametrize("jit", [False, True])
def test_the_engines_agree_under_the_floor(jit):
    if jit and not bchina_jit.ON:
        pytest.skip("numba is not installed (or MATCH_NUMBA=0)")
    cfg, table, grid = _setup()
    on = _with(cfg, litho_uptime_floor="record")
    S = phase2.specs(cfg)[0]["M"]
    P = _hard(_P(table, cfg, N, SEED), N)
    was = bchina_jit.ON
    bchina_jit.ON = jit
    try:
        z = bchina.simulate(P, on, grid, S, base=bchina.simulate(P, on, grid, full=True), full=True)
    finally:
        bchina_jit.ON = was
    p = batch.draw(P, DRAW)
    z1 = china.simulate(p, on, grid, S, base=china.simulate(p, on, grid))
    for k in ("made", "N_Z", "rest"):
        assert np.allclose(z[k][DRAW], z1[k], rtol=1e-12, atol=0), k
    for g in ("litho", "etch"):
        assert np.allclose(z["wear_util"][g][DRAW], z1["wear_util"][g], rtol=1e-12, atol=0), g


def test_a_mutant_reverting_the_fix_fails():
    src = textwrap.dedent(inspect.getsource(china.simulate))
    key = "held_rr = floor_on and"
    assert src.count(key) == 1
    ns = dict(vars(china))
    exec(compile(src.replace(key, "held_rr = False and"), china.__file__, "exec"), ns)
    with pytest.raises(AssertionError, match="the rest's wear reads the floored count"):
        _check(_runs(ns["simulate"]))
