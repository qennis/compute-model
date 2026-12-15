"""In-force rows (D-RS-STG-01b 4) resting on SemiAnalysis-derived values or on the TSMC die-bank chain.

REPORT ONLY: no value moves. Writes validation/restructure/stgingest/SEMI_DIEBANK_INFORCE.csv with
  kind            evidence | parameter (a derivation row, the latest per param_id)
  id, grade       the evidence row's grade (for a parameter: the grades of the cited rows in the group)
  group           semianalysis (SemiAnalysis or a relay of it, Epoch-Huawei included) | diebank (CSIS -> Heim/Reuters -> SemiAnalysis 2.9M)
  why             what matched (URL, title, quote or notes)
  in_move_basis   for a parameter: whether a cited group row is in args.move_basis (the range or central rested on it as a source)
  other_basis     move_basis ids outside the group
  consequence     by rrtriage's procedure: (a) other on-basis support exists -> stands (other_basis to be checked on basis);
                  (b) a unit fix; (c) undo to the old central / union of ranges; or "none: not in move_basis" (context only)
In-force evidence = not superseded by a later row (pipeline.evkit.value_check.superseded_ids). Staged rows (STG-SEMI-*) are listed
too, with status staged.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from pipeline.paths import comms_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest" / "SEMI_DIEBANK_INFORCE.csv"
STAGED = comms_dir() / "to_mini" / "claims_staged" / "claims_semianalysis_2026-12-06.csv"
SEMI = re.compile(r"semianalysis|semi analysis|SemiAnlaysis", re.I)
DIEBANK = re.compile(
    r"die[- ]bank|2\.9 ?(?:million|M)\b(?=[^.]{0,80}\b(?:die|dies|chips|Ascend))|\bHeim\b|Sophgo|"
    r"deepseek-huawei-export-controls-and-future-us-china-ai-race|tsmc-could-face-1",
    re.I,
)


def classify(r) -> tuple[str, str]:
    """Which SemiAnalysis / die-bank groups a row touches, and why."""
    groups, why = [], []
    for col in ("url", "source_title", "quote", "notes", "quantity"):
        v = str(getattr(r, col, "") or "")
        if SEMI.search(v):
            groups.append("semianalysis")
            why.append(f"SemiAnalysis in {col}")
        if DIEBANK.search(v):
            groups.append("diebank")
            why.append(f"die-bank chain in {col}")
    return ";".join(dict.fromkeys(groups)), "; ".join(dict.fromkeys(why))


def main() -> None:
    """Write the in-force rows resting on SemiAnalysis-derived values."""
    from pipeline.evkit.value_check import superseded_ids

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    gone = superseded_ids(E)
    rows, hit = [], {}
    for r in E.itertuples():
        g, why = classify(r)
        if not g:
            continue
        status = "superseded" if r.evidence_id in gone else "in force"
        hit[r.evidence_id] = (g, r.grade, status)
        if status == "in force":
            rows.append(
                dict(
                    kind="evidence",
                    id=r.evidence_id,
                    status=status,
                    grade=r.grade,
                    group=g,
                    why=why,
                    value=r.value or f"{r.low}|{r.high}",
                    unit=r.unit_text,
                    quantity=r.quantity[:160],
                    in_move_basis="",
                    reason_names_independent="",
                    other_basis="",
                    consequence="",
                    cited_by="",
                )
            )
    if STAGED.exists():
        for r in pd.read_csv(STAGED, dtype=str, keep_default_na=False).itertuples():
            g, why = classify(r)
            rows.append(
                dict(
                    kind="evidence (staged)",
                    id=r.claim_id,
                    status="staged (QS-" + r.claim_id[4:] + ")",
                    grade=r.grade,
                    group=g or "semianalysis",
                    why=why or "SemiAnalysis staged file",
                    value=r.value or f"{r.low}|{r.high}",
                    unit=r.unit,
                    quantity=r.quantity[:160],
                    in_move_basis="",
                    reason_names_independent="",
                    other_basis="",
                    consequence="",
                    cited_by="",
                )
            )
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    D = D.groupby("param_id", sort=False).tail(1)  # the in-force derivation of each parameter
    cites: dict[str, list[str]] = {}
    for d in D.itertuples():
        ids = [i for i in d.evidence_ids.split(";") if i]
        mine = [i for i in ids if i in hit and hit[i][2] == "in force"]
        if not mine:
            continue
        try:
            args = json.loads(d.args) if d.args else {}
        except ValueError:
            args = {}
        mb = args.get("move_basis") or {}
        mb_ids = mb.get("evidence_ids", []) if isinstance(mb, dict) else []
        rested = [i for i in mb_ids if i in hit]
        other = [i for i in mb_ids if i not in hit]
        # the reason text may call a cited row an independent (second) source without a move_basis
        said = [i for i in mine if i in d.reason and re.search(r"independent|second source|two sources|corroborat", d.reason, re.I)]
        if not rested and said:
            cons = (
                "check by hand: the reason text names " + ";".join(said) + " alongside 'independent'/'second source' wording;"
                " no move_basis: if the range rests on it, (a) stands only with other on-basis support, else (c)"
            )
        elif not rested:
            cons = "none: not in move_basis (cited as context; the range does not rest on it as a second source)"
        elif other:
            cons = "(a) stands if the other move_basis rows are on the parameter's basis: " + ";".join(other) + " (to be checked)"
        else:
            cons = "(c) undo to the old central / union of ranges (the move rests only on this group; proposed, main decides)"
        for i in mine:
            cites.setdefault(i, []).append(d.param_id)
        rows.append(
            dict(
                kind="parameter",
                id=d.param_id,
                status="in force",
                grade=";".join(f"{i}:{hit[i][1]}" for i in mine),
                group=";".join(sorted({g for i in mine for g in hit[i][0].split(";")})),
                why="cites " + ";".join(mine),
                value=json.dumps({k: args.get(k) for k in ("value_low", "value_central", "value_high") if k in args}),
                unit="",
                quantity=d.method,
                in_move_basis=bool(rested),
                reason_names_independent=";".join(said),
                other_basis=";".join(other),
                consequence=cons,
                cited_by="",
            )
        )
    for x in rows:
        if x["kind"] == "evidence":
            x["cited_by"] = ";".join(cites.get(x["id"], []))
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    print(out.groupby(["kind", "group"]).size().to_string())
    p = out[out.kind == "parameter"]
    print(f"parameters citing: {len(p)}; resting in move_basis: {int(p.in_move_basis.astype(bool).sum())}")
    print(p.consequence.str[:40].value_counts().to_string())


if __name__ == "__main__":
    main()
