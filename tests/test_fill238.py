"""Lane FILL238: the Sec. 10323 fold with the allies following (D-RS-FILL238-01) and the H200 release on its own on the FY27 NDAA
package, no fold (D-RS-FILL238-02). The allies follow only in the fold-allies state and only where the US fold is drawn; the H200 stock
lands once, over four quarters from 2027Q1, netted against the scheduled licensed flow and inside the licensed cap."""

import functools

import numpy as np

from model import batch, bchina, china

ALLIES, FOLD = "match_ndaa10323_fold_allies", "match_ndaa10323_fold"
H200, PKG = "ndaa_fy27_final_h200", "ndaa_fy27_final"
FOLLOW = ("ease_q", "ease_u", "ease_prob", "ease_goods", "ease_service", "ease_after_us")


@functools.cache
def _setup():
    from grid import build as gb

    cfg, table, grid, lib = gb.setup()
    return gb, cfg, table, grid, lib


def _inputs(pid):
    gb, cfg, _, _, lib = _setup()
    mi = gb._mi(lib, pid)
    # D-PILZ-MERGE-H200-05: these tests pin the release-state rules of FILL237/238, made before the Hong Kong H200 landing became the
    # default; they run in that state (licensed_hk_stock off). The landing itself is tests/test_pilz_merge_h200.py's.
    return dict(mi.c_A), dict(cfg, model=dict(cfg["model"], licensed_hk_stock="off", **mi.cfg_model))


@functools.cache
def _draws(n=80, seed=3):
    gb, cfg, table, _, _ = _setup()
    return gb.batch_P(table, cfg, seed, n)


def _runs(P, c_A, cfg):
    _, _, _, grid, _ = _setup()
    from model import bseries

    Pd = bseries.derived(P, cfg)
    base = bchina.simulate(Pd, cfg, grid)
    return bchina.simulate(Pd, cfg, grid, c_A, base=base), Pd


# --- the fold with the allies following (D-RS-FILL238-01) ---------------------------------------------------------------------------


def test_fold_allies_keys_are_the_fold_plus_the_follow_keys():
    gb, _, _, _, lib = _setup()
    c_a, cfg_a = _inputs(ALLIES)
    c_f, cfg_f = _inputs(FOLD)
    follow = {k: v for k, v in c_a.items() if k.split(":")[0] in FOLLOW}
    assert {k: v for k, v in c_a.items() if k not in follow} == c_f and cfg_a == cfg_f
    assert follow == {k: v for k, v in gb._mi(lib, "match_fold_allies").c_A.items() if k.split(":")[0] in FOLLOW}
    assert {k.split(":")[1] for k in follow} == {"NL", "JP"} and follow["ease_after_us:NL"] is True and follow["ease_after_us:JP"] is True
    # the allies follow (ease after the US fold) only in the fold-allies states
    follows = [p for p in lib.ids(kind="policy") if any(k.startswith("ease_after_us:") for k in gb._mi(lib, p).c_A)]
    assert follows == ["match_fold_allies", ALLIES]
    assert not any(k.startswith("licensed_stock") for k in c_a)  # no H200 release in the fold case (one thing at a time)


def test_allies_follow_only_where_the_us_fold_and_their_follow_draw_hold():
    """Runs with no US fold, or a fold where neither NL nor JP draws its follow, equal the US-only fold bit for bit; the state moves
    China's stock in some runs where an ally follows (and never where it does not)."""
    P = _draws()
    c_a, cfg = _inputs(ALLIES)
    c_f, _ = _inputs(FOLD)
    a, Pd = _runs(P, c_a, cfg)
    f, _ = _runs(P, c_f, cfg)
    g = lambda k: np.asarray(Pd[k], dtype=float)
    fold = g("fold.u") < g("fold.prob")
    follow = fold & ((g("allyfold.NL.follow_u") < g("allyfold.NL.follow_prob")) | (g("allyfold.JP.follow_u") < g("allyfold.JP.follow_prob")))
    Ca, Cf = np.asarray(a["C"]), np.asarray(f["C"])
    assert fold.any() and (~fold).any() and follow.any() and (fold & ~follow).any()
    assert np.array_equal(Ca[~follow], Cf[~follow])
    assert np.array_equal(np.asarray(a["N_Z"])[~follow], np.asarray(f["N_Z"])[~follow], equal_nan=True)
    moved = np.any(Ca != Cf, axis=1)
    assert moved[follow].any() and not moved[~follow].any()
    print(
        f"fold runs {fold.sum()}, an ally follows {follow.sum()}, moved {moved.sum()}; end-of-horizon C difference in follow runs: "
        f"median {np.median((Ca - Cf)[follow, -1]):.4f}"
    )


