"""Lane B2: carry a revised harvest_b2.csv into the registered rows (evidence/tables/derivations.csv: method, function, evidence ids,
args, reason; parameter_rows.csv: unit, note) for the repl.* parameters register_new created, keeping each row's place. Used for the
checker's fixes (CHECK_b2, e8cc941); every derivation is re-evaluated by pipeline.derivations.generate afterwards. The reason is
the harvest's own: register_new's generic suffix ("retaliation build S3 (D-HC-70)") did not describe this lane and is dropped."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
H = {r["param_id"]: r for r in csv.DictReader(open(Path(__file__).with_name("harvest_b2.csv"), newline=""))}


def sync(path: Path, fields: list[str]) -> int:
    with open(path, newline="") as fh:
        rd = csv.DictReader(fh)
        cols, rows = rd.fieldnames, list(rd)
    n = 0
    for r in rows:
        h = H.get(r["param_id"])
        if h:
            for f in fields:
                r[f] = h[f]
            n += 1
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return n


assert sync(ROOT / "evidence/tables/derivations.csv", ["method", "function", "evidence_ids", "args", "reason"]) == len(H)
assert sync(ROOT / "evidence/tables/parameter_rows.csv", ["unit", "note"]) == len(H)
print(len(H), "rows synced")
