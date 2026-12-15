"""The cts_dependent columns (D-RS-GRID-38): status files read at build time (latest wins, conflicts stop), read paths, the
annotation and its validation, on synthetic status files and a synthetic grid."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from grid import CTS_COLUMNS, GridWriter, cts_dep, read_grid, validate_grid, write_grid

ROOT = Path(__file__).resolve().parents[1]


def _root(tmp_path, files: dict[str, pd.DataFrame]) -> Path:
    for rel in (cts_dep.READ_PATHS, cts_dep.FALLBACK):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    for rel, d in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        d.to_csv(tmp_path / rel, index=False)
    return tmp_path


def test_fallback_when_no_lane_file(tmp_path):
    st, src = cts_dep.load_status(_root(tmp_path, {}))
    assert src["source"].startswith("coordinator") and len(src["cts_only"]) == 17
    assert "west_core.sales.2022" in src["cts_only"] and "conv.rent_stock0" not in src["cts_only"]


def test_lane_files_latest_wins_and_conflicts_stop(tmp_path):
    a = pd.DataFrame({"param": ["west_core.sales.2022", "litho.x"], "status": [cts_dep.CTS_ONLY, cts_dep.CTS_ONLY], "date": ["2026-12-05", "2026-12-05"]})
    b = pd.DataFrame({"param_id": ["west_core.sales.2022"], "status": ["independent"], "date": ["2026-12-06"]})
    root = _root(tmp_path, {"validation/restructure/px/CTS_INDEPENDENCE_px1.csv": a, "validation/restructure/px/CTS_INDEPENDENCE_px3.csv": b})
    st, src = cts_dep.load_status(root)
    assert src["source"].startswith("lanes") and "litho.x" in src["cts_only"]
    assert "west_core.sales.2022" not in src["cts_only"]  # px3's later row frees it
    assert "west_core.cn_sales.2022" in src["cts_only"]  # not in any per-block file: the central list stands
    b2 = pd.DataFrame({"param": ["litho.x"], "status": ["independent"], "date": ["2026-12-05"]})
    (root / "validation/restructure/px/CTS_INDEPENDENCE_px2.csv").write_text(b2.to_csv(index=False))
    with pytest.raises(ValueError, match="conflict for litho.x"):
        cts_dep.load_status(root)


def test_px_format_as_is_and_open_rows_do_not_override(tmp_path):
    """The px lanes' files as they write them: param_id, who, status and more columns, no date; 'open' = not classified yet."""
    d = pd.DataFrame(
        {
            "param_id": ["west_core.sales.2022", "west_core.sales.2027", "conv.rent_stock0"],
            "who": ["CTS", "CTS", "IFP"],
            "status": ["open", "independent", cts_dep.CTS_ONLY],
            "our_central": [1, 2, 3],
            "method": ["", "x", "y"],
        }
    )
    st, src = cts_dep.load_status(_root(tmp_path, {"validation/restructure/px/CTS_INDEPENDENCE_px1.csv": d}))
    assert src["open_rows_ignored"] == 1
    assert "west_core.sales.2022" in src["cts_only"]  # open: the coordinator's list stands
    assert "west_core.sales.2027" not in src["cts_only"] and "conv.rent_stock0" in src["cts_only"]


def test_bad_status_and_columns_stop(tmp_path):
    root = _root(tmp_path, {"validation/restructure/px/CTS_INDEPENDENCE_x.csv": pd.DataFrame({"param": ["a"], "status": ["maybe"]})})
    with pytest.raises(ValueError, match="unknown status"):
        cts_dep.load_status(root)
    root2 = _root(tmp_path / "b", {"validation/restructure/px/CTS_INDEPENDENCE_y.csv": pd.DataFrame({"name": ["a"], "status": ["independent"]})})
    with pytest.raises(ValueError, match="needs columns"):
        cts_dep.load_status(root2)


