"""D-RS-VER-03: the debate's ruling on the pending parameters: the superseding rows that re-quote / re-locate the B3 rows read
with pdftotext -layout, and RWM-023's quote extended to the next sentence (claims for pipeline.evidence.ingest
--keep-superseded-labels; each quote is verbatim on its page in pdftotext -layout, elided where the layout interleaves columns).

Usage: python -m pipeline.restructure.ver_debate --store evidence/evkit/store [--ids A;B --out CSV]
       -> evidence/provenance/restructure/VER/claims_ver_debate.csv (the first ten, D-RS-VER-03);
          claims_ver_debate_b3.csv (--ids B3-E-048;B3-E-050;B3-J-009;B3-J-010, D-RS-VER-03a)
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "provenance" / "restructure" / "VER" / "claims_ver_debate.csv"
LAYOUT = (
    "Re-located under D-RS-VER-03 (main's ruling via debate): the earlier quote failed the mechanical verifier only through "
    "PDF text-extraction order (column interleave / footnote mark / stream order); read with pdftotext -layout, the passage is "
    "verbatim on the page named. The quote is given as the layout prints it, elided ('...') where the layout interleaves "
    "another column."
)
TEL_QUOTE = (
    "SPE New Equipment Sales by Product* ... Coater/developer Etch system Deposition system ... Cleaning system Wafer "
    "prober Others ... * Percentages on the graph show the composition ratio of new"
)
TEL_DERIV = (
    "chart reading: the composition label of the {grp} segment in the {col} column of the chart 'SPE New Equipment Sales by "
    "Product' (IR2026 p.83; pdftotext -layout prints 2025.3 as 27% / 35% / 19% / 13% / 4% / 2% and 2026.3 as 28% / 36% / "
    "20% / 9% / 5% / 2%, coater/developer and etch first), as a share"
)
FS_QUOTE = (
    "Field Solutions Sales ... Used equipment and modification ... Parts and services ... Field Solutions sales for FY2026 "
    "were ... 626.0 billion yen, up 16.3% YoY"
)
FS_DERIV = (
    "chart reading: the {seg} segment of the FY2026 bar in the chart 'Field Solutions Sales' (slide 9; pdftotext -layout prints "
    "the FY2026 bar as 435.9 (parts and services) and 190.0 (used equipment and modification), total 626.0): {v} billion yen"
)
ROWS = {
    "B3-E-041": dict(
        quote="Equipment revenue 2,457.5 2,303.3 ... Spares & Services revenue 715.7 629.4 ... Total 3,173.2 2,932.7",
        page_or_figure="ASM Annual Report 2025, p.195 (Notes: revenue disaggregation; 2025, 2024)",
    ),
    "B3-E-042": dict(
        quote="Equipment revenue 2,457.5 2,303.3 ... Spares & Services revenue 715.7 629.4 ... Total 3,173.2 2,932.7",
        page_or_figure="ASM Annual Report 2025, p.195 (Notes: revenue disaggregation; 2025, 2024)",
    ),
    "B3-E-045": dict(
        quote="equipment sales from China represented more than 30% of total ASM ... revenue, a higher share than we had guided at the start of the year",
        page_or_figure="ASM Annual Report 2025, p.7 (CEO letter)",
    ),
    "B3-J-027": dict(
        quote="新規装置 （注）２ 386,252 27,753 37,037 7,599 458,643 5,898 464,541",
        page_or_figure="有価証券報告書 (Yuho) FY2026/03, p.111 (収益認識関係: 新規装置 row; （注）２ is a note mark, not a number)",
    ),
    "B3-J-033": dict(
        quote="Coater/Developer, FLA, Other ... Single-wafer cleaner 65 70 80 75 ... Batch-type cleaner 25 20 15 20 ... "
        "Note: Above shares are rounded to be shown in 5% increments",
        page_or_figure="FY2026/03 Q4 results presentation, p.39 (Appendix, Sales composition by product; the "
        "third row, 'Coater/Developer, FLA, Other', reads 10 10 5 5 in pdftotext -layout)",
        derivation="the FY2026/03 column of the 'Coater/Developer, FLA, Other' row (5, in %), as a share",
    ),
    "B3-J-012": dict(
        quote=TEL_QUOTE,
        page_or_figure="TEL Integrated Report 2026, p.83 (SPE New Equipment Sales by Product)",
        derivation=TEL_DERIV.format(grp="coater/developer", col="2026.3"),
    ),
    "B3-J-013": dict(
        quote=TEL_QUOTE,
        page_or_figure="TEL Integrated Report 2026, p.83 (SPE New Equipment Sales by Product)",
        derivation=TEL_DERIV.format(grp="etch system", col="2026.3"),
    ),
    "B3-J-015": dict(
        quote=TEL_QUOTE,
        page_or_figure="TEL Integrated Report 2026, p.83 (SPE New Equipment Sales by Product)",
        derivation=TEL_DERIV.format(grp="coater/developer", col="2025.3"),
    ),
    "B3-J-016": dict(
        quote=TEL_QUOTE,
        page_or_figure="TEL Integrated Report 2026, p.83 (SPE New Equipment Sales by Product)",
        derivation=TEL_DERIV.format(grp="etch system", col="2025.3"),
    ),
    # D-RS-VER-03a: the other B3 rows of the same class ((b) failed only through extraction order), re-quoted under D-RS-VER-03's
    # ruling that every B3 failure is such an artefact
    "B3-E-048": dict(
        quote="Backlog at the end of the year 1,246.9 1,565.7",
        page_or_figure="ASM Annual Report 2025, p.38 (10.1 Order intake and backlog; 2025, 2024, change)",
    ),
    "B3-E-050": dict(
        quote="Backlog at the end of the year 1,246.9 1,565.7 ... Book-to-bill ratio (new orders divided by ... revenue) 0.9 1.0",
        page_or_figure="ASM Annual Report 2025, p.38 (10.1 Order intake and backlog; 2025, 2024)",
    ),
    # B3-J-028 (ポストセールス他) is not re-quoted: the two extractors order its （注）２ mark differently (before / after the
    # numbers), so no quote passes both ingest's corpus check and evkit's locator; tm.screen.svc_share is held for a ruling.
    "B3-J-009": dict(
        quote=FS_QUOTE,
        page_or_figure="FY2026 Q4 presentation (April 30, 2026), slide 9 (Field Solutions Sales)",
        derivation=FS_DERIV.format(seg="parts and services", v="435.9"),
    ),
    "B3-J-010": dict(
        quote=FS_QUOTE,
        page_or_figure="FY2026 Q4 presentation (April 30, 2026), slide 9 (Field Solutions Sales)",
        derivation=FS_DERIV.format(seg="used equipment and modification", v="190.0"),
    ),
    "RWM-023": dict(
        quote="In Canada, a fluorspar mine that was previously idled in 2022, restarted production and made its first "
        "shipment of acid-grade fluorspar at the end of August. The company anticipated ramping up production to "
        "200,000 tons per year.",
        note=(
            "Quote extended to the next sentence (D-RS-VER-03 6), which holds the 200,000 tons per year the row states; "
            "context only for west.hf.sub_end_yr (fluorspar tonnage, not a substitution date)."
        ),
    ),
}


def main() -> None:
    """Write the superseding rows the debate settled."""
    from pipeline.restructure.stg_ingest import TEMPLATE
    from pipeline.restructure.stg_round2 import Builder

    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--ids", default="", help="only these rows (';')")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    B = Builder(Path(a.store))
    out = []
    for eid, ch in ROWS.items():
        if a.ids and eid not in a.ids.split(";"):
            continue
        c = B.as_claim(eid)
        lf = json.loads(B.Ei.loc[eid, "legacy_fields"] or "{}")
        if c.get("capture_id"):
            B.ensure_capture(c["capture_id"])
        n = 1
        while f"{eid}-v{n}" in B.ids:
            n += 1
        c.update(
            claim_id=f"{eid}-v{n}",
            supersedes=eid,
            labels_from=eid,
            verifier_status="unverified",
            quote=ch["quote"],
            page_or_figure=ch.get("page_or_figure", c["page_or_figure"]),
            derivation=ch.get("derivation", c["derivation"]),
            notes=(c["notes"] + " " + ch.get("note", LAYOUT)).strip(),
        )
        c["corpus_sha256"] = lf.get("corpus_sha256", "")
        out.append(c)
    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out, columns=TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from", "corpus_sha256"]).to_csv(
        out_path, index=False, quoting=csv.QUOTE_NONNUMERIC
    )
    print(len(out), "claims ->", out_path)


if __name__ == "__main__":
    main()
