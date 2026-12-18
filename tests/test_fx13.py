"""FX13 (review AR13): the delay dated on the baseline with its falls taken out (model.lag_basis falls_out; variant lag_basis_level),
the leased share of the frontier-usable starting stock bounded by the record (model.rent_fu_bound record; rent_fu_bound_one), Beijing's
lift of rationing latched (model.licensed_lift latch; licensed_lift_quarterly), the fitted memory in chip_rate's units (F5), the two
held slices (F2(b)) and the brief's sentences (F1(a), F2(a), F3(c), F6). Each rule before is its variant; the batch paths equal the
per-draw code and the kernel the numpy path."""

import functools

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bchina, bchina_jit, bseries, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows

OLD = {"lag_basis": "level", "rent_fu_bound": "one", "licensed_lift": "quarterly"}
NEW = {"lag_basis": "falls_out", "rent_fu_bound": "record", "licensed_lift": "latch"}
BOUND = "conv.fu.rent_share_max"

D345A = {
    "dom_n0": "none",
    "dom_n0_tied": False,
    "dom_tool_parts": "none",
    "stock0_basis": "output",
    "nonfab_unit": "x_unit",
    "west_perf": "fleet",
    "west_reroute": "instant",
    "cut_start_floor": "none",
    "lag_rule": "lagfix02",
    "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
    "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
    "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
    "licensed_hk_stock": "off",
    "rented_us_migration": "none",
    "us_stock_mirror": "off",
}  # D345a: every chain8b step carries D339's rule before


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    # D-PILZ-MERGE-ALLCOMPUTE-01: FX13's bound is on the frontier-usable stock (the default before; variant stock_fu_t2k)
    cfg = dict(cfg, model=dict(cfg["model"], **cfg["variants"]["stock_fu_t2k"]))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_flags_variants_sets_chain_and_unread_rows():
    cfg, table, _ = _setup()
    assert {k: cfg["model"][k] for k in NEW} == NEW
    v = cfg["variants"]
    assert v["lag_basis_level"] == {"lag_basis": "level"} and v["rent_fu_bound_one"] == {"rent_fu_bound": "one"}
    assert v["licensed_lift_quarterly"] == {"licensed_lift": "quarterly"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    for sp in ("lag_basis_level", "rent_fu_bound_one", "licensed_lift_quarterly"):
        assert sp in plan["robustness_rule"]["specs"] and sp in cfg["phase6"]["specs"], sp
    for name in ("pre_hc49", "chain8b_h49c", "chain8b_cc", "chain8b_dr", "chain8b_spl", "chain8b_tidy", "chain8b_memt"):
        assert {k: v[name][k] for k in OLD} == OLD, name
    obc = {
        "west_outbid_cap": "inside",
        "hbm_import_pace": "flat",
        "rf_ramp": "endpoints",
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }  # OBC's, HIP's, RFP's, FX16's, HBC's and v3's rented run-off's rules before, in every step before their own
    assert (
        v["chain8b_fx11"] == D345A | OLD | obc
        and v["chain8b_fx13a"]
        == {
            "dom_n0": "none",
            "dom_n0_tied": False,
            "dom_tool_parts": "none",
            "stock0_basis": "output",
            "nonfab_unit": "x_unit",
            "west_perf": "fleet",
            "west_reroute": "instant",
            "cut_start_floor": "none",
            "lag_rule": "lagfix02",
            "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
            "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
            "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
            "licensed_hk_stock": "off",
            "rented_us_migration": "none",
            "us_stock_mirror": "off",
            "rent_fu_bound": "one",
            "licensed_lift": "quarterly",
        }
        | obc
    )
    assert (
        v["chain8b_fx13b"]
        == {
            "dom_n0": "none",
            "dom_n0_tied": False,
            "dom_tool_parts": "none",
            "stock0_basis": "output",
            "nonfab_unit": "x_unit",
            "west_perf": "fleet",
            "west_reroute": "instant",
            "cut_start_floor": "none",
            "lag_rule": "lagfix02",
            "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
            "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
            "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
            "licensed_hk_stock": "off",
            "rented_us_migration": "none",
            "us_stock_mirror": "off",
            "licensed_lift": "quarterly",
        }
        | obc
        and v["chain8b_fx13c"] == D345A | obc
    )
    assert [st["step"] for st in cfg["phase8b"]["chain"][-14:-3]] == [
        "FX11 licensed cap",
        "FX13 lag basis",
        "FX13 offshore bound",
        "FX13 ration latch",
        "OBC outbid outside",
        "HIP hbm buildout",
        "RFP rf pace",
        "FX16 response cap",
        "HBC hbm beta",
        "v3 allies values",
        "v3 rented runoff",
    ]  # D-HC-66's two steps (v4 west channels, v4 power values) after
    assert cfg["phase8b"]["chain"][-1]["variant"] == "default"
    changes = yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]
    assert changes["FX13 offshore bound"] == [f"{BOUND}.{t}" for t in ("T1k", "T2k", "T10k")] and changes["FX13 lag basis"] == []
    assert {"licensed_lift", "rent_fu_bound"} <= set(sides.verified()[1])  # China-only settings
    assert "lag_basis" not in sides.verified()[0] and "lag_basis" not in sides.verified()[1]  # read on both sides (the delay layer)
    u = unread_rows(cfg, table.index)
    assert f"{BOUND}.T2k" not in u and f"{BOUND}.T1k" in u and f"{BOUND}.T10k" in u
    assert all(f"{BOUND}.{t}" in unread_rows(_with(cfg, rent_fu_bound="one"), table.index) for t in ("T1k", "T2k", "T10k"))
    assert f"{BOUND}.T10k" not in unread_rows(_with(cfg, fu_threshold="T10k"), table.index)
    t = table.loc[[f"{BOUND}.{x}" for x in ("T1k", "T2k", "T10k")]]
    assert list(t.value_central.astype(float)) == [0.733, 0.764, 0.851] and (t.value_low == "").all() and (t.value_high == "").all()


