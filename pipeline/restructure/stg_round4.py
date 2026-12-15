"""Staged claims, fourth pass (D-RS-STG-02d): the second-model check's findings SG-R3-D02 (re-check and probes), C02 (QS-SP-010/011 notes),
F03 (depends_on in force), the internal-content rule on QS-SP-032, and RSCN-006-l2's verifier note, as superseding rows for
pipeline.evidence.ingest (run with --keep-superseded-labels).

Writes
  evidence/provenance/restructure/STG/claims_qs_r4.csv       the rows to ingest
  validation/restructure/stgingest/STG_R4_ROWS.csv           one line per row
  validation/restructure/stgingest/STG_HANDATTACH_R4.csv     the re-check of every in-force hand-attached row
  validation/restructure/stgingest/STG_PROBES_R4.csv         every number of each hand-attached quote altered in turn: passes?

Usage: python -m pipeline.restructure.stg_round4 --store DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import steps
from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import TEMPLATE
from pipeline.restructure.stg_round2 import Builder, token_check
from pipeline.restructure.stg_round3 import next_id

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_r4.csv"
NUM = re.compile(r"\d+(?:[.,]\d+)*")
OLD_FLAG_TEXT = [
    r"UNVERIFIED \(D-RS-STG-01a\):.*?cannot move values\.\s*",
    r"Unverified: no capture of its source in which the quote was located.*?\(D-RS-STG-02 5\)\.\s*",
]


def mutations(quote: str) -> list[str]:
    """Each number of the quote altered in turn: last digit +1 and -1 (mod 10), first digit +1, first two digits swapped, a 0
    appended, the last digit dropped."""
    out = []
    for m in NUM.finditer(quote):
        n = m.group(0)
        digits = [i for i, ch in enumerate(n) if ch.isdigit()]
        last, first = digits[-1], digits[0]
        alts = {
            n[:last] + str((int(n[last]) + 1) % 10) + n[last + 1 :],
            n[:last] + str((int(n[last]) + 9) % 10) + n[last + 1 :],
            n[:first] + str((int(n[first]) + 1) % 10) + n[first + 1 :],
            n + "0",
        }
        if len(digits) > 1:
            alts.add(n[:last].rstrip(".,"))  # the last digit dropped
        if len(digits) > 1 and n[digits[0]] != n[digits[1]]:
            a, b = digits[0], digits[1]
            alts.add(n[:a] + n[b] + n[a + 1 : b] + n[a] + n[b + 1 :])
        val = float(n.replace(",", ""))
        for alt in sorted(a for a in alts if a and float(a.replace(",", "")) != val):  # a different number, not a respelling
            out.append(quote[: m.start()] + alt + quote[m.end() :])
    return out


def main() -> None:
    """Write the superseding rows and probes for D-RS-STG-02d."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    E, Ei = B.E, B.Ei
    taken = set(E.evidence_id)
    root_of = {}
    for eid in E.evidence_id:
        i, seen = eid, set()
        while i not in seen:
            seen.add(i)
            sup = (json.loads(Ei.loc[i, "legacy_fields"] or "{}").get("supersedes", "") or "").split(";")[0].strip()
            if not sup or sup not in Ei.index:
                break
            i = sup
        root_of[eid] = i

    # ---- SG-R3-D02: re-check every in-force hand-attached row; the probe set
    hand = [r.evidence_id for r in E.itertuples() if r.evidence_id not in B.gone and json.loads(r.legacy_fields or "{}").get("capture_id_hand_attached")]
    log, probes = [], []
    for eid in hand:
        cid = json.loads(Ei.loc[eid, "legacy_fields"])["capture_id_hand_attached"]
        B.ensure_capture(cid)
        texts = B.texts(cid)
        q = Ei.loc[eid, "quote"]
        ok, where = token_check(texts, q)
        log.append(dict(row=eid, capture_id=cid, check="PASS" if ok else "FAIL", where=where, result="kept" if ok else "loses the attachment: flagged"))
        if not ok:
            B.change(
                eid,
                "attachment withdrawn",
                "The re-check with bracketed numbers and whole tokens (D-RS-STG-02d 1) does not find"
                " the quote's numbers in the capture window: the hand attachment is withdrawn and the row flagged.",
                capture_id_hand_attached="",
                verifier_status=NO_CAPTURE,
            )
        for alt in mutations(q):
            probes.append(dict(row=eid, altered_quote=alt, passes=token_check(texts, alt)[0]))
    pd.DataFrame(log).to_csv(OUT / "STG_HANDATTACH_R4.csv", index=False)
    P = pd.DataFrame(probes)
    P.to_csv(OUT / "STG_PROBES_R4.csv", index=False)

    # ---- SG-R3-C02: the old flag sentences off QS-SP-010-l2 / -011-l2
    for eid in ("QS-SP-010-l2", "QS-SP-011-l2"):
        n = B.as_claim(eid)["notes"]
        for pat in OLD_FLAG_TEXT:
            n = re.sub(pat, "", n)
        B.change(eid, "old flag sentences removed", "", notes_base=n)
    # ---- SG-R3-F03: depends_on (and text) at the in-force ids
    c = B.as_claim("RHBM2-020-l2b")
    B.change(
        "RHBM2-020-l2b",
        "depends_on in force",
        "depends_on: QS-HBM-010-l1 -> QS-HBM-010-l2 (SG-R3-F03).",
        depends_on=c["depends_on"].replace("QS-HBM-010-l1", "QS-HBM-010-l2"),
    )
    c = B.as_claim("QS-HBM-019d-l1")
    B.change(
        "QS-HBM-019d-l1",
        "depends_on in force",
        "depends_on and text: QS-HBM-019-l1 -> QS-HBM-019-l2 (SG-R3-F03).",
        depends_on=c["depends_on"].replace("QS-HBM-019-l1", "QS-HBM-019-l2"),
        derivation=c["derivation"].replace("QS-HBM-019-l1", "QS-HBM-019-l2"),
        notes_base=c["notes"].replace("QS-HBM-019-l1", "QS-HBM-019-l2"),
    )
    # ---- RSCN-006-l2: the verifier's note
    vn = B.as_claim("RSCN-006-l2")["verifier_notes"]
    B.change(
        "RSCN-006-l2",
        "verifier note",
        "",
        verifier_notes=(vn + " " if vn else "") + "The page locator ('p. 1', from Quinn's"
        " STG-DR-029; D-RS-STG-02 3(d)) was added after Fable 5.1's verification, which saw the quote, not this locator.",
    )
    # ---- D-RS-TX-01b / -01i: QS-SP-032's notes tie the public pseudonym to the internal interview
    n = B.as_claim("QS-SP-032")["notes"]
    B.change("QS-SP-032", "internal-content text removed", "", notes_base=n.replace(" (the team's interviewee)", ""))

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
        c["claim_id"] = f"{eid}-p1" if eid == "QS-SP-032" else next_id(eid, taken)
        taken.add(c["claim_id"])
        c["supersedes"] = eid
        c["labels_from"] = root_of[eid]
        c["notes"] = (c["notes"] + " " + " ".join(x for x in ch["notes"] if x)).strip()
        rows.append(c)
        report.append(
            dict(
                id=c["claim_id"],
                supersedes=eid,
                labels_from=root_of[eid],
                changes="; ".join(ch["why"]),
                verifier_status=c["verifier_status"],
                capture_id=c["capture_id"] or c["capture_id_hand_attached"],
            )
        )
    # every depends_on in force, the batch's own supersessions included (SG-R3-F03)
    st = steps(
        pd.concat(
            [
                E[["evidence_id", "legacy_fields"]],
                pd.DataFrame([dict(evidence_id=r["claim_id"], legacy_fields=json.dumps({"supersedes": r["supersedes"]})) for r in rows]),
            ]
        )
    )
    stale = [(r["claim_id"], d) for r in rows for d in r["depends_on"].split(";") if d.strip() and d.strip() in st]
    if stale:
        raise SystemExit(f"depends_on names superseded ids: {stale}")
    assert "interviewee" not in json.dumps(rows, ensure_ascii=False)
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows)[TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(report).to_csv(OUT / "STG_R4_ROWS.csv", index=False)
    print(
        f"rows: {len(rows)}; hand-attached re-check: {sum(r['check'] == 'PASS' for r in log)}/{len(log)} keep"
        f" (fail: {[r['row'] for r in log if r['check'] == 'FAIL']}); probes: {int(P.passes.sum())} of {len(P)} altered quotes pass"
    )


if __name__ == "__main__":
    main()
