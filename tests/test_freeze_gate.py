"""The freeze gate (F0, D-RS-PF206-01 / -02): grid/freeze.py refuses a worktree whose tree differs anywhere from the frozen commit (untracked
files included), a HEAD that is not the commit, an existing --dest that is not a clean worktree of this repository at the commit and a
scratch of another build; it launches grid.build in the fresh worktree and writes its scratch marker. grid.build records the tree's state
(git_head, the whole status, params_hash) first thing and writes it to the manifest; register-canonical refuses a manifest that is not a
clean build of --sha. On temporary git repos and manifests: no build is run."""

import json
import subprocess
import types

import pandas as pd
import pytest

from grid import build as B
from grid import freeze as F

FILES = {
    "params/a.csv": "param,value\nx,1\n",
    "params/b.csv": "param,value\ny,2\n",
    "params_resp/c.csv": "param\nz\n",
    "params_levels/levels.csv": "param\nl\n",
    "params_econ/replacement_cost.csv": "param\ne\n",
    "params_retal/retal_cost.csv": "param\nr\n",
    "params_china_econ/china_econ.csv": "param\nc\n",
    "library/params/a1_policies.csv": "param\np\n",
    "library/policies/match_s4281.yaml": "id: m\n",
    "configs/toy.yaml": "a: 1\n",
    "model/m.py": "X = 1\n",
    "pipeline/p.py": "\n",
    "grid/g.py": "\n",
    "econ/e.py": "\n",
    "draws/d.txt": "\n",
    "docs/n.txt": "n\n",
    "evidence/tables/parameter_grades.csv": "g\nA\n",
    "evidence/tables/parameter_rows.csv": "file\nparams/a.csv\nparams/b.csv\nparams_resp/c.csv\nparams_levels/levels.csv\n",
}


