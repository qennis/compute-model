"""The v2 entries' reproduction gate (D-RS-A2-03 / 04 / 05 / 06): the v2 library entries reproduce the snapshot, then the floor change is sized.

Every rv2_* entry of library/retaliations (status example) is planned (econ.west_econ.entries.plan), its states are run through the
entry point for seeds 1-5 x 2,000 draws (<= 4 processes), each run is compared array by array with its reference root and reduced to
the usd lines, and the entry's pooled year-1 output_va (the release pooling) is compared with MEMO_NUMBERS.csv (interim, sha256
0f848a8a...): loss.<state>.<Tc> and neither.<reading>.<Tc>, as printed (%.6g).
  --floor default   the entry point's default (step 1, commit 32d2c14: engine 891be2bc, floor 0.05; since D-RS-A2-06 the default is
                    0.02, so step 1 is re-run as --floor 0.05 on engine 38d1447b, same refs and memo check); refs runs_c_z10 and, for
                    C0_S4_policed_relabel_ev, runs_c_z10f_base005_relabel_ev, whose engine 38d1447b at 0.05 is 891be2bc byte for byte)
  --floor 0.02      step 2 (D438-z10g): refs runs_c_z10f_floor002; old -> new per entry against --old (step 1's per-draw file)
Writes --report (CSV) and --draws-out (npz: per entry, the per-draw usd lines; the grid reads it). Exit 1 on a failed check.
usage: PYTHONPATH=. .venv/bin/python -m econ.tests.check_a2_v2_repro --work <scratch> --report <csv> --draws-out <npz> [--floor 0.02 --old <npz>]
       [--ref-override STATE=ROOT,...] (D-RS-A2-07d)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np

from econ.west_econ import check_pins
from econ.west_econ import entries as E
from pipeline.paths import data_dir

D438 = data_dir() / "retal_v2_runs/d438"
MEMO = data_dir() / "retal_v2/validation/memo_interim/MEMO_NUMBERS.csv"
MEMO_SHA256 = "0f848a8aac6926385defa38684f6d62c2da97451634782115df530962f482cee"
NEITHER = {"strict", "strict_border", "leaky", "leaky_origin"}


def memo_id(entry: str) -> str:
    """The MEMO_NUMBERS.csv row id of an rv2_* entry (loss.<state>.<Tc> or neither.<reading>.<Tc>)."""
    body, tc = entry[len("rv2_") :].rsplit("_", 1)
    if body.startswith("neither_"):
        return f"neither.{body[len('neither_') :]}.{tc}"
    return f"loss.{body}.{tc}"


def main(argv=None) -> int:
    """Command line: run, compare and pool every rv2_* entry; write the report and the per-draw file."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--draws-out", required=True)
    ap.add_argument("--floor", default="default")
    ap.add_argument("--old", default=None, help="step 1's --draws-out (for old -> new)")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--ref-override", default="", help="D-RS-A2-07d: STATE=ROOT[,STATE=ROOT...]: these states' reference root")
    a = ap.parse_args(argv)
    seeds = tuple(int(s) for s in a.seeds.split(","))
    bad = check_pins()
    if bad:
        sys.exit("refused: " + "; ".join(bad))
    if hashlib.sha256(MEMO.read_bytes()).hexdigest() != MEMO_SHA256:
        sys.exit("refused: MEMO_NUMBERS.csv is not the interim table 0f848a8a")
    from library import load_library

    lib = load_library(ctx=E.context())
    ids = [i for i in lib.ids(kind="retaliation", status="example") if i.startswith("rv2_")]
    plans = {i: E.plan(lib, i) for i in ids}
    states = sorted({st for p in plans.values() for st, _ in p["terms"]})
    floor = None if a.floor == "default" else float(a.floor)
    if floor is None or floor == 0.05:
        refs = {st: D438 / "runs_c_z10" for st in states}
        refs["C0_S4_policed_relabel_ev"] = D438 / "runs_c_z10f_base005_relabel_ev"
    else:
        refs = {st: D438 / "runs_c_z10f_floor002" for st in states} if floor == 0.02 else {}
    for kv in filter(None, a.ref_override.split(",")):  # D-RS-A2-07d
        st, root = kv.split("=", 1)
        if st not in states:
            sys.exit(f"refused: --ref-override names {st}, not a state of the planned entries")
        refs[st] = Path(root).expanduser()
    reduced, cmp_rows = E.run_and_reduce(states, Path(a.work), floor, refs, seeds=seeds, jobs=a.jobs)
    memo = {r["id"]: r for r in csv.DictReader(open(MEMO, newline=""))}
    old = np.load(a.old) if a.old else None
    rows, store = [], {}
    for r in cmp_rows:
        rows.append(
            dict(
                check="arrays",
                entry="",
                state=r["state"],
                seed=r["seed"],
                Tc="",
                stat="",
                memo="",
                new=f"sector {r['sector_arrays']}, step {r['step_arrays']}",
                new_full="",
                old="",
                change_pct="",
                passed=r["identical"] if r["ref"] else "",
                detail=f"ref {r['ref']}; {r.get('detail', '')}",
            )
        )
    for i in ids:
        x = E.entry_draws(lib, i, reduced, seeds)
        for k, v in x.items():
            store[f"{i}|{k}"] = v
        y1 = x["output_va/year_1/ALL"]
        P = E.pooled(y1, len(seeds))
        m = memo.get(memo_id(i))
        ex = E.pooled(x["excluded_va/year_1/ALL"], len(seeds))["mean"]
        for stat in ("median", "q05", "q95", "mean"):
            v = P[stat]
            row = dict(
                check="pooled",
                entry=i,
                state="+".join(f"{st}@{'s' if not sh else '(s mod 5)+1'}" for st, sh in plans[i]["terms"]),
                seed=",".join(map(str, seeds)),
                Tc=plans[i]["tc"],
                stat=stat,
                memo=m[stat] if m else "",
                new=format(v, ".6g"),
                new_full=repr(v),
                old="",
                change_pct="",
                passed="",
                detail=f"memo {memo_id(i)}; output_va year 1, $M; excluded-line VA mean {ex:.6g}",
            )
            if floor is None or floor == 0.05:
                row["passed"] = bool(m) and format(v, ".6g") == m[stat]
            if old is not None:
                o = E.pooled(old[f"{i}|output_va/year_1/ALL"], len(seeds))[stat]
                row.update(old=repr(o), change_pct=(f"{100 * (v - o) / o:.4f}" if o else ("0" if v == o else "inf")))
                if stat == "mean":  # per draw: the floor can only lower a loss (D438-z10f proofs)
                    od = old[f"{i}|output_va/year_1/ALL"]
                    row["detail"] += f"; draws risen {int((y1 > od + 1e-9).sum())}, draws changed {int((y1 != od).sum())} of {len(y1)}"
            rows.append(row)
    np.savez_compressed(a.draws_out, **store)
    cols = ["check", "entry", "state", "seed", "Tc", "stat", "memo", "new", "new_full", "old", "change_pct", "passed", "detail"]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    with open(a.report, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    fails = [r for r in rows if r["passed"] is False]
    print(f"{len(rows)} rows, {len(fails)} failed; {a.report}")
    for r in fails[:40]:
        print("  FAIL", r["check"], r["entry"] or r["state"], r["seed"], r["Tc"], r["stat"], r["memo"], r["new"], r["detail"][:120])
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
