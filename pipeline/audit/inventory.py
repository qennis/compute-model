"""Inventory of every artefact in the repository.

Writes, under docs/audit/:
- inventory_files.csv: one row per file (path, size, SHA-256, git status, category, producer, consumers, reproducibility);
- inventory_runs.csv: one row per run folder under runs/ (commit that recorded it, steps inferred from its files, variant, canonical role).

Usage: python -m pipeline.audit.inventory [--no-hash]

Secret files (*apikey.txt, .env) are listed but never read or hashed.
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import hashlib
import os
import subprocess
from pathlib import Path

import yaml

from .path_mapping import current_path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "audit"
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".snakemake", ".mypy_cache", ".ruff_cache", "node_modules"}
SKIP_FILES = {".DS_Store"}
SECRET = ("*apikey.txt", ".env")

# The two tables below describe the tree as the reorganisation inventoried it (docs/audit/inventory_files.csv, inventory_runs.csv):
# files moved since are named by their old paths, as those records name them; archive/PATH_MAPPING.csv gives where each is now.
# Canonical runs by phase, as named in docs/RUNLOG.md status sections (the run each phase's status section reports on).
CANONICAL = {
    "20261009-164454": "toy v0 (TOY_MODEL_PROMPT.md); REPORT.md run",
    "20261009-192431": "revision 1 (TOY_MODEL_REVISION_1.md), the run the refinement loop started from",
    "20261010-012046": "overnight loop: final R1/R4 on reviewed code (cycle 9)",
    "20261012-043923": "refinement pass 2026-10-11/12: final canonical run (status section)",
    "20261012-224416": "phase 2 canonical run",
    "20261013-110621": "phase 3 canonical run",
    "20261014-002104": "phase 4 canonical run",
    "20261014-012535": "phase 4 sensitivity run",
    "20261014-ymtc-p4": "phase 4 YMTC backtest (scratchpad script ymtc_eval.py, recovered to archive/recovered_scratchpad/)",
    "20261014-smic-p5": "phase 5 SMIC backtest (scratchpad script smic5.py, recovered)",
    "20261015-000234": "phase 5 canonical run",
    "20261015-020638": "phase 5 severity-shape variant run (Tri(0,1,3.3), same seed)",
    "20261015-162419": "phase 6 canonical run (CURRENT canonical): audit, p6, p6robust, p6sens (Sobol half never finished)",
    "20261015-smic-p6": "phase 6 SMIC backtest with scanner slack (scratchpad script smic6.py, recovered) (CURRENT canonical backtest)",
}

# Ordered rules: the first matching glob wins. Each sets category, description, producer, consumers, reproducible.
RULES: list[tuple[str, dict]] = [
    (
        "*apikey.txt",
        dict(
            category="secret",
            description="API key (never read, printed or committed)",
            producer="Quinn",
            consumers="trade_data/scripts (read at runtime)",
            reproducible="n/a",
        ),
    ),
    (
        ".env",
        dict(
            category="secret",
            description="environment secrets (gitignored)",
            producer="reorganisation",
            consumers="pipeline (read at runtime)",
            reproducible="n/a",
        ),
    ),
    (".gitignore", dict(category="config", description="git ignore rules", producer="manual", consumers="git", reproducible="n/a")),
    (
        "ORGANIZER_PROMPT.md",
        dict(
            category="prompt", description="prompt for this reorganisation", producer="Quinn", consumers="this reorganisation", reproducible="n/a (instruction)"
        ),
    ),
    (
        "TOY_MODEL_*.md",
        dict(
            category="prompt",
            description="phase prompt (model build and refinement instructions)",
            producer="Quinn",
            consumers="the phase sessions; RUNLOG/ASSUMPTIONS",
            reproducible="n/a (instruction)",
        ),
    ),
    (
        "TRADE_DATA_PROMPT.md",
        dict(category="prompt", description="prompt for the trade-data pull", producer="Quinn", consumers="trade_data/", reproducible="n/a (instruction)"),
    ),
    (
        "docs/prompts/*",
        dict(category="prompt", description="prompt (moved from the top level)", producer="Quinn", consumers="history", reproducible="n/a (instruction)"),
    ),
    (
        "RUNLOG.md",
        dict(
            category="log",
            description="run log of every phase: cycles, debates, decisions, status sections with headline numbers",
            producer="model sessions (agent prose)",
            consumers="Quinn; ASSUMPTIONS; this audit",
            reproducible="no (prose); numbers quoted from run folders",
        ),
    ),
    (
        "ASSUMPTIONS.md",
        dict(
            category="log",
            description="structural assumptions by phase (prose)",
            producer="model sessions (agent prose)",
            consumers="Quinn; ODD/model card",
            reproducible="no (prose)",
        ),
    ),
    (
        "SOURCING_LEADS.md",
        dict(
            category="log",
            description="sourcing leads by pass: parameter, source, grade, what it suggests",
            producer="model sessions and sourcing subagents",
            consumers="params notes; range decisions",
            reproducible="no (prose); sources cited by URL",
        ),
    ),
    (
        "INDEX.md",
        dict(
            category="doc",
            description="index of the Oct 8 adversarial-pair research",
            producer="research session 2026-10-08",
            consumers="Quinn; phase prompts",
            reproducible="no (prose)",
        ),
    ),
    (
        "TEXT_DIFF.csv",
        dict(
            category="evidence",
            description="bill texts side by side, mapped to model parameters (phase 2, B1)",
            producer="phase-2 B1 subagent (manual reading of bill texts)",
            consumers="configs/toy.yaml scenario keys; ASSUMPTIONS phase 2",
            reproducible="no (manual); bill texts archived in raw/bills",
        ),
    ),
    (
        "RANGE_AUDIT.csv",
        dict(
            category="output",
            description="range audit of every numeric parameter (grade, width rule, regime span)",
            producer="python -m model.run --steps audit (canonical runs copy it to the top level)",
            consumers="range-rule decisions; RUNLOG",
            reproducible="yes (code)",
        ),
    ),
    (
        "ROBUSTNESS.csv",
        dict(
            category="output",
            description="share of draws in which each size claim holds, per spec and bottleneck rule (latest canonical robustness step)",
            producer="python -m model.run --steps p6robust (canonical)",
            consumers="RUNLOG status; claims",
            reproducible="yes (code)",
        ),
    ),
    (
        "requirements.txt",
        dict(
            category="env",
            description="partial pins of the model's Python dependencies (pre-uv)",
            producer="toy-model session",
            consumers=".venv",
            reproducible="n/a",
        ),
    ),
    (
        "model/*.py",
        dict(
            category="code",
            description="model code (china, west, core, scenarios, phase outputs, run entry point)",
            producer="model sessions",
            consumers="python -m model.run; tests",
            reproducible="n/a (source)",
        ),
    ),
    ("tests/*.py", dict(category="code", description="pytest suite of the model", producer="model sessions", consumers="pytest", reproducible="n/a (source)")),
    (
        "configs/toy.yaml",
        dict(
            category="config",
            description="main model config: flags, variants, scenario blocks (phase2..phase6), sampling, sensitivity settings",
            producer="model sessions (manual edits; d7cfg.py for decision 7)",
            consumers="python -m model.run",
            reproducible="n/a (source)",
        ),
    ),
    (
        "configs/*.yaml",
        dict(
            category="config",
            description="backtest config (YMTC, SMIC, light source)",
            producer="model sessions",
            consumers="backtest scripts",
            reproducible="n/a (source)",
        ),
    ),
    (
        "params/china_phase6.csv",
        dict(
            category="params",
            description="phase-6 parameter rows (Q1 scanner table, set-up event, coupling, Q2 yield curves, joint Dutch fold, rest headroom, B21 HBM vendors)",
            producer="mk6.py and d7.py (scratchpad scripts, recovered) from research/Q1 and research/Q2 tables and B21",
            consumers="model (load_params)",
            reproducible="yes (recovered scripts; verified in pipeline.derivations)",
        ),
    ),
    (
        "params/*.csv",
        dict(
            category="params",
            description="model parameter rows (low/central/high, unit, placeholder flag, ledger id, note)",
            producer="model sessions (manual edits from ledgers, sourcing and research)",
            consumers="model (load_params); RANGE_AUDIT",
            reproducible="no (manual) before the reorganisation; now generated by pipeline.derivations",
        ),
    ),
    (
        "params_smic/*.csv",
        dict(
            category="params",
            description="SMIC backtest parameter rows",
            producer="phase 4-6 sessions",
            consumers="configs/smic.yaml",
            reproducible="no (manual) before the reorganisation",
        ),
    ),
    (
        "params_ymtc/*.csv",
        dict(
            category="params",
            description="YMTC backtest parameter rows",
            producer="refinement loop",
            consumers="configs/ymtc.yaml",
            reproducible="no (manual) before the reorganisation",
        ),
    ),
    (
        "pair*/ledger_combined.csv",
        dict(
            category="evidence-legacy",
            description="adversarial-pair ledger, both sides, retracted rows dropped (Oct 8)",
            producer="overnight adversarial pairs (agents)",
            consumers="params ledger_id column; model.run ledger_grades(); evidence migration",
            reproducible="no (manual research); sources by URL",
        ),
    ),
    (
        "pair*/ledger_*.csv",
        dict(
            category="evidence-legacy",
            description="adversarial-pair ledger of one side (includes retracted rows)",
            producer="overnight adversarial pairs (agents)",
            consumers="evidence migration",
            reproducible="no (manual research)",
        ),
    ),
    (
        "pair*/*",
        dict(
            category="research-legacy",
            description="adversarial-pair memo, notes, finals and debate rounds",
            producer="overnight adversarial pairs (agents)",
            consumers="Quinn; toy-model prompt",
            reproducible="no (prose)",
        ),
    ),
    (
        "_shared/*",
        dict(
            category="research-legacy",
            description="protocol and scopes of the adversarial pairs",
            producer="research session 2026-10-08",
            consumers="pairs",
            reproducible="no (prose)",
        ),
    ),
    (
        "sourcing/*.pdf",
        dict(
            category="source-document",
            description="locally held source document (CTS DUV report, 2026)",
            producer="downloaded by Quinn/agents",
            consumers="B14, B20, Q3; raw layer",
            reproducible="re-fetchable",
        ),
    ),
    (
        "sourcing/*.csv",
        dict(
            category="evidence-legacy",
            description="sourcing-subagent values table (parameter, low, central, high, source, date, grade, notes) or episode/fab table",
            producer="sourcing subagents B1-B21 (phases 2-6)",
            consumers="params notes; evidence migration",
            reproducible="no (manual research); sources by URL or title",
        ),
    ),
    (
        "sourcing/*.md",
        dict(
            category="research-legacy",
            description="sourcing-subagent report",
            producer="sourcing subagents B1-B21",
            consumers="params notes; RUNLOG",
            reproducible="no (prose)",
        ),
    ),
    (
        "research/*_PROMPT.md",
        dict(category="prompt", description="research brief (Q1-Q7)", producer="Quinn", consumers="research orchestrations", reproducible="n/a (instruction)"),
    ),
    (
        "research/*/claims.csv",
        dict(
            category="evidence-legacy",
            description="graded, verified claims of a research question (quote, locator, grade, verifier status)",
            producer="research orchestration (researcher, verifier and checker agents)",
            consumers="evidence migration; derived research tables; params notes",
            reproducible="no (manual research); sources by URL",
        ),
    ),
    (
        "research/*/*/claims.csv",
        dict(
            category="evidence-legacy",
            description="graded, verified claims of a research question (Q6 inside Q4)",
            producer="research orchestration",
            consumers="evidence migration",
            reproducible="no (manual research)",
        ),
    ),
    (
        "research/*/work/sources/*",
        dict(
            category="source-text",
            description="text excerpt of a source saved by a research agent (URL and access date on the first line)",
            producer="research agents",
            consumers="verifiers; raw layer (locally held text); quote re-check",
            reproducible="re-fetchable (excerpt only)",
        ),
    ),
    (
        "research/*/*/work/sources/*",
        dict(
            category="source-text",
            description="text excerpt of a source saved by a research agent",
            producer="research agents",
            consumers="verifiers; raw layer; quote re-check",
            reproducible="re-fetchable (excerpt only)",
        ),
    ),
    (
        "research/*/work/*",
        dict(
            category="research-work",
            description="research intermediate (briefs, candidates, verdicts, checks, scripts)",
            producer="research agents",
            consumers="research synthesis",
            reproducible="partly (scripts present for some tables)",
        ),
    ),
    (
        "research/*/*/work/*",
        dict(category="research-work", description="research intermediate", producer="research agents", consumers="research synthesis", reproducible="partly"),
    ),
    (
        "research/*/curves/*",
        dict(
            category="research-derived",
            description="Q2 yield-curve model outputs (cliff.csv, operating-point sweep)",
            producer="research/Q2/model scripts",
            consumers="params/china_phase6.csv (mk6.py)",
            reproducible="yes (research/Q2/model)",
        ),
    ),
    (
        "research/*/model/*",
        dict(
            category="research-code",
            description="Q2 yield-curve model code",
            producer="Q2 research",
            consumers="research/Q2/curves",
            reproducible="n/a (source)",
        ),
    ),
    (
        "research/*/*.csv",
        dict(
            category="research-derived",
            description="research synthesis table (estimates, handoff tables) built from claims",
            producer="research synthesis (agents; some by scripts in work/)",
            consumers="params rows via model sessions (e.g. mk6.py for Q1/Q2)",
            reproducible="partly",
        ),
    ),
    (
        "research/*/*/*.csv",
        dict(
            category="research-derived",
            description="research synthesis table (Q6)",
            producer="research synthesis",
            consumers="params rows",
            reproducible="partly",
        ),
    ),
    (
        "research/*",
        dict(
            category="research-doc",
            description="research report, handoff, log or interview questions",
            producer="research orchestration",
            consumers="model phases",
            reproducible="no (prose)",
        ),
    ),
    (
        "trade_data/raw/*",
        dict(
            category="raw-trade",
            description="raw API response as cached by trade_data/scripts/common.py (response text)",
            producer="trade_data/scripts/pull.py (Comtrade, Census, Comext, e-Stat, GACC, HTS, ECB)",
            consumers="trade_data/scripts/load.py",
            reproducible="re-pullable (APIs; data may have been revised)",
        ),
    ),
    (
        "trade_data/clean/*",
        dict(
            category="processed-trade",
            description="cleaned trade tables",
            producer="trade_data/scripts/load.py",
            consumers="trade_data/scripts/analysis.py",
            reproducible="yes (code, from trade_data/raw)",
        ),
    ),
    (
        "trade_data/out/*",
        dict(
            category="output-trade",
            description="trade-data analysis outputs (stockpiling tests, litho imports from NL, shares, charts)",
            producer="trade_data/scripts/analysis.py, mirror.py",
            consumers="params (litho.M0, vintages, shares); ledgers; REPORT.md",
            reproducible="yes (code, from trade_data/clean)",
        ),
    ),
    (
        "trade_data/scripts/*",
        dict(
            category="code",
            description="trade-data pull, load and analysis scripts",
            producer="trade-data session 2026-10-08",
            consumers="trade_data/raw, clean, out",
            reproducible="n/a (source)",
        ),
    ),
    (
        "trade_data/*",
        dict(
            category="doc",
            description="trade-data report, HS mapping or mirror notes",
            producer="trade-data session",
            consumers="ledgers; params notes",
            reproducible="no (prose)",
        ),
    ),
    (
        "runs/*/p*_robustness_draws.*",
        dict(
            category="output-draws",
            description="per-draw claims under every spec and bottleneck rule (large; Parquet since the performance work, CSV before)",
            producer="python -m model.run --steps p*robust",
            consumers="ROBUSTNESS.csv, mechanism_effects*.csv",
            reproducible="yes (code at the recording commit)",
        ),
    ),
    (
        "runs/*/config.yaml",
        dict(
            category="output-meta",
            description="the config as run (variant included)",
            producer="python -m model.run",
            consumers="provenance",
            reproducible="yes",
        ),
    ),
    (
        "runs/*/params_used.csv",
        dict(category="output-meta", description="the parameter table as run", producer="python -m model.run", consumers="provenance", reproducible="yes"),
    ),
    (
        "runs/*",
        dict(
            category="output",
            description="model run output (tables, draws, charts)",
            producer="python -m model.run (or a backtest script) at the recording commit",
            consumers="RUNLOG status sections; claims",
            reproducible="yes (code at the recording commit); verified only for the current canonical run",
        ),
    ),
    (
        "archive/*",
        dict(
            category="archive",
            description="file moved or recovered by the reorganisation (see archive/PATH_MAPPING.csv)",
            producer="reorganisation",
            consumers="history",
            reproducible="n/a",
        ),
    ),
]


def classify(rel: str) -> dict:
    """The inventory rule (category, description, producer, consumers, reproducible) of the first pattern that matches a path."""
    for pat, info in RULES:
        if fnmatch.fnmatch(rel, pat):
            return info
    return dict(category="other", description="", producer="", consumers="", reproducible="")


def git_set(*args: str) -> set[str]:
    """The NUL-separated paths a git command prints, as a set."""
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return {line for line in out.split("\0") if line}


def sha256(path: Path) -> str:
    """SHA-256 of a file, read in 4 MB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def walk() -> list[str]:
    """Every file under the repo root (sorted), skipping the excluded directories and files."""
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if fn in SKIP_FILES or fn.endswith(".pyc"):
                continue
            files.append(str(Path(dirpath, fn).relative_to(ROOT)))
    return files


