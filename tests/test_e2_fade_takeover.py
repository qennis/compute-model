"""Restructure E2 (D-RS-E2-1, D-RS-E2-2): model.fade_form discrete and model.fleet_takeover.

Bars: both default off; off, the batch engine's every output is bit for bit what it was without params_resp/ in the table (the full
off-proof against the commit before E2 is pipeline.validation.e2_fade_takeover --proof, validation/results/e2_off_proof.csv);
china.simulate refuses the flags; a flag on without params_resp/ fails with the fix; the discrete loss is 0 before the cut, in [0, 1],
rises with time and falls with reverse engineering; the takeover fires on the litho service cut in every draw of scenario M (and
on takeover_ban where takeover.u < takeover.p_ban), unlocks reallocation only where the scenario had none, and leaves the domestic
scanners' deliveries untouched."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, cert, china, phase2
from model.china import active, with_measures
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from tests.test_batch_china import _diff


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    tab = lambda dirs: apply_overrides(load_params(dirs), cfg.get("overrides"))
    return cfg, tab(["params"]), tab(["params", "params_resp"]), make_grid(cfg["horizon"])


def _cfg(**m):
    cfg, _, _, _ = _setup()
    c = dict(cfg, phase2=cfg["phase6"])
    return dict(c, model=dict(c["model"], **m))


def _P(table, c, n=6, seed=11):
    names, X = sample(table, n, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


def _groups(c, P, c_A):
    """bchina._groups as bchina.simulate calls it."""
    grid = _setup()[3]
    p, N = bchina._columns(P)
    p = bchina._derived(p, c)
    c_A = cert.apply(dict(with_measures(c_A, c)), c)
    ca = active(c)
    return bchina._groups(p, ca, grid, bchina._Cuts(p, ca, grid, c_A, N), c_A, N, None), p, N


def test_defaults_off_and_variants():
    cfg = _setup()[0]
    # D-RS-FADE-07: the default fade_form is reach since (not discrete: E2's flag stays off); continuous is fade_form_continuous
    assert cfg["model"]["fade_form"] == "reach" and cfg["model"]["fleet_takeover"] is False
    assert cfg["variants"]["fade_form_continuous"] == {"fade_form": "continuous"}
    assert cfg["variants"]["fade_discrete"] == {"fade_form": "discrete"}
    assert cfg["variants"]["fleet_takeover"] == {"fleet_takeover": True}
    assert cfg["model"]["takeover_legs"] == "all" and cfg["model"]["takeover_realloc"] == "drawn"
    assert cfg["china"]["takeover"]["re_groups"] == ["litho"]


def test_off_is_bit_for_bit_with_or_without_params_resp():
    _, t0, t1, grid = _setup()
    c = _cfg()
    P0, P1 = _P(t0, c), _P(t1, c)
    specs = phase2.specs(c)[0]
    b0, b1 = bchina.simulate(P0, c, grid, full=True), bchina.simulate(P1, c, grid, full=True)
    assert _diff(b0, b1) == []
    for s in ("M", "M-mix", "M-full"):
        assert _diff(bchina.simulate(P0, c, grid, specs[s], base=b0, full=True), bchina.simulate(P1, c, grid, specs[s], base=b1, full=True)) == [], s


@pytest.mark.parametrize("m", [{"fade_form": "discrete"}, {"fleet_takeover": True}])
def test_per_draw_block_refuses_and_rows_are_required(m):
    cfg, t0, t1, grid = _setup()
    c = _cfg(**m)
    with pytest.raises(NotImplementedError):
        china.simulate(values(t1), c, grid)
    with pytest.raises(KeyError, match="params_resp"):
        bchina.simulate(_P(t0, c), c, grid)


def test_discrete_loss_shape():
    cfg, _, t1, grid = _setup()
    c = _cfg(fade_form="discrete")
    p, N = bchina._columns(_P(t1, c, n=8))
    T, b = grid.n, np.full(8, 3)
    has = np.array([True] * 7 + [False])
    g = bchina._discrete_gone(p, c, "scanner_q1", has, b, None, False, N, T, grid.dt_q)
    assert g.shape == (8, T) and np.all(g[:, :3] == 0) and np.all(g[7] == 0)
    assert np.all((g >= 0) & (g <= 1)) and np.all(np.diff(g[:7], axis=1) >= -1e-12)
    tk = dict(re_spares=np.ones((8, T)), re_optics=np.ones((8, T)))
    g1 = bchina._discrete_gone(p, c, "scanner_q1", has, b, tk, True, N, T, grid.dt_q)
    assert np.all(g1 <= g + 1e-12) and np.any(g1 < g)


def test_takeover_fires_unlocks_and_leaves_domestic_scanners():
    cfg, _, t1, grid = _setup()
    on, off = _cfg(fleet_takeover=True), _cfg()
    P = _P(t1, on)
    specs = phase2.specs(on)[0]
    g, p, N = _groups(on, P, specs["M"])
    tk = g[cfg["china"]["litho_group"]]["takeover"]
    assert tk["fired"].all() and np.all(tk["off"] >= 0)
    pol = bchina._takeover_policy(p, on, china.realloc_policy(p, {}), tk)
    assert pol["name"] == "none+takeover:drawn" and np.allclose(pol["lam"], p["realloc.intensity"]) and np.all(pol["off_q"] == tk["off"])
    # D-RS-E2-3: the stronger of the combo's policy and the unlocked one, monotone in the combo
    pols = {r: bchina._takeover_policy(p, on, china.realloc_policy(p, {"realloc": r}), tk) for r in ("none", "mix", "floor", "full")}
    lam = {r: np.broadcast_to(x["lam"], (N, 1)) for r, x in pols.items()}
    assert np.all(lam["none"] <= lam["mix"]) and np.all(lam["mix"] <= lam["floor"]) and np.all(lam["floor"] <= lam["full"])
    assert all(x["far"] for x in pols.values()) and np.all(np.asarray(pols["floor"]["floor"]) == 0)
    keep = bchina._takeover_policy(p, _cfg(fleet_takeover=True, takeover_realloc="none"), china.realloc_policy(p, {"realloc": "mix"}), tk)
    assert np.all(keep["lam"] == 1) and keep["far"] is False
    fl = bchina._takeover_policy(p, _cfg(fleet_takeover=True, takeover_realloc="mix"), china.realloc_policy(p, {"realloc": "floor"}), tk)
    assert np.allclose(fl["floor"], p["realloc.rest_floor"]) and fl["far"] is True  # mix does not lift floor's floor
    b_on, b_off = bchina.simulate(P, on, grid, full=True), bchina.simulate(P, off, grid, full=True)
    assert _diff(b_on, b_off) == []  # the baseline has no cut: no takeover
    s_on = bchina.simulate(P, on, grid, specs["M"], base=b_on, full=True)
    s_off = bchina.simulate(P, off, grid, specs["M"], base=b_off, full=True)
    assert _diff(s_on["A"]["litho"], s_off["A"]["litho"]) == []  # domestic scanners: as the dom rows have them
    assert _diff(s_on["installed"], s_off["installed"]) != []


def test_takeover_ban_trigger():
    cfg, _, t1, grid = _setup()
    on = _cfg(fleet_takeover=True)
    P = _P(t1, on, n=12)
    g, p, N = _groups(on, P, {"takeover_ban": True})
    tk = g[cfg["china"]["litho_group"]].get("takeover")
    want = (p["takeover.u"] < p["takeover.p_ban"])[:, 0]
    assert (tk is None and not want.any()) or np.array_equal(tk["fired"], want)


def test_takeover_no_unlock_gate_and_alpha():
    """D-RS-INT-A3-01: takeover_legs no_unlock (the spec takeover_no_unlock). GATE: the combo's own policy and floor stand (the policy
    passes through unchanged for every realloc_*); the cover and reverse-engineering legs act. ALPHA: the spares' max form differs from
    E2's product form (takeover_realloc none), and both move the shocked run; domestic scanners stay untouched; the baseline has no
    takeover."""
    cfg, _, t1, grid = _setup()
    nu, prod, off = _cfg(fleet_takeover=True, takeover_legs="no_unlock"), _cfg(fleet_takeover=True, takeover_realloc="none"), _cfg()
    assert cfg["variants"]["takeover_no_unlock"] == {"fleet_takeover": True, "takeover_legs": "no_unlock"}
    P = _P(t1, nu)
    specs = phase2.specs(nu)[0]
    g, p, N = _groups(nu, P, specs["M"])
    tk = g[cfg["china"]["litho_group"]]["takeover"]
    assert tk["fired"].all() and tk["legs"] == "no_unlock" and tk["cover"] is True and np.any(tk["re_spares"] > 0)
    for r in ("none", "mix", "floor", "full"):
        pol = china.realloc_policy(p, {"realloc": r})
        assert bchina._takeover_policy(p, nu, pol, tk) is pol, r
    b = {k: bchina.simulate(P, c, grid, full=True) for k, c in (("nu", nu), ("prod", prod), ("off", off))}
    assert _diff(b["nu"], b["off"]) == []
    s = {k: bchina.simulate(P, c, grid, specs["M"], base=b[k], full=True) for k, c in (("nu", nu), ("prod", prod), ("off", off))}
    assert _diff(s["nu"]["A"]["litho"], s["off"]["A"]["litho"]) == []
    assert _diff(s["nu"]["installed"], s["off"]["installed"]) != [] and _diff(s["nu"]["installed"], s["prod"]["installed"]) != []
