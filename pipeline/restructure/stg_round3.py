"""Staged claims, third pass (D-RS-STG-02b): the second-model check's findings SG-R2-D02, G02, H02, E02, E03, D04 and the depends_on part of
F02, as superseding and new evidence rows for pipeline.evidence.ingest (run with --keep-superseded-labels).

Every superseding row names `labels_from`, the first row of its supersession chain, so the ingest restores that row's collection,
extractor, verifier and legacy corpus_sha256 / stg_* fields (SG-R2-H02). One superseding row carries all of a row's changes; its
id is the next -lN of the chain (X-l1 -> X-l2, RHBM2-020-l1b -> RHBM2-020-l2b, QS-HBM-019d -> QS-HBM-019d-l1).
Writes
  evidence/provenance/restructure/STG/claims_qs_r3.csv       the rows to ingest
  validation/restructure/stgingest/STG_R3_ROWS.csv           one line per row: what it supersedes and why
  validation/restructure/stgingest/STG_HANDATTACH_R3.csv     the number-exact re-check of the 13 hand-attached rows and SP-010/011
  validation/restructure/stgingest/STG_FX_WEIGHTING.csv      flat, quarter- and month-weighted TWD/USD conversions (SG-R2-E03)

Usage: python -m pipeline.restructure.stg_round3 --store DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import resolve, steps
from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import TEMPLATE
from pipeline.restructure.stg_round2 import FRED_CID, Builder, token_check

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_r3.csv"
OTHER = [
    "RHBM2-004-l1",
    "RHBM2-005-l1",
    "RHBM2-006-l1",
    "RHBM2-010-l1",
    "RHBM2-020-l1",
    "RHBM2-020-l1b",
    "PT-CTS-101-l1",
    "RSCN-006-l1",
    "RT20a-001-l1",
    "FADE-207-02-l1",
    "FADE-208-02-f1-l1",
    "FADE-208-03-f1-l1",
    "FADE-208-05-f1-l1",
]
SP_FLAGGED = ["QS-SP-010-l1", "QS-SP-011-l1"]
# CoAsia (8096) monthly revenue, MOPS OTC monthly tables (thousand TWD): (row id, capture, ROC year_month, period)
MOPS = [
    ("QS-HBM-M01", "C-b598b60a3cf4e36f", "114_2", "2025-02"),
    ("QS-HBM-M02", "C-1d3ebc4dcd05d4ac", "114_3", "2025-03"),
    ("QS-HBM-M03", "C-28e3279b34ed7c48", "114_4", "2025-04"),
    ("QS-HBM-M04", "C-9fcae9b242647c6f", "113_1", "2024-01"),
    ("QS-HBM-M05", "C-6f5030c092d07f72", "113_2", "2024-02"),
    ("QS-HBM-M06", "C-17a9c7a5ec460f41", "113_3", "2024-03"),
    ("QS-HBM-M07", "C-cd14989b6bcb3af0", "113_4", "2024-04"),
]


def next_id(eid: str, taken: set[str]) -> str:
    """The next free -lN id after eid."""
    m = re.fullmatch(r"(.*)-l(\d+)([a-z]?)", eid)
    n, base, suf = (int(m.group(2)) + 1, m.group(1), m.group(3)) if m else (1, eid, "")
    while f"{base}-l{n}{suf}" in taken:
        n += 1
    taken.add(f"{base}-l{n}{suf}")
    return f"{base}-l{n}{suf}"


def main() -> None:
    """Write the superseding rows for D-RS-STG-02b."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    E, Ei = B.E, B.Ei
    step = steps(E)
    taken = set(E.evidence_id)
    root_of = {}
    for eid in E.evidence_id:  # the first row of each chain (labels_from)
        i, seen = eid, set()
        while i not in seen:
            seen.add(i)
            sup = (json.loads(Ei.loc[i, "legacy_fields"] or "{}").get("supersedes", "") or "").split(";")[0].strip()
            if not sup or sup not in Ei.index:
                break
            i = sup
        root_of[eid] = i
    in_force = lambda ids: ";".join(dict.fromkeys(j for d in ids.split(";") if d.strip() for j in resolve(d.strip(), step)))

    # ---- SG-R2-H02: the 13 rows of other collections (their labels come back through labels_from)
    for eid in OTHER:
        B.change(eid, "labels restored", f"Collection, extractor, verifier and legacy fields restored from {root_of[eid]} (SG-R2-H02; D-RS-STG-02b 5).")
    B.changes["RSCN-006-l1"]["notes"].append("The verifier verified the quote; the page locator (from Quinn's STG-DR-029) came after.")
    # ---- SG-R2-F02 (1): depends_on pointed at ids the same batch superseded -> in force
    for eid in ("RHBM2-020-l1b", "QS-HBM-010-l1"):
        old = B.as_claim(eid)["depends_on"]
        B.change(eid, "depends_on in force", f"depends_on read in force ({old} -> {in_force(old)}; SG-R2-F02).", depends_on=in_force(old))

    # ---- SG-R2-D02 / G02: number-exact re-check of the hand-attached rows, and SP-010/011 with gzip read
    hand = [r.evidence_id for r in E.itertuples() if r.evidence_id not in B.gone and json.loads(r.legacy_fields or "{}").get("capture_id_hand_attached")]
    log = []
    for eid in hand + SP_FLAGGED:
        lf = json.loads(Ei.loc[eid, "legacy_fields"])
        cid = lf.get("capture_id_hand_attached") or ("C-b406c2b688d9d77d" if eid in SP_FLAGGED else "")
        B.ensure_capture(cid)
        st = B.locate(cid, Ei.loc[eid, "quote"])
        ok, where = token_check(B.texts(cid), Ei.loc[eid, "quote"])
        log.append(
            dict(
                row=eid,
                capture_id=cid,
                was="hand-attached" if eid in hand else NO_CAPTURE,
                evkit_locator=st or "located",
                number_exact_check="PASS" if ok else "FAIL",
                where=where,
                result=("kept" if ok else "loses the attachment: flagged") if eid in hand else ("attached by hand: flag off" if ok else "stays flagged"),
            )
        )
        if eid in hand and not ok:
            B.change(
                eid,
                "attachment withdrawn",
                "The number-exact re-check (D-RS-STG-02b 3) does not find the quote's numbers in the"
                " capture window: the hand attachment is withdrawn and the row flagged.",
                capture_id_hand_attached="",
                verifier_status=NO_CAPTURE,
            )
        if eid in SP_FLAGGED and ok:
            B.change(
                eid,
                "attached by hand (gzip read)",
                f"The capture's payload is gzip; read decompressed, the quote is there with"
                f" its numbers ({where}): hand-attached to capture {cid} (column capture_id_hand_attached), flag off (SG-R2-G02).",
                capture_id_hand_attached=cid,
                verifier_status="unverified",
            )
    pd.DataFrame(log).to_csv(OUT / "STG_HANDATTACH_R3.csv", index=False)

    # ---- SG-R2-D04: staged labels
    B.change(
        "QS-FR-010-l1",
        "quantity label",
        "Quantity no longer says MTBI: the slide's text gives 'Reliability (13wk)' and '150 hours' (SG-R2-D04).",
        quantity="ASML NXT:2000i/1980i/1970i: 13-week reliability reaching 150 hours on the ramp",
        uncertainty_type="point (13-week reliability, early life)",
    )
    for eid in ("QS-DR-033-l1", "QS-RW-001-l1"):
        B.change(
            eid,
            "source type; provenance",
            "Source type: an IEEE ASMC 2011 paper (DOI 10.1109/asmc...), not SPIE; provenance"
            " vendor for both rows of the paper (ASML co-authors, on practice with ASML scanners; SG-R2-D04).",
            source_type="peer-reviewed conference paper (IEEE ASMC)",
            provenance="vendor",
        )

    # ---- SG-R2-E03: CoAsia's monthly cells as rows, and QS-HBM-019d re-derived from them
    stub = {k: "" for k in TEMPLATE}
    from pipeline.evkit.extract import extract

    cells, rev = [], {}
    first = Ei.loc["QS-HBM-019-l1"]
    for rid, cid, ym, per in MOPS:
        B.ensure_capture(cid)
        cap = B.store.load(cid)
        text = "\n".join(s.text for s in extract(B.store.payload(cap), cap.content_type, cap.final_url).segments)
        m = re.search(r"\| 8096 \| 擎亞 \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \| (-?[\d.]+) \| (-?[\d.]+) \|", text)
        q = "8096 擎亞 " + " ".join(m.groups())
        st = B.locate(cid, q)
        if st:
            raise SystemExit(f"{rid}: evkit's locator does not place {q!r} ({st})")
        rev[per] = int(m.group(1).replace(",", ""))
        if per.startswith("2025"):
            rev[f"2024-{per[5:]}"] = int(m.group(3).replace(",", ""))
        cells.append(
            dict(
                stub,
                claim_id=rid,
                quantity=f"CoAsia Electronics (8096) monthly revenue, {per}",
                item=f"coasia.revenue.{per}",
                value=str(rev[per] * 1000),
                unit="TWD",
                uncertainty_type="point",
                as_of=per,
                source_title=first.source_title,
                url=cap.url,
                date="2026-12-06",
                page_or_figure=f"MOPS t21sc03_otc_{ym} (row 8096 擎亞)",
                quote=q,
                source_type=first.source_type,
                provenance="official",
                grade="A",
                verifier_status="unverified",
                notes=(
                    "Columns: this month, last month, same month last year (thousand TWD), MoM %, YoY %. A cell QS-HBM-019d sums (SG-R2-E03; D-RS-STG-02b 8)."
                ),
                capture_id=cid,
            )
        )
    rev["2025-01"], rev["2024-01"] = 4871428, 2440564  # QS-HBM-019-l1's own cells
    fred = list(csv.reader(B.store.payload(B.store.load(FRED_CID)).decode().splitlines()))[1:]
    obs = [(d, float(v)) for d, v in fred if v.strip() not in ("", ".")]
    mean = lambda a0, a1: statistics.fmean(v for d, v in obs if a0 <= d <= a1)
    months = ["01", "02", "03", "04"]
    diff = {mm: rev[f"2025-{mm}"] - rev[f"2024-{mm}"] for mm in months}
    total = sum(diff.values())
    flat = mean("2025-01-01", "2025-04-30")
    by_month = sum(diff[mm] * 1000 / mean(f"2025-{mm}-01", f"2025-{mm}-31") for mm in months)
    usd = round(total * 1000 / round(flat, 4))
    old19d = B.as_claim("QS-HBM-019d")
    deps = "QS-HBM-019-l1;" + ";".join(c["claim_id"] for c in cells) + ";QS-FX-003"
    B.change(
        "QS-HBM-019d",
        "re-derived from cell rows",
        f"Re-derived from the eight monthly cell rows (QS-HBM-019-l1 and"
        f" QS-HBM-M01..M07; SG-R2-E03). Month-weighted (each month's difference at that month's H.10 mean): US${by_month / 1e6:,.1f}M"
        f" beside the flat-mean US${usd / 1e6:,.1f}M.",
        value=str(usd),
        depends_on=deps,
        derivation=" + ".join(f"({rev[f'2025-{mm}']:,}-{rev[f'2024-{mm}']:,})" for mm in months)
        + f" = {total:,}k TWD (QS-HBM-019-l1, QS-HBM-M01..M07) / {round(flat, 4)} TWD per USD (QS-FX-003) = US${usd:,}.",
    )
    assert old19d["grade"] == "A"
    # ---- SG-R2-E02 (and the quarter weighting of QS-HBM-017 beside its flat mean)
    q1, q2 = mean("2025-01-01", "2025-03-31"), mean("2025-04-01", "2025-06-30")
    mp = 7255 / 4
    ex1, ex2 = 6581 - mp, 3811 - mp
    q_w = (ex1 / q1 + ex2 / q2) * 1e6
    n17 = B.as_claim("QS-HBM-017-l1")["notes"]
    n17 = re.sub(
        r" ?TWD/USD 32\.5 is an author assumption: no official series \(CBC or Fed H\.10\) is captured, so the US\$ figure is"
        r" not a value[^.]*\.",
        "",
        n17,
    )
    B.change(
        "QS-HBM-017-l1",
        "stale 32.5 text removed",
        f"Quarter-weighted (1Q25 excess {ex1:,.2f}M TWD at {q1:.4f}, 2Q25"
        f" {ex2:,.2f}M at {q2:.4f}; MP average 1,813.75 unrounded): US${q_w / 1e6:,.1f}M beside the flat-mean value (SG-R2-E03).",
        notes_base=n17,
    )
    d19 = B.as_claim("QS-HBM-019-l1")["derivation"]
    B.change(
        "QS-HBM-019-l1",
        "stale 32.5 text removed",
        "The derivation's '(about US$247M at 32.5)' is removed: the US$ value is QS-HBM-019d (SG-R2-E02).",
        derivation=re.sub(r" \(about US\$247M at 32\.5\)", "", d19),
    )
    pd.DataFrame(
        [
            dict(
                row="QS-HBM-017-l1",
                flat_mean=6764e6 / 31.8683,
                weighted=q_w,
                weighting="by quarter (1Q25, 2Q25)",
                rate_flat=31.8683,
                rate_q1=round(q1, 4),
                rate_q2=round(q2, 4),
            ),
            dict(row="QS-HBM-019d", flat_mean=usd, weighted=by_month, weighting="by month (Jan-Apr 2025)", rate_flat=round(flat, 4), rate_q1="", rate_q2=""),
        ]
    ).to_csv(OUT / "STG_FX_WEIGHTING.csv", index=False)

    # ---- assemble
    rows, report = [], []
    for eid, ch in B.changes.items():
        lf = json.loads(Ei.loc[eid, "legacy_fields"] or "{}")
        c = B.as_claim(eid)
        c["capture_id_hand_attached"] = lf.get("capture_id_hand_attached", "")
        f = dict(ch["fields"])
        base = f.pop("notes_base", None)
        if base is not None:
            c["notes"] = base
        c.update(f)
        c["claim_id"] = next_id(eid, taken)
        c["supersedes"] = eid
        c["labels_from"] = root_of[eid]
        c["notes"] = (c["notes"] + " " + " ".join(ch["notes"])).strip()
        if c.get("capture_id"):
            B.ensure_capture(c["capture_id"])
        rows.append(c)
        report.append(
            dict(
                id=c["claim_id"],
                supersedes=eid,
                labels_from=root_of[eid],
                changes="; ".join(ch["why"]),
                grade=c["grade"],
                provenance=c["provenance"],
                source_type=c["source_type"],
                capture_id=c["capture_id"] or c["capture_id_hand_attached"],
                verifier_status=c["verifier_status"],
            )
        )
    for x in cells:
        x.update(capture_id_hand_attached="", labels_from="")
        report.append(
            dict(
                id=x["claim_id"],
                supersedes="",
                labels_from="",
                changes="new cell row",
                grade="A",
                provenance="official",
                source_type=x["source_type"],
                capture_id=x["capture_id"],
                verifier_status="unverified",
            )
        )
    ordered = cells + rows
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ordered)[TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(report).to_csv(OUT / "STG_R3_ROWS.csv", index=False)
    print(
        f"rows: {len(ordered)} ({len(rows)} superseding, {len(cells)} cells); hand-attached re-check:"
        f" {sum(r['number_exact_check'] == 'PASS' for r in log if r['was'] == 'hand-attached')}/{len(hand)} keep;"
        f" SP-010/011: {[r['result'] for r in log if r['row'] in SP_FLAGGED]}; 019d flat {usd / 1e6:.1f}M, by month {by_month / 1e6:.1f}M;"
        f" 017 flat {6764 / 31.8683:.1f}M, by quarter {q_w / 1e6:.1f}M"
    )


if __name__ == "__main__":
    main()
