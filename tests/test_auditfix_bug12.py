"""BUG-12 (audit 2026-12-08; D-RS-AUD-01): ingest refuses a claim whose bounds are out of order (low <= value <= high), and the seven
in-force rows that had them are superseded by <id>-bo1 rows with the bounds in order, text only: no in-force row is out of order, and
the parameters that cite them (judgement derivations only) do not move."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from pipeline.evidence.inforce import resolve, steps_from
from pipeline.evidence.ingest import Claim

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"
# the rows that were in force with bounds out of order at f247787f (columns or legacy_fields), and the parameters that cite them
KNOWN = {
    "CM1-020": set(),
    "EVK32-Q7-C-076": {"etch.dom_n0_share"},
    "FADE-215-72": set(),
    "P2b-O06": set(),
    "PW-GATE-031": {"west.src.grid.share", "west.src.gas.share"},
    "RT9-094": set(),
    "W1-104": set(),
}


def _claim(**kw):
    return Claim(claim_id="X-1", quantity="q", source_title="t", grade="C", **kw)


@pytest.mark.parametrize("low,value,high", [("15", "50", "30"), ("2.8", "2", "3.2"), ("0.5", "0.33", "1"), ("3", "", "1"), ("-0.097", "-0.087", "-0.36")])
def test_out_of_order_bounds_are_refused(low, value, high):
    with pytest.raises(ValidationError, match="bounds out of order"):
        _claim(low=low, value=value, high=high)


@pytest.mark.parametrize("low,value,high", [("1", "2", "3"), ("2", "2", "2"), ("", "5", ""), ("1", "", "3"), ("", "1", "2"), ("-0.36", "-0.097", "-0.087")])
def test_ordered_or_partial_bounds_pass(low, value, high):
    _claim(low=low, value=value, high=high)


def _num(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return None


def _out_of_order(lo, v, hi):
    lo, v, hi = _num(lo), _num(v), _num(hi)
    return any(a is not None and b is not None and a > b for a, b in ((lo, v), (v, hi), (lo, hi)))


def _tables():
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    lf = {r.evidence_id: json.loads(r.legacy_fields) if r.legacy_fields else {} for r in E.itertuples()}
    return E, lf


def test_no_in_force_row_has_bounds_out_of_order():
    E, lf = _tables()
    superseded = set(steps_from(lf.items()))
    bad = sorted(
        r.evidence_id
        for r in E.itertuples()
        if r.evidence_id not in superseded
        and (_out_of_order(r.low, r.value, r.high) or _out_of_order(*(lf[r.evidence_id].get(k, "") for k in ("low", "value", "high"))))
    )
    assert not bad, f"in-force evidence rows with bounds out of order: {bad}"


def test_the_seven_rows_are_superseded_text_and_order_only():
    """each inverted row is superseded by <id>-bo1 (append-only), which keeps its value, quote, source, capture or corpus
    payload, grade, status and labels and only drops the bounds that were another quantity (they stay in notes / derivation)."""
    E, lf = _tables()
    Ei = E.set_index("evidence_id")
    for old in KNOWN:
        new = f"{old}-bo1"
        assert resolve(old, steps_from(lf.items())) == [new]
        a, b = Ei.loc[old], Ei.loc[new]
        assert _num(a.value) == _num(b.value), (new, "value")
        for k in (
            "item",
            "value_text",
            "quote",
            "quote_en",
            "source_id",
            "url",
            "locator",
            "grade",
            "verification_status",
            "collection",
            "extractor",
            "verifier",
        ):
            assert a[k] == b[k], (new, k)
        for k in ("capture_id", "corpus_sha256"):
            assert (lf[old].get(k) or "") == (lf[new].get(k) or ""), (new, k)
        assert _num(lf[old]["value"]) == _num(lf[new]["value"]) and not b.low and not b.high, new
        assert not lf[new]["low"] and not lf[new]["high"] and "BUG-12" in b.notes, new
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    for eid, params in KNOWN.items():
        cites = D[D.evidence_ids.str.split(";").apply(lambda ids, e=eid: e in ids or f"{e}-bo1" in ids)]
        assert set(cites.param_id) <= params, (eid, sorted(set(cites.param_id) - params))
        assert set(cites.method) <= {"judgement"}, (eid, sorted(set(cites.method)))
