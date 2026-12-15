"""Lane HYGIENE, D-RS-HYG-01 item 2 / D-RS-HYG-01a (px1b leftover X1, CHECK_PX1B_FIXES_FABLE.csv). Writes
research/PX1B/claims_px1b_c.csv (collection PX1B): one superseding row, PX1B-P-030-g2 (the 2025 Cambricon units row).

What the capture bytes say. The table row's product cell '智能芯片及板卡' wraps onto two lines, and the three extractors the
project uses place its second line ('及板卡') in three different places:
  pymupdf (evkit, the ingest gate G2):      '智能芯片 / 片 127,673 117,436 857,057 409.84 201.57 0.63 / 及板卡'
  pypdf (pipeline.evidence.quote_check):    '智能芯片 / 及板卡 片 127,673 117,436 857,057 409.84 201.57 0.63'
  pdfminer (quote_check's fallback):        '片 / 127,673 / ... / 0.63 / 智能芯片 / 及板卡'
(2024 report: the same, with 25,042 38,941 851,666 -88.90 51.05 -2.22.) No one string is verbatim in both pymupdf and pypdf:
the only text holding the numbers that both share is '片 127,673 117,436 857,057 409.84 201.57 0.63', which evkit refuses as
'only numbers' (its thin-quote rule), and the printed form '智能芯片及板卡 片 127,673 ...' (exact in pypdf after the house's CJK
whitespace folding) is refused by evkit as a word-order change. So the -g1 quotes stay: they are verbatim in the gate's own
extraction (evkit: normalised); quote_check rates them fuzzy (0.92) for the wrap order alone. The numbers are verbatim in all three.
The one fix this makes: PX1B-P-030-g1's locator said p. 28-29; the table and its note end on p. 28 (page footer '28 / 219').
PX1B-P-031-g1's locator (p. 30) is right, so it is not superseded.
Run from the repository root: python research/PX1B/make_claims_px1b_c.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/PX1B/claims_px1b_c.csv"
base = {r["claim_id"]: r for r in csv.DictReader(open(ROOT / "research/PX1B/claims_px1b_b.csv", newline="", encoding="utf-8"))}
OLD_NOTE = (" The quote follows the PDF's text order: the product cell '智能芯片及板卡' (intelligent chips and boards) wraps, so '及板卡' "
            "comes after the row's numbers and percentages (production / sales / inventory change).")
NEW_NOTE = (" The quote follows the capture's text as evkit extracts it (pymupdf): the product cell '智能芯片及板卡' (intelligent chips "
            "and boards) wraps, and '及板卡' comes after the row's numbers and its change percentages (production / sales / inventory, "
            "% on the year before). pypdf puts '及板卡' before '片' instead, so the project's quote check rates this quote fuzzy (0.92); "
            "no single string is verbatim in both extractions (D-RS-HYG-01a). The numbers are verbatim in every extraction.")

old = "PX1B-P-030-g1"
r = dict(base[old])
assert OLD_NOTE in r["notes"]
r.update(claim_id="PX1B-P-030-g2", supersedes=old,
         page_or_figure=("第三节 管理层讨论与分析 (Section 3), 五、(一) 主营业务分析, (2). 产销量情况分析表 (production and sales volume table), "
                         "p. 28 (page footer '28 / 219')"),
         notes=r["notes"].replace(OLD_NOTE, NEW_NOTE).split(" [Supersedes ")[0]
         + f" [Supersedes {old} (D-RS-HYG-01a): locator p. 28 (was p. 28-29; the table and its note end on p. 28); quote, value, grade unchanged.]")
with OUT.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(r), quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerow(r)
print(1, "row ->", OUT)
