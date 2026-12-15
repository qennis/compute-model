"""D336 (product-line scoping) and D337 (capital inputs), both POST HOC (filed at 42b6ee8, designed after the anchor bar failed):
their rows as a harvest for register_new (evidence/provenance/hillclimb/rederive/S6/harvest_d336.csv), and their two spec lists
(--spec: pipeline/retal/spec/product_lines.csv, capital_cells.csv).

D336 rows: the four bands (one row each, so every cell of a band moves together: a rule, not a measurement), pervasive 0.7|1|1,
major 0.15|0.3|0.5, minor 0.02|0.05|0.1, niche 0.003|0.01|0.03; and the record rows (D336R, ingested):
- rc.pline.re_gd.gd_mri: US GBCA sales over 325412's gross output, D336R-020 (0.237%, 0.18-0.38%), grade C (main's ruling);
- rc.pline.graphite_synthetic.eaf.us: USGS 2024, 72% (D336R-011, grade A) with worldsteel 2025's 71.3% (D336R-001) as the low end;
- rc.pline.graphite_synthetic.eaf.<jp, kr, tw, nl>: a judgement informed by worldsteel (D336R-002..005, 2025; -007..010, 2024): the
  central at the record, +-0.04, not pinned;
- rc.pline.magnet.mag_ev, rc.pline.graphite_synthetic.liion: grade-D judgements (no record ingested).
spec/product_lines.csv: every (input, country, category, industry) cell with its consensus row (the blind assessors' median band,
ties to the higher; main's 092: D336's headline) and its pline_rule row (L8's band rule, the named variant); record cells keep their
record row in both (S6/d336_blind_bands.csv).

D337 rows: rc.capin.<input>, the capital buyer's year of purchases of the good per unit of its gross output (grade D), and
rc.vak.<family>, value added per unit of net fixed capital (BEA Fixed Assets net stocks by industry and NIPA value added; MIC/national
accounts for JP and the ICIO countries; not ingested: grade D). spec/capital_cells.csv: D337's 93 cells (equipment input, buyer not
goods-producing) with the buyer's family.
Usage: python -m pipeline.retal.build_d336_rows [--check] [--spec]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys

import pandas as pd

from . import build_backtest_spec as B
from . import dollar, params

S6 = B.bt.ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S6"
HARVEST = S6 / "harvest_d336.csv"
BLIND = S6 / "d336_blind_bands.csv"
CAPITAL = S6 / "d337_capital_cells_proposed.csv"
TAG = " [new row, retaliation build S6, D336/D337 (filed at 42b6ee8; POST HOC), L8]"
BANDS = {"pervasive": ("0.7", "1", "1", "the input is in essentially every product of the buyer row"),
         "major": ("0.15", "0.3", "0.5", "a major product line of the buyer row (about a third of its output)"),
         "minor": ("0.02", "0.05", "0.1", "a minor product line (about a twentieth)"),
         "niche": ("0.003", "0.01", "0.03", "a niche product line (about a hundredth)")}
BAND_ROW = {b: f"rc.pline.band.{b}" for b in BANDS}
EAF_JUDGED = {"jp": ("D336R-002", "D336R-007", "0.26"), "kr": ("D336R-003", "D336R-008", "0.27"), "tw": ("D336R-004", "D336R-009", "0.4"),
              "nl": ("D336R-005", "D336R-010", "0")}
CAPIN = {"optics_module": ("0.005", "0.015", "0.04", "transceivers and modules: telecom capex about 0.15-0.2 of revenue, optics a few per "
                           "cent of it; data-centre buyers higher (optics about a tenth of AI-cluster capex)"),
         "optics": ("0.001", "0.003", "0.01", "optical components bought as equipment by service rows"),
         "lasers": ("0.0005", "0.002", "0.005", "laser equipment bought by service and construction rows"),
         "vacuum_pumps": ("0.0005", "0.002", "0.005", "vacuum pumps bought as equipment by service and construction rows"),
         "tool_parts": ("0.0005", "0.002", "0.005", "tool parts bought as equipment by a service row (JP 593101)"),
         "turbine_parts": ("0.001", "0.003", "0.01", "turbine parts bought by construction and service rows")}
VAK = {"info": ("0.15", "0.25", "0.4", "telecoms, data processing and IT services (BEA 517, 518, 519; ICIO J58-J63; MIC 59): capital-"
                "heavy networks and data centres")}
# The construction and other-services capital cells are routed away by D326 under the corrected set (shared electronics rows reach
# only goods producers and the services the record names), so no VA/K row is registered for them; a run that reaches one (services
# "split" with a capital rule) reports it unpriced and charges nothing to the headline.


# Four cells the 2,106-cell enumeration missed (gallium's own re_magnets category, a magnet-alloy additive routed through the
# concordance, not the pool): not in the blind set, banded niche (magnets are a niche line of fabricated-metal output) in both columns.
EXTRA_GA = (("JP", "339909"), ("NL", "C25"), ("KR", "C25"), ("TW", "C25"))


def family(c: str, j: str) -> str:
    tbl = params.table_of(c)
    if tbl == "BEA2017_detail":
        return "info" if j[:3] in ("517", "518", "519") else "construction" if j[:2] == "23" else "services"
    if tbl == "ICIO2023":
        return "info" if j in ("J58T60", "J61", "J62_63") else "construction" if j == "F" else "services"
    return "info" if j[:2] == "59" else "construction" if j[:2] == "41" else "services"


def _row(pid, d, reason, note):
    return dict(param_id=pid, name="", context="main", file="params_retal/retal_cost.csv", block="retal_cost", unit="share" if
                not pid.startswith("rc.vak") else "per year", placeholder="n", ledger_id="", note=note, source="direct",
                method=d["method"], function=d["function"], evidence_ids=d["evidence_ids"], args=d["args"], reason=reason + TAG)


def _judged(lo, ce, hi, ids=""):
    return dict(method="judgement", function="pipeline.derivations.methods:judgement", evidence_ids=ids,
                args=json.dumps(dict(value_low=lo, value_central=ce, value_high=hi)))


def _computed(ids, inputs, formula, vals):
    return dict(method="transformation", function="pipeline.derivations.methods:computed", evidence_ids="; ".join(ids),
                args=json.dumps(dict(inputs=inputs, formula=formula, value_low=vals[0], value_central=vals[1], value_high=vals[2])))


def rows() -> list[dict]:
    out = []
    post = "POST HOC (D336, main's 090): designed after the anchor bar failed. "
    for b, (lo, ce, hi, what) in BANDS.items():
        out.append(_row(BAND_ROW[b], _judged(lo, ce, hi), f"New row; D336 band (grade D, stated openly): {what}. One row per band, so "
                        "every cell of the band moves together in the draws (a rule, not a measurement).",
                        post + f"D336 product-line share, band '{b}': {what}. Grade D. Own tornado entry."))
    out.append(_row("rc.pline.re_gd.gd_mri",
                    _computed(["D336R-020"], dict(c=["D336R-020", "0.237"], lo=["D336R-020", "0.18"], hi=["D336R-020", "0.38"]),
                              dict(low="round(lo / 100, 4)", central="round(c / 100, 4)", high="round(hi / 100, 4)"),
                              ("0.0018", "0.0024", "0.0038")),
                    "New row; D336 record row: US gadolinium contrast-agent sales as a share of NAICS 325412's gross output, D336R-020 "
                    "(0.237%, range 0.18-0.38%) / 100. Grade C (main's ruling: a judgement on computed market figures).",
                    post + "D336: the contrast agents' share of the pharmaceutical-preparations row (Gd). Grade C."))
    out.append(_row("rc.pline.graphite_synthetic.eaf.us",
                    _computed(["D336R-011", "D336R-001"], dict(usgs=["D336R-011", "72"], ws=["D336R-001", "71.3"]),
                              dict(low="round(ws / 100, 4)", central="round(usgs / 100, 4)", high="round(usgs / 100, 4)"),
                              ("0.713", "0.72", "0.72")),
                    "New row; D336 record row: the US electric-arc-furnace share of raw steel, USGS 2024 72% (D336R-011, grade A), "
                    "worldsteel 2025 71.3% (D336R-001, B) as the low end. Pinned.",
                    post + "D336: EAF share of US steel (synthetic graphite electrodes stop EAF output only). Grade A."))
    for c, (e25, e24, ce) in EAF_JUDGED.items():
        lo, hi = (f"{max(0.0, float(ce) - 0.04):g}", f"{float(ce) + 0.04:g}") if ce != "0" else ("0", "0.02")
        out.append(_row(f"rc.pline.graphite_synthetic.eaf.{c}", _judged(lo, ce, hi, f"{e25}; {e24}"),
                        f"New row; D336 record row: a judgement informed by worldsteel (B; {e25} 2025, {e24} 2024): the EAF share of "
                        f"{c.upper()}'s crude steel at {ce}, +-0.04 (a single B source each; not pinned).",
                        post + f"D336: EAF share of {c.upper()}'s steel. Grade D (informed by B)."))
    out.append(_row("rc.pline.magnet.mag_ev", _judged("0.1", "0.2", "0.35"),
                    "New row; D336 (grade D, no record ingested): EVs' and hybrids' share of light-vehicle output (US about 0.17-0.2 "
                    "in 2025; JP and KR higher hybrid shares).", post + "D336: EV and hybrid share of light vehicles (NdFeB traction "
                    "motors). Grade D."))
    out.append(_row("rc.pline.graphite_synthetic.liion", _judged("0.3", "0.5", "0.8"),
                    "New row; D336 (grade D, no record ingested): the Li-ion share of the storage-battery row (it also holds "
                    "lead-acid and primary cells).", post + "D336: Li-ion share of the battery row. Grade D."))
    for i, (lo, ce, hi, why) in CAPIN.items():
        out.append(_row(f"rc.capin.{i}", _judged(lo, ce, hi),
                        f"New row; D337 (grade D, stated openly): a capital buyer's year of purchases of {i} per unit of its gross "
                        f"output: {why}.", "POST HOC (D337, main's 088/090). D337: investment in the good per unit of the capital "
                        "buyer's gross output, I = rc.capin x GO. Grade D."))
    for f, (lo, ce, hi, why) in VAK.items():
        out.append(_row(f"rc.vak.{f}", _judged(lo, ce, hi),
                        f"New row; D337 (grade D: BEA Fixed Assets net stocks by industry and NIPA value added, MIC and national "
                        f"accounts, not ingested): value added per unit of net fixed capital, a year, {why}.",
                        "POST HOC (D337, main's 090). D337 rule B: VA/K of the capital buyer's family. Grade D."))
    return out


def spec_lists() -> tuple[str, str]:
    b = pd.read_csv(BLIND, dtype=str, keep_default_na=False)

    def row_of(band_or_row: str, record: str) -> str:
        if not record.startswith("rc.pline.band."):
            return record                          # record rows keep their own (main's ruling)
        return BAND_ROW[band_or_row] if band_or_row in BAND_ROW else band_or_row
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["input", "country", "category", "industry", "consensus_row", "pline_rule_row"])
    for r in b.itertuples():
        w.writerow([r.input, r.country, r.category, r.industry, row_of(r.consensus, r.row), row_of(r.L, r.row)])
    for c, j in EXTRA_GA:                          # not in the blind set: L8's band in both columns, stated in FINAL
        w.writerow(["gallium", c, "re_magnets", j, BAND_ROW["niche"], BAND_ROW["niche"]])
    cap = pd.read_csv(CAPITAL, dtype=str, keep_default_na=False)
    buf2 = io.StringIO()
    w2 = csv.writer(buf2, lineterminator="\n")
    w2.writerow(["input", "country", "category", "industry", "family"])
    for r in cap.itertuples():
        assert dollar.is_capital_cell(r.input, r.country, r.industry), r
        w2.writerow([r.input, r.country, r.category, r.industry, family(r.country, r.industry)])
    return buf.getvalue(), buf2.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--spec", action="store_true", help="write spec/product_lines.csv and spec/capital_cells.csv")
    a = ap.parse_args(argv)
    rs = rows()
    from pipeline.retal.devparams import context
    vals = dict(B.check_harvest(rs, context()))
    text = B.harvest_text(rs)
    if a.spec:
        pl, cc = spec_lists()
        (params.SPEC / "product_lines.csv").write_text(pl)
        (params.SPEC / "capital_cells.csv").write_text(cc)
        print("spec lists written (update SHA256SUMS)")
    if a.check:
        same = HARVEST.exists() and HARVEST.read_text() == text
        print("harvest_d336.csv: " + ("same" if same else "DIFFERS"))
        return 0 if same else 1
    HARVEST.write_text(text)
    print(f"harvest_d336.csv: {len(rs)} rows")
    for k, v in vals.items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
