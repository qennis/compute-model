"""Block MS (hill-climb AR M4, AR2 M8): the Morris and Sobol screens leave out the rows the config does not read and the rows it draws at
an anchor's quantile (listed with why, screened_out), a tied row moving with its anchor in the design; the value of information and the
gap list mark unread rows with zero. The model is replaced by a stub that records the design, so the tests check the screens' plumbing."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import bseries, phase2, scenarios
from model.core import apply_overrides, load_params, make_grid, ranged, screen_columns, screened, tied_rows
from pipeline.reports import gap_list
from pipeline.validation import voi as VOI

D = "retal.TC.depth"
TIED = {D + ".metals", D + ".ree", D + ".cells"}  # .cells: its own group under model.tc_cells own (hill-climb MT; default)
S4_TIED = {"west.named_share.narrow"}  # retaliation build S4: at west.named_share's quantile under every setting
# D-PILZ-MERGE-MIRROR-01: the US large-cluster share rows at the 2026 row's quantile (read here: stock_fu_t2k, us_stock_mirror on)
MIRROR_TIED = {f"west_core.us_fu_share.T2k.{y}" for y in (2024, 2025, 2027, 2028, 2029, 2030)}
# D-RS-BF-01 item 4: under model.stock0_draw comonotone (the default) the starting-stock rows are drawn at conv.N_Z0_quarters' quantile
STOCK0_TIED = {
    "conv.fu.N_Z0_quarters.T1k",
    "conv.fu.N_Z0_quarters.T2k",
    "conv.fu.N_Z0_quarters.T10k",
    "conv.N_Z0_quarters.in_china",
    "conv.fu.N_Z0_quarters.T2k.in_china",
}


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    # D-PILZ-MERGE-ALLCOMPUTE-01: the screens' expected sets were written on the frontier-usable default (variant stock_fu_t2k now)
    cfg = dict(cfg, model=dict(cfg["model"], **cfg["variants"]["stock_fu_t2k"]))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return table, cfg, make_grid(cfg["horizon"])


def test_screened_on_the_current_config(setup):
    table, cfg, _ = setup
    r = ranged(table)
    s = screened(cfg, r)
    assert {k for k, v in s.items() if v.startswith("tied to ")} == TIED | S4_TIED | STOCK0_TIED | MIRROR_TIED and s[D + ".ree"] == "tied to " + D
    assert s["etch.M0_rel"] == "unread under model.import_rate: own"
    assert s["west.nd_magnet.china_share"] == "unread under model.nd_magnet_share: split"
    assert {"hbm_thin.wheel_blade.cover_scale", "ally.leakage.decay_q"} <= set(s) and D not in s
    fold = dict(cfg, model=dict(cfg["model"], tc_depth_draw="fold"))  # drawn apart: factors of their own
    assert not TIED & set(screened(fold, r))
    shared = dict(cfg, model=dict(cfg["model"], tc_depth="shared"))  # unread wins over tied
    assert screened(shared, r)[D + ".metals"] == "unread under model.tc_depth: shared"
    cells_shared = dict(cfg, model=dict(cfg["model"], tc_cells="shared"))  # the rule before: the cells' row is read by nothing
    # MT2 (AR8b M2): under shared the cells' row is read by nothing, and unread wins over tied (it stays tied under either setting,
    # one tie set, so the draws do not change)
    assert screened(cells_shared, r)[D + ".cells"] == "unread under model.tc_cells: shared"
    # v3 night checks (D-HC-63/64): a row tied to an unread anchor is a factor of its own (the anchor is none, so it would never move);
    # a row unread wins over its tie, so no unread twin enters a design
    C, A = "scenario.service_compliance.imposed", "scenario.service_denial.imposed"
    assert C not in s and s[A].startswith("unread under model.imposed_service_row")
    assert all(s[k].startswith("unread under model.west_derisk") for k in r if k.endswith(".derisk"))
    denial = dict(cfg, model=dict(cfg["model"], imposed_service_row="denial"))
    assert screened(denial, r)[C].startswith("unread under") and A not in screened(denial, r)
    stock = dict(cfg, model=dict(cfg["model"], west_derisk="stock"))
    s2 = screened(stock, r)
    assert "west.gallium.stock_months.derisk" not in s2 and s2["west.gallium.stock_months"].startswith("unread under model.west_derisk")
    assert s2["west.gallium.soften_full_q.derisk"].startswith("unread under")


def test_screen_columns_put_a_tied_row_at_its_anchors_quantile(setup):
    table, cfg, _ = setup
    r = ranged(table)
    X = np.array([[0.0, r[D][0]], [0.0, r[D][2]], [0.0, (r[D][0] + r[D][2]) / 2]])
    names, Xs = screen_columns(cfg, r, ["x", D], X)
    assert names[:2] == ["x", D] and set(names[2:]) == TIED and Xs.shape == (3, 2 + len(TIED))
    for k in TIED:
        lo, _, hi = r[k]
        assert np.allclose(Xs[:, names.index(k)], [lo, hi, (lo + hi) / 2])
    assert screen_columns(cfg, r, ["x"], X[:, :1])[0] == ["x"]  # anchor not a factor: the tied rows stay at central
    assert tied_rows(cfg)  # (the default ties them)


def _stub(monkeypatch, seen):
    """phase2's model evaluation replaced: records the design and returns the tied row .metals as every output."""

    def fake(table, cfg, grid, names, X, cap=200):
        seen.append((list(names), X))
        return np.column_stack([X[:, names.index(D + ".metals")]] * len(phase2.outputs(cfg)))

    monkeypatch.setattr(bseries, "enabled", lambda: True)
    monkeypatch.setattr(bseries, "scalar_points", fake)


