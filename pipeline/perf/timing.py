"""Wall time per step of a `make reproduce` and per section of its model run.

Usage: python -m pipeline.perf.timing --snakemake-log LOG [--run runs/<id>] [--run-log build/logs/<id>.log] --out docs/perf/<name>.csv

Steps: parsed from a Snakemake log (e.g. .snakemake/log/*.snakemake.log). Each job is a block
`[timestamp]` / `localrule <name>:` (or `rule <name>:`) with its `input:`, `output:` and `jobid:` lines; it ends at `[timestamp]` /
`Finished jobid: N (Rule: <name>)` (or `Error in rule <name>:`). A job still running when the log ends has no end. The critical path
is the longest chain of jobs, weighted by their wall time, through the dependencies the log declares (a job depends on the job whose
output is one of its inputs); with several cores the total wall time is at least its length.

Sections of the model run (the canonical_run step): from the timestamps the run prints, when its log has them (lines
`[YYYY-MM-DD HH:MM:SS] <section>`, each the start of a section that ends at the next such line or the log's last write), otherwise from
the modification times of the files the run writes, in the order it writes them (SECTIONS below): a section ends when its last file is
written and starts when the previous section ended (the first at the run's start: the canonical_run job's start in the Snakemake log,
or the earliest file). A section's time from file times includes the computation before its first write, so the sections partition
the run's wall time.

Output: one CSV with a row per step and per section: kind (step, section, total), name, jobid, start, end, seconds, critical (on the
critical path), status (a step's running / finished / error; a section's source), and the table printed.
"""

from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TS = re.compile(r"^\[(\w{3} \w{3} +\d{1,2} \d{2}:\d{2}:\d{2} \d{4})\]\s*$")
START = re.compile(r"^(?:local)?rule (\S+):\s*$")
FINISHED = re.compile(r"^Finished jobid: (\d+) \(Rule: (\S+)\)")
ERROR = re.compile(r"^Error in rule (\S+):")
FIELD = re.compile(r"^\s+(input|output|jobid|log): (.*)$")
RUN_STAMP = re.compile(r"^\[(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\]\s+(.+)$")
# The model run's sections, in the order it writes them: (section, patterns on the file's path in the run folder).
SECTIONS: list[tuple[str, list[str]]] = [
    ("setup (config, parameters, range audit)", [r"^config\.yaml$", r"^params_used\.csv$", r"^RANGE_AUDIT\.csv$"]),
    ("slice {slice}", [r"^(slice_[^/]+)/"]),
    ("slice tables", [r"^headline_grid6\.csv$", r"^fade_loss6\.csv$", r"^fold_by_country6\.csv$", r"^rest_cost6\.csv$"]),
    ("chain", [r"^chain6\.csv$"]),
    ("robustness (ROBUSTNESS.csv)", [r"^ROBUSTNESS\.(csv|parquet)$"]),
    ("robustness draws (p6_robustness_draws)", [r"^p6_robustness_draws\.(csv|parquet)$"]),
    ("mechanism effects", [r"^mechanism_effects6\.csv$"]),
    ("Morris", [r"^p6_morris\.csv$"]),
    ("Sobol", [r"^p6_sobol\.csv$"]),
    ("narrow_next", [r"^narrow_next\.csv$"]),
    ("complete marker", [r"^\.complete$"]),
    ("Parquet exports (pipeline)", [r"^outputs/"]),
]


def parse_snakemake(path: Path) -> pd.DataFrame:
    """One row per job: rule, jobid, start, end, seconds, inputs, outputs."""
    jobs: dict[int, dict] = {}
    ts: datetime | None = None
    cur: dict | None = None
    field = ""
    for line in path.read_text(errors="replace").splitlines():
        m = TS.match(line)
        if m:
            ts = datetime.strptime(" ".join(m.group(1).split()), "%a %b %d %H:%M:%S %Y")
            cur = None
            continue
        m = START.match(line)
        if m and ts is not None:
            cur = dict(rule=m.group(1), start=ts, end=pd.NaT, inputs=[], outputs=[], jobid=None, status="running")
            continue
        if cur is not None:
            f = FIELD.match(line)
            if f:
                field = f.group(1)
                if field == "jobid":
                    cur["jobid"] = int(f.group(2))
                    jobs[cur["jobid"]] = cur
                elif field in ("input", "output"):
                    cur[field + "s"] = [x.strip() for x in f.group(2).split(",") if x.strip()]
                continue
        m = FINISHED.match(line)
        if m and int(m.group(1)) in jobs:
            jobs[int(m.group(1))].update(end=ts, status="finished")
            continue
        m = ERROR.match(line)
        if m:
            for j in jobs.values():
                if j["rule"] == m.group(1) and j["status"] == "running":
                    j.update(end=ts, status="error")
    D = pd.DataFrame(list(jobs.values()), columns=["rule", "jobid", "start", "end", "status", "inputs", "outputs"])
    D["seconds"] = (pd.to_datetime(D.end) - pd.to_datetime(D.start)).dt.total_seconds()
    return D.sort_values(["start", "jobid"]).reset_index(drop=True)


