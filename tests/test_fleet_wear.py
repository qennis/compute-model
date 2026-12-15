"""Restructure B4w / B4a (D-RS-B4W-01, D-RS-B4A-01..05): model.fleet_wear consistent (the default since D-RS-B4A-05) / anchored
(variant fleet_wear_anchored_v1, the default from D-RS-B4A-02 to -05) / shared
(variant fleet_wear_shared, the rule before) / by_group (variant fleet_wear_by_group).

Bars (B4w's; pinned to the explicit shared variant where they read the default, since D-RS-B4A-02 moved the default off shared):
the shared and by_group variants exist; china.simulate refuses by_group; under by_group the baseline is the shared
baseline bit for bit (its rest runs at its own utilisation, the AI chain's), a scenario moves only through wear (its rest wears at the
baseline's utilisation times its own bottleneck), the kernel path equals the numpy path, and an unknown value is refused. The
byte-identical proof of shared against the commit before B4w (1728276b) is validation/restructure/b4w/OFFPROOF_SHARED.csv."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from tests.test_batch_china import _diff


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    return cfg, apply_overrides(load_params(["params"]), cfg.get("overrides")), make_grid(cfg["horizon"])


def _cfg(**m):
    cfg, _, _ = _setup()
    c = dict(cfg, phase2=cfg["phase6"])
    return dict(c, model=dict(c["model"], **m))


def _P(c, n=8, seed=17):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


def test_default_shared_and_variant():
    """B4w's bar, pinned at D-RS-B4A-02 and D-RS-B4A-05: the default is now consistent, the rules before are variants
    (fleet_wear_shared, fleet_wear_anchored_v1)."""
    cfg = _setup()[0]
    assert cfg["model"]["fleet_wear"] == "consistent"
    assert cfg["variants"]["fleet_wear_anchored_v1"] == {"fleet_wear": "anchored"}
    assert cfg["variants"]["fleet_wear_shared"] == {"fleet_wear": "shared"}
    assert cfg["variants"]["fleet_wear_by_group"] == {"fleet_wear": "by_group"}


def test_per_draw_block_refuses_and_unknown_value():
    _, table, grid = _setup()
    with pytest.raises(NotImplementedError):
        china.simulate(values(table), _cfg(fleet_wear="by_group"), grid)
    with pytest.raises(ValueError, match="fleet_wear"):
        bchina.simulate(_P(_cfg(fleet_wear="shared")), _cfg(fleet_wear="per_tool"), grid)


def test_shared_key_absent_is_the_same_run():
    _, _, grid = _setup()
    c1 = _cfg(fleet_wear="shared")  # pinned at D-RS-B4A-02: an absent key is the rule before, shared
    c0 = dict(c1, model={k: v for k, v in c1["model"].items() if k != "fleet_wear"})
    P = _P(c1)
    b0, b1 = bchina.simulate(P, c0, grid, full=True), bchina.simulate(P, c1, grid, full=True)
    assert _diff(b0, b1) == []
    spec = phase2.specs(c1)[0]["M-mix"]
    assert _diff(bchina.simulate(P, c0, grid, spec, base=b0, full=True), bchina.simulate(P, c1, grid, spec, base=b1, full=True)) == []


def test_by_group_baseline_unchanged_and_scenario_moves():
    _, _, grid = _setup()
    cs, cb = _cfg(fleet_wear="shared"), _cfg(fleet_wear="by_group")
    P = _P(cs)
    bs, bb = bchina.simulate(P, cs, grid, full=True), bchina.simulate(P, cb, grid, full=True)
    assert _diff({k: v for k, v in bb.items() if k != "util_T"}, bs) == []
    assert bb["util_T"].shape == (grid.n, len(bs["util"]), 8)
    spec = phase2.specs(cs)[0]
    moved = False
    for name in ("M", "M-mix", "M-full"):
        zs = bchina.simulate(P, cs, grid, spec[name], base=bs)
        zb = bchina.simulate(P, cb, grid, spec[name], base=bb)
        for k in ("C", "rest", "rest_even"):
            assert np.all(np.isfinite(zb[k]))
        moved |= not np.array_equal(zs["C"], zb["C"])
        assert np.array_equal(zs["C"][:, 0], zb["C"][:, 0]), name  # t = 0: before any cut, one utilisation
    assert moved


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0)")
def test_kernel_equals_numpy_path_by_group():
    _, _, grid = _setup()
    c = _cfg(fleet_wear="by_group")
    P = _P(c, n=20, seed=23)
    spec = phase2.specs(c)[0]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, spec[s], base=b, full=True) for s in ("M", "M-mix", "M-floor", "M-full")]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


def test_wear_util_rule():
    """bchina._wear_util on hand values: the AI side at util, the rest at the baseline's util times its chain's bottleneck."""
    util = np.array([[1.0], [0.5], [0.8]])
    bu = np.array([[0.9], [0.6], [0.7]])
    base_rest = np.array([[2.0], [4.0], [1.0]])
    raw_rest = np.array([[1.0], [4.0], [1.0]])  # group 0 (logic) at half, group 1 (logic) whole, group 2 (hbm) whole
    s_, moved = np.array([[0.4], [0.4], [0.2]]), np.array([[0.5], [0.0], [0.0]])
    chain_g = np.array([0, 0, 1])
    uw = bchina._wear_util(util, bu, raw_rest, base_rest, s_, moved, chain_g)
    a0 = 0.4 + 0.5 * 0.6
    assert uw[0, 0] == pytest.approx(a0 * 1.0 + (1 - a0) * 0.9)  # the bottleneck group: its own ratio, the baseline's util
    assert uw[1, 0] == pytest.approx(0.4 * 0.5 + 0.6 * 0.6 * 0.5)  # the rest's logic chain runs at half: group 1 idles half
    assert uw[2, 0] == pytest.approx(0.2 * 0.8 + 0.8 * 0.7)  # the hbm chain untouched


# --- B4a (D-RS-B4A-01): model.fleet_wear anchored, in both engines --------------------------------------------------------------------


def test_anchored_variant_exists():
    assert _setup()[0]["variants"]["fleet_wear_anchored"] == {"fleet_wear": "anchored"}


def test_anchored_baseline_unchanged_and_scenario_moves():
    _, _, grid = _setup()
    cs, ca = _cfg(fleet_wear="shared"), _cfg(fleet_wear="anchored")
    P = _P(cs)
    bs, ba = bchina.simulate(P, cs, grid, full=True), bchina.simulate(P, ca, grid, full=True)
    assert _diff({k: v for k, v in ba.items() if k != "util_steps"}, bs) == []
    assert ba["util_steps"].shape == (8, grid.n, len(bs["util"]))  # draw-first (D-RS-B4A-02)
    spec = phase2.specs(cs)[0]
    moved = False
    for name in ("M", "M-mix", "M-full"):
        zs = bchina.simulate(P, cs, grid, spec[name], base=bs)
        za = bchina.simulate(P, ca, grid, spec[name], base=ba)
        for k in ("C", "rest", "rest_even"):
            assert np.all(np.isfinite(za[k]))
        moved |= not np.array_equal(zs["C"], za["C"])
        assert np.array_equal(zs["C"][:, 0], za["C"][:, 0]), name
    assert moved


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0)")
def test_kernel_equals_numpy_path_anchored():
    _, _, grid = _setup()
    c = _cfg(fleet_wear="anchored")
    P = _P(c, n=20, seed=23)
    spec = phase2.specs(c)[0]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, spec[s], base=b, full=True) for s in ("M", "M-mix", "M-floor", "M-full")]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


def test_anchored_batch_equals_per_draw():
    """The fast case of validation/restructure/b4a/parity.py: bchina against china.simulate under anchored, bit for bit, on the baseline
    and the four reallocation policies (the registered test runs the grid's pairs on 200 draws: PARITY_ANCHORED.csv)."""
    from tests.test_batch_china import _take

    _, _, grid = _setup()
    c = _cfg(fleet_wear="anchored")
    P = _P(c, n=6, seed=29)
    spec = phase2.specs(c)[0]
    bb = bchina.simulate(P, c, grid, full=True)
    sb = {s: bchina.simulate(P, c, grid, spec[s], base=bb, full=True) for s in ("M", "M-mix", "M-floor", "M-full")}
    bad = []
    for i in range(6):
        d = batch.draw(P, i)
        base = china.simulate(d, c, grid)
        bad += [f"base {i}: {x}" for x in _diff(_take(bb, i), base)]
        for s, z in sb.items():
            bad += [f"{s} {i}: {x}" for x in _diff(_take(z, i), china.simulate(d, c, grid, spec[s], base=base))]
    assert not bad, "\n".join(bad[:20])


def test_wear_anchored_rule():
    """bchina._wear_anchored on hand values: the rest anchored on its baseline balance, its binder at 1 after the cut."""
    util = np.array([[1.0], [0.5], [0.8], [0.9]])
    bu = np.array([[0.8], [1.0], [0.7], [1.0]])  # logic: group 0 at 0.8, group 1 the baseline binder at 1; hbm: 2, 3
    base_rest = np.array([[2.0], [4.0], [1.0], [1.0]])
    raw_rest = np.array([[1.0], [4.0], [1.0], [1.0]])  # group 0 (logic) at half, the rest whole
    s_, moved = np.array([[0.4], [0.4], [0.2], [0.2]]), np.array([[0.5], [0.0], [0.0], [0.0]])
    chain_g = np.array([0, 0, 1, 1])
    uw = bchina._wear_anchored(util, bu, raw_rest, base_rest, s_, moved, chain_g)
    F = min(0.5 / 0.8, 1.0 / 1.0) / min(1 / 0.8, 1 / 1.0)  # 0.625: the rest's output against its baseline
    a0 = 0.4 + 0.5 * 0.6
    assert uw[0, 0] == pytest.approx(a0 * 1.0 + (1 - a0) * min(1.0, F * 0.8 / 0.5))  # the binder after the cut runs full
    assert min(1.0, F * 0.8 / 0.5) == 1.0
    assert uw[1, 0] == pytest.approx(0.4 * 0.5 + 0.6 * F * 1.0)  # the old binder idles to the output
    assert uw[2, 0] == pytest.approx(0.2 * 0.8 + 0.8 * 0.7)  # untouched chain: the baseline's util
    # no shock, no donation: the rest at the baseline's util exactly
    same = bchina._wear_anchored(util, bu, base_rest, base_rest, s_, np.zeros_like(moved), chain_g)
    assert np.allclose(same, s_ * util + (1 - s_) * bu)


def test_per_draw_runs_anchored_only():
    _, table, grid = _setup()
    china.simulate(values(table), _cfg(fleet_wear="anchored"), grid)  # runs
    with pytest.raises(NotImplementedError):
        china.simulate(values(table), _cfg(fleet_wear="per_tool"), grid)


def test_consistent_is_default_and_slices_in_library():
    """D-RS-B4A-05: consistent is the default; anchored v1, shared and by_group are named slices in library/responses that the grid
    notes cross-reference, each with its size against the default. (Was test_anchored_is_default_and_slices_in_library, D-RS-B4A-02:
    the same checks for the default before, and anchored v1 added to the slices.)"""
    from grid import build as gb
    from library.loader import load_file

    cfg = _setup()[0]
    assert cfg["model"]["fleet_wear"] == "consistent"
    assert cfg["variants"]["fleet_wear_anchored_v1"] == {"fleet_wear": "anchored"}
    flags = {"fleet_wear_shared": "shared", "fleet_wear_by_group": "by_group", "fleet_wear_anchored_v1": "anchored"}
    assert set(gb.WEAR_SLICES) == set(flags)
    for slice_id, flag in flags.items():
        y = load_file(f"library/responses/{slice_id}.yaml")
        assert slice_id in gb.WEAR_SLICES and "{twin}" in gb.WEAR_SLICES[slice_id] and "consistent" in gb.WEAR_SLICES[slice_id]
        assert y["model_flags"] == {"fleet_wear": flag} and y["status"] == "example" and "D-RS-B4A-05" in y["sources"]
    assert "KNOWN WRONG IN MECHANISM" in gb.WEAR_SLICES["fleet_wear_shared"] and "KNOWN WRONG IN MECHANISM" in gb.WEAR_DEFAULT_NOTE
    note = gb.WEAR_DEFAULT_NOTE  # D-RS-B4A-05's disclosures: the effect against v1, each slice's size, HBM, the calibration gap
    assert "-0.07 at q16 (p05 -1.60" in note and "-0.40 at q28 (p05 -4.28" in note
    assert "shared +0.53 / +0.93, anchored v1 +0.07 / +0.40, by_group -0.26 / -0.35" in note
    assert "-0.87 at q16 and -1.43 at q28" in note and "extrapolation" in note and "bu GAP, RESOLVED" in note  # D-RS-RED-09 (D-RS-BU-01d)
    assert 'same output, out["rest"]' in gb.REALLOC_NOTE
    k = "match_s4281+retal_tc+realloc_none"
    assert gb.wear_twin(k, add_slice="fleet_wear_anchored_v1") == "match_s4281+retal_tc+fleet_wear_anchored_v1+realloc_none"
    assert gb.wear_twin("match_s4281+retal_tc+fleet_wear_anchored_v1+realloc_none") == k
    assert gb.wear_twin(k, add_slice="fleet_wear_shared") == "match_s4281+retal_tc+fleet_wear_shared+realloc_none"
    assert gb.wear_twin(k, add_slice=True) == "match_s4281+retal_tc+fleet_wear_by_group+realloc_none"


@pytest.mark.snapshot
def test_anchored_v1_variant_reproduces_the_snapshot_before_the_switch():
    """D-RS-B4A-05 (as D-RS-B4A-02 did for shared): the default snapshot was re-taken for consistent; the default before, the variant
    fleet_wear_anchored_v1, equals the snapshot the default had before the switch (tests/snapshots/replicate_headline_40_fleet_wear_anchored_v1.csv).
    D-RS-INT-38: the snapshot predates rulings 0a / 0b, so the run pins that state (--pin pre_0a0b, pipeline.runs.pins)."""
    import subprocess
    import sys

    r = subprocess.run(
        [sys.executable, "-m", "pipeline.runs.replicate", "--check", "--variant", "fleet_wear_anchored_v1", "--pin", "pre_0a0b"], capture_output=True, text=True
    )
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.snapshot
def test_shared_variant_reproduces_the_snapshot_before_b4a():
    """D-RS-B4A-02 (as D-RS-C2-14 did for the West core): the default snapshot was updated for anchored; the rule before, the variant
    fleet_wear_shared, equals the snapshot the default had before the switch (tests/snapshots/replicate_headline_40_fleet_wear_shared.csv).
    D-RS-INT-38: the snapshot predates rulings 0a / 0b, so the run pins that state (--pin pre_0a0b, pipeline.runs.pins)."""
    import subprocess
    import sys

    r = subprocess.run(
        [sys.executable, "-m", "pipeline.runs.replicate", "--check", "--variant", "fleet_wear_shared", "--pin", "pre_0a0b"], capture_output=True, text=True
    )
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


def _alt_rest(bu, r, form):
    """Two rules anchored is NOT (the review's check, D-RS-B4A-03), for one logic chain: the plain min(r / bu) and the capped
    min(1, min(r / bu)) in place of anchored's F = min(r / bu) / min(1 / bu)."""
    F = min(r / bu)
    F = min(1.0, F) if form == "capped" else F
    return np.where(r > 1e-9, np.minimum(1.0, F * bu / np.maximum(r, 1e-9)), bu)


@pytest.mark.parametrize("case", ["max_bu_below_1", "r_above_1", "r_zero", "base_rest_zero"])
def test_wear_anchored_rule_hand_cases(case):
    """The review's FAIL 4 (D-RS-B4A-03): hand cases that exercise anchored's denominator min(1 / bu) (no group at 1 in the baseline), r > 1,
    r <= 1e-9 and a baseline raw_rest <= EPS, one logic chain (litho, etch, track), the AI side weightless (s = moved = 0) so wear is
    u_rest. Expected values from anchored (v1, the default); each case also fails on the plain min(r / bu) and the capped form."""
    bu = np.array([0.6, 0.8, 0.7])
    base_rest = np.array([1.0, 1.0, 1.0])
    raw = {"max_bu_below_1": [0.5, 1.0, 1.0], "r_above_1": [1.2, 1.2, 1.2], "r_zero": [0.0, 1.0, 1.0], "base_rest_zero": [0.5, 5.0, 1.0]}[case]
    raw = np.array(raw)
    if case == "base_rest_zero":
        base_rest = np.array([1.0, 0.0, 1.0])  # etch: no baseline rest capacity, so r = 1 there
    expected = {
        "max_bu_below_1": [0.8, 0.8 * 2 / 3, 0.7 * 2 / 3],  # F = (0.5 / 0.6) / (1 / 0.8) = 2/3; litho 2/3 x 0.6 / 0.5
        "r_above_1": [0.6, 0.8, 0.7],  # F = 1.2: every group at its baseline utilisation
        "r_zero": [0.6, 0.0, 0.0],  # no rest litho: output 0; litho itself reads bu
        "base_rest_zero": [0.8, 0.8 * 2 / 3, 0.7 * 2 / 3],
    }[case]  # etch's r = 1 (not 5): the first case again
    col = lambda x: np.asarray(x, float)[:, None]  # noqa: E731
    z = np.zeros((3, 1))
    uw = bchina._wear_anchored(col([0.3, 0.3, 0.3]), col(bu), col(raw), col(base_rest), z, z, np.array([0, 0, 0]))[:, 0]
    assert uw == pytest.approx(expected, abs=1e-12)
    r = np.where(base_rest > 1e-9, raw / np.maximum(base_rest, 1e-9), 1.0)
    for form in ("plain", "capped"):
        if case == "r_zero":  # F = 0 under every form: the case pins the r <= EPS branch, not the normalisation
            assert _alt_rest(bu, r, form) == pytest.approx(expected, abs=1e-12)
        else:
            assert not np.allclose(_alt_rest(bu, r, form), expected, atol=1e-9), form


# ---- model.fleet_wear consistent (D-RS-B4A-04): the rest's output per chain at the uniform slack h, R_logic = out["rest"] ----


def test_consistent_variant_exists_and_per_draw_runs():
    _, table, grid = _setup()
    assert _setup()[0]["variants"]["fleet_wear_consistent"] == {"fleet_wear": "consistent"}
    china.simulate(values(table), _cfg(fleet_wear="consistent"), grid)  # both engines (D-RS-B4A-04)


def _cons(bu, raw, chain_g, h, cap=True, base_rest=None):
    col = lambda x: np.asarray(x, float)[:, None]  # noqa: E731
    G = len(bu)
    z = np.zeros((G, 1))
    base_rest = np.ones(G) if base_rest is None else np.asarray(base_rest, float)
    return bchina._wear_consistent(col([0.3] * G), col(bu), col(raw), col(base_rest), z, z, np.asarray(chain_g), np.array([1 + h]), cap)[:, 0]


@pytest.mark.parametrize("case", ["fable_h062", "fable_h0", "hbm_own_R", "no_cap", "r_zero", "base_rest_zero"])
def test_wear_consistent_rule_hand_cases(case):
    """D-RS-B4A-04 hand cases, the AI side weightless (s = moved = 0) so wear is u_rest: R_c = min(1, (1 + h) x min over the chain of
    r) and u_rest = min(1, R_c x bu / r). The review's case (bu .6 / .8 / .7, r .5 / 1 / 1) must differ from anchored v1 (.800 / .533 /
    .467), the capped form and balanced (1.000 / .667 / .583)."""
    bu, raw, ch, h, cap, base = [0.6, 0.8, 0.7], [0.5, 1.0, 1.0], [0, 0, 0], 0.062, True, None
    if case == "fable_h062":
        R = 1.062 * 0.5
        expected = [R * 0.6 / 0.5, R * 0.8, R * 0.7]  # .637 / .425 / .372
    elif case == "fable_h0":
        h = 0.0
        expected = [0.6, 0.4, 0.35]
    elif case == "hbm_own_R":  # logic as the review's case; two HBM groups read their own R (0.9 x 1.062)
        bu, raw, ch = [0.6, 0.8, 0.7, 0.5, 0.9], [0.5, 1.0, 1.0, 0.9, 1.0], [0, 0, 0, 1, 1]
        R, Rh = 1.062 * 0.5, min(1.0, 1.062 * 0.9)
        expected = [R * 0.6 / 0.5, R * 0.8, R * 0.7, min(1.0, Rh * 0.5 / 0.9), Rh * 0.9]
    elif case == "no_cap":  # model.rest_headroom off: R = min r, no cap, room 1
        raw, cap = [1.2, 1.2, 1.2], False
        expected = [0.6, 0.8, 0.7]  # R = 1.2, each at 1.2 x bu / 1.2
    elif case == "r_zero":
        raw = [0.0, 1.0, 1.0]
        expected = [0.6, 0.0, 0.0]  # R = 0; litho (r <= EPS) reads bu
    else:  # base_rest_zero: etch's r = 1 (not 5)
        raw, base = [0.5, 5.0, 1.0], [1.0, 0.0, 1.0]
        R = 1.062 * 0.5
        expected = [R * 0.6 / 0.5, R * 0.8, R * 0.7]
    uw = _cons(bu, raw, ch, h, cap, base)
    assert uw == pytest.approx(expected, abs=1e-12)
    if case in ("fable_h062", "fable_h0"):
        r, b = np.array(raw), np.array(bu)
        v1 = bchina._wear_anchored(np.full((3, 1), 0.3), b[:, None], r[:, None], np.ones((3, 1)), np.zeros((3, 1)), np.zeros((3, 1)), np.array([0, 0, 0]))[:, 0]
        bal = bchina._wear_balanced(np.full((3, 1), 0.3), b[:, None], r[:, None], np.ones((3, 1)), np.zeros((3, 1)), np.zeros((3, 1)), np.array([0, 0, 0]))[
            :, 0
        ]
        assert v1 == pytest.approx([0.8, 0.8 * 2 / 3, 0.7 * 2 / 3], abs=1e-12)
        assert bal == pytest.approx([1.0, 2 / 3, 0.7 * 5 / 6], abs=1e-12)
        for alt in (v1, bal, _alt_rest(b, r, "capped")):
            assert not np.allclose(alt, expected, atol=1e-6)


def test_consistent_no_shock_is_baseline_exactly():
    """D-RS-B4A-04's check: with r = 1 everywhere R_c = min(1, 1 + h) = 1 and u_rest = bu exactly (bit for bit)."""
    rng = np.random.default_rng(3)
    bu = rng.uniform(0.2, 1.0, (8, 5))
    one = np.ones((8, 5))
    z = np.zeros((8, 5))
    uw = bchina._wear_consistent(bu, bu, one, one, z, z, np.array([0, 0, 0, 1, 1, 1, 1, 2]), 1 + rng.uniform(0, 0.17, 5), True)
    assert np.array_equal(uw, bu)


def test_consistent_logic_R_is_out_rest():
    """R_logic is out["rest"]: under consistent the baseline is anchored's, and a scenario's out["rest"] is the uniform-headroom rule
    unchanged, min(1, (1 + h) x min_logic r), the same formula _wear_consistent applies to the logic chain (its hand cases pin that)."""
    _, _, grid = _setup()
    c, ca = _cfg(fleet_wear="consistent"), _cfg(fleet_wear="anchored")
    P = _P(c)
    b = bchina.simulate(P, c, grid, full=True)
    assert not _diff({k: v for k, v in b.items()}, bchina.simulate(P, ca, grid, full=True))  # the baseline is anchored's
    spec = phase2.specs(c)[0]
    z = bchina.simulate(P, c, grid, spec["M"], base=b, full=True)
    room = 1 + np.asarray(P["fleet.rest.headroom"], float)
    gs = [g for g in z["realloc"]["raw_rest"] if g in ("litho", "etch", "track")]
    x = np.min([z["realloc"]["raw_rest"][g] / np.maximum(b["realloc"]["raw_rest"][g], 1e-9) for g in gs], axis=0)
    assert np.array_equal(z["rest"], np.minimum(1.0, room[:, None] * x))


def test_consistent_batch_equals_per_draw_and_kernel():
    """The fast case of parity.py --fleet-wear consistent: bchina (kernel and numpy path) against china.simulate, bit for bit."""
    from tests.test_batch_china import _take

    _, _, grid = _setup()
    c = _cfg(fleet_wear="consistent")
    P = _P(c, n=6, seed=31)
    spec = phase2.specs(c)[0]
    runs = {}
    try:
        for on in (True, False) if bchina_jit.ON else (False,):
            bchina_jit.ON = on
            bb = bchina.simulate(P, c, grid, full=True)
            runs[on] = (bb, {s: bchina.simulate(P, c, grid, spec[s], base=bb, full=True) for s in ("M", "M-mix", "M-floor", "M-full")})
    finally:
        bchina_jit.ON = True
    if True in runs:
        assert not _diff(runs[True][0], runs[False][0])
        for s in runs[True][1]:
            assert not _diff(runs[True][1][s], runs[False][1][s]), s
    bb, sb = runs[False]
    bad = []
    for i in range(6):
        d = batch.draw(P, i)
        base = china.simulate(d, c, grid)
        bad += [f"base {i}: {x}" for x in _diff(_take(bb, i), base)]
        for s, z in sb.items():
            bad += [f"{s} {i}: {x}" for x in _diff(_take(z, i), china.simulate(d, c, grid, spec[s], base=base))]
    assert not bad, "\n".join(bad[:20])
    moved = any(
        not np.array_equal(
            sb[s]["C"],
            bchina.simulate(P, _cfg(fleet_wear="anchored"), grid, spec[s], base=bchina.simulate(P, _cfg(fleet_wear="anchored"), grid, full=True))["C"],
        )
        for s in ("M",)
    )
    assert moved


@pytest.mark.parametrize("scen", ["M", "M-full"])
def test_consistent_wear_reads_out_rest(scen):
    """The wear step is tied to out["rest"]. Under the default consistent, every logic group's wear utilisation
    (out["wear_util"], full=True) equals u_rest + a x (util - u_rest), with u_rest = min(1, out["rest"] x bu / r) (bu where r <= EPS),
    a = min(1, max(0, s + moved x (1 - s))), bu the baseline's util and r = raw_rest / the baseline's: bit for bit, every draw and
    step, on both batch paths. The baseline wears at its own util."""
    _, _, grid = _setup()
    c = _cfg()
    assert c["model"]["fleet_wear"] == "consistent"
    P = _P(c, n=8, seed=37)
    spec = phase2.specs(c)[0]
    logic = [g for g, gc in c["china"]["groups"].items() if gc["chain"] == "logic"]
    try:
        for on in (True, False) if bchina_jit.ON else (False,):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            for g in b["util"]:
                assert np.array_equal(b["wear_util"][g], b["util"][g]), (on, g)
            z = bchina.simulate(P, c, grid, spec[scen], base=b, full=True)
            R = z["rest"]
            for g in logic:
                br = b["realloc"]["raw_rest"][g]
                r = np.where(br > 1e-9, z["realloc"]["raw_rest"][g] / np.maximum(br, 1e-9), 1.0)
                bu, util, s_ = b["util"][g], z["util"][g], z["split_s"][g]
                with np.errstate(divide="ignore", invalid="ignore"):
                    u_rest = np.minimum(1.0, np.where(r > 1e-9, R * bu / r, bu))
                a = np.minimum(1.0, np.maximum(0.0, s_ + z["realloc"]["moved"][g] * (1.0 - s_)))
                assert np.array_equal(z["wear_util"][g], u_rest + a * (util - u_rest)), (on, g)
            assert (R < 1).any()
    finally:
        bchina_jit.ON = True
