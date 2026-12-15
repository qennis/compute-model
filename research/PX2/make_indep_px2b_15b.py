"""Writes research/PX2/indep_px2b_15b.csv (lane PX2b, D-RS-PX2-15b, Fable F-02 / F-04 / F-05): overrides for CTS_INDEPENDENCE_px2.csv,
read by make_independence.py after indep_px2b.csv and indep_px2b_15.csv. 2025 / 2026: the Chinese-owned cross-check on CTS Table 28
(was Table 37's value share); 2021-24: the scope wording corrected. No value, grade or status change. Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
latest = {}
for f in ("indep_px2b.csv", "indep_px2b_15.csv"):
    for r in csv.DictReader(open(ROOT / "research/PX2" / f, newline="")):
        latest[r["param_id"]] = r
cols = list(next(iter(latest.values())).keys())
F05 = (" [D-RS-PX2-15b, F-05: 'sales to PRC-based semiconductor facilities' (PX2-SC-SCOPE-1, printed p. 15) is the committee's wording for "
       "the toolmakers' revenue charts, not the Table 7 / 8 unit series ('to China' / 'to the PRC'); that the unit series cover all of China is "
       "our reading (SCOPE-2's 36% = ASML's China region; SCOPE-3's 'sales specific to China'), not the committee's words.]")
out = []
for y in ("2021", "2022", "2023", "2024"):
    r = dict(latest[f"litho_cn.vintage.{y}"]); r["diff_and_why"] = r["diff_and_why"].rstrip() + F05; out.append(r)
# 2025: route 94.6 (70.9-118.2) to China; Table 28 multinational take 0 (P50) / 1 (P90, Jiangsu x j 1.00)
r = dict(latest["litho_cn.vintage.2025"])
r.update(our_low="69.9", our_central="94.6", our_high="118.2",
         primary_evidence_ids=r["primary_evidence_ids"].replace("PX3-R-001..004 (province share, C)", "PX2-CTS28-001..003 (CTS Table 28 province rows, C)"),
         method="Customs route to China 94.6 (70.9-118.2) at ASML's own 2025 prices, less the multinational provinces' 2025 immersion-priced imports on CTS Table 28 (0; 0-1)",
         diff_and_why=r["diff_and_why"].rstrip() + " [D-RS-PX2-15b, F-02: the 0.972 above is Table 37's value share, the basis D-RS-PX2-15 replaced; on "
                      "Table 28 the multinational provinces took 0 (0-1) in 2025 (Jiangsu 0/0/1), so the Chinese-owned cross-check is about 94.6 "
                      "(69.9-118.2), not 92.0. F-04: the route is a cross-check, not an input; status cts_only_no_primary_found. Kept 94.]")
out.append(r)
r = dict(latest["litho_cn.vintage.2026"])
r.update(our_low="37.5", our_central="55.7", our_high="79.8",
         primary_evidence_ids=r["primary_evidence_ids"].replace("PX3-R-001..004 (province share, C)", "PX2-CTS28-001..003 (CTS Table 28 province rows, C)"),
         method="Customs route to China 55.7 (37.5-79.8) at ASML's own 2026 quarterly prices, less the multinational provinces' 2026Q1 immersion-priced imports on CTS Table 28 (0)",
         diff_and_why=r["diff_and_why"].rstrip() + " [D-RS-PX2-15b, F-02: the 0.968 above is Table 37's value share, the basis D-RS-PX2-15 replaced; on "
                      "Table 28 the multinational provinces took 0 in 2026Q1, so the Chinese-owned cross-check is about 55.7 (37.5-79.8), not 53.9. Kept 58.]")
out.append(r)
with open(ROOT / "research/PX2/indep_px2b_15b.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out))
