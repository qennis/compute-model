"""Block SB's headline decomposition as a pipeline step (hill-climb block SD; FIX-071)."""

import copy
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.validation import sb_decomposition as sd

ROOT = Path(__file__).resolve().parents[1]


def _cfg():
    return yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))


def test_whatifs_are_config_settings_on_a_copy_and_leave_the_config_untouched():
    cfg = _cfg()
    before = copy.deepcopy(cfg)
    built = {w: sd.whatif_cfg(cfg, w, 10) for w in sd.WHATIFS}
    assert cfg == before
    assert cfg["model"]["service_mode"] == "decay"
    d, nf, npart, both = (built[w] for w in ("default", "no_fade", "no_parts_hist", "no_hist_mech"))
    assert d["model"]["service_mode"] == "decay" and nf["model"]["service_mode"] == "none" and both["model"]["service_mode"] == "none"
    assert npart["model"]["service_mode"] == "decay"
    assert d["model"]["setup_p"] == "central" and d["model"]["smic_op"] == "defect" and d["stochastic"]["draws"] == 10
    assert d["morris"]["workers"] == 1 and d["phase2"]["report"] == {"chain": [["M", "TC"]]}
    off = lambda c: {k for k, v in c["phase2"]["allied"]["M"].items() if k.startswith("off:part:") and v}
    assert off(d) == off(nf) == set()
    assert off(npart) == off(both) == {f"off:part:{n}{x}" for n in sd.HIST_PARTS for x in sd.SUFFIXES}
    # every history-exercised part SB named is a part the config carries
    names = {p["name"] for p in cfg["china"]["parts"]}
    assert set(sd.HIST_PARTS) <= names
    # the other scenarios are untouched
    assert {k: v for k, v in npart["phase2"]["allied"].items() if k != "M"} == {k: v for k, v in d["phase2"]["allied"].items() if k != "M"}
    with pytest.raises(ValueError):
        sd.whatif_cfg(cfg, "no_such", 10)


def test_table_carries_the_run_and_pairs_against_default():
    rng = np.random.default_rng(1)
    d = rng.uniform(0, 20, 101)
    t = sd.table({"default": d, "no_fade": d - 2.0}, "p6-x", 0.0).set_index("whatif")
    assert (t.run == "p6-x").all() and (t.n_draws == 101).all() and (t.status == sd.LABEL).all()
    assert t.loc["default", "shift_median"] == 0.0 and t.loc["default", "paired_median_change_lo"] == 0.0
    nf = t.loc["no_fade"]
    assert nf.shift_median == pytest.approx(-2.0) and nf.paired_median_change == pytest.approx(-2.0)
    assert nf.paired_median_change_lo == pytest.approx(-2.0) and nf.paired_median_change_hi == pytest.approx(-2.0)
    assert nf.median_mc_lo <= nf["median"] <= nf.median_mc_hi and nf.p05_mc_lo <= nf.p05 <= nf.p05_mc_hi
    assert nf.shift_p_gt3 == pytest.approx((d - 2 > 3).mean() - (d > 3).mean())


def test_the_committed_file_names_the_canonical_run():
    """The committed file is FIX-070's switch: it names a canonical run (evidence/tables/run_roles.csv) and its default is the canonical
    headline of the same draws."""
    f = ROOT / "validation" / "results" / "sb_decomposition.csv"
    t = pd.read_csv(f).set_index("whatif")
    assert list(t.index) == list(sd.WHATIFS)
    assert t.run.nunique() == 1 and re.fullmatch(r"p6-[0-9a-f]{12}", t.run.iloc[0])
    assert (t.n_draws == 300).all() and (t.default_max_abs_diff == 0).all()
    r = pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv")
    assert t.run.iloc[0] in set(r[r.role == "canonical"].run_id)
    assert t.loc["no_hist_mech", "median"] < t.loc["no_fade", "median"] < t.loc["default", "median"]


def test_snakefile_rule_feeds_the_reports():
    s = (ROOT / "workflow" / "Snakefile").read_text()
    rule = s[s.index("rule sb_decomposition:") :]
    rule = rule[: rule.index("\nrule ")]
    assert "pipeline.validation.sb_decomposition --run {RUN} --draws 300" in rule and 'f"{RUN}/outputs/draws.parquet"' in rule
    for r in ("model_card", "decision_brief"):
        body = s[s.index(f"rule {r}:") :]
        body = body[: body.index("shell:")]
        assert "validation/results/sb_decomposition.csv" in body


@pytest.mark.slow
@pytest.mark.skip(
    reason="SB's figures belong to the parameters and defaults before the re-derivation of 2026-10-27 (D-HC-41..47, D237-D251); "
    "the current decomposition is the canonical run's validation/results/sb_decomposition.csv"
)
def test_reproduces_sbs_200_draw_figures():
    """SB's headline_whatif.py, run at its own commit (420bfc7), gives on 200 draws: default 10.755, no fade 7.959, history parts off
    8.256, both off 4.711; P(> 3) 0.95 / 0.90 / 0.885 / 0.665; paired median change -2.5 / -1.7 / -5.0 (SB.md's table prints 10.74,
    8.21 and 4.70: transcription slips; its script's own output is the figures here)."""
    values, diff = sd.compute(200)
    assert diff != diff  # no run given: no reproduction check
    t = sd.table(values, "none", diff).set_index("whatif")
    for w, med, p in (("default", 10.755, 0.95), ("no_fade", 7.959, 0.90), ("no_parts_hist", 8.256, 0.885), ("no_hist_mech", 4.711, 0.665)):
        assert t.loc[w, "median"] == pytest.approx(med, abs=5e-4) and t.loc[w, "p_gt3"] == pytest.approx(p, abs=1e-9)
    for w, ch in (("no_fade", -2.5), ("no_parts_hist", -1.7), ("no_hist_mech", -5.0)):
        assert round(t.loc[w, "paired_median_change"], 1) == ch
    assert round(t.loc["no_fade", "median"], 2) == 7.96
