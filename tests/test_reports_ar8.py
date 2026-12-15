"""AR8a (docs/hillclimb/readings/AR8a.md): the brief's and the card's generator fixes, block RP2 (2026-10-27).

H1 the stamp's parameter hash is the run's own; H2 no question goes to the retired elicitation (D-HC-41); H4 full priority under
uniform draws; H5 the promotion route read from calibration_promotion.csv; H6 what drives the band's width; M2 the fade-and-parts
wording; M6 the SMIC backtest led by its informative statistic.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import history_idle as HI
from pipeline.reports import stamp

ROOT = Path(__file__).resolve().parents[1]


def _canonical() -> str | None:
    try:
        return DB.canonical_run()
    except (OSError, IndexError, KeyError):
        return None


def test_provenance_prints_the_runs_own_parameter_hash():
    run = _canonical()
    if run is None or not (ROOT / "runs" / run / "params_used.csv").exists():
        pytest.skip("the canonical run's folder is not here")
    runs = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    rec = runs.loc[runs.run_id == run, "param_table_version"]
    p = stamp.provenance(run)
    assert f"parameters {stamp.run_param_version(run)}" in p
    if len(rec) and rec.iloc[-1]:
        assert f"parameters {rec.iloc[-1]}" in p
    assert "parameter table build" in stamp.provenance(None)


def test_settle_text_drops_the_elicitation():
    for p in ("etch.sic_ring.dom_share_end", "etch.headroom", "hbm_thin.wheel_blade.cover_months"):
        t = DB.settle_text(p)
        if t is not None:
            assert "elicitation" not in t.lower() and not re.search(r"\bT\d\d\b", t)


def test_promotion_text_says_the_route_is_weak_when_nothing_is_informative(tmp_path):
    pd.DataFrame(
        [
            dict(item="F1", spearman_with_factor=-0.05, informative=False),
            dict(item="F2", spearman_with_factor=0.04, informative=False),
            dict(item="verdict", spearman_with_factor=None, informative=None),
        ]
    ).to_csv(tmp_path / "calibration_promotion.csv", index=False)
    t = DB.promotion_text(tmp_path)
    assert "that route is weak" in t and "(F1, F2)" in t and "-0.05 to +0.04" in t and "Only a new logic or HBM episode" in t
    pd.DataFrame([dict(item="F1", spearman_with_factor=0.3, informative=True)]).to_csv(tmp_path / "calibration_promotion.csv", index=False)
    assert "can promote it" in DB.promotion_text(tmp_path)


def test_width_parts_reads_the_variance_files(tmp_path):
    pd.DataFrame(
        [
            dict(output=DB.WIDTH_OUTPUT, group="etch tools and parts", share_additive=0.2),
            dict(output=DB.WIDTH_OUTPUT, group="HBM block", share_additive=0.1),
            dict(output="other", group="x", share_additive=0.9),
        ]
    ).to_csv(tmp_path / "variance_share_groups.csv", index=False)
    pd.DataFrame(
        [
            dict(param="a", variance_share=0.16, above_noise=True, grade="C", unread="", tied_to=""),
            dict(param="b", variance_share=0.5, above_noise=True, grade="C", unread="True", tied_to=""),
            dict(param="c", variance_share=0.1, above_noise=False, grade="A", unread="", tied_to=""),
        ]
    ).to_csv(tmp_path / "variance_share.csv", index=False)
    w = DB.width_parts(tmp_path)
    assert [g for g, _ in w["groups"]] == ["etch tools and parts", "HBM block"]
    assert [p for p, _, _ in w["rows"]] == ["a"]
    t = DB.width_text(None, tmp_path)
    assert "etch tools and parts rows (20%)" in t and "`a` 16% (grade C)" in t


def test_width_parts_reads_the_joint_fit(tmp_path):
    """2026-11-03: the groups from the joint fit where the file has it, its total its own explained variance (not the groups' sum)."""
    pd.DataFrame(
        [
            dict(output=DB.WIDTH_OUTPUT, group="the cut's leakage, start and scope", share_additive=0.17, share_joint=0.16),
            dict(output=DB.WIDTH_OUTPUT, group="etch tools and parts", share_additive=0.2, share_joint=0.1),
            dict(output=DB.WIDTH_OUTPUT, group="all inputs (joint linear fit)", share_joint=0.67),
            dict(output=DB.WIDTH_OUTPUT, group="not attributed by the joint fit", share_joint=0.33),
        ]
    ).to_csv(tmp_path / "variance_share_groups.csv", index=False)
    pd.DataFrame([dict(param="a", variance_share=0.16, above_noise=True, grade="C", unread="", tied_to="")]).to_csv(
        tmp_path / "variance_share.csv", index=False
    )
    w = DB.width_parts(tmp_path)
    assert w["joint"] and w["total"] == 0.67
    assert [g for g, _ in w["groups"]] == ["the cut's leakage, start and scope", "etch tools and parts"]
    t = DB.width_text(None, tmp_path)
    assert "explains 67% out of sample" in t and "The other 33%" in t and "attributed to no group" not in t


def test_smic_line_leads_with_the_95th_percentile():
    smic = pd.DataFrame([dict(variant="default", growth_p50=2.01, growth_p95=2.74, at_central_2_7_or_more=0.06, within_record_1_3_5=0.98)])
    t = HI.smic_line(smic, "smic-x")
    assert t.index("95th percentile is 2.74x") < t.index("98% of draws inside it say little")


def test_the_brief_sends_nothing_to_the_elicitation_and_reads_uniform_draws():
    run = _canonical()
    if run is None or not (ROOT / "runs" / run / "headline_grid6.csv").exists():
        pytest.skip("the canonical run's folder is not here")
    text = "\n".join(DB.build(DB.load(run)))
    for bad in (
        "expert elicitation, question",
        "the elicitation decides",
        "elicitation's target question",
        "elicitation's questions",
        "not an elicitation target",
        "the mechanism both of the model's historical checks read as too strong",
        "under the live specification",
    ):
        assert bad not in text, bad
    assert "upper reference, not a central case" in text.split("## 1.")[0]
    assert "**What drives the width of the band.**" in text or not (HI.RESULTS / "variance_share_groups.csv").exists()
    u = DB.uniform_pair(ROOT / "runs" / run, DB.mode_of(DB.load(run).cfg))
    if u and any(v["spec"] >= 1 for v in u.values()):
        assert "but not with every range drawn uniform (`draws_uniform`)" in text
