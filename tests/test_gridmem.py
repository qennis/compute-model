"""D-RS-GRIDMEM-01: grid.build's pool survives a killed worker (only the in-flight jobs are re-run), resumes from finished scratch
parts, refuses another build's scratch (plan stamp), and sizes --jobs auto from the RAM and a job's peak."""

import json
import os
import signal
import types
from pathlib import Path

import pytest

from grid import build as B


def _write(args):
    """A task: write its marker (atomically, as the build's jobs do) and log the call."""
    key, scratch = args
    d = Path(scratch)
    with open(d / "calls.log", "a") as fh:
        fh.write(f"{key}\n")
    tmp = B.atomic_path(d / f"part_{key}.csv")
    tmp.write_text(f"{key}\n")
    os.replace(tmp, d / f"part_{key}.csv")
    return key


def _killed_once(args):
    """A task whose first run is killed from outside (SIGKILL, as memguard does); the re-run succeeds."""
    key, scratch = args
    flag = Path(scratch) / f"killed_{key}"
    if not flag.exists():
        flag.write_text("x")
        os.kill(os.getpid(), signal.SIGKILL)
    return _write(args)


def _raises(args):
    raise ValueError("a bug inside a job")


def _calls(d):
    return (d / "calls.log").read_text().split() if (d / "calls.log").exists() else []


def _tasks(d, fns):
    return [(k, fn, (k, str(d)), d / f"part_{k}.csv", 1.0) for k, fn in fns]


def test_a_killed_worker_loses_only_its_job(tmp_path):
    tasks = _tasks(tmp_path, [(0, _write), (1, _killed_once), (2, _write), (3, _write)])
    B.run_pool(tasks, 2, "test")
    assert all((tmp_path / f"part_{k}.csv").read_text() == f"{k}\n" for k in range(4))
    calls = _calls(tmp_path)
    assert calls.count("1") == 1  # the killed run never reached its log line; the re-run did
    assert (tmp_path / "killed_1").exists()
    assert sorted(set(calls)) == ["0", "1", "2", "3"]
    assert not list(tmp_path.glob(".tmp*"))


def test_out_of_rounds_stops_with_the_parts_kept_then_resumes(tmp_path):
    def always(d):
        return [(0, _write, (0, str(d)), d / "part_0.csv", 1.0), (9, _killed_once, (9, str(d)), d / "part_9.csv", 1.0)]

    with pytest.raises(SystemExit, match="still without output"):
        B.run_pool(always(tmp_path), 1, "test", rounds=0)
    B.run_pool(always(tmp_path), 1, "test")  # a resumed run finishes the rest
    assert (tmp_path / "part_9.csv").exists() and _calls(tmp_path).count("0") == 1


def test_an_exception_inside_a_job_still_stops_the_build(tmp_path):
    with pytest.raises(ValueError, match="a bug inside a job"):
        B.run_pool(_tasks(tmp_path, [(0, _raises)]), 1, "test")


def test_resume_skips_finished_parts(tmp_path):
    B.run_pool(_tasks(tmp_path, [(0, _write), (1, _write)]), 2, "test")
    (tmp_path / "part_1.csv").unlink()
    B.run_pool(_tasks(tmp_path, [(0, _raises), (1, _write)]), 2, "test")  # task 0 has output: never re-run
    assert _calls(tmp_path).count("0") == 1 and _calls(tmp_path).count("1") == 2


def test_budget_runs_one_heavy_job_at_a_time(tmp_path):
    tasks = [(k, _write, (k, str(tmp_path)), tmp_path / f"part_{k}.csv", 5.0) for k in range(3)]
    B.run_pool(tasks, 3, "test", budget_gb=6.0)
    assert sorted(_calls(tmp_path)) == ["0", "1", "2"]


def _stamp(run_id="rid", n=10):
    a = types.SimpleNamespace(run_id=run_id, export_series=None, export_combos=None)
    G = [[{"combo": "a+R0", "cfg_model": {}}, {"combo": "b+R0", "cfg_model": {}}]]
    return B.plan_stamp(a, G, (1, 2), n)


