"""Reproduction gate for econ.west_econ: the entry point must reproduce the release C runs byte for byte.

For every state x seed (default: the 7 states of runs_c_z10 x seeds 1-5 x 2,000 draws) it runs
  python -m econ.west_econ --state <st> --draws 2000 --seed <s> --out <work>/seed<s>/<st>
(at most --jobs processes at once) and checks
  (1) arrays: every array of V2_SECTORS_DRAWS_LINESUB-sub.npz (the block and line arrays of every Tc, line and window, and the
      label arrays) equals runs_c_z10's same file: same keys, dtype, shape and bytes. V2_STEP_DRAWS_LINESUB-sub.npz likewise, and
      the engine's CSV outputs (V2_LOSSES / V2_SECTORS / V2_STEPS / V2_PRICE_BRANCH / V2_CHECKS / V2_SECTORS_GATE) byte for byte;
  (2) pooled: the memo's rows loss.<state>.<Tc> (MEMO_NUMBERS.csv, sha256 0f848a8a...): per seed np.percentile 5 / 50 / 95 and the
      mean of the per-draw year-1 headline loss (the sum of block/<Tc>/headline/year_1 over blocks), the mean of the 5 seeds' values,
      printed %.6g, must equal the table's median / q05 / q95 / mean cells as printed.
Each run's new per-draw arrays are deleted right after its comparison unless --keep (disk). Writes --report (CSV); exit 1 on any failure.

usage (from the repository root):
  .venv/bin/python -m econ.tests.check_west_econ_repro --work <scratch dir> --report econ/tests/results/REPRO_RUNS_C_Z10.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from econ.west_econ import ENGINE_SHA256_RELEASE, TCS, check_pins
from pipeline.paths import data_dir

REPO = Path(__file__).resolve().parents[2]
REF = data_dir() / "retal_v2_runs/d438/runs_c_z10"
MEMO = data_dir() / "retal_v2/validation/memo_interim/MEMO_NUMBERS.csv"
MEMO_SHA256 = "0f848a8aac6926385defa38684f6d62c2da97451634782115df530962f482cee"
STATES = ["C0_S1_tolerated", "C0_S1_tolerated_origin", "C0_S4_policed", "S2_tolerated", "S2_policed", "S0q_squeezed", "S4_policed"]
TAG = "_LINESUB-sub"
CSVS = ["V2_LOSSES", "V2_SECTORS", "V2_STEPS", "V2_PRICE_BRANCH", "V2_CHECKS", "V2_SECTORS_GATE"]
MIN_FREE_GB = 2  # per run; a run writes at most about 40 MB, deleted after its comparison


def sha(p: Path) -> str:
    """The sha256 hex digest of a file."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def npz_equal(a: Path, b: Path) -> tuple[int, int, list[str]]:
    """(arrays in the reference, arrays equal byte for byte, names of the differing / missing ones)"""
    za, zb = np.load(a), np.load(b)
    keys = sorted(set(za.files) | set(zb.files))
    diff = []
    for k in keys:
        if k not in za.files or k not in zb.files:
            diff.append(f"{k} (missing)")
            continue
        x, y = za[k], zb[k]
        if x.dtype != y.dtype or x.shape != y.shape or x.tobytes() != y.tobytes():
            diff.append(k)
    return len(zb.files), len(keys) - len(diff), diff


def seedq(x: np.ndarray) -> dict:
    """One seed's q05 / median / q95 / mean of a per-draw array."""
    return dict(q05=float(np.percentile(x, 5)), median=float(np.percentile(x, 50)), q95=float(np.percentile(x, 95)), mean=float(np.mean(x)))


