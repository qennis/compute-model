"""Block DR (review FE2 F1): China's demand-side response to the cut (model.demand_response on; china.demand_setup), and the 2025-26
compliant cards in the starting stock (model.compliant_stock0 in). The response is in the scenario arm only, never lowers a stream,
never lets the licensed stream past the US cap, acts before the lever's and the measures' reach, and is nothing at kappa = e = 0; the
rules before (demand_response_off, compliant_stock0_none) reproduce the rest; the batch paths equal per draw."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import EPS, apply_overrides, load_params, make_grid, sample, sampling_args


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    # D-PILZ-MERGE-ALLCOMPUTE-01: written on the frontier-usable default (variant stock_fu_t2k now)
    cfg = dict(cfg, model=dict(cfg["model"], **cfg["variants"]["stock_fu_t2k"]))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _variant(cfg, name):
    return _with(cfg, **cfg["variants"][name])


@functools.cache
def _P(n, seed, legacy=False):
    """legacy (D-RS-A5COMBO-01a): the cut-start draw before the statutory floor (cut_start_floor none)."""
    cfg, table, _ = _setup()
    if legacy:
        cfg = _with(cfg, cut_start_floor="none")
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def w_s(p, cfg):
    """The smuggled stream's share of the counted stock (stock_def fu: its FU share; else 1)."""
    return p[f"nonfab.smuggled.fu_share.{cfg['model'].get('fu_threshold', 'T2k')}"] if cfg["model"].get("stock_def") == "fu" else 1.0


def _ration(p):
    """A draw in the ration state, made sure to switch at the first shortfall (u just above fill_prob, a large kappa), with a smuggled
    response (its row is 0 on the record) to exercise that path."""
    return dict(p, **{"nonfab.licensed.u": min(1.0, p["nonfab.licensed.fill_prob"] + 1e-6), "nonfab.licensed.kappa": 3.0, "nonfab.smuggled.e_short": 0.5})


def test_flags_variants_and_sets():
    cfg, table, _ = _setup()
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert cfg["model"]["demand_response"] in ("on", "off")
    assert cfg["variants"]["demand_response_off"] == {"demand_response": "off"}
    assert cfg["variants"]["compliant_stock0_none"] == {"compliant_stock0": "none"}
    for v in ("demand_response_off", "compliant_stock0_none"):
        assert v in plan["robustness_rule"]["specs"] and v in cfg["phase6"]["specs"]
    assert {"demand_response", "compliant_stock0"} <= set(sides.verified()[1])  # China-only settings
    for row in ("nonfab.licensed.kappa", "nonfab.response.lag_q", "nonfab.smuggled.e_short", "conv.compliant_stock0"):
        assert row in table.index
    for v in ("pre_hc49", "chain8b_cgh"):  # the old-rule sets carry both rules before
        assert cfg["variants"][v]["demand_response"] == "off" and cfg["variants"][v]["compliant_stock0"] == "none"


def test_baseline_untouched_and_off_is_the_rule_before():
    cfg, _, grid = _setup()
    P = _P(3, 61)
    M = phase2.specs(cfg)[0]["M"]
    off = _with(cfg, demand_response="off")
    for i in range(3):
        p = batch.draw(P, i)
        b_on, b_off = china.simulate(p, cfg, grid), china.simulate(p, off, grid)
        for k in ("N_Z", "C", "made", "inflow"):
            assert np.array_equal(b_on[k], b_off[k]), k  # the baseline has no shortfall: no response
        # kappa = e = 0: the scenario is the rule before, bit for bit
        p0 = dict(p, **{"nonfab.licensed.kappa": 0.0, "nonfab.smuggled.e_short": 0.0})
        z0 = china.simulate(p0, cfg, grid, M, base=china.simulate(p0, cfg, grid))
        zo = china.simulate(p0, off, grid, M, base=china.simulate(p0, off, grid))
        for k in ("N_Z", "C", "inflow"):
            assert np.array_equal(z0[k], zo[k]), k