def test_read_paths():
    names = ["west_core.sales.2022", "litho.x", "svc.scanner_q1.setup.p_low", "litho_cn.vintage.2026"]
    p = cts_dep.read_paths(names + ["litho.N_W0@smic", "west_core.not_drawn"], names)
    assert p["west_core.sales.2022"][0] == "west" and p["litho.x"][0] == "china" and p["litho_cn.vintage.2026"][0] == "china"
    assert p["svc.scanner_q1.setup.p_low"][0] == "none" and p["litho.N_W0@smic"][0] == "none" and p["west_core.not_drawn"][0] == "none"
    assert cts_dep.cell_paths("relative", "h100e", "installed") == {"china", "west"}
    assert cts_dep.cell_paths("west", "usd", "toolmaker_revenue") == {"china"}
    assert cts_dep.cell_paths("west", "usd", "output_va") == {"west_econ"}


def _grid():
    w = GridWriter(run_id="t", module_sha="s", n_draws=4)
    x = np.array([1.0, 2.0, 3.0, 4.0])
    w.add("e1", "e1", "china", "months", "delay_installed", "q16", x, grade="D", status="provisional")
    w.add("e1", "e1", "china", "months", "delay_installed", "q8", x, grade="D", status="provisional")
    w.add("e1", "e1", "west", "months", "delay_installed", "q16", x, grade="D", status="provisional")
    w.add("e1", "e1", "west", "usd", "output_va", "2027", x, grade="D", status="provisional")
    w.not_built("e1", "e1", "relative", "months", "delay_installed", "q16")
    return w.frame()


def test_annotate_and_validate(tmp_path):
    df = _grid()
    paths = {"a.china": ("china", ""), "b.china": ("china", ""), "w.x": ("west", ""), "n.x": ("none", "")}
    kinds = {"a.china": "cts_only", "b.china": "cts_sets_central", "w.x": "cts_sets_low+high", "n.x": "cts_only"}
    out = cts_dep.annotate(df, paths, kinds)
    assert list(out.columns[-len(CTS_COLUMNS) :]) == CTS_COLUMNS and validate_grid(out) == []
    assert "cts_dependent_share" not in out.columns  # D-RS-GRID-42: dropped
    r = {(s, h): row for s, h, row in zip(out.side, out.horizon, out.to_dict("records"))}
    assert r[("china", "q16")]["cts_dependent_params"] == "a.china;b.china"
    assert r[("china", "q16")]["cts_dependent_kinds"] == "cts_only;cts_sets_central"
    assert r[("west", "q16")]["cts_dependent_params"] == "w.x" and r[("west", "q16")]["cts_dependent_kinds"] == "cts_sets_low+high"
    assert not r[("west", "2027")]["cts_dependent"] and r[("west", "2027")]["cts_swing_reason"] == "not_dependent"
    assert not r[("relative", "q16")]["cts_dependent"] and r[("relative", "q16")]["cts_own_central_reason"] == "not_built"
    p = write_grid(out, tmp_path / "g.csv")
    back = read_grid(p)
    assert list(back.columns[-len(CTS_COLUMNS) :]) == CTS_COLUMNS and back.cts_dependent.dtype == bool and validate_grid(back) == []
    bad = out.copy()
    bad.loc[0, "cts_dependent_params"] = ""
    assert any("names its tagged params" in e for e in validate_grid(bad))
    bad = out.copy()
    bad.loc[(bad.side == "china") & (bad.horizon == "q16"), "cts_dependent_kinds"] = "cts_only"
    assert any("aligned one to one" in e for e in validate_grid(bad))
    bad = out.copy()
    bad.loc[(bad.side == "china") & (bad.horizon == "q16"), "cts_dependent_kinds"] = "cts_only;sets_central"
    assert any("cts_only or cts_sets_" in e for e in validate_grid(bad))


