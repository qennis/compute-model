"""Phase 7, block Q3 (research/Q3/model_handoff.md; TOY_MODEL_PHASE7.md B.2; docs/phase7/deviations/q3.yaml): imported tools join the
working fleet after a qualification lag (model.import_qual), idle tools by kind under idle_tools (model.idle_kinds), and the HBM groups'
mix channel with its own lag, ramp and yield (model.realloc_hbm_yield). Each new default keeps its old rule as a variant, and with the
old settings the model is the code before the block, draw for draw, on the phase-6 canonical run's parameters."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, p7out, phase2
from model.core import load_params, make_grid, sample, sampling_args, values
from model.p6out import LEAD, slice_cfg
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
OLD = {"import_qual": "arrival", "idle_kinds": False, "realloc_hbm_yield": False}
# The Dutch leak at 0.45 throughout, as these tests were written (ally.leakage.NL's central before the corpus re-derivation, D-HC-42,
# moved it to 1 within the grandfather window; with no window key the share leaks for good, and at 1 the Dutch lever would cut nothing)
MIRROR = {
    "US": 1,
    "NL": 1,
    "JP": 1,
    "sunset": False,
    "service:US": 1.0,
    "leak:NL": 0.45,
    "leak:JP": "ally.leakage.JP",
    "leak_decay_q": "ally.leakage.decay_q",
    "lag:NL": "ally.cert_q",
    "lag:JP": "ally.cert_q",
}
# every lever cut in full from the cut's first quarter: no leakage, no certification lag, no sunset
FULL = {"US": 1, "NL": 1, "JP": 1, "KR": 1, "sunset": False, "eff:US": 1.0, "eff:NL": 1.0, "eff:JP": 1.0, "eff:KR": 1.0}
# stocks so deep that no tool waits for a part (the stress test's 'infinite stocks'): the running fleet does not depend on wear, so a
# change to the AI subfleet's allocation cannot come back through the part pools in later quarters
DEEP = {
    "stock.cover_months": 1e6,
    "stock.dedicated_months": 1e6,
    "hbm.backend_headroom": 0.6,
}  # and the HBM chain at the old product's centrals (block HB, D231: the row's mode is 0.44)
IDLE = ("idle.logic.share", "idle.etch.share", "idle.hbm.share")  # kind 3, by chain (litho and track read idle.logic.share)


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def _with(cfg, **model):
    return dict(cfg, model=dict(cfg["model"], **model))


def _run(p, cfg, grid, c_a):
    base = china.simulate(p, cfg, grid)
    return base, china.simulate(p, cfg, grid, c_a, base=base)


def _hbm(cfg):
    return [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "hbm"]


def test_the_new_defaults_and_their_variants(setup):
    cfg, table, _ = setup
    m, v = cfg["model"], cfg["variants"]
    assert (m["import_qual"], m["idle_kinds"], m["realloc_hbm_yield"]) == ("pipeline", True, True)
    assert v["import_qual_arrival"] == {"import_qual": "arrival"} and v["realloc_hbm_yield_off"] == {"realloc_hbm_yield": False}
    assert v["idle_one_pool"] == {"idle_tools": True, "idle_kinds": False} and v["idle_tools"] == {"idle_tools": True}
    assert all(v["chain7_phase6"][k] == x for k, x in OLD.items())  # the chain of effects' first step: Q3's old settings
    # fleet.import_qual_lag_q re-derived by block FL (D-HC-42; RFL, SMIC/Hua Hong filings): 2|5|8 -> 1|5|9
    rows = {
        "fleet.import_qual_lag_q": ("1", "5", "9"),
        "idle.warehoused.share": ("0", "0", "0.1"),
        "realloc.mix.lag_q.hbm": ("1", "2", "4"),
        "realloc.mix.ramp_q.hbm": ("2", "5", "8"),
        "realloc.mix.yield.hbm": ("0.14", "0.2915", "0.333"),
    }  # low widened by block HFE (D-HC-57)
    for name, want in rows.items():
        assert tuple(table.loc[name, ["value_low", "value_central", "value_high"]]) == want, name
        assert table.loc[name, "block"] == "phase7_q3", name


def test_the_old_settings_reproduce_the_canonical_run_draw_for_draw(setup):
    """The phase-6 canonical run (runs/p6-c87fc8013f24) on its own parameters (model.p7out.reference_table), with Q3's old settings and
    the rule before FIX-008 (variant chain7_phase6): its robustness draws for the specs that reach every line the block changed (default:
    full priority's mix channel on the HBM groups; idle_tools: both idle pools; pullforward and mechanisms_all: imports that change with
    time, and the surge), and its lead slice's series under the mix and floor policies, draw for draw."""
    cfg, _, grid = setup
    out = ROOT / cfg["phase7"]["reference_run"] / "outputs"
    if not (out / "robustness_draws.parquet").exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    ref = p7out.reference_table(cfg)
    assert not any(k in ref.index for k in ("fleet.import_qual_lag_q", "idle.warehoused.share", "realloc.mix.yield.hbm"))
    base = dict(cfg, phase2=cfg["phase6"], model=dict(cfg["model"], **cfg["variants"]["chain7_phase6"]))
    ec, n = cfg["stochastic"], 3
    params, X = sample(ref, n, ec["seed"], *sampling_args(base))  # chain7_phase6 draws uniform (decision 6), as the reference did
    p = [values(ref, dict(zip(params, X[i]))) for i in range(n)]
    ks, pairs = cfg["phase6"]["claim_quarters"], [("M", "TC"), ("M-full", "TC")]
    cols = [f"{a}|{r}|installed|{k}" for a, r in pairs for k in ks]
    rob = pd.read_parquet(out / "robustness_draws.parquet", columns=["draw", "bottleneck_mode", "spec", *cols])
    rob = rob[(rob.bottleneck_mode == "min") & (rob.draw < n)]
    for spec in ("default", "idle_tools", "pullforward", "mechanisms_all"):
        want = rob[rob.spec == spec].set_index("draw").sort_index()
        assert len(want) == n, spec
        for i in range(n):
            got, _ = phase2.series(p[i], variant_cfg(base, spec), grid, pairs)
            x = np.array([got[a, r]["relative_installed"][k] for a, r in pairs for k in ks])
            assert np.allclose(x, want.loc[i, cols].to_numpy(dtype=float), rtol=0, atol=1e-9), (spec, i)
    pairs = [("M-mix", "TC"), ("M-floor", "TC")]
    o = pd.read_parquet(out / "draws.parquet", filters=[("slice", "==", "p-central_op-" + LEAD[1]), ("draw", "<", n)])
    for i in range(n):
        got, _ = phase2.series(p[i], slice_cfg(base, *LEAD), grid, pairs)
        for a, r in pairs:
            for s in ("relative_installed", "rest_loss"):
                w = o[(o.allied == a) & (o.retaliation == r) & (o.series == s) & (o.draw == i)].sort_values("q_since_cut")
                assert len(w) > 0 and np.allclose(got[a, r][s][w.q_since_cut.to_numpy()], w.value.to_numpy(), rtol=0, atol=1e-9), (a, s, i)


