"""The brief's and the card's idle-tools rows beside "none" and the 'what history says' paragraph (hill-climb block RP; FIX-063)."""

import numpy as np
import pandas as pd

from pipeline.reports import history_idle as HI


def _run(tmp_path, specs, idle_pool=True):
    d = tmp_path / "runs" / "p6-test"
    (d / "outputs").mkdir(parents=True)
    rows = []
    for spec, vals in specs.items():
        for mode in ("min", "ces"):
            for i, v in enumerate(vals):
                rows.append({"spec": spec, "bottleneck_mode": mode, "draw": i, "M|TC|installed|16": v if mode == "min" else -99.0, "M|TC|installed|28": 2 * v})
    pd.DataFrame(rows).to_parquet(d / "outputs" / "robustness_draws.parquet", index=False)
    cfg = {"model": {"bottleneck_mode": "min", **({"idle_pool": "net"} if idle_pool else {})}}
    return d, cfg


def test_idle_rows_read_the_specs_draws_at_the_default_rule(tmp_path):
    vals = np.linspace(0, 10, 1001)[:1000]
    d, cfg = _run(tmp_path, {"idle_tools": vals, "idle_tools_net_ai": vals + 5, "default": vals + 9})
    r = {x["spec"]: x for x in HI.idle_rows(d, cfg)}
    a = r["idle_tools"]
    assert a["n"] == 1000 and abs(a["p50"] - np.median(vals)) < 1e-12 and a["over_3"] == float((vals > 3).mean())
    assert a["mc_lo"] <= a["p50"] <= a["mc_hi"] and a["p50_28"] == 2 * a["p50"]
    assert r["idle_tools_net_ai"]["over_3"] == float((vals + 5 > 3).mean())
    cells = HI.idle_cells(r["idle_tools_net_ai"])
    assert cells[0].startswith(f"{np.median(vals + 5):.1f} [MC ") and cells[2] == "100%"


def test_p_over_3_is_marked_within_mc_error_of_the_robust_line(tmp_path):
    vals = np.r_[np.full(895, 5.0), np.full(105, 1.0)]  # 0.895: within 2 s.e. (0.019) of 0.9
    d, cfg = _run(tmp_path, {"idle_tools": vals, "idle_tools_net_ai": np.full(1000, 5.0)})
    r = {x["spec"]: x for x in HI.idle_rows(d, cfg)}
    assert r["idle_tools"]["mark_3"] and "within MC error of 90%" in HI.idle_cells(r["idle_tools"])[2]
    assert not r["idle_tools_net_ai"]["mark_3"]


def test_a_run_before_fix060_gives_no_idle_number(tmp_path):
    d, cfg = _run(tmp_path, {"idle_tools": np.full(10, 3.0)}, idle_pool=False)
    rows = HI.idle_rows(d, cfg)
    assert all("predates FIX-060" in r["missing"] for r in rows)
    assert HI.idle_cells(rows[0])[1:] == ("n/a", "n/a", "n/a")
    d2, cfg2 = _run(tmp_path / "b", {"idle_tools": np.full(10, 3.0)})
    r2 = {x["spec"]: x for x in HI.idle_rows(d2, cfg2)}
    assert "n" in r2["idle_tools"] and "not in run" in r2["idle_tools_net_ai"]["missing"]
    assert "n/a" in HI.card_idle_line(d, cfg) and "own slack at t=0" in HI.card_idle_line(d, cfg)


def test_the_none_label_states_its_assumption():
    assert "no idle tools beyond the model's own slack at t=0" in HI.NONE_LABEL


def _results(tmp_path, run="p6-x", o1_flag="model low"):
    res = tmp_path / "results"
    res.mkdir()
    pd.DataFrame(
        [
            dict(observable="out_2026q1", verdict="PASS", directional_flag=o1_flag, record_percentile=0.987, pred_p50=1.276, value=1.9),
            dict(observable="out_2024q4", verdict="PASS", directional_flag=np.nan, record_percentile=0.72, pred_p50=1.12, value=1.24),
            dict(observable="dom_share_added", verdict="PASS", directional_flag="model low", record_percentile=1.0, pred_p50=0.5, value=0.8),
        ]
    ).to_csv(res / "ymtc_y24_scores.csv", index=False)
    pd.DataFrame(
        [
            dict(
                weighting="none (the prior's draws)",
                median=10.61,
                p_gt3=0.957,
                ess=300,
                median_mc_lo=10.0,
                median_mc_hi=11.1,
                shift=0.0,
                shift_mc_lo=0.0,
                shift_mc_hi=0.0,
                draws=300,
                run=run,
            ),
            dict(
                weighting=HI.BOTH,
                median=9.30,
                p_gt3=0.937,
                ess=48.0,
                median_mc_lo=8.33,
                median_mc_hi=10.51,
                shift=-1.31,
                shift_mc_lo=-2.36,
                shift_mc_hi=-0.11,
                draws=300,
                run=run,
            ),
        ]
    ).to_csv(res / "history_weighted.csv", index=False)
    return res


def test_history_paragraph_reads_the_scored_files(tmp_path):
    smic = pd.DataFrame([dict(variant="default", growth_p50=1.96, at_central_2_7_or_more=0.045)])
    (line,) = HI.history_lines(smic, "p6-x", _results(tmp_path))
    assert "all three observables pass" in line and "above 98.7% of draws" in line and "above every draw" in line
    assert "1.96x" in line and "Both histories read low on output under the controls" in line
    assert "9.3 months [MC 95% 8.3, 10.5]" in line and "94%" in line and "secondary" in line and "48 of 300" in line
    assert "computed on run" not in line


def test_history_paragraph_names_another_run_and_drops_the_claim_without_the_flags(tmp_path):
    smic = pd.DataFrame([dict(variant="default", growth_p50=2.8, at_central_2_7_or_more=0.6)])
    (line,) = HI.history_lines(smic, "p6-other", _results(tmp_path, o1_flag=np.nan))
    assert "computed on run p6-x, not this document's run p6-other" in line
    assert "Both histories point the same way" not in line
    assert HI.history_lines(None, "p6-x", tmp_path) == []  # neither file: nothing
