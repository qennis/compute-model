"""Lane PX1 (D-RS-PX1-DEV-02, D-RS-PX1-06): corrections to D-RS-PX1-03's rows after the second-model check.
- west_core.n3_eff: the central on the model's own GB300 base (NVIDIA's 142 kW a GB300 NVL72, USC1-POWER-032, the base of
  west_core.kw_per_b300e), not Lenovo's 135 kW: 3.5 / (227 / 142) = 2.19, so the old 2.2 stands (to one decimal); grade C.
- west_core.b300e_per_wafer.n4 / .n3: the yield is no longer set to land on CTS's 24 / 85; the defect-density sentence is corrected
  (Poisson exp(-0.1 x 8.58) = 0.42, not 0.92) and the geometry's honest 12-17 (42-60 for N3) disclosed; the value stays CTS's (the
  range rule: a judged yield, grade C, cannot move a central), relabelled cts_as_one_of_several (diagnostic rows: implied wafers only).
Rows edited in place in evidence/tables/derivations.csv (QUOTE_ALL). Run from the repository root:
    python research/PX1/make_derivations_px1_d.py [--dry-run]
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.derivations.methods import fmt, formula_value  # noqa: E402

TAG = "lane PX1, D-RS-PX1-06 (D-RS-PX1-DEV-02), 2026-12-05"
I = dict(b=["PX1-P-104", 5], f=["PX1-P-105", 17.5], w=["PX1-P-102", 26], l=["PX1-P-102", 33], D=["PX1-P-102", 300],
         d=["PX1-P-101", 2], pv=["PX1-P-106", 227], pn=["USC1-POWER-032", 142],
         c4=["USC1-CTS-031-g1", 24], c3=["USC1-CTS-032-g1", 85])
GROSS = "(3.14159265 * (D / 2 - 3) * (D / 2 - 3) / (w * l) - 3.14159265 * (D - 6) / 41.4246)"
YIELD = "0.5"
GOOD = f"({GROSS} * {YIELD} / d)"
POISSON = ("Yield: a Poisson model at a mature 4nm-class defect density of 0.1 per cm2 gives exp(-0.1 x 8.58) = 0.42 for an 858 mm2 "
           "die (Murphy 0.45); 0.6 needs about 0.06 per cm2. D-RS-PX1-03's sentence ('about 0.92') was wrong: 0.92 needs 0.01 per cm2, "
           "and its 0.85 landed on CTS's 24 (anchoring on the secondary). No yield is published (TSMC and NVIDIA give none); the range 0.42-0.6 gives {lo}-{hi} "
           "{unit} a wafer, and the point is its middle, a yield of 0.5 (the lane's judgement, grade C). CTS's {cts} (USC1-CTS-{cid}, "
           "its own computation on an unsourced 'about 800 mm2') stays the value: the range rule moves a central only on A / B "
           "evidence and the yield here is judgement (C), so the row is relabelled (CTS's value, one of several readings) and the "
           "primary geometry's {lo}-{hi} disclosed instead. Diagnostic row: it feeds only the core's implied-wafers output "
           "(model/west_core.py, 'wafers'), no headline; at the geometry's point ({pt}) implied wafers would be {r} times CTS's.")
SPEC = {
    "west_core.b300e_per_wafer.n4": dict(
        uses=["c4"], ids=["USC1-CTS-031-g1", "PT-CTS-030", "PX1-P-101", "PX1-P-102"], f={"central": "c4"}, geo=f"round({GOOD})",
        cap="CTS's own computation (graded C); the geometry's yield (0.42-0.6) is the lane's judgement",
        why=("Wafer geometry from primary facts: a Blackwell GPU is two reticle-limited dies (NVIDIA, PX1-P-101) on TSMC 4NP; the "
             "reticle is ASML's 26 x 33 mm field on 300 mm wafers (PX1-P-102). Gross dies = pi r^2 / A - pi (2r) / sqrt(2A) with r = 147 "
             "mm (3 mm edge exclusion) and A = 858 mm2 (sqrt(1716) = 41.4246): 56.8; times the yield, over 2 dies a GPU, one B300e a "
             "B300 (PX1-P-104). " + POISSON.format(lo=12, hi=17, unit="B300e", cts=24, cid="031", pt=14, r="1.7"))),
    "west_core.b300e_per_wafer.n3": dict(
        uses=["c3"], ids=["USC1-CTS-032-g1", "PT-CTS-030", "PX1-P-101", "PX1-P-102", "PX1-P-103", "PX1-P-104", "PX1-P-105"],
        f={"central": "c3"}, geo=f"round({GOOD} * f / b)",
        cap="CTS's own computation (graded C); the geometry's yield (0.42-0.6) is the lane's judgement",
        why=("As b300e_per_wafer.n4 for Rubin: two reticle-limited compute dies a GPU on TSMC N3P (NVIDIA's die disclosure as relayed, "
             "PX1-P-103), the same field, each GPU 17.5 / 5 = 3.5 B300e (NVIDIA's Rubin FP8 17.5 petaFLOPS dense, PX1-P-105, over "
             "Blackwell Ultra's 5, PX1-P-104). " + POISSON.format(lo=42, hi=60, unit="B300e", cts=85, cid="032", pt=50, r="1.7"))),
    "west_core.n3_eff": dict(
        uses=["f", "b", "pv", "pn"], ids=["PX1-P-104", "PX1-P-105", "PX1-P-106", "USC1-POWER-032"],
        f={"low": "1.5", "central": "round(f / b / (pv / pn) * 10) / 10", "high": "f / b"},
        cap="the low end (1.5) is a judgement and the Rubin rack's power is one integrator's figure",
        why=("Compute per kW of the 3nm generation (Rubin) against B300: compute 17.5 / 5 = 3.5x a GPU (NVIDIA, PX1-P-105 / -104; "
             "dense) at a rack power of 227 kW for a Vera Rubin NVL72 (Lenovo's product guide, MaxP, PX1-P-106) against the model's own "
             "GB300 NVL72 base, NVIDIA's 142 kW (USC1-POWER-032, the base of west_core.kw_per_b300e), 1.60x: 3.5 / (227 / 142) = 2.19, "
             "2.2 to one decimal, the old central. D-RS-PX1-03's 2.08 divided by Lenovo's 135 kW (PX1-P-107, a duplicate of "
             "USC1-POWER-033) while the model's kW per B300e rests on 142: the model's Rubin rack was then 142 x 3.5 / 2.08 = 239 kW, "
             "5% above Lenovo's 227. One GB300 base in both rows now. High 3.5 = the compute ratio itself; low 1.5 kept (judgement). "
             "Central unchanged from before lane PX1 (2.2), now computed on primary specifications; grade C.")),
}

p = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
names = {k: float(v[1]) for k, v in I.items()}
for r in rows:
    s = SPEC.get(r["param_id"])
    if not s:
        continue
    old = json.loads(r["args"] or "{}")
    vals = [fmt(formula_value(s["f"][k], names)) if k in s["f"] else "" for k in ("low", "central", "high")]
    args = {"inputs": {k: I[k] for k in s["uses"]}, "formula": s["f"], "value_low": vals[0], "value_central": vals[1],
            "value_high": vals[2], "grade_cap": {"grade": "C", "reason": s["cap"]}}
    if r["param_id"] == "west_core.n3_eff":
        args["prior"] = ["1.5", "2.2", "3.5"]
    m = re.search(r"\[before lane PX1: .*\]$", r["reason"], flags=re.S)
    before = m.group(0) if m else ""
    if "geo" in s:
        print("  geometry at yield 0.5:", formula_value(s["geo"], names))
    print(r["param_id"], [old.get("value_low"), old.get("value_central"), old.get("value_high")], "->", vals)
    r["method"], r["function"], r["evidence_ids"] = "transformation", "pipeline.derivations.methods:computed", ";".join(s["ids"])
    r["args"] = json.dumps(args, ensure_ascii=False)
    r["reason"] = (f"[{TAG}] {s['why']} (D-RS-PX1-03 had {old.get('value_low', '')} | {old.get('value_central')} | "
                   f"{old.get('value_high', '')}.) {before}")
if "--dry-run" not in sys.argv:
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
