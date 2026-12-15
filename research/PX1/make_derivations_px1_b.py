"""Lane PX1 (D-RS-PX1-03): west_core.h100e_per_b300e, b300e_per_wafer.n4 / .n3 and n3_eff re-derived from NVIDIA's, ASML's and
Lenovo's specifications (research/PX1/claims_px1_b.csv), written into evidence/tables/derivations.csv (rows edited in place,
QUOTE_ALL). Formulas evaluated with the generator's formula_value, so the values written are what `computed` recomputes.
Run from the repository root after make_claims_px1_b.py and ingest: python research/PX1/make_derivations_px1_b.py [--dry-run]
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.derivations.methods import fmt, formula_value  # noqa: E402

TAG = "lane PX1, D-RS-PX1-03, 2026-12-05"
I = dict(b=["PX1-P-104", 5], h=["PT-P-002", 3958], f=["PX1-P-105", 17.5], w=["PX1-P-102", 26], l=["PX1-P-102", 33],
         D=["PX1-P-102", 300], d=["PX1-P-101", 2], pv=["PX1-P-106", 227], pg=["PX1-P-107", 135])
GOOD = "((3.14159265 * (D / 2 - 3) * (D / 2 - 3) / (w * l) - 3.14159265 * (D - 6) / 41.4246) * 0.85 / d)"
SPEC = {
    "west_core.h100e_per_b300e": dict(
        uses=["b", "h"], ids=["PX1-P-104", "PT-P-002", "PT-P-001"], f={"central": "b * 1000 / (h / 2)"}, cap=None,
        why=("NVIDIA's own dense FP8 figures (grade A): Blackwell Ultra 5 petaFLOPS dense (NVIDIA's technical blog, Table 2, PX1-P-104) "
             "and the H100 SXM 3,958 teraFLOPS with sparsity, 1,979 dense (PT-P-002): 5,000 / 1,979 = 2.52653 H100e per B300e. This "
             "settles D-RS-PT-04's caveat (the B300's dense FP8 was CTS's figure, not NVIDIA's): NVIDIA states it. GB300 NVL72's 720 "
             "sparse petaFLOPS / 72 (PT-P-001) agrees. Value unchanged; grade C -> A; CTS's 'about 2.5' (USC1-CTS-018) is a cross-check.")),
    "west_core.b300e_per_wafer.n4": dict(
        uses=["w", "l", "D", "d"], ids=["PX1-P-101", "PX1-P-102"], f={"central": f"round({GOOD})"},
        cap="the yield (0.85) and the 3 mm edge exclusion are a modeller's assumptions",
        why=("Wafer geometry from primary facts: a Blackwell GPU is two reticle-limited dies (NVIDIA, PX1-P-101) on TSMC 4NP; the reticle "
             "is ASML's 26 x 33 mm field on 300 mm wafers (PX1-P-102). Gross dies = pi r^2 / A - pi (2r) / sqrt(2A) with r = 147 mm "
             "(3 mm edge exclusion) and A = 858 mm2 (sqrt(1716) = 41.4246): 56.8; times a yield of 0.85 (assumption: a mature 4nm-class "
             "defect density near 0.1 per cm2 gives about 0.92 for an 858 mm2 die, less parametric and packaging losses), over 2 dies a "
             "GPU = 24.1, one B300e a B300 (PX1-P-104): 24. CTS's 24 (USC1-CTS-031, its own computation, die area 'about 800 mm2' "
             "unsourced) is reproduced: a cross-check. Value unchanged; diagnostic (implied wafers).")),
    "west_core.b300e_per_wafer.n3": dict(
        uses=["w", "l", "D", "d", "f", "b"], ids=["PX1-P-101", "PX1-P-102", "PX1-P-103", "PX1-P-104", "PX1-P-105"],
        f={"central": f"round({GOOD} * f / b)"}, cap="the yield (0.85) and the 3 mm edge exclusion are a modeller's assumptions",
        why=("As b300e_per_wafer.n4 for Rubin: two reticle-limited compute dies a GPU on TSMC N3P (NVIDIA's die disclosure as relayed, "
             "PX1-P-103), the same 26 x 33 mm field and yield assumption, 24.15 GPUs a wafer, each 17.5 / 5 = 3.5 B300e (NVIDIA's "
             "Rubin FP8 17.5 petaFLOPS, PX1-P-105, over Blackwell Ultra's 5, PX1-P-104): 84.5, rounded 85. CTS's 85 (USC1-CTS-032) is "
             "reproduced: a cross-check. Value unchanged; diagnostic.")),
    "west_core.n3_eff": dict(
        uses=["f", "b", "pv", "pg"], ids=["PX1-P-104", "PX1-P-105", "PX1-P-106", "PX1-P-107"],
        f={"low": "1.5", "central": "round(f / b / (pv / pg) * 100) / 100", "high": "f / b"},
        cap="the low end (1.5) is a modeller's judgement",
        why=("Compute per kW of the 3nm generation (Rubin) against B300, from primary specifications: compute 17.5 / 5 = 3.5x a GPU "
             "(NVIDIA, PX1-P-105 / -104) at a rack power of 227 kW for a Vera Rubin NVL72 (Lenovo's product guide, MaxP, PX1-P-106) "
             "against 135 kW TDP for a GB300 NVL72 (Lenovo, PX1-P-107), 1.68x: 3.5 / 1.68 = 2.08 (central; MaxQ's 187 kW gives 2.53). "
             "High 3.5 = the compute ratio itself (if power per GPU held, the old high, now computed); low 1.5 kept (a modest node "
             "step, judgement). Before: 1.5 | 2.2 | 3.5, the central a judgement on NVIDIA's announced NVL144 ratio (USC1-POWER-032, not "
             "ingested). Central moved on grade-A primaries.")),
}

p = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
names = {k: float(v[1]) for k, v in I.items()}
for r in rows:
    s = SPEC.get(r["param_id"])
    if not s:
        continue
    vals = [fmt(formula_value(s["f"][k], names)) if k in s["f"] else "" for k in ("low", "central", "high")]
    old = json.loads(r["args"] or "{}")
    prior = r["function"].split(":")[1]
    args = {"inputs": {k: I[k] for k in s["uses"]}, "formula": s["f"], "value_low": vals[0], "value_central": vals[1],
            "value_high": vals[2]}
    if r["param_id"] == "west_core.n3_eff":
        args["prior"] = ["1.5", "2.2", "3.5"]
        args["move_basis"] = {"evidence_ids": ["PX1-P-105", "PX1-P-104", "PX1-P-106", "PX1-P-107"],
                              "independent": "primaries: NVIDIA's own GPU specifications and Lenovo's product guides for both racks"}
    if s["cap"]:
        args["grade_cap"] = {"grade": "C", "reason": s["cap"]}
    print(r["param_id"], r["function"].split(":")[1], "->", vals, "prior args", prior)
    r["method"], r["function"], r["evidence_ids"] = "transformation", "pipeline.derivations.methods:computed", ";".join(s["ids"])
    r["args"] = json.dumps(args, ensure_ascii=False)
    r["reason"] = f"[{TAG}] {s['why']} [before lane PX1: {r['reason']}]"
if "--dry-run" not in sys.argv:
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
