"""The elicitation targets by the questionnaire's selection rule (validation/elicitation/questionnaire.yaml, `selection`), on the
current ranking (the conditional measure of pipeline.validation.voi; D186).

The rule: the `selection.n_targets` learnable parameters with the largest value of information (validation/results/worth_learning.csv,
voi_score) among those whose derivation is a judgement with grade C, D or none and that an expert can answer as an observable quantity.
The model's own constructs are not candidates (the ranking already holds only learnable quantities); a parameter that is not an
observable quantity is named, with the reason, under `selection.not_observable` and skipped. Taken in rank order.

Leg 2 (D-HC-38): beside the ranked targets, at most `selection.spec_leg.max_per_version` questions (`spec_questions`) that decide
between live specifications binding a headline cell. Each names the decision-register entries that put it there
(analysis_plan/decisions.yaml) and at least two live specifications it decides between (validation/robustness/spec_classes.csv,
class live). It may ask a row the default does not read, a row set by transformation or bounding when one of its decisions names
that row or the question, or a structural switch (parameter null, with a `structural` text saying how the answer maps to which
specification holds). It never displaces a ranked target: leg 1 is selected without it, and a leg-2 question may not ask a leg-1
target's row.

Writes validation/results/elicitation_targets.csv: every parameter down to the last target, whether it is eligible (and why not),
whether it is a target, and the question that asks it (the questionnaire's target question naming it; '' if none is written yet);
then the leg-2 questions. Column `leg` (1 or 2); `decision`, the entries naming a leg-2 question.
The question texts stay in the questionnaire, written by hand; a target without a question, or a question for a parameter that is not
a target, is printed here and fails the test of the questionnaire (tests/test_validation.py).

Usage: python -m pipeline.validation.elicitation_targets
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
QFILE = ROOT / "validation" / "elicitation" / "questionnaire.yaml"
RESULTS = ROOT / "validation" / "results"
DECISIONS = ROOT / "analysis_plan" / "decisions.yaml"
SPEC_CLASSES = ROOT / "validation" / "robustness" / "spec_classes.csv"
GRADES = {"C", "D", "none", ""}


def decisions(path: Path = DECISIONS) -> dict[str, str]:
    """The decision register's entries by id ('D-HC-36' -> the entry as written, heading included; analysis_plan/decisions.yaml)."""
    doc = yaml.safe_load(Path(path).read_text())
    return {e["id"]: e["text"] for e in doc["entries"]}


def ids_named(body: str) -> set[str]:
    """The question ids a decision names, ranges included ('T67-T69', 'T67 to T69')."""
    out = set(re.findall(r"\bT\d+\b", body))
    for a, b in re.findall(r"\bT(\d+)\s*(?:-|to)\s*T(\d+)\b", body):
        out |= {f"T{i}" for i in range(int(a), int(b) + 1)}
    return out


def names_row(body: str, row: str) -> bool:
    """Whether a decision names the row as a whole word (not inside a longer row name)."""
    return re.search(rf"(?<![\w.]){re.escape(row)}(?![\w.]*\w)", body) is not None


