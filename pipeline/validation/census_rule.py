"""The census-correction rule (CONVENTIONS.md section 2): a correction to an evidence row always carries into every derivation that
reads it, handoff-adopted derivations included.

The corrections carried: the census (collection CEN7), the first audit (AUD7), the fresh audit (AUD8), Q8's verdicts (Q8), the
adversarial review's corrections (AR1; D-HC-23, FIX-052), every collection whose name starts with EVK (evkit's repairs), and the
quote pass (D-HC-46): collection QA, `<id>-q1` rows that add a verbatim quote to a grade A/B row with the same values, and QAG,
`<id>-g1` rows that lower a row's grade with the same values. A row may have several successors (P2A-032 -> P2A-032-q1, -q2, -q3:
one passage per figure): a derivation that reads it reads all of them (`successors`), the first in the table standing for them in
`supersession`.

1. **Recompute.** A derivation that used the erroneous number is recomputed with the corrected one.
2. **Widening always carries.**
3. **An unsupported central moves, whatever the grade**, to what the corrected evidence supports, keeping the width: the ends are
   kept, widened if needed, and narrowed only on A/B evidence.
4. **Grade changes propagate** to the parameter's database grade (pipeline.derivations.grades).
5. Each application is logged in the derivation's reason (and a change of values in the parameter's note, with the range before);
   major errors that move a central by more than 25% are listed in docs/phase8/census_major_moves.csv.

What the code does, for every parameter a correction reaches (`links`): a derivation that reads a corrected row reads the
correcting row instead (functions that read a sourcing table's columns move to the claims template's); a
derivation that adopts a handoff's proposal whose claims include a row the correction regraded takes the correcting row among its
evidence ids, so that the regrade reaches the parameter's grade. Values: a derivation the code computes from the correcting row
(its first evidence id) is evaluated; every other value correction that reaches a parameter (a judgement, a handoff's proposal, a
row the derivation cites but does not compute from) needs a decision in validation/census/rule_phase8.yaml: either `corrections:
<old id>: why` (the derivation used no number the correction changed, so the values stand) or `parameters: <param>:` with the
values before, the recomputed values, the grade of the evidence they rest on and whether the old central was unsupported (an error,
not a judgement). `general` applies points 2 and 3 to those; where the decision file names the outcome (`outcome`, `outcome_of`),
the outcome is used and, if it differs from the general rule, `outcome_why` says how. A parameter whose values
change gets the method `census_rule` (pipeline.derivations.methods), which records the values, the values before and the
correcting rows.

The command is re-runnable: a derivation it has already rewritten (its reason carries MARK) is checked, not rewritten.
Writes evidence/tables/derivations.csv, parameter_rows.csv (notes), validation/census/rule_phase8_effects.csv and
docs/phase8/census_major_moves.csv.

Usage: python -m pipeline.validation.census_rule apply [--dry-run] | check
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import re
from pathlib import Path

import pandas as pd
import yaml

from .census import describe, restate, value_text

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
COLLECTIONS = ("CEN7", "AUD7", "AUD8", "Q8", "AR1", "QA", "QAG")  # see the module docstring (QA, QAG: D-HC-46; AR1: D-HC-23)
COLLECTION_PREFIXES = ("EVK",)  # evkit's repairs (EVK31, EVK32, EVK33, ...)


def corrects(collection: str) -> bool:
    """A collection whose corrections the rule carries: the census, the audits, Q8's verdicts, the adversarial review's, the quote
    pass's and evkit's repairs."""
    return collection in COLLECTIONS or collection.startswith(COLLECTION_PREFIXES)


DECISIONS = ROOT / "validation" / "census" / "rule_phase8.yaml"
EFFECTS = ROOT / "validation" / "census" / "rule_phase8_effects.csv"
MAJOR = ROOT / "docs" / "phase8" / "census_major_moves.csv"
MARK = "Census rule (phase 8"
METHODS = "pipeline.derivations.methods:"
VALUES = ["value_low", "value_central", "value_high"]
CLAIM_COLUMNS = ["low", "value", "high"]
ORDER = "ABCD"


def supersession(E: pd.DataFrame) -> dict[str, tuple[str, str]]:
    """Old evidence id -> (the latest row of COLLECTIONS that corrects it, that row's collection); a chain of corrections is followed
    through each id's FIRST successor (the census rule's own reading; the shared in-force steps, pipeline.evidence.inforce)."""
    from pipeline.evidence.inforce import steps

    step = steps(E, keep=lambda r: corrects(r.collection))
    coll = dict(zip(E.evidence_id, E.collection))
    out = {}
    for old, nxt in step.items():
        new, seen = nxt[0], {old}
        while new in step and new not in seen:
            seen.add(new)
            new = step[new][0]
        out[old] = (new, coll[new])
    return out


def successors(E: pd.DataFrame) -> dict[str, list[str]]:
    """Old evidence id -> every latest row of COLLECTIONS that corrects it, in table order (D-HC-46: a row QA quoted in several
    passages, P2A-032 -> -q1, -q2, -q3, has several); each branch's chain of corrections is followed. The in-force set of
    pipeline.evidence.inforce (D-RS-STG-02b 2), restricted to the census rule's collections."""
    from pipeline.evidence.inforce import in_force

    return in_force(E, keep=lambda r: corrects(r.collection))


