"""Compare rebuilt outputs with the shipped ones, cell by cell.

usage:
  python tools/compare_outputs.py numbers NEW.csv REF.csv [-v]            # ARTICLE_NUMBERS-style tables, by key
  python tools/compare_outputs.py data NEW_DIR REF_DIR [--skip A17] [-v]  # every <fig>_data.csv in REF_DIR, row by row
  python tools/compare_outputs.py lanes NEW_DIR REF_DIR [-v]              # every CSV under REF_DIR (the figure lanes' run outputs)

A cell is equal when both parse as numbers and are equal exactly (NaN equals NaN), or when the two strings are equal. Every
column counts, except the label columns that name a run, a build, a source or a status (LABELS below): their differences
are printed as notes, after the run labels that name a build are normalised (grid-YYYYMMDD-<sha> -> grid-<run>). Exit status
1 if any other cell differs, or a key / row / file is missing."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

RUN = re.compile(r"grid-\d{8}[a-z]?-[0-9a-z.]+")
LABELS = {"run_id", "run id", "source_column", "source column", "status", "source", "git_head", "build"}
VERBOSE = False


def _eq(a: str, b: str) -> bool:
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    return x == y or (x != x and y != y)


def cmp_frames(new: pd.DataFrame, ref: pd.DataFrame, label: str, keys=None) -> tuple[list[str], list[str]]:
    bad, notes = [], []
    if list(new.columns) != list(ref.columns):
        notes.append(f"{label}: columns differ: {sorted(set(new.columns) ^ set(ref.columns))}")
    if len(new) != len(ref):
        bad.append(f"{label}: {len(new)} rows vs {len(ref)}")
        return bad, notes
    for c in ref.columns:
        if c not in new:
            bad.append(f"{label}: column {c} missing")
            continue
        a, b = new[c].astype(str).tolist(), ref[c].astype(str).tolist()
        if c in LABELS:
            a = [RUN.sub("grid-<run>", x) for x in a]
            b = [RUN.sub("grid-<run>", x) for x in b]
        d = [i for i in range(len(a)) if not _eq(a[i], b[i])]
        if d:
            who = (lambda i: keys[i]) if keys is not None else (lambda i: f"row {i}")
            msg = f"{label}: {c}: {len(d)} cell(s) differ (first: {who(d[0])}: {a[d[0]][:80]!r} vs {b[d[0]][:80]!r})"
            (notes if c in LABELS else bad).append(msg)
            if VERBOSE and c not in LABELS:
                for i in d:
                    print(f"   {who(i)} {c}: {a[i][:120]!r} vs {b[i][:120]!r}")
    return bad, notes


def numbers(new_p: str, ref_p: str) -> int:
    new = pd.read_csv(new_p, dtype=str, keep_default_na=False)
    ref = pd.read_csv(ref_p, dtype=str, keep_default_na=False)
    bad, notes = [], []
    miss = sorted(set(ref.key) - set(new.key))
    extra = sorted(set(new.key) - set(ref.key))
    if miss:
        bad.append(f"{len(miss)} key(s) missing: {miss[:20]}")
    if extra:
        notes.append(f"{len(extra)} extra key(s): {extra[:20]}")
    common = [k for k in ref.key if k in set(new.key)]
    n = new.drop_duplicates("key").set_index("key").loc[common].reset_index()
    r = ref.drop_duplicates("key").set_index("key").loc[common].reset_index()
    cols = [c for c in r.columns if c in n.columns]
    b2, n2 = cmp_frames(n[cols], r[cols], Path(new_p).name, keys=common)
    bad += b2
    notes += n2
    for x in notes:
        print("note:", x)
    for x in bad:
        print("DIFF:", x)
    print(f"{len(common)} of {len(ref)} keys compared: {'identical' if not bad else 'DIFFERENT'}")
    return 1 if bad else 0


def data(new_d: str, ref_d: str, skip: set[str]) -> int:
    nbad = 0
    for rf in sorted(Path(ref_d).glob("*_data.csv")):
        fig = rf.name[: -len("_data.csv")]
        if fig in skip:
            print(f"{rf.name}: skipped")
            continue
        nf = Path(new_d) / rf.name
        if not nf.exists():
            print(f"DIFF: {rf.name}: not rebuilt")
            nbad += 1
            continue
        a = pd.read_csv(nf, dtype=str, keep_default_na=False)
        b = pd.read_csv(rf, dtype=str, keep_default_na=False)
        bad, notes = cmp_frames(a, b, rf.name)
        for x in notes:
            print("note:", x)
        for x in bad:
            print("DIFF:", x)
        print(f"{rf.name}: {'identical' if not bad else 'DIFFERENT'}")
        nbad += bool(bad)
    print(f"figure data: {nbad} file(s) differ")
    return 1 if nbad else 0


def lanes(new_d: str, ref_d: str) -> int:
    nbad = 0
    for rf in sorted(Path(ref_d).rglob("*.csv")):
        rel = rf.relative_to(ref_d)
        nf = Path(new_d) / rel
        if not nf.exists():
            print(f"DIFF: {rel}: not rebuilt")
            nbad += 1
            continue
        bad, notes = cmp_frames(pd.read_csv(nf, dtype=str, keep_default_na=False), pd.read_csv(rf, dtype=str, keep_default_na=False), str(rel))
        for x in notes:
            print("note:", x)
        for x in bad:
            print("DIFF:", x)
        print(f"{rel}: {'identical' if not bad else 'DIFFERENT'}")
        nbad += bool(bad)
    print(f"figure-lane runs: {nbad} file(s) differ")
    return 1 if nbad else 0


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if "-v" in args:
        VERBOSE = True
        args.remove("-v")
    skip = set()
    if "--skip" in args:
        i = args.index("--skip")
        skip = set(args[i + 1].split(","))
        args = args[:i] + args[i + 2 :]
    sys.exit(numbers(*args) if cmd == "numbers" else lanes(*args) if cmd == "lanes" else data(*args, skip))
