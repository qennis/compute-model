"""D-RS-AL-01, -01a, -01b: which West-core rows a West cell reads, as the labels and the GRID lists say.

Under model.west_core_power anchored (the default) k = (1 + west.chip_margin) x GW0 / rated need, so GW0 (west_core.gw0.us) and kW
per chip (west_core.kw_per_*) cancel, exact to rounding, from compute, months and binding; GW0 sets only the reported GW lines.
Extension (-01b): b300e_per_wafer.* (wafers diagnostic) and us_flow_ratio.* (US region) reach no West cell; the stock's rows
(sales_scale, install_lag_q, cn_sales.*) reach the GW lines only under margin. Here:
- a small pin probe on the West core itself (8 draws, West region; each row pinned at its low and its high) gives each row's swing
  per line, under anchored, margin and evidence;
- on a synthetic grid of those lines, grid.cts_dep.annotate's lists are checked BOTH ways: a listed row moves its line (no
  over-listing) and a row that moves a line is listed on it (no under-listing). The lines the probe does not measure are named in
  STRUCTURAL with why, and their lists are pinned to a probed line's, not passed by default;
- the rule before (no power mode) over-lists, and one mode's lists scored on another mode's probe under-list: both directions bite;
- model.core.unread_rows / screened label the rows: unread, or "not read by compute or months" for gw0.us under anchored."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from grid import cts_dep
from model import batch, core, west_core
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]
GW0, KW, MARGIN = "west_core.gw0.us", "west_core.kw_per_b300e", "west.chip_margin"
WAFER = ("west_core.b300e_per_wafer.n3", "west_core.b300e_per_wafer.n4")
FLOW = ("west_core.us_flow_ratio.2027", "west_core.us_flow_ratio.2028")
# (cn_sales.2024 / .2025 are left out: they also miss added_q, whose quarters start in 2027 - a horizon rule, not a power-mode one;
# reported as D-RS-AL-01b's open items)
STOCK = ("west_core.sales_scale", "west_core.install_lag_q", "west_core.cn_sales.2026")
LISTED = (GW0, KW) + WAFER + FLOW + STOCK  # the rows a cell may list here (CTS-tagged in the GRID, or under the same rule)
MODES = ("anchored", "margin", "evidence")
# probed grid line -> (axis, the core's West-region output read for it)
LINES = {
    "installed_power": ("gw", "gw"),
    "powered": ("h100e", "powered"),
    "power_capacity": ("h100e", "power_capacity"),
    "binding_power_share": ("h100e", "need_over_gw"),  # power binds where need_gw > gw: the ratio, so a swing need not flip a draw
    "installed": ("h100e", "installed"),
    "added_q": ("h100e", "added_q"),
    "supply_capacity": ("h100e", "installed"),
}  # the grid's supply_capacity is the installed stock (grid.build, D-RS-C2-09)
# lines the probe does not measure, with why, and the probed line whose list each must equal
STRUCTURAL = {("gw", "power_short"): ("zero in a baseline (the GW a shock removes from installed_power's path): read as that line", "installed_power")}
REL = 1e-9  # a swing below this, relative to the line's level, is rounding (the cancellation is exact to <= 3e-14)


@pytest.fixture(scope="module")
def setup():
    toy = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    toy["params_dir"] = str(ROOT / toy["params_dir"])
    assert west_core.on(toy) and toy["model"]["west_core_power"] == "anchored"
    assert toy["model"]["west_core_scope"] == "west" and toy["model"]["west_core_paths"] == "min"
    table = apply_overrides(load_params(toy["params_dir"]), toy.get("overrides"))
    names, X = sample(table, 8, 11, *sampling_args(toy))
    return toy, table, make_grid(toy["horizon"]), batch.values_batch(table, names, X)


def _mode(cfg, mode):
    return dict(cfg, model=dict(cfg["model"], west_core_power=mode))


def _pins(table, p):
    r = core.ranged(table)
    if p in r:
        return r[p][0], r[p][2]
    c = float(table.value_central[p])  # a row without a range (b300e_per_wafer.*): +-20% of its central
    return 0.8 * c, 1.2 * c


@pytest.fixture(scope="module")
def probes(setup):
    """{mode: (param, side, axis, line, swing)}: max over draws and quarters of |high pin - low pin| / the line's scale, West region."""
    cfg0, table, grid, P = setup
    out = {}
    for mode in MODES:
        cfg = _mode(cfg0, mode)
        rows = []
        for p in LISTED + (MARGIN,):
            runs = [west_core.levels(dict(P, **{p: np.full(batch.size(P), v)}), cfg, grid)["west"] for v in _pins(table, p)]
            for o in runs:
                o["need_over_gw"] = o["need_gw"] / o["gw"]
            for line, (axis, key) in LINES.items():
                lo, hi = (np.asarray(o[key], float) for o in runs)
                rows.append(dict(param=p, side="west", axis=axis, line=line, swing=float(np.max(np.abs(hi - lo)) / max(float(np.max(np.abs(lo))), 1.0))))
        out[mode] = pd.DataFrame(rows)
    return out


def _grid(combo="c"):
    cells = [(axis, line) for line, (axis, _) in LINES.items()] + list(STRUCTURAL)
    return pd.DataFrame(
        [dict(entry="e", combo=combo, side="west", axis=a, line=ln, level="baseline", horizon="q8", status="ok") for a, ln in dict.fromkeys(cells)]
    )