def verdicts() -> dict[str, str]:
    """Evidence id -> the census's or an audit's verdict on it (the census's, then the first audit's, then the fresh audit's)."""
    files = (
        sorted(glob.glob(str(ROOT / "validation" / "census" / "verdicts_*.csv")))
        + [str(ROOT / "validation" / "audit" / "verdicts.csv")]
        + sorted(glob.glob(str(ROOT / "validation" / "audit_phase7" / "verdicts_[A-Za-z]*.csv")))
    )
    out: dict[str, str] = {}
    for f in files:
        if f.endswith("verdicts_template.csv"):
            continue
        for r in pd.read_csv(f, dtype=str, keep_default_na=False).itertuples():
            out.setdefault(r.evidence_id, r.verdict)
    return out


def kinds(E: pd.DataFrame, old: str, new: str) -> tuple[str, str]:
    """What a correction changed: its own summary (the correcting row's notes, 'Corrects <id>: ...') and the kinds (value, grade, ...)."""
    o, n = E.loc[old], E.loc[new]
    m = re.search(r"Corrects [^:]+: (.*?)\.(?: |$)", n.notes)
    index = ROOT / "validation" / "census" / "corrections_index.csv"  # the census's own record of each correction's kinds
    X = pd.read_csv(index, dtype=str, keep_default_na=False).set_index("evidence_id") if index.exists() else None
    a, b = dict(restate(o), value_text=value_text(o)), dict(restate(n), value_text=value_text(n))
    # the ingest adds the superseded id to depends_on; it is not a change to the claim
    b["depends_on"] = ";".join(x for x in b["depends_on"].split(";") if x and x != old)
    for k in ("claim_id", "supersedes", "verifier_status", "verifier_notes", "notes"):
        a.pop(k, None), b.pop(k, None)
    changes, ks = describe(a, b)
    if X is not None and old in X.index and X.loc[old, "claim_id"] == new:
        ks = [k for k in X.loc[old, "kinds"].split("; ") if k]
    return (m.group(1) if m else "; ".join(changes)), "; ".join(ks)


def _num(x):
    """A value as a number, or None when empty, or the string itself when it is not a number (a scenario token such as 'KR')."""
    if x in ("", None):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return str(x)


def _nums(vals) -> tuple:
    return tuple(_num(x) for x in vals)


def _g(x) -> str:
    return "" if x is None else (f"{x:g}" if isinstance(x, float) else str(x))