def test_the_pipeline_with_no_lag_is_arrival_exactly(setup):
    cfg, table, grid = setup
    p = values(table, {"fleet.import_qual_lag_q": 0.0})
    for flags in ({}, {"pullforward": True, "surge": True}):
        for c_a in (MIRROR | {"realloc": "full"}, FULL):
            new, old = _run(p, _with(cfg, **flags), grid, c_a), _run(p, _with(cfg, import_qual="arrival", **flags), grid, c_a)
            for a, b in zip(new, old):
                assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["chip_rate"], b["chip_rate"]), (flags, c_a)
                assert all(np.array_equal(a["N"][g][v], b["N"][g][v]) for g in a["N"] for v in "WD"), (flags, c_a)


def test_a_constant_import_rate_leaves_the_baseline_unchanged(setup):
    """Imports at a constant rate join the working fleet at the same rate, so the pipeline changes only the scenarios; where imports run
    off (pullforward) the arrivals are the imports of the lag earlier, and the baseline's fleet is never smaller. Under the rule this
    block was written for (FIX-046's import_backlog twice: the t=0 backlog on top of N_W0); the fixed rule takes the backlog out of the
    starting fleet, so its baseline differs by construction (tests/test_fix046.py). The constant rate is the HBM groups' under
    hbm_import_flat (the rule this was written for); under buildout (block HIP, default; FX15) their imports follow the line's build-out
    and change every step, so the pipeline's arrivals (the t=0 rate, then the imports of the lag earlier) leave those groups' baseline
    fleets no larger than on arrival, and every other group's as it was."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "fix046_old")
    build = variant_cfg(cfg, "no_stockpile")
    cfg = variant_cfg(cfg, "hbm_import_flat")
    p = values(table)
    assert grid.steps(p["fleet.import_qual_lag_q"]) > 0
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: a constant import rate (pullforward is switched on below on its own)
    new, old = china.simulate(p, cfg, grid), china.simulate(p, _with(cfg, import_qual="arrival"), grid)
    # to 1e-12, not bit for bit: since phase 8 (Q5) arrivals mix imports now and lagged, (1 - a) x + a x, which equals x only to rounding
    for k in ("C", "chip_rate", "made"):
        assert np.allclose(new[k], old[k], rtol=1e-12, atol=0), k
    assert all(np.allclose(new["N"][g]["W"], old["N"][g]["W"], rtol=1e-12, atol=0) for g in new["N"])
    new, old = china.simulate(p, _with(cfg, pullforward=True), grid), china.simulate(p, _with(cfg, pullforward=True, import_qual="arrival"), grid)
    assert p["import.pullforward_share"] > 0
    for g in new["N"]:
        assert np.all(new["N"][g]["W"] >= old["N"][g]["W"] - 1e-9) and new["N"][g]["W"][-1] > old["N"][g]["W"][-1], g
    new, old = china.simulate(p, build, grid), china.simulate(p, _with(build, import_qual="arrival"), grid)
    assert build["model"]["hbm_import_pace"] == "buildout"
    for g in new["N"]:
        if g in _hbm(build):
            assert np.all(new["N"][g]["W"] <= old["N"][g]["W"] + 1e-9) and new["N"][g]["W"][-1] < old["N"][g]["W"][-1], g
        else:
            assert np.allclose(new["N"][g]["W"], old["N"][g]["W"], rtol=1e-12, atol=0), g


def test_a_full_cut_reaches_the_working_fleet_after_the_lag(setup):
    """Under a full cut the working fleet keeps growing for the lag, from the imports already bought, then follows the cut; with
    imports productive on arrival it stops growing at once. Before the cut both are the same fleet. Under FIX-046's rule before (twice),
    where both start from N_W0; under the fixed rule the pipeline's fleet starts smaller by the backlog and the two meet after the lag
    (tests/test_phase8_sta.py)."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "fix046_old")
    p = values(table, {"fleet.import_qual_lag_q": 3.0})
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: no tools bought ahead of the cut, no run-off of the pace
    L, first = grid.steps(3.0), grid.cut_step(p)
    new = _run(p, cfg, grid, FULL)[1]
    old = _run(p, _with(cfg, import_qual="arrival"), grid, FULL)[1]
    for g in ("litho", "track"):  # a single tool lever each (NL, JP), no vendor on no lever
        grow, was = np.diff(new["N"][g]["W"]), np.diff(old["N"][g]["W"])
        assert np.allclose(grow[:first], was[:first], rtol=1e-12), g
        assert np.all(grow[first : first + L] > 0) and np.allclose(grow[first + L :], 0.0, atol=1e-12), g
        assert np.allclose(was[first:], 0.0, atol=1e-12), g
        assert np.all(new["N"][g]["W"][first + 1 :] > old["N"][g]["W"][first + 1 :]), g