def test_held_slices_carry_the_two_rows():
    cfg, table, _ = _setup()
    b = {x["name"]: x for x in cfg["held_slices"]["blocks"]}
    assert b["light_src_r_keep"]["param"] == "litho.light_src.r_keep" and b["light_src_r_keep"]["values"] == [0.05, 0.5, 0.95]
    assert b["cut_effectiveness_part"]["param"] == "scenario.cut_effectiveness.part" and b["cut_effectiveness_part"]["values"] == [0.1, 0.7, 1.0]
    for x in ("light_src_r_keep", "cut_effectiveness_part"):  # every held value inside the row's range
        lo, hi = float(table.loc[b[x]["param"], "value_low"]), float(table.loc[b[x]["param"], "value_high"])
        assert all(lo <= v <= hi for v in b[x]["values"])


# --- F3(a): the lag's basis ----------------------------------------------------------------------------------------------------------


def _stepped(n=36, g=0.103, g2=0.131, drop=0.254, at=5):
    """A baseline growing g a quarter that falls `drop` (log) at quarter `at` and then grows g2: draw 0 of run p6-dcac0e43cb4c."""
    x = np.r_[np.arange(at) * g, (at - 1) * g - drop + np.arange(1, n - at + 1) * g2]
    return np.exp(x)


def test_falls_out_leaves_a_path_without_falls_as_it_is():
    c0 = np.exp(0.1 * np.arange(36))
    cs = c0 * np.exp(-0.25 * (np.arange(36) > 8))
    assert phase2.falls_out(np.log(c0)) is None
    for i in range(2):
        assert np.array_equal(phase2.lag(cs, c0, "falls_out")[i], phase2.lag(cs, c0, "level")[i])