def test_fold_allies_batch_equals_per_draw():
    Pd = _check_batch_equals_per_draw(ALLIES)
    g = lambda k: np.asarray(Pd[k], dtype=float)
    follow = (g("fold.u") < g("fold.prob")) & (
        (g("allyfold.NL.follow_u") < g("allyfold.NL.follow_prob")) | (g("allyfold.JP.follow_u") < g("allyfold.JP.follow_prob"))
    )
    assert follow.any(), "the batch = per-draw draws hold no run where an ally follows (D-RS-FILL238-02a (4))"


# --- the H200 release on its own (D-RS-FILL238-02) ----------------------------------------------------------------------------------


def test_h200_state_is_the_package_plus_the_stock_keys():
    gb, _, _, _, lib = _setup()
    c_h, cfg_h = _inputs(H200)
    c_p, cfg_p = _inputs(PKG)
    assert {k: v for k, v in c_h.items() if not k.startswith("licensed_stock")} == c_p and cfg_h == cfg_p
    assert not any(k.startswith("concession") for k in c_h)  # no fold
    c_fh, _ = _inputs("match_ndaa10323_fold_h200")
    assert {k: c_h[k] for k in ("licensed_stock", "licensed_stock_per_unit", "licensed_stock_land_q")} == {
        k: c_fh[k] for k in ("licensed_stock", "licensed_stock_per_unit", "licensed_stock_land_q")
    }
    assert c_h["licensed_stock_start_q"] == 0 and "licensed_stock_start_q" not in c_fh
    have = sorted(p for p in lib.ids(kind="policy") if "licensed_stock_start_q" in gb._mi(lib, p).c_A)
    assert have == [H200]


def _flows(P, c_A, cfg):
    cfg = dict(cfg, model=dict(cfg["model"], debug_licensed_flow=True))
    r, Pd = _runs(P, c_A, cfg)
    assert r["licensed_flow"] is not None, "the licensed cap did not run"
    return r, np.asarray(r["licensed_flow"]), np.asarray(r["licensed_cap"]), Pd


def test_h200_lands_once_from_2027q1_netted_in_every_run():
    """Pre-cap licensed stream = max(the package's scheduled stream, stock / 4 quarters) in steps 0-3 of every run, the package's
    stream elsewhere; what is added is never more than the stock (netted, not on top)."""
    from model.china import nonfab_unit

    _, _, _, grid, _ = _setup()
    P = _draws()
    c_h, cfg = _inputs(H200)
    c_p, _ = _inputs(PKG)
    h, _, _, Pd = _flows(P, c_h, cfg)
    p, _, _, _ = _flows(P, c_p, cfg)
    assert not np.asarray(h["licensed_eased"]).any()  # no fold: nothing eased
    _, cap_unit = nonfab_unit(Pd, cfg)
    stock_q = np.asarray(Pd["h200.hk_stock_m"]) * np.asarray(Pd["conv.h100e_per_h200"]) / np.asarray(cap_unit)
    n_land = grid.steps(c_h["licensed_stock_land_q"])
    assert n_land == 4 and grid.steps(c_h["licensed_stock_start_q"]) == 0
    pre_h, pre_p = np.asarray(h["licensed_precap"]), np.asarray(p["licensed_precap"])
    on = np.zeros(pre_h.shape, bool)
    on[:, :n_land] = True
    flow = on * (stock_q / (n_land * grid.dt_q))[:, None]
    assert np.allclose(pre_h, np.maximum(pre_p, flow), rtol=1e-12, atol=0)
    assert np.array_equal(pre_h[~on], pre_p[~on])
    landed = ((pre_h - pre_p) * grid.dt_q).sum(axis=1)
    assert np.all(landed <= stock_q + 1e-12) and np.all(landed >= 0) and np.any(landed > 0)


