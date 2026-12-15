"""Hill-climb CU: the customs counts behind collection CU1 (pipeline/evidence/customs_cu1.py)."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from pipeline.evidence import customs_cu1 as cu

HAVE_RAW = (cu.RAW / "comtrade_tl").is_dir() and (cu.RAW / "gacc").is_dir()


def test_rate_is_pace_over_cumulative_with_2026_annualised():
    s = {"2019": 100.0, "2020": 100.0, "2025": 50.0, "2026H": 40.0}
    assert math.isclose(cu.rate(s, ["2025"], ["2019", "2020", "2025"]), 50 / 250)
    assert math.isclose(cu.rate(s, ["2026H"], ["2019", "2020", "2025"]), 60 / 250)  # 40 in eight months = 60 a year
    assert math.isclose(cu.rate(s, ["2020", "2025"], ["2019", "2020", "2025"]), 75 / 250)


def test_ratios_divide_by_three_litho_rates():
    years = [str(y) for y in cu.YEARS]
    a = pd.DataFrame({**{y: [100.0, 200.0, 10.0] for y in years}, "2026H": [80.0, 160.0, 8.0]}, index=["litho", "dry_etch", "litho_nl"])
    a.loc["dry_etch", "2025"] = 400.0
    r = cu.ratios(a, 0.2).set_index(["group", "window"])
    row = r.loc[("dry_etch", "2025")]
    etch_rate = 400 / (200 * 6 + 400)
    assert math.isclose(row["rate"], etch_rate)
    assert math.isclose(row["over_model"], etch_rate / 0.2)
    assert math.isclose(row["over_litho"], etch_rate / (100 / 700))
    assert math.isclose(row["over_litho_nl"], etch_rate / (10 / 70))
    assert (r.loc["litho", "over_litho"] == 1.0).all()


def test_quarterly_fills_the_short_2025_quarter_from_the_annual_total():
    c = pd.DataFrame(
        [dict(line="84862041", partner="JPN", freq="A", period="2025", units=100.0, usd=0.0, unit="u", file="x")]
        + [dict(line="84862041", partner="JPN", freq="M", period=f"2024{m:02d}", units=1.0, usd=0.0, unit="u", file="x") for m in range(1, 13)]
    )
    g = pd.DataFrame(
        [dict(line="84862041", partner="JPN", freq="M", period=f"2025{m:02d}", units=5.0, usd=0.0, unit="u", file="y") for m in range(1, 12)]
    )  # January-November, as GACC's D lines
    q = cu.quarterly(c, g).loc["dry_etch"]
    assert q["2024Q4"] == 3 and q["2025Q1"] == 15 and q["2025Q3"] == 15
    assert q["2025Q4"] == 100 - 45  # the annual total less Q1-Q3


@pytest.mark.skipif(not HAVE_RAW, reason="the raw trade layer (raw/trade, untracked) is not present")
def test_counts_and_cu1_rows_reproduce():
    c, g = cu.load()
    a = cu.annual(c, g)
    assert a.loc["dry_etch", "2024"] == 1547 and a.loc["litho", "2025"] == 743 and a.loc["litho_nl", "2026H"] == 117
    rows = {r["claim_id"]: r for r in cu.claims(c, g, 4 * 16 / 390)}
    ev = pd.read_csv(cu.ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    latest = {cid: f"{cid}-c1" if f"{cid}-c1" in ev.index else cid for cid in rows}  # FIX-052: CU1-001 and CU1-010 superseded
    assert {k: v for k, v in latest.items() if v != k} == {"CU1-001": "CU1-001-c1", "CU1-010": "CU1-010-c1"}
    for cid, r in rows.items():
        e = ev.loc[latest[cid]]
        assert e["quantity"] == r["quantity"], cid
        assert e["quote"] == r["quote"], cid
        assert float(e["value"]) == float(r["value"]), cid


def test_quarterly_counts_a_month_from_one_source():
    """FIX-052: a line and month both sources have (GACC's A lines from 2024-01) is GACC's alone, never the sum of both."""
    c = pd.DataFrame([dict(line="84862039", partner="NLD", freq="M", period=f"2024{m:02d}", units=7.0, usd=0.0, unit="u", file="x") for m in range(1, 13)])
    g = pd.DataFrame([dict(line="84862039", partner="NLD", freq="M", period=f"2024{m:02d}", units=5.0, usd=0.0, unit="u", file="y") for m in range(1, 13)])
    q = cu.quarterly(c, g)
    assert q.loc["litho", "2024Q1"] == 15 and q.loc["litho_nl", "2024Q4"] == 15  # GACC's, not 7 x 3 + 5 x 3
    q = cu.quarterly(c, g[g.period >= "202407"])
    assert q.loc["litho", "2024Q1"] == 21 and q.loc["litho", "2024Q3"] == 15  # Comtrade's where GACC lacks the month


@pytest.mark.skipif(not HAVE_RAW, reason="the raw trade layer (raw/trade, untracked) is not present")
def test_each_groups_quarters_sum_to_its_year():
    """FIX-052: a group's four quarters of 2023, 2024 and 2025 sum to its annual count (Comtrade's monthly and annual files differ by
    revisions of up to five machines in 2023; a year counted twice would add 100%)."""
    c, g = cu.load()
    a, q = cu.annual(c, g), cu.quarterly(c, g)
    for y in ("2023", "2024", "2025"):
        s = q[[k for k in q.columns if k.startswith(y)]].sum(axis=1)
        assert ((s - a[y]).abs() <= 5).all(), (y, (s - a[y]).to_dict())
    assert q.loc["litho", "2024Q4"] == 297 and q.loc["litho_nl", "2024Q4"] == 82
