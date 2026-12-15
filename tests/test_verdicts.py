"""Block RV (DECISIONS.md D-HC-11): the richer robustness verdicts (model.verdicts) and the specs' classes
(pipeline.validation.spec_classes), on a small made-up table and on the canonical run's ROBUSTNESS.csv, without running the model."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import verdicts as V
from pipeline.validation import spec_classes as SC

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "p6-8b51de7f305a"  # the canonical run when block RV was written (read only)


# --- the specs' classes ---------------------------------------------------------------------------------------------------


def test_every_spec_is_classified_and_the_table_is_current():
    plan = yaml.safe_load((ROOT / "analysis_plan" / "analysis_plan.yaml").read_text())
    t = SC.load()
    specs = plan["robustness_rule"]["specs"]
    assert list(t.spec) == specs + [s for s in (*SC.RETIRED, *SC.NO_OP) if s not in specs]  # then the retired specs earlier runs carry
    assert set(t["class"]) <= set(SC.CLASSES)
    assert t.equals(SC.classify().astype(str)), "python -m pipeline.validation.spec_classes --write"
    assert (t.loc[t["class"] != "live", "deviation"] != "").sum() >= (t["class"] == "superseded on evidence").sum()


def test_classes_follow_the_record():
    t = SC.load().set_index("spec")["class"]
    for s in ("default", "cert_none", "cert_CA", "mechanisms_all", "idle_tools", "power_stock", "west_no_perf_growth", "p_low", "smic_op_litho"):
        assert t[s] == "live", s  # live alternatives and scenarios: no record replaced them
    for s in ("nl_joint_sensitivity", "stock_in_china", "stock_idc_high", "hbm_backend_uncut"):
        assert t[s] == "live", s  # beside an unchanged default (rule 2)
    for s in ("draws_uniform", "eta_stock", "west_soften_line", "spec_v1"):
        assert t[s] == "superseded on judgement", s  # a decision of method, a debate, a phase's own choice
    for s in ("idle_one_pool", "import_qual_all", "cert_legacy", "service_reach_broad", "cert_CA_mirror", "growth_per_tool", "kr_sg_mirror_only"):
        assert t[s] == "superseded on evidence", s  # a handoff, a FIX entry, a D-HC decision


def test_the_clause_rules():
    devs = [
        dict(
            id="D1",
            change="The rules the X handoff replaced stay in the set: a_old, b_alt (b's note). Also c_new (Q9's old rule).",
            flag_or_variant="a_old, b_alt, c_new",
            phase="handoff",
            reason="",
            decided_by="",
        ),
        dict(
            id="D2",
            change="A variant (not a default): b_alt adds a thing.",
            flag_or_variant="`b: x` (default); variant `b_alt`",
            phase="",
            reason="",
            decided_by="",
        ),
        dict(id="D3", change="d_dbt joins.", flag_or_variant="d_dbt (old rule)", phase="", reason="", decided_by="", results_seen_first="debate"),
    ]
    plan = {"robustness_rule": {"specs": ["default", "a_old", "b_alt", "c_new", "d_dbt", "e_live"]}}
    t = SC.classify(plan, devs, ["variants:", "  e_live: {e: 1}   # an alternative"]).set_index("spec")["class"]
    assert t.to_dict() == {
        "default": "live",
        "a_old": "superseded on evidence",
        "b_alt": "live",
        "c_new": "superseded on evidence",
        "d_dbt": "superseded on judgement",
        "e_live": "live",
    }


# --- the verdicts on a made-up table ---------------------------------------------------------------------------------------


def _table(rows: dict[str, dict[str, float]]) -> pd.DataFrame:
    """claim -> {spec: share}, each share the same under both bottleneck rules but 'ces' 0.01 lower."""
    out = []
    for claim, by in rows.items():
        for spec, x in by.items():
            out += [
                dict(claim=claim, condition="all draws", bottleneck_mode="min", spec=spec, share=x),
                dict(claim=claim, condition="all draws", bottleneck_mode="ces", spec=spec, share=max(0.0, x - 0.01)),
            ]
    return pd.DataFrame(out)


SPECS = ["default", "p_low", "old_ev", "cert_none", "cert_CA"]
SCEN = {"default": "C-B-fast", "p_low": "C-B-fast", "old_ev": "C-B-fast", "cert_none": "C-none", "cert_CA": "C-A"}
CLASSES = pd.DataFrame(dict(spec=SPECS, **{"class": ["live", "live", "superseded on evidence", "live", "live"]}))


def _claims():
    m = "relative delay (installed) > {} months at 16q, M, TC"
    return {
        m.format(1): dict(default=0.99, p_low=0.97, old_ev=0.60, cert_none=0.40, cert_CA=0.99),
        m.format(3): dict(default=0.95, p_low=0.93, old_ev=0.30, cert_none=0.20, cert_CA=0.95),
        m.format(6): dict(default=0.50, p_low=0.40, old_ev=0.10, cert_none=0.05, cert_CA=0.92),
        m.format(12): dict(default=0.11, p_low=0.10, old_ev=0.02, cert_none=0.0, cert_CA=0.30),
        m.format(18): dict(default=0.06, p_low=0.05, old_ev=0.0, cert_none=0.0, cert_CA=0.11),
        "a robust claim": dict(default=1.0, p_low=0.95, old_ev=0.92, cert_none=0.91, cert_CA=0.99),
    }


def test_full_set_verdict_is_the_plans_rule():
    sh = _table(_claims())
    v = V.verdicts(sh, 0.9, 0.7, SCEN, CLASSES).set_index("claim")
    w = sh.pivot_table(index="claim", columns=["bottleneck_mode", "spec"], values="share")
    lo, hi = w.min(axis=1), w.max(axis=1)
    plan = np.where(lo >= 0.9, "robust", np.where((lo < 0.7) | ((lo < 0.5) & (hi > 0.5)), "fragile", "in between"))
    assert (v.loc[w.index, "verdict"].to_numpy() == plan).all()
    assert list(v.columns[:5]) == ["verdict", "robust_false", "reading", "min_share", "max_share"]  # the full set first


def test_robust_false_counts_the_bound():
    v = V.verdicts(_table(_claims()), 0.9, 0.7, SCEN, CLASSES).set_index("claim")
    m = "relative delay (installed) > {} months at 16q, M, TC"
    assert not v.at[m.format(12), "robust_false"]  # 0.30 under cert_CA
    assert not v.at[m.format(18), "robust_false"]  # 0.11 > 0.1
    sh = _table({"x": dict(default=0.10, p_low=0.0)})  # 0.1 exactly is "at most 10%"
    assert V.verdicts(sh, 0.9, 0.7).set_index("claim").at["x", "robust_false"]
    assert V.verdicts(sh, 0.9, 0.7).set_index("claim").at["x", "verdict"] == "fragile"  # the plan's verdict is unchanged
    assert V.verdicts(sh, 0.9, 0.7).set_index("claim").at["x", "reading"] == "robust false"


def test_conditions_binding_and_live_set():
    v = V.verdicts(_table(_claims()), 0.9, 0.7, SCEN, CLASSES).set_index("claim")
    c1 = "relative delay (installed) > 1 months at 16q, M, TC"
    assert v.at[c1, "verdict"] == "fragile"
    assert v.at[c1, "reading_C-B-fast"] == "fragile"  # old_ev at the default scenario
    assert v.at[c1, "reading_C-A"] == "robust"
    assert v.at[c1, "reading_C-none"] == "fragile"
    assert v.at[c1, "binding_specs"] == "cert_none (0.39); old_ev (0.59)"  # lowest first, each spec's lowest bottleneck rule
    assert not v.at[c1, "fragile_at_default"]
    assert v.at[c1, "verdict_live"] == "fragile"  # cert_none is live
    assert v.at["a robust claim", "verdict"] == "robust" and v.at["a robust claim", "binding_specs"] == ""
    with pytest.raises(ValueError):
        V.verdicts(_table(_claims()), 0.9, 0.7, SCEN, CLASSES[CLASSES.spec != "cert_CA"])


def test_floors():
    sh = _table(_claims())
    v = V.verdicts(sh, 0.9, 0.7, SCEN, CLASSES)
    f = V.floors(v, sh, [["M", "TC"]]).iloc[0]
    assert f.headline and np.isnan(f.floor_full) and np.isnan(f.ceiling_full)
    assert f["floor_C-A"] == 6 and np.isnan(f["ceiling_C-A"])  # 18 months: 0.11 under C-A, not robust false
    assert f["ceiling_C-none"] == 6 and np.isnan(f["floor_C-none"])  # 0.05 at 6 months under cert_none
    assert f["floor_C-B-fast"] != f["floor_C-B-fast"]  # no floor: old_ev
    assert f.next_threshold == 1 and f.binding_above.startswith("cert_none (0.39)")


def test_scenario_of_reads_the_config():
    cfg = {
        "model": {"cert_scenario": {"NL": "C-B-fast", "JP": "C-B-fast"}},
        "variants": {"cert_none": {"cert_scenario": {"NL": "C-none"}}, "cert_legacy": {"cert_scenario": "legacy"}, "p_low": {"setup_p": "low"}},
    }
    assert V.scenario_of(cfg, ["default", "p_low", "cert_none", "cert_legacy"]) == {
        "default": "C-B-fast",
        "p_low": "C-B-fast",
        "cert_none": "C-none",
        "cert_legacy": None,
    }


# --- the canonical run's table -----------------------------------------------------------------------------------------------


@pytest.mark.skipif(not (RUN / "ROBUSTNESS.csv").exists(), reason="the canonical run's ROBUSTNESS.csv is not here")
def test_on_the_canonical_run():
    sh = pd.read_csv(RUN / "ROBUSTNESS.csv")
    v, f = V.compute(sh, yaml.safe_load((RUN / "config.yaml").read_text()))
    old = sh.drop_duplicates("claim").set_index("claim").verdict
    assert (old.loc[v.claim].to_numpy() == v.verdict.to_numpy()).all()  # the plan's verdicts unchanged
    assert v.verdict.value_counts().to_dict() == {"fragile": 2020, "robust": 28, "in between": 24}
    assert int(v.robust_false.sum()) == 245  # debate 1's count: 273 robust statements
    assert v.verdict_live.value_counts().to_dict() == v.verdict.value_counts().to_dict()  # debate 1: the superseded specs move none
    head = v.set_index("claim").loc["relative delay (installed) > 1 months at 16q, M, TC"]
    assert head.binding_specs.startswith("mechanisms_all (0.40); cert_none (0.41); idle_tools (0.49)")
    assert {"reading_C-B-fast", "reading_C-A", "reading_C-B-slow", "reading_C-B-partial", "reading_C-none"} <= set(v.columns)
    assert f.headline.sum() == 4 * 7  # the four headline pairs, every claim quarter


@pytest.mark.skipif(not (RUN / "ROBUSTNESS.csv").exists(), reason="the canonical run's ROBUSTNESS.csv is not here")
def test_the_report_lines():
    from pipeline.reports import verdicts_md

    out = verdicts_md.lines(*verdicts_md.tables(RUN.name))
    assert "245 of the 2,072 claims are **robustly false**" in out[0] and "273 robust statements" in out[0]
    assert out[1].startswith("- Within each certification scenario") and "C-B-fast (default" in out[1]
    assert out[2].startswith("- Live set, all scenarios (information, not the gate)")  # AR8a M1
    assert any(x.startswith("| hold, none | 16 | none |") and "mechanisms_all (0.40)" in x for x in out)
