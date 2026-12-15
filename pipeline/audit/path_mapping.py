"""Where a file that a record names by an old path is now: archive/PATH_MAPPING.csv (old path, new path, action, commit, reason).

Records keep the paths they were written with: the evidence rows' legacy_file (TEXT_DIFF.csv), the logs' and the reorganisation's
citations (RUNLOG.md:2060, SOURCING_LEADS.md, ...). Code that reads a file by such a path resolves it here, so the records are
never edited.

Usage: python -m pipeline.audit.path_mapping <old path> ...   (prints where each file is now)
"""

from __future__ import annotations

import csv
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAPPING = ROOT / "archive" / "PATH_MAPPING.csv"


@lru_cache(maxsize=1)
def moves() -> dict[str, str]:
    """Old path -> new path of every file the mapping records as moved."""
    with open(MAPPING, newline="") as fh:
        return {r["old_path"]: r["new_path"] for r in csv.DictReader(fh) if r["action"] == "moved"}


def current_path(old: str | Path) -> Path:
    """The file a repository-relative path names, where it is now: its new path if the mapping records it as moved, else itself."""
    rel = Path(old).as_posix()
    return ROOT / moves().get(rel, rel)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(current_path(arg).relative_to(ROOT))
