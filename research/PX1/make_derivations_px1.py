"""Lane PX1 (D-RS-PX1-02): west_core.sales.<y> re-derived from NVIDIA's filed revenue and Epoch's price model (research/PX1/
claims_px1.csv), written into evidence/tables/derivations.csv (rows edited in place, QUOTE_ALL as the file is written).

Each year's formula is evaluated here with pipeline.derivations.methods.formula_value, so the values written are exactly what
the generator's `computed` method recomputes. Run from the repository root after make_claims_px1.py and ingest:
    python research/PX1/make_derivations_px1.py [--dry-run]
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.derivations.methods import fmt, formula_value  # noqa: E402

E = json.load(open(Path(__file__).resolve().parent / "epoch_inputs.json"))
TAG = "lane PX1, D-RS-PX1-02, 2026-12-05"

# inputs: name -> [evidence id, the number as the row writes it]
I = dict(f23=["PX1-P-002", 11317], f24=["PX1-P-001", 38950], f25=["PX1-P-001", 102196], f26=["PX1-P-001", 162361],
         q1c=["PX1-P-004", 60.4], q1d=["PX1-P-005", 75.2], q2=["PX1-P-006", 89.0], q3=["PX1-P-007", 107.6], t3=["PX1-P-008", 115.8],
         o4=["PX1-P-009", 130.0], a=["PX1-P-020", 0.95], b=["PX1-P-020", 0.99], rub=["PX1-P-021", 75000], r=["PT-P-018", 3.5],
         b3=["PX1-P-027", E["b300"]], h1n=["PX1-P-045", E["NON"]["2026H1"]])
for y in range(2022, 2027):
    I[f"p{y % 100}"] = [f"PX1-P-{30 + y - 2022:03d}", E["P"][str(y)]]
for y in range(2022, 2026):
    I[f"n{y % 100}"] = [f"PX1-P-{40 + y - 2022:03d}", E["NON"][str(y)]]

HW = "(a + b) / 2"
C = "(q1c / q1d)"
FY27 = f"(q1c + {C} * q2 + {C} * q3 + {C} * o4 * q3 / t3 * 13 / 14)"           # USD bn, 52 weeks (Q4's 14th week taken out)
H1 = f"(q1c + {C} * q2)"
H2 = f"({C} * q3 + {C} * o4 * q3 / t3 * 13 / 14)"
NV26 = f"({HW} * (11 / 12 * {FY27} * 1000 + 1 / 12 * f26) * 1000000 / p26)"
NON26 = f"(h1n * (1 + {H2} / {H1}))"
G = "(1 + 0.05)"
D27 = f"(o4 * q3 / t3 * 13 / 14 * ({G} + {G} * {G} + {G} * {G} * {G} + {G} * {G} * {G} * {G}))"
P27 = "(1 / (0.7 / (rub / r) + (1 - 0.7) / b3))"
NV27 = f"({HW} * {C} * {D27} * 1000000000 / {P27})"


def cy(n, prev):
    return f"(11 / 12 * {n} + 1 / 12 * {prev})" if prev else n


F = {2022: f"round(({HW} * f23 * 1000000 / p22 + n22) / 1000) * 1000",
     2023: f"round(({HW} * {cy('f24', 'f23')} * 1000000 / p23 + n23) / 1000) * 1000",
     2024: f"round(({HW} * {cy('f25', 'f24')} * 1000000 / p24 + n24) / 1000) * 1000",
     2025: f"round(({HW} * {cy('f26', 'f25')} * 1000000 / p25 + n25) / 1000) * 1000",
     2026: f"round(({NV26} + {NON26}) / 1000) * 1000",
     2027: f"round(({NV27} * (1 + {NON26} / {NV26})) / 1000) * 1000"}
USES = {2022: ["f23", "a", "b", "p22", "n22"], 2023: ["f24", "f23", "a", "b", "p23", "n23"], 2024: ["f25", "f24", "a", "b", "p24", "n24"],
        2025: ["f26", "f25", "a", "b", "p25", "n25"],
        2026: ["q1c", "q1d", "q2", "q3", "t3", "o4", "f26", "a", "b", "p26", "h1n"],
        2027: ["q1c", "q1d", "q2", "q3", "t3", "o4", "f26", "a", "b", "p26", "h1n", "rub", "r", "b3"]}
CTS_VAL = {2022: 250000, 2023: 590000, 2024: 2200000, 2025: 6300000, 2026: 17000000, 2027: 47000000}

COMMON = ("NVIDIA's filed Data Center compute revenue (grade A: 10-K fiscal 2023-2026, PX1-P-001/-002; fiscal 2027 from its CFO "
          "commentaries and outlook, PX1-P-004..-009) put on calendar years (fiscal year N+1 = Feb N - Jan N+1: CY N = 11/12 FY(N+1) "
          "+ 1/12 FY(N)), times the hardware share 0.97 (Epoch's 95-99%, PX1-P-020), divided by NVIDIA's compute revenue per B300e of "
          "that year's chip mix (Epoch's price model and NVIDIA mix, B, PX1-P-030..-034: prices from NVIDIA's own statements and "
          "analysts, not TrendForce, not CTS), plus AMD, Google's TPU and Amazon's Trainium from Epoch's per-chip rows (B, PX1-P-040..-045). "
          "Not covered: Meta MTIA, Microsoft Maia, Intel Gaudi and smaller US designers (no public unit data; a low bias of a few per "
          "cent, carried by west_core.sales_scale).")
WHY = {
    2022: "Only NVIDIA's fiscal 2023 is split into compute (FY2022 is not), so CY2022 = FY2023 (Feb 2022 - Jan 2023), one month late.",
    2023: "",
    2024: "",
    2025: "",
    2026: ("Fiscal 2027 (Feb 2026 - Jan 2027): Q1 compute 60.4 (PX1-P-004); Q2 and Q3 Data Center 89.0 and 107.6 times Q1's compute "
           "share 60.4 / 75.2 = 0.803 (NVIDIA stopped reporting the split; Q4 fiscal 2026 was 0.823, PX1-P-003: an assumption, about "
           "+-3%); Q4 = the outlook 130.0 (PX1-P-009, +-3%) times Q3's Data Center share 107.6 / 115.8, times 13/14 (the quarter has "
           "an extra week) and the same compute share. Price per B300e: Epoch's 2026 mix (Blackwell Ultra, Rubin from Q3; its Q4 rows "
           "incomplete). Other US designers: Epoch's complete H1 2026 (PX1-P-045) times (1 + H2 / H1 of NVIDIA's compute revenue), "
           "an assumption that they grow within the year as NVIDIA does (Epoch's Q3 rows are missing for AMD and Amazon). Grade "
           "capped at C for these two assumptions."),
    2027: ("A forecast. NVIDIA's Q4 fiscal 2027 Data Center revenue (outlook, 13 weeks) grown 5% a quarter through 2027 (a modeller's "
           "assumption: sequential growth was 18-21% a quarter in fiscal 2027 and the outlook +12%; 0% gives 0.86x, 12% 1.18x of this "
           "value) times the compute share 0.803 and hardware 0.97, at a 2027 mix of 70% Rubin by revenue (assumption; Rubin was about a "
           "fifth of Q3 fiscal 2027 Data Center revenue) at Epoch's 75k USD per Rubin GPU of 3.5 B300e (PX1-P-021, PT-P-018) and 30% "
           "Blackwell Ultra at 43.2k (PX1-P-027); the other US designers in 2026's proportion to NVIDIA. Check against NVIDIA's own forward "
           "statement, 1 trillion USD of Blackwell and Rubin revenue 2025 through calendar 2027 (PX1-P-010): its filed Data Center "
           "revenue for calendar 2025-26 (about 555 billion on the calendar weighting, some 25 billion of it Hopper) leaves at least "
           "about 445-470 billion for 2027, against 508 here. Grade "
           "capped at C (forecast assumptions)."),
}

p = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
out = {}
for r in rows:
    pid = r["param_id"]
    if not pid.startswith("west_core.sales.") or pid == "west_core.sales_scale":
        continue
    y = int(pid.rsplit(".", 1)[1])
    names = {k: float(I[k][1]) for k in I}
    val = formula_value(F[y], names)
    v = fmt(val)
    ids = sorted({I[k][0] for k in USES[y]} | ({"PX1-P-010"} if y == 2027 else set()) | ({"PX1-P-003"} if y == 2026 else set()))
    args = {"inputs": {k: I[k] for k in USES[y]}, "formula": {"central": F[y]}, "value_low": "", "value_central": v, "value_high": "",
            "prior": ["", fmt(CTS_VAL[y]), ""],
            "move_basis": {"evidence_ids": [i for i in ids if not i.startswith(("PX1-P-02", "PX1-P-03", "PX1-P-04", "PT-P"))],
                           "independent": "a primary: NVIDIA's filed revenue and outlook (A); the conversion to units and the other "
                                          "designers rest on Epoch (B), which shares NVIDIA's revenue as its base but not "
                                          "TrendForce, CTS's base"}}
    if y >= 2026:
        args["grade_cap"] = {"grade": "C", "reason": ("Q2-Q4 fiscal 2027 compute share and the other designers' H2 2026 are assumptions"
                                                      if y == 2026 else "a forecast: 2027 growth and the Rubin mix are modeller's assumptions")}
    old = r["reason"]
    r["method"], r["function"], r["evidence_ids"] = "transformation", "pipeline.derivations.methods:computed", ";".join(ids)
    r["args"] = json.dumps(args, ensure_ascii=False)
    r["reason"] = (f"[{TAG}] US-designed AI accelerators sold worldwide in {y}, B300e, re-derived from primary sources (note 194): "
                   f"{COMMON} {WHY[y]} Value {v} B300e; CTS's TrendForce-based figure {CTS_VAL[y]:,} (USC1-CTS rows, graded C) is "
                   f"a cross-check only: ours / CTS = {val / CTS_VAL[y]:.3f}. [before lane PX1: {old}]")
    out[pid] = (CTS_VAL[y], v, round(val / CTS_VAL[y], 3))
for k, x in sorted(out.items()):
    print(k, x)
if "--dry-run" not in sys.argv:
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
