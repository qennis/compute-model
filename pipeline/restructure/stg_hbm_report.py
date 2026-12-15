"""In-force rows (D-RS-STG-01d 4) whose range or central rests on SemiAnalysis's HBM stack figures (7M in the Dec-2024
gap, 11.4M Samsung direct, 13M in all) or on "13M stacks -> 1.6M 910C", and the parameters citing them.

REPORT ONLY: no value moves (the ruling is D-RS-STG-01d's). Writes validation/restructure/stgingest/HBM_INFORCE.csv with
  kind              evidence | parameter (the in-force derivation of a parameter: the latest row per param_id)
  id, grade         the row's grade (for a parameter: the grades of the cited group rows)
  role              claim (states a SemiAnalysis stack figure, or relays one) | derived (a model built on the 13M: Epoch / IFP)
                    | contradiction (the customs rows of D-RS-STG-01d) | relay with the 7M (carries the downgraded claim)
  carries_7M        the row states or rests on the "7M shipped directly in the gap" claim graded D (D-RS-STG-01d 2)
  main_ruling       what the ruling implies for the row's figure (7M direct: D; 11.4M: C; 13M -> 1.6M: C), where it differs
                    from the row's grade (an existing row keeps its grade until a ruling; a regrade is a superseding row)
  for a parameter:  method, values, group rows cited, other rows cited (with what each bears on), in_move_basis,
                    central_by_judgement, verdict (rrtriage's rule: a value moves only on on-basis evidence) and
                    census_candidate (only support = the downgraded claim, and the central set by judgement)
The customs data (Korea Customs, UN Comtrade, China's imports) bound ONE ROUTE (direct Korea -> CN/HK under HS 8542.32), not
total stacks, so no stacks row is narrowed by them alone.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest" / "HBM_INFORCE.csv"
STACKS = re.compile(
    r"(?:11\.[47]|13(?:\.0)?|\b7)\s?(?:M\b|million)[^.]{0,80}(?:stack|HBM)|(?:stack|HBM)[^.]{0,80}(?:11\.[47]|13(?:\.0)?|\b7)"
    r"\s?(?:M\b|million)|1\.6\s?(?:M\b|million)[^.]{0,40}910C|1-2 million Ascend",
    re.I,
)
NOT_STACKS = {"Q6-2-018", "RVOL-003", "RVOL-018", "RVOL-019", "RT20a-008", "QS-SEMI-046"}  # 1.6M dies, unit counts: not stacks
CARRIES_7M = {
    "QS-SEMI-014-l1": "the claim itself, graded D",
    "RHBM2-020": "6M stacks plus 7M in the month before enforcement",
    "RHBM2-004": "11.4M includes the 7M (quote)",
    "QS-SEMI-013": "11.4M includes the 7M (quote)",
}
MAIN = {
    "RHBM2-004": "C (11.4M cumulative: untestable)",
    "QS-SEMI-013": "C (as ingested)",
    "RHBM2-005": "C (13M: SemiAnalysis China volume, D-RS-STG-01b 3)",
    "RHBM2-006": "C (13M -> 1.6M 910C)",
    "QS-SEMI-016": "C (as ingested)",
    "RHBM2-020": "D for its 7M part; C for the 6M + 7M total",
    "QS-SEMI-014-l1": "D (as ingested)",
    "RHBM2-010": "C (Epoch relay of the 13M: one independence group)",
    "QS-HBM-017": "C (1.6M via Faraday / CoAsia: dated 1H25, post-control)",
}
DERIVED = {
    "RHBM2-011": "Epoch: Huawei stockpile left entering 2026, modelled from the 13M",
    "RHBM2-012": "Epoch: stockpile spent in 2026, modelled from the 13M",
    "RHBM2-013": "Epoch: 2026 Ascend mix by memory source, modelled from the 13M",
    "ROUT-006": "IFP: stockpile assumed fully used in 2026 (rests on Epoch's model)",
}
CONTRA = [
    "QS-HBM-002",
    "QS-HBM-003",
    "QS-HBM-004",
    "QS-HBM-005",
    "QS-HBM-006",
    "QS-HBM-007",
    "QS-HBM-008",
    "QS-HBM-009",
    "QS-HBM-010",
    "QS-HBM-011",
    "QS-HBM-013",
]
# what the other rows a parameter cites bear on (read from the rows), for the census-candidate test
OTHER_BEARS = {
    "RHBM2-031": "independent size indicator: Chinese firms ~30% of Samsung HBM revenue in H1 2024 (stockpiling)",
    "RHBM2-030": "teardown: 910C uses Samsung / SK hynix HBM (presence, not size)",
    "RHBM2-025": "910C board still sold in 2026 (use, not size)",
    "B6-007": "earlier memo value of this parameter (judgement record)",
    "B9b-005-c1": "earlier memo value (judgement record)",
}
EXPLICIT_PARAMS = ["conv.output_mh100e_q"]
# D-RS-TI-01 4: the limit of the customs check, one row of kind "limit"; rebuilt with the report
LIMITS = [
    dict(
        kind="limit",
        id="KCS memory-code check (CONTRA rows, in force)",
        grade="",
        role="contradiction",
        carries_7M="",
        main_ruling="note 222 section 2 (D-RS-TI-01 4)",
        method="",
        values="",
        group_cited="",
        other_cited="QS-TI-018 (decoy route, C); QS-TI-J01 (HS 8542.31 mapping, D); QS-TI-101 (extent unclear, C)",
        in_move_basis="",
        central_by_judgement="",
        verdict=(
            "LIMIT: the KCS memory-code check (no 4Q24 spike in HS 8542.32 to CN+HK) is blind to the decoy-processor route"
            " (HBM co-packaged with a cheap processor in TW / KR / SE Asia, declared as processors, likely 8542.31, then via"
            " HK and couriers). It still stands against the ~7M direct 4Q24 stacks claim (QS-SEMI-014-l2), because the decoy"
            " route is courier-scale and recent. No parameter change; the 9 parameters stand."
        ),
        census_candidate="",
        quantity="limit of the customs check (route coverage)",
        value="",
        cited_by="",
    )
]  # named by main; hbm.* are added when they cite a group row


def seven_of(g: list[str], orig_of: dict[str, str], seven_ids: set[str]) -> list[str]:
    """The group rows a derivation cites that carry the 7M (D-RS-TI-01d 1, TI-R2-01): a row is in seven_ids (an original id of
    CARRIES_7M or any of its in-force successors), whether the derivation cites it directly or through a superseded id."""
    return [i for i in g if i in seven_ids or orig_of.get(i) in seven_ids]


def main() -> None:
    """Write the in-force rows resting on the HBM stack figures."""
    from pipeline.evidence.inforce import resolve, steps
    from pipeline.evkit.value_check import superseded_ids

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    step = steps(E)
    gone = superseded_ids(E)
    E = E[~E.evidence_id.isin(gone)].set_index("evidence_id")
    # D-RS-TI-01b 5: lists keyed by an original id also hold its in-force successors (a split's parts too for roles)
    contra = {j for k in CONTRA for j in [k] + resolve(k, step)}
    seven_ids = {j for k in CARRIES_7M for j in [k] + resolve(k, step)}
    group: dict[str, str] = {}
    for i, r in E.iterrows():
        if i in NOT_STACKS:
            continue
        if i in DERIVED:
            group[i] = "derived"
        elif i in contra:
            group[i] = "contradiction"
        elif STACKS.search(f"{r.quote} {r.quantity} {r.notes}" if not i.startswith("QS-HBM") else r.quantity):
            # D-RS-TI-01b 5: The Information's rows name the 13M claim in their notes only (they test it); no stack figure
            group[i] = "context (tests the claim; states no stack figure)" if i.startswith("QS-TI-") else "relay with the 7M" if i in seven_ids else "claim"
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    D = D.groupby("param_id", sort=False).tail(1)
    rows, cited_by = [], {}
    for d in D.itertuples():
        cited = [i for i in d.evidence_ids.split(";") if i]
        # D-RS-TI-01b 5: a cited id is read in force (pipeline.evidence.inforce), so a derivation still citing a superseded id
        # (RHBM2-004 -> -l2, ...) keeps its group rows; the 7M is carried by what the derivation cites, original or successor
        ids = list(dict.fromkeys(j for i in cited for j in resolve(i, step)))
        orig_of = {j: i for i in cited for j in resolve(i, step)}
        g = [i for i in ids if group.get(i) in ("claim", "relay with the 7M", "derived")]
        if not g and d.param_id not in EXPLICIT_PARAMS:
            continue
        try:
            args = json.loads(d.args) if d.args else {}
        except ValueError:
            args = {}
        mb = args.get("move_basis") or {}
        mb_ids = mb.get("evidence_ids", []) if isinstance(mb, dict) else []
        other = [i for i in ids if i not in g and group.get(i) != "contradiction"]
        seven = seven_of(g, orig_of, seven_ids)
        judgement = d.method == "judgement"
        # the downgraded claim is the 7M; a parameter is a census-correction candidate only if nothing else supports it
        only_7m = bool(g) and set(g) <= set(seven) and not [i for i in other if i in OTHER_BEARS and "independent" in OTHER_BEARS[i]]
        cand = "YES" if (only_7m and judgement) else "no"
        why = []
        if g and not seven:
            why.append("cites no row carrying the 7M")
        elif seven and set(g) - set(seven):
            why.append("also cites group rows other than the 7M (" + ";".join(sorted(set(g) - set(seven))) + ")")
        indep = [i for i in other if "independent" in OTHER_BEARS.get(i, "")]
        if indep:
            why.append("independent support: " + ";".join(indep))
        if not g:
            why.append("cites no SemiAnalysis stack row")
        rested = [i for i in mb_ids if i in g]
        verdict = (
            "stands: no move (rrtriage: a value moves only on on-basis evidence; "
            + ("the range rests on a group row in move_basis: " + ";".join(rested) + ", main to rule" if rested else "no group row in move_basis")
            + "; the customs rows bound the direct Korea -> CN/HK route only, not total stacks, so they cannot narrow it alone)"
        )
        for i in g:
            cited_by.setdefault(i, []).append(d.param_id)
        rows.append(
            dict(
                kind="parameter",
                id=d.param_id,
                grade=";".join(f"{i}:{E.loc[i, 'grade']}" for i in g if i in E.index),
                role="",
                carries_7M=";".join(seven),
                main_ruling="",
                method=d.method,
                values="|".join(str(args.get(k, "")) for k in ("value_low", "value_central", "value_high")),
                group_cited=";".join(g),
                other_cited="; ".join(f"{i} ({OTHER_BEARS.get(i, DERIVED.get(i, E.loc[i, 'quantity'][:70] if i in E.index else ''))})" for i in other),
                in_move_basis=";".join(rested),
                central_by_judgement=judgement,
                verdict=verdict,
                census_candidate=cand + (": " + "; ".join(why) if why else ""),
                quantity="",
                value="",
            )
        )
    ev = []
    # an in-force successor reads its original's 7M note and the ruling (D-RS-TI-01b 5)
    carries = {j: v for k, v in CARRIES_7M.items() for j in [k] + resolve(k, step)}
    ruling = {j: v for k, v in MAIN.items() for j in [k] + (resolve(k, step) if len(resolve(k, step)) == 1 else [])}
    for i, role in group.items():
        r = E.loc[i]
        ev.append(
            dict(
                kind="evidence",
                id=i,
                grade=r.grade,
                role=role,
                carries_7M=carries.get(i, ""),
                main_ruling=ruling.get(i, "") if ruling.get(i, "")[:1] != r.grade else "",
                method="",
                values="",
                group_cited="",
                other_cited="",
                in_move_basis="",
                central_by_judgement="",
                verdict="",
                census_candidate="",
                quantity=r.quantity[:160],
                value=r.value or f"{r.low}|{r.high}",
                cited_by=";".join(cited_by.get(i, [])),
            )
        )
    out = pd.DataFrame(ev + rows + LIMITS)
    out.to_csv(OUT, index=False)
    print(out.groupby(["kind", "role"]).size().to_string())
    p = out[out.kind == "parameter"]
    print(p[["id", "values", "group_cited", "census_candidate"]].to_string(index=False, max_colwidth=90))
    e = out[(out.kind == "evidence") & out.main_ruling.ne("")]
    print("grade differs from main's ruling:", e[["id", "grade", "main_ruling"]].to_string(index=False))


if __name__ == "__main__":
    main()
