"""The Information, second pass (D-RS-TI-01b 3-4): superseding rows QS-TI-012-l1 (TI-R1-03) and QS-TI-023-l1 (TI-R1-04), built from the
rows as ingested (claims_qs_ti.csv), for pipeline.evidence.ingest --keep-superseded-labels.
Writes evidence/provenance/restructure/STG/claims_qs_ti_r2.csv and validation/restructure/theinfo/TI_R2_ROWS.csv.
Usage: python -m pipeline.restructure.ti_round2"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_ti.csv"
OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_ti_r2.csv"
REP = ROOT / "validation" / "restructure" / "theinfo" / "TI_R2_ROWS.csv"
STALE_023 = "KCS July 2026 statement itself not captured (UNVERIFIED). Strategic-goods share ~1/3 = ~$187M, all categories of strategic goods, not HBM alone. "


def main() -> None:
    """Write the two superseding rows (D-RS-TI-01b)."""
    C = pd.read_csv(SRC, dtype=str, keep_default_na=False).set_index("claim_id")
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    have = set(E.evidence_id)
    assert not {"QS-TI-012-l1", "QS-TI-023-l1"} & have, "round 2 already ingested"
    rows, rep = [], []
    r = C.loc["QS-TI-012"].to_dict()
    r.update(
        claim_id="QS-TI-012-l1",
        supersedes="QS-TI-012",
        depends_on="IFR-17;QS-TI-013-l1",
        notes=r["notes"]
        + (
            " Superseding note (D-RS-TI-01b 3, TI-R1-03): the published rule names FIVE countries, Indonesia,"
            " Malaysia, Singapore, Thailand and Brazil (IFR-17, A); the article's 'seven additional countries' is"
            " the superseded leak (QS-TI-013-l1, D). This row stands for the timing only (announced 'as soon as"
            " this month'; the IFR took effect 2026-11-19). Quote, timing and grade C unchanged."
        ),
    )
    rows.append(r)
    rep.append(
        dict(
            house_id="QS-TI-012-l1",
            supersedes="QS-TI-012",
            grade=r["grade"],
            change="note: five countries published; 'seven' is the superseded leak",
            finding="TI-R1-03",
        )
    )
    r = C.loc["QS-TI-023"].to_dict()
    assert STALE_023 in r["notes"], "staged sentence not found"
    r.update(
        claim_id="QS-TI-023-l1",
        supersedes="QS-TI-023",
        derivation="",
        depends_on="QS-TI-K01;QS-TI-K02",
        notes=r["notes"].replace(STALE_023, "")
        + (
            " Superseding row (D-RS-TI-01b 4, TI-R1-04): the staged '770bn won / 3 = ~257bn won (~$187M)' derivation and the"
            " 'not captured (UNVERIFIED)' note are dropped. The KCS release is captured: the strategic-goods figure is QS-TI-K02's"
            " 2,430 억 won (243.0bn won), 31.5% of 7,703 (QS-TI-K01), the article's 'a third'; all strategic goods, not"
            " HBM-specific (the KCS release names no HBM or memory)."
        ),
    )
    rows.append(r)
    rep.append(
        dict(
            house_id="QS-TI-023-l1",
            supersedes="QS-TI-023",
            grade=r["grade"],
            change="'/3' derivation and 'not captured' note dropped; K02's 2,430 억 won (31.5%) cited",
            finding="TI-R1-04",
        )
    )
    cols = list(C.reset_index().columns)
    pd.DataFrame(rows)[cols].to_csv(OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(rep).to_csv(REP, index=False)
    print(pd.DataFrame(rep).to_string(index=False))


if __name__ == "__main__":
    main()
