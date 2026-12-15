"""Compare two GRID.csv files (plain or .gz) row by row on every column but the build labels (run_id, module_sha).

usage: python tools/compare_grid.py NEW REF [--list N]
Prints the number of rows compared and, per combo, the rows that differ. Numbers are compared as floats (exact); every other cell
as text. Exit status 1 if any row differs or the row keys do not line up."""

from __future__ import annotations

import csv
import gzip
import sys
from collections import Counter

LABELS = {"run_id", "module_sha"}


def rows(path):
    f = gzip.open(path, "rt", newline="") if path.endswith(".gz") else open(path, newline="")
    r = csv.reader(f)
    head = next(r)
    return head, r, f


def same(a: str, b: str) -> bool:
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    return x == y or (x != x and y != y)


def main(new, ref, show=10):
    hn, rn, fn = rows(new)
    hr, rr, fr = rows(ref)
    if hn != hr:
        print("header differs:", sorted(set(hn) ^ set(hr)))
        return 1
    idx = [i for i, c in enumerate(hn) if c not in LABELS]
    combo = hn.index("combo")
    n, bad, per = 0, 0, Counter()
    shown = 0
    for a, b in zip(rn, rr):
        n += 1
        if any(not same(a[i], b[i]) for i in idx):
            bad += 1
            per[b[combo]] += 1
            if shown < show:
                cols = [hn[i] for i in idx if not same(a[i], b[i])]
                print(f"  row {n}: {b[combo]} {'/'.join(b[i] for i in range(2, 10))}: {cols}")
                shown += 1
    tail_new, tail_ref = sum(1 for _ in rn), sum(1 for _ in rr)
    fn.close()
    fr.close()
    if tail_new or tail_ref:
        print(f"row counts differ: {n + tail_new} vs {n + tail_ref}")
        return 1
    print(f"GRID: {n} rows compared on {len(idx)} columns (run_id and module_sha are labels): {bad} differ")
    for c, k in per.most_common():
        print(f"  {c}: {k} rows")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    show = int(a[a.index("--list") + 1]) if "--list" in a else 10
    sys.exit(main(a[0], a[1], show))
