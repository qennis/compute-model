"""Library gate: a hand-written entry (match_s4281, SPEC_v1 section 1's example) round-trips library loader -> validator -> a stub
run on the shared draw index -> grid rows -> GRID.csv -> read back and validated."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import draws
from grid import USD_LINES, GridWriter, read_grid, validate_grid
from library import combo_id, default_context, load_library, to_model_inputs

FIX = Path(__file__).resolve().parent / "fixtures" / "library"
SEEDS, N = (1, 2), 25


def val(P, x):
    """A value as the China block reads it (a number, a row, or a sum of rows), per draw."""
    if isinstance(x, str):
        return sum(np.asarray(P[a], dtype=float) for a in x.split("+"))
    return np.full(P["_N"], float(x))


def stub_run(mi, P):
    """A stand-in for the engines: per-draw arrays built from the entry's c_A / c_Z and the index's draws (the real cores are the
    migration's job). China months grow with the US lever x servicing denial; the West's with the summed retaliation depth."""
    n = P["_N"]
    china = 12.0 * val(P, mi.c_A.get("US", 0.0)) * val(P, mi.c_A.get("service:US", 0.0)) * (1 + 0.1 * np.asarray(P["scenario.cut_start_q"]))
    west = sum((val(P, v) for k, v in mi.c_Z.items() if k not in ("cascade",)), np.zeros(n)) * 1.5
    base_h = 4.14e6 * (1 + 0.05 * np.asarray(P["scenario.cut_effectiveness.tool"]))
    return dict(
        china_months=china,
        west_months=west,
        h_base=base_h,
        h_shock=base_h * (1 - china / 100),
        w_base=np.full(n, 16e6) * (1 + 0.01 * np.asarray(P["fold.q"])),
        w_shock=np.full(n, 16e6) * (1 + 0.01 * np.asarray(P["fold.q"])) * (1 - west / 100),
    )


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    cfg = draws.load_cfg()
    table = draws.load_table(cfg)
    return table, draws.build(tmp_path_factory.mktemp("idx"), cfg, table, seeds=SEEDS, n=N)


def test_match_s4281_round_trip(index, tmp_path):
    table, path = index
    lib = load_library(FIX, default_context())  # loader + validator (strict source ids)
    pol = lib.get("match_s4281")
    assert pol["status"] == "example" and pol["hits"]["china"] == {"US": 1, "service:US": "scenario.service_denial"}
    retal = lib.get(pol["triggers"][0]["entry"])
    resp = lib.get("realloc_none")
    combo = combo_id("match_s4281", "realloc_none", "retal_tc", lib=lib)
    assert combo == "match_s4281+retal_tc+realloc_none"
    mi = to_model_inputs(pol)
    mr = to_model_inputs(retal)
    assert to_model_inputs(resp).c_A == {"realloc": "none"}
    ids, P = draws.batch_values(path, table)  # the shared draw index
    out = stub_run(type(mi)(**{**mi.__dict__, "c_Z": mr.c_Z}), P)
    w = GridWriter(run_id="stub-a0", module_sha="test", n_draws=len(ids))
    w.add("match_s4281", combo, "china", "months", "delay_installed", "q8", out["china_months"], grade="C")
    w.add("match_s4281", combo, "west", "months", "delay_installed", "q8", out["west_months"], grade="D")
    w.add_relative("match_s4281", combo, "months", "delay_installed", "q8", out["china_months"], out["west_months"], grade="D")
    w.add_levels("match_s4281", combo, "china", "h100e", "installed", "q8", out["h_base"], out["h_shock"], grade="C", status="provisional")
    w.add_levels("match_s4281", combo, "west", "h100e", "installed", "q8", out["w_base"], out["w_shock"], grade="C", status="provisional")
    w.add_relative(
        "match_s4281", combo, "h100e", "installed", "q8", (out["h_base"], out["h_shock"]), (out["w_base"], out["w_shock"]), grade="C", status="provisional"
    )
    added = w.fill_not_built("match_s4281", combo, years=(2027, 2028))
    assert added > 0
    p = w.write(tmp_path / "GRID.csv")
    back = read_grid(p)
    assert validate_grid(back) == []
    cm = back[(back.side == "china") & (back.axis == "months") & (back.line == "delay_installed") & (back.horizon == "q8")].iloc[0]
    assert cm.status == "ok" and cm.p50 == pytest.approx(np.median(out["china_months"])) and cm.share_over_1m == pytest.approx(np.mean(out["china_months"] > 1))
    rel = back[(back.side == "relative") & (back.axis == "months") & (back.horizon == "q8") & (back.status == "ok")].iloc[0]
    assert rel["mean"] == pytest.approx(np.mean(out["china_months"] - out["west_months"]))
    # the usd lines of section 3a are all present (not built here) for each year, never blank or zero
    usd = back[back.axis == "usd"]
    assert len(usd) == sum(len(s) for s, _, _ in USD_LINES.values()) * 2 and (usd.status == "not_built").all() and usd.p50.isna().all()
    assert set(back.status) <= {"ok", "provisional", "not_built"}
