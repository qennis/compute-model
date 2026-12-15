"""Lane B4 (econ.china_econ): realloc_cost and idle_stockpile_cost, and the phase-6 tables built through the module."""

import numpy as np
import pandas as pd
import pytest
import yaml

from econ.china_econ import idle, params, rest


def _stack(n=5, k=6, seed=0):
    rng = np.random.default_rng(seed)
    st = {}
    for regime in rest.CASES:
        for pol in ("none", "mix", "floor", "full"):
            cut = rng.uniform(0, 0.5, (n, k))
            moved = np.zeros((n, k)) if pol == "none" else rng.uniform(0, 0.1, (n, k))
            st[rest.name(regime, pol)] = {
                "rest_loss_cut": cut,
                "rest_loss": cut + moved,
                "fade_loss_ai": rng.uniform(0, 1, (n, k)),
                "fade_loss_rest": rng.uniform(0, 1, (n, k)),
            }
    # policy none's own cut-only loss must be its rest_loss_cut (direct = 0)
    return st


def test_rest_cost_rows_match_the_phase5_formula():
    st = _stack()
    pols = ["none", "mix", "floor", "full"]
    t = pd.concat(rest.rest_cost_rows(st, pols), ignore_index=True)
    assert list(t.columns) == [
        "regime",
        "policy",
        "part",
        "q_since_cut",
        "p05",
        "p25",
        "p50",
        "p75",
        "p95",
        "mean",
        "usd_bn_yr_p50",
        "usd_bn_yr_p50_low_value",
        "usd_bn_yr_p50_high_value",
    ]
    x = st[rest.name("fold", "mix")]["rest_loss"] - st[rest.name("fold", "none")]["rest_loss_cut"]
    r = t[(t.regime == "fold") & (t.policy == "mix") & (t.part == "from reallocation")]
    assert np.array_equal(r.p50.to_numpy(), np.quantile(x, 0.5, axis=0))
    assert np.array_equal(r.usd_bn_yr_p50.to_numpy(), r.p50.to_numpy() * 66.0)


def test_fade_rows_order_and_tag():
    st = _stack()
    t = pd.concat(rest.fade_rows(st, ["none", "full"], dict(p="central", smic_op="defect")), ignore_index=True)
    assert list(t.columns[:5]) == ["regime", "policy", "series", "p", "smic_op"]
    assert t.drop_duplicates(["regime", "policy", "series"])[["regime", "policy", "series"]].values.tolist()[:3] == [
        ["hold", "none", "fade_loss_ai"],
        ["hold", "none", "fade_loss_rest"],
        ["hold", "none", "rest_loss"],
    ]


def test_realloc_direct_is_zero_under_none_and_paired_matches_rest_cost():
    st = _stack()
    sh = rest.realloc_shares(st, ["none", "mix", "full"])
    assert not sh["hold", "none"]["direct"].any() and not sh["fold", "none"]["paired"].any()
    assert (sh["hold", "mix"]["direct"] >= 0).all()
    assert np.array_equal(sh["hold", "full"]["paired"], st[rest.name("hold", "full")]["rest_loss"] - st[rest.name("hold", "none")]["rest_loss_cut"])


def test_annual_usd_puts_quarters_in_calendar_years():
    share = np.ones((2, 8))
    years, usd, covered = rest.annual_usd(share, np.array([4.0, 8.0]), np.array([0, 2]), 2027)
    assert list(years) == [2027, 2028, 2029]
    assert np.allclose(usd[0], [4.0, 4.0, 0.0])  # cut 2027Q1: two full years
    assert np.allclose(usd[1], [4.0, 8.0, 4.0])  # cut 2027Q3: half, full, half
    assert covered.tolist() == [True, True, False]  # draw 0's slice ends before 2029


def _X(n=4, **over):
    base = {
        "surge.multiple": 1.5,
        "surge.delivery_cap": 1.3,
        "surge.parts.multiple": 1.2,
        "t.us_rule": 2.0,
        "surge.window_q": 3.0,
        "idle.logic.share": 0.2,
        "idle.etch.share": 0.1,
        "idle.warehoused.share": 0.05,
    }
    base.update(over)
    return pd.DataFrame({k: np.full(n, v) for k, v in base.items()})


