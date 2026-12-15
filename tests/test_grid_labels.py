"""D-RS-GRID-43: the numbers adversary round's label / status fixes in grid.build (AN-02 wear slices never ok; AN-12 the stale West
note only while the core is off; AN-04 / AN-05 reason codes), and D-RS-GRID-42a's interpretation token."""

from __future__ import annotations

import pandas as pd
import pytest

from grid import build as gb
from grid import cts_dep

CHINA_CELLS = [
    ("china", "months", "delay_installed", "diff", "q16"),
    ("relative", "months", "delay_installed", "diff", "q28"),
    ("china", "h100e", "installed", "baseline", "q16"),
    ("relative", "compute_pct", "installed_pct", "diff", "q8"),
    ("china", "usd", "realloc_cost", "diff", "2030"),
]


def _r(side, axis, line, level, horizon, status="ok"):
    return {"combo": "x", "side": side, "axis": axis, "line": line, "level": level, "horizon": horizon, "sector": "", "status": status}


@pytest.mark.parametrize("wear", sorted(gb.WEAR_SLICES))
@pytest.mark.parametrize("cell", CHINA_CELLS)
def test_wear_slice_china_cells_never_ok(wear, cell):
    """AN-02: every China / relative cell of a fleet-wear slice combo carries a reason code, so run() makes it provisional."""
    rc = gb.reason_code(_r(*cell), {"kind": "pair", "responses": ["realloc_none", wear], "new_policy": False}, True)
    assert gb.WEAR_REASON in rc
    assert ("known wrong in mechanism" in rc) == (wear == "fleet_wear_shared")


def test_default_combo_has_no_wear_reason_and_west_is_untouched():
    rc = gb.reason_code(_r("china", "months", "delay_installed", "diff", "q16"), {"kind": "pair", "responses": ["realloc_none"]}, True)
    assert gb.WEAR_REASON not in rc
    rc = gb.reason_code(_r("west", "months", "delay_installed", "diff", "q16"), {"kind": "pair", "responses": ["fleet_wear_shared"]}, True)
    assert gb.WEAR_REASON not in rc  # the West does not read China's wear


def test_gw_far_and_west_cts_reasons():
    """AN-04: China gw levels at q28 provisional, diffs not; AN-05: the West installed tier-4 baselines."""
    ci = {"kind": "pair", "responses": []}
    assert gb.GW_FAR_REASON in gb.reason_code(_r("china", "gw", "installed_power_derived", "baseline", "q28"), ci, True)
    assert gb.GW_FAR_REASON not in gb.reason_code(_r("china", "gw", "installed_power_derived", "diff", "q28"), ci, True)
    assert gb.GW_FAR_REASON not in gb.reason_code(_r("china", "gw", "installed_power_derived", "baseline", "q16"), ci, True)
    # D-RS-GRID-43b: disagreeing with CTS alone never demotes a West installed cell
    for lvl in ("baseline", "shocked", "diff"):
        for hz in ("2027Q1", "2027Q4"):
            rc = gb.reason_code(_r("west", "h100e", "installed", lvl, hz), ci, True)
            assert gb.WEST_CTS_REASON not in rc and "CTS" not in rc
    assert "D-RS-GRID-43b" in gb.WEST_CTS_NOTE


def _combo(**kw):
    c = {
        "combo": "match_s4281+retal_tc",
        "entry": "match_s4281",
        "policy": "match_s4281",
        "retal": "retal_tc",
        "responses": [],
        "sunset": False,
        "new_policy": False,
        "c_A": {},
    }
    c.update(kw)
    return c


@pytest.mark.parametrize("core_default", [True, False])
def test_west_default_off_note_only_when_off(monkeypatch, core_default):
    """AN-12: 'default off' is written only while WEST_CORE_DEFAULT is false."""
    monkeypatch.setattr(gb, "WEST_CORE_DEFAULT", [core_default])
    notes = [n["note"] for n in gb.combo_notes(_combo(), {})]
    assert any("default off" in n for n in notes) == (not core_default)
    assert any(n == gb.LEVEL_TIMING_NOTE for n in notes)  # AN-01
    assert any(n == gb.FADE_HEADLINE for n in notes)  # AN-08's placeholder on the headline pair


def test_fade_headline_text_from_grid():
    rows = []
    for k, (a, b) in {
        "match_s4281+retal_tc": (7.25, 17.71),
        "match_s4281+retal_tc+fade_none+realloc_none": (3.82, 10.63),
        "match_s4281+retal_tc+fade_discrete+realloc_none": (4.11, 12.53),
    }.items():
        for h, v in (("q16", a), ("q28", b)):
            rows.append({"combo": k, "side": "relative", "axis": "months", "line": "delay_installed", "horizon": h, "level": "diff", "p50": v})
    t = gb.fade_headline_text(pd.DataFrame(rows), "match_s4281+retal_tc", "relative")
    assert "3.82 / 10.63" in t and "4.11 / 12.53" in t and "47% of the q16 median" in t and "40% at q28" in t


def test_interpretation_token(tmp_path):
    """D-RS-GRID-42a: interpretation rows are tagged and pinned at the cross-check their file states."""
    from tests.test_grid_cts_dep import _root

    d = pd.DataFrame(
        {
            "param_id": ["litho_cn.vintage.2022", "litho_cn.vintage.2023", "litho.M0"],
            "status": ["independent"] * 2 + ["cts_as_one_of_several"],
            "cts_ifp_sets": ["interpretation", "interpretation", "central"],
            "our_central": [21, 56, 13.9],
            "diff_and_why": ["CTS cross-check: Chinese-owned 17.0 (0.81, below)", "no figure here", "x"],
        }
    )
    st, src = cts_dep.load_status(_root(tmp_path, {"validation/restructure/px/CTS_INDEPENDENCE_px2.csv": d}))
    assert src["tagged"]["litho_cn.vintage.2022"] == "cts_sets_interpretation"
    assert src["interpretation"] == {"litho_cn.vintage.2022": 17.0} and src["interpretation_without_xcheck"] == ["litho_cn.vintage.2023"]
    assert "litho_cn.vintage.2022" not in src["own_central"] and src["own_central"]["litho.M0"] == 13.9