@pytest.mark.parametrize("mode", ["replace", "share"])
def test_response_lifts_rationing_within_the_cap_and_never_lowers_a_stream(mode):
    # D-PILZ-MERGE-SMUGGLING-03: under the default (replace) and the rule before (share)
    cfg, _, grid = _setup()
    cfg = _with(cfg, smuggled_response=mode)
    # D-RS-A5COMBO-01a: pinned to the draw before the floor. The check needs, in every draw, steps before the licensed switch where
    # the shortfall is all smuggled's; seed 67's draws were chosen with their cut at 2027Q1-Q2, and the floor (2027Q3 on) leaves one
    # draw without such a window. The response's mechanics do not depend on the cut quarter, so the draws are kept, not the check moved.
    P = _P(4, 67, legacy=True)
    M = phase2.specs(cfg)[0]["M"]
    off = _with(cfg, demand_response="off")
    switched = 0
    for i in range(4):
        p = _ration(batch.draw(P, i))
        base = china.simulate(p, cfg, grid)
        on, no = china.simulate(p, cfg, grid, M, base=base), china.simulate(p, off, grid, M, base=base)
        assert not on["licensed_fill"]  # the drawn state is ration
        assert np.all(on["nonfab"]["smuggled"] >= no["nonfab"]["smuggled"] * (1 - 1e-12))
        # licensed: the switched flow and the ration flow share the cap (FX11), so a switch can bring the cap forward; the licensed
        # chips so far are never fewer
        assert np.all(np.cumsum(on["nonfab"]["licensed"]) >= np.cumsum(no["nonfab"]["licensed"]) * (1 - 1e-12))
        for k in ("rented", "stockpile", "compliant"):
            assert np.array_equal(on["nonfab"][k], no["nonfab"][k]), k  # no response on the other streams
        assert np.all(on["N_Z"] >= no["N_Z"] * (1 - 1e-12))
        # the lagged shortfall drives the smuggled stream: on / off = 1 + e x s(t - L)
        L = max(1, grid.steps(p["nonfab.response.lag_q"]))
        s = np.maximum(0.0, 1.0 - on["made"] / np.maximum(base["made"], EPS))
        s_l = np.concatenate((np.zeros(L), s[:-L]))
        ok = no["nonfab"]["smuggled"] > 0
        # where the stock is short of the baseline's by more than the response adds (FX11's cap does not bind)
        ok &= (on["nonfab"]["smuggled"] - no["nonfab"]["smuggled"]) * grid.dt_q * w_s(p, cfg) < np.maximum(0.0, base["N_Z"] - on["N_Z"]) * (1 - 1e-9)
        ok &= np.cumsum(on["nonfab"]["licensed"] != no["nonfab"]["licensed"]) == 0  # before the switch: the whole shortfall is smuggled's
        if mode == "replace":  # D-PILZ-MERGE-SMUGGLING-03: where the one-for-one bound binds, the extra chips are the domestic chips lost
            w_m = p[f"conv.fu.share_new.{cfg['model'].get('fu_threshold', 'T2k')}"] if cfg["model"].get("stock_def") == "fu" else 1.0
            lost = np.concatenate((np.zeros(L), (base["made"] - on["made"])[:-L])) * w_m * grid.dt_q
            extra = (on["nonfab"]["smuggled"] - no["nonfab"]["smuggled"]) * grid.dt_q * w_s(p, cfg)
            free = extra < lost * (1 - 1e-9)
            assert np.all(extra <= np.maximum(lost, 0.0) * (1 + 1e-9) + 1e-15)  # never more than one chip per chip lost
            assert np.allclose(extra[ok & ~free], np.maximum(lost, 0.0)[ok & ~free], rtol=1e-9, atol=0)
            assert (ok & ~free).any() or (ok & free).any()
            ok &= free
        else:
            assert ok.any()
        assert np.allclose(on["nonfab"]["smuggled"][ok] / no["nonfab"]["smuggled"][ok], (1 + p["nonfab.smuggled.e_short"] * s_l)[ok], rtol=1e-12)
        # within the cap: where the response raises the licensed flow, every licensed chip so far stays within the US cap
        start = base["chip_rate"][0]
        sc, unit = china.nonfab_unit(p, cfg)  # D-RS-F1R-01: the streams x sc and the cap / unit in the model's unit
        cap = p["nonfab.licensed.cap"] / unit * start
        up = on["nonfab"]["licensed"] > no["nonfab"]["licensed"] * (1 + 1e-12)
        switched += bool(up.any())
        cum = np.cumsum(on["nonfab"]["licensed"]) * grid.dt_q
        assert np.all(cum[up] <= cap * (1 + 1e-9))
        assert np.all(on["nonfab"]["licensed"][up] <= p["nonfab.licensed.share_fill"] * sc * start * (1 + 1e-9))
    assert switched  # the test exercised a switch