def _annotate(mode, df=None):
    return cts_dep.annotate(_grid() if df is None else df, {p: ("west", "test") for p in LISTED}, {p: "cts_only" for p in LISTED}, power_mode=mode)


def check(out: pd.DataFrame, pr: pd.DataFrame) -> tuple[list, list]:
    """(over, under): listed rows with no swing on their cell's line; rows that swing on a probed line and are not listed on it."""
    moves = {(r.param, r.axis, r.line) for r in pr.itertuples() if r.swing > REL and r.param in LISTED}
    probed = {(r.axis, r.line) for r in pr.itertuples()}
    over, under = [], []
    for r in out.itertuples():
        listed = set(filter(None, r.cts_dependent_params.split(";")))
        if (r.axis, r.line) not in probed:
            assert (r.axis, r.line) in STRUCTURAL, f"an unprobed line must be named structural: {(r.axis, r.line)}"
            continue
        over += [((r.axis, r.line), p) for p in sorted(listed) if (p, r.axis, r.line) not in moves]
        under += [((r.axis, r.line), p) for p in LISTED if (p, r.axis, r.line) in moves and p not in listed]
    return over, under


@pytest.mark.parametrize("mode", MODES)
def test_lists_match_the_probe_both_ways(probes, mode):
    out = _annotate(mode)
    assert check(out, probes[mode]) == ([], [])
    by = {(r.axis, r.line): set(filter(None, r.cts_dependent_params.split(";"))) for r in out.itertuples()}
    for cell, (why, like) in STRUCTURAL.items():  # a structural line is pinned to the probed line it reads as
        assert why and by[cell] == by[(LINES[like][0], like)], cell
    pr = probes[mode]
    assert (pr[(pr.param == MARGIN) & (pr.line == "powered")].swing > REL).all() == (mode != "evidence")  # the live scale


def test_the_rule_before_over_lists_and_another_modes_lists_under_list(probes):
    """Both directions bite: no mode (the lists before D-RS-AL-01) lists rows that never move their line; anchored's lists scored
    on the evidence probe miss gw0.us and kW where they move compute, and on the margin probe miss the stock rows on the GW lines."""
    over, under = check(_annotate(None), probes["anchored"])
    assert under == [] and {p for _, p in over} == set(LISTED)
    assert (("h100e", "powered"), GW0) in over and (("gw", "installed_power"), "west_core.sales_scale") in over
    over, under = check(_annotate("anchored"), probes["evidence"])
    assert {(("h100e", "powered"), GW0), (("h100e", "powered"), KW)} <= set(under)
    assert (("gw", "installed_power"), GW0) not in over
    _, under = check(_annotate("anchored"), probes["margin"])
    assert (("gw", "installed_power"), "west_core.install_lag_q") in under and (("gw", "installed_power"), KW) in under


def test_expected_lists_and_per_combo_modes():
    gwc = {("gw", "installed_power"), ("gw", "power_short")}
    supply = {("h100e", "installed"), ("h100e", "added_q"), ("h100e", "supply_capacity")}
    for mode in MODES:
        by = {(r.axis, r.line): set(filter(None, r.cts_dependent_params.split(";"))) for r in _annotate(mode).itertuples()}
        has = lambda p: {k for k, v in by.items() if p in v}  # noqa: E731
        assert all(not has(p) for p in WAFER + FLOW)
        assert has(GW0) == {"anchored": gwc, "margin": set(), "evidence": set(by) - supply}[mode]
        assert has(KW) == {"anchored": set(), "margin": gwc, "evidence": set(by) - supply - gwc}[mode]
        assert all(has(p) == (set(by) if mode == "margin" else set(by) - gwc) for p in STOCK)
    two = pd.concat([_grid("c"), _grid("d")], ignore_index=True)
    both = _annotate({"c": "anchored", "d": None}, two)
    assert both[both.combo == "c"].cts_dependent_params.tolist() == _annotate("anchored").cts_dependent_params.tolist()
    assert both[both.combo == "d"].cts_dependent_params.tolist() == _annotate(None).cts_dependent_params.tolist()


def test_unread_rows_labels(setup):
    cfg, table, _, _ = setup
    names = list(table.index)
    for mode, unread, partly in (
        ("anchored", {KW} | set(WAFER) | set(FLOW), {GW0}),
        ("margin", {GW0} | set(WAFER) | set(FLOW), {KW}),
        ("evidence", set(WAFER) | set(FLOW), set()),
    ):
        un = core.unread_rows(_mode(cfg, mode), names)
        lab = {k: core.unread_label(v) for k, v in un.items()}
        assert {k for k in (GW0, KW) + WAFER + FLOW if lab.get(k) == "unread"} == unread, mode
        assert {k for k in (GW0, KW) if lab.get(k) == core.PARTLY_READ} == partly, mode
        assert not set(STOCK) & set(un) and MARGIN not in un
    us = dict(cfg, model=dict(cfg["model"], west_core_scope="us"))
    assert not set(FLOW) & set(core.unread_rows(us, names))
    scr = core.screened(cfg, core.ranged(table))
    assert scr[GW0] == "not read by compute or months under model.west_core_power: anchored"
    assert scr[KW] == "unread under model.west_core_power: anchored"
    assert scr[FLOW[0]] == "unread under model.west_core_scope: west"
