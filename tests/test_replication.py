"""The reduced-draw replication's comparison (pipeline.runs.replication; phase 7, E.1 and E.2; FIX-015)."""

from pathlib import Path

import pandas as pd
import pytest

from pipeline.runs.replication import LEAD, compare, text_columns, text_mismatches

ROOT = Path(__file__).resolve().parents[1]


def _canonical() -> pd.DataFrame:
    roles = pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv", dtype=str, keep_default_na=False)
    f = ROOT / "runs" / roles.run_id.iloc[-1] / LEAD
    if not f.exists():
        pytest.skip(f"the canonical run's per-draw table is not here ({f})")
    return pd.read_csv(f)


def test_the_canonical_run_replicates_itself_and_its_text_columns_are_compared_as_text():
    can = _canonical()
    rep = can.iloc[:50].reset_index(drop=True)
    assert text_columns(rep) and text_mismatches(rep, can) == 0  # the regime and the West's stages: compared as text
    R = compare(rep, can)
    assert R.same_draws_ok.all() and (R.max_abs_draw_diff == 0).all()
    changed = rep.copy()
    changed[text_columns(rep)[0]] = "x"
    assert text_mismatches(changed, can) == len(rep)