def test_the_working_fleets_vendor_mix_follows_the_arrivals(setup):
    """tool_vendors and service_vendors share: a cut on the US lever withdraws service from the US vendors' share of the working fleet.
    Under the pipeline that share keeps its pre-cut value for the lag (the tools arriving were bought before the cut), then falls."""
    cfg, table, grid = setup
    cfg = _with(cfg, import_qual_scope="all")  # every import through the pipeline (phase 7; phase 8's Q5 lags the AI share only)
    p = values(table, {"fleet.import_qual_lag_q": 3.0})
    L, s = grid.steps(3.0), p["etch.us_vendor_share"]
    cut = lambda lever, item, kind=None: np.full(grid.n, 1.0 if lever == "US" else 0.0)
    loss = lambda c: 1 - china._groups(p, c, grid, cut)["etch"]["fade"]
    us, whole = loss(cfg), loss(_with(cfg, service_vendors="lever"))
    assert np.allclose(us[: L + 1], s * whole[: L + 1], rtol=1e-12, atol=0) and np.all(us[L + 1 :] < s * whole[L + 1 :])
    on_arrival = loss(_with(cfg, import_qual="arrival"))
    assert np.all(on_arrival[1:] < s * whole[1:]) and np.all(on_arrival[1:] <= us[1:])


