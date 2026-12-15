"""The firm engine's reproduction gate (D-RS-F1-02): the econ firm engine on the release z7 runs' own v2 engine (7adaaac4) reproduces the
released D438-z7 runs and pools bit for bit.

  .venv/bin/python -m econ.tests.check_f1_firms_repro --work ~/match_data/restructure_f1/gate [--steps engine,run,files,pool] [--jobs 4]

Steps:
  engine  write <work>/engine_7adaaac4/: waterfall_v2.py from retal_v2 commit 2e6a20f (sha256 checked: 7adaaac4) beside symlinks to
          econ/west_econ's sens_defaults_*.yaml and states_v2/ (the sibling files waterfall_v2 resolves through Path(__file__))
  run     econ.west_econ.firms_run batch --engine-v2 <that file> --floor 0.05 for z7_main and z7_notesla (S0q_squeezed, S4_policed;
          seeds 1-5; dummy / lo / hi; firm draws on) into <work>/runs_z7_main and <work>/runs_z7_notesla
  files   every run file against the released run's (d438/runs_firms_z7_m2 / _notesla): CSV byte for byte; npz array for array (bit
          for bit, dtype and shape; labels included); MANIFEST equal net of the volatile keys -> econ/tests/results/F1_REPRO_FILES.csv
  pool    econ/west_econ/pool_firms.py on the new runs with the released references (D438-z7c) -> <work>/pool_<table>; the FINAL_*
          files byte for byte against the released pool's, the gate files row for row -> econ/tests/results/F1_REPRO_POOL.csv
Exit 0 only if every check passes.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from pipeline.paths import data_dir

REPO = Path(__file__).resolve().parents[2]
WE = REPO / "econ" / "west_econ"
RESULTS = REPO / "econ" / "tests" / "results"
RV2 = data_dir() / "retal_v2"
D438 = data_dir() / "retal_v2_runs" / "d438"
D437 = data_dir() / "retal_v2_runs" / "d437"
ENGINE_COMMIT, ENGINE_SHA = "2e6a20f", "7adaaac412b48413a0d1dfa17718e2324e48d13a92c94fbe66096f7ed871771f"
TABLES = {"z7_main": ("runs_firms_z7_m2", "runs_firms_y_k", "M2Z7"), "z7_notesla": ("runs_firms_z7_m2_notesla", "runs_firms_y_k_notesla", "M2Z7_NO_TESLA")}
STATES, SEEDS = ("S0q_squeezed", "S4_policed"), (1, 2, 3, 4, 5)
TAGS = ("_DUMMY_LINESUB-nosub", "_LINESUB-sub", "_LINESUB-nosub")
VOLATILE = {"commit", "diff_sha256", "module_sha256", "wall_s", "state"}
VOLATILE_SUB = {"firms": {"path"}, "line_sub": {"path", "sigma_path", "sigma_map"}}
POOL_FILES = (
    "FINAL_FIRMS",
    "FINAL_FIRM_TOTALS",
    "FINAL_FIRM_TOTALS_{vsk}_VS_K",
    "FINAL_COUNTRY_SECTOR",
    "FINAL_FILLED_EFFECT",
    "FINAL_FIRMS_REFUSED",
    "FINAL_FIRMS_EMBODIED",
    "FINAL_FIRMS_INPUT_QUESTIONS",
    "FIRM_TABLE_NOTES",
)
GATE_FILES = ("GATE_HEADLINE", "GATE_D438N")


def sha(p: Path) -> str:
    """The sha256 hex digest of a file."""
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def step_engine(work: Path) -> Path:
    """Step engine: write the release engine 7adaaac4 beside links to its sibling files; returns its path."""
    d = work / "engine_7adaaac4"
    d.mkdir(parents=True, exist_ok=True)
    src = subprocess.run(["git", "-C", str(RV2), "show", f"{ENGINE_COMMIT}:pipeline/retal/waterfall_v2.py"], capture_output=True, check=True).stdout
    if hashlib.sha256(src).hexdigest() != ENGINE_SHA:
        raise SystemExit(f"retal_v2 {ENGINE_COMMIT} waterfall_v2.py is not {ENGINE_SHA}")
    (d / "waterfall_v2.py").write_bytes(src)
    for p in list(WE.glob("sens_defaults_*.yaml")) + [WE / "states_v2"]:
        link = d / p.name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(p)
    return d / "waterfall_v2.py"


def step_run(work: Path, engine: Path, jobs: int) -> None:
    """Step run: firms_run batch on that engine at floor 0.05 for both Z7 tables."""
    for t in TABLES:
        cmd = [
            sys.executable,
            "-m",
            "econ.west_econ.firms_run",
            "batch",
            "--table",
            t,
            "--states",
            ",".join(STATES),
            "--seeds",
            ",".join(map(str, SEEDS)),
            "--root",
            str(work / f"runs_{t}"),
            "--floor",
            "0.05",
            "--firm-draws",
            "1",
            "--jobs",
            str(jobs),
            "--engine-v2",
            str(engine),
        ]
        p = subprocess.run(cmd, cwd=REPO, env=dict(os.environ, PYTHONPATH=str(REPO)))
        if p.returncode:
            raise SystemExit(f"run {t}: exit {p.returncode}")


def manifest_diff(a: dict, b: dict) -> list[str]:
    """The MANIFEST keys that differ, net of the volatile keys and sub-keys."""
    out = []
    for k in sorted(set(a) | set(b)):
        if k in VOLATILE:
            continue
        x, y = a.get(k), b.get(k)
        if k in VOLATILE_SUB and isinstance(x, dict) and isinstance(y, dict):
            x = {i: v for i, v in x.items() if i not in VOLATILE_SUB[k]}
            y = {i: v for i, v in y.items() if i not in VOLATILE_SUB[k]}
        if x != y:
            out.append(k)
    return out


def npz_equal(a: Path, b: Path) -> tuple[bool, str]:
    """(equal, detail): two .npz files array for array, bit for bit, with dtype and shape."""
    with np.load(a) as za, np.load(b) as zb:
        if sorted(za.files) != sorted(zb.files):
            return False, f"keys differ: {sorted(set(za.files) ^ set(zb.files))[:5]}"
        for k in za.files:
            x, y = za[k], zb[k]
            if x.dtype != y.dtype or x.shape != y.shape:
                return False, f"{k}: dtype / shape"
            if x.dtype.kind == "f":
                if not np.array_equal(x.view(np.uint64 if x.itemsize == 8 else np.uint32), y.view(np.uint64 if y.itemsize == 8 else np.uint32)):
                    return False, f"{k}: values differ (max abs {float(np.nanmax(np.abs(x - y)))})"
            elif not np.array_equal(x, y):
                return False, f"{k}: values differ"
        return True, f"{len(za.files)} arrays"


def step_files(work: Path) -> bool:
    """Step files: every run file against the released run's; writes F1_REPRO_FILES.csv."""
    rows = []
    for t, (rel, _, _) in TABLES.items():
        for s in SEEDS:
            for st in STATES:
                new, old = work / f"runs_{t}" / f"seed{s}" / st, D438 / rel / f"seed{s}" / st
                names = sorted({p.name for p in old.iterdir()} | {p.name for p in new.iterdir()})
                for n in names:
                    a, b = new / n, old / n
                    if not a.exists() or not b.exists():
                        rows.append(dict(table=t, seed=s, state=st, file=n, kind="presence", passed=False, note=f"new {a.exists()} released {b.exists()}"))
                        continue
                    if n.startswith("MANIFEST"):
                        d = manifest_diff(json.loads(a.read_text()), json.loads(b.read_text()))
                        rows.append(dict(table=t, seed=s, state=st, file=n, kind="manifest net of volatile keys", passed=not d, note=f"differing: {d}"))
                    elif n.endswith(".npz"):
                        ok, note = npz_equal(a, b)
                        rows.append(dict(table=t, seed=s, state=st, file=n, kind="npz arrays bit for bit", passed=ok, note=note))
                    else:
                        ok = a.read_bytes() == b.read_bytes()
                        rows.append(
                            dict(table=t, seed=s, state=st, file=n, kind="bytes", passed=ok, note=sha(a)[:12] if ok else f"{sha(a)[:12]} vs {sha(b)[:12]}")
                        )
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "F1_REPRO_FILES.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if not r["passed"]]
    print(f"files: {len(rows)} checks, {len(bad)} failed -> {RESULTS / 'F1_REPRO_FILES.csv'}")
    for r in bad[:10]:
        print("  FAIL", r)
    return not bad


