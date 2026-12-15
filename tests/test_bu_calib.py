"""Lane BU (D-RS-BU-01, D-RS-BU-01a): model.bu_calib off (default, today's behaviour) | reported (each chain's most-utilised group's
wear at u* = 1 / (1 + fleet.rest.headroom)) | reported_group (every group's wear at u*). Only the wear reads it.

Bars: the default is off and the variants exist; an unknown value and the balanced combination are refused; the factor's hand cases;
under the flag the baseline wears at min(1, k x util); a scenario with no measures wears exactly as its baseline; the kernel equals the
numpy path and china.simulate, bit for bit; the flag moves a scenario's stock; off is the key absent."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from tests.test_batch_china import _diff, _take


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


def test_default_off_and_variants():
    cfg = _setup()[0]
    assert cfg["model"]["bu_calib"] == "off"
    assert china._bu_calib(cfg) is False
    assert china._bu_calib({"model": {}}) is False
    v = cfg["variants"]
    assert v["bu_calib_reported"] == {"bu_calib": "reported"}
    # D-RS-BU-01d: reported_group rests on a per-group misread of the 94%; a mode for the record, never a variant
    assert not any(d.get("bu_calib") == "reported_group" for d in v.values()) and "bu_calib_reported_group" not in v
    assert v["bu_calib_reported_by_group"] == {"bu_calib": "reported", "fleet_wear": "by_group"}
    assert v["bu_calib_reported_shared"] == {"bu_calib": "reported", "fleet_wear": "shared"}
    assert china._bu_calib(_cfg(bu_calib="reported")) == "chain"
    assert china._bu_calib(_cfg(bu_calib="reported_group")) == "group"


def test_refusals():
    with pytest.raises(ValueError, match="bu_calib"):
        china._bu_calib(_cfg(bu_calib="calibrated"))
    with pytest.raises(ValueError, match="balanced"):
        china._bu_calib(_cfg(bu_calib="reported", fleet_wear="balanced"))


@pytest.mark.parametrize("case", ["chain", "group", "zero_chain"])
def test_bu_k_hand_cases(case):
    """k = u* / the max util over the class (the chain, or the group itself), 1 where that max is <= 1e-9; the batch and per-draw forms
    agree bit for bit. Litho / etch / track at the diagnostic's medians (.756 / .966 / .668), HBM at 1, h = .062."""
    ustar = 1 / 1.062
    u = np.array([0.756, 0.966, 0.668, 1.0, 1.0])
    chain = np.array([0, 0, 0, 1, 1])
    if case == "zero_chain":
        u = np.array([0.756, 0.966, 0.668, 0.0, 0.0])
    cls = chain if case != "group" else np.arange(5)
    k = bchina._bu_k(u[:, None], cls, np.array([ustar]))[:, 0]
    want = [ustar / 0.966] * 3 + [ustar] * 2 if case == "chain" else [ustar / x for x in u] if case == "group" else [ustar / 0.966] * 3 + [1.0, 1.0]
    assert np.array_equal(k, np.array(want))
    kd = china._bu_k({f"g{j}": u[j] for j in range(5)}, {f"g{j}": int(cls[j]) for j in range(5)}, ustar)
    assert [kd[f"g{j}"] for j in range(5)] == list(k)
    w = np.minimum(1.0, k * u)
    if case == "chain":
        assert w[1] == ustar * (0.966 / 0.966) and w[3] == ustar  # each chain's most-utilised group at u*
        assert abs(w[0] - 0.756 * ustar / 0.966) < 1e-15
    if case == "group":
        assert np.allclose(w, ustar, rtol=0, atol=1e-15)


