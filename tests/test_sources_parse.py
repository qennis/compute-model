"""Every tracked Python file outside the historical folders parses (the lint target covers only part of the tree)."""

import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Recovered scratch and research notebooks kept as found; not part of the runnable code.
HISTORICAL = ("archive/", "research/")


def test_every_tracked_python_file_parses():
    files = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    bad = []
    for rel in files:
        if rel.startswith(HISTORICAL):
            continue
        path = ROOT / rel
        if not path.exists():  # sparse checkouts leave some folders out
            continue
        try:
            ast.parse(path.read_bytes(), rel)
        except SyntaxError as err:
            bad.append(f"{rel}:{err.lineno}")
    assert not bad, bad
