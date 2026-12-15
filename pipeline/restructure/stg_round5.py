"""Staged claims, fifth pass (D-RS-STG-02f): SG-R4-P01 (QS-SP-032-p2) and SG-R4-D03 (the token-based hand-attach re-check and every
probe set), and QS-SEMI-014-l1's depends_on in force, as superseding rows for pipeline.evidence.ingest
(run with --keep-superseded-labels).

Writes
  evidence/provenance/restructure/STG/claims_qs_r5.csv       the rows to ingest
  validation/restructure/stgingest/STG_R5_ROWS.csv           one line per row
  validation/restructure/stgingest/STG_HANDATTACH_R5.csv     the re-check of every in-force hand-attached row
  validation/restructure/stgingest/STG_PROBES_R5.csv         the probe sets: six-way number alterations, and same-page swaps (each
                                                             number of a quote replaced by every other number on its page)

Usage: python -m pipeline.restructure.stg_round5 --store DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import resolve, steps
from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import TEMPLATE
from pipeline.restructure.stg_round2 import Builder, norm, token_check
from pipeline.restructure.stg_round3 import next_id
from pipeline.restructure.stg_round4 import NUM, mutations

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_r5.csv"


def page_swaps(quote: str, page: str) -> list[str]:
    """Each number of the quote replaced in turn by every other number printed on the page (the second-model check's same-page probe)."""
    nums = list(dict.fromkeys(re.findall(r"[-−–]?\d+(?:[.,]\d+)*", norm(page))))  # every number printed, inside tokens too
    out = []
    for m in NUM.finditer(quote):
        v = float(m.group(0).replace(",", ""))
        for n in nums:
            try:
                if float(n.replace(",", "").replace("−", "-").replace("–", "-")) == v:
                    continue
            except ValueError:
                continue
            out.append(quote[: m.start()] + n + quote[m.end() :])
    return list(dict.fromkeys(out))


def main() -> None:
    """Write the superseding rows and the hand-attach re-check for D-RS-STG-02f."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    E, Ei = B.E, B.Ei
    step = steps(E)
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

    # ---- SG-R4-D03: re-check and probes
    hand = [r.evidence_id for r in E.itertuples() if r.evidence_id not in B.gone and json.loads(r.legacy_fields or "{}").get("capture_id_hand_attached")]
    log, probes = [], []
    detached = {"QS-CTS-022-l2": "C-df630100dedc8a1e", "QS-CTS-023-l2": "C-df630100dedc8a1e"}  # withdrawn by D-RS-STG-02d: probes only
    for eid in hand + list(detached):
        cid = detached.get(eid) or json.loads(Ei.loc[eid, "legacy_fields"])["capture_id_hand_attached"]
        B.ensure_capture(cid)
        texts = B.texts(cid)
        q = Ei.loc[eid, "quote"]
        ok, where = token_check(texts, q)
        log.append(
            dict(
                row=eid,
                capture_id=cid,
                check="PASS" if ok else "FAIL",
                where=where,
                result=("already detached (round 4); probes only" if eid in detached else "kept" if ok else "loses the attachment: flagged"),
            )
        )
        if not ok and eid not in detached:
            B.change(
                eid,
                "attachment withdrawn",
                "The token-based re-check (D-RS-STG-02f 2: whole numbers, within the sentence) does"
                " not find the quote in the capture: the hand attachment is withdrawn and the row flagged.",
                capture_id_hand_attached="",
                verifier_status=NO_CAPTURE,
            )
        loc = re.search(r"\d+", Ei.loc[eid, "locator"] or "")
        pdf = bool(re.fullmatch(r"p\.\d+", where or "")) or str(B.store.load(cid).content_type).endswith("pdf")
        pages = (
            ([(w, t) for w, t in texts if w == where] if pdf else texts)
            or [(w, t) for w, t in texts if loc and re.fullmatch(rf"p\.?\s*{loc.group(0)}", w or "")]
            or texts
        )
        for alt in mutations(q):
            probes.append(dict(row=eid, probe="six-way alteration", altered_quote=alt, passes=token_check(texts, alt)[0]))
        for w, page in pages:
            for alt in page_swaps(q, page):
                probes.append(dict(row=eid, probe=f"same-page swap ({w})", altered_quote=alt, passes=token_check(texts, alt)[0]))
    pd.DataFrame(log).to_csv(OUT / "STG_HANDATTACH_R5.csv", index=False)
    P = pd.DataFrame(probes)
    P.to_csv(OUT / "STG_PROBES_R5.csv", index=False)

    # ---- SG-R3/R4: QS-SEMI-014-l1's depends_on in force
    c = B.as_claim("QS-SEMI-014-l1")
    deps = ";".join(dict.fromkeys(j for d in c["depends_on"].split(";") if d.strip() for j in resolve(d.strip(), step)))
    B.change("QS-SEMI-014-l1", "depends_on in force", f"depends_on read in force ({c['depends_on']} -> {deps}; D-RS-STG-02f 3).", depends_on=deps)
    # ---- SG-R4-P01: QS-SP-032-p2 (built without the kept stg_row: the ingest no longer copies it)
    B.change("QS-SP-032-p1", "rebuilt without the staged row text", "")

    rows, report = [], []
    for eid, ch in B.changes.items():
        lf = json.loads(Ei.loc[eid, "legacy_fields"] or "{}")
        c = B.as_claim(eid)
        c["capture_id_hand_attached"] = lf.get("capture_id_hand_attached", "")
        c.update(ch["fields"])
        c["claim_id"] = "QS-SP-032-p2" if eid == "QS-SP-032-p1" else next_id(eid, taken)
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
    assert "interviewee" not in json.dumps(rows, ensure_ascii=False)
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows)[TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(report).to_csv(OUT / "STG_R5_ROWS.csv", index=False)
    by = P.groupby("probe").passes.agg(["sum", "count"]) if len(P) else None
    print(
        f"rows: {len(rows)}; re-check: {sum(r['check'] == 'PASS' for r in log if r['row'] in hand)}/{len(hand)} keep"
        f" (fail: {[r['row'] for r in log if r['check'] == 'FAIL']}); probes pass: {int(P.passes.sum())} of {len(P)}"
        f" (six-way {int(P[P.probe == 'six-way alteration'].passes.sum())}/{int((P.probe == 'six-way alteration').sum())},"
        f" same-page {int(P[P.probe != 'six-way alteration'].passes.sum())}/{int((P.probe != 'six-way alteration').sum())})"
    )


if __name__ == "__main__":
    main()
