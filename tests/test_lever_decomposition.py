"""The headline by lever as a pipeline step (hill-climb block LD; FIX-074)."""

import copy
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import cert
from pipeline.validation import lever_decomposition as ld

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "validation" / "results" / "lever_decomposition.csv"


def _cfg():
    return yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))


def test_arms_are_the_configs_claimed_on_a_copy():
    cfg = _cfg()
    before = copy.deepcopy(cfg)
    built = {a: ld.arm_cfg(cfg, a, 10) for a in ld.ARMS}
    assert cfg == before
    d = built["default"]
    assert d["model"]["cert_scenario"] == cfg["model"]["cert_scenario"] == {"NL": ld.ON, "JP": ld.ON, "rest": "as_NL"}
    assert d["model"]["setup_p"] == "central" and d["model"]["smic_op"] == "defect" and d["stochastic"]["draws"] == 10
    assert d["morris"]["workers"] == 1 and d["phase2"]["report"] == {"chain": [["M", "TC"]]}
    # us_only is exactly the robustness spec cert_none
    assert built["us_only"]["model"]["cert_scenario"] == cfg["variants"]["cert_none"]["cert_scenario"]
    assert "cert_none" in cfg["phase6"]["specs"]
    for a, (us, nl, jp) in ld.ARMS.items():
        c = built[a]
        M = c["phase2"]["allied"]["M"]
        assert M["US"] == (1 if us else 0)
        # the certification switch, as model/cert.py reads it, gives each ally the arm's layer; KR and SG follow NL
        assert cert.scenario_of(c, "NL") == (ld.ON if nl else ld.OFF) and cert.scenario_of(c, "JP") == (ld.ON if jp else ld.OFF)
        assert cert.scenario_of(c, "KR") == cert.scenario_of(c, "SG") == cert.scenario_of(c, "NL")
        keys = cert.apply(M, c)
        assert bool(keys["NL"]) == nl and bool(keys["JP"]) == jp and bool(keys["KR"]) == bool(keys["SG"]) == nl
        # nothing else changes: the other texts, M's other keys, the rest of the model block
        assert {k: v for k, v in M.items() if k != "US"} == {k: v for k, v in d["phase2"]["allied"]["M"].items() if k != "US"}
        assert {k: v for k, v in c["phase2"]["allied"].items() if k != "M"} == {k: v for k, v in d["phase2"]["allied"].items() if k != "M"}
        assert {k: v for k, v in c["model"].items() if k != "cert_scenario"} == {k: v for k, v in d["model"].items() if k != "cert_scenario"}
    with pytest.raises(ValueError):
        ld.arm_cfg(cfg, "no_such", 10)


def test_table_carries_the_run_and_the_contrasts():
    rng = np.random.default_rng(1)
    n = 101
    base = rng.uniform(0, 2, n)
    v = {a: base + 3.0 * nl + 2.0 * jp + 1.0 * us + 4.0 * (nl and jp) for a, (us, nl, jp) in ld.ARMS.items()}
    t = ld.table(v, "p6-x", 0.0).set_index("name")
    assert (t.run == "p6-x").all() and (t.n_draws == n).all() and (t.status == ld.LABEL).all()
    assert set(t[t.kind == "arm"].index) == set(ld.ARMS) and set(t[t.kind == "contrast"].index) == set(ld.CONTRASTS)
    c = t.contrast_median
    assert c["nl_given_us"] == pytest.approx(3.0) and c["jp_given_us"] == pytest.approx(2.0)
    assert c["nl_x_jp_given_us"] == pytest.approx(4.0) and c["nl_x_jp_alone"] == pytest.approx(4.0)
    assert c["allied_layer"] == pytest.approx(9.0) and c["us_given_allies"] == pytest.approx(1.0) and c["us_alone"] == pytest.approx(1.0)
    assert t.loc["nl_x_jp_given_us", "contrast_median_lo"] == pytest.approx(4.0)
    assert t.loc["us_only", "paired_median_change"] == pytest.approx(-9.0)


