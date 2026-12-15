"""Range-rule amendment, Phase 1 (D-RS-RULE-01): the self-authored register and the eligibility snapshot. Read-only.

- `unlisted()`: the evidence rows that are ours by rule but are missing from evidence/tables/self_authored.csv. Ours by rule
  (D-RS-RULE-01b), on the evidence row or on its source in sources.csv: a title naming our own reasoning, construction, synthesis,
  arithmetic, estimate or judgement (case-insensitive, at the start or mid-title: OWN_TITLE), or source type "derived table" or
  "research handoff (derived)". A row of that kind reviewed and left out carries the verdict "left out" in
  validation/restructure/rule/REGISTER_REVIEW.csv. The "derivation" rows were reviewed row by row (same file); they are not in the
  rule because the type mixes our judgement with computations on cited data. tests/test_self_authored.py fails on any unlisted.
- `snapshot()`: every parameter's eligibility under CONVENTIONS.md section 2 (b), with each id in self_authored.csv treated as D,
  using pipeline.derivations.grades.grade_of unchanged, then the verify gate's label as generate reads it (D-RS-GRD-01: a
  parameter the gate labels is D; generate.gate_labels, gated_grade). Written to validation/restructure/rule/ELIGIBILITY_SNAPSHOT.csv with
  an adoption_sha column: the sha of the adoption commit's parent (a commit cannot name itself; D-RS-RULE-01b).

Nothing here changes a value, a grade the model reads, the census or the grid: it reads the tables and writes one CSV.

Usage: python -m pipeline.restructure.rule_eligibility [--write --adoption-parent <sha>]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from pipeline.derivations.grades import grade_of as _grade_of

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
SELF = TABLES / "self_authored.csv"
OUT = ROOT / "validation" / "restructure" / "rule" / "ELIGIBILITY_SNAPSHOT.csv"
REVIEW = ROOT / "validation" / "restructure" / "rule" / "REGISTER_REVIEW.csv"
SELF_COLUMNS = ["evidence_id", "reason", "decided_by"]
OWN_TITLE = (
    r"(?i)\b(?:own|my)\s+(?:engineering\s+)?"
    r"(?:reasoning|construction|synthesis|arithmetic|estimates?|judgements?|judgments?)\b"
)
DERIVED_TYPES = ("derived table", "research handoff (derived)")  # source types that are derived documents of ours
ELIGIBLE_METHODS = ("judgement", "transformation")
WEAK = ("D", "none")


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / name, dtype=str, keep_default_na=False)


def self_authored() -> pd.DataFrame:
    """The self-authored evidence register."""
    return pd.read_csv(SELF, dtype=str, keep_default_na=False)


def ours(E: pd.DataFrame | None = None, S: pd.DataFrame | None = None) -> pd.DataFrame:
    """Evidence rows that are our own reasoning or a derived table of ours, by the evidence row or by its source."""
    E = _read("evidence.csv") if E is None else E
    S = _read("sources.csv") if S is None else S
    src = S.set_index("source_id")
    s_title = E.source_id.map(src.title).fillna("")
    s_type = E.source_id.map(src.source_type).fillna("")
    hit = (
        E.source_title.str.contains(OWN_TITLE, regex=True)
        | s_title.str.contains(OWN_TITLE, regex=True)
        | E.source_type.isin(DERIVED_TYPES)
        | s_type.isin(DERIVED_TYPES)
    )
    return E[hit]


def left_out() -> set[str]:
    """Rows of that kind reviewed by hand and left out of the register (REGISTER_REVIEW.csv, verdict "left out")."""
    R = pd.read_csv(REVIEW, dtype=str, keep_default_na=False)
    return set(R.evidence_id[R.verdict == "left out"])


def unlisted(E: pd.DataFrame | None = None, S: pd.DataFrame | None = None, reg: pd.DataFrame | None = None) -> list[str]:
    """Self-authored rows missing from the register (less the ones deliberately left out)."""
    reg = self_authored() if reg is None else reg
    return sorted(set(ours(E, S).evidence_id) - set(reg.evidence_id) - left_out())


def _context_only(ids: list[str], ev: pd.DataFrame) -> bool:
    """Proposed only: every A/B id is qualitative or carries no number (a statement, not a quantity on the row's basis)."""
    for i in ids:
        r = ev.loc[i]
        if r.uncertainty_type != "qualitative" and (r.value or r.low or r.high):
            return False
    return True


def snapshot(adoption_sha: str = "") -> pd.DataFrame:
    """The parameter rows with their gated grades and the eligibility rule's verdict."""
    from pipeline.derivations.generate import gate_labels, gated_grade, load

    rows, der, E = _read("parameter_rows.csv"), _read("derivations.csv"), _read("evidence.csv")
    labels = gate_labels(der, load()[2])  # D-RS-GRD-01: the gate's label is the one source of a labelled grade

    def grade_of(method, evidence_ids, grades, note_, args, pid):
        return gated_grade(_grade_of(method, evidence_ids, grades, note_, args), labels.get(pid, ""))

    pg = _read("parameter_grades.csv").set_index("param_id")
    ev = E.drop_duplicates("evidence_id", keep="last").set_index("evidence_id")
    g0 = ev.grade.to_dict()
    sa = set(self_authored().evidence_id)
    g1 = {k: ("D" if k in sa else v) for k, v in g0.items()}
    note = rows.set_index("param_id").note
    out = []
    for d in der.itertuples():
        ids = [i for i in d.evidence_ids.split(";") if i]
        grade_now = grade_of(d.method, d.evidence_ids, g0, note[d.param_id], d.args, d.param_id)
        if grade_now != pg.loc[d.param_id, "grade"]:
            raise AssertionError(f"{d.param_id}: grade_of gives {grade_now}, parameter_grades.csv has {pg.loc[d.param_id, 'grade']}")
        grade_sa = grade_of(d.method, d.evidence_ids, g1, note[d.param_id], d.args, d.param_id)
        ab = [i for i in ids if g1.get(i) in ("A", "B")]
        sa_ids = [i for i in ids if i in sa]
        method_ok = d.method in ELIGIBLE_METHODS
        eligible = method_ok and not ab and grade_sa in WEAK
        if eligible:
            path = "b"
            reason = f"{d.method}; no A/B id; grade {grade_sa}" + (
                f" with self-authored {';'.join(sa_ids)} as D (was {grade_now})" if grade_sa != grade_now else ""
            )
        elif not method_ok:
            path, reason = "none", f"method {d.method} (not judgement or transformation)"
        elif ab:
            rest = ";".join(i for i in ids if i not in ab)
            grade_rest = grade_of(d.method, rest, g1, note[d.param_id], d.args, d.param_id)
            if grade_rest in WEAK and _context_only(ab, ev):
                path = "c-context-only (proposed)"
                reason = (
                    f"A/B ids {';'.join(ab)} carry no number (qualitative), proposed as context; without them grade "
                    f"{grade_rest}. Proposed: Phase 2 and the Fable check settle whether they are context"
                )
            else:
                path = "none"
                reason = (
                    f"A/B id(s) {';'.join(ab)}"
                    + (" state a quantity" if not _context_only(ab, ev) else "")
                    + f"; without them grade {grade_rest}. Changes only under (a)"
                    + (" or, if Phase 2 rules them context, (c)" if grade_rest in WEAK else "")
                )
        else:
            path, reason = "none", f"grade {grade_sa}: C or better on evidence that is not self-authored"
        out.append(
            dict(
                param_id=d.param_id,
                adoption_sha=adoption_sha,
                method=d.method,
                ab_evidence_ids=";".join(ab),
                self_authored_ids=";".join(sa_ids),
                grade_as_is=grade_now,
                grade_self_authored_as_d=grade_sa,
                eligible_b=eligible,
                path=path,
                reason=reason,
            )
        )
    return pd.DataFrame(out)


def main(argv: list[str] | None = None) -> int:
    """Check the register and optionally write the snapshot."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help=f"write {OUT.relative_to(ROOT)}")
    ap.add_argument("--adoption-parent", default="", help="the sha of the adoption commit's parent (the adoption_sha column)")
    a = ap.parse_args(argv)
    if a.write and not a.adoption_parent:
        ap.error("--write needs --adoption-parent")
    miss = unlisted()
    if miss:
        print(f"{len(miss)} self-authored rows not in {SELF.relative_to(ROOT)}: {miss[:10]}", file=sys.stderr)
    X = snapshot(a.adoption_parent)
    print(X.path.value_counts().to_string())
    if a.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        X.to_csv(OUT, index=False, lineterminator="\n")
        print("wrote", OUT.relative_to(ROOT))
    return 1 if miss else 0


if __name__ == "__main__":
    raise SystemExit(main())