def test_status_tags_cts_sets_rows(tmp_path):
    """D-RS-GRID-42: a one-of-several row with a CTS / IFP-set end is tagged cts_sets_<ends>; independent / none rows are not;
    our_central is kept for central-set rows."""
    d = pd.DataFrame(
        {
            "param_id": ["litho.M0", "nonfab.rented.share", "litho.foo", "west_core.sales.2022"],
            "status": ["cts_as_one_of_several", "cts_as_one_of_several", "cts_as_one_of_several", cts_dep.CTS_ONLY],
            "cts_ifp_sets": ["central", "high", "none", "central"],
            "our_central": [13.9, 0.55, 1.0, "x"],
        }
    )
    st, src = cts_dep.load_status(_root(tmp_path, {"validation/restructure/px/CTS_INDEPENDENCE_px2.csv": d}))
    t = src["tagged"]
    assert t["litho.M0"] == "cts_sets_central" and t["nonfab.rented.share"] == "cts_sets_high" and "litho.foo" not in t
    assert t["west_core.sales.2022"] == "cts_only" and t["west_core.cn_sales.2022"] == "cts_only"  # the coordinator's list stands
    assert src["own_central"] == {"litho.M0": 13.9}
    assert cts_dep.kind_of("cts_as_one_of_several", "high;low") == "cts_sets_low+high" and cts_dep.kind_of("independent", "none") == ""
    bad = d.assign(cts_ifp_sets=["middle", "none", "none", "none"])
    with pytest.raises(ValueError, match="cts_ifp_sets"):
        cts_dep.load_status(_root(tmp_path / "b", {"validation/restructure/px/CTS_INDEPENDENCE_px2.csv": bad}))


def test_swing_from_probe(tmp_path):
    """D-RS-GRID-39: the largest |swing| among the cell's params for its combo and metric; reasons where the probe has none."""
    df = _grid()
    paths = {"a.china": ("china", ""), "b.china": ("china", ""), "w.x": ("west", "")}
    base = {
        "combo": "e1",
        "axis": "months",
        "line": "delay_installed",
        "level": "diff",
        "low": 0,
        "high": 1,
        "p50_low": 0,
        "p50_high": 0,
        "width_p05_p95": 1,
        "swing_share": 0,
        "reason": "",
    }
    probe = pd.DataFrame(
        [
            dict(base, param="a.china", side="china", horizon="q16", swing=0.4),
            dict(base, param="b.china", side="china", horizon="q16", swing=-0.9),
            dict(base, param="w.x", side="west", horizon="q16", swing=np.nan, reason="no_range"),
            dict(base, param="zzz", side="china", horizon="q8", swing=5.0),
        ]
    )
    kinds = {"a.china": "cts_only", "b.china": "cts_sets_central", "w.x": "cts_only"}
    out = cts_dep.annotate(df, paths, kinds, probe)
    assert validate_grid(out) == []
    r = {(s, h): row for s, h, row in zip(out.side, out.horizon, out.to_dict("records"))}
    assert r[("china", "q16")]["cts_dependent_swing"] == -0.9 and r[("china", "q16")]["cts_swing_param"] == "b.china"
    assert r[("china", "q8")]["cts_swing_reason"] == "probe_not_covering_metric"  # zzz is not on the cell's path
    assert r[("west", "q16")]["cts_swing_reason"] == "no_range"
    assert r[("relative", "q16")]["cts_swing_reason"] == "not_built"
    other = cts_dep.annotate(df.assign(combo="e1", entry="e1"), paths, kinds, probe.assign(combo="other"))
    assert set(other.loc[other.cts_dependent, "cts_swing_reason"]) == {"probe_not_covering_combo"}
    back = read_grid(write_grid(out, tmp_path / "g.csv"))
    assert back.loc[(back.side == "china") & (back.horizon == "q16"), "cts_swing_param"].item() == "b.china"
    bad = out.copy()
    bad.loc[(bad.side == "china") & (bad.horizon == "q16"), "cts_swing_param"] = "w.x"
    assert any("one of the cell's params" in e for e in validate_grid(bad))


