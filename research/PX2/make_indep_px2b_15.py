"""Writes research/PX2/indep_px2b_15.csv (lane PX2b, D-RS-PX2-15): the five rows re-based on CTS Table 28, which
research/PX2/make_independence.py puts after indep_px2b.csv (the later file wins). Old values are the base's (3ca1e868). Run from the
repository root after make_indep_px2b.py."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
prev = {r["param_id"]: r for r in csv.DictReader(open(ROOT / "research/PX2/indep_px2b.csv", newline=""))}
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
cols = list(next(iter(prev.values())).keys())
TOT = {"2021": "16.0 (Table 7 chart, measured, PT-P-118, B; no Table 8 share for FY2021)", "2022": "81 x 0.26 = 21.06 (PT-P-109 x PT-P-110, A)",
       "2023": "125 x 0.45 = 56.25 (PT-P-112 x PT-P-111, A)", "2024": "129 x 0.70 = 90.3 (PT-P-112 x PT-P-102, A)"}
IDS = {"2021": "PT-P-118 (B)", "2022": "PT-P-109, PT-P-110 (A)", "2023": "PT-P-112, PT-P-111 (A)", "2024": "PT-P-112, PT-P-102 (A)"}
OLD37 = {"2021": "12.4", "2022": "17", "2023": "54.2", "2024": "85.3"}
out = []
for y in TOT:
    k = f"litho_cn.vintage.{y}"
    r = dict(prev[k])
    e = ev[f"PX2-D-OWN28-{y}"]
    r.update(our_low=e["low"], our_central=e["value"], our_high=e["high"],
             primary_evidence_ids=f"{IDS[y]} (totals); PX2-SC-SCOPE-1..3 (scope, A); PX2-D-OWN28-{y} (C); PX2-CTS28-001..003 (CTS Table 28 province rows, C)",
             method=(f"Total {TOT[y]} less Shaanxi + Liaoning + j x Jiangsu immersion-priced imports (CTS Table 28; central P50s, j 0.85; "
                     "low end = total - (P90s, j 1.00); high end = total)"),
             diff_and_why=(f"{r['old_central']} -> {e['value']}" + (f" ({e['low']}-{e['high']})" if e['low'] != e['high'] else "") +
                           f" (D-RS-PX2-15; was {OLD37[y]} on Table 37 in D-RS-PX2-09..12). The committee's series is all of China (PX2-SC-SCOPE-1..3); "
                           f"the multinational provinces' immersion-priced imports that year per CTS Table 28: {e['quote'].split('; subtraction')[0].split('; ', 1)[1]}; "
                           f"subtraction {e['quote'].split('subtraction ')[1]}. Table 28 is CTS's price-based split (C), so CTS is one input. Jiangsu includes Hua "
                           "Hong Wuxi (Chinese-owned), allowed for by j. Customs years are not ASML's fiscal years; 3 of 22 NXT:2050i are unassigned in CTS "
                           "Table 27. One convention (Chinese-owned) for the family."))
    out.append(r)
r = dict(prev["litho.N_W0"])
c = ev["PX2-D-NW0-CTSFIX2"]
r.update(cts_ifp_value="343 (312-383) at 2026Q1, Chinese-owned (PT-CTS-101); 336.4 with 2021-24 on the Table 28 basis",
         primary_evidence_ids=r["primary_evidence_ids"].replace("PX2-D-OWN-2021..2024, PX2-D-NW0-CTSFIX (C)", "PX2-D-OWN28-2021..2024, PX2-D-NW0-CTSFIX2 (C)"),
         method=r["method"].split(". Central:")[0] + ". Central: CTS's 343 with its 2021-24 (184) swapped for the Chinese-owned Table 28 basis (177.36) + 47",
         diff_and_why=(f"325|390|445 -> 325|383|445 (D-RS-PX2-15, superseding D-RS-PX2-13's 375): 343 - 184 + 177.36 + 47 = {c['value']} ({c['low']}-{c['high']}). "
                       "Our bracket 328 | 377 | 444 (PX2-D-NW0-3) is inside; own-central pin 383 vs 377. Ends kept. CTS still sets the central."))
out.append(r)
with open(ROOT / "research/PX2/indep_px2b_15.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, cols)
    w.writeheader()
    w.writerows(out)
print(len(out))