def _git(cwd, *args):
    return subprocess.run(
        ["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def _repo(r):
    for rel, text in FILES.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text)
    _git(r, "init", "-q")
    _git(r, "add", ".")
    _git(r, "commit", "-q", "-m", "base")
    return r


@pytest.fixture
def repo(tmp_path):
    return _repo(tmp_path / "repo")


def _sha(r):
    return _git(r, "rev-parse", "HEAD")


# --- the gate: the whole tree --------------------------------------------------------------------------------------------------------


def test_gate_passes_on_a_clean_tree_at_the_sha(repo):
    out = F.gate(repo, _sha(repo))
    assert out["head"] == _sha(repo) and out["status"] == ""


@pytest.mark.parametrize("change", sorted(FILES))
def test_gate_refuses_an_edit_anywhere(repo, change):
    """Every tracked file, inside the five frozen paths or not (params_resp, params_levels, library, econ, evidence/tables, docs, ...)."""
    (repo / change).write_text("edited\n")
    with pytest.raises(F.GateError, match="not empty"):
        F.gate(repo, _sha(repo))


@pytest.mark.parametrize(
    "new",
    [
        "params/new.csv",
        "params_levels/zz_new.csv",
        "library/policies/zz_new.yaml",
        "econ/zz_new.py",
        "model/zz_new.py",
        "docs/zz.txt",
        "zz_top.txt",
        "newdir/deep/x.csv",
    ],
)
def test_gate_refuses_an_untracked_file_anywhere(repo, new):
    (repo / new).parent.mkdir(parents=True, exist_ok=True)
    (repo / new).write_text("x\n")
    with pytest.raises(F.GateError, match="not empty") as e:
        F.gate(repo, _sha(repo))
    assert new in str(e.value)  # every untracked file listed (not only its folder)


def test_gate_refuses_a_head_that_is_not_the_sha(repo):
    first = _sha(repo)
    (repo / "docs" / "n.txt").write_text("next\n")
    _git(repo, "commit", "-q", "-am", "next")
    with pytest.raises(F.GateError, match="HEAD is"):
        F.gate(repo, first)


def test_resolve_refuses_a_name_that_is_no_commit(repo):
    assert F.resolve("HEAD", repo) == _sha(repo)
    with pytest.raises(F.GateError, match="not a commit"):
        F.resolve("deadbeef" * 5, repo)


# --- the worktree --------------------------------------------------------------------------------------------------------------------


def test_fresh_sparse_worktree_at_the_sha(repo, tmp_path):
    sha = _sha(repo)
    (repo / "params" / "a.csv").write_text("dirty in the source worktree\n")  # the source's edits never reach the fresh worktree
    wt = F.make_worktree(sha, tmp_path / "wt", repo, ["/*", "!/docs/"])
    assert F.gate(wt, sha)["head"] == sha
    assert (wt / "params" / "a.csv").read_text() == "param,value\nx,1\n"
    assert not (wt / "docs").exists()  # outside the sparse patterns
    assert F.make_worktree(sha, wt, repo) == wt  # a clean worktree at the sha is reused


def test_existing_dest_must_be_a_clean_worktree_of_this_repo_at_the_sha(repo, tmp_path):
    sha = _sha(repo)
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / ".git").write_text("gitdir: /nowhere\n")  # looks like a worktree, is not one
    with pytest.raises(F.GateError, match="not a worktree"):
        F.make_worktree(sha, plain, repo)
    (tmp_path / "plain2").mkdir()  # a plain directory
    with pytest.raises(F.GateError, match="not a worktree"):
        F.make_worktree(sha, tmp_path / "plain2", repo)
    other = _repo(tmp_path / "other")  # another repository's tree
    with pytest.raises(F.GateError, match="not a worktree"):
        F.make_worktree(_sha(other), other, repo)
    wt = F.make_worktree(sha, tmp_path / "wt", repo)
    (wt / "params_levels" / "zz.csv").write_text("x\n")  # dirty: refused on reuse
    with pytest.raises(F.GateError, match="not empty"):
        F.make_worktree(sha, wt, repo)
    (wt / "params_levels" / "zz.csv").unlink()
    (repo / "docs" / "n.txt").write_text("next\n")
    _git(repo, "commit", "-q", "-am", "next")
    with pytest.raises(F.GateError, match="HEAD is"):  # at another sha: refused
        F.make_worktree(_sha(repo), wt, repo)


def test_sparse_dest_missing_a_folder_the_build_reads_is_refused(repo, tmp_path):
    """D-RS-PF206-02a (R-1): git status is empty in a sparse worktree that leaves out library/policies; the gate refuses it, made fresh
    or reused."""
    sha = _sha(repo)
    wt = F.make_worktree(sha, tmp_path / "wt", repo, ["/*", "!/library/policies/"])
    assert not (wt / "library" / "policies").exists() and _git(wt, "status", "--porcelain") == ""
    with pytest.raises(F.GateError, match="library/policies/match_s4281.yaml"):
        F.gate(wt, sha)
    with pytest.raises(F.GateError, match="skip-worktree"):
        F.make_worktree(sha, wt, repo)  # reused: refused too
    ok = F.make_worktree(sha, tmp_path / "ok", repo, ["/*", "!/docs/"])  # a folder the build does not read: fine
    assert F.gate(ok, sha)["status"] == ""


def test_freeze_refuses_a_fresh_sparse_dest_missing_a_build_folder(repo, tmp_path, monkeypatch):
    """The gate runs on a fresh --dest too: a source worktree whose patterns leave out library/policies gives a refused dest."""
    monkeypatch.setattr(F, "ROOT", repo)
    monkeypatch.setattr(F, "sparse_patterns", lambda r: ["/*", "!/library/policies/"])
    with pytest.raises(F.GateError, match="skip-worktree"):
        F.main(["--sha", "HEAD", "--run-id", "rid", "--dest", str(tmp_path / "wt"), "--scratch", str(tmp_path / "s"), "--dry-run"])