@pytest.mark.parametrize("mode", ["reported", "reported_group"])
def test_baseline_wear_rule(mode):
    """Under the flag the baseline wears at min(1, k x util), k from its own util at the step (the chain's max, or the group's own, at
    u*), bit for bit; off, at util. (The baseline's util itself is not held: the wear moves its part pools, and through them its
    running tools, D-RS-BU-01b.)"""
    _, _, grid = _setup()
    c0, c1 = _cfg(), _cfg(bu_calib=mode)
    P = _P(c0)
    b0, b1 = bchina.simulate(P, c0, grid, full=True), bchina.simulate(P, c1, grid, full=True)
    G = list(b0["util"])
    chain = np.array([{"logic": 0, "hbm": 1}.get(c1["china"]["groups"][g]["chain"], 2) for g in G])
    cls = chain if mode == "reported" else np.arange(len(G))
    U = np.stack([b1["util"][g] for g in G], axis=1).transpose(2, 1, 0)  # (T, G, N)
    ustar = 1.0 / (1.0 + np.asarray(P["fleet.rest.headroom"], float))
    W = np.minimum(1.0, bchina._bu_k(U, cls, ustar) * U)
    for j, g in enumerate(G):
        assert np.array_equal(b1["wear_util"][g], W[:, j, :].T), g
        assert np.array_equal(b0["wear_util"][g], b0["util"][g]), g


@pytest.mark.parametrize("fw,mode", [("consistent", "reported"), ("consistent", "reported_group"), ("shared", "reported"), ("anchored", "reported")])
def test_batch_equals_per_draw_and_kernel_and_no_shock(fw, mode):
    """The fast case of validation/restructure/bu/parity_bu.py: bchina's kernel and numpy path against china.simulate, bit for bit;
    a scenario with no measures wears exactly as its baseline; the flag moves the scenario's chip stock."""
    _, _, grid = _setup()
    c = _cfg(fleet_wear=fw, bu_calib=mode)
    P = _P(c, n=6, seed=31)
    spec = phase2.specs(c)[0]
    runs = {}
    try:
        for on in (True, False) if bchina_jit.ON else (False,):
            bchina_jit.ON = on
            bb = bchina.simulate(P, c, grid, full=True)
            sc = {s: bchina.simulate(P, c, grid, spec[s], base=bb, full=True) for s in ("M", "M-full")}
            sc["none"] = bchina.simulate(P, c, grid, {}, base=bb, full=True)
            runs[on] = (bb, sc)
    finally:
        bchina_jit.ON = True
    if True in runs:
        assert not _diff(runs[True][0], runs[False][0])
        for s in runs[True][1]:
            assert not _diff(runs[True][1][s], runs[False][1][s]), s
    bb, sb = runs[False]
    assert not _diff(bb["wear_util"], sb["none"]["wear_util"])
    bad = []
    for i in range(6):
        d = batch.draw(P, i)
        base = china.simulate(d, c, grid) if fw != "by_group" else None
        bad += [f"base {i}: {x}" for x in _diff(_take(bb, i), base)]
        for s in ("M", "M-full"):
            bad += [f"{s} {i}: {x}" for x in _diff(_take(sb[s], i), china.simulate(d, c, grid, spec[s], base=base))]
    assert not bad, "\n".join(bad[:20])
    c0 = _cfg(fleet_wear=fw)
    b0 = bchina.simulate(P, c0, grid, full=True)
    assert not np.array_equal(sb["M"]["C"], bchina.simulate(P, c0, grid, spec["M"], base=b0, full=True)["C"])


def test_per_draw_off_is_the_key_absent():
    """Off and an absent key are the same run (china.simulate, one draw, a scenario)."""
    _, table, grid = _setup()
    c1 = _cfg()
    c0 = dict(c1, model={k: v for k, v in c1["model"].items() if k != "bu_calib"})
    p = values(table)
    spec = phase2.specs(c1)[0]
    b1, b0 = china.simulate(p, c1, grid), china.simulate(p, c0, grid)
    assert not _diff(b1, b0)
    assert not _diff(china.simulate(p, c1, grid, spec["M"], base=b1), china.simulate(p, c0, grid, spec["M"], base=b0))
