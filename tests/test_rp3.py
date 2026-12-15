"""Hill-climb block RP3 (FIX-073, from AR7): the readers behind the brief's and the card's new sentences (the allied layer's part,
limb (A)'s two readings, what is modelled, the rest of the fleet's dollar range, stockpiling), checked against the run's files read
here independently of the generator."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import model_card as MCARD

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-be5ef902dc85"  # the canonical run block RP3 regenerated the documents against (read only)
DRAWS = ROOT / "runs" / RUN / "outputs" / "robustness_draws.parquet"
COL = "M|TC|installed|16"


def test_quarters_and_bill_dates_are_read_not_typed(tmp_path):
    assert DB._quarter("2027Q1", 0) == "2027Q1" and DB._quarter("2027Q1", 5) == "2028Q2" and DB._quarter("2027Q3", 16) == "2031Q3"
    b = DB.bill_status("S4281")
    assert b == dict(name="S. 4281", introduced="13 April 2026", reported=None)  # raw/bills' bill-status record
    assert DB.bill_status("HR8170")["reported"] == "22 April 2026"
    assert DB.bill_status("SA6691") is None and DB.bill_status("S4281", tmp_path) is None
    assert DB.baseline_date() == "12 October 2026"  # docs/ODD.md section 3
    pu = pd.DataFrame(dict(param=["scenario.cut_start_q"], value_low=["-0.49"], value_central=["2"], value_high=["5.49"]))
    t = DB.modelled_text({"model": {"bill_text": "S4281"}, "horizon": {"start": "2027Q1"}}, pu)
    assert t.startswith(
        "**What is modelled.** S. 4281 as introduced on 13 April 2026 (the House committee ordered its companion, H.R. 8170, reported amended on 22 April 2026)"
    )
    assert "between 2027Q1 and 2028Q2 (central 2027Q3)" in t and "16 quarters after them is 2031Q1 to 2032Q2" in t
    assert "28 quarters after them is 2034Q1 to 2035Q2" in t
    assert DB.modelled_text({"model": {}, "horizon": {"start": "2027Q1"}}, pu) is None


def test_ca_gloss_is_the_model_s_scenario_not_allied_compliance():
    # D-HC-02: C-A keeps case-by-case licensing with no denial policy; the brief must not read as "the allies comply"
    assert "own controls only" not in DB.CERT_TEXT["C-A"] and "case-by-case" in DB.CERT_TEXT["C-A"] and "D-HC-02" in DB.CERT_TEXT["C-A"]
    assert "case-by-case" in DB.SPEC_TEXT["cert_CA"] and "denial" in DB.SPEC_TEXT["cert_CA_mirror"]


@pytest.fixture(scope="module")
def src():
    if not DRAWS.exists():
        pytest.skip("the canonical run's robustness draws are not here")
    return DB.load(RUN)


def test_allied_layer_and_mirror_match_the_draws(src):
    d = pd.read_parquet(DRAWS, columns=["spec", "bottleneck_mode", "draw", COL])
    d = d[d.bottleneck_mode == DB.mode_of(src.cfg)].pivot(index="draw", columns="spec", values=COL)
    a = DB.allied_layer(src)
    assert a["layer"] == pytest.approx(float(np.median(d["default"] - d["cert_none"])))
    assert a["none"] == pytest.approx(float(d["cert_none"].median())) and a["default"] == pytest.approx(float(d["default"].median()))
    assert a["share"] > 0.85  # "nearly all" on this run (AR7: 0.94)
    m = DB.paired_change(src.run_dir, "cert_CA_mirror", DB.mode_of(src.cfg))
    assert m["spec"] == pytest.approx(float(d["cert_CA_mirror"].median()))
    s = DB.paired_change(src.run_dir, "surge", DB.mode_of(src.cfg))
    assert s["change"] == pytest.approx(float(np.median(d["surge"] - d["default"])))
    text = "\n".join(DB.in_short(src))
    assert f"{DB.f1(a['layer'])} of its {DB.f1(a['default'])} months" in text and f"about {DB.f1(m['spec'])} months" in text
    assert "at the least favourable of the model's bottleneck rules" in text and "**What is modelled.**" in text
    k = DB.HI.sb_knockouts(RUN)
    if k is not None:
        assert f"with both off about {DB.f1(k['both']['median'])} months remain" in text
    card = "\n".join(MCARD.cert_lines(src.run_dir, src.cfg))
    assert f"{DB.f1(-DB.paired_change(src.run_dir, 'cert_none', DB.mode_of(src.cfg))['change'])} (the median" in card


def test_rest_of_fleet_prints_the_value_range(src):
    r = pd.read_csv(src.run_dir / "rest_cost6.csv")
    r = r[
        (r.regime == "hold")
        & (r.part == "total")
        & (r.q_since_cut == 16)
        & (r.p == "central")
        & (r.smic_op == "defect")
        & r.policy.isin(["none", "mix", "floor", "full"])
    ]
    t = DB.rest_text(src)
    assert f"${r.usd_bn_yr_p50_low_value.min():.0f}bn to ${r.usd_bn_yr_p50_high_value.max():.0f}bn across that value's own range" in t
    assert "mature-node chips" in t
    assert "sec. 3(c)(4)" in DB.stockpile_text(src)
