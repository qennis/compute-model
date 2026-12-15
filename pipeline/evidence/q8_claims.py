"""Q8's merged claims file (research/Q8/claims.csv, 239 rows, the verifier's grades already merged) in the
schema of docs/templates/claims_template.csv, ready for `python -m pipeline.evidence.ingest ... --collection Q8`.

What the conversion keeps and how:
- the verifier's grades as they stand in claims.csv (the merged file carries them: the Japanese statutory points capped at C, the
  seven upgrades); the verifier's corrections from research/Q8/verification_log.csv: the URL of Q8-R1-044 and Q8-R1-045 (cited as
  50 USC 4821, the quotes are 4812(a)(1) and 4813(a)(14)) and the verbatim METI text for Q8-R3-045 (the claim's quote was a
  paraphrase; it moves to the notes); every log row's match and correction go into verifier_notes;
- each claim's reading label (plain text / interpretation / contested) as the first words of notes ("reading: contested.") and,
  with every other Q8 column, in the evidence row's legacy_fields (the ingest stores the full input row);
- the re-keyed bill texts the researchers read (inputs/bill_*.txt) cite the published texts they were keyed from;
- a value that is not a number moves into quantity ("<quantity> = <value>"); the template keeps value numeric.

Usage: python -m pipeline.evidence.q8_claims [--out evidence/phase8b/q8_claims.csv]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .ingest import TEMPLATE_COLUMNS

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research" / "Q8"
OUT = ROOT / "evidence" / "phase8b" / "q8_claims.csv"

# The research inputs (re-keyed bill texts) and the published texts they were keyed from.
INPUTS = {
    "inputs/bill_S4281.txt": "https://www.govinfo.gov/content/pkg/BILLS-119s4281is/html/BILLS-119s4281is.htm",
    "inputs/bill_HR8170.txt": "https://www.govinfo.gov/content/pkg/BILLS-119hr8170ih/html/BILLS-119hr8170ih.htm",
    "inputs/bill_HSUB.txt": "https://docs.house.gov/meetings/FA/FA00/20260422/119191/BILLS-1198170ANSih-U1.pdf",
    "inputs/bill_SA6691_sec6040.txt": "https://www.govinfo.gov/content/pkg/CREC-2026-07-14/html/CREC-2026-07-14-pt1-PgS3947.htm",
}
# The verifier's URL corrections (verification_log.csv: "URL mislabelled as 50 USC 4821").
URL_FIX = {"Q8-R1-044": "https://www.law.cornell.edu/uscode/text/50/4812", "Q8-R1-045": "https://www.law.cornell.edu/uscode/text/50/4813"}
# Q8-R3-045: the verifier's verbatim string replaces the paraphrase (the substance confirmed on the same page).
QUOTE_FIX = {
    "Q8-R3-045": (
        "客観要件は、輸出者が用途の確認又は需要者の確認を行った結果、①大量破壊兵器等の開発、製造、使用又は貯蔵等に用いられるおそれがある場合又は"
        "②通常兵器の開発、製造又は使用に用いられるおそれがある場合に許可申請が必要となる要件です"
    )
}
# Claims with no source opened: the verifier opened Reg 2021/821 Art 2(19) for Q8-R3-051 (the rest of the claim stays C).
SOURCE_FIX = {
    "Q8-R3-051": (
        "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32021R0821",
        "Regulation (EU) 2021/821, Art 2(19) (opened by the verifier); the legal form of the EU China embargo not opened",
    ),
    "Q8-R3-052": ("", "memory (CJEU Werner C-70/94, Leifer C-83/94; not opened)"),
}
READINGS = ("plain text", "interpretation", "contested")


def _num(x: str) -> bool:
    try:
        float(x)
        return True
    except ValueError:
        return False


def _status(s: str) -> str:
    s = s.strip().lower()
    if s.startswith("verified: corrected") or s.startswith("verified: upgraded"):
        return "corrected"
    if s.startswith("verified"):
        return "accepted"
    return "unverified"


def convert(claims: pd.DataFrame, log: pd.DataFrame) -> pd.DataFrame:
    """Q8's claims, with the verifier's corrections applied, as claims-template rows."""
    vlog = {r.claim_id: r for r in log.itertuples()}
    rows = []
    for r in claims.to_dict("records"):
        cid = r["claim_id"]
        if r["reading_type"] not in READINGS:
            raise ValueError(f"{cid}: reading_type {r['reading_type']!r} is not one of {READINGS}")
        url = r["url"].removeprefix("file:").strip()
        url = URL_FIX.get(cid, INPUTS.get(url, url))
        title = r["source_title"]
        if cid in SOURCE_FIX:
            url, title = SOURCE_FIX[cid]
        quantity = r["quantity"].strip() or r["topic"].strip()
        value = r["value"].strip()
        if value and not _num(value):
            quantity, value = f"{quantity} = {value}", ""
        notes = [f"reading: {r['reading_type']}.", r["notes"].strip(), f"Q8 provenance: {r['provenance'].strip()}."]
        if r["url"].strip() and url != r["url"].strip():
            notes.append(f"Cited in Q8 as {r['url'].strip()}.")
        quote = r["quote"]
        if cid in QUOTE_FIX:
            notes.append(f"Q8's quote (a paraphrase, verifier): {quote}")
            quote = QUOTE_FIX[cid]
        vn = [r["verifier_status"].strip(), r["verifier_notes"].strip()]
        if cid in vlog:
            v = vlog[cid]
            vn.append(f"verification_log: opened {v.opened_url or '(nothing)'}; match {v.match}" + (f"; {v.correction}" if v.correction else ""))
        rows.append(
            {
                **{k: "" for k in TEMPLATE_COLUMNS},
                **dict(
                    claim_id=cid,
                    quantity=quantity,
                    item=f"{r['subject']}: {r['topic']}",
                    value=value,
                    low=r["low"],
                    high=r["high"],
                    unit=r["unit"],
                    uncertainty_type="range" if (r["low"] or r["high"]) else ("point" if value else ""),
                    source_title=title,
                    url=url,
                    date=r["date"],
                    page_or_figure=r["page_or_figure"],
                    quote=quote,
                    source_type=r["source_type"],
                    grade=r["grade"],
                    verifier_status=_status(r["verifier_status"]),
                    verifier_notes=" | ".join(x for x in vn if x),
                    notes=" ".join(x for x in notes if x),
                ),
                # Q8's own columns, kept verbatim (the ingest stores the full input row in legacy_fields)
                "q8_subject": r["subject"],
                "q8_topic": r["topic"],
                "q8_value": r["value"],
                "q8_url": r["url"],
                "q8_provenance": r["provenance"],
                "q8_verifier_status": r["verifier_status"],
                "reading_type": r["reading_type"],
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    """Write Q8's claims as a claims-template CSV."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    claims = pd.read_csv(SRC / "claims.csv", dtype=str, keep_default_na=False)
    log = pd.read_csv(SRC / "verification_log.csv", dtype=str, keep_default_na=False)
    out = convert(claims, log)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.out, index=False)
    print(f"{len(out)} claims -> {a.out}")


if __name__ == "__main__":
    main()
