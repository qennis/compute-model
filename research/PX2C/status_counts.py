"""Lane PX2c: status counts counted from the CTS_INDEPENDENCE_px*.csv files. Usage: python research/PX2C/status_counts.py <label>
Appends one row per (file, status) to validation/restructure/px2c/px2c_status_counts.csv."""
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
label = sys.argv[1]
out = ROOT / "validation/restructure/px2c/px2c_status_counts.csv"
rows = [r for r in csv.DictReader(open(out))] if out.exists() else []
rows = [r for r in rows if r["when"] != label]
tot = Counter()
for f in sorted((ROOT / "validation/restructure/px").glob("CTS_INDEPENDENCE_px*.csv")):
    c = Counter(r["status"] for r in csv.DictReader(open(f, newline="")))
    tot.update(c)
    for s, n in sorted(c.items()):
        rows.append(dict(when=label, file=f.name, status=s, n=n))
for s, n in sorted(tot.items()):
    rows.append(dict(when=label, file="all px files", status=s, n=n))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, ["when", "file", "status", "n"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for r in rows:
    if r["when"] == label:
        print(r)