def test_a_fall_in_the_baseline_reads_as_no_months():
    c0 = _stepped()
    assert np.all(phase2.lag(c0, c0, "falls_out")[0] == 0)  # no cut is no delay
    cs = c0.copy()
    cs[3] *= 1.003  # +0.3% before the fall, -0.4% at it (draw 0's quarters 3, 4)
    cs[5] *= 0.996
    old, new = 3 * phase2.lag(cs, c0, "level")[0], 3 * phase2.lag(cs, c0, "falls_out")[0]
    # the level basis read the fall's width as months (abs(old[5]) > 3) until D-RS-LAGFIX-06: the fall is now a pause the baseline
    # recovers from, so the level basis also reads the 0.4% gap at g_avg (0.10 months; recorded in D-RS-LAGFIX-06c)
    assert abs(old[5]) < 0.2 and abs(new[5]) < 0.2 and abs(new[3]) < 0.2
    cs = c0 * 0.97  # a 3% loss throughout: a constant delay away from the fall
    d = phase2.lag(cs, c0, "falls_out")[0]
    assert np.allclose(d[1:5], np.log(1 / 0.97) / 0.103) and np.allclose(d[7:], np.log(1 / 0.97) / 0.131)


def test_falls_out_carries_the_last_rise():
    x0 = np.log(np.array([1.0, 1.1, 1.2, 0.9, 1.0, 0.95, 1.05]))
    off = phase2.falls_out(x0)
    inc = np.diff(x0)
    want = np.cumsum(np.r_[0, 0, 0, inc[1] - inc[2], 0, inc[3] - inc[4], 0])
    assert np.allclose(off, want)
    assert np.all(np.diff(x0 + off) > 0)
    assert np.allclose(phase2.falls_out(np.log(np.array([1.0, 0.9, 1.0]))), [0, 1e-3 - np.log(0.9), 1e-3 - np.log(0.9)])  # none before: 1e-3


def test_batch_lag_equals_per_draw_lag():
    rng = np.random.default_rng(13)
    N, n = 300, 37
    g = rng.normal(0.08, 0.05, (N, n))
    g[:, 0] = 0
    for i in np.flatnonzero(rng.random(N) < 0.4):
        g[i, rng.integers(2, 20)] -= rng.uniform(0.05, 0.5)
    c0 = np.exp(np.cumsum(g, 1))
    cs = c0 * np.exp(-np.abs(rng.normal(0, 0.05, (N, n))) * np.linspace(0, 1, n)) * np.where(rng.random((N, n)) < 0.1, 1.003, 1)
    cs[:5] = c0[:5]
    for basis in ("level", "falls_out"):
        d, c = bseries.lag(cs, c0, basis)
        for i in range(N):
            e, f = phase2.lag(cs[i], c0[i], basis)
            assert np.array_equal(d[i], e) and np.array_equal(c[i], f), (basis, i)
    flat = ~(np.diff(np.log(c0), axis=1) < 0).any(axis=1)
    assert flat.any() and np.array_equal(bseries.lag(cs, c0, "falls_out")[0][flat], bseries.lag(cs, c0, "level")[0][flat])


def test_series_reads_the_flag():
    cfg, table, grid = _setup()
    assert phase2.lag_basis(cfg) == "falls_out" and phase2.lag_basis(_with(cfg, lag_basis="level")) == "level"
    assert phase2.lag_basis({"model": {}}) == "level"  # a config without the key: the rule before


# --- F3(b): the bound on the leased share ---------------------------------------------------------------------------------------------


