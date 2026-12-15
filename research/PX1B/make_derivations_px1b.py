"""Lane PX1b, D-RS-PX1B-02: west_core.cn_sales.2024 / .2025 / .2026 widened upward to Epoch's Huawei + Cambricon reading on the row's
basis (x CTS's 1.35 for the other Chinese designers). The central stays CTS's (TrendForce via CTS): one B secondary cannot move a
central (CONVENTIONS.md section 2 (a), the single-quantity reading), but a source on the row's basis that lies outside the row widens it.
Edits evidence/tables/derivations.csv in place (the three rows only); run generate --write afterwards.
Run from the repository root: python research/PX1B/make_derivations_px1b.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence/tables/derivations.csv"
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline="", encoding="utf-8"))}
K = 1.35                                    # CTS's other-Chinese-designers multiplier (D1E-CTS-025, C)
ROWS = {  # param: (Epoch evidence id, months covered -> annual factor)
    "west_core.cn_sales.2024": ("PX1B-P-040", 1.0),
    "west_core.cn_sales.2025": ("PX1B-P-041", 1.0),
    "west_core.cn_sales.2026": ("PX1B-P-042", 2.0),   # Epoch's CSV holds H1 2026 only: x 2 (H2 = H1, a low reading for a rising series)
}

rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
done = []
for r in rows:
    if r["param_id"] not in ROWS:
        continue
    eid, f = ROWS[r["param_id"]]
    a = json.loads(r["args"])
    (sid, c), = a["inputs"].items() if len(a["inputs"]) == 1 else [(None, None)]
    if sid is None or a.get("value_high"):
        raise SystemExit(f"{r['param_id']}: already changed")
    e = float(ev[eid]["value"])
    hi = round(e * f * K, -3)
    a["inputs"] = {"s": a["inputs"]["s"], "e": [eid, e], "k": ["D1E-CTS-025", K]}
    a["formula"] = {"low": "s", "central": "s", "high": f"max(s, round(e * {f:g} * k, -3))"}
    a["value_low"], a["value_high"] = a["value_central"], f"{hi:g}"
    r["args"] = json.dumps(a, ensure_ascii=False)
    r["evidence_ids"] = ";".join([r["evidence_ids"], eid, "D1E-CTS-025", "D1E-CTS-027" if r["param_id"].endswith("2025") else
                                  ("D1E-CTS-024" if r["param_id"].endswith("2026") else "")]).strip(";")
    y = r["param_id"][-4:]
    r["reason"] += (
        f" [lane PX1b, D-RS-PX1B-02, 2026-12-06: widened upward, central kept. Epoch's Huawei + Cambricon {y}"
        f"{' (January-June, x 2)' if f == 2 else ''} {e * f:,.0f} B300e ({eid}, B; Cambricon's part rests on its filed units sold, "
        f"PX1B-P-030 / -031, A) x CTS's 1.35 for the other Chinese designers (D1E-CTS-025, C) = {hi:,.0f}, above CTS's "
        f"{float(a['value_central']):,.0f} (TrendForce's Huawei + Cambricon x 1.35). One B secondary cannot move the central (range "
        f"rule (a), single-quantity reading); a source on the row's basis outside the point widens it: low = central = "
        f"{float(a['value_central']):,.0f}, high {hi:,.0f} (before: the point alone). Huawei, about 95% of the Epoch figure, has no "
        f"primary (no filing gives Ascend units); Cambricon's filings give units, not B300e (chips and boards, all lines). "
        f"Basis: calendar year of sale, B300e (dense 8-bit / 5,000).]")
    done.append((r["param_id"], a["value_low"], a["value_central"], a["value_high"]))

with P.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for d in done:
    print(*d)
