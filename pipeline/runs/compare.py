"""Compare a run folder with a reference run, file by file, and explain every difference or flag it.

For every file of the reference run (recursively): present in the new run? byte-identical (SHA-256)? If not, and it is a CSV, which
columns differ, how many cells, and by how much (numeric columns: largest absolute difference; text columns: cells that differ).
Differences are matched against the fix log's known effects (KNOWN below: a column pattern and the fix that explains it); a
difference no known effect explains is reported as unexplained, and so is a reference file missing from the new run. Files only
in the new run are listed (the reference may be incomplete, e.g. its p6sens Sobol step never finished in
runs/20261015-162419). Files the pipeline writes into a run folder after the model (PIPELINE_FILES: the Parquet exports in
outputs/, the .complete marker) are not compared: they are derived from the model's files, which are (FIX-003).

Writes <out>.csv (one row per file) and <out>.md (summary). Exit status 1 if any difference is unexplained or a file is missing.

Usage: python -m pipeline.runs.compare NEW_RUN [--reference runs/20261015-162419] [--steps p6,p6robust]
                                     [--out validation/reproduction/NAME] [--report-only]
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "runs" / "20261015-162419"
# Effects of logged fixes (docs/reorg/FIX_LOG.md): a difference confined to columns matching the pattern is explained by the fix.
KNOWN = [
    ("FIX-001", re.compile(r"(^|\|)west_stage($|\|)")),
]
# Files each step writes (a reproduction stopped after a step is compared on the files of the steps it ran).
STEP_FILES = {
    "audit": [r"^RANGE_AUDIT\.csv$"],
    "p6": [r"^headline_grid6\.csv$", r"^chain6\.csv$", r"^fade_loss6\.csv$", r"^fold_by_country6\.csv$", r"^rest_cost6\.csv$", r"^slice_"],
    "p6robust": [r"^ROBUSTNESS\.csv$", r"^p6_robustness_draws\.(csv|parquet)$", r"^mechanism_effects6\.csv$", r"^ROBUSTNESS_(VERDICTS|FLOORS)\.csv$"],
    "p6sens": [r"^p6_morris\.csv$", r"^p6_sobol\.csv$", r"^narrow_next\.csv$"],
    "always": [r"^config\.yaml$", r"^params_used\.csv$"],
}


# Written into a run folder by the pipeline, not by the model (pipeline.runs.outputs; the Snakefile's completion marker).
PIPELINE_FILES = re.compile(r"^(outputs/|\.complete$|\.p6\.complete$)")

CONFIG_KEYS_EXPLAINED = "run folder location (runs_dir), not a model setting"


def yaml_diff(a, b, path: str = "") -> list[str]:
    """Dotted keys whose values differ between two parsed YAML documents."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [k for key in sorted(set(a) | set(b), key=str) for k in yaml_diff(a.get(key), b.get(key), f"{path}.{key}" if path else str(key))]
    return [] if a == b else [path or "(root)"]