def test_a_measure_that_closes_the_channel_carries_no_response():
    cfg, _, grid = _setup()
    P = _P(3, 71)
    c = _variant(cfg, "measures_all")  # RASA, the Chip Security Act (smuggled) and AI OVERWATCH (licensed)
    off = _with(c, demand_response="off")
    M = phase2.specs(c)[0]["M"]
    for i in range(3):
        # the measures reach all of their streams: from their start, nothing is left to answer with
        p = dict(_ration(batch.draw(P, i)), **{"nonfab.smuggled.reach.NDAA": 1.0, "nonfab.licensed.reach.NDAA": 1.0})
        on = china.simulate(p, c, grid, M, base=china.simulate(p, c, grid))
        no = china.simulate(p, off, grid, M, base=china.simulate(p, off, grid))
        for k in ("licensed", "smuggled"):
            closed = no["nonfab"][k] == 0
            assert closed.any() and np.all(on["nonfab"][k][closed] == 0), k
        # a measure that reaches part of a stream scales the response with it: on / off is the response's own factor
        q = dict(p, **{"nonfab.smuggled.reach.NDAA": 0.5})
        base = china.simulate(q, c, grid)
        on, no = china.simulate(q, c, grid, M, base=base), china.simulate(q, off, grid, M, base=china.simulate(q, off, grid))
        L = max(1, grid.steps(q["nonfab.response.lag_q"]))
        s = np.maximum(0.0, 1.0 - on["made"] / np.maximum(base["made"], EPS))
        s_l = np.concatenate((np.zeros(L), s[:-L]))
        ok = no["nonfab"]["smuggled"] > 0
        assert np.allclose(on["nonfab"]["smuggled"][ok] / no["nonfab"]["smuggled"][ok], (1 + q["nonfab.smuggled.e_short"] * s_l)[ok], rtol=1e-12)


@pytest.mark.parametrize("kernel", [True, False])
def test_batch_equals_per_draw(monkeypatch, kernel):
    if kernel and not bchina_jit.ON:
        pytest.skip("numba not available")
    monkeypatch.setattr(bchina_jit, "ON", kernel)
    cfg, _, grid = _setup()
    P = dict(_P(4, 73))  # a large kappa and a smuggled response, so that both paths of the response run
    P["nonfab.licensed.kappa"] = np.full_like(np.asarray(P["nonfab.licensed.kappa"], float), 3.0)
    P["nonfab.smuggled.e_short"] = np.full_like(np.asarray(P["nonfab.licensed.kappa"], float), 0.5)
    for c in (
        cfg,
        _variant(cfg, "stock_all"),
        _variant(cfg, "measures_all"),
        _variant(cfg, "licensed_cap_off"),
        _variant(cfg, "stock_in_china"),
        _variant(cfg, "compliant_stock0_none"),
    ):
        specs = phase2.specs(c)[0]
        bb = bchina.simulate(P, c, grid)
        for s in ("M", "M-fold"):
            bm = bchina.simulate(P, c, grid, specs[s], base=bb)
            for i in range(4):
                p = batch.draw(P, i)
                zb = china.simulate(p, c, grid)
                zm = china.simulate(p, c, grid, specs[s], base=zb)
                for zz, b in ((zb, bb), (zm, bm)):
                    for k in ("C", "N_Z", "inflow"):
                        assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (s, i, k)
                    for k in china.nonfab_keys(c["model"]):
                        assert np.allclose(b["nonfab"][k][i], zz["nonfab"][k], rtol=1e-9, atol=0), (s, i, k)