def test_assume_unchanged_edit_is_refused(repo, tmp_path):
    sha = _sha(repo)
    wt = F.make_worktree(sha, tmp_path / "wt", repo)
    _git(wt, "update-index", "--assume-unchanged", "model/m.py")
    (wt / "model" / "m.py").write_text("X = 2\n")
    assert _git(wt, "status", "--porcelain") == ""  # git status hides it
    with pytest.raises(F.GateError, match="assume-unchanged"):
        F.gate(wt, sha)
    with pytest.raises(F.GateError, match="assume-unchanged"):
        F.make_worktree(sha, wt, repo)
    (wt / "model" / "m.py").write_text("X = 1\n")
    with pytest.raises(F.GateError, match="assume-unchanged"):  # the flag alone, unedited, is refused too
        F.gate(wt, sha)
    _git(wt, "update-index", "--no-assume-unchanged", "model/m.py")
    assert F.gate(wt, sha)["head"] == sha


def test_read_paths_cover_the_build():
    from grid import build as B_

    rp = F.read_paths()
    assert set(B_.PARAMS_HASH_DIRS) - {"library/params"} <= set(rp) and "library" in rp
    assert {"econ", "model", "pipeline", "grid", "configs", "draws", "evidence/tables", "validation/restructure", "research/D1E"} <= set(rp)
    assert {f"runs/{c['run_id']}" for c in B_.CANON_RUNS} <= set(rp)


def test_scratch_of_another_build_is_refused(tmp_path):
    s = tmp_path / "scratch"
    assert F.scratch_ok(s, "a" * 40, "run1") == "new"
    s.mkdir()
    assert F.scratch_ok(s, "a" * 40, "run1") == "new"
    (s / "core_0.csv").write_text("x\n")
    with pytest.raises(F.GateError, match="another build"):
        F.scratch_ok(s, "a" * 40, "run1")
    (s / F.MARKER).write_text(json.dumps({"sha": "a" * 40, "run_id": "run1"}))
    assert F.scratch_ok(s, "a" * 40, "run1") == "resume"
    with pytest.raises(F.GateError):
        F.scratch_ok(s, "b" * 40, "run1")
    with pytest.raises(F.GateError):
        F.scratch_ok(s, "a" * 40, "run2")


def test_command_is_jobs_3_and_the_scratch():
    cmd = F.command("py", "rid", F.SCRATCH)
    assert cmd == ["py", "-m", "grid.build", "--run-id", "rid", "--jobs", "3", "--scratch", str(F.SCRATCH)]
    assert F.command("py", "rid", F.SCRATCH, plan_only=True)[-1] == "--plan-only"


def _spy(monkeypatch):
    """subprocess.run in grid.freeze, recording every call; a grid.build launch is recorded and not run."""
    calls, real = [], subprocess.run

    def run(*a, **k):
        calls.append((list(map(str, a[0])), k.get("cwd")))
        if "grid.build" in calls[-1][0]:
            return subprocess.CompletedProcess(a[0], 0)
        return real(*a, **k)

    monkeypatch.setattr(F.subprocess, "run", run)
    return calls


def test_dry_run_builds_nothing(repo, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "ROOT", repo)
    calls = _spy(monkeypatch)
    wt, s = tmp_path / "wt", tmp_path / "scratch"
    assert F.main(["--sha", "HEAD", "--run-id", "rid", "--dest", str(wt), "--scratch", str(s), "--dry-run"]) == 0
    assert not any("grid.build" in c for c, _ in calls)
    assert not s.exists()
    assert "freeze gate passed" in capsys.readouterr().out
    (wt / "library" / "policies" / "zz.yaml").write_text("x\n")  # outside the five frozen paths: refused too
    with pytest.raises(F.GateError):
        F.main(["--sha", "HEAD", "--run-id", "rid", "--dest", str(wt), "--scratch", str(s), "--dry-run"])
    with pytest.raises(F.GateError, match="at most 3"):
        F.main(["--sha", "HEAD", "--run-id", "rid", "--jobs", "6", "--dest", str(tmp_path / "wt6"), "--dry-run"])
    assert not (tmp_path / "wt6").exists()


