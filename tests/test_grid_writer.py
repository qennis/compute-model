"""The results grid writer (grid/; SPEC_v1 section 3)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from grid import COLUMNS, USD_LINES, GridWriter, merge_grids, read_grid, summarise, validate_grid, weakest

RNG = np.random.default_rng(0)
V = RNG.normal(2.0, 1.5, 400)


def writer(n=400):
    return GridWriter(run_id="test-run", module_sha="abc123", n_draws=n)


def test_columns_exact():
    assert COLUMNS == [
        "entry",
        "combo",
        "side",
        "axis",
        "level",
        "line",
        "country",
        "sector",
        "firm",
        "horizon",
        "p05",
        "p50",
        "p95",
        "mean",
        "share_over_1m",
        "share_over_3m",
        "grade",
        "status",
        "run_id",
        "module_sha",
    ]
    w = writer()
    w.add("e", "e", "china", "months", "delay_installed", "q8", V, grade="C")
    assert list(w.frame().columns) == COLUMNS


def test_summary_per_draw():
    s = summarise(V, months=True)
    assert s["p05"] == pytest.approx(np.quantile(V, 0.05)) and s["p50"] == pytest.approx(np.median(V))
    assert s["mean"] == pytest.approx(V.mean()) and s["share_over_1m"] == pytest.approx(np.mean(V > 1)) and s["share_over_3m"] == pytest.approx(np.mean(V > 3))
    assert math.isnan(summarise(V)["share_over_1m"])
    with pytest.raises(ValueError):
        summarise([1.0, np.nan])
    with pytest.raises(ValueError):
        writer().add("e", "e", "china", "months", "delay_installed", "q8", V[:10], grade="C")  # not the index's draw count


def test_levels_and_relative_are_per_draw():
    w = writer()
    b, s = 100 + V, 90 + np.random.default_rng(1).normal(0, 3, 400)
    w.add_levels("e", "e+r", "china", "h100e", "installed", "q8", b, s, grade="B")
    df = w.frame()
    d = df[df.level == "diff"].iloc[0]
    assert d.p50 == pytest.approx(np.median(s - b)) and d.p50 != pytest.approx(np.median(s) - np.median(b), abs=1e-12)
    w2 = writer()
    cb, cs, wb, ws = 1 + V**2, 0.8 + V**2, 2 + V**2, 1.9 + V**2
    w2.add_relative("e", "e", "compute_pct", "installed_pct", "q8", (cb, cs), (wb, ws), grade="C")
    w2.add_relative("e", "e", "months", "delay_installed", "q8", V, V / 2, grade="C")
    w2.add_relative("e", "e", "h100e", "installed", "q8", (cb, cs), (wb, ws), grade="C")
    df2 = w2.frame()
    rc = df2[(df2.axis == "compute_pct")].iloc[0]
    assert rc.p50 == pytest.approx(np.median(100 * (1 - (cs / cb) / (ws / wb))))
    assert set(df2[df2.axis == "h100e"].line) == {"installed_ratio", "installed_gap"} and len(df2[df2.axis == "h100e"]) == 6
    with pytest.raises(ValueError):
        w2.add_relative("e", "e", "gw", "installed_power", "q8", (cb, cs), (wb, ws), grade="C")


def test_not_built_is_explicit_and_empty(tmp_path):
    w = writer()
    w.add("e", "e", "west", "usd", "output_va", "2027", V * 1e9, grade="C", country="US", sector="autos")
    n = w.fill_not_built("e", "e", years=(2027,))
    df = w.frame()
    nb = df[df.status == "not_built"]
    assert n == len(nb) > 0 and nb[["p05", "p50", "p95", "mean"]].isna().all().all()
    # every section 3a line is there, on its side, built or not_built
    usd = df[df.axis == "usd"]
    for line, (sides, _, _) in USD_LINES.items():
        for side in sides:
            assert ((usd.line == line) & (usd.side == side)).any(), (line, side)
    assert (df.status != "").all()
    p = w.write(tmp_path / "GRID.csv")
    back = read_grid(p)
    assert validate_grid(back) == [] and len(back) == len(df)
    assert back[back.status == "not_built"][["p05", "mean"]].isna().all().all()
    txt = p.read_text().splitlines()
    assert txt[0] == ",".join(COLUMNS)


def row(**kw):
    r = dict(
        entry="e",
        combo="e",
        side="china",
        axis="months",
        level="diff",
        line="delay_installed",
        country="",
        sector="",
        firm="",
        horizon="q8",
        p05=0.0,
        p50=1.0,
        p95=2.0,
        mean=1.0,
        share_over_1m=0.5,
        share_over_3m=0.0,
        grade="C",
        status="ok",
        run_id="r",
        module_sha="s",
    )
    r.update(kw)
    return r


@pytest.mark.parametrize(
    "bad,needle",
    [
        (dict(status=""), "never blank"),
        (dict(status="not_built", p50=0.0, p05=np.nan, p95=np.nan, mean=np.nan, share_over_1m=np.nan, share_over_3m=np.nan), "never zero"),
        (dict(level="shocked"), "diff by construction"),
        (dict(axis="usd", line="output_va", horizon="2027", share_over_1m=np.nan, share_over_3m=np.nan), "not in"),
        (dict(axis="usd", side="west", line="output_va", horizon="q8", share_over_1m=np.nan, share_over_3m=np.nan), "usd horizon is a year"),
        (dict(horizon="8"), "horizon is q<k> or YYYYQn"),
        (dict(grade=""), "grade"),
        (dict(run_id=""), "run_id and module_sha"),
        (dict(combo="other+e"), "combo must start with its entry"),
        (dict(side="relative", axis="gw", line="installed_power", share_over_1m=np.nan, share_over_3m=np.nan), "no gw on side relative"),
        (dict(axis="compute_pct", line="installed_pct"), "share_over_* are for months"),
        (dict(share_over_1m=np.nan), "share_over_1m and share_over_3m"),
        (dict(sector="autos"), "usd dimensions"),
    ],
)
def test_rules_reject(bad, needle):
    errs = validate_grid(pd.DataFrame([row(**bad)], columns=COLUMNS))
    assert any(needle in e for e in errs), errs


def test_three_levels_and_unique_keys():
    r = dict(axis="h100e", line="installed", share_over_1m=np.nan, share_over_3m=np.nan)
    df = pd.DataFrame([row(level="baseline", **r), row(level="shocked", **r)], columns=COLUMNS)
    assert any("baseline, shocked and diff" in e for e in validate_grid(df))
    df = pd.DataFrame([row(), row()], columns=COLUMNS)
    assert any("share a key" in e for e in validate_grid(df))
    a, b = writer(), writer()
    a.add("e", "e", "china", "months", "delay_installed", "q8", V, grade="C")
    b.add("e", "e", "west", "months", "delay_installed", "q8", V, grade="C")
    assert len(merge_grids([a.frame(), b.frame()])) == 2
    with pytest.raises(ValueError):
        merge_grids([a.frame(), a.frame()])


def test_weakest_grade():
    assert weakest("B", "D", "A") == "D"


def test_float_round_trip_int_horizon_and_not_built_grade(tmp_path):
    w = writer(3)
    v = np.array([123456789012.345, 98765432109.876, 1.0e11 + 0.123])
    w.add("e", "e", "west", "usd", "output_va", 2027, v, grade="C")
    w.add("e", "e", "china", "months", "delay_installed", 8, [1.0, 2.0, 5.0], grade="C")
    df = w.frame()
    assert set(df.horizon) == {"2027", "q8"}
    back = read_grid(w.write(tmp_path / "g.csv"))
    assert (back[["p05", "p50", "p95", "mean"]].to_numpy() == df[["p05", "p50", "p95", "mean"]].to_numpy()).all()
    r = row(status="not_built", grade="C", **{k: np.nan for k in ("p05", "p50", "p95", "mean", "share_over_1m", "share_over_3m")})
    assert any("no grade" in e for e in validate_grid(pd.DataFrame([r], columns=COLUMNS)))


@pytest.mark.parametrize(
    "bad,needle",
    [
        (dict(side="china", axis="gw", line="installed_power", share_over_1m=np.nan, share_over_3m=np.nan), "not in"),
        (dict(horizon="q7"), "q<k> horizons are"),
        (dict(country="US"), "usd dimensions"),
    ],
)
def test_checker_rules(bad, needle):
    assert any(needle in e for e in validate_grid(pd.DataFrame([row(**bad)], columns=COLUMNS)))


def test_china_gw_is_marked_derived():
    w = writer()
    w.add_levels("e", "e", "china", "gw", "installed_power_derived", "q8", 1 + V**2, 0.9 + V**2, grade="D", status="provisional")
    assert set(w.frame().line) == {"installed_power_derived"}


def test_west_power_supply_paths_and_binding_share(tmp_path):
    """The C2 decision: the West core is the per-draw min of a power path and a supply path; both are h100e lines, and
    binding_power_share is the share of draws power-bound (mean only; p05/p50/p95 empty)."""
    w = writer()
    pw, sp = 100 + V**2, 120 + V
    w.add_levels("retal_tc", "retal_tc", "west", "h100e", "power_capacity", "q8", pw, pw * 0.99, grade="D", status="provisional")
    w.add_levels("retal_tc", "retal_tc", "west", "h100e", "supply_capacity", "q8", sp, sp * 0.9, grade="D", status="provisional")
    bb, bs = (pw <= sp).astype(float), (pw * 0.99 <= sp * 0.9).astype(float)
    w.add_share("retal_tc", "retal_tc", "west", "h100e", "binding_power_share", 8, bb, bs, grade="D", status="provisional")
    df = read_grid(w.write(tmp_path / "g.csv"))
    sh = df[df.line == "binding_power_share"].set_index("level")
    assert sh.loc["baseline", "mean"] == pytest.approx(bb.mean()) and sh.loc["diff", "mean"] == pytest.approx(bs.mean() - bb.mean())
    assert sh[["p05", "p50", "p95"]].isna().all().all()
    with pytest.raises(ValueError):
        w.add_share("e", "e", "west", "h100e", "binding_power_share", 8, V, V, grade="D")
    r = dict(axis="h100e", side="west", line="binding_power_share", share_over_1m=np.nan, share_over_3m=np.nan)
    bad = pd.DataFrame(
        [row(level=lv, mean=m, p05=np.nan, p50=np.nan, p95=np.nan, **r) for lv, m in (("baseline", 1.3), ("shocked", 0.5), ("diff", 0.1))], columns=COLUMNS
    )
    assert any("mean = the share" in e for e in validate_grid(bad))
    q = pd.DataFrame(
        [row(level=lv, mean=0.9, p05=0.0, p50=1.0, p95=0.5 if lv == "diff" else 1.0, **r) for lv in ("baseline", "shocked", "diff")], columns=COLUMNS
    )
    assert any("0/1 indicator" in e for e in validate_grid(q))


def test_entry_ids_checked_against_library_with_provisional_chain_cuts():
    w = writer()
    for e in ("retal_tc", "chain_cowos30", "chain_cowos60", "typo_entry"):
        w.add(e, e, "china", "months", "delay_installed", "q8", V, grade="C")
    df = w.frame()
    errs = validate_grid(df, library_ids=["retal_tc"])
    assert len(errs) == 1 and errs[0].endswith("['typo_entry']")
    assert validate_grid(df) == []  # without library_ids, as before


def test_an_ok_cell_with_an_empty_p50_is_a_declared_share_line():
    """D-RS-CAND-02: in the built grid, a status-ok row with an empty p50 is a declared quantile-less class (a share-of-draws line,
    SHARE_LINES, written by add_share) and carries its mean; no other ok row may lack its median."""
    from pathlib import Path
    from grid.writer import SHARE_LINES

    path = Path(__file__).resolve().parents[1] / "grid" / "GRID.csv"
    if not path.exists():
        pytest.skip("grid/GRID.csv is not here")
    g = pd.read_csv(path, low_memory=False, usecols=["combo", "axis", "level", "line", "horizon", "p50", "mean", "status"])
    e = g[(g.status == "ok") & g.p50.isna()]
    bad = e[~e.line.isin(SHARE_LINES)]
    assert bad.empty, f"{len(bad)} ok rows with no p50 outside the declared classes, e.g. {bad.head(5).to_dict('records')}"
    assert e["mean"].notna().all(), "a share row must carry its mean"