def test_compliant_stock0_adds_the_cards_to_the_starting_stock():
    cfg, _, grid = _setup()
    P = _P(3, 79)
    tier = cfg["model"].get("fu_threshold", "T2k")
    for c, wk, n0 in ((_variant(cfg, "stock_all"), None, "conv.N_Z0_quarters"), (cfg, f"nonfab.compliant.fu_share.{tier}", f"conv.fu.N_Z0_quarters.{tier}")):
        none = _with(c, compliant_stock0="none")
        seen = set()
        # three sampled draws, and draw 0 with the leased share at its high end and a large all-chips stock, so that FX13's record bound
        # binds under stock_def fu (both branches of the leased-pool relation below are exercised)
        for i in range(4):
            # no drawn remote-access rule: since D-HC-69 it is in force from step 0 and cuts the leased pool there, which this
            # starting-stock identity does not describe (the rule's own tests cover it)
            p = dict(batch.draw(P, i if i < 3 else 0), **{"nonfab.rented.rule_prob": 0.0})
            if i == 3:
                p.update({"conv.rent_stock0": 0.5, "conv.N_Z0_quarters": 38.2})
            a, b = china.simulate(p, c, grid), china.simulate(p, none, grid)
            w = p[wk] if wk else 1.0
            # the starting stock (quarters of t=0 output) gains conv.compliant_stock0 / conv.output_mh100e_q at the FU share
            extra = p["conv.compliant_stock0"] / p["conv.output_mh100e_q"] * w
            assert np.isclose(a["N_Z"][0] / b["N_Z"][0], 1 + extra / p[n0], rtol=1e-9), i
            # owned cards: the leased pool keeps its quantity, unless FX13's record bound (conv.fu.rent_share_max) caps the leased share
            # of the stock without the cards; the cards then enlarge the stock the bound reads, so the pool is larger with them.
            # Exactly (china.simulate / bchina: rent0 = min(top, u / stock) with u = conv.rent_stock0 x conv.N_Z0_quarters x the rented
            # FU share), the leased pool at t=0 is min(top, u / (n0 + extra)) x (n0 + extra) with the cards against
            # min(top, u / n0) x n0 without: 1 where the bound does not bind.
            fu_record = c["model"].get("stock_def") == "fu" and c["model"].get("rent_fu_bound") == "record"
            top = p[f"conv.fu.rent_share_max.{tier}"] if fu_record else 1.0
            u = p["conv.rent_stock0"] * p["conv.N_Z0_quarters"] * (p["nonfab.rented.fu_share"] if wk else 1.0)
            n_a, n_b = p[n0] + extra, p[n0]
            ratio = min(top, u / n_a) * n_a / (min(top, u / n_b) * n_b)
            binds = u / n_b > top
            assert np.isclose(a["rented"][0] / b["rented"][0], ratio, rtol=1e-12, atol=0), i
            if not binds:
                assert ratio == pytest.approx(1.0, rel=1e-15, abs=0)
                assert np.allclose(a["rented"], b["rented"], rtol=1e-12, atol=0)
            else:  # the cards relax the bound: the leased pool is larger at t=0 and never smaller after
                assert ratio > 1 and (a["rented"] >= b["rented"] * (1 - 1e-12)).all()
            seen.add(bool(binds))
            assert np.array_equal(a["made"], b["made"])
        assert seen == ({False, True} if c["model"].get("stock_def") == "fu" else {False})


# FX11 (review AR11 #2, #3): the smuggled response restores and never over-restores the stock; the US cap binds the ration flow too.
HIGH = {"nonfab.smuggled.e_short": 2.0, "nonfab.licensed.kappa": 1.5, "nonfab.response.lag_q": 1.0}  # the response rows' high end
CORNER = {"nonfab.licensed.share_ration": 0.15, "nonfab.licensed.growth_q_ration": 0.05}  # AR11's ration corner


