"""Writes research/PX2/claims_derived.csv (lane PX2, D-RS-PX2-02): the lane's computed values that parameters read, each quoted from
research/PX2/fleet_derivation.csv (written by research/PX2/derive_fleet.py from the PX2-A / PX2-SC / PX2-FX / PX2-CU rows and PT-P-102/110/111).
Grade B: computed by the lane from grade-A/B primaries; the method (ASML's average prices to split customs value, k, the 2026Q4 pace,
the own shares) is the lane's and is stated in each row. Run from the repository root after derive_fleet.py."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "research/PX2/fleet_derivation.csv"
lines = F.read_text().splitlines()
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SPEC = {  # (period, route): (claim id, item, quantity, uncertainty, derivation text)
    ("2025", "C"): ("PX2-D-2025-C", "china.asml_arfi_imports.2025", "ASML ArF immersion scanners imported to China (all fabs), 2025, customs route calibrated",
                    "point", "n = k (V - N Pd) / (Pi - Pd): Dutch-origin units N and USD V (PX2-CU-NL-2025-U/-V), ASML's 2025 average prices by technology (PX2-A-AE/AI/DE/DU-2025 x PX2-FX-2025), k = 1.0114 = the Select Committee route over the customs route in 2022-24"),
    ("2026", "FY"): ("PX2-D-2026-FY", "china.asml_arfi_imports.2026", "ASML ArF immersion scanners imported to China (all fabs), 2026: Q1-Q3 by the customs route, Q4 at the Q1-Q3 mean (low / high: their min / max)",
                     "range stated", "sum of the customs route's 2026Q1-Q3 (PX2-CU-NL-2026Q1..Q3, 2025 prices, k) plus Q4 at the mean (min, max) of Q1-Q3"),
    ("2026Q2-Q4", "FY"): ("PX2-D-2026Q2Q4", "china.asml_arfi_imports.2026q2_q4", "ASML ArF immersion scanners imported to China (all fabs), 2026Q2-Q4 (Q4 at the Q1-Q3 mean)",
                          "range stated", "as PX2-D-2026-FY less 2026Q1"),
    ("N_W0", "chinese_owned"): ("PX2-D-NW0", "china.duvi_stock.chinese_owned.end2026", "ASML immersion scanners acquired by Chinese-owned fabs by end-2026 (the stock at 2027Q1), assembled from primaries x own shares",
                                "range stated", "sum over 2010-2026 of the to-China imports (routes S 2022-24, C, V 2015-17, R 2010-14) x the Chinese-owned share by period (pre-2019 0.25/0.40/0.55, 2019-21 0.55/0.70/0.90, 2022-26 0.90/0.95/1.00; the lane's judgement, no fab-level tool counts exist); no retirements"),
}
K = "PT-P-102;PT-P-110;PT-P-111;PX2-A-AI-2022;PX2-A-AI-2023;PX2-A-AI-2024"
P25 = "PX2-A-AI-2025;PX2-A-AE-2025;PX2-A-DU-2025;PX2-A-DE-2025;PX2-FX-2025"
Q26 = ";".join(f"PX2-CU-NL-2026Q{i}-{x}" for i in (1, 2, 3) for x in "UV")
DEP = {"PX2-D-2025-C": f"{P25};PX2-CU-NL-2025-U;PX2-CU-NL-2025-V;{K}", "PX2-D-2026-FY": f"{P25};{Q26};{K}", "PX2-D-2026Q2Q4": f"{P25};{Q26};{K}",
       "PX2-D-NW0": f"{P25};{K};PX2-D-2025-C;PX2-D-2026-FY;PX2-F-001;PX2-F-002;" + ";".join(f"PX2-CU-NL-{y}-V" for y in (2012, 2015, 2016, 2017, 2018, 2019, 2020, 2021))}
hdr = lines[0].split(",")
rows = []
for ln in lines[1:]:
    r = dict(zip(hdr, ln.split(",")))
    k = (r["period"], r["route"])
    if k not in SPEC:
        continue
    cid, item, qty, ut, der = SPEC[k]
    rows.append(dict(claim_id=cid, item=item, quantity=qty, value=float(r["value"]), low=r["low"], high=r["high"], unit="systems", uncertainty_type=ut,
                     as_of=r["period"], source_title="Lane PX2, research/PX2/fleet_derivation.csv (derive_fleet.py)", url="local:research/PX2/fleet_derivation.csv",
                     date="2026-12", page_or_figure=f"row {r['period']},{r['route']}", quote=ln, quote_en="", source_type="computed from primaries",
                     provenance="independent", grade="B", derivation=der, depends_on=DEP[cid],
                     verifier_status="unverified", verifier_notes="", supersedes="",
                     notes="'To China' includes the multinational fabs (an upper bound for Chinese-owned fabs), as litho_cn.vintage.2022-2024's computed values." if cid != "PX2-D-NW0" else
                     "Chinese-owned; at to-China for 2022-26 (the vintage rows' convention) the central is 400.5.", capture_id=""))
with open(ROOT / "research/PX2/claims_derived.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
print(len(rows))
