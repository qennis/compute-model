"""pipeline/perf/timing.py: the Snakemake log's jobs, the critical path, and the model run's sections (from file times and from the
timestamps a run prints)."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pytest

from pipeline.perf import timing

LOG = """Building DAG of jobs...
Provided cores: 10
Select jobs to execute...
Execute 2 jobs...

[Fri Oct 16 18:13:06 2026]
localrule derive_params:
    input: params/a.csv
    output: build/checks/params.ok
    jobid: 3
    reason: Forced execution
    resources: tmpdir=/tmp

[Fri Oct 16 18:13:06 2026]
localrule quote_check:
    input: evidence/x.csv
    output: build/checks/quotes.ok
    jobid: 22
    resources: tmpdir=/tmp
some output of the step
[Fri Oct 16 18:13:07 2026]
Finished jobid: 3 (Rule: derive_params)
1 of 5 steps (20%) done
Execute 1 jobs...

[Fri Oct 16 18:13:07 2026]
localrule canonical_run:
    input: build/checks/params.ok
    output: runs/p6-abc/.complete
    log: build/logs/p6-abc.log
    jobid: 7
    threads: 10
[Fri Oct 16 18:14:13 2026]
Finished jobid: 22 (Rule: quote_check)
[Fri Oct  9 18:15:01 2026]
localrule lonely:
    input: nothing
    output: other.ok
    jobid: 9
[Fri Oct 16 19:15:07 2026]
Finished jobid: 7 (Rule: canonical_run)
[Fri Oct 16 19:15:07 2026]
localrule report:
    input: runs/p6-abc/.complete, build/checks/quotes.ok
    output: docs/report.md
    jobid: 30
[Fri Oct 16 19:15:10 2026]
Finished jobid: 30 (Rule: report)
"""


def test_parse_and_critical_path(tmp_path):
    p = tmp_path / "s.log"
    p.write_text(LOG)
    D = timing.parse_snakemake(p).set_index("rule")
    assert set(D.index) == {"derive_params", "quote_check", "canonical_run", "lonely", "report"}
    assert D.loc["canonical_run", "seconds"] == 3720
    assert D.loc["quote_check", "seconds"] == 67
    assert D.loc["lonely", "status"] == "running"
    path = timing.critical_path(timing.parse_snakemake(p))
    assert path == [3, 7, 30]  # derive_params -> canonical_run -> report (not quote_check, 67 s)


def test_run_sections_from_file_times(tmp_path):
    run = tmp_path / "p6-abc"
    (run / "slice_p-low_op-defect").mkdir(parents=True)
    t0 = datetime(2026, 10, 16, 18, 13, 7).timestamp()
    files = {
        "config.yaml": 30,
        "params_used.csv": 31,
        "slice_p-low_op-defect/a.csv": 200,
        "slice_p-low_op-defect/b.png": 230,
        "chain6.csv": 300,
        "ROBUSTNESS.csv": 3000,
        "p6_robustness_draws.csv": 3200,
        "p6_morris.csv": 3500,
        ".complete": 3600,
    }
    for f, dt in files.items():
        (run / f).write_text("x")
        os.utime(run / f, (t0 + dt, t0 + dt))
    log = tmp_path / "s.log"
    log.write_text(LOG.replace("Fri Oct 16 19:15:07 2026", "Fri Oct 16 19:13:07 2026"))
    T = timing.timing(log, run, run_log=tmp_path / "none.log")
    S = T[T.kind == "section"].set_index("name")
    assert list(S.index) == [
        "setup (config, parameters, range audit)",
        "slice slice_p-low_op-defect",
        "chain",
        "robustness (ROBUSTNESS.csv)",
        "robustness draws (p6_robustness_draws)",
        "Morris",
        "complete marker",
    ]
    assert S.seconds.iloc[0] == pytest.approx(31)  # from the canonical_run job's start
    assert S.loc["slice slice_p-low_op-defect", "seconds"] == pytest.approx(199)
    assert S.seconds.sum() == pytest.approx(3600)
    assert T[T.kind == "step"].set_index("name").loc["canonical_run", "critical"]


def test_run_sections_from_printed_timestamps(tmp_path):
    run = tmp_path / "p6-abc"
    run.mkdir()
    rl = tmp_path / "run.log"
    rl.write_text("[2026-10-16 18:13:07] setup\nnoise\n[2026-10-16 18:14:07] slices\n[2026-10-16 18:20:07.5] robustness\n")
    S = timing.run_sections(Path(run), None, rl)
    assert list(S.name) == ["setup", "slices", "robustness"]
    assert list(S.seconds[:2]) == [60, 360.5]
    assert list(S.source.unique()) == ["run log"]


def test_main_writes_csv(tmp_path):
    p = tmp_path / "s.log"
    p.write_text(LOG)
    out = tmp_path / "perf" / "t.csv"
    assert timing.main(["--snakemake-log", str(p), "--out", str(out)]) == 0
    assert out.exists() and "total" in out.read_text()
