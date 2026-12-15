"""The research handoffs' adopted values against the range rule (CONVENTIONS.md section 2).

The Q3-Q7 handoffs were adopted with their own values, including some that narrow a parameter (or move its central) on grade C/D
evidence or judgement, which the range rule alone would keep at the widen-only union (evidence/tables/proposals.csv, column
`range_rule_alone`). The two are reconciled as follows:
- **narrowing on A/B evidence:** the handoff's values are kept;
- **narrowing on C/D evidence or judgement:** the parameter takes the widen-only union of its prior range (the p6 canonical
  run's values, proposals.csv p6_low / p6_high) and the handoff's range, with the handoff's central as the PERT mode
  (pipeline.derivations.methods.widen_only_union).
Where a handoff grades each end apart (e.g. Q6's licensed shares: low and central B, high C), only the ends graded C/D take the
union. A prior with no low or high (a fixed placeholder, e.g. the HBM tool counts' 100) has no range at that end, so the handoff's
stands. KEEP lists the handoff values the owner's answers or later decisions keep (Q6's licensed-flow values, concession.licensed_add
and _ration; Q7's reach values on the B21 rows); WIDENED lists rows a later block widened on evidence beyond the union. Where the
census-correction rule (pipeline.validation.census_rule) has already recomputed a handoff's values, the union is taken with the
recomputed values.

Re-runnable: a derivation that carries MARK is checked, not rewritten. Writes evidence/tables/derivations.csv and parameter_rows.csv
(the note records the range before).

Usage: python -m pipeline.derivations.handoff_range apply [--dry-run] | check
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
MARK = "Range rule (phase 8, question 1"
METHODS = "pipeline.derivations.methods:"
VALUES = ["value_low", "value_central", "value_high"]
UNION = "widen-only union"
KEEP = {  # the owner's answers and later decisions that keep a handoff's values as adopted
    "Q6-P05": (
        "D-HC-42 keeps Q6's 0 | 0.05 | 0.2: the phase-6 high 0.7 measured reach under the remote-access rule, which has its own "
        "row (nonfab.rented.rule_reach) and which the code compounds with this one, so the union counted the rule twice; "
        "corrected as a definition error (census rules 1 and 3), not as a narrowing on evidence"
    ),
    "Q6-P22": "Quinn's answer to question 3 keeps Q6's licensed-flow values (the handoff that measured them)",
    "Q6-P23": "Quinn's answer to question 3 keeps Q6's licensed-flow values (the handoff that measured them)",
    **{f"Q7-P{n}": "Quinn's answer to question 4 keeps Q7's reach values on the B21 rows" for n in range(53, 58)},
}

WIDENED = {  # later blocks that widened a handoff's row on evidence beyond the union (widening always carries: CONVENTIONS.md s. 2)
    "Q6-P01": "block RASA (D-HC-54) widened the high to 1.5 on IFP's 2027 additions (1.48x), verified by Fable 5.1",
    "Q6-P17": "block WEBRE (D-HC-56) widened the low to 0.07 on IFP's low estimate, verified by Fable 5.1",
    "Q6-P11": (
        "block TIDY (D271) widened the low to 0.002 on the 2025 ration quarter (RDR-004, Nvidia's filings, A; AMD's 10-Qs, "
        "RTIDY-001/002), verified by Fable 5.1"
    ),
}


def _contains(outer, inner) -> bool:
    """outer's range holds inner's at both ends and has the same central."""
    lo, ce, hi = map(_num, outer)
    a, b, c = map(_num, inner)
    return lo <= a + 1e-12 and hi >= c - 1e-12 and abs(ce - b) < 1e-12


def ends(grade: str) -> list[str]:
    """The ends that take the union: those the handoff grades C or D (or does not grade apart); an end graded A/B keeps its value."""
    try:
        g = json.loads(grade)
    except (json.JSONDecodeError, TypeError):
        g = None
    if not isinstance(g, dict):
        return ["low", "high"]
    worst = max(re.findall(r"[A-D]", " ".join(str(v) for v in g.values())) or ["D"])
    return [e for e in ("low", "high") if max(re.findall(r"[A-D]", str(g.get(e, worst))) or [worst]) in "CD"]


def _num(x):
    return None if x in ("", None) else float(x)


def _same(a, b) -> bool:
    return all((x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-12) for x, y in zip(map(_num, a), map(_num, b)))


def plan() -> pd.DataFrame:
    """One row per adopted proposal the range rule alone would keep at the widen-only union, with what the reconciliation does."""
    from pipeline.derivations.generate import evaluate, load
    from pipeline.derivations.methods import call

    rows, der, ctx = load()
    ev = evaluate(rows, der, ctx).set_index("param_id")
    D = der.set_index("param_id")
    P = pd.read_csv(TABLES / "proposals.csv", dtype=str, keep_default_na=False)
    P = P[(P.status == "adopted") & P.range_rule_alone.str.contains(UNION)]
    from pipeline.derivations.methods import Context
    from pipeline.evidence.inforce import read_in_force, steps_from

    own = Context(evidence=ctx.evidence, follow_supersession=False)
    step = steps_from((k, v["fields"]) for k, v in ctx.evidence.items() if isinstance(v.get("fields"), dict))
    out = []
    for p in P.itertuples():
        pids = [
            pid
            for pid, ids in zip(der.param_id, der.evidence_ids)  # read in force (D-RS-MDSWEEP-01c)
            if read_in_force(p.proposal_id, ids.split(";"), step)
        ]
        if len(pids) != 1:
            raise SystemExit(f"{p.proposal_id}: read by {pids}, not by one derivation")
        pid = pids[0]
        d = D.loc[pid]
        now = tuple(str(x) for x in ev.loc[pid, VALUES])
        fn = d.function.split(":")[-1]
        prior = [p.p6_low, p.p6_central, p.p6_high]
        e = ends(p.grade)
        if fn == "widen_only_union":
            handoff = json.loads(d.args).get("handoff")
        else:
            handoff = list(now) if fn == "census_rule" else None
        args = {"prior": prior, "ends": e, **({"handoff": handoff} if handoff else {})}
        union = call(METHODS + "widen_only_union", own, [p.proposal_id], json.dumps(args))  # the transcription row itself
        hand = handoff or [p.proposed_low, p.proposed_central, p.proposed_high]
        if p.proposal_id in WIDENED and _contains(now, union):
            action, final = "widened later on evidence: " + WIDENED[p.proposal_id], list(now)
        elif p.proposal_id in KEEP:
            action, final = "kept: " + KEEP[p.proposal_id], hand
        elif _same(union, hand):
            action, final = (
                (
                    "unchanged: the prior has no range at the ends that take the union (a fixed placeholder)"
                    if not (p.p6_low or p.p6_high)
                    else "unchanged: the handoff's range already holds the prior range at the ends that take the union"
                ),
                hand,
            )
        else:
            action, final = "widen-only union", list(union)
        out.append(
            dict(
                proposal_id=p.proposal_id,
                param=pid,
                grade=p.grade,
                ends=";".join(e),
                prior=" | ".join(prior),
                handoff=" | ".join(str(x) for x in hand),
                now=" | ".join(now),
                final=" | ".join(str(x) for x in final),
                function=fn,
                action=action,
                args=json.dumps(args),
                done=MARK in d.reason,
            )
        )
    return pd.DataFrame(out)


def apply(dry_run: bool = False) -> pd.DataFrame:
    """Write the reconciliation into derivations.csv and parameter_rows.csv (rows already marked are left as they are)."""
    from pipeline.derivations.generate import evaluate, load

    X = plan()
    rows, der, ctx = load()
    D = der.set_index("param_id")
    meta = rows.set_index("param_id")
    for r in X[~X.done].itertuples():
        d = D.loc[r.param]
        if r.action == "widen-only union":
            D.loc[r.param, ["function", "args"]] = [METHODS + "widen_only_union", r.args]
            text = (
                f"the handoff's values ({r.handoff}) narrow the parameter or move its central on grade C/D evidence or judgement "
                f"(handoff grade {r.grade or 'none stated'}), so the parameter takes the widen-only union with its phase-6 range "
                f"({r.prior}) at the {' and '.join(r.ends.split(';'))} end{'s' if ';' in r.ends else ''}, with the handoff's "
                f"central as the PERT mode: {r.final}"
            )
            tag = f"[phase 8 range rule (question 1): range was {r.now.replace(' | ', '|')}; widen-only union with the phase-6 range {r.prior.replace(' | ', '|')}]"
            meta.loc[r.param, "note"] = (str(meta.loc[r.param, "note"]) + " " + tag).strip()
        else:
            text = f"{r.action}; values {r.final}"
        D.loc[r.param, "reason"] = f"{d.reason} {MARK}, CONVENTIONS.md section 2): {text}."
    after = evaluate(rows, D.reset_index(), ctx).set_index("param_id")
    for r in X.itertuples():
        got = tuple(str(x) for x in after.loc[r.param, VALUES])
        if not _same(got, r.final.split(" | ")):
            raise SystemExit(f"{r.param}: gives {got}, the rule {r.final}")
    moved = X[[not _same(a.split(" | "), b.split(" | ")) for a, b in zip(X.now, X.final)]]
    print(
        f"{len(X)} adopted proposals the range rule alone would have unioned: {len(moved)} move, "
        f"{int(X.action.str.startswith('kept').sum())} kept by Quinn's answers, the rest unchanged"
    )
    for r in moved.itertuples():
        print(f"  {r.param}: {r.now} -> {r.final} ({r.proposal_id}, ends {r.ends})")
    if dry_run or X.done.all():
        return X
    D.reset_index().to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    meta.reset_index().to_csv(TABLES / "parameter_rows.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    return X


def check() -> list[str]:
    """Problems: rows not yet reconciled, or whose current values differ from the rule's."""
    X = plan()
    problems = [f"{r.param}: not yet reconciled ({r.proposal_id})" for r in X[~X.done].itertuples()]
    problems += [f"{r.param}: {r.now}, the rule {r.final}" for r in X.itertuples() if not _same(r.now.split(" | "), r.final.split(" | "))]
    return problems


def main() -> None:
    """Apply the handoff-range rule to the derivations, or check that the handoffs' values hold it."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["apply", "check"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "apply":
        apply(a.dry_run)
    else:
        p = check()
        print("\n".join(p) if p else "the handoffs' values hold the range rule")
        if p:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
