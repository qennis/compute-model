"""Block FX8: the latest canonical run's binding lists checked against its own ROBUSTNESS.csv.

tests/test_verdicts.py pins an old run (p6-8b51de7f305a) on purpose: it tests model.verdicts' code on fixed data, so its counts never
move. This file follows the run that holds the canonical role now (evidence/tables/run_roles.csv, pipeline.runs.roles), so a new
canonical run whose stored ROBUSTNESS_VERDICTS.csv / ROBUSTNESS_FLOORS.csv disagree with what model.verdicts computes from its own
ROBUSTNESS.csv and config.yaml (a stale table, a table written before a fix such as FIX-069) is caught. Skipped where the run's
files are absent (a checkout without runs/)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest
import yaml

from model import verdicts as V
from pipeline.runs import roles

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = roles.current("canonical")
RUN = ROOT / "runs" / RUN_ID
HAVE = all((RUN / f).exists() for f in ("ROBUSTNESS.csv", "config.yaml"))


def _s(x: pd.Series) -> list[str]:
    return x.fillna("").astype(str).tolist()


def test_the_decision_brief_names_the_canonical_run():
    brief = (ROOT / "docs" / "DECISION_BRIEF.md").read_text()
    # a canonical run is a p6 run or, since the restructure, a grid run (D-RS-DOCS-01: grid.build register-canonical)
    named = re.search(r"\(run (p6-[0-9a-f]{12}|grid-\d{8}-[0-9a-f]{8})", brief)
    assert named and named.group(1) == RUN_ID, (named and named.group(1), RUN_ID, "python -m pipeline.reports.grid_docs")


# D-RS-DOCS-01a: a grid run (grid.build register-canonical) has no ROBUSTNESS.csv; this test then checks nothing, and says so
IS_GRID = bool(re.match(r"grid-\d{8}-[0-9a-f]{8}$", RUN_ID))
SKIP_WHY = (
    f"the canonical run {RUN_ID} is a grid run: it has no ROBUSTNESS.csv or binding lists, so this p6 check checks nothing for it (D-RS-DOCS-01a)"
    if IS_GRID
    else f"runs/{RUN_ID}'s ROBUSTNESS.csv or config.yaml is not here"
)


@pytest.mark.skipif(IS_GRID or not HAVE, reason=SKIP_WHY)
def test_the_canonical_runs_binding_lists_follow_its_own_robustness_table():
    v0, f0 = V.from_run(RUN)  # the run's stored tables (floors' binding_above re-derived under FIX-069), else computed
    v, f = V.compute(pd.read_csv(RUN / "ROBUSTNESS.csv"), yaml.safe_load((RUN / "config.yaml").read_text()))
    assert list(v0.claim) == list(v.claim) and len(f0) == len(f)
    for c in ("verdict", "reading", "binding_specs", "n_binding", "verdict_live", "reading_live"):
        assert _s(v0[c]) == _s(v[c]), c
    key = ["measure", "allied", "retaliation", "q_since_cut"]
    assert (f0[key].astype(str).to_numpy() == f[key].astype(str).to_numpy()).all()
    assert _s(f0.binding_above) == _s(f.binding_above)
    # the plan's verdicts in the stored table are the ones ROBUSTNESS.csv carries
    old = pd.read_csv(RUN / "ROBUSTNESS.csv", usecols=["claim", "verdict"]).drop_duplicates("claim").set_index("claim").verdict
    assert (old.loc[v.claim].to_numpy() == v0.verdict.to_numpy()).all()
    # a listed binding spec is one whose share sits below the robust line in that claim's table
    rs = yaml.safe_load((RUN / "config.yaml").read_text())["robustness"]["robust_share"]
    for spec_list in _s(v0.binding_specs):
        for item in filter(None, spec_list.split("; ")):
            share = float(re.search(r"\(([0-9.]+)\)$", item).group(1))
            assert share <= rs + 0.005, item