def test_the_build_runs_in_the_fresh_worktree_and_the_marker_is_written(repo, tmp_path, monkeypatch):
    monkeypatch.setattr(F, "ROOT", repo)
    (repo / "params" / "a.csv").write_text("the source tree's own edit\n")  # the source is dirty: the build must not run here
    calls = _spy(monkeypatch)
    wt, s = tmp_path / "wt", tmp_path / "scratch"
    assert F.main(["--sha", "HEAD", "--run-id", "rid", "--dest", str(wt), "--scratch", str(s), "--python", "py"]) == 0
    builds = [(c, cwd) for c, cwd in calls if "grid.build" in c]
    assert len(builds) == 1
    cmd, cwd = builds[0]
    assert cmd == F.command("py", "rid", s)
    assert cwd is not None and str(cwd) == str(wt) and str(cwd) != str(repo)
    m = json.loads((s / F.MARKER).read_text())
    assert m == {"sha": _sha(repo), "run_id": "rid", "worktree": str(wt)}
    assert F.scratch_ok(s, _sha(repo), "rid") == "resume"


# --- the build's record: tree_state, run(), manifest() -------------------------------------------------------------------------------


def test_params_hash_dirs_are_every_folder_the_build_loads():
    assert B.PARAMS_HASH_DIRS == ("params", "params_resp", "params_levels", "params_econ", "params_retal", "params_china_econ", "library/params")


def test_params_hash_reads_the_shas_tree_not_the_working_copy(repo):
    sha = _sha(repo)
    h = B.params_hash(None, repo)
    assert h == B.params_hash(sha, repo)
    for d in B.PARAMS_HASH_DIRS:
        f = next((repo / d).glob("*.csv"))
        keep = f.read_text()
        f.write_text(keep + "edited\n")
        assert B.params_hash(None, repo) != h, d
        assert B.params_hash(sha, repo) == h, d  # the commit's tree, whatever the working copy
        f.write_text(keep)
        (repo / d / "zz_added.csv").write_text("x\n")  # an added file changes it too
        assert B.params_hash(None, repo) != h, d
        assert B.params_hash(sha, repo) == h, d
        (repo / d / "zz_added.csv").unlink()
    assert B.params_hash(None, repo) == h
    (repo / "docs" / "n.txt").write_text("not a params folder\n")
    assert B.params_hash(None, repo) == h


def test_param_table_version_at_the_sha(repo):
    sha = _sha(repo)
    v = B.param_table_version(sha, repo)
    assert v == B.param_table_version(None, repo)
    (repo / "params_levels" / "levels.csv").write_text("param\nchanged\n")
    assert B.param_table_version(None, repo) != v and B.param_table_version(sha, repo) == v


def test_tree_state_lists_untracked_files(repo):
    s = B.tree_state(repo)
    assert s == {"git_head": _sha(repo), "git_status_porcelain": "", "params_hash": B.params_hash(_sha(repo), repo)}
    (repo / "params_levels" / "sub").mkdir()
    (repo / "params_levels" / "sub" / "zz.csv").write_text("x\n")
    (repo / "model" / "m.py").write_text("X = 2\n")
    s = B.tree_state(repo)
    assert "?? params_levels/sub/zz.csv" in s["git_status_porcelain"]  # each file, not only its folder
    assert " M model/m.py" in s["git_status_porcelain"]
    assert s["params_hash"] != B.params_hash(_sha(repo), repo)


class _Stop(Exception):
    pass