def run_steps(files: set[str]) -> str:
    """The model.run steps a run folder's files imply."""
    marks = [
        ("timeseries.csv", "central"),
        ("ensemble_bands.csv", "ensemble"),
        ("morris.csv", "morris"),
        ("sobol.csv", "sobol"),
        ("stress_corners.csv", "stress"),
        ("robustness_draws.csv", "robustness"),
        ("RANGE_AUDIT.csv", "audit"),
        ("regime_maps.csv", "maps"),
        ("p2_bands.csv", "p2"),
        ("p2_robustness_draws.csv", "p2robust"),
        ("p2_morris.csv", "p2sens"),
        ("p4_draws.csv", "p4"),
        ("p4_robustness_draws.csv", "p4robust"),
        ("p4_morris.csv", "p4sens"),
        ("p5_draws.csv", "p5"),
        ("mechanism_effects5.csv", "p5robust"),
        ("p5_morris.csv", "p5sens"),
        ("headline_grid6.csv", "p6"),
        ("mechanism_effects6.csv", "p6robust"),
        ("p6_morris.csv", "p6sens(morris)"),
        ("p6_sobol.csv", "p6sens(sobol)"),
        ("smic_backtest5_scores.csv", "smic5.py"),
        ("smic_backtest6_scores.csv", "smic6.py"),
        ("ymtc", "ymtc_eval.py"),
    ]
    names = {Path(f).name for f in files if "/" not in f}  # top-level files of the run folder only (slices hold copies)
    return ",".join(dict.fromkeys(step for mark, step in marks if mark in names or (mark == "ymtc" and any("ymtc" in n for n in names))))


