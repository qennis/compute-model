"""v3 model change 2 (D-HC-62; docs/writeup/v3/allies/ALLIES.md sec. 3b): the four phase-2 route rows under the range rule. The
evidence does not separate the routes on tools and parts, so scenario.eff.aligned and scenario.eff.imposed are held (equal, each with
its own sourced note); scenario.service_denial.aligned's central moves 0.5 -> 0.25 as a logged judgement under the handoff clause (the
widen-only union, range unchanged); scenario.service_denial.imposed is held and re-defined as compliance with the reached share (no
double count with reach.cb.* under service_reach q8). Checks: the values, the before-ranges in the notes, the derivations' methods, the
chain step that carries the move, and that the headline family reads none of the four rows."""

from pathlib import Path

import pandas as pd
import yaml

from model.core import load_params

ROOT = Path(__file__).resolve().parents[1]
COLS = ["value_low", "value_central", "value_high"]
ROWS = ["scenario.eff.aligned", "scenario.eff.imposed", "scenario.service_denial.aligned", "scenario.service_denial.imposed"]


def test_values_notes_and_derivations():
    table = load_params(ROOT / "params")
    got = {r: [float(x) for x in table.loc[r, COLS]] for r in ROWS}
    assert got == {
        "scenario.eff.aligned": [0.2, 0.7, 1],
        "scenario.eff.imposed": [0.2, 0.7, 1],
        "scenario.service_denial.aligned": [0, 0.25, 1],
        "scenario.service_denial.imposed": [0.2, 0.6, 1],
    }  # D-HC-68 (P1c): mode 0.8 -> 0.6 with the compliance row
    before = {
        "scenario.eff.aligned": "Before: 0.2|0.7|1 (unchanged)",
        "scenario.eff.imposed": "Before: 0.2|0.7|1 (unchanged)",
        "scenario.service_denial.aligned": "Before: 0|0.5|1",
        "scenario.service_denial.imposed": "Before: 0.2|0.8|1 (unchanged)",
    }
    for r, b in before.items():
        assert "D-HC-62" in table.loc[r, "note"] and b in table.loc[r, "note"], r
    D = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    # a judgement under the handoff clause (no proposals.csv row carries the handoff's values; review_2 M4), informed by B17-040-g1
    assert D.loc["scenario.service_denial.aligned", "function"] == "pipeline.derivations.methods:judgement"
    assert "B17-040-g1" in D.loc["scenario.service_denial.aligned", "evidence_ids"]
    for r in ROWS:
        assert "D-HC-62" in D.loc[r, "reason"] and "Earlier reason, kept" in D.loc[r, "reason"], r


def test_the_move_is_its_own_chain_step_and_no_headline_spec_reads_the_rows():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    changes = yaml.safe_load(open(ROOT / "configs/phase8b_changes.yaml"))["changes"]
    assert changes["v3 allies values"] == ["scenario.service_denial.aligned"]
    p6 = cfg["phase6"]["allied"]
    for name in ("M", "M-mix", "M-full"):
        assert not any(isinstance(v, str) and v in ROWS for v in p6[name].values()), name