def test_run_records_the_tree_state_first(monkeypatch):
    """run() takes tree_state before it loads anything (stopped at setup)."""

    def stop():
        raise _Stop

    monkeypatch.setattr(B, "setup", stop)
    a = types.SimpleNamespace(seeds=[1], n=1, plan_only=True, run_id="x")
    with pytest.raises(_Stop):
        B.run(a)
    assert a.tree == B.tree_state()
    assert set(a.tree) == {"git_head", "git_status_porcelain", "params_hash"}


def test_manifest_writes_the_tree_state_and_external_inputs(tmp_path, monkeypatch):
    if not B.B1_CUTS.exists():
        pytest.skip("B1's cuts.parquet is not on this machine")
    tree = {"git_head": "f" * 40, "git_status_porcelain": "?? zz_untracked.csv\n", "params_hash": "e" * 64}
    monkeypatch.setattr(B, "external_inputs", lambda: {"/x/cuts.parquet": "d" * 64})
    cols = ["entry", "combo", "side", "axis", "line", "horizon", "p05", "p50", "p95", "mean", "share_over_1m", "status", "run_id"]
    a = types.SimpleNamespace(run_id="rid", scratch_dir=str(tmp_path), seeds=[1], n=1, out=str(tmp_path / "GRID.csv"), dirty=False, tree=tree)
    B.manifest(a, pd.DataFrame(columns=cols), {"stub": []}, [], {}, None)
    m = json.loads((tmp_path / "GRID_MANIFEST.json").read_text())
    assert {k: m[k] for k in tree} == tree
    assert m["external_inputs"] == {"/x/cuts.parquet": "d" * 64}
    assert m["params_hash_rule"] == B.PARAMS_HASH_RULE


def test_external_inputs_hash_the_step_draws(tmp_path, monkeypatch):
    v2 = tmp_path / "d438"
    f = v2 / "runs_x" / "seed1" / "S2_policed" / B.V2_NPZ
    f.parent.mkdir(parents=True)
    f.write_bytes(b"abc")
    (v2 / "runs_x" / "seed1" / "S2_policed" / "other.npz").write_bytes(b"no")
    monkeypatch.setattr(B, "V2_RUNS", v2)
    monkeypatch.setattr(B, "B1_CUTS", tmp_path / "cuts.parquet")
    (tmp_path / "cuts.parquet").write_bytes(b"cuts")
    import hashlib

    assert B.external_inputs() == {str(tmp_path / "cuts.parquet"): hashlib.sha256(b"cuts").hexdigest(), str(f): hashlib.sha256(b"abc").hexdigest()}


# --- register-canonical ---------------------------------------------------------------------------------------------------------------


def _clean(sha, root=None):
    return {
        "commit": sha,
        "git_head": sha,
        "git_status_porcelain": "",
        "params_hash": B.params_hash(sha, root),
        "param_table_version": B.param_table_version(sha, root),
    }


def test_register_checks(repo):
    sha = _sha(repo)
    m = _clean(sha, repo)
    assert B.register_checks(m, sha, repo) == []
    cases = {"git_head": "0" * 40, "commit": "0" * 40, "git_status_porcelain": "?? zz.csv\n", "params_hash": "0" * 64, "param_table_version": "000000000000"}
    for k, v in cases.items():
        bad = B.register_checks(dict(m, **{k: v}), sha, repo)
        assert bad and any(x.startswith(k) for x in bad), (k, bad)
    for k in ("git_head", "git_status_porcelain", "params_hash"):
        bad = B.register_checks({x: y for x, y in m.items() if x != k}, sha, repo)
        assert any("lacks" in x for x in bad), k
    import itertools

    for n in (1, 2):  # D-RS-PF206-02a: the flag accepts only a manifest with none of the three
        for ks in itertools.combinations(("git_head", "git_status_porcelain", "params_hash"), n):
            bad = B.register_checks({x: y for x, y in m.items() if x not in ks}, sha, repo, allow_pre_f0=True)
            assert any("accepts only a manifest with none" in x for x in bad), ks
    bad = B.register_checks(dict(m, git_status_porcelain=None), sha, repo)
    assert bad == ["git_status_porcelain is None: the build did not record its tree's status"]
    pre = {k: v for k, v in m.items() if k in ("commit", "param_table_version")}
    assert any("lacks" in x for x in B.register_checks(pre, sha, repo))
    assert B.register_checks(pre, sha, repo, allow_pre_f0=True) == []
    assert B.register_checks(dict(pre, param_table_version="0" * 12), sha, repo, allow_pre_f0=True)