def _E(n=4, **over):
    base = {
        "econ.cn.fin_rate": 0.05,
        "econ.cn.idle_depr_rate_yr": 0.1,
        "econ.cn.tool_imports_usd_bn_yr": 40.0,
        "econ.cn.parts_imports_usd_bn_yr": 8.0,
        "econ.cn.cut_share_tools": 0.5,
        "econ.cn.cut_share_parts": 0.5,
        "econ.cn.ahead_idle_q": 2.0,
        "econ.cn.fleet_value_usd_bn": 100.0,
        "econ.cn.w_litho": 0.3,
        "econ.cn.w_etch": 0.2,
        "econ.cn.cn_owned_share": 1.0,
    }
    base.update(over)
    return pd.DataFrame({k: np.full(n, v) for k, v in base.items()})


CFG = {"model": {"surge": True, "surge_scope": "cut", "surge_parts": "own", "surge_window": "us_rule", "idle_tools": False}}


def test_buying_ahead_by_hand():
    c = idle.components(_X(), _E(), CFG)
    t = c["buying_ahead_tools"]
    # m = min(1.5, 1.3) = 1.3; W = t.us_rule 2; V = 0.3 * 2 * 0.5 * 40 / 4 = 3; H = 0.3 * 2 / 2 + 2 = 2.3 quarters
    assert np.allclose(t["value"], 3.0) and np.allclose(t["hold_q"], 2.3) and np.allclose(t["rate"], 3.0 * 0.15)
    p = c["buying_ahead_parts"]
    assert np.allclose(p["value"], 0.2 * 2 * 0.5 * 8 / 4) and np.allclose(p["rate"], p["value"] * 0.05)  # parts: r only
    a = idle.annual({"buying_ahead_tools": t}, np.array([1, 1, 1, 1]), 2027, 2)["buying_ahead_tools"]
    assert np.allclose(a.sum(axis=1), 3.0 * 0.15 / 4 * 2.3)  # carried 2.3 quarters in all
    assert np.allclose(a[:, 0], 3.0 * 0.15 / 4 * 2.3)  # from 2027Q2: inside 2027


def test_buying_ahead_follows_the_core_flags():
    off = idle.components(_X(), _E(), {"model": dict(CFG["model"], surge=False)})
    assert not off["buying_ahead_tools"]["value"].any() and not off["buying_ahead_parts"]["value"].any()
    cut = idle.components(_X(), _E(), {"model": dict(CFG["model"], surge_window="cut", surge_scope="all", surge_parts="tool")})
    assert np.allclose(cut["buying_ahead_tools"]["value"], 0.3 * 3 * 1.0 * 40 / 4)  # window surge.window_q, whole pace
    assert np.allclose(cut["buying_ahead_parts"]["value"], 0.3 * 3 * 1.0 * 8 / 4)  # parts at the tools' multiple


def test_idle_pools_are_levels_and_not_built_under_idle_tools():
    c = idle.components(_X(), _E(), CFG)
    assert np.allclose(c["idle_underused"]["value"], 100 * (0.3 * 0.2 + 0.2 * 0.1))
    assert np.allclose(c["idle_warehoused"]["rate"], 100 * 0.05 * 0.15)
    a = idle.annual(c, np.zeros(4, int), 2027, 3)
    assert np.allclose(a["idle_warehoused"], 100 * 0.05 * 0.15)  # every year in full
    lv = idle.levels("idle_warehoused", a["idle_warehoused"], CFG)
    assert not lv["diff"].any() and np.array_equal(lv["baseline"], lv["shocked"])
    on = {"model": dict(CFG["model"], idle_tools=True)}
    assert np.isnan(idle.levels("idle_warehoused", a["idle_warehoused"], on)["diff"]).all()
    assert idle.status("idle_warehoused", "diff", on) == "not_built" and idle.status("idle_warehoused", "diff", CFG) == "ok"
    ba = idle.levels("buying_ahead_tools", a["buying_ahead_tools"], CFG)
    assert not ba["baseline"].any() and np.array_equal(ba["diff"], ba["shocked"])