def test_h200_later_start_lands_at_steps_2_to_5_netted_and_capped():
    """D-RS-FILL238-02a (4): licensed_stock_start_q 2 lands the stock at steps 2-5 only (pre-cap stream = max(the package's scheduled
    stream, stock / 4) there, the package's elsewhere), never more than the stock, and the realized cumulative stays inside the cap."""
    from model.china import nonfab_unit

    _, _, _, grid, _ = _setup()
    P = _draws()
    c_h, cfg = _inputs(H200)
    c_h = dict(c_h, licensed_stock_start_q=2)
    c_p, _ = _inputs(PKG)
    for PP in (P, dict(P, **{"nonfab.licensed.cap": np.asarray(P["nonfab.licensed.cap"]) * 0.3})):
        h, _, cap, Pd = _flows(PP, c_h, cfg)
        p, _, _, _ = _flows(PP, c_p, cfg)
        _, cap_unit = nonfab_unit(Pd, cfg)
        stock_q = np.asarray(Pd["h200.hk_stock_m"]) * np.asarray(Pd["conv.h100e_per_h200"]) / np.asarray(cap_unit)
        n0, n_land = grid.steps(2), grid.steps(c_h["licensed_stock_land_q"])
        pre_h, pre_p = np.asarray(h["licensed_precap"]), np.asarray(p["licensed_precap"])
        on = np.zeros(pre_h.shape, bool)
        on[:, n0 : n0 + n_land] = True
        assert np.flatnonzero(on[0]).tolist() == [2, 3, 4, 5]
        flow = on * (stock_q / (n_land * grid.dt_q))[:, None]
        assert np.allclose(pre_h, np.maximum(pre_p, flow), rtol=1e-12, atol=0)
        assert np.array_equal(pre_h[~on], pre_p[~on])
        landed = ((pre_h - pre_p) * grid.dt_q).sum(axis=1)
        assert np.all(landed >= 0) and np.all(landed <= stock_q + 1e-12) and np.any(landed > 0)
        cum = np.cumsum(np.asarray(h["licensed_realized"]) * grid.dt_q, axis=1)
        assert np.all(cum <= cap + 1e-9), float(np.max(cum - cap))


def test_h200_realized_cumulative_licensed_never_exceeds_the_cap():
    from model import bchina_jit

    _, _, _, grid, _ = _setup()
    c_h, cfg = _inputs(H200)
    for P in (_draws(), dict(_draws(), **{"nonfab.licensed.cap": np.asarray(_draws()["nonfab.licensed.cap"]) * 0.3})):
        h, _, cap, _ = _flows(P, c_h, cfg)
        R = np.asarray(h["licensed_realized"])
        cum = np.cumsum(R * grid.dt_q, axis=1)
        assert np.all(cum <= cap + 1e-9), float(np.max(cum - cap))
        on = bchina_jit.ON
        try:
            bchina_jit.ON = False
            hn, _, _, _ = _flows(P, c_h, cfg)
        finally:
            bchina_jit.ON = on
        assert np.allclose(np.asarray(hn["licensed_realized"]), R, rtol=1e-12, atol=1e-15)


def test_h200_zero_stock_or_used_cap_changes_nothing_and_end_difference_reported():
    P = _draws()
    c_h, cfg = _inputs(H200)
    c_p, _ = _inputs(PKG)
    p, _ = _runs(P, c_p, cfg)
    z, _ = _runs(P, dict(c_h, licensed_stock=0.0), cfg)
    assert np.array_equal(np.asarray(z["C"]), np.asarray(p["C"]))
    P0 = dict(P, **{"nonfab.licensed.cap": np.zeros(batch.size(P))})
    h0, _ = _runs(P0, c_h, cfg)
    p0, _ = _runs(P0, c_p, cfg)
    assert np.array_equal(np.asarray(h0["C"]), np.asarray(p0["C"]))
    h, _ = _runs(P, c_h, cfg)
    d = (np.asarray(h["C"]) - np.asarray(p["C"]))[:, -1]
    assert np.all(np.isfinite(d))
    print(f"H200 alone, end-of-horizon C difference vs the package: median {np.median(d):.3f}, p5 {np.quantile(d, 0.05):.3f}, p95 {np.quantile(d, 0.95):.3f}")


def test_h200_batch_equals_per_draw():
    _check_batch_equals_per_draw(H200)


def test_grid_plan_pairs_the_new_states():
    gb, cfg, _, _, lib = _setup()
    assert gb.trigger_retal(lib, ALLIES) == "retal_tcf" and gb.trigger_retal(lib, H200) == "retal_tc"
    combos = [c["combo"] for c in gb.plan(lib, cfg)["core"]]
    assert len(combos) == len(set(combos))
    from library import combo_id

    for pol, ret in ((ALLIES, "retal_tcf"), (H200, "retal_tc")):
        assert combo_id(pol, ret, lib=lib) in combos and pol in combos


def _check_batch_equals_per_draw(pid):
    _, _, _, grid, _ = _setup()
    from model import bseries

    c, cfg = _inputs(pid)
    P = _draws(8, 5)
    Pd = bseries.derived(P, cfg)
    bb = bchina.simulate(Pd, cfg, grid)
    sb = bchina.simulate(Pd, cfg, grid, c, base=bb)
    for i in range(8):
        d = batch.draw(Pd, i)
        base = china.simulate(d, cfg, grid)
        r = china.simulate(d, cfg, grid, c, base=base)
        assert np.allclose(np.asarray(sb["C"])[i], np.asarray(r["C"]), rtol=0, atol=0), i
    return Pd