def test_the_leased_share_of_the_starting_stock_is_bounded_by_the_record():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 6, 701)
    # the bound is on the starting stock before any remote-access rule: the rule is held off (rule_u above rule_prob). Since D302
    # (cut_lag_q 0|0|0) the drawn rule's step is 2027Q1 itself, so with it on the leased pool at step 0 is already cut by rule_reach;
    # this draw's cut_lag_q had rounded to step 1 under the old 0|0|1
    p = dict(batch.draw(P, 0), **{"conv.rent_stock0": 0.5, "conv.N_Z0_quarters": 40.0, "conv.fu.N_Z0_quarters.T2k": 5.0, "nonfab.rented.rule_u": 1.0})
    share = lambda c: (lambda b: b["rented"][0] / b["N_Z"][0])(china.simulate(p, c, grid))  # noqa: E731
    assert share(cfg) == pytest.approx(p[f"{BOUND}.T2k"], rel=1e-12)
    assert share(_with(cfg, rent_fu_bound="one")) == pytest.approx(1.0, rel=1e-12)  # the rule before: the whole stock leased
    q = dict(p, **{"conv.rent_stock0": 0.1, "conv.N_Z0_quarters": 10.0, "conv.fu.N_Z0_quarters.T2k": 10.0})
    b1, b2 = china.simulate(q, cfg, grid), china.simulate(q, _with(cfg, rent_fu_bound="one"), grid)  # below the bound: the same
    assert all(np.array_equal(b1[k], b2[k]) for k in ("C", "N_Z", "rented", "made"))
    p10 = dict(p, **{"conv.fu.N_Z0_quarters.T10k": 5.0})
    b10 = china.simulate(p10, _with(cfg, fu_threshold="T10k"), grid)
    assert b10["rented"][0] / b10["N_Z"][0] == pytest.approx(p[f"{BOUND}.T10k"], rel=1e-12)


# --- F4: the latch ------------------------------------------------------------------------------------------------------------------


def _forced_ration(cfg, table, grid, n=12, seed=703):
    """Draws in the ration state (u 0.5, fill_prob 0) with kappa set so that the switch test passes in some quarter and fails in a
    later one under the rule before (the threshold between the shortfall before and after its first fall): s, the lagged shortfall in
    China's own output, does not depend on the switch."""
    P = _P(table, cfg, n, seed)
    S = phase2.specs(cfg)[0]["M"]
    out = []
    for i in range(n):
        p = dict(batch.draw(P, i), **{"nonfab.licensed.u": 0.5, "nonfab.licensed.fill_prob": 0.0, "nonfab.response.lag_q": 1.0})
        base = china.simulate(p, cfg, grid)
        z = china.simulate(p, cfg, grid, S, base=base)
        s = np.maximum(0.0, 1.0 - z["made"] / np.maximum(base["made"], 1e-9))
        k = np.flatnonzero((s[:-1] > 0.02) & (np.diff(s) < -1e-3))  # the first fall in the shortfall
        if k.size:
            thr = 0.5 * (s[k[0]] + s[k[0] + 1])  # passes after quarter k (or earlier), fails after quarter k + 1
            out.append((dict(p, **{"nonfab.licensed.kappa": 0.5 / thr}), s, thr))
    return out


def test_the_lift_once_taken_is_held():
    cfg, table, grid = _setup()
    S = phase2.specs(cfg)[0]["M"]
    cases = _forced_ration(cfg, table, grid)
    assert cases, "no draw with a lift that the rule before would undo"
    differ = 0
    for p, s, thr in cases:
        base = china.simulate(p, cfg, grid)
        lat = china.simulate(p, cfg, grid, S, base=base)
        qtr = china.simulate(p, _with(cfg, licensed_lift="quarterly"), grid, S, base=base)
        on = np.r_[False, s[:-1] > thr]  # the test at each step (lag one step)
        t0 = int(np.argmax(on))
        lic_l, lic_q = lat["nonfab"]["licensed"], qtr["nonfab"]["licensed"]
        assert np.array_equal(lic_l[:t0], lic_q[:t0]) and np.array_equal(lat["made"], qtr["made"])
        assert lic_l[t0] == lic_q[t0]  # the first lift: the same flow
        off = np.flatnonzero(~on[t0:]) + t0  # quarters the rule before drops the lift again
        differ += bool(off.size and not np.array_equal(lic_l[off], lic_q[off]))
    assert differ  # the latch acts where the rule before undoes the lift


