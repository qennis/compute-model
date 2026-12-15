"""Hill-climb MG: China's share of US sintered-NdFeB imports behind collection MG1 (pipeline/evidence/census_mg1.py)."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from pipeline.evidence import census_mg1 as mg

HAVE_RAW = mg.RAW.is_dir() and any(mg.RAW.glob("*HS10_850511*.json"))
C1 = mg.ROOT / "trade_data" / "out" / "C1_census_ndfeb_tonnes_monthly.csv"


def test_annual_is_tonnes_over_tonnes_not_the_mean_of_months():
    m = pd.DataFrame({"china": [90.0, 10.0], "all": [100.0, 100.0]}, index=["2025-01", "2025-02"])
    m["share"] = m.china / m["all"]
    a = mg.annual(m).loc["2025"]
    assert math.isclose(a.share, 0.5) and a.months == 2
    assert a.min_month == "2025-02" and a.max_month == "2025-01"


@pytest.mark.skipif(not HAVE_RAW, reason="raw layer's Census copies not present")
def test_the_raw_months_are_the_projects_c1_table_and_the_claims_state_them():
    m = mg.monthly()
    c1 = pd.read_csv(C1, dtype={"period": str}).set_index("period")
    c1.index = c1.index.str[:4] + "-" + c1.index.str[4:]
    c1 = c1.loc[m.index]
    assert (m.china - c1.china_tonnes).abs().max() < 1e-6 and (m["all"] - c1.all_origins_tonnes).abs().max() < 1e-6
    a = mg.annual(m)
    assert a.months.tolist() == [12, 12, 12, 8]
    assert [round(x, 3) for x in a.share] == [0.921, 0.889, 0.903, 0.824]
    rows = mg.claims(m)
    assert [r["claim_id"] for r in rows] == ["MG1-001", "MG1-002", "MG1-003", "MG1-004"]
    assert [r["value"] for r in rows] == ["0.921", "0.889", "0.903", "0.824"]
    for r in rows:
        text = (mg.RAW / r["page_or_figure"].split("file ")[-1]).read_text()
        assert all(q in text for q in r["quote"].split("\n")) and r["grade"] == "A"