def test_warehoused_tools_join_both_idle_pools_as_under_used_capacity_does(setup):
    """idle_kinds: with idle.warehoused.share 0 the pools are the one pool (idle_one_pool); otherwise the pool at the AI fabs and the
    far pool hold kind 3 plus kind 1, exactly as the one pool with its rows raised by the warehoused share."""
    cfg, table, grid = setup
    kinds, one = variant_cfg(cfg, "idle_tools"), variant_cfg(cfg, "idle_one_pool")
    for pol in ("none", "mix", "full"):
        c_a = MIRROR | {"realloc": pol}
        a, b = _run(values(table, {"idle.warehoused.share": 0.0}), kinds, grid, c_a)[1], _run(values(table), one, grid, c_a)[1]
        assert np.array_equal(a["C"], b["C"]), pol
        assert all(np.array_equal(a["realloc"][k][g], b["realloc"][k][g]) for k in ("raw_ai", "raw_rest") for g in a["realloc"][k]), pol
        q = values(table, {"idle.warehoused.share": 0.07})
        raised = values(table, {k: q[k] + q["idle.warehoused.share"] for k in IDLE})
        a, b = _run(q, kinds, grid, c_a)[1], _run(raised, one, grid, c_a)[1]
        assert np.array_equal(a["C"], b["C"]), pol
        assert all(np.array_equal(a["realloc"]["raw_ai"][g], b["realloc"]["raw_ai"][g]) for g in a["realloc"]["raw_ai"]), pol
    base = values(table)
    assert np.array_equal(_run(base, cfg, grid, MIRROR)[1]["C"], _run(base, _with(cfg, idle_kinds=False), grid, MIRROR)[1]["C"])  # idle_tools off: not read


def test_the_hbm_mix_yield_at_one_is_the_variant_and_below_one_never_adds(setup):
    cfg, table, grid = setup
    # D267: under chip_growth_hbm logic the HBM chain can bind after growth, and then the logic groups run below full use, which their
    # wear and reallocation read; this test is of the mix channel's routing between the chains, so it runs on the rule before
    cfg = variant_cfg(cfg, "chip_growth_hbm_all")
    off, hbm = variant_cfg(cfg, "realloc_hbm_yield_off"), _hbm(cfg)
    one = values(table, {"realloc.mix.yield.hbm": 1.0})
    low = values(table, DEEP | {"realloc.mix.yield.hbm": 0.25})
    for pol in ("mix", "floor", "full"):
        c_a = MIRROR | {"realloc": pol}
        a, b = _run(one, cfg, grid, c_a)[1], _run(one, off, grid, c_a)[1]
        assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["rest"], b["rest"]), pol
        a, b = _run(low, cfg, grid, c_a)[1], _run(low, off, grid, c_a)[1]
        for g, x in a["realloc"]["raw_ai"].items():
            y = b["realloc"]["raw_ai"][g]
            if g in hbm:  # what the mix channel moves to an HBM group counts for less; the other channels cannot more than refill it
                assert np.all(x <= y * (1 + 1e-12) + 1e-12), (pol, g)
                assert np.all(a["realloc"]["raw_rest"][g] <= b["realloc"]["raw_rest"][g] * (1 + 1e-12) + 1e-12), (pol, g)  # the donors give no less
            else:
                assert np.array_equal(x, y), (pol, g)
        if pol == "mix":  # the mix channel alone: not vacuous
            assert any(np.any(a["realloc"]["raw_ai"][g] < b["realloc"]["raw_ai"][g] * (1 - 1e-9)) for g in hbm)