def _txt(vals) -> str:
    return " | ".join(_g(x) for x in _nums(vals))


def general(before, recomputed, grade: str, unsupported: bool) -> tuple[str, str, str]:
    """Points 2 and 3 of the rule on one parameter: the recomputed values replace the old on grade A/B evidence (an end it does not
    give is kept); otherwise the range is the widen-only union of the old and the recomputed ranges (a widening always carries), the
    central moves to the recomputed central only when the old one was unsupported (an error, not a judgement), and the range is
    widened to hold the central."""
    b, r = _nums(before), _nums(recomputed)
    if grade in ("A", "B"):
        lo, c, hi = (rv if rv is not None else bv for rv, bv in zip(r, b))
    else:
        lo = min(x for x in (b[0], r[0]) if x is not None) if b[0] is not None or r[0] is not None else None
        hi = max(x for x in (b[2], r[2]) if x is not None) if b[2] is not None or r[2] is not None else None
        c = r[1] if unsupported and r[1] is not None else b[1]
    if c is not None:
        lo = c if lo is None else min(lo, c)
        hi = c if hi is None else max(hi, c)
    return _g(lo), _g(c), _g(hi)


def _same(a, b) -> bool:
    x, y = _nums(a), _nums(b)
    return all(p == q if not (isinstance(p, float) and isinstance(q, float)) else math.isclose(p, q, abs_tol=1e-12) for p, q in zip(x, y))


def links(E: pd.DataFrame, der: pd.DataFrame, sup: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """Every (parameter, correction) the rule reaches: the derivation reads the corrected row or its correction ('reads'), or it adopts
    a handoff's proposal whose claims include either ('cites <proposal id>')."""
    P = pd.read_csv(TABLES / "proposals.csv", dtype=str, keep_default_na=False)
    names = dict(zip(*pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False)[["param_id", "name"]].T.values))
    adopted = P[P.status == "adopted"]
    new_of = {new: old for old, (new, _) in sup.items()}
    new_of.update({n: old for old, ns in successors(E).items() for n in ns if n not in new_of})  # several successors (D-HC-46)
    out = []
    for pid, ids in zip(der.param_id, der.evidence_ids):
        s = [i for i in ids.split(";") if i]
        for i in s:
            old = i if i in sup else new_of.get(i)
            if old:
                out.append(dict(param=pid, old=old, new=sup[old][0], collection=sup[old][1], link="reads"))
        # the adopted proposals for the parameter (a proposal row the derivation reads, or a keep row naming the parameter)
        named = (adopted.param == names.get(pid)) & ("@" not in pid)  # a backtest's copy (name@smic) follows its own derivation
        for p in adopted[named | adopted.proposal_id.isin(s)].itertuples():
            for c in p.evidence_ids.split(";"):
                old = c if c in sup else new_of.get(c)
                if old and old not in s and sup[old][0] not in s:
                    out.append(dict(param=pid, old=old, new=sup[old][0], collection=sup[old][1], link=f"cites {p.proposal_id}"))
    return pd.DataFrame(out, columns=["param", "old", "new", "collection", "link"]).drop_duplicates(["param", "old"])


def named(reason: str, eid: str) -> bool:
    """The reason names evidence row eid (as a whole id: Q4-3-010-c1 is not named by Q4-3-010-c10)."""
    return re.search(rf"(?<![\w-]){re.escape(eid)}(?![\w-])", reason) is not None


def applied_already(reason: str, ids: list[str], sup: dict[str, tuple[str, str]], reaching: tuple[str, ...] | list[str] = ()) -> bool:
    """The rule was applied to the derivation, it reads no corrected row and its reason names every correcting row that reaches it:
    a derivation the rule rewrote for an earlier correction is applied again when a later correction (of another row, of the
    correcting row itself, or of a claim a cited proposal rests on) reaches it."""
    return MARK in reason and not any(i in sup for i in ids) and all(named(reason, n) for n in reaching)