def test_own_central_swing_apart_from_range(tmp_path):
    """D-RS-GRID-42: own_central pins feed cts_own_central_* only; range-type pins feed cts_dependent_swing only."""
    df = _grid()
    paths = {"a.china": ("china", ""), "b.china": ("china", ""), "w.x": ("west", "")}
    kinds = {"a.china": "cts_only", "b.china": "cts_sets_central", "w.x": "cts_sets_high"}
    base = {
        "combo": "e1",
        "axis": "months",
        "line": "delay_installed",
        "level": "diff",
        "low": 0,
        "high": 1,
        "p50_low": 0,
        "p50_high": 0,
        "width_p05_p95": 1,
        "swing_share": 0,
        "reason": "",
    }
    probe = pd.DataFrame(
        [
            dict(base, param="a.china", side="china", horizon="q16", swing=0.4, pin_kind="range"),
            dict(base, param="b.china", side="china", horizon="q16", swing=-3.0, pin_kind="range"),
            dict(base, param="b.china", side="china", horizon="q16", swing=0.3, pin_kind="own_central"),
            dict(base, param="w.x", side="west", horizon="q16", swing=0.1, pin_kind="pm25"),
        ]
    )
    out = cts_dep.annotate(df, paths, kinds, probe)
    assert validate_grid(out) == []
    r = {(s, h): row for s, h, row in zip(out.side, out.horizon, out.to_dict("records"))}
    assert r[("china", "q16")]["cts_dependent_swing"] == -3.0 and r[("china", "q16")]["cts_own_central_swing"] == 0.3
    assert r[("china", "q16")]["cts_own_central_param"] == "b.china"
    assert r[("west", "q16")]["cts_own_central_reason"] == "no_own_central" and r[("west", "q16")]["cts_dependent_swing"] == 0.1
    assert r[("china", "q8")]["cts_own_central_reason"] == "probe_not_covering_metric"


EUNDO = Path("validation/restructure/CTS_INDEPENDENCE_eundo.csv")


def _eundo_overridden(root: Path) -> list:
    """D-RS-EUNDO-01c guard: the params EUNDO's file marks CTS-dependent that cts_dep.load_status (the latest lane row wins) reports
    as independent, e.g. after a later edit to validation/restructure/px/CTS_INDEPENDENCE_px1.csv's west_core.sales rows."""
    e = pd.read_csv(root / EUNDO)
    dep = set(e.loc[e.status != "independent", "param_id"])
    st, _ = cts_dep.load_status(root)
    st = st.set_index("param")
    return sorted(p for p in dep if p in st.index and st.loc[p, "status"] == "independent")


def test_eundo_status_is_not_overridden_by_px():
    """The six west_core.sales rows EUNDO marks CTS-dependent (D-RS-EUNDO-01a) stay CTS-dependent in the status the grid reads."""
    assert (ROOT / EUNDO).exists()
    assert _eundo_overridden(ROOT) == []


def test_eundo_guard_catches_a_later_px_row(tmp_path):
    """The guard fails when a px row dated after EUNDO's marks one of its rows independent."""
    later = pd.DataFrame({"param_id": ["west_core.sales.2026"], "status": ["independent"], "date": ["2026-12-31"]})
    root = _root(tmp_path, {str(EUNDO): pd.read_csv(ROOT / EUNDO), "validation/restructure/px/CTS_INDEPENDENCE_px9.csv": later})
    assert _eundo_overridden(root) == ["west_core.sales.2026"]


EUNDO_STATUS = {
    **{f"west_core.sales.{y}": ("cts_only_no_primary_found", "none") for y in range(2022, 2027)},
    "west_core.sales.2027": ("cts_as_one_of_several", "central;high"),
}


def _eundo_file_problems(d: pd.DataFrame) -> list:
    """D-RS-EUNDO-02 (FB-EU-06): CTS_INDEPENDENCE_eundo.csv holds exactly the six rows of D-RS-EUNDO-01a with their statuses and
    sets (an edit to or deletion from the file itself, which the px guard cannot see)."""
    got = {r.param_id: (r.status, str(r.cts_ifp_sets)) for r in d.itertuples()}
    return sorted(set(got.items()) ^ set(EUNDO_STATUS.items())) + ([("rows", len(d))] if len(d) != len(EUNDO_STATUS) else [])


def test_eundo_status_file_is_pinned():
    assert _eundo_file_problems(pd.read_csv(ROOT / EUNDO)) == []


def test_eundo_status_pin_catches_an_edit_or_a_deletion():
    d = pd.read_csv(ROOT / EUNDO)
    e = d.copy()
    e.loc[e.param_id == "west_core.sales.2024", "status"] = "independent"
    assert _eundo_file_problems(e)
    assert _eundo_file_problems(d[d.param_id != "west_core.sales.2027"])
    s = d.copy()
    s.loc[s.param_id == "west_core.sales.2027", "cts_ifp_sets"] = "central"
    assert _eundo_file_problems(s)
