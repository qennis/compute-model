"""Writes research/PT/claims_rulings.csv (lane PT, D-RS-PT-04: the coordinator's rulings on the second-model check): the primary sources behind the CTS figures the model's parameters use,
each read from an evkit capture, and CTS's own adjustments and judgements as separate rows graded as CTS's judgement (C).

Sums over Epoch's dataset rows are computed here from the captured CSVs (the store path below; no number typed by hand) and stated in
`derivation`; the quote is one of the rows summed, as in research/D1E/make_claims_primary.py.
Run from the repository root: python research/PT/make_claims_primary.py
"""
import csv
import glob
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "evidence" / "evkit" / "store"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []


def payload(cid):
    return glob.glob(str(STORE / cid[2:4] / cid / "payload.*"))[0]


def r(cid, base, item, quantity, value, low, high, unit, ut, as_of, page, quote, notes, grade=None, derivation="", depends=""):
    b = dict(base)
    if grade:
        b["grade"] = grade
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, derivation=derivation, depends_on=depends,
                     verifier_status="unverified", **b))


def src(title, url, date, stype, grade, cap, prov="independent"):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance=prov, grade=grade, capture_id=cap)


def g(x, n=4):
    return f"{x:.{n}g}"





SC = src("House Select Committee on the CCP, Selling the Forges of the Future (report, 7 Oct 2025, PDF)",
         "https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/selling-the-forges-of-the-future.pdf",
         "2025-10", "government report", "A", "C-106460ea05374484")
r("PT-P-118", SC, "china.asml_duvi_units.fy2023.chart", "ASML immersion units to China, FY2023, measured off the Select Committee's Table 7 chart (FY2021 16.0, FY2022 21.0, FY2024 90.0)",
  53.9, 53, 55, "systems", "range stated", "2023", "Table 7 (p. 30, chart image), measured",
  "nearly tripling their orders for the NXT:1980i between 2023 and 2024",
  "Supersedes the reading in PT-P-101's note (about 57, anchored on CTS's Table 38). Table 7 is an unlabelled stacked-area image with "
  "gridlines every 10 units; measured on the captured PDF (p. 30 at 400 dpi, 8.56 px per unit, scale fixed on the gridlines) by the "
  "lane's second-model check (validation/restructure/pt/CHECK_PT_FABLE.csv): FY2021 16.0 (NXT:2050i 2.0), FY2022 21.0 (2050i 3.9), "
  "FY2023 53.9 (2100i 5.8; 2100i + 2050i 21.0, so about 6 / 15 / 33), FY2024 90.0; precision about +-1 unit. The text quoted is the "
  "report's own words on the same series. A chart reading of a grade-A document: graded B.", grade="B", depends="PT-P-101")

out = Path(__file__).with_name("claims_rulings.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(len(rows), "rows ->", out)
