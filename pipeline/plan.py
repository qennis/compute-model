"""The analysis plan: freeze it, register deviations, and check that nothing changed without one.

- `freeze`: record the SHA-256 of analysis_plan/analysis_plan.yaml, the date and the commit in analysis_plan/frozen.json.
- `register-past`: write analysis_plan/deviations.yaml from the audit's register of post-outcome choices
  (docs/audit/deviations_register.csv), each marked as registered retrospectively.
- `check`: the plan's hash must equal the frozen hash, or the new_plan_sha256 of the latest deviation; and the plan must agree
  with the config the model reads (spec set, thresholds, months and quarters grids); and no file of analysis_plan/ (decisions.yaml
  above all) may hold a merge-conflict marker line (D-RS-HYG-03). Part of `make check`.

Usage: python -m pipeline.plan freeze | register-past | check
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "analysis_plan" / "analysis_plan.yaml"
FROZEN = ROOT / "analysis_plan" / "frozen.json"
DEVIATIONS = ROOT / "analysis_plan" / "deviations.yaml"
REGISTER = ROOT / "docs" / "audit" / "deviations_register.csv"


def plan_sha() -> str:
    """SHA-256 of the analysis plan file."""
    return hashlib.sha256(PLAN.read_bytes()).hexdigest()


def freeze() -> None:
    """Record the plan's SHA-256, today's date and the current commit in the frozen-plan file."""
    commit = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    FROZEN.write_text(
        json.dumps(
            {"sha256": plan_sha(), "frozen_at": date.today().isoformat(), "commit_before_freeze": commit, "file": "analysis_plan/analysis_plan.yaml"}, indent=1
        )
        + "\n"
    )
    print("frozen:", plan_sha())


def register_past() -> None:
    """Write the retrospectively registered past deviations into the deviations file."""
    rows = list(csv.DictReader(open(REGISTER, newline="")))
    devs = []
    for r in rows:
        devs.append(
            dict(
                id=r["id"],
                type="past (registered retrospectively on 2026-10-16 by the reorganisation)",
                date=r["date"],
                phase=r["phase_cycle"],
                category=r["category"],
                change=r["choice"],
                flag_or_variant=r["flag_or_variant"],
                outcome_seen_first=r["outcome_seen_first"],
                results_seen_first=r["seen_first"],
                decided_by=r["decided_by"],
                status_now=r["status_now"],
                evidence={"quote": r["evidence_quote"], "location": r["evidence_location"]},
                notes=r["notes"],
            )
        )
    # The description is kept as the record wrote it: its RUNLOG.md and ASSUMPTIONS.md are now docs/RUNLOG.md and
    # docs/ASSUMPTIONS.md (archive/PATH_MAPPING.csv).
    doc = {
        "description": (
            "Deviations from the analysis plan. Past deviations are structural choices made after an outcome had been seen, "
            "or settled by an internal two-agent debate, before the plan existed (docs/audit/deviations_register.csv: 135 found "
            "by reading RUNLOG.md, ASSUMPTIONS.md and the phase prompts; every quote checked at its cited line). Future changes to "
            "the plan are added below with type 'new', the date, the reason, whether results were seen first, and new_plan_sha256."
        ),
        "fields": {
            "results_seen_first": "yes (the log says so) / likely (the choice followed directly from inspecting a result) / debate (settled by a two-agent debate, usually on model runs) / no / unclear"
        },
        "deviations": devs,
    }
    DEVIATIONS.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=160))
    print(len(devs), "past deviations ->", DEVIATIONS.relative_to(ROOT))


# A merge-conflict marker line: git's '<<<<<<< ', '||||||| ' (diff3 base), '>>>>>>> ', or '=======' alone (D-RS-HYG-03 (b)).
MARKER_STARTS = ("<<<<<<< ", "||||||| ", ">>>>>>> ")


def is_marker_line(line: str) -> bool:
    """True for a git merge-conflict marker line."""
    s = line.rstrip("\r\n")
    return s.startswith(MARKER_STARTS) or s == "======="


def marker_files() -> list[Path]:
    """The files the plan check reads for conflict markers: every .yaml / .yml under analysis_plan/ (decisions.yaml among them)."""
    return sorted(p for p in (ROOT / "analysis_plan").rglob("*") if p.suffix in (".yaml", ".yml") and p.is_file())


def marker_lines(path: Path) -> list[int]:
    """Line numbers (1-based) of merge-conflict marker lines in a file."""
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        return [i for i, line in enumerate(fh, 1) if is_marker_line(line)]


def check() -> None:
    """Fail on merge-conflict markers, a plan changed without a deviation, an incomplete deviation, or a plan that disagrees with its config."""
    problems = []
    for f in marker_files():
        hits = marker_lines(f)
        if hits:
            name = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
            problems.append(f"{name}: merge-conflict marker line(s) at {hits[:10]}{' ...' if len(hits) > 10 else ''} (resolve the merge before committing)")
    frozen = json.loads(FROZEN.read_text())
    devs = (yaml.safe_load(DEVIATIONS.read_text()) or {}).get("deviations", []) if DEVIATIONS.exists() else []
    allowed = [frozen["sha256"]] + [d["new_plan_sha256"] for d in devs if d.get("new_plan_sha256")]
    if plan_sha() != allowed[-1]:
        problems.append("analysis_plan.yaml changed without a deviation recording its new SHA-256 (add one to analysis_plan/deviations.yaml)")
    for d in devs:
        if str(d.get("type", "")).startswith("new"):
            for k in ("date", "change", "reason", "results_seen_first", "new_plan_sha256"):
                if not d.get(k):
                    problems.append(f"deviation {d.get('id')}: missing {k}")
    plan = yaml.safe_load(PLAN.read_text())
    cfg = yaml.safe_load(open(ROOT / plan["config"]))
    p6, rob = cfg["phase6"], cfg["robustness"]
    agree = [
        ("spec set", plan["robustness_rule"]["specs"], p6["specs"]),
        ("months thresholds", plan["definitions"]["months_thresholds"], p6["months"]),
        ("claim quarters", plan["definitions"]["claim_quarters"], p6["claim_quarters"]),
        ("robust share", plan["robustness_rule"]["robust_share"], rob["robust_share"]),
        ("fragile share", plan["robustness_rule"]["fragile_share"], rob["fragile_share"]),
        ("bottleneck rules", plan["robustness_rule"]["bottleneck_rules"], rob["bottleneck_modes"]),
        ("draws", plan["definitions"]["draws"], cfg["stochastic"]["draws"]),
        ("policies", plan["slices"]["reallocation_policy"], p6["policies"]),
        ("setup_p slices", plan["slices"]["setup_p"], p6["slices"]["p"]),
        ("operating-point slices", plan["slices"]["smic_operating_point"], p6["slices"]["smic_op"]),
        ("H2 pairs", [list(x) for x in next(c for c in plan["claims"] if c["id"] == "H2")["pairs"]], [list(x) for x in p6["robust_pairs"]]),
    ]
    for label, a, b in agree:
        if a != b:
            problems.append(f"plan and config disagree on {label}: {a} vs {b}")
    print(f"analysis plan: sha256 {plan_sha()[:16]}; {len(devs)} deviations registered; {len(problems)} problem(s)")
    for p in problems:
        print("  " + p)
    sys.exit(1 if problems else 0)


def main() -> None:
    """Command line: freeze, register-past or check."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["freeze", "register-past", "check"])
    a = ap.parse_args()
    {"freeze": freeze, "register-past": register_past, "check": check}[a.cmd]()


if __name__ == "__main__":
    main()