def step_pool(work: Path) -> bool:
    """Step pool: pool_firms on the new runs; FINAL_* files byte for byte and gate files row for row; writes F1_REPRO_POOL.csv."""
    import pandas as pd

    rows = []
    refmap = f"S0q_squeezed={D437 / 'runs_c_t'},S4_policed={D437 / 'runs_c_t'}"
    for t, (rel, krel, sfx) in TABLES.items():
        out = work / f"pool_{t}"
        out.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable,
            str(WE / "pool_firms.py"),
            "--table",
            t,
            "--root",
            str(work / f"runs_{t}"),
            "--out",
            str(out),
            "--states",
            ",".join(STATES),
            "--seeds",
            ",".join(map(str, SEEDS)),
            "--ref-c",
            str(D437 / "runs_c"),
            "--ref-k",
            str(D437 / "runs_c_k"),
            "--ref-map",
            refmap,
            "--k-root",
            str(D438 / krel),
        ]
        p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(REPO)))
        (out / "pool.log").write_text(" ".join(cmd) + "\n" + p.stdout + "\n--- stderr ---\n" + p.stderr)
        rows.append(dict(table=t, file="pool_firms exit", kind="exit", passed=p.returncode == 0, note=f"exit {p.returncode}; log {out / 'pool.log'}"))
        if p.returncode:
            continue
        vsk = "M2Z7"
        for base in POOL_FILES:
            nm = base.format(vsk=vsk) if "{vsk}" in base else f"{base}_D438{sfx}"
            if "{vsk}" in base:
                nm = f"FINAL_FIRM_TOTALS_D438{vsk}_VS_K" + ("_NO_TESLA" if t.endswith("notesla") else "")
            a, b = out / f"{nm}.csv", D438 / rel / f"{nm}.csv"
            ok = a.exists() and b.exists() and a.read_bytes() == b.read_bytes()
            rows.append(
                dict(
                    table=t,
                    file=a.name,
                    kind="pooled table bytes",
                    passed=ok,
                    note=(
                        sha(a)[:12]
                        if ok
                        else f"new {a.exists()} released {b.exists()}" + (f" {sha(a)[:12]} vs {sha(b)[:12]}" if a.exists() and b.exists() else "")
                    ),
                )
            )
        for base in GATE_FILES:
            nm = f"{base}_D438{sfx}.csv"
            a, b = out / nm, D438 / rel / nm
            A, B = pd.read_csv(a, dtype=str, keep_default_na=False), pd.read_csv(b, dtype=str, keep_default_na=False)
            same_shape = A.shape == B.shape and list(A.columns) == list(B.columns)
            if same_shape:
                diff = A != B
                ndiff = int(diff.any(axis=1).sum())
                cols = sorted(A.columns[diff.any(axis=0)].tolist())
                only_pairing = ndiff == 0 or (set(cols) <= {"note"} and (A[diff.any(axis=1)]["level"] == "pairing").all())
                rows.append(
                    dict(
                        table=t,
                        file=nm,
                        kind="gate rows (only the G4 pairing note may differ)",
                        passed=bool(only_pairing),
                        note=f"{len(A)} rows; {ndiff} differ in {cols}; all passed: {A['passed'].eq('True').all()}",
                    )
                )
            else:
                rows.append(dict(table=t, file=nm, kind="gate rows", passed=False, note=f"shape {A.shape} vs {B.shape}"))
        man = json.loads((out / f"MANIFEST_FINAL_FIRMS_D438{sfx}.json").read_text())
        rows.append(
            dict(
                table=t,
                file=f"MANIFEST_FINAL_FIRMS_D438{sfx}.json",
                kind="headline gate (D438-n G1-G5)",
                passed=bool((man.get("headline_gate") or {}).get("passed")),
                note=str((man.get("headline_gate") or {}).get("rule")),
            )
        )
    with open(RESULTS / "F1_REPRO_POOL.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if not r["passed"]]
    print(f"pool: {len(rows)} checks, {len(bad)} failed -> {RESULTS / 'F1_REPRO_POOL.csv'}")
    for r in bad:
        print("  FAIL", r)
    return not bad


def main(argv=None) -> int:
    """Command line: run the chosen steps; exit 0 only if every check passes."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    ap.add_argument("--steps", default="engine,run,files,pool")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser()
    steps = a.steps.split(",")
    engine = step_engine(work)
    ok = True
    if "run" in steps:
        step_run(work, engine, a.jobs)
    if "files" in steps:
        ok &= step_files(work)
    if "pool" in steps:
        ok &= step_pool(work)
    print("D-RS-F1-02 reproduction gate:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