def test_econ_draws_are_on_the_shared_index():
    """Draw i of a block equals draw i of the whole sample, and the econ rows never move the core's draws."""
    whole = params.draws(50, 1)
    block = params.draws(50, 1, rows=(10, 20))
    assert np.array_equal(whole.iloc[10:20][block.columns].to_numpy(), block.to_numpy())
    t = params.table()
    assert set(t.index) >= {"econ.cn.rest_value_usd_bn_yr", "econ.cn.fin_rate", "econ.cn.ahead_idle_q"}
    lo, hi = whole["econ.cn.rest_value_usd_bn_yr"].min(), whole["econ.cn.rest_value_usd_bn_yr"].max()
    assert 36 <= lo and hi <= 111


@pytest.mark.slow
def test_restricted_report_gives_the_same_pairs():
    """The runner's ensemble (only the hold and fold pairs by policy) gives the same rest_loss as the phase-6 ensemble on the same draws."""
    from econ.china_econ import run
    from model import phase2
    from model.p6out import LEAD, slice_cfg

    cfg, table, grid = run.load()
    c_run = run.response_cfg(cfg, "today", draws=8)
    _, _, st_run, _ = phase2.ensemble(table, c_run, grid, keep=run.KEEP)
    c_full = slice_cfg(dict(cfg, phase2=cfg["phase6"], stochastic=dict(cfg["stochastic"], draws=8)), *LEAD)
    _, _, st_full, _ = phase2.ensemble(table, c_full, grid, keep=run.KEEP)
    for pair in st_run:
        for s in ("rest_loss", "rest_loss_cut"):
            assert np.array_equal(st_run[pair][s], st_full[pair][s])


def test_params_file_is_generated_and_not_read_by_the_core():
    cfg = yaml.safe_load(open(params.ROOT / "configs" / "toy.yaml"))
    assert "params_china_econ" not in str(cfg["params_dir"])


def test_chinese_owned_share_scales_the_fleet_and_the_surge():
    full = idle.components(_X(), _E(), CFG)
    part = idle.components(_X(), _E(**{"econ.cn.cn_owned_share": 0.86}), CFG)
    for k in idle.PARTS:
        assert np.allclose(part[k]["value"], 0.86 * full[k]["value"])
    assert np.allclose(part["buying_ahead_tools"]["hold_q"], full["buying_ahead_tools"]["hold_q"])


def test_runner_covers_every_response_and_names_library_ids():
    from econ.china_econ import run

    assert {"today", "idle_tools", "idle_tools_net_ai", "no_buying_ahead", "no_demand_response", "service_local"} <= set(run.RESPONSES)
    assert set(run.NOT_BUILT) == {"teardown", "fleet_takeover"}
    assert set(run.RESPONSE_IDS) == set(run.RESPONSES) | set(run.NOT_BUILT)
    d = pd.DataFrame(
        dict(
            response="today",
            regime=["hold", "fold"],
            policy="mix",
            line="realloc_cost",
            part=["direct", "paired_diagnostic"],
            level="diff",
            year=2030,
            draw=0,
            usd_bn=[1.0, -1.0],
        )
    )
    nb = run.not_built_rows(d, "teardown")
    cfg = {"model": dict(CFG["model"])}
    s = run.summarise(pd.concat([d, nb]), {"today": cfg, "teardown": cfg}, "x", "y")
    assert (s.status != "").all() and s.status.notna().all()
    t = s[s.response == "teardown"]
    assert (t.status == "not_built").all() and t.p50.isna().all() and (t.note != "").all()
    today = s[(s.response == "today") & (s.regime == "hold")].iloc[0]
    assert today.entry == "match_s4281" and today.combo == "match_s4281+retal_tc+realloc_mix+buy_ahead+demand_response"
    assert today.status == "ok" and today.grade == "D"  # the core path's D rows
    fold = s[(s.response == "today") & (s.regime == "fold")].iloc[0]
    assert fold.part == "paired_diagnostic" and fold.status == "provisional"