def test_the_hbm_groups_read_their_own_mix_lag_and_ramp(setup):
    """Q3-P16, Q3-P17: the HBM groups' mix channel follows realloc.mix.lag_q.hbm and .ramp_q.hbm (read through get_r, no flag), the
    logic groups' the common rows."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "chip_growth_hbm_all")  # D267: as the test above, the routing on the rule before
    hbm, c_a = _hbm(cfg), MIRROR | {"realloc": "mix"}
    used = lambda over: _run(values(table, DEEP | over), cfg, grid, c_a)[1]["realloc"]["near_used"]
    now, shut, common = used({}), used({"realloc.mix.lag_q.hbm": 1e3}), used({"realloc.mix.lag_q": 1e3})
    for g in now:
        if g in hbm:
            # equal up to rounding: since Q7 the HBM groups' tools are counted fractionally (hbm_whole_tools false), not floored
            assert np.all(shut[g] == 0) and np.allclose(common[g], now[g], rtol=0, atol=1e-12), g
        else:
            assert np.array_equal(shut[g], now[g]) and np.all(common[g] == 0) and np.any(now[g] > 0), g
    assert any(np.any(now[g] > 0) for g in hbm)
    late = used({"realloc.mix.ramp_q.hbm": 40.0})
    assert all(np.all(late[g] <= now[g] + 1e-12) for g in hbm) and any(np.any(late[g] < now[g] - 1e-12) for g in hbm)


def test_range_of_values_checks_the_measured_rows():
    from pipeline.derivations.methods import Context, range_of_values

    ctx = Context(
        evidence={
            "a": dict(fields={"value": "0", "low": "", "high": ""}, grade="A"),
            "b": dict(fields={"value": "0.10", "low": "0.10", "high": "0.10"}, grade="A"),
            "c": dict(fields={"value": "1-2", "low": "1", "high": "2"}, grade="C"),
        }
    )
    args = {"value_low": "0", "value_central": "0", "value_high": "0.1", "measures": ["a", "b"]}
    assert range_of_values(ctx, ["a", "b", "c"], args) == ("0", "0", "0.1")
    for bad in (args | {"value_high": "0.05"}, args | {"measures": ["a", "c"]}, args | {"measures": ["a", "d"]}, args | {"value_central": "0.2"}):
        with pytest.raises(ValueError):
            range_of_values(ctx, ["a", "b", "c"], bad)
    grades = pd.read_csv(ROOT / "evidence/tables/parameter_grades.csv", dtype=str).set_index("param_id").grade
    assert grades["idle.warehoused.share"] == "C"  # the stockpile row (Q3-D-053, C) bounds it: shares at other fabs


def test_every_q3_proposal_is_answered_and_its_derivation_is_live():
    from pipeline.evidence import proposals

    assert [x for x in proposals.check() if x.startswith("Q3-")] == []
    q3 = [p for p in proposals.specs() if p["block"] == "Q3"]
    assert len(q3) == 39 and all(p.get("status") in ("adopted", "rejected", "deferred") and p.get("reason") for p in q3)
    assert [p["id"] for p in q3 if p["status"] != "adopted"] == ["Q3-P38"]
    changes = yaml.safe_load((ROOT / "configs/phase7_changes.yaml").read_text())["changes"]["Q3"]
    assert {"idle.warehoused.share", "fleet.import_qual_lag_q", "realloc.mix.yield.hbm"} <= set(changes)


def test_the_donors_never_give_more_than_they_have(setup):
    """FIX-084: under full priority with deep stocks and a deep parts cut, the parts channel takes no more running tools from the rest
    of the fleet than it has, so the rest's raw output never goes below zero."""
    cfg, table, grid = setup
    low = values(table, DEEP | {"realloc.mix.yield.hbm": 0.25, "scenario.cut_effectiveness.part": 1.0})
    for pol in ("mix", "floor", "full"):
        b = _run(low, cfg, grid, MIRROR | {"realloc": pol})[1]
        for g, x in b["realloc"]["raw_rest"].items():
            assert np.all(x >= -1e-12), (pol, g, float(x.min()))