def critical_path(D: pd.DataFrame) -> list[int]:
    """Job ids on the longest chain of declared dependencies, weighted by wall time (a running job counts as 0 s)."""
    produced = {o: j for j, outs in zip(D.jobid, D.outputs) for o in outs}
    deps = {j: {produced[i] for i in ins if i in produced and produced[i] != j} for j, ins in zip(D.jobid, D.inputs)}
    w = {j: (0.0 if pd.isna(s) else float(s)) for j, s in zip(D.jobid, D.seconds)}
    best: dict[int, tuple[float, list[int]]] = {}

    def longest(j: int, seen: frozenset) -> tuple[float, list[int]]:
        if j in best:
            return best[j]
        prev = [longest(d, seen | {j}) for d in deps[j] if d not in seen]
        t, path = max(prev, key=lambda x: x[0], default=(0.0, []))
        best[j] = (t + w[j], path + [j])
        return best[j]

    ends = [longest(j, frozenset()) for j in D.jobid]
    return max(ends, key=lambda x: x[0], default=(0.0, []))[1]


def run_sections(run: Path, start: datetime | None, run_log: Path | None) -> pd.DataFrame:
    """The model run's sections, from the timestamps its log prints or else from its files' modification times."""
    if run_log is not None and run_log.exists():
        stamps = [(datetime.fromisoformat(m.group(1)), m.group(2).strip()) for m in map(RUN_STAMP.match, run_log.read_text(errors="replace").splitlines()) if m]
        if stamps:
            last = datetime.fromtimestamp(run_log.stat().st_mtime)
            rows = [dict(name=n, start=t, end=(stamps[i + 1][0] if i + 1 < len(stamps) else last), source="run log") for i, (t, n) in enumerate(stamps)]
            S = pd.DataFrame(rows)
            S["seconds"] = (S.end - S.start).dt.total_seconds()
            return S
    files = [p for p in run.rglob("*") if p.is_file() or (p.is_symlink() and p.exists())]
    ends: dict[str, datetime] = {}
    for p in files:
        rel = p.relative_to(run).as_posix()
        for name, pats in SECTIONS:
            m = next((re.search(x, rel) for x in pats if re.search(x, rel)), None)
            if m:
                key = name.format(slice=m.group(1)) if "{slice}" in name else name
                t = datetime.fromtimestamp(p.stat().st_mtime)
                ends[key] = max(ends.get(key, t), t)
                break
    order = sorted(ends.items(), key=lambda kv: kv[1])
    if not order:
        return pd.DataFrame(columns=["name", "start", "end", "seconds", "source"])
    t0 = start if start is not None and start <= order[0][1] else order[0][1]
    rows, prev = [], t0
    for name, t in order:
        rows.append(dict(name=name, start=prev, end=t, seconds=(t - prev).total_seconds(), source="file times"))
        prev = t
    return pd.DataFrame(rows)


def timing(log: Path, run: Path | None = None, run_log: Path | None = None) -> pd.DataFrame:
    """The timing table: one row per Snakemake job, a total row, and one row per section of the model run in `run`."""
    D = parse_snakemake(log)
    crit = set(critical_path(D)) if len(D) else set()
    rows = [
        dict(kind="step", name=r.rule, jobid=r.jobid, start=r.start, end=r.end, seconds=r.seconds, critical=r.jobid in crit, status=r.status)
        for r in D.itertuples()
    ]
    if len(D):
        end = pd.to_datetime(D.end).max()
        rows.append(
            dict(
                kind="total",
                name="make reproduce (first start to last end)",
                jobid=None,
                start=D.start.min(),
                end=end,
                seconds=(end - D.start.min()).total_seconds(),
                critical=None,
                status="running" if (D.status == "running").any() else "finished",
            )
        )
    if run is not None:
        canon = D[D.outputs.map(lambda o: any(run.name in x for x in o))] if len(D) else D
        start = canon.start.min() if len(canon) else None
        rl = run_log if run_log is not None else ROOT / "build" / "logs" / f"{run.name}.log"
        S = run_sections(run, None if pd.isna(start) else start, rl)
        rows += [
            dict(kind="section", name=s.name, jobid=None, start=s.start, end=s.end, seconds=s.seconds, critical=None, status=s.source) for s in S.itertuples()
        ]
    T = pd.DataFrame(rows, columns=["kind", "name", "jobid", "start", "end", "seconds", "critical", "status"])
    T["jobid"] = T.jobid.astype("Int64")
    return T


def main(argv: list[str] | None = None) -> int:
    """Command line: the time each build step took, from the Snakemake log and the model run's log."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snakemake-log", required=True)
    ap.add_argument("--run", default="", help="the run folder of the canonical_run step (runs/<id>)")
    ap.add_argument("--run-log", default="", help="the model run's log (default build/logs/<id>.log)")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    T = timing(Path(a.snakemake_log), Path(a.run) if a.run else None, Path(a.run_log) if a.run_log else None)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        T.to_csv(a.out, index=False)
    with pd.option_context("display.width", 200, "display.max_rows", 500, "display.max_colwidth", 60):
        print(T.assign(minutes=(T.seconds / 60).round(2)).drop(columns=["seconds"]).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