def test_phase2_morris_drops_unread_and_tied_rows(setup, monkeypatch):
    table, cfg, grid = setup
    c6 = dict(cfg, phase2=cfg["phase6"], morris=dict(cfg["morris"], trajectories=2))
    seen = []
    _stub(monkeypatch, seen)
    mo, _ = phase2.morris(table, c6, grid)
    r, s = ranged(table), screened(c6, ranged(table))
    f = mo[mo.screened_out == ""]
    for _, g in f.groupby("output"):
        assert len(g) == len(r) - len(s)  # the factor count falls by exactly the screened rows
        assert not set(g.param) & set(s)  # no unread or tied row is a factor
    listed = mo[mo.screened_out != ""]
    assert dict(zip(listed.param, listed.screened_out)) == s and listed.mu_star.isna().all()
    names, X = seen[0]
    assert (
        not set(names[: len(r) - len(s)]) & set(s) and set(names[len(r) - len(s) :]) == TIED | S4_TIED | STOCK0_TIED | MIRROR_TIED
    )  # S4: the narrow named share; D-RS-BF-01
    # the outcome is the tied row alone: its whole effect lands on the anchor, as the model draws them
    top = f[f.output == f.output.iloc[0]].sort_values("mu_star", ascending=False)
    assert top.param.iloc[0] == D and (top.mu_star.iloc[1:] == 0).all()


def test_phase2_sobol_drops_unread_and_tied_rows(setup, monkeypatch):
    table, cfg, grid = setup
    c6 = dict(cfg, phase2=cfg["phase6"], sobol=dict(cfg["sobol"], base_samples=8))
    seen = []
    _stub(monkeypatch, seen)
    so, _ = phase2.sobol(table, c6, grid, [D, D + ".metals", "etch.M0_rel", "etch.rate_q"])
    s = screened(c6, ranged(table))
    f = so[so.screened_out == ""]
    assert D in set(f.param) and not set(f.param) & set(s)
    assert set(so[so.screened_out != ""].param) == set(s)
    names, X = seen[0]
    # MT2 (FE8-6): under the quantile design (default) the tied row is at its anchor's quantile in its own range and family
    from model.core import FAMILY_CODE, _cdf, _from_quantile, family

    r = ranged(table)
    fam = lambda k: FAMILY_CODE[family(table, c6, k, r)]
    u = _cdf(X[:, names.index(D)], *r[D], fam(D))
    assert np.allclose(X[:, names.index(D + ".metals")], _from_quantile(u, *r[D + ".metals"], fam(D + ".metals")), atol=1e-6)
    seen.clear()  # the range design (the rule before): uniform columns, the tied row linear in its anchor
    phase2.sobol(table, dict(c6, morris=dict(c6["morris"], design="range")), grid, [D, D + ".metals", "etch.M0_rel", "etch.rate_q"])
    names, X = seen[0]
    assert np.allclose(X[:, names.index(D + ".metals")], np.interp(X[:, names.index(D)], ranged(table)[D][::2], ranged(table)[D + ".metals"][::2]))


