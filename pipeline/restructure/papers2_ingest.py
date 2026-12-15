"""Ten institutional papers (STG-PAP2-001..077; D-RS-PAP2-01, -01a) -> one claims file for
pipeline.evidence.ingest (run with --keep-superseded-labels, for the superseding rows).

1. Imports $MATCH_COMMS_DIR/inbox/PAPER_*.pdf as evkit external captures with the url, sha256 and retrieved time of
   captures_2026-12-06/manifest_papers2.csv (each file's sha256 recomputed first; a mismatch is refused). Private: the store's
   payloads and the raw-layer copies are gitignored.
2. Builds QS-PAP2-nnn rows: provenance and grades by the rulings in D-RS-PAP2-01; each quote placed in its own paper's capture by evkit's locator
   (capture_id), else by the number-exact token check (capture_id_hand_attached), else flagged NO_CAPTURE with the reason.
3. Builds the superseding rows: QS-FR-016-l1 / -017 / -018 (Lamghari-Idrissi: vendor, C, pointers) and QS-FR-030 / -031 /
   FADE-213-27-c1 (Kopp SMT2020 as data: D).

Writes
  evidence/provenance/restructure/STG/claims_qs_pap2.csv   the rows to ingest
  validation/restructure/papers2/PAP2_CAPTURES.csv          one line per PDF: manifest and recomputed sha256, capture id
  validation/restructure/papers2/PAP2_ROWS.csv              one line per staged row and per superseding row: action, house id,
                                                            capture, locator / token result, every mapping applied, flag reason
  validation/restructure/papers2/PAP2_COUNTS.csv            counts computed from PAP2_ROWS

Usage: python -m pipeline.restructure.papers2_ingest --store DIR
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import COMMS, TEMPLATE
from pipeline.restructure.stg_round2 import Builder, token_check

ROOT = Path(__file__).resolve().parents[2]
STAGED = COMMS / "claims_staged" / "claims_papers2_2026-12-06.csv"
MANIFEST = COMMS / "captures_2026-12-06" / "manifest_papers2.csv"
OUT = ROOT / "validation" / "restructure" / "papers2"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_pap2.csv"
COLS = TEMPLATE + ["capture_id", "capture_id_hand_attached", "stg_id", "stg_file", "labels_from"]
D = "D-RS-PAP2-01"

# paper -> (staged row numbers, provenance, grade or None (staged kept), note)
LAMGHARI_KEY = (
    "one source key lamghari-idrissi-2020 (evidence/tables/testimony_sources.csv) with S-b0784fd419, the TU/e open copy"
    " of the same paper (QS-FR-016-l1, QS-FR-017, QS-FR-018; FADE-213-12..14-c1): never an independent second source"
)
PAPERS = {
    "PAPER_lamghari-idrissi2020.pdf": (
        range(1, 15),
        "vendor",
        "C",
        "Provenance vendor (note 221: first author also at ASML; inputs 'inspired by the practice of ASML'). Grade C (note 221 section 1:"
        " model output, not field data; a lower bound for a full cutoff, its no-emergency case still has a normal resupply pipeline)."
        f" Quinn's copy is the IEEE accepted manuscript (doi URL); {LAMGHARI_KEY}.",
    ),
    "PAPER_kopp2020.pdf": (range(15, 23), "independent", None, "Provenance independent: academic authors with an Intel co-author (note 221)."),
    "PAPER_kubis2017.pdf": (range(23, 29), "vendor", None, "Provenance vendor (note 221: ASML-authored, with Lam Research and IMEC)."),
    "PAPER_vandekerkhof2004.pdf": (range(29, 36), "vendor", None, "Provenance vendor (note 221: ASML-authored)."),
    "PAPER_he2013.pdf": (
        range(36, 43),
        "independent",
        None,
        "Fab practitioner testimony (note 221): Micron first author with ASML / Zeiss co-authors; provenance independent; source"
        " registered in evidence/tables/testimony_sources.csv (testimony, incentive class fab, key he2013-micron).",
    ),
    "PAPER_vandenbrink1993.pdf": (
        range(43, 51),
        "vendor",
        None,
        "Provenance vendor (note 221: ASML-authored). PAS-stepper era: analogy evidence for NXT; corroborates rows already in F,"
        " cannot alone move an NXT row (note 221 section 2).",
    ),
    "PAPER_vandenbrink1989.pdf": (
        range(51, 60),
        "vendor",
        None,
        "Provenance vendor (note 221: ASML-authored). PAS-stepper era: analogy evidence for NXT; corroborates rows already in F,"
        " cannot alone move an NXT row (note 221 section 2).",
    ),
    "PAPER_tanaka2006.pdf": (range(60, 64), "vendor", "B", "Provenance vendor, grade B (note 221 section 4: Gigaphoton-authored)."),
    "PAPER_watanabe2007.pdf": (range(64, 70), "vendor", "B", "Provenance vendor, grade B (note 221 section 4: Gigaphoton-authored)."),
    "PAPER_tsushima2009.pdf": (range(70, 78), "vendor", "B", "Provenance vendor, grade B (note 221 section 4: Gigaphoton-authored)."),
}
SOURCE_TYPES = {
    "peer-reviewed conference paper (SPIE), OEM-authored": "conference paper (vendor)",
    "peer-reviewed journal article": "journal article",
    "peer-reviewed conference paper (SPIE), fab-OEM co-authored": "peer-reviewed conference paper (SPIE)",
}
KOPP_D = {15, 18, 19, 20, 21}  # SMT2020's inputs / outputs stated as values: D (D-RS-PAP2-01)
KOPP_NOTE = (
    "Grade {g} -> D (note 221 section 5): SMT2020's litho MTTF of one week is a modelling choice and its MTTR is back-solved"
    " to a target availability; an assumption, not field data."
)
SKIP = {
    3: (
        "QS-FR-018",
        "repeats QS-FR-018 (mean emergency shipment 48 h, the TU/e copy); adds the log-normal parameters"
        " (mu 3.32, sigma 1.05) and 20% within xi_parts, read on p.4 of Quinn's copy (not placed by tool)",
    ),
    51: ("QS-RW-029", "repeats QS-RW-029 (the same abstract sentence, ADS abstract capture C-ac44b7d5f58cbe45)"),
}
KUBIS = 23
KUBIS_QTY = "On-product overlay required for the 5 nm node and beyond: a forward node requirement, not an NXT:1970Ci spec"
KUBIS_NOTE = (
    "Verified (note 221 section 3): verbatim on p.1 of the capture (abstract and introduction). The red-team claim"
    " skipped as a stub in skipped_2026-12-06.csv ('SPIE 2017: for the 5-nm node and beyond, on-product overlay below"
    " 2.5nm is required', doi:10.1117/12.2260000). Re-scoped: a 5 nm requirement, not a 1970Ci spec; on the NXT:1970Ci the"
    " edge overlay is 2-3.3 nm and only with high-order corrections (QS-PAP2-025). SMIC's N+2 / N+3 is 7 nm-class, so 2.5 nm"
    " is an upper (tighter-than-needed) requirement for it; cal_reach_F_ai_yield 'half' stays a marker (D-RS-PAP2-01 4)."
)


def sha(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    """Import the papers' captures and write the claims file."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    from pipeline.evkit.capture import capture_id_for, external_capture, normalise_url
    from pipeline.evkit.extract import extract

    OUT.mkdir(parents=True, exist_ok=True)
    taken = set(B.E.evidence_id)

    # ---- 1. captures (sha256 checked before import)
    M = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    caps, log = {}, []
    for r in M.itertuples():
        p = (MANIFEST.parent / r.file).resolve()
        got = sha(p)
        row = dict(
            file=p.name,
            url=r.url,
            manifest_sha256=r.sha256,
            file_sha256=got,
            retrieved=r.retrieved,
            method=r.method,
            bytes=p.stat().st_size,
            manifest_bytes=r.bytes,
            private=True,
            capture_id="",
            status="",
        )
        if got != r.sha256.lower():
            row["status"] = "refused: sha256 differs from the manifest"
            log.append(row)
            continue
        cid = capture_id_for(normalise_url(r.url), got)
        cap = (
            B.store.load(cid)
            if cid in B.store.index()
            else external_capture(
                B.store,
                p,
                r.url,
                r.sha256,
                r.retrieved,
                r.method,
                note=f"Quinn's institutional pull (captures_2026-12-06), {D}",
                content_type="application/pdf",
                extra=dict(manifest="manifest_papers2.csv", quinn_file=p.name, private=True),
            )
        )
        caps[p.name] = cap
        row.update(capture_id=cap.capture_id, status="imported")
        log.append(row)
    pd.DataFrame(log).to_csv(OUT / "PAP2_CAPTURES.csv", index=False)
    if len(caps) != len(M):
        raise SystemExit("a capture was refused: see PAP2_CAPTURES.csv")
    texts = {f: [(s.locator, s.text) for s in extract(B.store.payload(c), c.content_type, c.final_url).segments] for f, c in caps.items()}

    # ---- 2. the staged rows
    S = pd.read_csv(STAGED, dtype=str, keep_default_na=False)
    paper_of = {n: f for f, (rng, *_) in PAPERS.items() for n in rng}
    rows, report = [], []
    for r in S.itertuples():
        n = int(r.claim_id.rsplit("-", 1)[1])
        f = paper_of[n]
        named = re.search(r"(PAPER_\S+?\.pdf)", r.notes)
        if not named or named.group(1) != f:
            raise SystemExit(f"{r.claim_id}: notes name {named and named.group(1)}, expected {f}")
        cap = caps[f]
        rep = dict(
            stg_id=r.claim_id,
            house_id="",
            action="",
            paper=f,
            capture_id="",
            evkit_locator="",
            token_check="",
            where="",
            verified="",
            provenance=f"{r.provenance} -> ",
            grade=f"{r.grade} -> ",
            source_type="",
            flag_reason="",
            pointer="",
        )
        if n in SKIP:
            rep.update(action="overlap (not ingested)", pointer=f"{SKIP[n][0]}: {SKIP[n][1]}", provenance="", grade="")
            report.append(rep)
            continue
        row = {k: getattr(r, k) for k in TEMPLATE}
        _, prov, grade, note = PAPERS[f]
        notes = [note]
        row["provenance"] = prov
        if grade and "ABCD".index(grade) > "ABCD".index(row["grade"]):
            notes.append(f"Grade {row['grade']} -> {grade} (D-RS-PAP2-01a 1).")
            row["grade"] = grade
        if f == "PAPER_kopp2020.pdf" and n in KOPP_D:
            notes.append(KOPP_NOTE.format(g=row["grade"]))
            row["grade"] = "D"
        if n == KUBIS:
            row["quantity"] = KUBIS_QTY
            row["verifier_status"] = "accepted"
            notes.append(KUBIS_NOTE)
        st = SOURCE_TYPES.get(row["source_type"], row["source_type"])
        if st != row["source_type"]:
            rep["source_type"] = f"{row['source_type']} -> {st}"
            row["source_type"] = st
        if row["url"] != cap.url_as_given:
            raise SystemExit(f"{r.claim_id}: url {row['url']} is not the capture's {cap.url_as_given}")
        # capture: evkit's locator, else the number-exact token check (hand-attach), else the flag
        st_loc = B.locate(cap.capture_id, row["quote"])
        ok, where = token_check(texts[f], row["quote"])
        rep.update(evkit_locator=st_loc or "located", token_check="PASS" if ok else "FAIL", where=where)
        cid, hand = "", ""
        if not st_loc:
            cid = cap.capture_id
            rep["verified"] = "verified (evkit locator)"
        elif ok:
            hand = cap.capture_id
            rep["verified"] = "verified by hand (token check)"
            notes.append(
                f"Verified by hand: the quote is in Quinn's capture {f} ({where}), capture {hand} (column"
                f" capture_id_hand_attached, not the gated capture_id); evkit's locator did not place it ({st_loc}), the"
                f" number-exact token check did ({D} 2)."
            )
        else:
            why = flag_reason(f, n, st_loc)
            rep.update(verified="UNVERIFIED (NO_CAPTURE)", flag_reason=why)
            row["verifier_status"] = NO_CAPTURE
            notes.insert(0, f"Unverified: no capture in which the quote was placed by tool ({why}); cannot move values ({D} 2).")
        row["notes"] = (
            " ".join(notes) + f" Staged as {r.claim_id} (Quinn, {STAGED.name}; staged provenance {r.provenance},"
            f" grade {r.grade}, source type {r.source_type}). " + r.notes
        )
        hid = "QS-PAP2-" + r.claim_id.rsplit("-", 1)[1]
        rows.append(dict(row, claim_id=hid, capture_id=cid, capture_id_hand_attached=hand, stg_id=r.claim_id, stg_file=STAGED.name, labels_from=""))
        rep.update(house_id=hid, action="new", capture_id=cid or hand, provenance=rep["provenance"] + prov, grade=rep["grade"] + row["grade"])
        report.append(rep)

    # ---- 3. superseding rows
    pap = {x["stg_id"]: x["claim_id"] for x in rows}
    lam_ids = "QS-PAP2-001..002, -004..014"
    sup = {
        "QS-FR-016-l1": dict(provenance="vendor", grade="C"),
        "QS-FR-017": dict(provenance="vendor", grade="C"),
        "QS-FR-018": dict(provenance="vendor", grade="C"),
        "QS-FR-030": dict(grade="D"),
        "QS-FR-031": dict(grade="D"),
        "FADE-213-27-c1": dict(grade="D"),
    }
    for eid, ch in sup.items():
        if eid in B.gone:
            raise SystemExit(f"{eid} is already superseded")
        c = B.as_claim(eid)
        lf = __import__("json").loads(B.Ei.loc[eid, "legacy_fields"] or "{}")
        hand = lf.get("capture_id_hand_attached", "") or ""
        for cid in (c["capture_id"], hand):
            if cid and not B.ensure_capture(cid):
                raise SystemExit(f"{eid}: capture {cid} not found in this store or integration's")
        old = {k: c[k] for k in ch}
        c.update(ch)
        if eid.startswith("QS-FR-01"):
            add = (
                f"Provenance {old.get('provenance')} -> vendor and grade {old.get('grade')} -> C (note 221: Lamghari-Idrissi 2020,"
                f" first author also at ASML; model output, not field data; D-RS-PAP2-01 3, -01a 1). {LAMGHARI_KEY[0].upper()}"
                f"{LAMGHARI_KEY[1:]}. Quinn's IEEE accepted-manuscript copy of the paper is ingested as {lam_ids} (lane PAPERS2)."
            )
            if eid == "QS-FR-018":
                add += f" STG-PAP2-003 (not ingested) {SKIP[3][1][len('repeats QS-FR-018 (mean emergency shipment 48 h, the TU/e copy); ') :]}."
        else:
            add = (
                KOPP_NOTE.format(g=old["grade"]) + " Kopp, Hassoun, Kalir (Intel), Moench 2020 (IEEE TSM) is the paper behind the"
                " dataset: QS-PAP2-015..022 (lane PAPERS2; D-RS-PAP2-01 5)."
            )
        c["notes"] = (c["notes"] + " " + add).strip()
        c["supersedes"] = eid
        new = B.next_id(eid if not eid.endswith("-l1") else eid.rsplit("-", 1)[0])
        if new in taken:
            raise SystemExit(new)
        rows.append({**{k: "" for k in COLS}, **c, "claim_id": new, "capture_id_hand_attached": hand, "stg_id": "", "stg_file": "", "labels_from": ""})
        report.append(
            dict(
                stg_id="",
                house_id=new,
                action=f"supersedes {eid}",
                paper="",
                capture_id=c["capture_id"] or hand,
                evkit_locator="",
                token_check="",
                where="",
                verified="as the superseded row",
                provenance=f"{old.get('provenance', c['provenance'])} -> {c['provenance']}",
                grade=f"{old['grade']} -> {c['grade']}",
                source_type="",
                flag_reason="",
                pointer=add[:200],
            )
        )
    pd.DataFrame(rows)[COLS].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    R = pd.DataFrame(report)
    R.to_csv(OUT / "PAP2_ROWS.csv", index=False)
    cnt = pd.Series(
        {
            "staged": int(R.stg_id.ne("").sum()),
            "not ingested (overlap)": int(R.action.eq("overlap (not ingested)").sum()),
            "new rows": int(R.action.eq("new").sum()),
            "verified (evkit locator)": int(R.verified.eq("verified (evkit locator)").sum()),
            "verified by hand (token check)": int(R.verified.eq("verified by hand (token check)").sum()),
            "flagged NO_CAPTURE": int(R.verified.eq("UNVERIFIED (NO_CAPTURE)").sum()),
            "superseding rows": int(R.action.str.startswith("supersedes").sum()),
            "rows to ingest": len(rows),
        }
    )
    cnt.rename("rows").to_csv(OUT / "PAP2_COUNTS.csv", index_label="count")
    print(cnt.to_string())
    print(f"pointers: {pap.get('STG-PAP2-023')} is the Kubis row; claims -> {CLAIMS_OUT.relative_to(ROOT)}")


def flag_reason(f: str, n: int, st: str) -> str:
    """Why neither evkit's locator nor the token check placed the quote (read from the capture's extracted text)."""
    if f == "PAPER_vandenbrink1989.pdf":
        return (
            "the PDF's text layer doubles every character run ('MATCHINGMATCHING', 'waferwafer'), so the extracted text never"
            " holds the words as written; Quinn matched against de-duplicated text; evkit locator: " + st
        )
    if f == "PAPER_lamghari-idrissi2020.pdf":
        return (
            "two-column page extracted line by line, so the other column's words fall inside the sentence (and '1,500' is"
            " extracted '1, 500', subscripts such as t_em run into words); the number-exact check needs a number beside its"
            " words; evkit locator: " + st
        )
    return "evkit locator: " + st


if __name__ == "__main__":
    main()
