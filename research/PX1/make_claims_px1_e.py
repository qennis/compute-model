"""Lane PX1, D-RS-PX1-09 (the adversary round, restructure/adv-claims 0fdf297a). Writes two claims files:

research/PX1/claims_px1_e.csv (collection PX1; AC-08): NVIDIA's at-scale Rubin power from its Vera Rubin NVL72 page (capture
C-a27d8575e79d20c5, the page already cited for the 17.5 PFLOPS, PX1-P-105): 40K Rubin GPUs in 100 MW (PX1-P-240), 2.5 kW a GPU
(PX1-P-241, computed) and the compute per kW against the model's GB300 base it implies (PX1-P-242, computed: 2.76 if the 100 MW
is IT power, 3.51 if facility power). Disclosed in west_core.n3_eff; no value change.

research/PX1/regrade_claims_px1_b.csv (collection QAG; AC-09): PX1-P-211-g1 .. -218-g1 superseding the anchored price per B300e
rows, whose notes said 'NVIDIA's unit statements (A)'; those statements are B since D-RS-PX1-07 (PX1-P-201-g1 / -202-g1). Notes
only: values, quotes, derivation and grade unchanged.
Run from the repository root: python research/PX1/make_claims_px1_e.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline="", encoding="utf-8"))}


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", path)


# --- AC-08: NVIDIA's 40K Rubin GPUs in 100 MW --------------------------------------------------------------------------------
P105 = json.loads(ev["PX1-P-105"]["legacy_fields"])
PAGE = {k: P105[k] for k in ("source_title", "url", "date", "source_type", "provenance", "capture_id")}
CAVEAT = ("The page does not say whether the 100 MW is IT or facility power; MaxLPS is a power-managed operating point (footnote "
          "1: 'Specifications based on an at-scale AI factory using NVIDIA DSX with MaxLPS.'), not the rack's maximum.")
GPU_W = 100 * 1000 / 40000                               # kW of the factory a Rubin GPU
F, B = 17.5, 5.0                                         # dense FP8 PF: Rubin GPU (PX1-P-105), B300 (PX1-P-104)
IT_B300 = 142 / 72                                       # kW IT a GPU in the model's GB300 NVL72 base (USC1-POWER-032)
FAC_B300 = 2.51                                          # west_core.kw_per_b300e central, facility kW a B300e
LO = round((F / GPU_W) / (B / IT_B300), 2)               # 100 MW read as IT power
HI = round((F / GPU_W) / (B / FAC_B300), 2)              # 100 MW read as facility power
MAXQ = round(F / (187 / 72) / (B / IT_B300), 2)          # Lenovo's MaxQ rack (PX1-P-106's notes) on the same base
new = [
    dict(PAGE, claim_id="PX1-P-240", quantity="Rubin GPUs in a 100 MW NVIDIA Vera Rubin NVL72-based AI factory (NVIDIA DSX with MaxLPS)",
         item="nvidia.rubin_gpus_per_100mw", value="40000", low="", high="", unit="GPUs", uncertainty_type="point", as_of="2026",
         page_or_figure="Specifications: '100 MW AI Factory Specifications' and the NVL72 table's row 'GPUs in 100 MW'",
         quote="GPUs in 100 MW¹ 40K GPUs", quote_en="", grade="A", derivation="", depends_on="", verifier_status="unverified",
         verifier_notes="", supersedes="",
         notes=("NVIDIA's own at-scale figure, on the page lane PX1 cites for the Rubin GPU's 17.5 dense FP8 PFLOPS (PX1-P-105). The "
                "same page: 'AI Factory Size Configuration 40K NVIDIA Rubin GPUs with MaxLPS' and FP8/FP6 training '700 EFLOPS' "
                "for the factory (700 / 40K = 17.5 PF a GPU, PX1-P-105's figure). " + CAVEAT + " Read for the adversary round "
                "(AC-08, D-RS-PX1-09).")),
    dict(PAGE, claim_id="PX1-P-241", quantity="Factory power per Rubin GPU at NVIDIA's at-scale configuration (kW)",
         item="nvidia.rubin_kw_per_gpu_at_scale", value=f"{GPU_W:g}", low="", high="", unit="kW", uncertainty_type="point", as_of="2026",
         page_or_figure="Specifications, row 'GPUs in 100 MW'", quote="GPUs in 100 MW¹ 40K GPUs", quote_en="", grade="A",
         derivation="100 MW x 1,000 / 40,000 GPUs", depends_on="PX1-P-240", verifier_status="unverified", verifier_notes="",
         supersedes="", notes="Arithmetic on PX1-P-240. " + CAVEAT),
    dict(PAGE, claim_id="PX1-P-242", quantity="Compute per kW of a Rubin GPU over a B300 implied by NVIDIA's 40K GPUs in 100 MW (ratio)",
         item="west_core.n3_eff.implied_at_scale", value=f"{LO:g}", low=f"{LO:g}", high=f"{HI:g}", unit="ratio",
         uncertainty_type="range", as_of="2026", page_or_figure="Specifications, row 'GPUs in 100 MW'",
         quote="GPUs in 100 MW¹ 40K GPUs", quote_en="", grade="B",
         derivation=(f"(17.5 PF / {GPU_W:g} kW) / (5 PF / kW a B300): low with the 100 MW read as IT power against the model's GB300 "
                     f"NVL72 base 142 kW / 72 = {IT_B300:.3f} kW IT a GPU (USC1-POWER-032) = {LO:g}; high with it read as facility "
                     f"power against west_core.kw_per_b300e's central {FAC_B300} kW = {HI:g}"),
         depends_on="PX1-P-241;PX1-P-105;PX1-P-104;USC1-POWER-032", verifier_status="unverified", verifier_notes="", supersedes="",
         notes=(f"Graded B, not A: the inputs are NVIDIA's (A), but the page leaves the basis of the 100 MW unstated, so the reading "
                f"is a range across the two bases, not a point. For comparison, Lenovo's MaxQ rack (187 kW, PX1-P-106's notes) on the "
                f"same base gives {MAXQ:g}; west_core.n3_eff's central 2.2 compares maximum rack power with maximum rack power "
                f"(Lenovo's MaxP 227 kW against NVIDIA's 142 kW). " + CAVEAT)),
]
write(ROOT / "research/PX1/claims_px1_e.csv", new)

# --- AC-09: the anchored price rows' notes ------------------------------------------------------------------------------------
OLD = "So the units rest on NVIDIA's revenue (A) and NVIDIA's unit statements (A);"
NEW = ("So the units rest on NVIDIA's revenue (A) and NVIDIA's unit statements (B since D-RS-PX1-07: the keynotes are read through "
       "Investing.com's machine transcript, a relay; PX1-P-201-g1 / -202-g1);")
rows = []
for n in range(211, 219):
    i = f"PX1-P-{n}"
    c = json.loads(ev[i]["legacy_fields"])
    assert OLD in c["notes"], i
    r = {k: c.get(k, "") for k in COLS}
    r.update(claim_id=i + "-g1", supersedes=i, verifier_status="", verifier_notes="",
             notes=(f"Corrects {i}: notes only, 'NVIDIA's unit statements (A)' -> (B) (lane PX1, D-RS-PX1-09, adversary AC-09); "
                    f"values, quote, derivation and grade unchanged. Notes of {i}, corrected: " + c["notes"].replace(OLD, NEW)))
    rows.append(r)
write(ROOT / "research/PX1/regrade_claims_px1_b.csv", rows)
