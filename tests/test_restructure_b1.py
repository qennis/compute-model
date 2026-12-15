"""Restructure B1 (decisions D-RS-B1-01 to -07): the v2 states as West cuts, and West months / gw per state.

- The block map names blocks the states have and West keys the West block reads (an input with a lever Z, or a node row).
- The text key node:<n>:<j> (D-RS-B1-02): equal to node:<n> where the node supplies only that input (KR: battery), bit for bit;
  per-draw (west) and batch (bwest) blocks agree with it; it cuts only its own input.
- Every new row (west.v2s.*, west.P_W0_gw) is graded A-D in parameter_grades.csv and listed by core.unread_rows.
- Gate: B1_WEST_SUMMARY.csv has every state's months (delay_installed, delay_in_use_trend / _flat) and gw (installed_power baseline /
  shocked / diff, power_short) at q4-q28 in the main variant, with p05 <= p50 <= p95, finite, on 10,000 draws.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bwest, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows
from pipeline.restructure.b1_cuts import STATES, read_map

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "validation" / "results" / "restructure_b1" / "B1_WEST_SUMMARY.csv"
NEW_ROWS = [
    "west.v2s.magnet.cover_months",
    "west.v2s.faraday.cover_months",
    "west.v2s.gallium.cover_months",
    "west.v2s.germanium.cover_months",
    "west.v2s.dy_magnet.soften_full_q",
    "west.v2s.nd_magnet.soften_full_q",
    "west.v2s.faraday.soften_full_q",
    "west.P_W0_gw",
]


@pytest.fixture(scope="module")
def setup():
    cfg0 = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    cfg = dict(cfg0, phase2=cfg0["phase6"])
    table = apply_overrides(load_params([ROOT / "params"]), cfg.get("overrides"))
    names, X = sample(table, 200, 1, *sampling_args(cfg))
    return cfg, table, make_grid(cfg["horizon"]), batch.values_batch(table, names, X)


def test_map_blocks_and_keys(setup):
    cfg, table, _, _ = setup
    states_dir = ROOT / "econ" / "west_econ" / "states_v2"
    params = set(table.index)
    for r in read_map():
        for s in r["states"]:
            st = yaml.safe_load(open(states_dir / f"{s}.yaml"))
            assert r["v2_input"] in st["countries"][r["country"]], (s, r)
        if r["role"] == "direct":
            j = r["west_key"]
            assert f"west.{j}.china_share" in params and table.loc[f"west.{j}.lever", "value_central"] == "Z", r
        else:
            _, n, j = r["west_key"].split(":")
            assert n in cfg["west"]["nodes"] and f"node.{n}.{j}.share" in params, r


def test_node_key_equals_node_where_one_input(setup):
    cfg, _, grid, P = setup
    base = bwest.simulate(P, cfg, grid)
    a = bwest.simulate(P, cfg, grid, {"node:KR": 1.0, "sunset": False}, base)
    b = bwest.simulate(P, cfg, grid, {"node:KR:battery": 1.0, "sunset": False}, base)
    for k in ("C", "P_W"):
        assert np.array_equal(a[k], b[k])
    assert not np.array_equal(a["C"], base["C"])  # the KR node's cut binds in some draw (1 of seed 1's first 200)


def test_node_key_west_equals_bwest(setup):
    cfg, _, grid, P = setup
    cz = {"node:JP:dy_magnet": 0.7, "node:EU:dy_magnet": 0.5, "node:KR:battery": 0.4, "gallium": 0.9, "sunset": False, "cascade": 0.0}
    base = bwest.simulate(P, cfg, grid)
    run = bwest.simulate(P, cfg, grid, cz, base)
    moved = np.flatnonzero(np.abs(run["C"] - base["C"]).max(axis=1) > 1e-9)
    assert moved.size
    for i in list(moved[:3]) + [0]:
        p = batch.draw(P, i)
        bw = west.simulate(p, cfg, grid)
        w = west.simulate(p, cfg, grid, cz, bw)
        assert np.allclose(w["C"], run["C"][i], rtol=0, atol=1e-12)
        assert np.allclose(w["P_W"], run["P_W"][i], rtol=0, atol=1e-12)


def test_node_key_cuts_only_its_input(setup):
    cfg, _, grid, P = setup
    base = bwest.simulate(P, cfg, grid)
    run = bwest.simulate(P, cfg, grid, {"node:JP:dy_magnet": 1.0, "sunset": False}, base)
    lost = {j: float(np.max(x)) for j, x in run.get("node_loss", {}).items()} if "node_loss" in run else None
    if lost is not None:
        assert all(v == 0.0 for j, v in lost.items() if j != "dy_magnet")


def test_new_rows_graded_and_unread(setup):
    cfg, table, _, _ = setup
    g = pd.read_csv(ROOT / "evidence" / "tables" / "parameter_grades.csv", dtype=str, keep_default_na=False).set_index("param_id")
    for r in NEW_ROWS:
        assert r in table.index
        assert g.loc[r, "grade"] in ("A", "B", "C", "D"), r
    un = unread_rows(cfg, table.index)
    assert all(r in un for r in NEW_ROWS)


def test_gate_months_and_gw_per_state():
    if not SUMMARY.exists():
        pytest.skip("B1_WEST_SUMMARY.csv not written yet (python -m pipeline.restructure.b1_run)")
    s = pd.read_csv(SUMMARY)
    m = s[s.variant == "main"]
    need = [
        ("months", "delay_installed", "diff"),
        ("months", "delay_in_use_trend", "diff"),
        ("months", "delay_in_use_flat", "diff"),
        ("gw", "installed_power", "baseline"),
        ("gw", "installed_power", "shocked"),
        ("gw", "installed_power", "diff"),
        ("gw", "power_short", "shocked"),
    ]
    for st in STATES:
        for axis, line, level in need:
            for h in ("q4", "q8", "q12", "q16", "q28"):
                c = m[(m.state == st) & (m.axis == axis) & (m.line == line) & (m.level == level) & (m.horizon == h)]
                assert len(c) == 1, (st, line, level, h)
                r = c.iloc[0]
                assert np.isfinite([r.p05, r.p50, r.p95]).all() and r.p05 <= r.p50 <= r.p95 and r.n == 10000, (st, line, h)
                assert r.grade in ("A", "B", "C", "D", "E") and r.status == "provisional"  # D-RS-B1-08: lower bounds
                assert str(r.note).startswith("lower bound: unmapped inputs"), (st, line)
