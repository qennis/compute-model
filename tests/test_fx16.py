"""FX16 (FX15's finding): model.response_cap. held (default): the demand response never takes China's chip stock
above the baseline's at any step: after retirement, the excess of the stock over the baseline's leaves the response's surviving chips,
youngest cohort first, at most all of them. step (variant response_cap_step, the rule before; also a config without the key): FX11's
cap at the step the chips enter only. Checks: the registration; FX15's two failing cases (passed the baseline under step, never under
held, and held is step until the first step the stock passes it); the variant and a config without the key are the rule before, bit
for bit, and the rule changes nothing with the response off; the batch paths equal the per-draw code and the kernel the numpy path,
under each retire_mode, on draws the rule trims."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg

TRIMMED = [85, 581, 827, 943, 0, 1]  # seed 1 of 1,000 toy draws: the rule trims the first four in M-mix or M-full (ration and fill)


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


@functools.cache
def _P():
    cfg, table, _ = _setup()
    names, X = sample(table, 1000, 1, *sampling_args(cfg))
    return batch.values_batch(table, names, X[TRIMMED])


def _fx15():
    """test_model's setup (phase 3, no stockpiling, the phase-6 chip stock: retire_mode lifetime) under growth_phase two."""
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = load_params(cfg["params_dir"])
    c3 = variant_cfg(variant_cfg(cfg, "phase3"), "no_stockpile")
    # D-PILZ-MERGE-SMUGGLING-01: FX15's cases and their pins were measured under smuggled_anchor fab (the rule before the flip)
    c = c3["model"] | cfg["variants"]["chip_stock_p6"] | {"growth_phase": "two"} | cfg["variants"]["smuggled_fab"]
    return c3 | {"model": c}, table, make_grid(cfg["horizon"])


