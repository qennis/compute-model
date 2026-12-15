"""Change history of every parameter row across the git history of params*/*.csv.

For each commit that touched a params file, in order, the values of every row are compared with the previous commit's;
a row's introduction and every change of low/central/high is recorded with the commit, its date and its subject.
Writes evidence/tables/parameter_history.csv. The parameters table's `owner` is the commit of the last value change.

Usage: python -m pipeline.derivations.history
"""

from __future__ import annotations

import csv
import io
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "tables" / "parameter_history.csv"


def git(*args: str) -> str:
    """Run a git command in the repo and return its stdout."""
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def main() -> None:
    """Write parameter_history.csv: each parameter's introduction and value changes over the params files' git history."""
    commits = git("log", "--reverse", "--format=%H%x09%cI%x09%s", "--", "params", "params_smic", "params_ymtc").strip().splitlines()
    state: dict[str, tuple[str, str, str]] = {}
    rows = []
    for line in commits:
        sha, date, subject = line.split("\t", 2)
        files = [
            f for f in git("ls-tree", "-r", "--name-only", sha).splitlines() if f.startswith(("params/", "params_smic/", "params_ymtc/")) and f.endswith(".csv")
        ]
        seen = set()
        for f in files:
            text = git("show", f"{sha}:{f}")
            for r in csv.DictReader(io.StringIO(text)):
                name = r.get("param", "")
                if not name:
                    continue
                vals = (r.get("value_low", ""), r.get("value_central", ""), r.get("value_high", ""))
                seen.add(name)
                if state.get(name) != vals:
                    rows.append(
                        dict(
                            param=name,
                            commit=sha[:7],
                            date=date,
                            subject=subject[:200],
                            file=f,
                            event="introduced" if name not in state else "values changed",
                            value_low=vals[0],
                            value_central=vals[1],
                            value_high=vals[2],
                        )
                    )
                    state[name] = vals
        for name in [n for n in state if n not in seen]:
            rows.append(
                dict(param=name, commit=sha[:7], date=date, subject=subject[:200], file="", event="removed", value_low="", value_central="", value_high="")
            )
            del state[name]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(commits)} commits, {len(rows)} events -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