def test_the_response_never_over_restores_the_stock():
    """FX11 (AR11 #2, as decided): what the response's extra flows add to the stock at step t, the switched licensed flow less
    the ration flow it replaces and the smuggled flow's rise, are together at most the stock's shortfall against the baseline at t,
    max(0, N_Z(baseline) - N_Z), licensed first; with the response rows at their high end and half the draws forced to switch. The cap
    binds on each stream in some draw; with e_short = 0 the smuggled stream is the rule before's, bit for bit. Under stock_def all, no
    lever reach (import_cut false) and licensed_cap true (the ration flow is then the same in both arms) a stream's addition to the
    stock is its flow x dt."""
    cfg, _, grid = _setup()
    c = _with(_variant(cfg, "stock_all"), import_cut=False, licensed_cap=True)  # stockpiling on: above the baseline before the cut
    off = _with(c, demand_response="off")
    M = phase2.specs(c)[0]["M"]
    P = _P(12, 23)
    bound = {"licensed": 0, "smuggled": 0}
    for i in range(12):
        p = dict(batch.draw(P, i), **HIGH)
        if i % 2:
            p = dict(_ration(p), **{k: v for k, v in HIGH.items() if k != "nonfab.licensed.kappa"})
        base = china.simulate(p, c, grid)
        on, no = china.simulate(p, c, grid, M, base=base), china.simulate(p, off, grid, M, base=china.simulate(p, off, grid))
        extra = {k: (on["nonfab"][k] - no["nonfab"][k]) * grid.dt_q for k in bound}
        gap = np.maximum(0.0, base["N_Z"] - on["N_Z"])
        assert np.all(extra["licensed"] + extra["smuggled"] <= gap * (1 + 1e-9) + 1e-12), i
        assert np.all(extra["licensed"] >= -1e-12) and np.all(extra["smuggled"] >= -1e-12), i
        # where the cap binds a flow is below its uncapped response: the fill flow, or 1 + e x s(t - L) of the rule before's
        L = max(1, grid.steps(p["nonfab.response.lag_q"]))
        s = np.maximum(0.0, 1.0 - on["made"] / np.maximum(base["made"], EPS))
        s_l = np.concatenate((np.zeros(L), s[:-L]))
        bound["smuggled"] += int(np.any(on["nonfab"]["smuggled"] < no["nonfab"]["smuggled"] * (1 + p["nonfab.smuggled.e_short"] * s_l) * (1 - 1e-9)))
        sc, unit = china.nonfab_unit(p, c)  # D-RS-F1R-01: the streams x sc and the cap / unit in the model's unit
        part = (extra["licensed"] > 1e-12) & (on["nonfab"]["licensed"] < p["nonfab.licensed.share_fill"] * sc * base["chip_rate"][0] * (1 - 1e-9))
        bound["licensed"] += int(
            np.any(part & (np.cumsum(on["nonfab"]["licensed"]) * grid.dt_q < p["nonfab.licensed.cap"] / unit * base["chip_rate"][0] * (1 - 1e-6)))
        )
        # e_short = 0: no smuggled response at all
        p0 = dict(p, **{"nonfab.smuggled.e_short": 0.0})
        z0 = china.simulate(p0, c, grid, M, base=china.simulate(p0, c, grid))
        assert np.array_equal(z0["nonfab"]["smuggled"], no["nonfab"]["smuggled"]), i
    assert bound["licensed"] and bound["smuggled"], bound  # the test exercised both caps


def test_no_scenario_above_its_baseline_at_the_response_high_corner():
    """AR11 #2's probe (its probe_dr2.py), stockpiling off to isolate the response: with every response row at its high end, no draw's
    stock or compute under M exceeds its baseline at any step (AR11: 2 of 24 did before FX11), and M never exceeds M-execpartial."""
    cfg, _, grid = _setup()
    c = _with(cfg, surge=False, pullforward=False)
    A = phase2.specs(c)[0]
    P = _P(24, 23)
    for i in range(24):
        p = dict(batch.draw(P, i), **HIGH)
        b = china.simulate(p, c, grid)
        z = china.simulate(p, c, grid, A["M"], base=b)
        for k in ("N_Z", "C"):
            assert np.all(z[k] <= b[k] * (1 + 1e-9)), (i, k)
        assert np.all(z["C"] <= china.simulate(p, c, grid, A["M-execpartial"], base=b)["C"] * (1 + 1e-9)), i