def test_flag_variant_sets_and_chain():
    cfg, _, _ = _setup()
    assert cfg["model"]["response_cap"] == "held" and cfg["model"]["demand_response"] == "on"
    assert cfg["variants"]["response_cap_step"] == {"response_cap": "step"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "response_cap_step" in plan["robustness_rule"]["specs"] and "response_cap_step" in cfg["phase6"]["specs"]
    assert "response_cap" in sides.CHINA_ONLY and "response_cap" in sides.verified()[1]  # read by the China block only
    from pipeline.reports import decision_brief as DB

    assert "the rule before FX16" in DB.BESIDE_SPECS["response_cap_step"]
    chain = cfg["phase8b"]["chain"]
    assert chain[-7] == {"step": "FX16 response cap", "variant": "chain8b_fx16", "changes": ["FX16 response cap"]}  # block HBC's step after, then v3's two
    assert chain[-8]["step"] == "RFP rf pace" and chain[-8]["variant"] == "chain8b_rfp"  # after block RFP's step (merged first)
    assert cfg["variants"]["chain8b_rfp"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "stock_def": "fu",
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
        "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    assert cfg["variants"]["chain8b_fx16"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "stock_def": "fu",
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "smuggled_anchor": "fab",
        "smuggled_response": "share",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    assert all(cfg["variants"][st["variant"]].get("response_cap") == "step" for st in chain[:-7])  # the rule before in every earlier step
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["FX16 response cap"] == []
    devs = yaml.safe_load(open("analysis_plan/deviations.yaml"))["deviations"]
    d = next(x for x in devs if x["id"] == "D279")
    assert "response_cap_step" in d["flag_or_variant"] and d["status_now"] == "default"
    rows = open("validation/robustness/spec_classes.csv").read()
    assert "response_cap_step,superseded on judgement,D279" in rows


# D348a: FX15's first case re-pinned 4.2e-4 -> 3.93e-4 (D348's default dom_tool_parts lever moves it; measured 3.9286e-4 at step 35)
# D-RS-F1R-01a: both re-pinned for the non-fab streams in the draw's unit (nonfab_unit output), same steps: 3.93e-4 -> 1.26e-4
# (measured 1.2617e-4 at step 35) and 6.2e-3 -> 4.41e-3 (measured 4.4068e-3 at step 31); both still pass the baseline under step
# D-RS-RED-13: conv.output_mh100e_q at each case's draw under the row before D-RS-CONVOUT-02c..e (high 0.5): the widen moved only
# that row's draw, so the override restores FX15's two cases exactly (every other row's draw is identical) and the pins hold as taken
@pytest.mark.parametrize("seed,draw,a,step,rel,out_q", [(11, 0, "A1", 35, 1.26e-4, 0.45264889987458024), (12, 38, "A2", 31, 4.41e-3, 0.46993298634756697)])
def test_fx15_cases_held_never_above_the_baseline(seed, draw, a, step, rel, out_q):
    """FX15's failing cases: under step the stock passes the baseline's (at the step and by about the share FX15 reported); under held
    it is never above it (to 1e-12), never above step's, and equal to step's, bit for bit, up to the first step step's passes it."""
    c, table, grid = _fx15()
    names, draws = sample(table, 40, seed)
    p = values(table, dict(zip(names, draws[draw])) | {"conv.output_mh100e_q": out_q})
    out = {}
    for rc in ("step", "held"):
        on = _with(c, response_cap=rc)
        b = china.simulate(p, on, grid)
        out[rc] = (b, china.simulate(p, on, grid, on["scenarios"]["allied"][a], base=b))
    (b, s), (bh, h) = out["step"], out["held"]
    assert np.array_equal(b["N_Z"], bh["N_Z"])  # the baseline has no response
    r = s["N_Z"] / b["N_Z"] - 1
    assert int(r.argmax()) == step and r.max() == pytest.approx(rel, rel=0.05)
    assert np.all(h["N_Z"] <= b["N_Z"] * (1 + 1e-12)) and np.all(h["C"] <= b["C"] * (1 + 1e-12))
    assert np.all(h["N_Z"] <= s["N_Z"] * (1 + 1e-12))
    first = int(np.flatnonzero(s["N_Z"] > b["N_Z"])[0])
    assert np.array_equal(h["N_Z"][:first], s["N_Z"][:first])
    for k in h["nonfab"]:  # the flows bought before the first trim
        assert np.array_equal(h["nonfab"][k][: first + 1], s["nonfab"][k][: first + 1]), k


def test_the_variant_and_no_key_are_the_rule_before():
    """response_cap_step and a config without the key give the same outputs bit for bit; with the response off the flag changes
    nothing; on the trimmed draws held differs from step and never leaves the stock above the baseline's where step did not."""
    cfg, _, grid = _setup()
    P = _P()
    S = phase2.specs(cfg)[0]["M-full"]
    nokey = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "response_cap"})
    runs = {}
    for name, c in (("step", variant_cfg(cfg, "response_cap_step")), ("nokey", nokey), ("held", cfg)):
        b = bchina.simulate(P, c, grid)
        runs[name] = (b, bchina.simulate(P, c, grid, S, base=b))
    for k in ("C", "N_Z", "made", "inflow"):
        assert np.array_equal(runs["step"][1][k], runs["nokey"][1][k]), k
        assert np.array_equal(runs["step"][0][k], runs["held"][0][k]), k
    b, s, h = runs["held"][0]["N_Z"], runs["step"][1]["N_Z"], runs["held"][1]["N_Z"]
    assert np.any(h != s)
    assert np.all((h <= b * (1 + 1e-12)) | (s > b * (1 + 1e-12)) & (h <= s))  # above only where step was (buying ahead), and lower
    off = {rc: _with(cfg, demand_response="off", response_cap=rc) for rc in ("step", "held")}
    zs = [bchina.simulate(P, c, grid, S, base=bchina.simulate(P, c, grid))["N_Z"] for c in off.values()]
    assert np.array_equal(zs[0], zs[1])


@pytest.mark.parametrize("retire", ["split", "lifetime", "constant"])
def test_batch_equals_per_draw(retire):
    cfg, _, grid = _setup()
    c = _with(cfg, retire_mode=retire)
    P = _P()
    A = phase2.specs(c)[0]
    b = bchina.simulate(P, c, grid)
    trimmed = False
    for a in ("M-mix", "M-full"):
        z = bchina.simulate(P, c, grid, A[a], base=b)
        zs = bchina.simulate(P, _with(c, response_cap="step"), grid, A[a], base=b)
        trimmed |= bool(np.any(np.asarray(z["N_Z"]) != np.asarray(zs["N_Z"])))
        for i in range(len(TRIMMED)):
            p = batch.draw(P, i)
            bb = china.simulate(p, c, grid)
            o = china.simulate(p, c, grid, A[a], base=bb)
            for k in ("C", "N_Z", "made", "inflow"):
                assert np.array_equal(o[k], np.asarray(z[k])[i]), (retire, a, i, k)
    assert trimmed


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("retire", ["split", "lifetime", "constant"])
def test_kernel_equals_numpy_path(retire):
    cfg, _, grid = _setup()
    c = _with(cfg, retire_mode=retire)
    P = _P()
    S = phase2.specs(c)[0]["M-full"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = (b, bchina.simulate(P, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in ("C", "N_Z", "made", "inflow", "bind"):
        for j in (0, 1):
            assert np.array_equal(np.asarray(out[True][j][k]), np.asarray(out[False][j][k])), (retire, k, j)
    for k in out[True][1]["nonfab"]:
        assert np.array_equal(out[True][1]["nonfab"][k], out[False][1]["nonfab"][k]), k
