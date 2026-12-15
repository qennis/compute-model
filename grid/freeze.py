"""The freeze gate (F0, D-RS-PF206-01 / -02): build the grid from a fresh worktree checked out at the frozen commit, never
from a working tree that may hold uncommitted edits.

    python -m grid.freeze --sha <sha> --run-id <id> [--dry-run] [--plan-only]

1. Make a fresh detached worktree at the sha (default ~/match_wt/freeze_<sha12>), with the sparse-checkout patterns of the worktree this
   file is in (none: a full checkout). An existing directory is used only if it is a worktree of this repository at exactly the sha
   with a clean tree (a plain directory or another repository's worktree is refused).
2. Refuse to run if HEAD there is not the sha, or `git status --porcelain` there (the WHOLE tree, untracked files included) is
   non-empty (D-RS-PF206-02: git_head plus a clean tree determines every in-repo input).
3. Refuse a scratch directory with files in it unless it holds this freeze's own marker (same sha and run id: a resumed build; grid.build
   skips the parts already in its scratch, so a stale scratch would put another build's results in this grid).
4. Run `python -m grid.build --run-id <id> --jobs 3 --scratch <scratch>` from that worktree. grid.build records `git rev-parse HEAD`,
   `git status --porcelain` and the params hash in GRID_MANIFEST.json; register-canonical --sha <sha> refuses a run whose git_head is
   not the sha, whose status was not empty, or whose params are not the sha's.

--dry-run makes the worktree and runs every check, prints the command and stops. --plan-only runs grid.build --plan-only there instead
of the build (it builds nothing and writes nothing). Without either flag it builds.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from pipeline.paths import data_dir, worktrees_dir

ROOT = Path(__file__).resolve().parents[1]
GATE_PATHS = ("params", "configs", "model", "pipeline", "grid")  # the original five; the gate now checks the whole tree (D-RS-PF206-02)
# the folders grid.build and the modules it imports read (D-RS-PF206-02a): no skip-worktree (sparse) entry may sit under them
READ_PATHS = (
    "params",
    "params_resp",
    "params_levels",
    "params_econ",
    "params_retal",
    "params_china_econ",
    "library",
    "econ",
    "model",
    "pipeline",
    "grid",
    "configs",
    "draws",
    "evidence/tables",
    "validation/restructure",
    "research/D1E",
)
JOBS = 3
SCRATCH = data_dir() / "grid_scratch"  # D-RS-RELCLEAN-02: the data root (pipeline.paths)
MARKER = "FREEZE.json"


class GateError(SystemExit):
    """A freeze-gate refusal (exit status 2 with the reason)."""

    def __init__(self, why: str):
        super().__init__(f"freeze gate: {why}")


def git(cwd: Path, *args: str, check: bool = True) -> str:
    """Run git in cwd and return stdout; raise on failure when check."""
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if check and r.returncode:
        raise GateError(f"git {' '.join(args)} failed in {cwd}: {r.stderr.strip()}")
    return r.stdout


def resolve(sha: str, repo: Path = ROOT) -> str:
    """The full commit id of sha (refused if it names no commit)."""
    out = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"], cwd=repo, capture_output=True, text=True)
    if out.returncode or not out.stdout.strip():
        raise GateError(f"{sha!r} is not a commit")
    return out.stdout.strip()


def sparse_patterns(repo: Path = ROOT) -> list[str] | None:
    """The sparse-checkout patterns of the worktree at repo (None: it is not sparse)."""
    if git(repo, "config", "--bool", "core.sparseCheckout", check=False).strip() != "true":
        return None
    f = Path(git(repo, "rev-parse", "--git-path", "info/sparse-checkout").strip())
    f = f if f.is_absolute() else repo / f
    return [x for x in f.read_text().splitlines() if x.strip() and not x.startswith("#")] if f.exists() else None


def _common_dir(path: Path) -> Path:
    d = Path(git(path, "rev-parse", "--git-common-dir").strip())
    return (d if d.is_absolute() else path / d).resolve()


def is_worktree_of(dest: Path, repo: Path) -> bool:
    """dest is the top level of a worktree of repo's repository."""
    if not (dest / ".git").exists():
        return False
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=dest, capture_output=True, text=True, check=False)
    if r.returncode or Path(r.stdout.strip()).resolve() != dest.resolve():
        return False
    return _common_dir(dest) == _common_dir(repo)


def make_worktree(sha: str, dest: Path, repo: Path = ROOT, patterns: list[str] | None = None) -> Path:
    """A detached worktree of repo at sha in dest (with the sparse patterns, where given). An existing dest is used only if it is a
    worktree of repo's repository, at exactly sha, with a clean whole tree (gate); anything else is refused."""
    if dest.exists():
        if not is_worktree_of(dest, repo):
            raise GateError(f"{dest} exists and is not a worktree of {repo}'s repository: pass a new --dest")
        gate(dest, sha)
        return dest
    if patterns is None:
        git(repo, "worktree", "add", "--detach", str(dest), sha)
        return dest
    git(repo, "worktree", "add", "--no-checkout", "--detach", str(dest), sha)
    git(dest, "sparse-checkout", "set", "--no-cone", *patterns)
    git(dest, "checkout", "--detach", sha)
    return dest


