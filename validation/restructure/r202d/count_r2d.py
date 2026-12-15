"""D-RS-R2D-01: counts from files, before / after the R2-02d change. Run from the worktree root:
    python validation/restructure/r202d/count_r2d.py <label>   -> appends rows to validation/restructure/r202d/R2D_COUNTS.csv
Counts: each evidence row's section 2 (b) treatment (elicitation.b_source, as the code of this tree gives it), parameter grades
(evidence/tables/parameter_grades.csv), range-rule eligibility (grades.eligible_incumbent for every parameter row), evidence
verification_status, proposals status and range_rule_alone label, and derivations by function, plus per-row treatments for the
diff (R2D_TREATMENT_<label>.csv, kept in scratch, not committed)."""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from pipeline.derivations import elicitation as E
from pipeline.derivations.grades import eligible_incumbent
from pipeline.paths import data_dir

OUT = Path("validation/restructure/r202d")
T = Path("evidence/tables")


def treatment(s) -> str:
    """The (b) treatment label of one b_source result."""
    if s.interested:
        return "testimony (interested party)"
    if s.testimony:
        return f"testimony ({s.cls})" if s.cls else "testimony, no class (refused)"
    if s.unlisted:
        return "testimony-like, unlisted (refused)"
    return "document"


def main(label: str) -> None:
    """Append the counts for this tree to R2D_COUNTS.csv under the given label."""
    ev = pd.read_csv(T / "evidence.csv", dtype=str, keep_default_na=False)
    reg = E.read_testimony()
    basis = E.read_quantity_basis() if hasattr(E, "read_quantity_basis") else None  # read once (absent before D-RS-R2D-01)
    rows, per = [], []
    tr = Counter()
    for r in ev.itertuples():
        s = E.b_source(
            r.evidence_id, "C", 0, 0, 0, r.source_id or r.evidence_id, r.source_type, r.source_title, [], reg, **({"basis": basis} if basis is not None else {})
        )
        t = treatment(s)
        tr[t] += 1
        per.append((r.evidence_id, t))
    rows += [("b_treatment_all_rows", k, v) for k, v in sorted(tr.items())]
    der = pd.read_csv(T / "derivations.csv", dtype=str, keep_default_na=False)
    cited = {i for x in der.evidence_ids for i in x.replace(",", ";").split(";") if i.strip()}
    tc = Counter(t for i, t in per if i in cited)
    rows += [("b_treatment_rows_cited_by_derivations", k, v) for k, v in sorted(tc.items())]
    pg = pd.read_csv(T / "parameter_grades.csv", dtype=str, keep_default_na=False)
    rows += [("parameter_grade", k, v) for k, v in sorted(Counter(pg.grade).items())]
    el = Counter()
    for pid in der.param_id:
        e = eligible_incumbent(pid)
        el[f"path={e.path}; eligible_b={e.eligible_b}; eligible_c={e.eligible_c}"] += 1
    rows += [("eligibility", k, v) for k, v in sorted(el.items())]
    rows += [("evidence_verification_status", k or "(empty)", v) for k, v in sorted(Counter(ev.verification_status).items())]
    pr = pd.read_csv(T / "proposals.csv", dtype=str, keep_default_na=False)
    rows += [("proposal_status", k, v) for k, v in sorted(Counter(pr.status).items())]
    rows += [("proposal_range_rule_alone", k.split(":")[0], v) for k, v in sorted(Counter(pr.range_rule_alone).items())]
    rows += [("derivation_function", k.split(":")[-1], v) for k, v in sorted(Counter(der.function).items())]
    f = OUT / "R2D_COUNTS.csv"
    new = not f.exists()
    with open(f, "a", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(["label", "measure", "category", "count"])
        w.writerows((label, *x) for x in rows)
    scratch = data_dir() / "scratch_r202d"
    scratch.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(per, columns=["evidence_id", "treatment"]).to_csv(scratch / f"R2D_TREATMENT_{label}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
