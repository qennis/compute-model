"""Provenance stamps: every figure and table carries the run id and git SHA it came from.

- provenance(run_id): "run <id> · code <sha>[+uncommitted] · parameters <the run's param_table_version>" for captions and footers
  (with a run, the parameter hash is the run's own, the SHA of its params_used.csv as evidence/tables/runs.csv records it
  (pipeline.runs.register); without one, "parameter table build <build/param_table_version.txt>", a different hash under its own name);
- params_changed(run_id): the rows whose low | central | high in the current params/*.csv differ from the run's params_used.csv;
- stamp_figure(fig, run_id): writes that line at the bottom of a matplotlib figure;
- stamp_table(df, run_id): returns the table with leading run_id, git_sha and parameter_version columns (machine-readable).
"""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def git_sha() -> str:
    """HEAD's short SHA, with "+uncommitted" when model, configs, params* or pipeline have uncommitted changes."""
    sha = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", "model", "configs", "params", "params_smic", "params_ymtc", "pipeline"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    return sha + ("+uncommitted" if dirty else "")


def param_version() -> str:
    """The current parameter table build's version (build/param_table_version.txt), or "unknown"."""
    f = ROOT / "build" / "param_table_version.txt"
    return f.read_text().strip() if f.exists() else "unknown"


def run_param_version(run_id: str) -> str | None:
    """The run's own param_table_version: the 12-character SHA-256 of runs/<run>/params_used.csv (pipeline.runs.register.row_for),
    else the value evidence/tables/runs.csv records for the run; None where neither is here."""
    import hashlib

    f = ROOT / "runs" / run_id / "params_used.csv"
    if f.exists():
        return hashlib.sha256(f.read_bytes()).hexdigest()[:12]
    t = ROOT / "evidence" / "tables" / "runs.csv"
    if t.exists():
        r = pd.read_csv(t, dtype=str, keep_default_na=False)
        x = r.loc[r.run_id == run_id, "param_table_version"]
        if len(x) and x.iloc[-1]:
            return x.iloc[-1]
    return None


def run_git_sha(run_id: str) -> str | None:
    """The run's own git_sha as evidence/tables/runs.csv records it (pipeline.runs.register), shortened to 7; None where absent."""
    t = ROOT / "evidence" / "tables" / "runs.csv"
    if not t.exists():
        return None
    r = pd.read_csv(t, dtype=str, keep_default_na=False)
    x = r.loc[r.run_id == run_id, "git_sha"] if "git_sha" in r.columns else r.iloc[:0, 0]
    return x.iloc[-1][:7] if len(x) and x.iloc[-1] else None


def provenance(run_id: str | None = None) -> str:
    """The provenance line. One name, one hash: with a run, the run's own parameter version (run_param_version); without, the
    parameter table build's version, under that name. The run's code SHA is shown beside the writer's where they differ."""
    pv = run_param_version(run_id) if run_id else None
    rs = run_git_sha(run_id) if run_id else None  # the code the run was made with, beside the code that wrote the page
    code = f"code {rs} (the run's; written by {git_sha()})" if rs and not git_sha().startswith(rs[:7]) else f"code {git_sha()}"
    parts = ([f"run {run_id}"] if run_id else []) + [code, f"parameters {pv}" if pv else f"parameter table build {param_version()}"]
    return " · ".join(parts)


def params_changed(run_id: str) -> list[str]:
    """The parameter rows whose low | central | high in the current params/*.csv differ from the run's params_used.csv
    (numerically; rows added or dropped since the run included), sorted; [] where the run's file is not here."""
    f = ROOT / "runs" / run_id / "params_used.csv"
    if not f.exists():
        return []
    cols = ["value_low", "value_central", "value_high"]
    read = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)  # noqa: E731
    then = read(f).drop_duplicates("param", keep="last").set_index("param")
    files = sorted((ROOT / "params").glob("*.csv"))
    if not files or not set(cols) <= set(then.columns):
        return []
    now = pd.concat([read(p) for p in files], ignore_index=True).drop_duplicates("param", keep="last").set_index("param")

    def same(a: str, b: str) -> bool:
        try:
            return float(a) == float(b)
        except ValueError:
            return a.strip() == b.strip()

    out = [p for p in then.index.intersection(now.index) if not all(same(then.at[p, c], now.at[p, c]) for c in cols)]
    return sorted(set(out) | set(then.index.symmetric_difference(now.index)))


def changed_note(run_id: str, k: int = 5) -> list[str]:
    """The header's note where the current parameter tables differ from the run's: which rows, and that the document
    describes the run, not the current tables. [] where nothing changed."""
    ch = params_changed(run_id)
    if not ch:
        return []
    names = ", ".join(f"`{p}`" for p in ch[:k]) + (f" and {len(ch) - k} more" if len(ch) > k else "")
    return [
        f"**Parameters changed since this run:** {len(ch)} row{'s' if len(ch) != 1 else ''} of the current parameter tables "
        f"({names}) {'differ' if len(ch) != 1 else 'differs'} from what run {run_id} drew; every figure here is the run's, and the next canonical run reads the change.",
        "",
    ]


def stamp_figure(fig, run_id: str | None = None) -> None:
    """Write the provenance line at the bottom right of a matplotlib figure."""
    fig.text(0.995, 0.005, provenance(run_id), ha="right", va="bottom", fontsize=6.5, color="#6b6b6b")


def stamp_table(df: pd.DataFrame, run_id: str | None = None) -> pd.DataFrame:
    """The table with leading run_id, git_sha and parameter_version columns."""
    out = df.copy()
    out.insert(0, "parameter_version", param_version())
    out.insert(0, "git_sha", git_sha())
    out.insert(0, "run_id", run_id or "")
    return out
