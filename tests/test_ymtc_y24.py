"""YMTC years 2-4 held out (hill-climb block YM; D236; analysis_plan/prereg/YMTC_Y24.md)."""

import math

import numpy as np
import pandas as pd

from pipeline.validation import ymtc_y24 as y
from pipeline.validation.episodes import EPISODES


def test_the_held_out_observables_are_the_registered_ones_and_outside_the_calibrated_set():
    ep = EPISODES["ymtc"]
    assert [o.name for o in ep.observables] == ["year1_loss", "collapse", "dip"]  # the calibration reads these only
    reg = {o.name: (o.kind, o.value, o.low, o.high, o.scale, o.model_discrepancy) for o in ep.held_out}
    assert reg == {
        "out_2026q1": ("two-sided", 1.90, 1.57, 2.42, "log", 0.15),
        "out_2024q4": ("two-sided", 1.24, 1.00, 1.53, "log", 0.15),
        "dom_share_added": ("two-sided", 0.80, 0.50, 1.00, "linear", 0.10),
    }
    assert all(e.held_out == [] for k, e in EPISODES.items() if k != "ymtc")


def test_the_registered_cut_points_follow_from_the_implausibility():
    o = {o.name: o for o in EPISODES["ymtc"].held_out}
    # prereg section 1: O1 rules out below 1.09 and above 3.31; O2 below 0.71 and above 2.15; O3 below 0.32
    i1 = o["out_2026q1"].implausibility([1.08, 1.10, 3.30, 3.32])
    assert (i1 > 3).tolist() == [True, False, False, True]
    i2 = o["out_2024q4"].implausibility([0.70, 0.72, 2.14, 2.16])
    assert (i2 > 3).tolist() == [True, False, False, True]
    i3 = o["dom_share_added"].implausibility([0.31, 0.33, 1.0])
    assert (i3 > 3).tolist() == [True, False, False]


def test_the_quantities_are_the_registered_functions_of_the_replay_paths():
    from model.core import values
    from model.scenarios import run_scenarios

    ep = EPISODES["ymtc"]
    ctx = ep.setup()
    names, X = ep.draws(2)
    p = values(ctx[0], dict(zip(names, X[1])))
    got = ep.simulate(p, ctx)
    res = run_scenarios(p, ctx[1], ctx[2])
    qs = ctx[2].quarter_steps
    out, base = res["US_only"]["china"]["chip_rate"][qs], res["0"]["china"]["chip_rate"][qs]
    n = res["US_only"]["china"]["N"]["etch"]
    dw, dd = n["W"][qs][13] - n["W"][qs][0], n["D"][qs][13] - n["D"][qs][0]
    assert ctx[2].labels[qs[8]] == "2024Q4" and ctx[2].labels[qs[13]] == "2026Q1"
    assert math.isclose(got["out_2026q1"], out[13] / base[0], rel_tol=1e-12)
    assert math.isclose(got["out_2024q4"], out[8] / base[0], rel_tol=1e-12)
    assert math.isclose(got["dom_share_added"], dd / (dw + dd), rel_tol=1e-12)
    assert math.isclose(got["base_2026q1"], base[13] / base[0], rel_tol=1e-12)
    assert math.isclose(got["cut_ratio_2026q1"], out[13] / base[13], rel_tol=1e-12)
    assert math.isclose(got["year1_loss"], 1 - out[4] / base[4], rel_tol=1e-12)  # year 1 unchanged


def test_verdicts_and_scores_on_synthetic_predictions():
    assert [y.verdict(s) for s in (0.5, 0.49, 0.05, 0.049)] == ["PASS", "WEAK", "WEAK", "FAIL"]
    ep = EPISODES["ymtc"]
    rng = np.random.default_rng(0)
    n = 200
    d = pd.DataFrame(
        dict(
            draw=range(n),
            year1_loss=0.1,
            collapse=0.0,
            dip=np.r_[np.zeros(150), np.ones(50)],
            out_2026q1=np.full(n, 1.2),
            out_2024q4=rng.uniform(0.9, 1.6, n),
            dom_share_added=np.full(n, 0.2),
            base_2026q1=1.3,
            base_2024q4=1.2,
            cut_ratio_2026q1=0.9,
        )
    )
    for o in ep.observables + ep.held_out:
        d[f"I_{o.name}"] = o.implausibility(d[o.name])
    d["I_max"] = d[[f"I_{o.name}" for o in ep.observables]].max(axis=1)
    d["I_max_held_out"] = d[[f"I_{o.name}" for o in ep.held_out]].max(axis=1)
    draws = pd.DataFrame({"etch.alpha_tool": rng.uniform(0, 1, n), "const": np.ones(n)})
    scores, params = y.score(d, draws)
    s = scores.set_index("observable")
    assert s.loc["out_2026q1", "verdict"] == "PASS" and s.loc["out_2026q1", "directional_flag"] == "model low"  # 1.2 is inside the cut points
    assert s.loc["dom_share_added", "verdict"] == "FAIL"  # 0.2 < 0.32
    assert s.loc["out_2024q4", "share_ok"] == 1.0
    assert s.loc["joint (all three under 3)", "share_ok"] == 0.0
    assert math.isclose(s.loc["year-1 NROY (existing observables)", "share_ok"], 0.75)
    assert s.loc["out_2026q1", "median_signed_residual"] < 0
    assert set(params.param) == {"etch.alpha_tool"}  # constant rows skipped