def unreached(why_corr: dict, L: pd.DataFrame, sup: dict[str, tuple[str, str]]) -> list[str]:
    """Decided corrections the rule does not reach. A decision on an earlier link of a chain (x, corrected by x-c1, itself corrected
    later) stays reached: the derivation now reads the chain's latest row, which the decision's correction leads to."""
    final = {sup[o][0] for o in L.old}
    return sorted(o for o in set(why_corr) - set(L.old) if not (o in sup and sup[o][0] in final))


def _repoint(pid: str, fn: str, ids: list[str], args: dict, sup: dict, ctx, before: tuple) -> tuple[str, dict, str]:
    """The derivation reading each corrected row's correction instead: (function, args, what was done). A sourcing row read by its
    own columns (adopt_range, table_columns, widened_range, table_value, complement_reversed) becomes the claims template's."""
    first = ids[0]
    if first not in sup or fn in (
        "judgement",
        "census_rule",
        "adopt_claim",
        "range_of_values",
        "computed",
        "adopt_values",
        "covers_evidence",
        "widen_only_union",
        "stated_rule",
        "copy_parameter",
    ):  # copy_parameter: values from another parameter, not its ids (D-HC-46)
        if fn == "computed":
            args = dict(args, inputs={k: [sup[e][0] if e in sup else e, x] for k, (e, x) in args["inputs"].items()})
        if fn in ("adopt_values", "covers_evidence"):
            key = "from" if fn == "adopt_values" else "covers"
            args = dict(args, **{key: {(sup[e][0] if e in sup else e): v for e, v in (args.get(key) or {}).items()}})
        return fn, args, "repointed"
    new = ctx.fields(sup[first][0])
    if fn in ("adopt_range", "table_columns"):
        ev = _nums([new.get(c, "") for c in CLAIM_COLUMNS])
        if not _same(ev, before):
            raise SystemExit(f"{pid}: its first row's correction changes the values it adopts ({before} -> {ev}); add a decision")
        disp = list(before) if [x if x == "" else f"{float(x):g}" for x in before] != list(before) else None
        return "adopt_claim", ({"display": disp} if disp else {}), "repointed (adopt_claim on the claims-template row)"
    if fn == "widened_range":
        return fn, dict(args, columns=CLAIM_COLUMNS), "repointed (the claims template's columns)"
    if fn == "complement_reversed":
        return fn, dict(args, columns=CLAIM_COLUMNS), "repointed (the claims template's columns)"
    if fn == "table_value":
        col = args.get("column") if args.get("column") in CLAIM_COLUMNS else dict(zip(("low", "central", "high"), CLAIM_COLUMNS)).get(args.get("column", ""))
        if col is None:
            raise SystemExit(f"{pid}: table_value reads {args.get('column')!r}, which a claims-template row has not")
        return fn, dict(args, column=col), "repointed (the claims template's column)"
    raise SystemExit(f"{pid}: no rule to repoint the function {fn}")


def _computes(r, fn: str, ids: list[str]) -> bool:
    """The code computes the parameter's values from the correcting row (and so checks them): the derivation's first row, or a row
    whose numbers the derivation checks (computed, adopt_values, covers_evidence)."""
    return r.link == "reads" and fn not in ("judgement", "census_rule") and (ids[0] in (r.old, r.new) or fn in ("computed", "adopt_values", "covers_evidence"))


