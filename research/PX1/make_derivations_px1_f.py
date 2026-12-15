"""Lane PX1 (D-RS-PX1-08): west_core.sales.<y> list their USD -> B300e conversion row (PX1-P-230..-235, chip / year, in the
parameter's dimension) first among their evidence ids, and say so in the reason. Formulas and values unchanged.
Run from the repository root: python research/PX1/make_derivations_px1_f.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
for r in rows:
    pid = r["param_id"]
    if not pid.startswith("west_core.sales.") or pid == "west_core.sales_scale":
        continue
    y = int(pid.rsplit(".", 1)[1])
    conv = f"PX1-P-{230 + y - 2022}"
    ids = [i for i in r["evidence_ids"].split(";") if i and i != conv]
    r["evidence_ids"] = ";".join([conv] + ids)
    if "D-RS-PX1-08" not in r["reason"]:
        r["reason"] += (f" [lane PX1, D-RS-PX1-08] Units: the value changes dimension from USD (NVIDIA's filed compute revenue, "
                        f"1e6 USD) to B300e a year through NVIDIA's compute revenue per B300e (USD per B300e); that conversion step is "
                        f"recorded as {conv} (NVIDIA's B300e sold in {y}, chip / year, listed first), to which the formula adds the "
                        f"other designers.")
    print(pid, r["evidence_ids"][:60])
with open(P, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