def sha(p: Path) -> str:
    """SHA-256 of a file."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def explain(cols: list[str]) -> str:
    """The known fixes that explain every differing column, or "" when any column is unexplained."""
    fixes = {fix for c in cols for fix, pat in KNOWN if pat.search(c)}
    if cols and all(any(pat.search(c) for _, pat in KNOWN) for c in cols):
        return "; ".join(sorted(fixes))
    return ""


def compare_csv(a: Path, b: Path) -> dict:
    """How a CSV differs from its reference: shape, differing columns, cell count and largest absolute difference."""
    A = pd.read_csv(a, dtype=str, keep_default_na=False)
    B = pd.read_csv(b, dtype=str, keep_default_na=False)
    if list(A.columns) != list(B.columns) or len(A) != len(B):
        return dict(kind="shape", detail=f"columns or rows differ ({A.shape} vs reference {B.shape})", columns="", max_abs_diff=np.nan, cells=np.nan)
    diff_cols, cells, worst = [], 0, float("nan")
    for c in A.columns:
        neq = A[c].to_numpy() != B[c].to_numpy()
        if not neq.any():
            continue
        diff_cols.append(c)
        cells += int(neq.sum())
        x, y = pd.to_numeric(A[c], errors="coerce"), pd.to_numeric(B[c], errors="coerce")
        both = neq & x.notna().to_numpy() & y.notna().to_numpy()
        if both.any():
            worst = float(np.nanmax([worst, np.abs(x[both].to_numpy() - y[both].to_numpy()).max()]))
    rows_differ = int((A != B).any(axis=1).sum())
    return dict(kind="values", detail=f"{cells} cells in {rows_differ} of {len(A)} rows", columns="; ".join(diff_cols), max_abs_diff=worst, cells=cells)


def main() -> None:
    """Compare a run's outputs with the reference run and write the differences."""
    ap = argparse.ArgumentParser()
    ap.add_argument("new")
    ap.add_argument("--reference", default=str(REFERENCE))
    ap.add_argument("--steps", default="", help="compare only the files of these steps (comma-separated; default: every file)")
    ap.add_argument("--out", default="")
    ap.add_argument("--report-only", action="store_true",
                    help="report differences without failing (phase 7: the model has changed since the reference, so they are expected)")
    a = ap.parse_args()
    new, ref = Path(a.new).resolve(), Path(a.reference).resolve()
    pats = [re.compile(p) for s in (a.steps.split(",") + ["always"] if a.steps else []) for p in STEP_FILES[s]]
    rel = lambda p, base: p.relative_to(base).as_posix()
    keep = lambda r: not PIPELINE_FILES.search(r) and (not pats or any(p.search(r.split("/")[0]) or p.search(r) for p in pats))
    ref_files = sorted(r for r in (rel(p, ref) for p in ref.rglob("*") if p.is_file()) if keep(r))
    new_files = sorted(r for r in (rel(p, new) for p in new.rglob("*") if p.is_file()) if keep(r))
    rows = []
    for r in ref_files:
        pa, pb = new / r, ref / r
        if not pa.exists():
            rows.append(dict(file=r, status="missing in the new run", explained_by="", detail="", columns="", max_abs_diff=np.nan))
            continue
        if sha(pa) == sha(pb):
            rows.append(dict(file=r, status="identical", explained_by="", detail="", columns="", max_abs_diff=np.nan))
            continue
        if r.endswith(".csv"):
            d = compare_csv(pa, pb)
            rows.append(dict(file=r, status="differs", explained_by=explain(d["columns"].split("; ") if d["columns"] else []),
                             detail=d["detail"], columns=d["columns"], max_abs_diff=d["max_abs_diff"]))
        elif r.endswith(".yaml"):
            keys = yaml_diff(yaml.safe_load(pa.read_text()), yaml.safe_load(pb.read_text()))
            rows.append(dict(file=r, status="differs", explained_by=CONFIG_KEYS_EXPLAINED if keys and set(keys) <= {"runs_dir"} else "",
                             detail="keys differ: " + ", ".join(keys), columns="", max_abs_diff=np.nan))
        else:
            rows.append(dict(file=r, status="differs", explained_by="", detail="bytes differ", columns="", max_abs_diff=np.nan))
    for r in sorted(set(new_files) - set(ref_files)):
        rows.append(dict(file=r, status="new (not in the reference)", explained_by="", detail="", columns="", max_abs_diff=np.nan))
    R = pd.DataFrame(rows)
    unexplained = R[((R.status == "differs") & (R.explained_by == "")) | (R.status == "missing in the new run")]
    out = Path(a.out) if a.out else ROOT / "build" / "reproduction" / new.name
    out.parent.mkdir(parents=True, exist_ok=True)
    R.to_csv(out.with_suffix(".csv"), index=False)
    counts = R.status.value_counts().to_dict()
    lines = [f"# Reproduction: {new.name} against {ref.name}", "",
             f"Files compared: {len(ref_files)} of the reference" + (f" (steps {a.steps})" if a.steps else "") + f"; {len(new_files)} in the new run.", "",
             "| Status | Files |", "|---|---|"] + [f"| {k} | {v} |" for k, v in counts.items()] + [""]
    d = R[R.status == "differs"]
    if len(d):
        lines += ["## Files that differ", "", "| File | Explained by | Detail | Columns | Largest numeric difference |", "|---|---|---|---|---|"]
        for x in d.itertuples():
            cols = x.columns if len(x.columns) < 120 else x.columns[:117] + "..."
            lines.append(f"| {x.file} | {x.explained_by or '**unexplained**'} | {x.detail} | {cols} | {'' if pd.isna(x.max_abs_diff) else f'{x.max_abs_diff:.3g}'} |")
        lines.append("")
    m = R[R.status == "missing in the new run"]
    if len(m):
        lines += ["## Files missing in the new run", ""] + [f"- {f}" for f in m.file] + [""]
    lines.append("Every difference is explained by a logged fix." if unexplained.empty else
                 f"**{len(unexplained)} files are missing or differ with no logged explanation.**")
    if a.report_only:
        lines += ["", "Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: "
                  "the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so "
                  "differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them."]
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if len(unexplained) and not a.report_only else 0)


if __name__ == "__main__":
    main()