def apply(dry_run: bool = False) -> pd.DataFrame:
    """Apply the census range rule to the derivations (or, with dry_run, report what would change)."""
    from pipeline.derivations.generate import evaluate, load
    from pipeline.derivations.grades import grade_of

    rows, der, ctx = load()
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    sup = supersession(E)
    succ = successors(E)
    E = E.set_index("evidence_id")
    dec = yaml.safe_load(DECISIONS.read_text()) or {}
    why_corr: dict[str, str] = dec.get("corrections") or {}
    params: dict[str, dict] = dec.get("parameters") or {}
    verdict = verdicts()
    egrade = {k: v["grade"] for k, v in ctx.evidence.items()}
    before = evaluate(rows, der, ctx).set_index("param_id")
    D = der.set_index("param_id")
    meta = rows.set_index("param_id")
    L = links(E.reset_index(), der, sup)
    info = {old: kinds(E, old, new) for old, new in {o: sup[o][0] for o in L.old.unique()}.items()}
    effects, missing, planned, applied = [], [], {}, []
    for pid, g in L.groupby("param", sort=False):
        d = D.loc[pid]
        fn = d.function.split(":")[-1]
        ids = [i for i in d.evidence_ids.split(";") if i]
        ids_before = list(ids)
        args = json.loads(d.args) if d.args else {}
        old_vals = tuple(str(x) for x in before.loc[pid, VALUES])
        prior = MARK in d.reason  # the rule was applied to this derivation before (for an earlier correction)
        done = applied_already(d.reason, ids, sup, [r.new for r in g.itertuples()])
        applied.append(done)
        entry = params.get(pid)
        texts, new_fn, action = [], fn, "unchanged"
        # 1. read each correction in place of the row it corrects
        if not done and any(i in sup for i in ids):
            new_fn, args, action = _repoint(pid, fn, ids, args, sup, ctx, old_vals)
            ids = list(dict.fromkeys(x for i in ids for x in (succ.get(i) or [sup[i][0]] if i in sup else [i])))
        # 4. a regrade of a claim the adopted proposal rests on reaches the parameter's grade
        for r in g.itertuples():
            go, gn = E.loc[r.old, "grade"], E.loc[r.new, "grade"]
            if r.link.startswith("cites") and go != gn and r.new not in ids:
                # a regrade never raises the parameter's grade (D-HC-46: a judgement takes its best row, so a C row added to a
                # judgement that rests on a D proposal would lift it to C)
                rank = lambda x: ORDER.find(x) if x in ORDER else len(ORDER)  # noqa: E731 ("none" is the weakest)
                note_ = meta.loc[pid, "note"]
                if rank(grade_of(d.method, ";".join(ids + [r.new]), egrade, note_, d.args)) < rank(grade_of(d.method, ";".join(ids), egrade, note_, d.args)):
                    continue
                ids.append(r.new)
                texts.append(
                    f"takes {r.new} among its evidence (the correction regrades {r.old} from {go} to {gn}), so the regrade "
                    "reaches the parameter's grade (point 4)"
                )
        # 2-3. values (a derivation the rule rewrote before is told only of the corrections that reach it now)
        value_links = [r for r in g.itertuples() if "value" in info[r.old][1]]
        new_links = [r for r in g.itertuples() if not prior or r.old in ids_before or not named(d.reason, r.new)]
        new_olds = {r.old for r in new_links}

        if entry:
            corrected = [sup[c][0] for c in entry["corrections"]]
            rec = entry.get("recomputed")
            b = entry.get("before") or list(old_vals)
            if rec == "unchanged" or rec is None:
                final = tuple(b)
                gen = final
            else:
                gen = general(b, rec, str(entry["grade"]), bool(entry.get("central_unsupported")))
                final = tuple(_g(x) for x in _nums(entry["outcome"])) if entry.get("outcome") else gen
            planned[pid] = final
            pts = entry.get("points") or []
            note = entry["why"].strip()
            if entry.get("outcome") and not _same(gen, final):
                note += f" The general rule gives {_txt(gen)}; {entry['outcome_of']} sets {_txt(final)}: {entry['outcome_why'].strip()}"
            elif entry.get("outcome"):
                note += f" This is {entry['outcome_of']}'s outcome."
            if not _same(final, old_vals) or (done and fn == "census_rule"):
                for c in corrected:
                    if c not in ids:
                        ids.append(c)
                if not done:
                    args = {
                        "value_low": final[0],
                        "value_central": final[1],
                        "value_high": final[2],
                        "before": list(old_vals),
                        "corrected": corrected,
                        "points": pts,
                    }
                    new_fn = "census_rule"
                action = f"values {_txt(old_vals)} -> {_txt(final)}"
            else:
                action = "values unchanged (recomputed)" if action == "unchanged" else action + "; values unchanged (recomputed)"
            if not prior:  # the entry's reasoning is already in the reason
                texts.append(note)
        else:
            for r in value_links:
                if _computes(r, new_fn, ids):
                    continue
                if r.old not in why_corr:
                    missing.append(f"{pid}: {r.old} ({r.link}; {info[r.old][0]})")
                elif r.old in new_olds:
                    texts.append(f"{r.new}: {why_corr[r.old].strip()}")
        summary = "; ".join(
            f"{' and '.join(succ.get(r.old) or [r.new])}, which supersedes {r.old} ({r.collection}: {info[r.old][0] or 'no change'})" for r in new_links
        )
        if not done:
            D.loc[pid, "evidence_ids"] = ";".join(ids)
            D.loc[pid, "function"] = METHODS + new_fn
            D.loc[pid, "args"] = json.dumps(args)
            said = " ".join(t[0].upper() + t[1:] + ("" if t.endswith(".") else ".") for t in texts if t)
            D.loc[pid, "reason"] = (d.reason + f" {MARK}, CONVENTIONS.md section 2): reads {summary}. " + said).strip()
            if pid in planned and not _same(planned[pid], old_vals):
                tag = f"[phase 8 census rule: range was {' | '.join(old_vals)}; {params[pid].get('note', 'see the derivation')}]"
                meta.loc[pid, "note"] = (str(meta.loc[pid, "note"]) + " " + tag).strip()
        for r in g.itertuples():
            effects.append(
                dict(
                    param=pid,
                    evidence_id=r.old,
                    superseded_by=r.new,
                    collection=r.collection,
                    verdict=verdict.get(r.old, ""),
                    kinds=info[r.old][1],
                    change=info[r.old][0],
                    link=r.link,
                    function_before=fn,
                    function_after=str(D.loc[pid, "function"]).split(":")[-1],
                    before=_txt(entry.get("before") or old_vals) if entry else _txt(old_vals),
                    action=action,
                    why=" ".join(texts),
                )
            )
    if missing:
        raise SystemExit("value corrections without a decision in validation/census/rule_phase8.yaml:\n" + "\n".join(missing))
    unused = sorted(set(params) - set(L.param))
    unused += unreached(why_corr, L, sup)
    if unused:
        raise SystemExit(f"rule_phase8.yaml names parameters or corrections the rule does not reach: {unused}")
    after = evaluate(rows, D.reset_index(), ctx).set_index("param_id")
    for pid in after.index:
        a = tuple(str(x) for x in after.loc[pid, VALUES])
        if pid in planned:
            if not _same(a, planned[pid]):
                raise SystemExit(f"{pid}: gives {a}, the rule {planned[pid]}")
        elif not _same(a, tuple(str(x) for x in before.loc[pid, VALUES])):
            raise SystemExit(f"{pid}: values changed without a decision: {tuple(before.loc[pid, VALUES])} -> {a}")
    gr = {k: v["grade"] for k, v in ctx.evidence.items()}
    X = pd.DataFrame(effects)
    X["after"] = [_txt(after.loc[p, VALUES]) for p in X.param]
    db = der.set_index("param_id")
    X["grade_before"] = [
        grade_of(db.loc[p, "method"], db.loc[p, "evidence_ids"], egrade, rows.set_index("param_id").loc[p, "note"], db.loc[p].get("args", "")) for p in X.param
    ]
    X["grade_after"] = [grade_of(D.loc[p, "method"], D.loc[p, "evidence_ids"], gr, meta.loc[p, "note"], D.loc[p].get("args", "")) for p in X.param]
    X = X[
        [
            "param",
            "evidence_id",
            "superseded_by",
            "collection",
            "verdict",
            "kinds",
            "change",
            "link",
            "function_before",
            "function_after",
            "before",
            "after",
            "grade_before",
            "grade_after",
            "action",
            "why",
        ]
    ]
    moved = X.drop_duplicates("param")
    moved = moved[[not _same(b.split(" | "), a.split(" | ")) for b, a in zip(moved.before, moved.after)]]
    print(
        f"{X.param.nunique()} parameters reached by {X.evidence_id.nunique()} corrections; values moved: "
        + "; ".join(f"{r.param} {r.before} -> {r.after}" for r in moved.itertuples())
    )
    regraded = X.drop_duplicates("param")
    regraded = regraded[regraded.grade_before != regraded.grade_after]
    print("grades changed: " + "; ".join(f"{r.param} {r.grade_before} -> {r.grade_after}" for r in regraded.itertuples()))
    if dry_run:
        return X
    if all(applied):  # a re-run: the rule was applied and still holds; the record of the application stays as written
        print("already applied: every reached derivation carries the rule and gives its values")
        return X
    D.reset_index().to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    meta.reset_index().to_csv(TABLES / "parameter_rows.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    X.to_csv(EFFECTS, index=False)
    major_moves(X)
    return X


def major_moves(X: pd.DataFrame) -> pd.DataFrame:
    """Major errors that move a central by more than 25% (point 5): one line each for the status."""
    out = []
    for r in X[X.verdict == "major error"].itertuples():
        b, a = _nums(r.before.split(" | ")), _nums(r.after.split(" | "))
        if b[1] is None or a[1] is None or b[1] == 0:
            continue
        move = (a[1] - b[1]) / abs(b[1])
        if abs(move) > 0.25:
            out.append(
                dict(
                    param=r.param,
                    evidence_id=r.evidence_id,
                    superseded_by=r.superseded_by,
                    before=r.before,
                    after=r.after,
                    central_move_pct=round(100 * move, 1),
                )
            )
    M = pd.DataFrame(out, columns=["param", "evidence_id", "superseded_by", "before", "after", "central_move_pct"])
    MAJOR.parent.mkdir(parents=True, exist_ok=True)
    M.to_csv(MAJOR, index=False)
    print(f"{len(M)} major moves of a central by more than 25% -> {MAJOR.relative_to(ROOT)}")
    return M


def check() -> list[str]:
    """Problems (empty when the rule is applied): every reached parameter's values are what the rule gives, and the prompt's
    outcomes hold."""
    from pipeline.derivations.generate import evaluate, load

    rows, der, ctx = load()
    ev = evaluate(rows, der, ctx).set_index("param_id")
    dec = yaml.safe_load(DECISIONS.read_text()) or {}
    problems = []
    for pid, e in (dec.get("parameters") or {}).items():
        vals = tuple(ev.loc[pid, VALUES])
        want = e.get("outcome") or (
            e.get("before")
            if e.get("recomputed") in (None, "unchanged")
            else general(e["before"], e["recomputed"], str(e["grade"]), bool(e.get("central_unsupported")))
        )
        if not _same(vals, want):
            problems.append(f"{pid}: {vals}, the rule gives {tuple(want)}")
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    sup = supersession(E)
    for pid, ids in zip(der.param_id, der.evidence_ids):
        stale = [i for i in ids.split(";") if i in sup]
        if stale:
            problems.append(f"{pid}: still reads corrected rows {stale}")
    return problems


def main() -> None:
    """Command line: apply the census range rule or check it holds."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["apply", "check"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "apply":
        apply(a.dry_run)
    else:
        p = check()
        print("\n".join(p) if p else "the census rule holds")
        if p:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
