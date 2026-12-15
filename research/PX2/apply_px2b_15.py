"""Lane PX2b, D-RS-PX2-15: litho_cn.vintage.2021-24 and litho.N_W0 re-based on CTS Table 28 (immersion-priced imports by province) in
place of Table 37; parameter notes updated. Run once from the repository root after ingesting research/PX2/claims_px2b_15.csv."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
BASE = {"2021": "16", "2022": "21", "2023": "56", "2024": "90"}
T28 = ["PX2-CTS28-001", "PX2-CTS28-002", "PX2-CTS28-003"]
PROV = {"PX3-R-001", "PX3-R-002", "PX3-R-003", "PX3-R-004"}
TAG = "[lane PX2b, D-RS-PX2-15, 2026-12-06: "
done = {}
for r in rows:
    p = r["param_id"]
    y = p[-4:]
    if p in {f"litho_cn.vintage.{y_}" for y_ in BASE}:
        e = ev[f"PX2-D-OWN28-{y}"]
        a = json.loads(r["args"])
        prev = a["value_central"]
        rng = e["low"] != e["high"]
        inputs = {"n": [e["evidence_id"], e["value"]]}
        formula = {"central": "n"}
        if rng:
            inputs.update({"l": [e["evidence_id"], e["low"]], "h": [e["evidence_id"], e["high"]]})
            formula.update({"low": "l", "high": "h"})
        a.update({"inputs": inputs, "formula": formula, "value_low": e["low"] if rng else "", "value_central": e["value"],
                  "value_high": e["high"] if rng else "", "prior": ["", BASE[y], ""]})
        a["move_basis"]["evidence_ids"] = [e["evidence_id"]] + e["depends_on"].split(";")
        a["grade_cap"] = {"grade": "C", "reason": "the multinational subtraction is CTS Table 28's price-based split of customs into immersion-priced units by province (PX2-CTS28-001..003, C)"}
        r["args"] = json.dumps(a)
        ids = [i for i in r["evidence_ids"].split(";") if i not in PROV and i != f"PX2-D-OWN-{y}"] + [e["evidence_id"]] + T28
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        r["reason"] += (f" {TAG}{prev} -> {e['value']}{' (' + e['low'] + '-' + e['high'] + ')' if rng else ''}: the subtraction redone on the like-for-like "
                        f"basis, CTS Table 28 (immersion-priced imports by province) in place of Table 37 (value of all lithography, which carries the memory "
                        f"fabs' dry / KrF buying). {e['derivation']} (PX2-D-OWN28-{y}, C; supersedes PX2-D-OWN-{y}). Totals basis, every year: FY2022-24 "
                        f"Table 8 x ASML's 20-F ArFi units, FY2021 the Table 7 chart. Jiangsu includes Hua Hong Wuxi (Chinese-owned), allowed for by j; "
                        f"customs years are not ASML's fiscal years; 3 of 22 NXT:2050i unassigned in CTS Table 27.]")
        done[p] = (prev, e["value"], rng)
    elif p == "litho.N_W0":
        a = json.loads(r["args"])
        assert a["value_central"] == "375", a
        a["value_central"] = "383"
        r["args"] = json.dumps(a)
        ids = [i for i in r["evidence_ids"].split(";") if not i.startswith("PX2-D-OWN-") and i != "PX2-D-NW0-CTSFIX"]
        ids += ["PX2-D-NW0-CTSFIX2", "PX2-D-OWN28-2021", "PX2-D-OWN28-2022", "PX2-D-OWN28-2023", "PX2-D-OWN28-2024"]
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        c = ev["PX2-D-NW0-CTSFIX2"]
        r["reason"] += (f" {TAG}central 375 -> 383 (base 390): CTS's 343 with its 2021-24 Table 38 counts (184) swapped for the Chinese-owned counts on the "
                        f"Table 28 basis (177.36), + 47 = {c['value']} ({c['low']}-{c['high']}), PX2-D-NW0-CTSFIX2 (C, supersedes PX2-D-NW0-CTSFIX). Ends 325 | 445 kept.]")
        done[p] = ("375", "383", True)
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
P = ROOT / "evidence/tables/parameter_rows.csv"
pr = list(csv.DictReader(open(P, newline="")))
pc = list(pr[0].keys())
for r in pr:
    if r["context"] != "main":
        continue
    p = r["param_id"]
    if p in done and p.startswith("litho_cn"):
        e = ev[f"PX2-D-OWN28-{p[-4:]}"]
        r["note"] += (f" [lane PX2b, D-RS-PX2-15: {done[p][0]} -> {e['value']}{' (' + e['low'] + '-' + e['high'] + ')' if done[p][2] else ''}: "
                      "subtraction on CTS Table 28 (immersion-priced imports by province) in place of Table 37 (PX2-D-OWN28).]")
    elif p == "litho.N_W0":
        r["note"] += " [lane PX2b, D-RS-PX2-15: central 375 -> 383 (base 390), on the Table 28 basis (PX2-D-NW0-CTSFIX2).]"
with open(P, "w", newline="") as fh:
    w = csv.DictWriter(fh, pc, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(pr)
for k, v in done.items():
    print(k, v)
