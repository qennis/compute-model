"""Apply a re-derivation block's verified proposals to evidence/tables/derivations.csv (D-HC-41).

Input: evidence/provenance/hillclimb/rederive/<TAG>/proposals.csv (the block's) and
evidence/provenance/hillclimb/rederive/<TAG>/verdicts.csv (the verifier's: param_id, verdict = accept / reject / amend, notes,
and for "amend" the corrected proposed_method, function, evidence_ids, args, reason). Only accepted or amended rows are applied.
Rows with action "flag" (or none) and "keep" rows without a reason are skipped; a "keep" row with a new reason keeps the current
derivation and takes the new reason. The block's claims must already be ingested (pipeline.evidence.ingest).

For each row: the new derivation is evaluated against the evidence table (the method's own checks: every cited number is written in
its evidence row, a covered value lies in the range, a formula gives the values); then the range rule is checked mechanically
against the current values (CONVENTIONS.md section 2): a narrowing at either end, or a moved central, needs at least one cited
evidence row of grade A or two of grade B from different sources, each on the row's basis (D-RS-RRFIX-01, pipeline.derivations.basis:
its unit, or a registered conversion graded at its worst input; a computed derivation counts at its inputs' worst grade); anything else may only widen (--definition-correction waives
the narrowing check for the ids it lists). A row that fails either check is not applied and is logged with the reason. The reason
written to derivations.csv ends with the before-values and the block tag.

Writes derivations.csv in place (same quoting) and evidence/provenance/hillclimb/rederive/<TAG>/applied.csv
(param, before, after, status, why).
Then run: python -m pipeline.validation.census_rule apply (if the run lists rows citing corrected evidence), then
python -m pipeline.derivations.generate --write

Usage: python -m pipeline.derivations.apply_rederive <TAG> [--dry-run]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import pandas as pd

from . import basis
from .generate import TABLES, evaluate, load
from .methods import call

ROOT = Path(__file__).resolve().parents[2]
DATE = "2026-10-27"


METHODS = ("transformation", "bounding", "pooling", "elicitation", "judgement", "scenario definition", "definitional constant")
BY_FUNCTION = {
    "computed": "transformation",
    "adopt_claim": "transformation",
    "adopt_range": "transformation",
    "adopt_values": "transformation",
    "table_columns": "transformation",
    "table_value": "transformation",
    "copy_parameter": "transformation",
    "calendar_shift": "transformation",
    "covers_evidence": "bounding",
    "range_of_values": "bounding",
    "widened_range": "bounding",
    "judgement": "judgement",
    "elicited_pool": "elicitation",
    "elicited_slice": "elicitation",
    "judgement_replacement": "pooling",
}
# the range rule's replacement branches (CONVENTIONS.md section 2 (b), (c); D-RS-RULE-03): the derivation function that applies each.
# The range rule grants a branch only when the row is eligible in the snapshot frozen at the anchor, the derivation's incumbent is
# the row's actual before-values, and the rule's result (recomputed from the derivation's args) qualifies (methods.replacement_check).
REPLACEMENT = {"judgement_replacement": "b", "elicited_pool": "c", "elicited_slice": "c"}
LABEL_A_WIDEN = "allowed (a): widens or keeps the range, central unchanged"
LABEL_A_AB = "allowed (a): narrows or moves the central on a grade-A row or two independent grade-B rows"


def method_label(method: str, function: str) -> str:
    """The schema's method category (pipeline.evidence.schema.METHODS); some proposals give the function's name instead."""
    if method in METHODS:
        return method
    return BY_FUNCTION.get(function.split(":")[-1], BY_FUNCTION.get(method, method))


def num(x: str) -> float | None:
    """The text as a float, or None when it is not a number."""
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def range_rule(
    before: tuple[str, str, str],
    after: tuple[str, str, str],
    ids: list[str],
    grades: dict[str, str],
    sources: dict[str, str],
    param_id: str = "",
    function: str = "",
    args: dict | str | None = None,
    ctx=None,
) -> str:
    """'' if the change is allowed, else why not (range_rule_branch says which branch allowed it)."""
    return range_rule_branch(before, after, ids, grades, sources, param_id, function, args, ctx)[1]


def range_rule_branch(
    before: tuple[str, str, str],
    after: tuple[str, str, str],
    ids: list[str],
    grades: dict[str, str],
    sources: dict[str, str],
    param_id: str = "",
    function: str = "",
    args: dict | str | None = None,
    ctx=None,
) -> tuple[str, str]:
    """(label, why): the branch that allows the change and '', or '' and why not. (a) first; then, for a derivation by
    judgement_replacement (b), elicited_pool or elicited_slice (c): the row's eligibility frozen at the anchor
    (grades.eligible_incumbent), its stated incumbent equal to the row's before-values, and the rule's result qualifying,
    recomputed from `args` on the evidence `ctx` (methods.replacement_check). Without args and ctx the branch is not granted."""
    why = _rule_a(before, after, ids, grades, sources)
    if why in (LABEL_A_WIDEN, LABEL_A_AB):
        return why, ""
    branch = REPLACEMENT.get(function.split(":")[-1])
    if branch is None:
        return "", why
    from pipeline.derivations.elicitation import LABEL_B, LABEL_C
    from pipeline.derivations.grades import eligible_incumbent
    from pipeline.derivations.methods import replacement_check

    e = eligible_incumbent(param_id)
    if not (e.eligible_b if branch == "b" else e.eligible_c):
        return "", f"{why}; ({branch}) refused: {param_id or '(no parameter)'} is not eligible at the anchor (path {e.path})"
    a = json.loads(args) if isinstance(args, str) and args.strip() else (args if isinstance(args, dict) else None)
    if a is None or ctx is None:
        return "", f"{why}; ({branch}) refused: the derivation's args and evidence are needed to check the replacement"
    bad = replacement_check(function, ctx, ids, a, before)
    if bad:
        return "", f"{why}; ({branch}) refused: {bad}"
    return (LABEL_B if branch == "b" else LABEL_C), ""


def _rule_a(before: tuple[str, str, str], after: tuple[str, str, str], ids: list[str], grades: dict[str, str], sources: dict[str, str]) -> str:
    """(a): LABEL_A_WIDEN or LABEL_A_AB if allowed, else why not."""
    b, a = [num(x) for x in before], [num(x) for x in after]
    narrows = []
    if a[0] is not None and b[0] is not None and a[0] > b[0] + 1e-12:
        narrows.append("low raised")
    if a[2] is not None and b[2] is not None and a[2] < b[2] - 1e-12:
        narrows.append("high lowered")
    if b[0] is None and a[0] is not None and b[1] is not None and a[0] > b[1]:
        narrows.append("low set above the old point")
    if a[1] is not None and b[1] is not None and abs(a[1] - b[1]) > 1e-12 * max(1, abs(b[1])):
        narrows.append("central moved")
    if not narrows:
        return LABEL_A_WIDEN
    gA = [i for i in ids if grades.get(i) == "A"]
    gB = {sources.get(i, i) for i in ids if grades.get(i) == "B"}
    if gA or len(gB) >= 2:
        return LABEL_A_AB
    return (
        f"{', '.join(narrows)} without a grade-A row or two independent grade-B rows (cited grades: "
        + ", ".join(f"{i}={grades.get(i, '?')}" for i in ids)
        + ")"
    )


def handoff_union_ok(before: tuple[str, str, str], after: tuple[str, str, str]) -> bool:
    """The handoff rule (CONVENTIONS.md section 2, D358 (3), D359): a proposal on grade C/D evidence or judgement may move the central
    only as the widen-only union of the prior range and its own, with its central as the PERT mode, so no end may narrow."""
    b, a = [num(x) for x in before], [num(x) for x in after]
    low_ok = a[0] is None or b[0] is None or a[0] <= b[0] + 1e-12
    high_ok = a[2] is None or b[2] is None or a[2] >= b[2] - 1e-12
    return low_ok and high_ok


def main(argv: list[str] | None = None) -> int:
    """Apply one block's re-derivation proposals to the derivations table (--dry-run writes nothing)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--definition-correction",
        default="",
        help="comma list of param ids the lead approves as corrections of a "
        "definition or double-count error (CONVENTIONS.md section 2, census rule 1 and 3): the range rule's narrowing "
        "check is waived for them and the reason says so",
    )
    ap.add_argument(
        "--handoff-union",
        default="",
        help="comma list of param ids the lead applies under the handoff rule "
        "(CONVENTIONS.md section 2): the proposal's central as the PERT mode of the widen-only union of the prior range "
        "and the proposal's; the moved-central check is waived only where no end narrows, and the reason says so",
    )
    a = ap.parse_args(argv)
    base = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / a.tag
    P = pd.read_csv(base / "proposals.csv", dtype=str, keep_default_na=False)
    V = pd.read_csv(base / "verdicts.csv", dtype=str, keep_default_na=False).set_index("param_id")
    earlier = pd.read_csv(base / "applied.csv", dtype=str, keep_default_na=False).to_dict("records") if (base / "applied.csv").exists() else []
    rows, der, ctx = load()
    before = evaluate(rows, der, ctx).set_index("param_id")
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    grades = dict(zip(E.evidence_id, E.grade))
    sources = dict(zip(E.evidence_id, E.source_id))
    D = der.set_index("param_id")
    log = []
    for p in P.to_dict("records"):
        pid = p["param_id"].strip()
        if pid not in D.index:  # a group label or a typo: nothing to apply, say so
            log.append(dict(param_id=pid, status="not applied: no such parameter", why=""))
            continue
        act = p.get("action", "").strip().lower()
        if act in ("flag", "") or (act == "keep" and not p.get("reason", "").strip()):
            continue
        v = V.loc[pid] if pid in V.index else None
        if isinstance(v, pd.DataFrame):
            v = v.iloc[-1]
        verdict = v["verdict"].strip().lower() if v is not None else "unverified"
        if verdict not in ("accept", "amend"):
            log.append(dict(param_id=pid, status=f"not applied: verdict {verdict}", why=(v["notes"] if v is not None else "")))
            continue
        src = v if verdict == "amend" and v is not None else p
        method, function = src["proposed_method"].strip(), src["function"].strip()
        if ":" not in function:
            function = f"pipeline.derivations.methods:{function}"
        ids = [i.strip() for i in src["evidence_ids"].split(";") if i.strip()]
        args = src["args"].strip() or "{}"
        if act.startswith("keep") and (args.startswith("(") or verdict == "accept"):
            # a kept row with only its reason re-written ("(as derivations.csv)"): the current derivation, the new reason
            cur = D.loc[pid]
            method, function, args = cur.method, cur.function, cur.args
            ids = [i for i in cur.evidence_ids.split(";") if i] + [i for i in ids if i not in cur.evidence_ids.split(";")]
        # a handoff's proposal the current derivation reads (e.g. Q7-P44) stays among its ids when a block re-bases the row: the
        # proposal record checks that every adopted proposal is read by its derivation
        kept = [i for i in D.loc[pid, "evidence_ids"].split(";") if re.fullmatch(r"Q\d+[A-Za-z]?-P\d+", i) and i not in ids]
        ids = kept + ids
        b = tuple(before.loc[pid, ["value_low", "value_central", "value_high"]])
        if f"[re-derivation R{a.tag}, " in D.loc[pid, "reason"]:  # applied by an earlier run of this block: keep its log row
            log.extend(r for r in earlier if r.get("param_id") == pid)
            continue
        try:
            json.loads(args)
            missing = [i for i in ids if i not in ctx.evidence]
            if missing:
                raise KeyError(f"evidence ids not ingested: {missing}")
            after = call(function, ctx, ids, args)
        except Exception as e:  # noqa: BLE001 - every failure is logged, nothing is applied
            log.append(dict(param_id=pid, before="|".join(b), status="not applied: derivation fails", why=str(e)[:400]))
            continue
        # D-RS-RRFIX-01: an id counts toward (a) only on the row's basis (its unit, or a registered conversion at its worst
        # input); ids sharing a source or a conversion input are one source (pipeline.derivations.basis)
        recs = basis.assess(pid, ids, E, ROOT / "evidence" / "tables" / "parameter_rows.csv", function, json.loads(args))
        g_eff, s_eff = basis.grades_and_sources(recs)
        label, why = range_rule_branch(b, after, list(g_eff), g_eff, s_eff, pid, function, args, ctx)
        corrected = pid in {x.strip() for x in a.definition_correction.split(",") if x.strip()}
        if why and corrected:
            why = ""
        union = pid in {x.strip() for x in a.handoff_union.split(",") if x.strip()}
        if union and not handoff_union_ok(b, after):
            why = (why + "; " if why else "") + "an end narrows, so the handoff rule (widen-only union) does not apply"
        elif why and union:
            why = ""
        if why and method != "judgement":
            log.append(dict(param_id=pid, before="|".join(b), after="|".join(after), status="not applied: range rule", why=why))
            continue
        if why and method == "judgement":
            log.append(dict(param_id=pid, before="|".join(b), after="|".join(after), status="not applied: range rule (judgement)", why=why))
            continue
        old = D.loc[pid]
        reason = src["reason"].strip() + (
            f" [re-derivation R{a.tag}, {DATE} (D-HC-41): was {'|'.join(b)} by {old.method} "
            f"({old.function.split(':')[-1]}); verifier: {verdict}"
            + (f", {v['notes'].strip()}" if v is not None and v["notes"].strip() else "")
            + ("; applied by the lead as a correction of a definition error (census rule 1 and 3), not as a narrowing on evidence" if corrected else "")
            + (
                "; applied by the lead under the handoff rule (CONVENTIONS.md section 2): the widen-only "
                "union of the prior range and the proposal's, with the proposal's central as the PERT mode"
                if union
                else ""
            )
            + (f"; range rule: {label}" if function.split(":")[-1] in REPLACEMENT and not why else "")
            + "]"
        )
        marks = re.compile(r"(Census|census rule|D-HC-\d+|FIX-\d+|D\d{3}\b|supersedes|counsel_q|Range rule)")
        if set(marks.findall(old.reason)) - set(marks.findall(reason)):  # the new reason drops an audit mark: keep the old one beside it
            reason += f" [Earlier reason, as it stood before the re-derivation of {DATE}: {old.reason.strip()}]"
        D.loc[pid, ["method", "function", "evidence_ids", "args", "reason"]] = [method_label(method, function), function, ";".join(ids), args, reason]
        log.append(dict(param_id=pid, before="|".join(b), after="|".join(after), status="applied", why=p.get("action", "")))
    out = D.reset_index()[der.columns]
    if not a.dry_run:  # a dry run must not overwrite the block's record of what it applied
        pd.DataFrame(log).to_csv(base / "applied.csv", index=False)
    n = sum(1 for x in log if x["status"] == "applied")
    print(f"{a.tag}: {n} applied, {len(log) - n} not applied (see {base.relative_to(ROOT)}/applied.csv)")
    for x in log:
        if x["status"] != "applied":
            print(f"  {x['param_id']}: {x['status']}: {x.get('why', '')[:200]}")
    # a proposal may cite an evidence row a later correction supersedes (e.g. B17-033 by B17-033-g1): the census rule repoints it,
    # so say so rather than leave a derivation reading a corrected row
    from pipeline.validation.census_rule import supersession

    sup = supersession(pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False))
    stale = {
        x["param_id"]: [i for i in out.set_index("param_id").loc[x["param_id"], "evidence_ids"].split(";") if i in sup] for x in log if x["status"] == "applied"
    }
    stale = {k: v for k, v in stale.items() if v}
    if stale:
        print(
            "cites corrected evidence rows; run python -m pipeline.validation.census_rule apply next: "
            + "; ".join(f"{k} ({', '.join(v)})" for k, v in stale.items())
        )
    if not a.dry_run:
        out.to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
