"""The experts' copies of the elicitation questionnaire, and the collection of their answers (docs/elicitation/protocol.md).

The questionnaire has two modules (analysis_plan/decisions.yaml, D-HC-03), each put to its own experts and scored on its own seeds:
every question carries `module: equipment | west`. The equipment module (China's tools, parts and suppliers) uses the unsuffixed
file names; the West module (data-centre power and rare-earth magnets) has the same files with a `_west` suffix.

- build: from validation/elicitation/questionnaire.yaml, writes for each module the experts' copy (docs/elicitation/
  questionnaire_for_experts[_west].md: instructions, the scenario where the module uses it, every question of that module under a
  neutral code Q01, Q02, ... in a fixed shuffled order, seed and target questions mixed, with no answers, evidence ids or parameter
  names), its answer sheet (docs/elicitation/answer_sheet[_west].csv) and its key (validation/elicitation/question_key[_west].csv:
  code -> question id; never sent). Refuses, writing nothing, if a question has no known module or if any seed answer of either
  module appears in either module's copy.
- collect DIR [--module M]: reads each expert's completed answer sheet (DIR/<expert>.csv), maps the codes back to question ids with
  the module's key, checks q05 < q50 < q95, and writes validation/elicitation/answers[_west].csv for pipeline.validation.cooke.

Usage: python -m pipeline.validation.elicitation_package build | collect DIR [--module equipment|west]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
QFILE = ROOT / "validation" / "elicitation" / "questionnaire.yaml"
KEYDIR = ROOT / "validation" / "elicitation"
KEY = KEYDIR / "question_key.csv"
DOCS = ROOT / "docs" / "elicitation"
ORDER_SEED = 20261016
MODULES = ("equipment", "west")


def paths(module: str, docs: Path = DOCS, keydir: Path = KEYDIR) -> dict[str, Path]:
    """The files of one module's elicitation package (questionnaire, answer sheet, key, answers)."""
    s = "" if module == "equipment" else f"_{module}"
    return dict(
        copy=docs / f"questionnaire_for_experts{s}.md",
        sheet=docs / f"answer_sheet{s}.csv",
        key=keydir / f"question_key{s}.csv",
        answers=keydir / f"answers{s}.csv",
    )


def module_questions(doc: dict, module: str) -> list[dict]:
    """The module's questions, seeds, ranked targets, then specification questions (spec_questions; D-HC-38), in file order. Exits
    if any question has no known module."""
    qs = doc["seed_questions"] + doc["target_questions"] + (doc.get("spec_questions") or [])
    bad = [q["id"] for q in qs if q.get("module") not in MODULES]
    if bad:
        sys.exit(f"questions with no module ({' | '.join(MODULES)}): {bad}")
    return [q for q in qs if q["module"] == module]


def answer_strings(q: dict) -> set[str]:
    """The ways a seed answer could be written in a copy: as stored, and with thousands separators."""
    a = q["answer"]
    out = {str(a)}
    if isinstance(a, (int, float)) and abs(a) >= 1000:
        out.add(f"{a:,}")
    return out


def copy_text(doc: dict, module: str, qs: list[dict], key: pd.DataFrame) -> str:
    """The questionnaire's text for one module."""
    lines = [
        "# Questionnaire",
        "",
        "Thank you for taking part. For each question, give three numbers: a value you think is 5% likely to be above the true value",
        "(your 5th percentile), your best estimate (50th percentile, the median) and a value you think is 5% likely to be below it",
        "(95th percentile). Use the units given. If you have no idea, say so with a wide range rather than leaving a question out.",
        "",
        "Some questions have answers that are already recorded somewhere; others are about a future that has not happened. Please",
        "answer every question from your own knowledge, without looking anything up: the recorded answers are used to weigh",
        "everyone's judgements, so looking up an answer would only reduce the value of yours.",
        "",
    ]
    if doc.get("modules", {}).get(module, {}).get("uses_scenario", True):
        lines += ["## The scenario (for the questions about the future)", "", doc["scenario"].strip(), ""]
    else:
        lines += ["Each question about the future states the conditions it assumes.", ""]
    lines += [
        "## Questions",
        "",
        f"Write your answers in `{paths(module)['sheet'].name}` (one row per question code), or in the table under each question.",
        "",
    ]
    by_id = {q["id"]: q for q in qs}
    for r in key.itertuples():
        q = by_id[r.question_id]
        text = " ".join(q["question"].split())
        lines += [
            f"### {r.question_code}",
            "",
            text,
            "",
            f"Unit: {q['unit']}.",
            "",
            "| 5th percentile | median | 95th percentile |",
            "|---|---|---|",
            "| | | |",
            "",
        ]
    return "\n".join(lines)


def build(qfile: Path = QFILE, docs: Path = DOCS, keydir: Path = KEYDIR) -> None:
    """Write every module's questionnaire, answer sheet and question key."""
    doc = yaml.safe_load(qfile.read_text())
    made = {}
    for module in MODULES:
        qs = module_questions(doc, module)
        if not qs:
            continue
        order = np.random.default_rng(ORDER_SEED).permutation(len(qs))
        key = pd.DataFrame([dict(question_code=f"Q{i + 1:02d}", question_id=qs[j]["id"]) for i, j in enumerate(order)])
        made[module] = (copy_text(doc, module, qs, key), key, sum(q["kind"] == "seed" for q in qs))
    leaked = sorted(
        f"{q['id']} in the {m} copy" for q in doc["seed_questions"] for m, (text, _, _) in made.items() if any(s in text for s in answer_strings(q))
    )
    if leaked:
        sys.exit(f"an experts' copy contains seed answers: {leaked}")
    docs.mkdir(parents=True, exist_ok=True)
    keydir.mkdir(parents=True, exist_ok=True)
    for module, (text, key, n_seed) in made.items():
        p = paths(module, docs, keydir)
        key.to_csv(p["key"], index=False)
        pd.DataFrame(dict(question_code=key.question_code, q05="", q50="", q95="", comment="")).to_csv(p["sheet"], index=False)
        p["copy"].write_text(text)
        print(f"{module}: {len(key)} questions ({n_seed} seeds) -> {p['copy'].name}, {p['sheet'].name}; key in {p['key'].name}")


def collect(folder: Path, module: str = "equipment") -> None:
    """Collect the experts' answer sheets into one answers file, checking each answer."""
    p = paths(module)
    key = pd.read_csv(p["key"]).set_index("question_code").question_id
    rows, problems = [], []
    for f in sorted(folder.glob("*.csv")):
        a = pd.read_csv(f)
        for r in a.itertuples():
            if pd.isna(r.q05) or pd.isna(r.q50) or pd.isna(r.q95):
                problems.append(f"{f.stem} {r.question_code}: missing")
                continue
            if not (r.q05 < r.q50 < r.q95):
                problems.append(f"{f.stem} {r.question_code}: quantiles not increasing")
            rows.append(dict(expert=f.stem, question_id=key[r.question_code], q05=r.q05, q50=r.q50, q95=r.q95))
    pd.DataFrame(rows).to_csv(p["answers"], index=False)
    print(f"{len(rows)} answers from {len(set(r['expert'] for r in rows))} experts -> {p['answers'].relative_to(ROOT)}")
    if problems:
        print("problems:\n  " + "\n  ".join(problems))


def main() -> None:
    """Command line: build the elicitation package or collect its answers."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "collect"])
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--module", choices=MODULES, default="equipment")
    a = ap.parse_args()
    if a.cmd == "build":
        build()
    else:
        collect(Path(a.folder), a.module)


if __name__ == "__main__":
    main()