def gate(wt: Path, sha: str) -> dict:
    """The checks before a build in wt: HEAD is sha and nothing anywhere in the tree differs from it (`git status --porcelain`,
    untracked files included, is empty; D-RS-PF206-02). Returns what was checked (for the log); raises GateError otherwise."""
    head = git(wt, "rev-parse", "HEAD").strip()
    if head != sha:
        raise GateError(f"{wt}: HEAD is {head[:12]}, not {sha[:12]}")
    dirty = git(wt, "status", "--porcelain", "--untracked-files=all")
    if dirty.strip():
        raise GateError(f"{wt}: `git status --porcelain` is not empty (the whole tree must be the commit):\n{dirty}")
    # what git status does not see (D-RS-PF206-02a): files left out by a sparse checkout under the build's folders, and files marked
    # assume-unchanged (whose edits git status hides) anywhere
    skipped = [x[2:] for x in git(wt, "ls-files", "-t", "--", *read_paths()).splitlines() if x.startswith("S ")]
    if skipped:
        raise GateError(
            f"{wt}: {len(skipped)} file(s) the build reads are skip-worktree (left out by the sparse checkout), e.g. "
            f"{', '.join(skipped[:5])}: use a worktree whose patterns include {', '.join(read_paths())}"
        )
    assumed = [x[2:] for x in git(wt, "ls-files", "-v").splitlines() if x[:1].islower()]
    if assumed:
        raise GateError(f"{wt}: {len(assumed)} file(s) are marked assume-unchanged (git status hides their edits): {', '.join(assumed[:5])}")
    return {"head": head, "status": dirty}


def read_paths() -> tuple[str, ...]:
    """READ_PATHS and the canonical runs grid.build reads its headline comparison from."""
    from grid.build import CANON_RUNS

    return READ_PATHS + tuple(f"runs/{c['run_id']}" for c in CANON_RUNS)


def scratch_ok(scratch: Path, sha: str, run_id: str) -> str:
    """'new' (absent or empty), 'resume' (this freeze's own marker) or a GateError."""
    if not scratch.exists() or not any(scratch.iterdir()):
        return "new"
    m = scratch / MARKER
    if m.exists():
        d = json.loads(m.read_text())
        if d.get("sha") == sha and d.get("run_id") == run_id:
            return "resume"
    raise GateError(
        f"scratch {scratch} holds files of another build (no {MARKER} for {sha[:12]} / {run_id}): empty it or pass another "
        "--scratch (grid.build reuses the parts it finds there)"
    )


def command(python: str, run_id: str, scratch: Path, jobs: int = JOBS, plan_only: bool = False) -> list[str]:
    """The grid.build command line the gate runs in the frozen worktree."""
    cmd = [python, "-m", "grid.build", "--run-id", run_id, "--jobs", str(jobs), "--scratch", str(scratch)]
    return cmd + ["--plan-only"] if plan_only else cmd


def main(argv=None) -> int:
    """Command-line entry: run the freeze gate."""
    ap = argparse.ArgumentParser(prog="grid.freeze", description=__doc__.split("\n\n")[0])
    ap.add_argument("--sha", required=True, help="the frozen commit")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--dest", default=None, help="the fresh worktree (default ~/match_wt/freeze_<sha12>)")
    ap.add_argument("--scratch", default=str(SCRATCH))
    ap.add_argument("--jobs", type=int, default=JOBS)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--dry-run", action="store_true", help="make the worktree, run every check, print the command; build nothing")
    ap.add_argument("--plan-only", action="store_true", help="run grid.build --plan-only in the worktree (builds nothing)")
    a = ap.parse_args(argv)
    if a.jobs > JOBS:
        raise GateError(f"--jobs {a.jobs}: at most {JOBS} on the mini (memory)")
    sha = resolve(a.sha, ROOT)
    dest = Path(a.dest) if a.dest else worktrees_dir() / f"freeze_{sha[:12]}"
    wt = make_worktree(sha, dest, ROOT, sparse_patterns(ROOT))
    checked = gate(wt, sha)
    scratch = Path(a.scratch).expanduser()
    state = scratch_ok(scratch, sha, a.run_id)
    cmd = command(a.python, a.run_id, scratch, a.jobs, a.plan_only)
    print(f"freeze gate passed: {wt} at {checked['head'][:12]}; `git status --porcelain` empty (whole tree); scratch {scratch} ({state})")
    print("command (cwd " + str(wt) + "): " + " ".join(cmd), flush=True)
    if a.dry_run:
        return 0
    if not a.plan_only:
        scratch.mkdir(parents=True, exist_ok=True)
        (scratch / MARKER).write_text(json.dumps({"sha": sha, "run_id": a.run_id, "worktree": str(wt)}))
    return subprocess.run(cmd, cwd=wt, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
