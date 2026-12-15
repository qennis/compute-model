"""Writes research/PT/claims_misc.csv (lane PT, D-RS-PT-01; rows added after the DUVi batch was ingested, D-RS-PT-03 on): the primary sources behind the CTS figures the model's parameters use,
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




BBG = src("Bloomberg (Baazil, Koc, Robertson), ASML and TSMC Can Disable Chip Machines If China Invades Taiwan (21 May 2024; public header only)",
          "https://www.bloomberg.com/news/articles/2024-05-21/asml-tsmc-can-disable-chip-machines-if-china-invades-taiwan", "2024-05",
          "news (anonymous sources)", "C", "C-031c5aa0262233c8")
r("PT-P-117", BBG, "asml.remote_disable.euv", "ASML can remotely shut off advanced EUV machines (anonymous sources; DUV not stated in the public text)",
  "", "", "", "qualitative", "point", "2024-05", "subheading", "Firms can remotely shut off advanced EUV chip-making machines",
  "CTS's note [10] (B18-001-c1). The body is for subscribers (not read; no sign-in). The public text names EUV only; the row's DUV "
  "reading stays a judgement. Graded C (news, anonymous sources).")

out = Path(__file__).with_name("claims_misc.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(len(rows), "rows ->", out)
