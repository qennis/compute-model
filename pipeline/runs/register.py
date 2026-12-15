"""The `runs` table: every model run, with its command, code commit, config and parameter hashes, seeds, environment and outputs.

Two uses:
- backfill (once): registers the 89 historical run folders in runs/ from their own files, the commit that recorded each one,
  and the command that produced it where the session transcripts show it (else inferred from the files, and marked so);
- register (every new run, called by the pipeline): appends one row for a run made in the locked environment.
Writes evidence/tables/runs.csv (append-only; a run id is never rewritten once registered).

Usage: python -m pipeline.runs.register backfill [--commands FILE]
       python -m pipeline.runs.register add RUN_DIR --role ROLE --command CMD [--notes TEXT] [--if-new] [--also PATH ...] [--at SHA]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import yaml

from .compare import PIPELINE_FILES

ROOT = Path(__file__).resolve().parents[2]
RUNS_CSV = ROOT / "evidence" / "tables" / "runs.csv"
COLUMNS = ["run_id", "role", "command", "git_sha", "config_hash", "param_table_version", "seeds", "env_lock_hash", "started_at",
           "finished_at", "outputs_path", "notes"]
# The pip freeze of the pre-uv .venv the historical runs used (requirements.txt plus transitive pins), as recorded at 7ff820b.
LEGACY_FREEZE = ("contourpy==1.4.0 cycler==0.12.1 dill==0.4.1 fonttools==4.66.1 iniconfig==2.3.1 kiwisolver==1.5.1 matplotlib==3.9.2 "
                 "multiprocess==0.70.19 numpy==2.1.3 packaging==26.3 pandas==2.2.3 pillow==12.3.0 pluggy==1.6.0 pyparsing==3.3.3 pytest==8.3.3 "
                 "python-dateutil==2.9.0.post0 pytz==2026.5 PyYAML==6.0.2 SALib==1.5.1 scipy==1.18.1 six==1.17.0 tzdata==2026.5")


def _sha(p: Path, n: int) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:n] if p.exists() else ""


def _seeds(cfg_path: Path) -> str:
    if not cfg_path.exists():
        return ""
    try:
        cfg = yaml.safe_load(cfg_path.read_text())
    except yaml.YAMLError:
        return ""
    return json.dumps({k: (cfg.get(k) or {}).get("seed") for k in ("stochastic", "morris", "sobol") if isinstance(cfg.get(k), dict)})


def _times(d: Path) -> tuple[str, str]:
    """Start: from a time-stamped folder name, else the first file the run wrote. End: the last file the run wrote. Files the pipeline
    writes into the folder afterwards (outputs/, the .complete marker) do not count."""
    mtimes = [f.stat().st_mtime for f in d.rglob("*") if f.is_file() and not PIPELINE_FILES.search(f.relative_to(d).as_posix())]
    utc = lambda t: datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        start = datetime.strptime(d.name[:15], "%Y%m%d-%H%M%S").strftime("%Y-%m-%dT%H:%M:%S (local, from the folder name)")
    except ValueError:
        start = f"{utc(min(mtimes))} (the run's first file)" if mtimes else ""
    return start, utc(max(mtimes)) if mtimes else ""


def row_for(d: Path, role: str, command: str, git_sha: str, env: str, notes: str) -> dict:
    """The run-register row for a run folder."""
    start, end = _times(d)
    outputs = d / "outputs"
    return dict(run_id=d.name, role=role, command=command, git_sha=git_sha, config_hash=_sha(d / "config.yaml", 16),
                param_table_version=_sha(d / "params_used.csv", 12), seeds=_seeds(d / "config.yaml"), env_lock_hash=env, started_at=start,
                finished_at=end, outputs_path=str(outputs.relative_to(ROOT)) if outputs.exists() else "", notes=notes)


def backfill(commands_file: str | None) -> None:
    """Register the runs listed in the audit inventory, with the commands known for them."""
    import pandas as pd
    inv = pd.read_csv(ROOT / "docs" / "audit" / "inventory_runs.csv", dtype=str, keep_default_na=False).set_index("run_id")
    known = json.loads(Path(commands_file).read_text()) if commands_file else {}
    legacy_env = "pre-uv .venv, pip freeze sha256 " + hashlib.sha256(LEGACY_FREEZE.encode()).hexdigest()[:16]
    backtests = {"20261014-smic-p5": "PYTHONPATH=. python archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/smic5.py runs/20261014-smic-p5",
                 "20261015-smic-p6": "PYTHONPATH=. python archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/smic6.py runs/20261015-smic-p6",
                 "20261014-ymtc-p4": "PYTHONPATH=. python archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/ymtc_eval.py (output folder runs/20261014-ymtc-p4)"}
    rows = []
    for d in sorted(p for p in (ROOT / "runs").iterdir() if p.is_dir()):
        r = inv.loc[d.name] if d.name in inv.index else None
        canon = r.canonical_role if r is not None else ""
        cmd_known = known.get(d.name, [""])[0]
        if "model.run" in cmd_known:
            command = re.sub(r"\s+\d$", "", re.sub(r"\s+\d?>.*$", "", cmd_known.replace(".venv/bin/python", "python")).strip()) + " (from the session transcript)"
        elif d.name in backtests:
            command = backtests[d.name] + " (scratchpad script, recovered from the session transcript)"
        else:
            steps = r.steps_inferred if r is not None else ""
            variant = r.variant if r is not None else ""
            command = f"python -m model.run --steps {steps}" + (f" --variant {variant}" if variant and variant != "default" else "") + " (inferred from the run's files)"
        role = ("backtest (canonical)" if "CURRENT" in canon and "backtest" in canon else "canonical" if "CURRENT" in canon else "backtest" if "backtest" in canon else "canonical (earlier phase)" if canon.startswith(("phase", "refinement", "toy", "revision", "overnight")) else "historical")
        rows.append(row_for(d, role, command, r.recorded_in_commit if r is not None else "", legacy_env, canon))
    RUNS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(RUNS_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "runs registered ->", RUNS_CSV.relative_to(ROOT))


def add(run_dir: str, role: str, command: str, notes: str, if_new: bool = False, also: tuple[str, ...] = (), at: str = "") -> None:
    """Register one run folder, stamped with the last commit that changed the inputs it reads."""
    d = Path(run_dir).resolve()
    # the last commit that changed what the run reads (later commits to the pipeline or the docs do not change the run); `also`:
    # further inputs, e.g. the backtest script a backtest run executes
    inputs = ["model", "configs", "params", "params_smic", "params_ymtc", "uv.lock", *also]
    # `at`: a run made at an earlier commit than the current one (registered after later commits): its inputs as they were there
    sha = subprocess.run(["git", "log", "-1", "--format=%h", *([at] if at else []), "--", *inputs], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = "" if at else subprocess.run(["git", "status", "--porcelain", "--", *inputs], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    env = "uv.lock sha256 " + _sha(ROOT / "uv.lock", 16)
    row = row_for(d, role, command, sha + ("+uncommitted model/config changes" if dirty else ""), env, notes)
    existing = set()
    if RUNS_CSV.exists():
        with open(RUNS_CSV, newline="") as fh:
            existing = {r["run_id"] for r in csv.DictReader(fh)}
    if row["run_id"] in existing and if_new:
        print(row["run_id"], "is already registered")
        return
    if row["run_id"] in existing:
        raise SystemExit(f"{row['run_id']} is already registered (runs.csv is append-only)")
    with open(RUNS_CSV, "a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n").writerow(row)
    print("registered", row["run_id"])
    if role == "canonical (pipeline)":      # the pipeline's run of the current inputs is the canonical run (run_roles.csv)
        from .roles import append
        append(row["run_id"], "canonical", "the pipeline (make reproduce: the canonical run of the current inputs)", command)


def main() -> None:
    """Command line: backfill or add."""
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backfill")
    b.add_argument("--commands", default=None)
    a = sub.add_parser("add")
    a.add_argument("run_dir")
    a.add_argument("--role", required=True)
    a.add_argument("--command", required=True)
    a.add_argument("--notes", default="")
    a.add_argument("--if-new", action="store_true", help="do nothing (exit 0) when the run is already registered")
    a.add_argument("--also", nargs="*", default=[], help="further inputs whose last commit counts for the run's git SHA")
    a.add_argument("--at", default="", help="the commit the run was made at, if later commits have been made since")
    args = ap.parse_args()
    if args.cmd == "backfill":
        backfill(args.commands)
    else:
        add(args.run_dir, args.role, args.command, args.notes, args.if_new, tuple(args.also), args.at)


if __name__ == "__main__":
    main()
