"""Lane D1e follow-up (D-RS-D1E-03 item 1): every evidence row that cites CTS (Center for Technology & Statecraft), with the parameters
it feeds, classed (a) feeds a model parameter or (b) a comparison target (grid.build CTS_REF) or (u) unused, and its tracing status.
Writes research/D1E/cts_inventory.csv."""
import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAT = re.compile(r"techstatecraft|Technology (&|and) Statecraft|-CTS-|\bCTS\b")   # case-sensitive CTS: the report, a relay of it, or a row citing it
ev = list(csv.DictReader((ROOT / "evidence/tables/evidence.csv").open()))
cts = [r for r in ev if PAT.search(" ".join((r["source_title"], r["url"], r["evidence_id"]))) and not r["evidence_id"].startswith("D1E-P-")]
DIRECT = re.compile(r"techstatecraft|Technology (&|and) Statecraft|-CTS-|^CTS\b|Brown and Khan")
uses = {}
for d in csv.DictReader((ROOT / "evidence/tables/derivations.csv").open()):
    for i in d["evidence_ids"].split(";"):
        uses.setdefault(i.strip(), []).append(d["param_id"])
build = (ROOT / "grid/build.py").read_text()
REF = set(re.findall(r"USC1-CTS-\d+", build[build.find("CTS_REF"):build.find("def cts_table")]))
SPLIT = {"levels.stock0_share.domestic", "levels.stock0_share.smuggled", "levels.stock0_share.licensed"}
# CTS's stated primary for the split legs (read from the CTS capture C-0cb1973876a911b4) and the D1E primary rows that now carry it
TRACE = {
    "D1E-CTS-009": ("TrendForce shipments, Huawei + Cambricon (purchased, paywalled: not inspected) x CTS's 1.35 for other designers",
                    "D1E-CTS-024, D1E-CTS-027 (TrendForce via CTS, C); D1E-CTS-025 (x1.35, CTS judgement, C); D1E-P-001/-002 (Epoch, B); "
                    "D1E-P-010..014 (IDC via Reuters, C)", "partly: TrendForce paywalled"),
    "D1E-CTS-010": ("Epoch AI chip-sales data (A800 units)", "D1E-P-003 (Epoch, B)", "traced"),
    "D1E-CTS-011": ("Epoch AI chip-sales data (A800, H800 units)", "D1E-P-003 (Epoch, B)", "traced"),
    "D1E-CTS-012": ("Epoch AI chip-sales data (H20); Nvidia filings", "D1E-P-003 (Epoch, B)", "traced"),
    "D1E-CTS-013": ("Epoch AI chip-sales data (H20); AMD MI308 China revenue at Epoch's $12,300; Nvidia Q2 FY26 ($650M H20 outside China)",
                    "D1E-P-003 (B); D1E-P-008, D1E-P-006, D1E-P-005 (A)", "traced"),
    "D1E-CTS-014": ("CTS's own RTX estimate (FT reporting, CTS spreadsheet)", "", "not traced (RTX rows leave the split)"),
    "D1E-CTS-015": ("Nvidia Q3 FY27 CFO commentary ($2.4B Hopper to China), FT, Reuters 5 Nov 2026 (Reuters refused; Bright Data blocks it)",
                    "D1E-P-004 (A)", "traced (units need a price)"),
    "D1E-CTS-016": ("CTS's own RTX estimate", "", "not traced (RTX rows leave the split)"),
    "D1E-CTS-018": ("Epoch H100 supply, scaled (2023)", "D1E-EPO-001 (B, 2024-25 only)", "partly"),
    "D1E-CTS-019": ("Epoch smuggling model median, 2024 (160k H100e)", "D1E-EPO-001 (B)", "traced"),
    "D1E-CTS-020": ("Epoch smuggling model median, 2025", "D1E-EPO-001 (B)", "traced"),
    "D1E-CTS-022": ("2 x Epoch chip-imports H1 2026 (CTS judgement)", "D1E-P-009 (Epoch, B); D1E-CTS-026 (CTS judgement, C)", "traced"),
    "D1E-CTS-024": ("TrendForce shipments (purchased, Oct 2026 edition)", "none reachable", "not traceable: paywalled (no sign-in); graded C as a relay"),
    "D1E-CTS-027": ("TrendForce shipments (purchased, Oct 2026 edition)", "none reachable", "not traceable: paywalled (no sign-in); graded C as a relay"),
    "D1E-CTS-025": ("IDC via Reuters, Enflame prospectus, MetaX annual report", "D1E-P-010..014 (IDC via Reuters, C); Enflame captured "
                    "C-b45005890055932a, not extracted; MetaX not captured", "CTS's judgement, graded C; inputs partly traced"),
    "D1E-CTS-026": ("Epoch AI chip-imports data, H1 2026", "D1E-P-009 (Epoch, B)", "CTS's judgement (x2), graded C; base traced"),
    "D1E-CTS-005": ("CTS's own Monte Carlo (installed share p10-p90)", "", "CTS's own model output: kept CTS-cited (range only)"),
}
rows = []
for r in cts:
    i = r["evidence_id"]
    params = sorted(set(uses.get(i, [])))
    if i in REF:
        cls = "b"
    elif params:
        cls = "a"
    else:
        cls = "u"
    base, prim, status = TRACE.get(i, ("", "", ""))
    if cls == "a" and not status:
        status = "open: outside this lane (named in D-RS-D1E-04)" if not (set(params) & SPLIT) else "open"
    if cls == "b":
        status = "stays CTS-cited (CTS's own number is the point)"
    if cls == "u":
        status = "unused by any parameter"
    how = "CTS itself" if DIRECT.search(" ".join((r["source_title"], r["url"], i))) else "cites or relays CTS among others"
    rows.append(dict(evidence_id=i, collection=r["collection"], grade=r["grade"], cites=how, source_title=r["source_title"][:140], item=r["item"][:120], value=r["value"], unit=r["unit_text"],
                     cls=cls, feeds=";".join(params), in_split=bool(set(params) & SPLIT), cts_primary_basis=base, primary_rows=prim,
                     tracing=status))
rows.sort(key=lambda x: (x["cls"], not x["in_split"], x["evidence_id"]))
out = Path(__file__).with_name("cts_inventory.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

print(len(rows), Counter(x["cls"] for x in rows), "in split:", sum(x["in_split"] for x in rows))
print(Counter(x["collection"] for x in rows if x["cls"] == "a"))
