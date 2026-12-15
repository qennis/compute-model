"""Writes research/PX1/claims_px1_d.csv (lane PX1, D-RS-PX1-08): the USD -> B300e conversion of west_core.sales.<y>, recorded as one
evidence row a year in the parameter's dimension (chip / year: a B300e counted as a chip, as params' 'B300e per year'). Each row
is the conversion step of the derivation: NVIDIA's Data Center compute revenue (USD, filed, A) x the hardware share / NVIDIA's
compute revenue per B300e anchored on its unit statements (USD per B300e) = NVIDIA's B300e sold in the year; it cites the filing
whose revenue it converts and states the conversion in `derivation`. The derivations list it first (tests/test_units.py reads a
transformation's first evidence row as the one its value is carried from); their formulas and values are unchanged.
Run from the repository root: python research/PX1/make_claims_px1_d.py
"""
import contextlib
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0], "--dry-run"]
ns = {"__file__": str(HERE / "make_derivations_px1_c.py"), "__name__": "px1c"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(HERE / "make_derivations_px1_c.py").read(), ns)
val, HW, CY, NV26, nv27 = ns["val"], ns["HW"], ns["CY"], ns["NV26"], ns["nv27"]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SEC = "https://www.sec.gov/Archives/edgar/data/1045810/"
K26 = dict(source_title="NVIDIA Corporation, Form 10-K for the fiscal year ended January 25, 2026", url=SEC + "000104581026000021/nvda-20260125.htm",
           date="2026-02-25", source_type="company filing (SEC 10-K), converted by the lane", provenance="independent",
           capture_id="C-581e74286ed1c618", page_or_figure="Item 8, Note 16 (Segment information), Revenue by End Market",
           quote="Revenue by End Market: (In millions) Data Center $ 193,737 $ 115,186 $ 47,525 Compute 162,361 102,196 38,950")
K25 = dict(K26, source_title="NVIDIA Corporation, Form 10-K for the fiscal year ended January 26, 2025",
           url=SEC + "000104581025000023/nvda-20250126.htm", date="2025-02-26", capture_id="C-3b3e65a012ba31d5",
           page_or_figure="Item 8, Note 17 (Segment information), Revenue by End Market",
           quote="Revenue by End Market: (In millions) Data Center $ 115,186 $ 47,525 $ 15,005 Compute 102,196 38,950 11,317")
C327 = dict(K26, source_title="NVIDIA, CFO Commentary on Third Quarter Fiscal 2027 Results (Form 8-K exhibit)",
            url=SEC + "000104581026000088/q3fy27cfocommentary.htm", date="2026-11-17", source_type="company filing (SEC 8-K exhibit), converted by the lane",
            capture_id="C-c0cbf99b88e3f211", page_or_figure="Revenue; Outlook",
            quote="Data Center revenue for the third quarter was a record $107.6 billion")
EXPR = {2022: f"{HW} * f23 * 1000000 / pa22", 2023: f"{HW} * {CY('f24', 'f23')} * 1000000 / pa23",
        2024: f"{HW} * {CY('f25', 'f24')} * 1000000 / pa24", 2025: f"{HW} * {CY('f26', 'f25')} * 1000000 / pa25", 2026: NV26}
DEP = {2022: "PX1-P-002;PX1-P-020;PX1-P-211", 2023: "PX1-P-001;PX1-P-002;PX1-P-020;PX1-P-212", 2024: "PX1-P-001;PX1-P-020;PX1-P-213",
       2025: "PX1-P-001;PX1-P-020;PX1-P-214",
       2026: "PX1-P-001;PX1-P-003;PX1-P-004;PX1-P-005;PX1-P-006;PX1-P-007;PX1-P-008;PX1-P-009;PX1-P-020;PX1-P-215;PX1-P-216;PX1-P-217;PX1-P-218",
       2027: "PX1-P-003;PX1-P-004;PX1-P-005;PX1-P-006;PX1-P-007;PX1-P-008;PX1-P-009;PX1-P-020;PX1-P-021;PX1-P-027;PX1-P-202-g1;PX1-P-210;PT-P-018"}
rows = []
for y in range(2022, 2028):
    if y < 2027:
        v, lo, hi, ut = round(val(EXPR[y])), "", "", "point"
        how = f"NVIDIA compute revenue on calendar {y} (USD) x 0.97 / anchored compute revenue per B300e (USD per B300e)"
        f = EXPR[y]
    else:
        lo, v, hi = (round(val(nv27(g, s))) for g, s in ((0.04, 0.5), (0.12, 0.6), (0.21, 0.9)))
        ut = "range"
        how = ("NVIDIA compute revenue on calendar 2027 (USD; fiscal 2028 grown from Q4 fiscal 2027's outlook at 4 / 12 / 21% a quarter) "
               "x 0.97 / compute revenue per B300e at Rubin 0.5 / 0.6 / 0.9 of revenue (USD per B300e)")
        f = nv27(0.12, 0.6)
    src = K25 if y == 2022 else (C327 if y >= 2026 else K26)
    rows.append(dict(src, claim_id=f"PX1-P-{230 + y - 2022}", quantity=f"nvidia.ai_accelerators_sold.b300e.{y}",
                     item=f"NVIDIA AI accelerators sold in calendar {y}, B300e: the USD -> B300e conversion of its filed compute revenue",
                     value=v, low=lo, high=hi, unit="chip/year", uncertainty_type=ut, as_of=str(y), quote_en="",
                     grade="B" if y < 2026 else "C", derivation=f"{how}; formula (central): {f}", depends_on=DEP[y],
                     verifier_status="unverified", verifier_notes="", supersedes="",
                     notes=("The conversion step of west_core.sales." + str(y) + " (lane PX1, D-RS-PX1-08), in the parameter's dimension "
                            "(chip / year; a B300e counted as a chip). Grade: the weakest of what it rests on (NVIDIA's revenue A; the "
                            "anchored price per B300e B" + ("; the forecast's growth and mix, C" if y == 2027 else
                                                            "; the compute-share trend, C" if y == 2026 else "") + ")."
                            " The sales row adds the other designers (AMD, Google, Amazon; from 2026 Broadcom's other customers).")))
with open(HERE / "claims_px1_d.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["claim_id"], r["low"], r["value"], r["high"], r["grade"])
