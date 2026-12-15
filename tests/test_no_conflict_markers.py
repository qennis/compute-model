"""No committed git conflict markers in tracked text files (D-RS-MDSWEEP-01f)."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = (".csv", ".py", ".yaml", ".yml", ".txt", ".toml", ".json", ".cfg")
SKIP = ("evidence/evkit/store/", "raw/sources/", "raw/filings/")


def _tracked():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        out = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file()]
    return [f for f in out if f.endswith(EXT) and not f.startswith(SKIP)]


def test_no_conflict_markers():
    bad = []
    for f in _tracked():
        p = ROOT / f
        if not p.is_file():
            continue
        for i, line in enumerate(p.read_bytes().split(b"\n"), 1):
            s = line.rstrip(b"\r")
            if s.startswith((b"<<<<<<< ", b">>>>>>> ")) or s == b"=======":
                bad.append(f"{f}:{i}")
    assert not bad, bad[:20]
