"""No merge-conflict marker is committed (D-RS-HYG-03 (b)).

A merge with conflict markers was once committed in analysis_plan/decisions.yaml and the plan check passed. This test fails
if any git-tracked text file (.yaml / .yml, .csv, .py, .json, .jsonl, .toml) holds a line that starts with '<<<<<<< ', '||||||| ' or
'>>>>>>> ', or is '=======' alone (a trailing CR ignored). It reads both the working tree and the index (the staged blobs), so a
file outside a sparse checkout is still read. D-RS-HYG-03b adds *.lock, Makefile, *.sh, *.cfg, *.txt and *.ini, and skips raw/ and
evidence/evkit/store/ (captured payloads). `python -m pipeline.plan check` fails on such a line in analysis_plan/ too.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from pipeline import plan

ROOT = Path(__file__).resolve().parents[1]
GLOBS = [
    "*.yaml",
    "*.yml",
    "*.csv",
    "*.py",
    "*.json",
    "*.jsonl",
    "*.toml",
    "*.lock",
    ":(glob)**/Makefile",
    "*.sh",
    "*.cfg",
    "*.txt",
    "*.ini",
]  # D-RS-HYG-03b: lock, Makefile, sh, cfg, txt, ini
# Captured third-party payloads may legitimately hold such lines (D-RS-HYG-03b); nothing else is excluded.
EXCLUDE = [":(exclude)raw/", ":(exclude)evidence/evkit/store/"]
# git grep pre-filter (ERE); each hit is then checked exactly by plan.is_marker_line.
PATTERN = r"^(<<<<<<< |\|\|\|\|\|\|\| |>>>>>>> |=======)"


def _hits(cached: bool, root: Path = ROOT) -> list[str]:
    cmd = ["git", "grep", *(["--cached"] if cached else []), "-I", "-n", "-E", "-e", PATTERN, "--", *GLOBS, *EXCLUDE]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace")
    assert r.returncode in (0, 1), r.stderr  # 1: no match
    out = []
    for line in r.stdout.splitlines():
        if cached and line.startswith(":"):
            line = line[1:]
        path, _, rest = line.partition(":")
        _, _, text = rest.partition(":")
        if plan.is_marker_line(text):
            out.append(f"{path}:{rest.partition(':')[0]}")
    return out


@pytest.mark.parametrize("cached", [False, True], ids=["worktree", "index"])
def test_no_tracked_text_file_holds_a_conflict_marker(cached: bool) -> None:
    hits = _hits(cached)
    assert not hits, f"merge-conflict marker lines in tracked files: {hits[:20]}"


@pytest.mark.parametrize(
    "line,expected",
    [
        ("<<<<<<< HEAD\n", True),
        (">>>>>>> restructure/integration\n", True),
        ("=======\n", True),
        ("=======\r\n", True),
        ("||||||| merged common ancestors\n", True),
        ("========\n", False),
        ("x =======\n", False),
        ("<<<<<<<HEAD\n", False),
        ("# =======\n", False),
        ("  - id: D-1\n", False),
    ],
)
def test_marker_line_rule(line: str, expected: bool) -> None:
    assert plan.is_marker_line(line) is expected


def _run_check(monkeypatch: pytest.MonkeyPatch, files: list[Path]) -> tuple[int, str]:
    import contextlib
    import io

    monkeypatch.setattr(plan, "marker_files", lambda: files)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), pytest.raises(SystemExit) as ex:
        plan.check()
    return ex.value.code, buf.getvalue()


def test_plan_check_fails_on_markers_in_decisions_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clean = (ROOT / "analysis_plan" / "decisions.yaml").read_text()
    head = clean[:2000].rsplit("\n", 1)[0] + "\n"
    d = tmp_path / "analysis_plan"
    d.mkdir()
    bad = d / "decisions.yaml"
    bad.write_text(head + "<<<<<<< HEAD\n- id: D-X\n=======\n- id: D-Y\n>>>>>>> restructure/integration\n")
    code, out = _run_check(monkeypatch, [bad])
    assert code == 1 and "merge-conflict marker" in out and "decisions.yaml" in out
    good = d / "clean.yaml"
    good.write_text(head)
    code, out = _run_check(monkeypatch, [good])
    assert code == 0, out


def test_plan_check_reads_decisions_yaml() -> None:
    assert ROOT / "analysis_plan" / "decisions.yaml" in plan.marker_files()


def test_wider_globs_and_exclusions(tmp_path: Path) -> None:
    """D-RS-HYG-03b: a marker in uv.lock, a Makefile, .sh/.cfg/.txt/.ini is caught; the same line under raw/ or the evkit store is not."""

    def git(*a: str) -> None:
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    marked = ["uv.lock", "Makefile", "sub/Makefile", "run.sh", "setup.cfg", "requirements.txt", "pytest.ini"]
    skipped = ["raw/sources/S-1/payload.txt", "evidence/evkit/store/ab/C-1/payload.csv"]
    for rel in marked + skipped + ["clean.lock"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("a\n" + ("" if rel == "clean.lock" else "<<<<<<< HEAD\n") + "b\n")
    git("add", "-A")
    for cached in (False, True):
        assert sorted(h.rsplit(":", 1)[0] for h in _hits(cached, tmp_path)) == sorted(marked)
