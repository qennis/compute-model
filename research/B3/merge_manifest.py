"""Lane B3: merge the fetch records of the sources this lane archived (raw/sources/<id>/fetch.json in this worktree) into
raw/manifests/sources.csv, keeping every row already listed. pipeline.raw.manifest rebuilds the file from the local raw/sources/,
which in a worktree holds only this lane's sources, so it would drop the rest.

Usage: python research/B3/merge_manifest.py
"""
from __future__ import annotations

import csv
import os
import shutil
import tempfile
from pathlib import Path

import pipeline.raw.manifest as M

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "raw" / "sources").mkdir(parents=True)
    (tmp / "raw" / "manifests").mkdir(parents=True)
    for d in (ROOT / "raw" / "sources").iterdir():
        os.symlink(d, tmp / "raw" / "sources" / d.name)
    M.ROOT = tmp
    keep = M.write_captures
    M.write_captures = lambda *a, **k: []
    try:
        M.main()
    finally:
        M.write_captures, M.ROOT = keep, ROOT
    new = {r["source_id"]: r for r in csv.DictReader(open(tmp / "raw" / "manifests" / "sources.csv"))}
    out = ROOT / "raw" / "manifests" / "sources.csv"
    old = list(csv.DictReader(open(out)))
    ids = {r["source_id"] for r in old}
    add = [r for k, r in new.items() if k not in ids]
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=M.COLUMNS)
        w.writeheader()
        w.writerows(sorted(old + add, key=lambda r: r["source_id"]))
    shutil.rmtree(tmp)
    print(len(add), "sources added;", len(new) - len(add), "already listed (kept as they were)")


if __name__ == "__main__":
    main()