def test_plan_stamp_guards_a_reused_scratch(tmp_path):
    s = _stamp()
    assert s == _stamp() and s["sha256"] != _stamp(n=11)["sha256"] and s["sha256"] != _stamp(run_id="x")["sha256"]
    with pytest.raises(SystemExit, match="nothing to resume"):
        B.check_stamp(tmp_path, s, resume=True)
    assert B.check_stamp(tmp_path, s) == "fresh"
    assert json.loads((tmp_path / B.STAMP).read_text())["sha256"] == s["sha256"]
    assert B.check_stamp(tmp_path, s, resume=True) == "resumed"
    with pytest.raises(SystemExit, match="plan stamp differs"):
        B.check_stamp(tmp_path, _stamp(n=11))
    old = tmp_path / "old"
    old.mkdir()
    (old / "core_0.csv").write_text("x\n")
    with pytest.raises(SystemExit, match="no plan stamp"):
        B.check_stamp(old, s)


def test_auto_jobs():
    assert B.auto_jobs(1.8, avail_gb=14.0, cpus=12) == 6
    assert B.auto_jobs(1.8, avail_gb=14.0, cpus=4) == 4
    assert B.auto_jobs(3.0, avail_gb=2.5, cpus=12) == 1
    hl = [{"combo": "+".join(B.HEADLINE)}] + [{"combo": f"x{i}"} for i in range(15)]
    assert B.core_mem_gb(hl, B.SEEDS, B.N_PER_SEED) > B.core_mem_gb([{"combo": f"x{i}"} for i in range(16)], B.SEEDS, B.N_PER_SEED)


def _root(tmp_path):
    r = tmp_path / "repo"
    for f, txt in {
        "params_retal/a.csv": "1\n",
        "grid/inputs/cts_ifp_dependent_rows.csv": "r\n",
        "grid/cts_read_paths.csv": "p\n",
        "evidence/tables/t.csv": "e\n",
        "validation/restructure/px/CTS_INDEPENDENCE_px1.csv": "c\n",
        "grid/GRID.csv": "out\n",
        "model/m.py": "X = 1\n",
    }.items():
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text(txt)
    return r


def _rstamp(r, **kw):
    a = types.SimpleNamespace(
        run_id="rid", export_series=None, export_combos=None, probe_params=["p1"], probe_info={"p1": ("t", 1.0, "i")}, out=None, notes=None
    )
    for k, v in kw.items():
        setattr(a, k, v)
    return B.plan_stamp(a, [[{"combo": "a+R0", "cfg_model": {}}]], (1,), 10, root=r)


@pytest.mark.parametrize(
    "edit",
    [
        "params_retal/a.csv",
        "grid/inputs/cts_ifp_dependent_rows.csv",
        "grid/cts_read_paths.csv",
        "evidence/tables/t.csv",
        "validation/restructure/px/CTS_INDEPENDENCE_px1.csv",
        "params_econ/new.csv",
    ],
)
def test_an_uncommitted_input_edit_makes_resume_refuse(tmp_path, edit):
    r = _root(tmp_path)
    sc = tmp_path / "scratch"
    sc.mkdir()
    assert B.check_stamp(sc, _rstamp(r)) == "fresh"
    assert B.check_stamp(sc, _rstamp(r), resume=True) == "resumed"
    (r / edit).parent.mkdir(parents=True, exist_ok=True)
    (r / edit).write_text("changed\n")  # an edit or a new untracked file, never committed
    with pytest.raises(SystemExit, match="plan stamp differs.*inputs_sha256"):
        B.check_stamp(sc, _rstamp(r), resume=True)


def test_the_builds_own_outputs_and_the_probe_set(tmp_path):
    r = _root(tmp_path)
    s0 = _rstamp(r)
    (r / "grid/GRID.csv").write_text("a new grid\n")  # the build's own output: not an input
    (r / "model/__pycache__").mkdir()
    (r / "model/__pycache__/m.pyc").write_bytes(b"x")
    assert _rstamp(r)["sha256"] == s0["sha256"]
    assert _rstamp(r, probe_params=["p1", "p2"])["sha256"] != s0["sha256"]
    assert _rstamp(r, probe_info={"p1": ("t", 2.0, "i")})["sha256"] != s0["sha256"]
