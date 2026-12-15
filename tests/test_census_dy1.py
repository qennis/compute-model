"""Hill-climb DY: China's share of US sintered-NdFeB imports by value behind collection DY1 (pipeline/evidence/census_dy1.py)."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from pipeline.evidence import census_dy1 as dy
from pipeline.evidence import census_mg1 as mg

HAVE_RAW = mg.RAW.is_dir() and any(mg.RAW.glob("*HS10_850511*.json"))


def test_annual_is_dollars_over_dollars_and_unit_values_are_sums_over_sums():
    m = pd.DataFrame({"china_usd": [90.0, 10.0], "all_usd": [100.0, 100.0], "china_kg": [3.0, 1.0], "all_kg": [4.0, 2.0]}, index=["2025-01", "2025-02"])
    a = dy.annual(m).loc["2025"]
    assert math.isclose(a.share_value, 0.5) and math.isclose(a.share_weight, 4 / 6) and a.months == 2
    assert math.isclose(a.uv_china, 100 / 4) and math.isclose(a.uv_other, 100 / 2) and math.isclose(a.uv_ratio, 2.0)


@pytest.mark.skipif(not HAVE_RAW, reason="raw layer's Census copies not present")
def test_the_raw_months_by_weight_are_mg1s_and_the_claims_state_them():
    m = dy.monthly()
    w = mg.monthly()
    assert ((m.china_kg / 1000 - w.china).abs().max() < 1e-9) and ((m.all_kg / 1000 - w["all"]).abs().max() < 1e-9)
    a = dy.annual(m)
    assert a.months.tolist() == [12, 12, 12, 8]
    assert [round(x, 3) for x in a.share_value] == [0.868, 0.84, 0.812, 0.734]
    assert (a.share_value < a.share_weight).all() and (a.uv_ratio > 1.5).all()  # the non-Chinese magnets cost more a kilogram
    rows = dy.claims(m)
    assert [r["claim_id"] for r in rows] == ["DY1-001", "DY1-002", "DY1-003", "DY1-004"]
    assert [r["value"] for r in rows] == ["0.868", "0.840", "0.812", "0.734"]
    for r in rows:
        text = (mg.RAW / r["page_or_figure"].split("file ")[-1]).read_text()
        assert all(q in text for q in r["quote"].split("\n")) and r["grade"] == "A"