def test_the_committed_file_names_the_canonical_run_and_reproduces_it():
    t = pd.read_csv(FILE)
    arms = t[t.kind == "arm"].set_index("name")
    assert list(arms.index) == list(ld.ARMS) and set(t[t.kind == "contrast"].name) == set(ld.CONTRASTS)
    assert t.run.nunique() == 1 and re.fullmatch(r"p6-[0-9a-f]{12}", t.run.iloc[0])
    assert (t.n_draws == 300).all() and (t.default_max_abs_diff == 0).all()
    r = pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv")
    assert t.run.iloc[0] in set(r[r.role == "canonical"].run_id)
    # the default arm is the canonical headline of the same draws as block SD's file
    sd = pd.read_csv(ROOT / "validation" / "results" / "sb_decomposition.csv").set_index("whatif")
    if sd.run.iloc[0] == t.run.iloc[0]:
        assert arms.loc["default", "median"] == pytest.approx(sd.loc["default", "median"], abs=1e-4)
    assert arms.loc["us_only", "median"] < arms.loc["us_nl", "median"] < arms.loc["default", "median"]


def test_default_arm_reproduces_the_run():
    """The default arm equals the run's lead-slice draws (the step stops otherwise); needs the run's draws.parquet."""
    t = pd.read_csv(FILE)
    run = ROOT / "runs" / t.run.iloc[0] / "outputs" / "draws.parquet"
    if not run.exists():
        pytest.skip("the run's draws.parquet is not here")
    from pipeline.validation.history_weighted import headline

    d = headline(run.parents[1], 300)
    arms = t[t.kind == "arm"].set_index("name")
    assert arms.loc["default", "median"] == pytest.approx(float(np.quantile(d, 0.5)), abs=1e-4)
    assert arms.loc["default", "p_gt3"] == pytest.approx(float((d > 3).mean()), abs=1e-4)


def test_snakefile_rule_feeds_the_reports():
    s = (ROOT / "workflow" / "Snakefile").read_text()
    rule = s[s.index("rule lever_decomposition:") :]
    rule = rule[: rule.index("\nrule ")]
    assert "pipeline.validation.lever_decomposition --run {RUN} --draws 300" in rule and 'f"{RUN}/outputs/draws.parquet"' in rule
    for r in ("model_card", "decision_brief"):
        body = s[s.index(f"rule {r}:") :]
        body = body[: body.index("shell:")]
        assert "validation/results/lever_decomposition.csv" in body


def test_the_reports_read_the_file_only_for_its_run(tmp_path):
    from pipeline.reports import decision_brief as DB

    t = pd.read_csv(FILE)
    run = t.run.iloc[0]
    assert DB.lever_text("p6-000000000000") == "" and DB.lever_split("p6-000000000000") is None
    assert DB.lever_text(run, tmp_path) == ""  # no file
    k = DB.lever_split(run)
    arms, con = t[t.kind == "arm"].set_index("name"), t[t.kind == "contrast"].set_index("name")
    assert k["us_only"] == arms.loc["us_only", "median"] and k["n"] == 300
    assert k["nl_x_jp_given_us"] == tuple(con.loc["nl_x_jp_given_us", ["contrast_median", "contrast_median_lo", "contrast_median_hi"]])
    txt = DB.lever_text(run)
    assert f"{arms.loc['us_only', 'median']:.1f} months" in txt and f"{con.loc['allied_layer', 'contrast_median']:.1f} months" in txt
    assert ("The two allies' layers overlap:" in txt) == (con.loc["nl_x_jp_given_us", "contrast_median_hi"] < 0)
    # a file missing a contrast prints nothing
    t[t.name != "nl_x_jp_given_us"].to_csv(tmp_path / DB.LEVER_FILE, index=False)
    assert DB.lever_text(run, tmp_path) == ""
