"""Which run is canonical and which is the reference, from evidence/tables/run_roles.csv (append-only).

The latest row for a role holds; the pipeline appends a `canonical` row when it registers the canonical run of the current inputs
(pipeline.runs.register). The database view `canonical_run` gives the same answer.

Usage: python -m pipeline.runs.roles [canonical | reference]   (prints the run id)
"""
from __future__ import annotations

import csv
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLES = ROOT / "evidence" / "tables" / "run_roles.csv"
COLUMNS = ["seq", "run_id", "role", "since", "decided_by", "note"]


def current(role: str) -> str:
    """The run id that holds `role` (canonical or reference) now: its latest row."""
    with open(ROLES, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["role"] == role]
    if not rows:
        raise SystemExit(f"no run holds the role {role} in {ROLES.relative_to(ROOT)}")
    return max(rows, key=lambda r: int(r["seq"]))["run_id"]


def append(run_id: str, role: str, decided_by: str, note: str) -> None:
    """Record that `run_id` now holds `role` (append-only; nothing is rewritten)."""
    with open(ROLES, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if rows and rows[-1]["run_id"] == run_id and rows[-1]["role"] == role:
        return
    with open(ROLES, "a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n").writerow(dict(seq=len(rows) + 1, run_id=run_id, role=role, since=date.today().isoformat(),
                                                            decided_by=decided_by, note=note))


if __name__ == "__main__":
    print(current(sys.argv[1] if len(sys.argv) > 1 else "canonical"))
