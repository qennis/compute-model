"""Block FX3 (D-HC-26; docs/hillclimb/readings/AR2.md): the second review's reporting fixes.

V1: the unread-rows marking knows every hill-climb setting that leaves a row unread (model.consumable_cover, model.leak_runoff).
V2: rows drawn at an anchor's quantile are scored once, under the anchor (deviation D228).
Mechanism tests on small tables."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from pipeline.reports import decision_brief as DB
from pipeline.reports.unread import tied_to, tied_why, unread_rows
from pipeline.validation import voi as VOI

ROOT = Path(__file__).resolve().parents[1]
W = "hbm_thin.wheel_blade."
COVER = {"stock.cover_months", W + "cover_scale", W + "cover_months", "etch.esc.cover_scale"}
LEAK = {"ally.leakage.decay_q", "ally.leakage.window_q"}


def _cfg(**m):
    return dict(model=m)


def test_consumable_cover_own_leaves_the_scale_unread_for_a_part_with_its_own_row():
    u = unread_rows(_cfg(consumable_cover="own"), COVER)
    assert set(u) == {W + "cover_scale"}  # the part with a cover_months row; esc and the common cover stay read
    assert "own reads " + W + "cover_months" in u[W + "cover_scale"]


def test_consumable_cover_scaled_leaves_the_own_row_unread():
    for cfg in (_cfg(consumable_cover="scaled"), _cfg()):  # a config without the setting is scaled (core.cover_months)
        u = unread_rows(cfg, COVER)
        assert set(u) == {W + "cover_months"}


def test_leak_runoff_rules():
    assert set(unread_rows(_cfg(leak_runoff="step"), LEAK)) == {"ally.leakage.decay_q"}
    assert set(unread_rows(_cfg(leak_runoff="exponential"), LEAK)) == {"ally.leakage.window_q"}
    assert set(unread_rows(_cfg(), LEAK)) == {"ally.leakage.window_q"}  # missing: exponential (china.simulate's default)


def test_every_hill_climb_setting_on_the_current_config():
    """The current defaults: CS's own cover leaves wheel_blade.cover_scale unread (AR2 V1) and RS's step run-off leaves decay_q
    unread; growth_basis and tc_depth_draw read the same rows under either setting."""
    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    params = set(pd.concat([pd.read_csv(p, usecols=["param"]) for p in sorted((ROOT / "params").glob("*.csv"))]).param)
    u = unread_rows(cfg, params)
    assert {W + "cover_scale", "ally.leakage.decay_q", "west.nd_magnet.supply_ratio0"} <= set(u)
    assert W + "cover_months" not in u and "ally.leakage.window_q" not in u and "stock.cover_months" not in u
    for key, alt in (("growth_basis", "per_tool"), ("tc_depth_draw", "fold")):
        assert unread_rows(dict(cfg, model=dict(cfg["model"], **{key: alt})), params) == u


# ---- V2: tied rows scored once, under their anchor (D228) -------------------------------------------------------------------------

D = "retal.TC.depth"
GROUPS = {"shared": D, "groups": {D + ".metals": ["gallium"], D + ".ree": ["nd_magnet"]}}


def test_tied_to_follows_tc_depth_draw():
    params = {D, D + ".metals", D + ".ree", "x"}
    assert tied_to(dict(model=dict(tc_depth_draw="comonotonic"), tc_depth_groups=GROUPS), params) == {D + ".metals": D, D + ".ree": D}
    assert tied_to(dict(model=dict(tc_depth_draw="fold"), tc_depth_groups=GROUPS), params) == {}
    assert tied_to(dict(model={}, tc_depth_groups=GROUPS), params) == {}  # missing: fold
    assert tied_to(dict(model=dict(tc_depth_draw="comonotonic"), tc_depth_groups=GROUPS), {D + ".metals"}) == {}  # anchor not drawn
    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    assert tied_to(cfg, params) == {D + ".metals": D, D + ".ree": D}


def test_the_brief_marks_tied_rows():
    cfg = dict(model=dict(tc_depth="split", tc_depth_draw="comonotonic"), tc_depth_groups=GROUPS)
    worth = pd.DataFrame(dict(param=[D, D + ".metals"], voi_score=[0.02, 0.0], moves_decisions=[True, True]))
    out = DB.not_read_rows(cfg, cfg, {D, D + ".metals", D + ".ree"}, {D, D + ".metals", D + ".ree"}, worth)
    assert set(out) == {D + ".metals", D + ".ree"} and out[D + ".ree"].startswith("scored with " + D)
    worth["tied_to"] = ["", "y"]  # the ranking's own mark is read too (a run whose config the current one does not share)
    out = DB.not_read_rows(cfg, None, set(), set(), worth)
    assert out == {D + ".metals": tied_why("y")}


def test_rank_scores_tied_rows_zero_and_names_the_anchor(tmp_path, monkeypatch):
    names = [D, D + ".metals", "a.b"]
    (tmp_path / "build").mkdir()
    pd.DataFrame(dict(name=names, context="main", grade=["A", "A", "C"])).to_csv(tmp_path / "build" / "parameters.csv", index=False)
    pd.DataFrame(dict(param_id=names, method="judgement", traceable="True")).to_csv(tmp_path / "build" / "derivations_evaluated.csv", index=False)
    pd.DataFrame(dict(param=names, variance_share=[0.1, 0.0, 0.05])).to_csv(tmp_path / "variance_share.csv", index=False)
    for k in ("ROOT", "RESULTS", "OUT"):
        monkeypatch.setattr(VOI, k, tmp_path)
    score = pd.Series({D: 0.02, D + ".metals": 0.0, "a.b": 0.01}, name="voi_score")
    VOI.rank(score, pd.DataFrame(index=score.index), unread=[], tied={D + ".metals": D})
    W = pd.read_csv(tmp_path / "worth_learning.csv", keep_default_na=False).set_index("param")
    assert W.loc[D + ".metals", "tied_to"] == D and W.loc[D, "tied_to"] == "" and W.loc[D + ".metals", "voi_score"] == 0
    assert list(W.index) == [D, "a.b", D + ".metals"]
