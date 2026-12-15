"""Lane PX1b, D-RS-PX1B-04: west_core.cn_sales.2024-26 repointed to the superseding claims (F1 / F3, grade C) and cn_sales.2026's
high set from Epoch's full-year 2026 view (F2: PX1B-P-043) instead of H1 x 2. Edits evidence/tables/derivations.csv in place (three
rows); run generate --write afterwards. Run from the repository root: python research/PX1B/make_derivations_px1b_b.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence/tables/derivations.csv"
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline="", encoding="utf-8"))}
K = 1.35
REPOINT = {"west_core.cn_sales.2024": ("PX1B-P-040", "PX1B-P-040-g1"), "west_core.cn_sales.2025": ("PX1B-P-041", "PX1B-P-041-g1"),
           "west_core.cn_sales.2026": ("PX1B-P-042", "PX1B-P-043")}

rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
for r in rows:
    if r["param_id"] not in REPOINT:
        continue
    old, new = REPOINT[r["param_id"]]
    a = json.loads(r["args"])
    if a["inputs"]["e"][0] != old:
        raise SystemExit(f"{r['param_id']}: already repointed")
    e = float(ev[new]["value"])
    a["inputs"]["e"] = [new, e]
    a["formula"]["high"] = "max(s, round(e * k, -3))"
    hi = max(float(a["value_central"]), round(e * K, -3))
    a["value_high"] = f"{hi:g}"
    r["args"] = json.dumps(a, ensure_ascii=False)
    ids = r["evidence_ids"].split(";")
    ids = [new if i == old else i for i in ids]
    if r["param_id"].endswith("2026"):
        ids += ["PX1B-P-042-g1", "RHBM2-013", "RVOL-009", "ROUT-003"]
    r["evidence_ids"] = ";".join(dict.fromkeys(ids))
    if r["param_id"].endswith("2026"):
        r["reason"] += (
            f" [lane PX1b, D-RS-PX1B-04 (F2, F3), 2026-12-06: the high was H1 x 2 (461,000), a floor on Epoch's reading, not a high. Now "
            f"Epoch's full-year 2026 view (PX1B-P-043, C): its median 1.5M Ascend units by chip (750,000 950PR, 430,000 910C, 320,000 "
            f"950DT: RHBM2-013 / RVOL-009) x its H100e a chip (0.505 / 0.76 / 0.505: ROUT-003) / 2.52653 = 343,218 B300e, plus Cambricon "
            f"at its January-June CSV rows only (9,801; no full-year figure, an understatement of at most about 3% of the total), = "
            f"{e:,.0f}, x CTS's 1.35 = {hi:,.0f}. Widen-only, central kept. The Epoch claims are graded C (as Q4-1-002 / -004).]")
    else:
        r["reason"] += (f" [lane PX1b, D-RS-PX1B-04 (F3), 2026-12-06: repointed to {new} (the same sum, graded C as the house grades "
                        f"Epoch's Ascend rows, Q4-1-002 / -004); value unchanged.]")
    print(r["param_id"], a["value_low"], a["value_central"], a["value_high"], r["evidence_ids"])

with P.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