def run_one(work: Path, ref: Path, st: str, seed: int, draws: int, keep: bool) -> tuple[dict, dict | None]:
    """One entry-point run, compared at once with the reference; its .npz arrays are deleted after (unless keep), so at most
    --jobs runs' arrays are on disk at any time. Returns the arrays row and the per-Tc seed statistics (None on failure)."""
    out = work / f"seed{seed}" / st
    r = dict(check="arrays", state=st, seed=seed, Tc="", stat="", memo="", new="", new_full="", wall_s="", detail="")
    free = shutil.disk_usage(work).free / 2**30
    if free < MIN_FREE_GB:
        return r | dict(passed=False, detail=f"not run: {free:.1f} GB free (< {MIN_FREE_GB} GB)"), None
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    t0 = time.time()
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "econ.west_econ",
            "--state",
            st,
            "--draws",
            str(draws),
            "--seed",
            str(seed),
            "--out",
            str(out),
            "--alloc-sigma-floor",
            "0.05",
        ],  # D-RS-A2-06: the release floor (the default is 0.02)
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    (out / "entry.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr)
    r["wall_s"] = round(time.time() - t0, 1)
    if p.returncode:
        return r | dict(passed=False, detail=f"entry point exit {p.returncode} (see {out / 'entry.log'})"), None
    rd = ref / f"seed{seed}/{st}"
    if ENGINE_SHA256_RELEASE not in (rd / f"MANIFEST{TAG}.json").read_text():
        return r | dict(passed=False, detail="reference MANIFEST is not engine 891be2bc"), None
    n, eq, diff = npz_equal(out / f"V2_SECTORS_DRAWS{TAG}.npz", rd / f"V2_SECTORS_DRAWS{TAG}.npz")
    ns, eqs, diffs = npz_equal(out / f"V2_STEP_DRAWS{TAG}.npz", rd / f"V2_STEP_DRAWS{TAG}.npz")
    csv_diff = [c for c in CSVS if (out / f"{c}{TAG}.csv").read_bytes() != (rd / f"{c}{TAG}.csv").read_bytes()]
    z = np.load(out / f"V2_SECTORS_DRAWS{TAG}.npz")
    stats = {tc: seedq(z[f"block/{tc}/headline/year_1"].sum(axis=1)) for tc in TCS}
    if not keep:
        for f in out.glob("V2_*DRAWS*.npz"):
            f.unlink()
    return r | dict(
        new=f"{eq}/{n} sector arrays, {eqs}/{ns} step arrays, {len(CSVS) - len(csv_diff)}/{len(CSVS)} csv identical",
        passed=not diff and not diffs and not csv_diff,
        detail="; ".join(diff[:5] + diffs[:5] + csv_diff),
    ), stats


def main(argv: list[str] | None = None) -> int:
    """Command line: run and compare every state x seed, then check the pooled memo rows; write the report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, help="scratch folder for the new runs (not under runs/)")
    ap.add_argument("--report", required=True)
    ap.add_argument("--ref", default=str(REF))
    ap.add_argument("--memo", default=str(MEMO))
    ap.add_argument("--states", default=",".join(STATES))
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--keep", action="store_true", help="keep the new .npz arrays")
    a = ap.parse_args(argv)
    states, seeds = a.states.split(","), [int(s) for s in a.seeds.split(",")]
    ref, work, memo = Path(a.ref), Path(a.work), Path(a.memo)
    if a.jobs > 4:
        sys.exit("refused: at most 4 processes (other jobs share the machine)")
    bad = check_pins()
    if bad:
        sys.exit("refused: " + "; ".join(bad))
    if sha(memo) != MEMO_SHA256:
        sys.exit(f"refused: {memo} sha256 {sha(memo)} is not the interim table {MEMO_SHA256}")
    free = shutil.disk_usage(work if work.exists() else work.parent).free / 2**30
    if free < MIN_FREE_GB:
        sys.exit(f"refused: {free:.1f} GB free (< {MIN_FREE_GB} GB)")
    work.mkdir(parents=True, exist_ok=True)
    memo_rows = {r["id"]: r for r in csv.DictReader(open(memo, newline=""))}

    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(run_one, work, ref, st, s, a.draws, a.keep) for s in seeds for st in states]
        done = [f.result() for f in futs]
    per_seed: dict[tuple[str, str], dict[int, dict]] = {}
    for row, stats in done:
        rows.append(row)
        for tc, q in (stats or {}).items():
            per_seed.setdefault((row["state"], tc), {})[row["seed"]] = q
    for st in states:
        for tc in TCS:
            m = memo_rows.get(f"loss.{st}.{tc}")
            ps = [d for _, d in sorted(per_seed.get((st, tc), {}).items())]  # seed order 1..5, as the pool
            for stat in ("median", "q05", "q95", "mean"):
                r = dict(check="pooled", state=st, seed=",".join(map(str, seeds)), Tc=tc, stat=stat, wall_s="")
                if m is None or len(ps) != len(seeds):
                    rows.append(
                        r
                        | dict(
                            memo="" if m is None else m[stat],
                            new="",
                            new_full="",
                            passed=False,
                            detail="no memo row" if m is None else f"{len(ps)} of {len(seeds)} seeds ran",
                        )
                    )
                    continue
                v = float(np.mean([d[stat] for d in ps]))
                rows.append(
                    r
                    | dict(
                        memo=m[stat],
                        new=format(v, ".6g"),
                        new_full=repr(v),
                        passed=format(v, ".6g") == m[stat],
                        detail="%.6g of the mean of the per-seed values = the table's printed cell",
                    )
                )
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    cols = ["check", "state", "seed", "Tc", "stat", "memo", "new", "new_full", "passed", "wall_s", "detail"]
    with open(a.report, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    nfail = sum(not r["passed"] for r in rows)
    print(f"{len(rows)} checks, {nfail} failed; report {a.report}")
    for st in states:
        sr = [r for r in rows if r["state"] == st]
        print(
            f"  {st:24s} arrays {sum(r['passed'] for r in sr if r['check'] == 'arrays')}/{sum(r['check'] == 'arrays' for r in sr)} seeds"
            f"  pooled {sum(r['passed'] for r in sr if r['check'] == 'pooled')}/{sum(r['check'] == 'pooled' for r in sr)} cells"
        )
    return 1 if nfail else 0


if __name__ == "__main__":
    raise SystemExit(main())
