"""Unit consistency with pint (reorganisation, step 5): every parameter unit and every evidence unit marked valid parses in the
project's registry, and a derivation that carries a value from an evidence row into a parameter keeps its dimension."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from pipeline.evidence.units import PARAM_UNITS, dimensionality, registry

ROOT = Path(__file__).resolve().parents[1]


def test_registry_distinguishes_counting_units():
    ureg = registry()
    assert (1 * ureg.tool / ureg.year).to("tool/quarter").magnitude == 0.25
    assert dimensionality("tool") != dimensionality("wafer")
    assert dimensionality("percent") == dimensionality("dimensionless")


# Computed rows whose formula divides one quantity an evidence row states by another (so the parameter's dimension is the quotient's,
# not the row's unit field): param id -> the quotient's units. An explicit list, its size asserted, each checked in
# test_quotients_have_their_declared_dimension; a new entry is a reviewed change to this test.
QUOTIENTS = {
    "levels.facility_w_per_h100e": "megawatt / H100e",  # D-RS-D1-03: Epoch's site MW / site H100e (Q4-2-033)
    # D-RS-INTFIX-01: NL->CN parts exports Sep 2025..Sep 2026 (USD) over the 2024..Aug 2025 run-rate (USD) x growth, less
    # 13 months, over the pool's months: a dimensionless multiplier (FADE-216-PM*, -T*)
    "parts.stocked.scale.stage_optics": "USD / USD",
    "parts.stocked.scale.gen_spares": "USD / USD",
    # D-RS-RRTRIAGE-05c: China's direct WF6 share = X / (world - D_cn), X = Jan-Sep 2026 exports annualised (RWFI-004, RRTL-006,
    # tonnes), world demand NFG-017 (t/year), times shares (NFG-011, NFG-014): tonnes over tonnes, a share
    **{p: "tonne / tonne" for p in ("west.wf6.china_share", "rc.share.wf6.us", "rc.share.wf6.jp", "rc.share.wf6.nl", "rc.share.wf6.kr", "rc.share.wf6.tw")},
    # D-PILZ-MERGE-ALLCOMPUTE-01: inference's share of a frontier lab's compute = inference spend / (inference + R&D spend), OpenAI 2024
    # (PZAC-017, USD bn over USD bn): a share
    "conv.scv.infer_share": "USD / USD",
}
# Quotients of LIKE quantities (D-RS-RRTRIAGE-05c, -06): param id -> (the input names the formula annualises, the period). Every
# evidence id the formula's inputs name must have a valid unit, and every input of non-zero dimension must share one dimension
# (a windowed input divided by its period); dimensionless inputs are factors. levels.facility_w_per_h100e divides unlike
# quantities (MW over H100e) and is not listed.
LIKE_TERMS = {
    "parts.stocked.scale.stage_optics": ((), None),
    "parts.stocked.scale.gen_spares": ((), None),
    **{p: (("jj", "au", "se"), "year") for p in QUOTIENTS if QUOTIENTS[p] == "tonne / tonne"},
    "conv.scv.infer_share": ((), None),  # three spends of one year, no window: every input one unit (USD bn)
}


def test_quotients_have_their_declared_dimension():
    """Each allow-listed quotient: a computed derivation whose formula divides, and whose parameter unit has the dimension of the
    quotient of its declared units."""
    assert len(QUOTIENTS) == 10  # 3, plus the six WF6 rows (D-RS-RRTRIAGE-05c), plus conv.scv.infer_share (D-PILZ-MERGE-ALLCOMPUTE-01)
    der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    rows = pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False).set_index("param_id")
    ev = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    for pid, units in QUOTIENTS.items():
        d = der.loc[pid]
        assert d.function == "pipeline.derivations.methods:computed"
        assert all("/" in f for f in json.loads(d.args)["formula"].values())
        assert dimensionality(PARAM_UNITS[rows.loc[pid, "unit"]][0]) == dimensionality(units)
    assert set(LIKE_TERMS) <= set(QUOTIENTS) and len(LIKE_TERMS) == 9
    for pid, (windowed, period) in LIKE_TERMS.items():  # a like-quantity quotient: every term's unit, one dimension
        inputs = json.loads(der.loc[pid, "args"])["inputs"]
        assert set(windowed) <= set(inputs), pid
        dims, units = set(), set()
        for name, (eid, _) in inputs.items():
            assert ev.loc[eid, "unit_valid"] == "True", (pid, name, eid, ev.loc[eid, "unit"])
            expr = ev.loc[eid, "unit"] + (f" / {period}" if name in windowed else "")
            dim = dimensionality(expr)
            if dim != dimensionality("dimensionless"):
                dims.add(str(dim))
                units.add(str(registry().parse_expression(expr).units))  # one UNIT, not only one dimension: kg vs tonnes fails
        assert len(dims) == 1, (pid, dims)
        assert len(units) == 1, (pid, units)  # D-RS-RRTRIAGE-08 (FB-RRN-06)


def test_like_terms_unit_check_refuses_kg_against_tonnes():
    """The like-quantity check's unit comparison (D-RS-RRTRIAGE-08): tonnes a year and kilograms a year share a dimension but not a
    unit, so a row stated in kg among tonnes would be a 1,000-fold error; the comparison the test uses tells them apart."""
    ureg = registry()
    u = lambda e: str(ureg.parse_expression(e).units)
    assert dimensionality("tonne / year") == dimensionality("kg / year")
    assert u("tonne / year") != u("kg / year")
    assert u("tonnes / year") == u("metric_ton / year")


def test_adopted_values_keep_their_dimension():
    """For each transformation that adopts or reads an evidence row with a valid unit, the evidence unit and the parameter's
    unit have the same dimension (a share stays a share, tools a quarter stay tools a quarter)."""
    der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    rows = pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False).set_index("param_id")
    ev = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    checked, mismatches = 0, []
    for d in der[der.method == "transformation"].itertuples():
        first = d.evidence_ids.split(";")[0] if d.evidence_ids else ""
        if not first or first not in ev.index or ev.loc[first, "unit_valid"] != "True" or rows.loc[d.param_id, "context"] != "main":
            continue
        unit_text = rows.loc[d.param_id, "unit"]
        if unit_text not in PARAM_UNITS:
            continue
        if d.param_id in QUOTIENTS:  # checked below against the quotient's own units, not the first row's unit
            continue
        p_dim = dimensionality(PARAM_UNITS[unit_text][0])
        e_dim = dimensionality(ev.loc[first, "unit"])
        checked += 1
        if p_dim != e_dim:
            mismatches.append((d.param_id, unit_text, first, ev.loc[first, "unit"]))
    assert checked > 0
    assert not mismatches, mismatches


def test_derivation_arguments_are_json():
    der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    for a in der.args:
        json.loads(a)
