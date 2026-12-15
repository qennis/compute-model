"""Lane HYGIENE, D-RS-HYG-01c. Writes research/HYG/claims_hyg.csv (collection HYG): two sentences of Epoch's roadmap report
(S-9a1892b28d, capture C-e3975ec3dd4636fb, the source of RHBM2-013 / RVOL-009) that no evidence row quoted:
HYG-P-001, the 950DT's FP8 throughput (Epoch's basis for its 0.505 H100e a unit), and HYG-P-002, Epoch's 2026 Huawei total in H100e.
Run from the repository root: python research/HYG/make_claims_hyg.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/HYG/claims_hyg.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SRC = dict(source_title="Epoch AI, Will Huawei catch up to Nvidia by 2030? (Huawei's roadmap to 2031)",
           url="https://epoch.ai/publications/huaweis-roadmap-to-2031", date="2026-09-04", source_type="research report",
           provenance="independent", grade="B", verifier_status="unverified", verifier_notes="", supersedes="", quote_en="",
           capture_id="C-e3975ec3dd4636fb", low="", high="", derivation="")
rows = [
    dict(SRC, claim_id="HYG-P-001", quantity="Huawei Ascend 950DT dense FP8 throughput per chip (Epoch's statement)",
         item="ascend_950dt.fp8_pflops", value="1", unit="PFLOP/s", uncertainty_type="point", as_of="2026",
         page_or_figure="section on chip performance ('The Ascend chips significantly lag in both arithmetic performance and memory bandwidth')",
         quote="The Ascend 950DT delivers 1 PFLOP/s of FP8 performance, which is roughly half of the Nvidia H100",
         depends_on="",
         notes=("Epoch's basis for the 950DT's H100e a unit: 1 / 1.979 (H100 dense FP8) = 0.505, the figure PX1B-P-043 uses. The same "
                "report says the 950DT 'shares the same compute die as the 950PR'. Epoch's chip_types and timelines CSVs have no 950DT "
                "row; IFP (ROUT-003) prints the same 0.505. Huawei's shipped 950DT products list 0.80-0.919 PF FP8 a chip "
                "(Q4-4-021..023), below this headline. D-RS-HYG-01c item 1.")),
    dict(SRC, claim_id="HYG-P-002", quantity="Huawei Ascend production 2026 in H100e (Epoch's median)",
         item="epoch.huawei_h100e.2026", value="880000", unit="H100e", uncertainty_type="point (median)", as_of="2026",
         page_or_figure="section on compute production (H100-equivalents)",
         quote="Huawei’s estimated 2026 production of 1.5 million units translates to 880,000 H100-equivalents (H100e) of compute.",
         depends_on="RHBM2-013;RVOL-009",
         notes=("Units by chip (RHBM2-013 / RVOL-009: 750,000 950PR, 430,000 910C, 320,000 950DT) x (0.505, 0.788, 0.505) = 879,600 "
                "H100e; x (0.505, 0.76, 0.505) = 867,500: Epoch's published total is on the 910C's 0.788 basis (its 2026 timeline rows), "
                "not the chip spec 0.76 (Q4-4-001). D-RS-HYG-01c item 2.")),
]
with OUT.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", OUT)