def test_licensed_cap_binds_the_ration_flow_too():
    """FX11 (AR11 #3): under licensed_cap true every licensed chip, ration flow included, stays within the US cap, in the baseline and
    in a scenario whose ration draw the response switches; under true (the rule before) the ration flow passes the cap at the corner.
    No lever reach (import_cut false), so a stream's flow is its share x t=0 output."""
    cfg, _, grid = _setup()
    c = _with(cfg, import_cut=False)
    M = phase2.specs(c)[0]["M"]
    P = _P(3, 83)
    for i in range(3):
        p = dict(batch.draw(P, i), **CORNER)
        for state in ("ration", "mixed"):
            q = _ration(p) if state == "mixed" else p
            q = dict(q, **{"nonfab.licensed.kappa": 3.0})
            for rule, within in (("all", True), (True, False)):
                cc = _with(c, licensed_state=state, licensed_cap=rule)
                base = china.simulate(q, cc, grid)
                cap = q["nonfab.licensed.cap"] / china.nonfab_unit(q, cc)[1] * base["chip_rate"][0]  # D-RS-F1R-01
                for z in (base, china.simulate(q, cc, grid, M, base=base)):
                    assert not z["licensed_fill"]
                    cum = np.cumsum(z["nonfab"]["licensed"]) * grid.dt_q
                    assert (cum[-1] <= cap * (1 + 1e-9)) == within, (i, state, rule)
                    if within:
                        assert cum[-1] >= cap * (1 - 1e-9)  # the corner reaches the cap


def test_licensed_cap_true_is_the_rule_before_away_from_the_corner():
    """licensed_cap all and true (variant licensed_cap_fill) differ only where the ration cumulative reaches the cap: at the central rows (share_ration 0.03, no
    growth) every output is the same, bit for bit."""
    cfg, _, grid = _setup()
    M = phase2.specs(cfg)[0]["M"]
    P = _P(3, 89)
    assert china.licensed_cap_mode(cfg) == "all" and china.licensed_cap_mode(_variant(cfg, "licensed_cap_fill")) == "fill"
    assert china.licensed_cap_mode(_variant(cfg, "licensed_cap_off")) is None and china.licensed_cap_mode({"model": {}}) is None
    assert {"pre_hc49", "chain8b_spl", "chain8b_tidy"} <= {v for v, x in cfg["variants"].items() if x.get("licensed_cap") is True}
    for i in range(3):
        p = dict(batch.draw(P, i), **{"nonfab.licensed.share_ration": 0.03, "nonfab.licensed.growth_q_ration": 0.0})
        for state in ("ration", "fill"):
            a, b = (_with(cfg, licensed_state=state, licensed_cap=r) for r in ("all", True))
            za, zb = china.simulate(p, a, grid), china.simulate(p, b, grid)
            assert np.array_equal(za["N_Z"], zb["N_Z"]) and np.array_equal(za["nonfab"]["licensed"], zb["nonfab"]["licensed"])
            ma, mb = china.simulate(p, a, grid, M, base=za), china.simulate(p, b, grid, M, base=zb)
            assert np.array_equal(ma["N_Z"], mb["N_Z"]) and np.array_equal(ma["C"], mb["C"])


@pytest.mark.parametrize("kernel", [True, False])
def test_batch_equals_per_draw_at_the_corners(monkeypatch, kernel):
    """FX11: the response's smuggled cap (rows at their high end) and the ration flow's cap (the ration corner, a forced switch) on
    both batch paths, per draw at rtol 1e-9, under fu and all, licensed_cap all and true."""
    if kernel and not bchina_jit.ON:
        pytest.skip("numba not available")
    monkeypatch.setattr(bchina_jit, "ON", kernel)
    cfg, _, grid = _setup()
    n = 4
    P = dict(_P(n, 97))
    for k, v in {**HIGH, **CORNER, "nonfab.licensed.kappa": 3.0}.items():
        P[k] = np.full(n, v)
    P["nonfab.licensed.u"] = np.minimum(1.0, np.asarray(P["nonfab.licensed.fill_prob"], float) + 1e-6) * np.ones(n)
    for c in (_with(cfg, surge=False, pullforward=False), _variant(cfg, "stock_all"), _variant(cfg, "licensed_cap_fill")):
        specs = phase2.specs(c)[0]
        bb = bchina.simulate(P, c, grid)
        for s in ("M", "M-mix"):
            bm = bchina.simulate(P, c, grid, specs[s], base=bb)
            for i in range(n):
                p = batch.draw(P, i)
                zb = china.simulate(p, c, grid)
                zm = china.simulate(p, c, grid, specs[s], base=zb)
                for zz, b in ((zb, bb), (zm, bm)):
                    for k in ("C", "N_Z", "inflow", "made"):
                        assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (s, i, k)
                    for k in china.nonfab_keys(c["model"]):
                        assert np.allclose(b["nonfab"][k][i], zz["nonfab"][k], rtol=1e-9, atol=0), (s, i, k)
