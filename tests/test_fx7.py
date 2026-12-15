"""Hill-climb block FX7 (AR5's findings): the YMTC held-out test reported as registered with its re-score labelled (FIX-065), the
card's claim to watch naming the idle-tools assumption (FIX-067), history_weighted's likelihood (FIX-068), and the binding lists
(FIX-069)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import verdicts as V
from pipeline.reports import decision_brief as DB
from pipeline.reports import history_idle as HI
from pipeline.reports import verdicts_md as VM
from pipeline.validation import history_weighted as hw
from pipeline.validation.episodes import EPISODES

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "validation" / "results"


# --- FIX-065: the registered scoring is the test ---------------------------------------------------------------------------


def test_the_registered_scores_are_ym_s_scoring():
    reg = pd.read_csv(RESULTS / HI.REGISTERED).set_index("observable")
    assert reg.loc["out_2026q1", "pred_p50"] == pytest.approx(1.2578532780113114)
    assert reg.loc["out_2026q1", "share_ok"] == pytest.approx(0.700)
    assert reg.loc["joint (all three under 3)", "share_ok"] == pytest.approx(0.6866666666666666)


def _scores(p50, ok, flag="model low"):
    return pd.DataFrame(
        [
            dict(observable="out_2026q1", verdict="PASS", directional_flag=flag, record_percentile=0.987, pred_p50=p50, value=1.9, share_ok=ok),
            dict(observable="out_2024q4", verdict="PASS", directional_flag=np.nan, record_percentile=0.72, pred_p50=1.11, value=1.24, share_ok=0.95),
            dict(observable="dom_share_added", verdict="PASS", directional_flag="model low", record_percentile=1.0, pred_p50=0.5, value=0.8, share_ok=0.97),
        ]
    )


def test_the_paragraph_prints_the_registered_test_and_labels_the_rescore(tmp_path):
    _scores(1.276, 0.707).to_csv(tmp_path / "ymtc_y24_scores.csv", index=False)
    _scores(1.258, 0.700).to_csv(tmp_path / HI.REGISTERED, index=False)
    (line,) = HI.history_lines(None, "p6-x", tmp_path)
    reg, re_ = line.split("re-scored after FIX-064")
    assert "as registered: all three observables pass" in reg and "1.26x the start, 70% of draws not ruled out" in reg
    assert "results seen" in re_ and "verdicts and flags unchanged" in re_ and "1.28x the start, 71% of draws not ruled out" in re_


def test_without_the_registered_file_the_scores_are_not_called_registered(tmp_path):
    _scores(1.276, 0.707).to_csv(tmp_path / "ymtc_y24_scores.csv", index=False)
    (line,) = HI.history_lines(None, "p6-x", tmp_path)
    assert "not the registered scoring" in line and "registered before the run" not in line


# --- FIX-067: the claim to watch names the idle assumption -------------------------------------------------------------------


def test_claim_idle_text_reads_the_run(tmp_path):
    d = tmp_path / "runs" / "p6-test"
    (d / "outputs").mkdir(parents=True)
    rows = [
        {"spec": s, "bottleneck_mode": "min", "draw": i, "M|TC|installed|16": v, "M|TC|installed|28": v}
        for s, vals in (("idle_tools", np.r_[np.full(715, 5.0), np.full(285, 1.0)]), ("idle_tools_net_ai", np.r_[np.full(934, 5.0), np.full(66, 1.0)]))
        for i, v in enumerate(vals)
    ]
    pd.DataFrame(rows).to_parquet(d / "outputs" / "robustness_draws.parquet", index=False)
    t = HI.claim_idle_text(d, {"model": {"bottleneck_mode": "min", "idle_pool": "net"}})
    assert "no idle tools at the AI fabs beyond the model's own slack" in t and "0.715 (`idle_tools`)" in t and "0.934 (`idle_tools_net_ai`)" in t
    assert HI.claim_idle_text(d, {"model": {"bottleneck_mode": "min"}}) == ""  # before FIX-060: no number


# --- FIX-068: the likelihood ---------------------------------------------------------------------------------------------


def _obs(n=3):
    rec = {x.name: x.value for x in EPISODES["smic"].observables + EPISODES["ymtc"].observables + EPISODES["ymtc"].held_out}
    keys = hw.SMIC_OBS + hw.SMIC_BINARY + hw.YMTC_OBS + hw.YMTC_BINARY
    o = pd.DataFrame({k: [rec[k]] * n for k in keys})
    return pd.concat([o, o[[k for k in keys if k not in hw.SMIC_OBS + hw.SMIC_BINARY]].add_prefix(hw.PRE)], axis=1)


def _w(label):
    return next(w for w in hw.WEIGHTINGS if w.label == label)


def test_binary_events_rule_a_draw_out():
    o = _obs()
    o.loc[1, "stall"] = 1.0
    o.loc[2, hw.PRE + "dip"] = 1.0
    w = hw.weights(o, _w(hw.BOTH))
    assert w[0] == pytest.approx(1.0) and w[1] == 0.0 and w[2] == 0.0
    before = hw.weights(o, hw.WEIGHTINGS[-1])  # the rule before: no binary events
    assert (before == 1.0).all()


def test_o1_and_o2_enter_as_one_correlated_term():
    o = _obs(1)
    held = {x.name: x for x in EPISODES["ymtc"].held_out}
    sd = {k: math.sqrt(held[k].sigma_obs() ** 2 + held[k].model_discrepancy ** 2) for k in hw.PAIR}
    rho = hw.pair_rho()
    assert rho == pytest.approx(0.8 * 0.15 * 0.15 / (sd["out_2026q1"] * sd["out_2024q4"])) and 0.5 < rho < 0.56
    for k in hw.PAIR:  # both one s.d. above the record, as drawn and pre-D056
        for c in (k, hw.PRE + k):
            o[c] = held[k].value * math.exp(sd[k])
    joint, indep = hw.weights(o, _w(hw.BOTH))[0], hw.weights(o, _w("both, O1 and O2 independent"))[0]
    assert indep == pytest.approx(math.exp(-1.0))
    assert joint == pytest.approx(math.exp(-0.5 * 2 / (1 + rho)))  # (1 - 2 rho + 1) / (1 - rho^2) = 2 / (1 + rho)
    assert joint > indep  # agreeing residuals count less than twice


def test_year_one_reads_the_pre_d056_replay_only_where_the_row_uses_it():
    o = _obs(2)
    o.loc[1, hw.PRE + "year1_loss"] = 0.5  # far from the record on the pre-D056 replay only
    assert hw.weights(o, _w(hw.BOTH))[1] < 1e-6
    assert hw.weights(o, _w("both, YMTC year 1 counted twice (service_loss as drawn)"))[1] == pytest.approx(1.0)
    o.loc[1, "out_2026q1"] = 3.0  # the years-2-4 row reads the replay as drawn
    assert hw.weights(o, _w("YMTC years 2-4 (O1-O3; O1 and O2 joint)"))[1] < 0.5


def test_the_pre_d056_draws_differ_only_in_service_loss():
    from pipeline.validation.calibrated import PRE_YMTC, _table, draws_for

    ep = EPISODES["ymtc"]
    _, cfg, _ = ep.setup()
    names, X = ep.draws(20)
    names2, X2 = draws_for(cfg, True, 20)
    assert list(names) == list(names2)
    j = [i for i, c in enumerate(names) if c in PRE_YMTC]
    keep = [i for i in range(len(names)) if i not in j]
    assert np.array_equal(X[:, keep], X2[:, keep]) and len(j) == 1 and not np.array_equal(X[:, j], X2[:, j]) and X2[:, j].max() > 0.6 >= X[:, j].max()
    assert float(_table(True).loc["etch.service_loss", "value_high"]) == 0.95


def test_the_report_gives_the_sensitivity_range(tmp_path):
    rows = [
        dict(
            weighting="none (the prior's draws)",
            role="central",
            median=10.6,
            p_gt3=0.957,
            ess=300,
            median_mc_lo=10.0,
            median_mc_hi=11.1,
            shift=0.0,
            shift_mc_lo=0.0,
            shift_mc_hi=0.0,
            draws=300,
            run="p6-x",
        ),
        dict(
            weighting=HI.BOTH,
            role="central",
            median=8.99,
            p_gt3=0.932,
            ess=44.8,
            median_mc_lo=8.1,
            median_mc_hi=10.5,
            shift=-1.6,
            shift_mc_lo=-2.6,
            shift_mc_hi=-0.1,
            draws=300,
            run="p6-x",
        ),
    ]
    rows += [dict(rows[1], weighting=f"s{i}", role="sensitivity", median=m, p_gt3=p) for i, (m, p) in enumerate(((9.03, 0.934), (9.30, 0.937)))]
    t = HI.weighted_text(pd.DataFrame(rows), "p6-x")
    assert "9.0 to 9.3 months and P(> 3) 93% to 94%" in t and "Monte Carlo error only" in t and "45 of 300" in t


# --- FIX-069: the binding lists ------------------------------------------------------------------------------------------


def _shares():
    m = "relative delay (installed) > {} months at 28q, M, TC"
    by = {m.format(1): dict(default=0.99, a=0.95, b=0.80, c=0.92), m.format(3): dict(default=0.97, a=0.93, b=0.70, c=0.91)}
    return pd.DataFrame([dict(claim=k, condition="all draws", bottleneck_mode="min", spec=s, share=x) for k, d in by.items() for s, x in d.items()])


def test_binding_above_lists_only_specs_under_the_line():
    sh = _shares()
    v = V.verdicts(sh, 0.9, 0.7)
    old = V.floors(v, sh).set_index("q_since_cut").binding_above.iloc[0]
    new = V.floors(v, sh, robust_share=0.9).set_index("q_since_cut").binding_above.iloc[0]
    assert old == "b (0.80); c (0.92); a (0.95)" and new == "b (0.80)"


def test_rebind_refilters_a_stored_floors_table(tmp_path):
    sh = _shares()
    v = V.verdicts(sh, 0.9, 0.7)
    f = V.floors(v, sh)  # stored before FIX-069
    sh.to_csv(tmp_path / "ROBUSTNESS.csv", index=False)
    (tmp_path / "config.yaml").write_text(yaml.safe_dump({"robustness": {"robust_share": 0.9, "fragile_share": 0.7}}))
    g = V.rebind(v, f, tmp_path)
    assert list(g.binding_above) == ["b (0.80)"] and g.drop(columns="binding_above").equals(f.drop(columns="binding_above"))
    assert V.rebind(v, f, tmp_path / "missing").equals(f)


def test_superseded_specs_are_labelled():
    text = "cert_none (0.37); idle_tools_gross (0.68, within MC error of 70%)"
    assert VM.label_superseded(text, {"idle_tools_gross"}) == ("cert_none (0.37); idle_tools_gross (0.68, within MC error of 70%; superseded on evidence)")
    assert VM.label_superseded(float("nan"), set()) == ""
    s = DB.Sources.__new__(DB.Sources)
    s.classes = pd.DataFrame(dict(spec=["idle_tools_gross", "cert_none"], **{"class": ["superseded on evidence", "live"]}))
    assert DB.sup(s, "idle_tools_gross") == "; superseded on evidence" and DB.sup(s, "cert_none") == "" and DB.sup(s, "x") == ""


def test_labels_keep_their_capitals():
    assert DB.lower_first("AI fabs first within each fab") == "AI fabs first within each fab"
    assert DB.lower_first("No further reprioritisation") == "no further reprioritisation"
    assert DB.lower_first("Full priority") == "full priority"