def _register(tmp_path, monkeypatch, m, *extra):
    f = tmp_path / "GRID_MANIFEST.json"
    f.write_text(json.dumps({"run_id": "rid-test", "dirty": False, **m}))
    rr = tmp_path / "run_roles.csv"
    if not rr.exists():
        pd.DataFrame([{"seq": "1", "run_id": "old", "role": "canonical", "since": "2026-01-01", "decided_by": "x", "note": ""}]).to_csv(rr, index=False)
    monkeypatch.setattr(B, "MANIFEST", f)
    monkeypatch.setattr(B, "RUN_ROLES", rr)
    B.main(["register-canonical", "--run-id", "rid-test", "--decided-by", "test", *extra])
    return pd.read_csv(rr, dtype=str, keep_default_na=False)


def test_register_canonical_accepts_a_clean_build_of_the_sha(tmp_path, monkeypatch, capsys):
    sha = B.sh("git", "rev-parse", "HEAD")
    t = _register(tmp_path, monkeypatch, dict(_clean(sha), external_inputs={"/x/cuts.parquet": "d" * 64}), "--sha", sha)
    assert t.run_id.tolist() == ["old", "rid-test"] and sha[:12] in t.note.iloc[-1] and B.PRE_F0_NOTE not in t.note.iloc[-1]
    assert "d" * 64 + "  /x/cuts.parquet" in capsys.readouterr().out  # the external inputs are printed


@pytest.mark.parametrize(
    "over",
    [
        {"params_hash": "0" * 64},
        {"param_table_version": "000000000000"},
        {"git_status_porcelain": "?? zz\n"},
        {"git_head": "0" * 40},
        {"commit": "0" * 40},
        {"git_head": None},
    ],
)
def test_register_canonical_refuses_a_manifest_that_is_not_a_clean_build_of_the_sha(tmp_path, monkeypatch, over):
    sha = B.sh("git", "rev-parse", "HEAD")
    m = {k: v for k, v in dict(_clean(sha), **over).items() if v is not None}
    with pytest.raises(SystemExit, match="not a clean build"):
        _register(tmp_path, monkeypatch, m, "--sha", sha)
    assert pd.read_csv(tmp_path / "run_roles.csv", dtype=str).run_id.tolist() == ["old"]


def test_register_canonical_needs_the_sha_and_logs_a_pre_f0_manifest(tmp_path, monkeypatch, capsys):
    sha = B.sh("git", "rev-parse", "HEAD")
    pre = {"commit": sha, "param_table_version": B.param_table_version(sha)}
    with pytest.raises(SystemExit):
        _register(tmp_path, monkeypatch, _clean(sha))  # --sha is required
    with pytest.raises(SystemExit, match="lacks"):
        _register(tmp_path, monkeypatch, pre, "--sha", sha)
    with pytest.raises(SystemExit, match="accepts only a manifest with none"):  # one field present: refused even with the flag
        _register(tmp_path, monkeypatch, dict(pre, git_status_porcelain="?? zz\n"), "--sha", sha, "--allow-pre-f0-manifest")
    t = _register(tmp_path, monkeypatch, pre, "--sha", sha, "--allow-pre-f0-manifest")
    assert t.run_id.tolist() == ["old", "rid-test"] and B.PRE_F0_NOTE in t.note.iloc[-1]
    assert "WARNING" in capsys.readouterr().err
