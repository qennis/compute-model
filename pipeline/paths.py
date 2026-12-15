"""Where the data outside the repository lives (D-RS-RELCLEAN-02).

Every root a script reads or writes outside the checkout is resolved here, the same way for each:

    1. the environment variable, if set (MATCH_DATA_DIR, MATCH_COMMS_DIR, ...);
    2. else a folder inside the checkout: data/ for the data root (shipped with the release: the grid's and the figures'
       inputs), data_ext/... (gitignored) for the others. Records written before the release name the maintainer's data
       root as ~/match_data: read it as $MATCH_DATA_DIR (data/ in a clone).

require() and missing() turn an absent input into an error that names the input and the command that makes it.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DATA_EXT = REPO / "data_ext"


def _root(env: str, legacy: str, local: Path) -> Path:
    """The environment variable if set, else the folder inside the checkout (release 1.0.0: the maintainer's legacy folders in
    the home directory are no longer consulted, so a clone never reads data from outside itself unless told to)."""
    v = os.environ.get(env)
    if v:
        return Path(v).expanduser()
    return local


def data_dir() -> Path:
    """Large run inputs and outputs (step draws, cuts, per-draw exports, captures): $MATCH_DATA_DIR, else the shipped data/ folder."""
    return _root("MATCH_DATA_DIR", "match_data", REPO / "data")


def comms_dir() -> Path:
    """Briefs, staged claims and capture manifests handed between lanes: $MATCH_COMMS_DIR, else data_ext/comms/."""
    return _root("MATCH_COMMS_DIR", "match_comms", DATA_EXT / "comms")


def private_dir() -> Path:
    """Private files that never enter git: $MATCH_PRIVATE_DIR, else data_ext/private/."""
    return _root("MATCH_PRIVATE_DIR", "match_private", DATA_EXT / "private")


def release_dir() -> Path:
    """The release pack being assembled (an output folder): $MATCH_RELEASE_DIR, else build/release/."""
    return _root("MATCH_RELEASE_DIR", "match_release", REPO / "build" / "release")


def worktrees_dir() -> Path:
    """The maintainer's other worktrees: $MATCH_WORKTREES_DIR, else the checkout's parent folder."""
    return _root("MATCH_WORKTREES_DIR", "match_wt", REPO.parent)


def main_repo() -> Path:
    """The maintainer's main checkout (its evidence store and raw payloads): $MATCH_REPO, else this checkout."""
    return _root("MATCH_REPO", "MATCH", REPO)


def missing(items) -> list[str]:
    """[(path, what, command)] -> one line per absent path: what it is and the command that makes it."""
    return [f"  missing {what}: {p}\n    make it with: {cmd}" for p, what, cmd in items if not Path(p).exists()]


def require(path, what: str, command: str) -> Path:
    """path if it exists; else SystemExit naming the input and the command that makes it."""
    lines = missing([(path, what, command)])
    if lines:
        raise SystemExit("an external input is missing (set MATCH_DATA_DIR, or see the README):\n" + "\n".join(lines))
    return Path(path)