def main() -> None:
    """Write the repository inventory (tracked, ignored and untracked files, classified and hashed)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-hash", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tracked = git_set("ls-files", "-z")
    ignored = git_set("ls-files", "-z", "--others", "--ignored", "--exclude-standard")
    rows = []
    for rel in walk():
        p = ROOT / rel
        secret = any(fnmatch.fnmatch(Path(rel).name, s) for s in SECRET)
        info = classify(rel)
        rows.append(
            dict(
                path=rel,
                top=rel.split("/")[0] if "/" in rel else "(root)",
                bytes=p.stat().st_size,
                sha256="(secret: not hashed)" if secret else ("" if args.no_hash else sha256(p)),
                git=("tracked" if rel in tracked else "ignored" if rel in ignored else "untracked"),
                **info,
            )
        )
    with open(OUT / "inventory_files.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    # run folders
    runlog = current_path("RUNLOG.md").read_text()
    runs = []
    for d in sorted(p for p in (ROOT / "runs").iterdir() if p.is_dir()):
        files = {str(f.relative_to(d)) for f in d.rglob("*") if f.is_file()}
        added = (
            subprocess.run(["git", "log", "--diff-filter=A", "--format=%h %cI", "--", f"runs/{d.name}"], cwd=ROOT, capture_output=True, text=True)
            .stdout.strip()
            .splitlines()
        )
        variant = ""
        if (d / "config.yaml").exists():
            try:
                variant = str(yaml.safe_load((d / "config.yaml").read_text()).get("variant", ""))
            except yaml.YAMLError:
                variant = "(unreadable)"
        runs.append(
            dict(
                run_id=d.name,
                recorded_in_commit=added[-1].split()[0] if added else "untracked",
                recorded_at=added[-1].split()[1] if added else "",
                n_files=len(files),
                bytes=sum((d / f).stat().st_size for f in files),
                steps_inferred=run_steps(files),
                variant=variant,
                runlog_mentions=runlog.count(d.name),
                canonical_role=CANONICAL.get(d.name, ""),
            )
        )
    with open(OUT / "inventory_runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(runs[0]))
        w.writeheader()
        w.writerows(runs)
    print(f"{len(rows)} files, {len(runs)} run folders -> {OUT}")


if __name__ == "__main__":
    main()