@pytest.mark.parametrize("variant", [None, "lag_basis_level", "rent_fu_bound_one", "licensed_lift_quarterly"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant]) if variant else cfg
    P = _P(table, c, 4, 709)
    pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
    bo, _ = bseries.series(P, c, grid, pairs)
    for i in range(4):
        o, _ = phase2.series(batch.draw(P, i), c, grid, pairs)
        for key, row in o.items():
            for k, x in row.items():
                assert np.allclose(bo[key][k][i], x, rtol=1e-9, atol=1e-12, equal_nan=True), (variant, key, k, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("rule", ["latch", "quarterly"])
def test_kernel_equals_numpy_path(rule):
    cfg, table, grid = _setup()
    c = _with(cfg, licensed_lift=rule)
    n = 16
    Pb = dict(_P(table, c, n, 711))
    Pb.update(
        {
            "nonfab.licensed.u": np.full(n, 0.5),
            "nonfab.licensed.fill_prob": np.zeros(n),
            "nonfab.response.lag_q": np.ones(n),
            "nonfab.licensed.kappa": np.linspace(2.0, 60.0, n),
        }
    )  # ration draws whose switch passes and fails at various shortfalls
    S = phase2.specs(c)[0]["M"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(Pb, c, grid, full=True)
            out[on] = (b, bchina.simulate(Pb, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in ("C", "N_Z", "made", "mem_fitted"):
        for j in (0, 1):
            assert np.array_equal(out[True][j][k], out[False][j][k]), (k, j)
    assert np.array_equal(out[True][1]["nonfab"]["licensed"], out[False][1]["nonfab"]["licensed"])


# --- F5: the fitted memory's units ---------------------------------------------------------------------------------------------------


def test_mem_fitted_is_in_chip_rates_units():
    cfg, table, grid = _setup()
    assert cfg["model"]["chip_growth_hbm"] == "logic" and cfg["model"]["memory_tiers"]
    P = _P(table, cfg, 3, 719)
    for i in range(3):
        p = batch.draw(P, i)
        a = china.simulate(p, cfg, grid)
        b = china.simulate(p, _with(cfg, chip_growth_hbm="all"), grid)  # no grown units: the store is the fitted memory itself
        assert np.all(a["mem_fitted"] >= 0) and np.all(b["mem_fitted"] >= 0)
        _, info = phase2.series(p, cfg, grid, [("M", "TC")])
        assert info["mem_fitted_share"] == pytest.approx(a["mem_fitted"].sum() / a["chip_rate"].sum(), rel=1e-12)
        assert info["mem_fitted_share"] < 3  # AR13: up to 44 when the grown units were divided by ungrown


# --- the brief's sentences -----------------------------------------------------------------------------------------------------------


def test_brief_sentences_follow_the_config(tmp_path):
    from pipeline.reports import decision_brief as DB

    cfg, _, _ = _setup()
    run = tmp_path
    (run / "outputs").mkdir()
    pu = pd.DataFrame({"param": ["nonfab.rented.rule_reach", "nonfab.rented.fu_share", f"{BOUND}.T2k"], "value_central": ["0.5", "1", "0.764"]})
    X = pd.DataFrame(
        {
            "draw": range(4),
            "conv.rent_stock0": [0.1, 0.2, 0.5, 0.5],
            "conv.N_Z0_quarters": [10, 16, 40, 40],
            "conv.fu.N_Z0_quarters.T2k": [10, 10, 5, 20],
            "conv.compliant_stock0": 0.0,
            "conv.output_mh100e_q": 0.36,
            "nonfab.compliant.fu_share.T2k": 0.5,
        }
    )
    X.to_parquet(run / "outputs" / "draw_parameters.parquet")
    sh = DB.leased_share(run, cfg, pu)
    assert np.allclose(sh, [0.1, 0.32, 0.764, 0.764])  # 4 and 1 bounded at T2k's 0.764
    assert np.allclose(DB.leased_share(run, _with(cfg, rent_fu_bound="one"), pu), [0.1, 0.32, 1.0, 1.0])

    class S:
        pass

    s = S()
    s.cfg, s.run_dir, s.params_used = cfg, run, pu
    new = DB.lag_basis_sentence(s)
    assert "falls_out" in new and "reads as no delay" in new and "a central 50% of it" in new and "median 54%" in new
    s.cfg = _with(cfg, lag_basis="level")
    old = DB.lag_basis_sentence(s)
    assert "level" in old and "can read as months" in old
    s.cfg = _with(cfg, lag_basis="level", rented_rule="none")
    assert DB.lag_basis_sentence(s) == ""


def test_brief_band_ends_and_tail(tmp_path):
    from pipeline.reports import decision_brief as DB

    run = tmp_path / "r1"
    (run / "outputs").mkdir(parents=True)
    rows = []
    rng = np.random.default_rng(3)
    for a in DB.BAND_ROWS:
        for d in range(50):
            ch, we = max(0.0, rng.normal(2, 2)), max(0.0, rng.normal(0.5, 1))
            for ser, v in (("relative_installed", ch - we), ("delay_china_installed", ch), ("delay_west_installed", we)):
                rows.append(dict(slice="p-central_op-defect", draw=d, allied=a, retaliation="TC", series=ser, q_since_cut=16, value=v))
    pd.DataFrame(rows).to_parquet(run / "outputs" / "draws.parquet")
    res = tmp_path / "res"
    res.mkdir()
    pd.DataFrame(
        [
            dict(
                run="r1",
                row=r,
                draw=i,
                value=5.0 + i,
                scanner_uptime=0.5,
                fade_ai=0.7,
                parts_loss=0.5,
                fade_loss=0.3,
                litho_limit="light_src",
                bind="hbm_thin" if (r == "M-full" and i < 8) else "litho",
                bind_hbm=(r == "M-full" and i < 8),
                tools_reach=0.2,
                top=0.9,
            )
            for r in ("M", "M-full")
            for i in range(10)
        ]
    ).to_csv(res / DB.TAIL_FILE, index=False)
    old = DB.HI.RESULTS
    try:
        DB.HI.RESULTS = res

        class S:
            pass

        s = S()
        s.run, s.run_dir = "r1", run
        ends = " ".join(DB.band_ends_lines(s))
        tail = " ".join(DB.tail_parts_sentence(s))
        s.run = "other"  # a file that does not name the run: no tail clauses
        ends_other, tail_other = " ".join(DB.band_ends_lines(s)), DB.tail_parts_sentence(s)
    finally:
        DB.HI.RESULTS = old
    d = DB.q16_draws(run, ("relative_installed", "delay_china_installed", "delay_west_installed"))
    assert d is not None and len(d) == 150
    neg = int((d["relative_installed"] < -1e-9).sum())
    assert f"({neg:,} of the 150 draws of the three rows)" in ends and "the West's delay exceeds China's" in ends
    assert "80% bind at 16 quarters on an HBM back-end group" in ends and "a median 0.20" in ends
    assert "Full priority's positive tail" not in ends_other and tail_other == []
    assert "a median 0.50 of their no-cut uptime" in tail and "leaves them 0.70" in tail and "more of the scanners' throughput" in tail
    assert "the light source in 10 of 10" in tail
    assert DB.tail_share(0.9) == "tenth" and DB.tail_split("other", res) is None


def test_brief_states_the_latch_and_the_caps_horizon():
    from pipeline.reports import decision_brief as DB

    cfg, _, _ = _setup()
    new, old = DB.dr_text(cfg), DB.dr_text(_with(cfg, licensed_lift="quarterly"))
    assert "once lifted, keeps it lifted" in new and "once lifted" not in old
    assert "a cumulative total over the run" in new and "a cumulative total over the run" not in DB.dr_text(_with(cfg, licensed_cap=False))
    for sp in ("lag_basis_level", "rent_fu_bound_one", "licensed_lift_quarterly"):
        assert sp in DB.BESIDE_SPECS and "the rule before FX13" in DB.BESIDE_SPECS[sp]
    assert set(DB.HELD_TEXT) >= {"light_src_r_keep", "cut_effectiveness_part"}
