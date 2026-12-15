"""Lane PX2c (D-RS-PX2C-01): applies items 1-3 to evidence/tables/derivations.csv and parameter_rows.csv. Run once from the
repository root after ingesting research/PX2C/claims_px2c.csv (python -m pipeline.evidence.ingest ... --collection PX2C).
- litho_cn.vintage.2021-24: read PX2C-D-OWN-<y> (totals at their inputs' precision), superseding PX2-D-OWN28-<y>;
- every derivation citing a row whose Table 7 / Table 8 locator was corrected is re-pointed to its -l1 successor (ids only);
- litho.N_W0: re-pointed to PX2C-D-NW0-CTSFIX3 and PX2C-D-NW0-4 (its values do not change)."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
TAG = "[lane PX2c, D-RS-PX2C-01, 2026-12-06: "
LOC = ["PT-P-102", "PT-P-110", "PT-P-111", "PT-P-118", "PX2-SC-DRY-2022", "PX2-SC-DRY-2023", "PX2-SC-DRY-2024", "PX2-SC-ALL-2022",
       "PX2-SC-ALL-2023", "PX2-SC-ALL-2024"]
REP = {i: f"{i}-l1" for i in LOC}
REP.update({f"PX2-D-OWN28-{y}": f"PX2C-D-OWN-{y}" for y in ("2021", "2022", "2023", "2024")})
REP.update({"PX2-D-NW0-CTSFIX2": "PX2C-D-NW0-CTSFIX3", "PX2-D-NW0-3": "PX2C-D-NW0-4"})
for k, v in REP.items():
    assert v in ev, v
pat = re.compile(r"(?<![\w-])(" + "|".join(re.escape(k) for k in sorted(REP, key=len, reverse=True)) + r")(?![\w-])")


def repoint(s: str) -> tuple[str, list]:
    hit = []
    def f(m):
        hit.append(m.group(1))
        return REP[m.group(1)]
    return pat.sub(f, s), hit


done = {}
for r in rows:
    p = r["param_id"]
    a = json.loads(r["args"])
    if p.startswith("litho_cn.vintage.") and p[-4:] in ("2021", "2022", "2023", "2024"):
        y = p[-4:]
        e = ev[f"PX2C-D-OWN-{y}"]
        before = (a["value_low"], a["value_central"], a["value_high"])
        a.update({"inputs": {"n": [e["evidence_id"], e["value"]], "l": [e["evidence_id"], e["low"]], "h": [e["evidence_id"], e["high"]]},
                  "formula": {"central": "n", "low": "l", "high": "h"},
                  "value_low": e["low"], "value_central": e["value"], "value_high": e["high"]})
        a["move_basis"]["evidence_ids"] = [e["evidence_id"]] + e["depends_on"].split(";")
        r["args"] = json.dumps(a)
        r["evidence_ids"], _ = repoint(r["evidence_ids"])
        r["reason"] += (f" {TAG}{before[0] or '-'}|{before[1]}|{before[2] or '-'} -> {e['low']}|{e['value']}|{e['high']}: the total carried at its "
                        f"inputs' precision (20-F unit counts exact, Table 8 shares whole percents +/- 0.5 point, the FY2021 chart reading +/- 1 "
                        f"unit), the Table 28 subtraction unchanged; one decimal, ends rounded outward. {e['derivation']} ({e['evidence_id']}, C; "
                        f"supersedes PX2-D-OWN28-{y}). Locators: Table 8 is printed p. 30 (PDF p. 31), Table 7 printed p. 29 (PDF p. 30); the "
                        f"cited rows re-pointed to their -l1 successors.]")
        done[p] = (before, (e["low"], e["value"], e["high"]))
        continue
    new_ids, h1 = repoint(r["evidence_ids"])
    new_args, h2 = repoint(r["args"])
    if not (h1 or h2):
        continue
    r["evidence_ids"], r["args"] = new_ids, new_args
    hits = sorted(set(h1 + h2))
    if p == "litho.N_W0":
        r["reason"] += (f" {TAG}values unchanged (325 | 383 | 445). Re-pointed: PX2C-D-NW0-CTSFIX3 (C, supersedes CTSFIX2: 2021-24 at their inputs' "
                        f"precision, 383.4 (376.8-392.4)), PX2C-D-OWN-2021..2024, and PX2C-D-NW0-4 (C, supersedes PX2-D-NW0-3: the lane's bracket "
                        f"with 2022's owner share 0.90 / 0.95 / 1.00 on the Table 28 basis in place of Table 37's 0.77 low: 331 | 377 | 444, was "
                        f"328 | 377 | 444); both inside 325-445. Locator successors: {', '.join(REP[h] for h in hits if h in LOC)}.]")
    else:
        r["reason"] += (f" {TAG}evidence re-pointed to locator-corrected successors (Table 8 printed p. 30, Table 7 printed p. 29; quote, value "
                        f"and grade unchanged): {', '.join(h + ' -> ' + REP[h] for h in hits)}. Values unchanged.]")
    done[p] = ("repointed", hits)
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
P = ROOT / "evidence/tables/parameter_rows.csv"
pr = list(csv.DictReader(open(P, newline="")))
pc = list(pr[0].keys())
for r in pr:
    if r["context"] == "main" and r["param_id"] in done and done[r["param_id"]][0] != "repointed":
        b, n = done[r["param_id"]]
        r["note"] += (f" [lane PX2c, D-RS-PX2C-01: {'|'.join(b)} -> {'|'.join(n)}: the total at its inputs' precision (Table 8's whole "
                      f"percents, the FY2021 chart's +/- 1 unit), PX2C-D-OWN.]")
with open(P, "w", newline="") as fh:
    w = csv.DictWriter(fh, pc, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(pr)
for k, v in done.items():
    print(k, v)