def spec_leg(doc: dict, W: pd.DataFrame, dec: dict[str, str], live: set[str]) -> pd.DataFrame:
    """Leg 2 (D-HC-38): the questionnaire's spec_questions checked against the rule; raises ValueError naming every breach.
    W: worth_learning; dec: decisions() (the register); live: the live specifications (spec_classes.csv)."""
    qs = doc.get("spec_questions") or []
    cap = int((doc["selection"].get("spec_leg") or {}).get("max_per_version", 0))
    leg1 = {q["parameter"]: q["id"] for q in doc["target_questions"]}
    by = W.drop_duplicates("param").set_index("param")
    bad = [f"{len(qs)} leg-2 questions, above the cap of {cap}"] if len(qs) > cap else []
    rows = []
    for q in qs:
        i, p, ds, specs = q["id"], q.get("parameter"), q.get("decisions") or [], q.get("specs") or []
        if not ds:
            bad.append(f"{i} names no decision")
        bad += [f"{i}: decision {d} not in DECISIONS (analysis_plan/decisions.yaml)" for d in ds if d not in dec]
        if len(specs) < 2 or not set(specs) <= live:
            bad.append(f"{i}: must name at least two live specifications it decides between (not live: {sorted(set(specs) - live)})")
        r = None
        if p is None:
            if not q.get("structural") or q.get("current_range") is not None:
                bad.append(f"{i}: a structural question needs a `structural` text and no current_range")
        elif p in leg1:
            bad.append(f"{i}: asks {p}, a ranked target ({leg1[p]}); leg 2 never displaces or repeats leg 1")
        elif p not in by.index:
            bad.append(f"{i}: {p} is not a learnable row in worth_learning.csv")
        else:
            r = by.loc[p]
            if r.method != "judgement" and not any(names_row(dec.get(d, ""), p) or i in ids_named(dec.get(d, "")) for d in ds):
                bad.append(f"{i}: {p} is set by {r.method}; one of its decisions must name the row or the question")
        rows.append(
            dict(
                rank_voi=int(r.rank_voi) if r is not None else "",
                param=p or "",
                voi_score=r.voi_score if r is not None else "",
                measure="",
                grade=r.grade if r is not None else "",
                method=r.method if r is not None else "structural",
                eligible=True,
                why_not="",
                target=True,
                question_id=i,
                leg=2,
                decision=" ".join(ds),
            )
        )
    if bad:
        raise ValueError("leg 2 (D-HC-38) breached: " + "; ".join(bad))
    return pd.DataFrame(
        rows, columns=["rank_voi", "param", "voi_score", "measure", "grade", "method", "eligible", "why_not", "target", "question_id", "leg", "decision"]
    )


def select(W: pd.DataFrame, doc: dict) -> pd.DataFrame:
    """The ranked parameters down to the last target, with the rule's verdict. W: worth_learning (param, voi_score, rank_voi, grade,
    method)."""
    sel = doc["selection"]
    n = int(sel["n_targets"])
    skip = {x["param"]: x["why"] for x in sel.get("not_observable") or []}
    asked = {q["parameter"]: q["id"] for q in doc["target_questions"]}
    W = W.sort_values("rank_voi").reset_index(drop=True)
    rows, k = [], 0
    for r in W.itertuples():
        if k >= n:
            break
        why = (
            "no value of information above noise"
            if not r.voi_score > 0
            else f"set by {r.method}, not judgement"
            if r.method != "judgement"
            else f"grade {r.grade}"
            if str(r.grade) not in GRADES
            else f"not an observable quantity: {skip[r.param]}"
            if r.param in skip
            else ""
        )
        k += why == ""
        rows.append(
            dict(
                rank_voi=int(r.rank_voi),
                param=r.param,
                voi_score=r.voi_score,
                measure=getattr(r, "measure", "own"),
                grade=r.grade,
                method=r.method,
                eligible=why == "",
                why_not=why,
                target=why == "",
                question_id=asked.get(r.param, ""),
            )
        )
    return pd.DataFrame(rows)


def main() -> None:
    """Write elicitation_targets.csv: the value-of-information targets and the spec leg."""
    doc = yaml.safe_load(QFILE.read_text())
    W = pd.read_csv(RESULTS / "worth_learning.csv", dtype={"grade": str}, keep_default_na=False)
    W["voi_score"] = W.voi_score.astype(float)
    T = select(W, doc)  # leg 1, selected without leg 2
    live = set(pd.read_csv(SPEC_CLASSES, dtype=str).query("`class` == 'live'").spec)
    L2 = spec_leg(doc, W, decisions(), live)
    pd.concat([T.assign(leg=1, decision=""), L2], ignore_index=True).to_csv(RESULTS / "elicitation_targets.csv", index=False)
    if len(L2):
        print(f"{len(L2)} leg-2 questions (D-HC-38): {', '.join(L2.question_id)}")
    tg = T[T.target]
    unasked = tg[tg.question_id == ""].param.tolist()
    stale = sorted(set(q["parameter"] for q in doc["target_questions"]) - set(tg.param))
    print(f"{len(tg)} targets -> validation/results/elicitation_targets.csv")
    if unasked:
        print("targets with no question written in the questionnaire:", ", ".join(unasked))
    if stale:
        print("questions in the questionnaire for parameters that are no longer targets:", ", ".join(stale))


if __name__ == "__main__":
    main()