def test_scenarios_morris_drops_unread_and_tied_rows(setup, monkeypatch):
    table, cfg, grid = setup
    c = dict(cfg, morris=dict(cfg["morris"], trajectories=2), outputs=dict(cfg["outputs"], sensitivity_scenarios=["A3-sweeping"]))
    seen = []

    def fake(fn, points, context, workers=None):
        names = context[-1]
        seen.append(names)
        k = len(context[4])
        return [[p[names.index(D + ".metals")]] * k for p in points]

    monkeypatch.setattr(scenarios, "pmap", fake)
    mo, _ = scenarios.morris(table, c, grid)
    s = screened(c, ranged(table))
    f = mo[mo.screened_out == ""]
    assert not set(f.param) & set(s) and f.param.nunique() == len(ranged(table)) - len(s)
    assert set(mo[mo.screened_out != ""].param) == set(s) and TIED <= set(seen[0])


def test_run_factors_only():
    from model.run import factors_only

    df = pd.DataFrame(dict(param=["a", "b"], mu_star=[1.0, np.nan], screened_out=[np.nan, "tied to a"]))  # as read back from csv
    assert list(factors_only(df).param) == ["a"] and "screened_out" not in factors_only(df)
    assert factors_only(df.drop(columns="screened_out")).shape == (2, 2)


def test_gap_list_marks_unread_and_tied_rows(setup):
    _, cfg, _ = setup
    rows = ["etch.M0_rel", D + ".ree", D, "etch.rate_q"]
    why = gap_list.not_scored(cfg, rows)
    assert why[0].startswith("unread: model.import_rate: own") and why[1].startswith("scored with " + D) and why[2:] == ["", ""]


def test_voi_rank_scores_unread_rows_zero_with_why(tmp_path, monkeypatch):
    names = ["etch.M0_rel", "etch.rate_q", "a.b"]
    (tmp_path / "build").mkdir()
    pd.DataFrame(dict(name=names, context="main", grade="C")).to_csv(tmp_path / "build" / "parameters.csv", index=False)
    pd.DataFrame(dict(param_id=names, method="judgement", traceable="True")).to_csv(tmp_path / "build" / "derivations_evaluated.csv", index=False)
    for k in ("ROOT", "RESULTS", "OUT"):
        monkeypatch.setattr(VOI, k, tmp_path)
    score = pd.Series({"etch.M0_rel": 0.03, "etch.rate_q": 0.02, "a.b": 0.01}, name="voi_score")  # a stale estimate above zero
    why = "model.import_rate: own reads etch.rate_q (the group's own import rate) in its place"
    VOI.rank(score, pd.DataFrame(index=score.index), unread=[], tied={}, not_read={"etch.M0_rel": why})
    W = pd.read_csv(tmp_path / "worth_learning.csv", keep_default_na=False).set_index("param")
    assert W.loc["etch.M0_rel", "unread"] == why and W.loc["etch.M0_rel", "voi_score"] == 0 and W.loc["a.b", "unread"] == ""
    assert list(W.index) == ["etch.rate_q", "a.b", "etch.M0_rel"]  # kept, marked, last


def test_the_run_views_union_columns_by_name():
    """Runs made before block MS have no screened_out column; the database's views read every run's file, so they must union by
    name (a plain glob takes the first file's columns and refuses the new rows)."""
    src = (Path(__file__).resolve().parents[1] / "pipeline/evidence/build_db.py").read_text()
    for name in ("p6_morris.csv", "p6_sobol.csv"):
        line = next(x for x in src.splitlines() if name in x and "read_csv_auto" in x)
        assert "union_by_name=true" in line, name
