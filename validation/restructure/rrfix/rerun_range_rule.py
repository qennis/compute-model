"""D-RS-RRFIX-01: the basis-aware range rule re-run over every past change the old check passed. Report only.

Part 1 (range_rule_ok, args `prior` + `move_basis`): every derivation with a `prior` whose central moved or an end narrowed, in the
current table and at every commit (all branches) that touched evidence/tables/derivations.csv, each (param, args) once, judged on
the evidence and parameter_rows of its own commit: the old check (any grade-A id, or two A/B ids recorded as independent) and the
new one (pipeline.derivations.basis).
Part 2 (apply_rederive's gate, _rule_a): every row a re-derivation block applied that narrowed or moved the central (applied.csv),
with the derivation, evidence and parameter_rows as of the commit that last wrote that block's applied.csv; old: _rule_a on the
raw grades and source ids; new: on basis.grades_and_sources.

Writes RERUN_RANGE_RULE.csv (part 1) and RERUN_APPLY_REDERIVE.csv (part 2) beside this file.
Usage (worktree root): python validation/restructure/rrfix/rerun_range_rule.py
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.derivations import basis  # noqa: E402
from pipeline.derivations.apply_rederive import LABEL_A_AB, _rule_a  # noqa: E402

OUT = Path(__file__).resolve().parent
DER, EVI, ROWS = "evidence/tables/derivations.csv", "evidence/tables/evidence.csv", "evidence/tables/parameter_rows.csv"
_cache: dict = {}


def git(*a: str) -> str:
    """Run git in the repository and return its stdout."""
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=False).stdout


def table(rev: str, path: str, usecols=None) -> pd.DataFrame | None:
    """A CSV at a revision (or the worktree), cached one revision per path."""
    key = (rev, path)  # one table per path kept (to bound memory)
    if _cache.get(path, (None,))[0] != key:
        txt = git("show", f"{rev}:{path}") if rev != "WORKTREE" else (ROOT / path).read_text()
        _cache[path] = (key, pd.read_csv(io.StringIO(txt), dtype=str, keep_default_na=False, usecols=usecols) if txt.strip() else None)
    return _cache[path][1]


def evidence(rev: str) -> pd.DataFrame:
    """The evidence table at a revision (the basis columns only)."""
    return table(rev, EVI, usecols=lambda k: k in basis.COLUMNS)


def f(x):
    """x as a float, or None."""
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def change(prior, vals) -> list[str]:
    """How the new (low, central, high) differs from the prior: central moved, low raised, high lowered."""
    (plo, pc, phi), (lo, c, hi) = [[f(x) for x in t] for t in (prior, vals)]
    out = []
    if c is not None and pc is not None and abs(c - pc) > 1e-12 * max(1, abs(pc)):
        out.append("central moved")
    if lo is not None and plo is not None and lo > plo + 1e-12:
        out.append("low raised")
    if hi is not None and phi is not None and hi < phi - 1e-12:
        out.append("high lowered")
    return out


def old_ok(ids, E, independent) -> bool:
    """The old range-rule check: any grade-A id, or two A/B ids recorded as independent."""
    g = dict(zip(E.evidence_id, E.grade))
    gs = [g.get(i, "") for i in ids]
    return "A" in gs or (bool(independent) and sum(x in ("A", "B") for x in gs) >= 2)


def id_text(recs) -> str:
    """One line per evidence id: grade, unit, basis and why."""
    return " | ".join(
        f"{r['id']} [{r['grade'] or '?'}, {r['unit'] or 'no unit'}]: "
        + (f"ON basis, counts {r['effective']} (source {r['group']})" if r["on_basis"] else "OFF basis")
        + f"; {r['why']}"
        for r in recs
    )


def ab_summary(recs) -> str:
    """Why the A/B ids count or not: on basis (and graded down by a conversion), no unit stated, or another unit."""
    ab = [r for r in recs if r["grade"] in ("A", "B") and not r["id"].startswith("<")]
    on = [r for r in ab if r["on_basis"]]
    return (
        f"A/B ids {len(ab)}: on basis {len(on)} (graded down by a conversion {sum(r['effective'] != r['grade'] for r in on)}), "
        f"no unit {sum(r['why'].startswith('no unit') for r in ab)}, another unit "
        f"{sum(r['why'].startswith('unit ') and not r['on_basis'] for r in ab)}, not in table "
        f"{sum(r['why'].startswith('not in') for r in ab)}"
    )


def dnums(subject: str) -> str:
    """The decision and fix ids named in a commit subject."""
    return ";".join(dict.fromkeys(re.findall(r"\bD(?:-[A-Z0-9]+)*-\d+[a-z]?\b|\bD\d{3}[a-z]?\b|\bFIX-\d+\b", subject)))


def part1() -> pd.DataFrame:
    """Part 1: re-judge every derivation change the old range_rule_ok passed."""
    revs = git("log", "--all", "--format=%h\t%ad\t%s", "--date=short", "--", DER).strip().splitlines()
    revs = [("WORKTREE", "", "current table (this worktree, integration 3a135c07 + no derivation change)")] + [tuple(x.split("\t", 2)) for x in revs]
    seen, out = set(), []
    for rev, date, subj in revs:
        D = table(rev, DER)
        if D is None or "args" not in D.columns:
            continue
        hits = []
        for r in D.itertuples():
            if '"prior"' not in r.args:
                continue
            try:
                a = json.loads(r.args)
            except json.JSONDecodeError:
                continue
            if not isinstance(a, dict) or "prior" not in a:
                continue
            vals = tuple(a.get(k, "") for k in ("value_low", "value_central", "value_high"))
            ch = change(a["prior"], vals)
            if not ch:
                continue
            sig = (r.param_id, r.args)
            if sig in seen:
                continue
            seen.add(sig)
            hits.append((r, a, vals, ch))
        if not hits:
            continue
        E, R = evidence(rev), table(rev, ROWS)
        for r, a, vals, ch in hits:
            mb = a.get("move_basis") or {}
            ids = [i for i in mb.get("evidence_ids", []) if i]
            o = old_ok(ids, E, mb.get("independent")) if ids else False
            recs = basis.assess(r.param_id, ids, E, R, r.function, a)
            n = basis.qualifies(recs, bool(mb.get("independent")))
            ab = [x for x in recs if x["grade"] in ("A", "B")]
            offA = [x["id"] for x in recs if x["grade"] == "A" and not x["on_basis"]]
            fn = r.function.split(":")[-1]
            out.append(
                dict(
                    param=r.param_id,
                    commit=rev,
                    date=date,
                    d_numbers=dnums(subj),
                    commit_subject=subj[:160],
                    function=fn,
                    prior="|".join(map(str, a["prior"])),
                    values="|".join(vals),
                    change="; ".join(ch),
                    independent=str(mb.get("independent", "")),
                    basis_units=";".join(sorted(basis.basis_units(r.param_id, R))),
                    old_verdict="pass" if o else "fail",
                    new_verdict="pass" if n else "fail",
                    passed_only_on_off_basis_A=bool(o and not n and offA and not old_ok([i for i in ids if i not in offA], E, mb.get("independent"))),
                    verdict_changed=o != n,
                    ab_ids=";".join(x["id"] for x in ab),
                    off_basis_A=";".join(offA),
                    counted_sources=";".join(f"{k}={v}" for k, v in basis.counted(recs).items()),
                    rule_note=(str(mb.get("rule", "")) or ("handoff rule (widen-only union, D358/D359): not branch (a)" if fn == "widen_only_union" else ""))[
                        :300
                    ],
                    ab_summary=ab_summary(recs),
                    why_per_id=id_text(recs),
                )
            )
    return pd.DataFrame(out)


def part2() -> pd.DataFrame:
    """Part 2: re-judge every row a re-derivation block applied."""
    base = "evidence/provenance/hillclimb/rederive"
    blocks = sorted(p.name for p in (ROOT / base).iterdir() if (p / "applied.csv").exists())
    out = []
    for b in blocks:
        path = f"{base}/{b}/applied.csv"
        rev = git("log", "-1", "--format=%h", "--", path).strip()
        info = git("log", "-1", "--format=%ad\t%s", "--date=short", rev).strip().split("\t", 1)
        A = table("WORKTREE", path)
        if A is None or "after" not in A.columns:
            continue
        A = A[A.status == "applied"]
        D = table(rev, DER).drop_duplicates("param_id", keep="last").set_index("param_id")
        E, R = evidence(rev), table(rev, ROWS)
        grades, sources = dict(zip(E.evidence_id, E.grade)), dict(zip(E.evidence_id, E.source_id))
        for x in A.itertuples():
            bef, aft = tuple((x.before or "").split("|")), tuple((x.after or "").split("|"))
            if len(bef) != 3 or len(aft) != 3:
                continue
            old = _rule_a(bef, aft, [], {}, {})
            if old != "allowed (a): widens or keeps the range, central unchanged" and x.param_id in D.index:
                d = D.loc[x.param_id]
                ids = [i for i in d.evidence_ids.split(";") if i]
                try:
                    a = json.loads(d.args or "{}")
                except json.JSONDecodeError:
                    a = {}
                o = _rule_a(bef, aft, ids, grades, sources)
                recs = basis.assess(x.param_id, ids, E, R, d.function, a if isinstance(a, dict) else {})
                g, s = basis.grades_and_sources(recs)
                n = _rule_a(bef, aft, list(g), g, s)
                offA = [r["id"] for r in recs if r["grade"] == "A" and not r["on_basis"]]
                out.append(
                    dict(
                        block=b,
                        param=x.param_id,
                        applied_commit=rev,
                        date=info[0] if info else "",
                        commit_subject=(info[1] if len(info) > 1 else "")[:160],
                        function=d.function.split(":")[-1],
                        before=x.before,
                        after=x.after,
                        old_verdict="pass" if o == LABEL_A_AB else "fail (" + o[:120] + ")",
                        new_verdict="pass" if n == LABEL_A_AB else "fail",
                        passed_only_on_off_basis_A=bool(
                            o == LABEL_A_AB and n != LABEL_A_AB and offA and _rule_a(bef, aft, [i for i in ids if i not in offA], grades, sources) != LABEL_A_AB
                        ),
                        basis_units=";".join(sorted(basis.basis_units(x.param_id, R))),
                        ab_ids=";".join(r["id"] for r in recs if r["grade"] in ("A", "B")),
                        off_basis_A=";".join(offA),
                        counted_sources=";".join(f"{k}={v}" for k, v in basis.counted(recs).items()),
                        derivation_as_of_commit_note="the derivation as it stood at the commit that last wrote applied.csv",
                        ab_summary=ab_summary(recs),
                        why_per_id=id_text([r for r in recs if r["grade"] in ("A", "B") or r["id"].startswith("<computed")]),
                    )
                )
    return pd.DataFrame(out)


def in_force(df: pd.DataFrame, rev_col: str) -> pd.DataFrame:
    """Whether the derivation judged is the one in the current table (same function, evidence ids and args)."""
    cur = table("WORKTREE", DER).drop_duplicates("param_id", keep="last").set_index("param_id")
    flags = []
    for r in df.itertuples():
        rev = getattr(r, rev_col)
        old = table(rev, DER).drop_duplicates("param_id", keep="last").set_index("param_id") if rev != "WORKTREE" else cur
        same = (
            r.param in cur.index
            and r.param in old.index
            and tuple(cur.loc[r.param, ["function", "evidence_ids", "args"]]) == tuple(old.loc[r.param, ["function", "evidence_ids", "args"]])
        )
        flags.append(same)
    return df.assign(in_force_now=flags)


if __name__ == "__main__":
    p1 = part1()
    p1 = in_force(p1, "commit") if len(p1) else p1
    p1.to_csv(OUT / "RERUN_RANGE_RULE.csv", index=False)
    print("part 1:", len(p1), "changes;", p1.groupby(["old_verdict", "new_verdict"]).size().to_dict() if len(p1) else {})
    p2 = part2()
    p2 = in_force(p2, "applied_commit") if len(p2) else p2
    p2.to_csv(OUT / "RERUN_APPLY_REDERIVE.csv", index=False)
    print(
        "part 2:", len(p2), "applied narrowings/moves;", p2.assign(o=p2.old_verdict.str[:4]).groupby(["o", "new_verdict"]).size().to_dict() if len(p2) else {}
    )
