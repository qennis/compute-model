"""Lane FADEREACH, D-RS-FADE-06m item 1 (main's ruling): FADE-212-09-c2 supersedes -c1 and states its tier role: the basis of grid's
tier-F membership ('工件台精度标定', wafer-stage accuracy calibration, the same B-ad standard as dose), on the hewa.cn capture
(evkit C-25af365b0d8a60e8). Writes research/FADEEV2/claims_fadeev2_c4.csv. Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHA = "54fd098a01a5aa6b086f6abf5008efcedbef3c56279970b82278cc20f19e9e55"
r = next(x for x in csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2_c2.csv", encoding="utf-8")) if x["claim_id"] == "FADE-212-09-c1")
r = dict(r, claim_id="FADE-212-09-c2", supersedes="FADE-212-09-c1")
r["notes"] = ("Lane FADEREACH, D-RS-FADE-06 (note 212; Quinn's asml_calibration_who_can_run.md sections 1, 6, 7). B (one unnamed 12-inch "
              "foundry; mixed ASML / Nikon / KrF / i-line fleet): weak, as dose. Tier role (D-RS-FADE-06m, main's ruling): the BASIS of "
              "svc.scanner_q1 tier-F membership for row grid in research/FADEEV2/tier_map.csv ('工件台精度标定', wafer-stage accuracy "
              "calibration: a fab-run calibration that removes the stage residual left after the stability loop); the tier decides which "
              "rows svc.scanner_q1.reach_F.* reaches. It narrows no range and moves no central of its own. evkit capture "
              f"C-25af365b0d8a60e8. Capture (note 216): sourcing/captures_2026-12-06/54fd098a01a5aa6b.html, sha256 {SHA} (committed). "
              "Supersedes FADE-212-09-c1: its tier role stated.")
with open(ROOT / "research/FADEEV2/claims_fadeev2_c4.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(r))
    w.writeheader()
    w.writerow(r)
print("1 row")
