"""Two private institutional PDFs (D-RS-PAP2B-01).

  import   de Boeij et al. 2024 (SPIE 12953 129530S) and Socha 2021 (IITC) -> evkit external captures (tier import), private,
           with the url, sha256 and retrieved time of captures_2026-12-06/manifest_papers2.csv (sha256 recomputed first).
           -> PAP2B_CAPTURES.csv; evidence/evkit/PRIVATE_CAPTURES.csv appended.
  claims   STG-DB24-001..007 -> QS-DB24-001..007 with the corrections from the independent quote check, and the
           superseding rows of RLB-002 / RLB-003 (capture reference only). -> claims_pap2b_db24.csv, claims_pap2b_rlb.csv,
           PAP2B_ROWS.csv
  private  after the ingest: the raw-layer copies of the two private captures removed, raw/manifests/captures.csv restored to
           its bytes before the ingest (--prefix). -> PAP2B_PRIVATE.csv
  socha    recapture_wanted.csv's closure counted from files -> PAP2B_SOCHA.csv
  report   PAP2B_TIERS.csv, PAP2B_THROUGHPUT.csv (report only; no row moves)
  scan     no tracked file holds a run of more than 25 words of either PDF's text (counts only) -> PAP2B_SCAN.csv

Usage: python -m pipeline.restructure.papers2b {import,claims,private,socha,report,scan} [--store DIR]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
from pipeline.paths import comms_dir

ROOT = Path(__file__).resolve().parents[2]
COMMS = comms_dir()
MANIFEST = COMMS / "to_mini" / "captures_2026-12-06" / "manifest_papers2.csv"
STAGED = COMMS / "to_mini" / "claims_staged" / "claims_deboeij2024_2026-12-07.csv"
WANTED = COMMS / "to_main" / "recapture_wanted.csv"
CHECK = COMMS / "to_main" / "recapture3_check.csv"
OUT = ROOT / "validation" / "restructure" / "papers2b"
CLAIMS = ROOT / "evidence" / "provenance" / "restructure" / "PAP2B"
PRIVATE = ROOT / "evidence" / "evkit" / "PRIVATE_CAPTURES.csv"
STORE = ROOT / "evidence" / "evkit" / "store"
D = "D-RS-PAP2B-01"
FILES = {
    "PAPER_deboeij2024.pdf": "de Boeij et al. 2024, Proc. SPIE 12953 129530S (licensed full text)",
    "PAPER_socha2021.pdf": "Socha 2021, IEEE IITC (licensed full text)",
}
CORPUS_SOCHA = "raw/filings/papers/10.1109_IITC51362.2021.9537543.pdf"
MAX_RUN = 25


def sha(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


KK_FILES = {
    "PAPER_klinkhamer2022.pdf": "Klinkhamer et al. 2022, Proc. SPIE 12051 120510K (licensed full text)",
    "PAPER_kubis2020.pdf": "Kubis et al. 2020, Proc. SPIE 11326 113260M (licensed full text)",
}
D3 = "D-RS-PAP2B-03"


def captures(which: tuple[str, ...] = ("PAP2B_CAPTURES.csv", "PAP2B_CAPTURES_03.csv")) -> dict[str, str]:
    """File name -> capture id, from the capture logs written so far."""
    out: dict[str, str] = {}
    for name in which:
        if (OUT / name).exists():
            c = pd.read_csv(OUT / name, dtype=str, keep_default_na=False)
            out.update(zip(c.file, c.capture_id))
    return out


# ---- import ---------------------------------------------------------------------------------------------------------------------
def cmd_import(store_root: Path, files: dict[str, str] = FILES, out_name: str = "PAP2B_CAPTURES.csv", dec: str = D) -> None:
    """Import the named private PDFs into the store as external captures (manifest sha256 recomputed first)."""
    from pipeline.evkit.capture import Store, capture_id_for, external_capture, normalise_url

    store = Store(store_root)
    M = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    M = M[M.file.str.replace("../", "", regex=False).isin(files)]
    log = []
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
            action="",
        )
        if got != r.sha256.lower():
            row["action"] = "refused: sha256 differs from the manifest"
            log.append(row)
            continue
        cid = capture_id_for(normalise_url(r.url), got)
        if cid in store.index():
            cap = store.load(cid)
            row["action"] = "already indexed (same bytes)"
        else:
            cap = external_capture(
                store,
                p,
                r.url,
                r.sha256,
                r.retrieved,
                r.method,
                note=f"Quinn's institutional pull (captures_2026-12-06), {dec}",
                content_type="application/pdf",
                extra=dict(manifest="manifest_papers2.csv", quinn_file=p.name, private=True, private_marked_by=dec),
            )
            row["action"] = "imported (external capture, tier import, private)"
        prob = store.verify_problem(cap)
        row.update(capture_id=cap.capture_id, verify_problem=prob, capture_private=bool((cap.extra or {}).get("private")))
        log.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT / out_name, index=False)
    have = {r["capture_id"] for r in csv.DictReader(open(PRIVATE, encoding="utf-8"))}
    add = [(x["capture_id"], files[x["file"]]) for x in log if x["capture_id"] and x["capture_id"] not in have]
    if add:
        with open(PRIVATE, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            for cid, what in add:
                w.writerow([cid, f"{what}; store only: never committed, no raw-layer copy", dec])
    print(pd.DataFrame(log)[["file", "capture_id", "action"]].to_string())
    if len(log) != 2 or any(x["action"].startswith("refused") for x in log):
        raise SystemExit("a capture was refused or missing")


# ---- claims ---------------------------------------------------------------------------------------------------------------------
DB24_SOURCE_TYPE = "conference paper (vendor)"
# STG id -> field corrections (after the independent quote check) and the note recording them
DB24_FIX = {
    "STG-DB24-001": (
        dict(low="", uncertainty_type="upper bound"),
        "Lead's correction (independent check): the paper gives '>6,000 wafers per day' as an 'as much as' figure; "
        "recorded as an upper (best-case) figure, uncertainty type 'upper bound', not the staged 'lower bound' (low "
        "6000 dropped).",
    ),
    "STG-DB24-002": (
        dict(uncertainty_type="upper bound"),
        "Lead's correction (independent check): 295 wph is the tool's stated capability, in the same 'as much as' "
        "sentence; recorded as an upper (nameplate) figure, uncertainty type 'upper bound', not a point.",
    ),
    "STG-DB24-003": (
        dict(page_or_figure="p.4 (129530S-4) §2.2", quote="The NXT:1980Fi has the capability to run at 330 wafer per hour"),
        "Lead's correction (independent check): the staged p.1 quote is a forward-looking sentence on 'ArFi "
        "systems'; quote and locator replaced by the model-specific p.4 sentence on the NXT:1980Fi.",
    ),
    "STG-DB24-004": (
        dict(low="", high=""),
        "Lead's correction (independent check): 57 with OVO4 confirmed (p.3); 38 is OVO3's count (Fig. 2 caption), "
        "not a bound on 57: dropped as low and kept here as context only.",
    ),
    "STG-DB24-005": (
        dict(
            quantity="Correctable (low-frequency) overlay improvement attributed mainly to overlay feedback control "
            "(APC), in-line feedforwards (reticle- and lens-heating control) and improved alignment / "
            "image-align sensors",
            quote="The improvement of the correctable part (lower part of the spectrum) is mainly due to the adoption of overlay feedback control (APC)",
        ),
        "Lead's correction (independent check): the paper does not say 'fab-side', 'fab-run' or 'vendor'; the label "
        "is removed from the quantity. That APC is run by the fab is OUR inference (it is consistent with fab-run "
        "intra-field APC, not stated). The same sentence also credits in-line feedforwards (reticle- and "
        "lens-heating control) and improved alignment and image-align sensors (HW and SW), which are scanner-side. "
        "Quote cut to its first 22 words (D-RS-PAP2B-01 1: rows hold at most 25 words); the rest of the sentence "
        "is the paraphrase above.",
    ),
    "STG-DB24-006": (
        dict(
            quantity="Reduction of the high-frequency overlay residual needs scanner hardware improvements combined "
            "with system metrology, especially spatial high-frequency grid calibrations",
            quote="scanner hardware improvements such as stages, stage position control, wafer clamps, optical "
            "column control, combined with system metrology, esp. spatial high-frequent grid calibrations",
        ),
        "Lead's correction (independent check): the paper does not say 'vendor' or who runs grid calibration in the "
        "field (p.7 names reticle-stage grid calibrations only as a design improvement); any attribution to the "
        "OEM is OUR inference. The sentence opens 'Reduction of the high-frequency part of the spectrum requires "
        "various'; quote cut to a contiguous span of 24 words (D-RS-PAP2B-01 1).",
    ),
    "STG-DB24-007": (
        dict(page_or_figure="p.4 (129530S-4) Fig. 4"),
        "Lead's correction (independent check): the quote and Fig. 4 are on p.4 (129530S-4), not p.5.",
    ),
}
# staged notes with a label the paper does not support: replaced (the staged text is kept in PAP2B_ROWS.csv)
DB24_NOTES = {
    "STG-DB24-004": "Relevant to calibration tiers: OVO3 38 parameters -> OVO4 57 parameters made accessible for intra-field "
    "overlay corrections. Shows which intra-field corrections an external control interface exposes; does not say "
    "who runs the underlying lens / grid calibration.",
    "STG-DB24-005": "Splits overlay into a correctable part and a high-frequency part (QS-DB24-006). Bears on the calibration tiers "
    "(PAP2B_TIERS.csv): corroborates; moves no row.",
    "STG-DB24-006": "Pairs with QS-DB24-005. Does not state who runs grid calibrations in the field, nor how often.",
}


def _words(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+", s))


def _change(k: str, old: str, new: str) -> str:
    """A field change for PAP2B_ROWS.csv; a quote change is recorded by word counts only (no long verbatim text, D-RS-PAP2B-01 1)."""
    if k == "quote":
        return f"quote: staged quote ({_words(old)} words) -> new quote ({_words(new)} words; in the claims file)"
    return f"{k}: {old!r} -> {new!r}"


def cmd_claims(store_root: Path) -> None:
    """Write the claims for the private papers, each quote located in its own capture."""
    from pipeline.evkit.capture import Store
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote
    from pipeline.restructure.stg_ingest import TEMPLATE
    from pipeline.restructure.stg_round2 import Builder, token_check

    store = Store(store_root)
    caps = captures()
    docs = {f: extract(store.payload(store.load(c)), "application/pdf", store.load(c).final_url) for f, c in caps.items()}
    texts = {f: [(s.locator, s.text) for s in d.segments] for f, d in docs.items()}
    CLAIMS.mkdir(parents=True, exist_ok=True)
    report = []

    # pdftotext (reading order) of each capture, whitespace collapsed: evkit's extractor interleaves the Socha PDF's vertical
    # margin DOI watermark into the text column ('errors from OPC,10.1109/IITC...'), which defeats its locator and the token check
    plain = {}
    for f, c in caps.items():
        cap = store.load(c)
        t = subprocess.run(["pdftotext", str(store.root / cap.payload_path), "-"], capture_output=True, text=True).stdout
        plain[f] = " ".join(t.split())

    def place(f: str, quote: str) -> tuple[str, str, str, str]:
        qm = find_quote(docs[f], quote)
        ok, where = token_check(texts[f], quote)
        if qm.status in ("exact", "normalised"):
            return caps[f], "", qm.status, "PASS" if ok else "FAIL"
        if ok:
            return "", caps[f], qm.status, "PASS"
        if " ".join(quote.split()) in plain[f]:
            return "", caps[f], qm.status, "FAIL (evkit text); PASS on pdftotext, whitespace collapsed"
        return "", "", qm.status, "FAIL"

    # DB24
    S = pd.read_csv(STAGED, dtype=str, keep_default_na=False)
    rows = []
    for r in S.itertuples():
        row = {k: getattr(r, k) for k in TEMPLATE}
        fix, why = DB24_FIX.get(r.claim_id, ({}, ""))
        before = {k: row[k] for k in fix}
        row.update(fix)
        row["source_type"] = DB24_SOURCE_TYPE
        row["supersedes"] = ""
        if _words(row["quote"]) > MAX_RUN:
            raise SystemExit(f"{r.claim_id}: quote over {MAX_RUN} words")
        cid, hand, loc, tok = place("PAPER_deboeij2024.pdf", row["quote"])
        hid = "QS-DB24-" + r.claim_id.rsplit("-", 1)[1]
        staged_note = DB24_NOTES.get(r.claim_id, r.notes)
        notes = [
            f"{D} 2: Quinn's staged {r.claim_id} (claims_deboeij2024_2026-12-07.csv; provenance vendor, grade B as staged; "
            f"source type '{r.source_type}' -> '{DB24_SOURCE_TYPE}'). ASML-authored."
        ]
        if why:
            notes.append(why)
        if cid:
            notes.append(f"Placed by evkit's locator ({loc}) in the private capture of the paper (sha256 f32d02bf19b8...).")
        elif hand:
            notes.append(
                f"Verified by hand: evkit's locator did not place the quote ({loc}); the number-exact token check did; "
                f"capture {hand} in column capture_id_hand_attached (D-RS-STG-02 3(e))."
            )
        else:
            row["verifier_status"] = "unverified: no capture"
            notes.append("Unverified: the quote was placed by neither the locator nor the token check.")
        notes.append("Independent quote check (lead, 7 Dec): verbatim. Private capture (licensed full text): store only, never committed. " + staged_note)
        row["verifier_notes"] = ""
        row["notes"] = " ".join(notes)
        rows.append(dict(row, claim_id=hid, capture_id=cid, capture_id_hand_attached=hand, labels_from=""))
        report.append(
            dict(
                stg_id=r.claim_id,
                house_id=hid,
                action="new (RS-PAP2B)",
                supersedes="",
                corrected_fields=";".join(_change(k, before[k], fix[k]) for k in fix),
                quote_words=_words(row["quote"]),
                locator_status=loc,
                token_check=tok,
                capture_id=cid,
                capture_id_hand_attached=hand,
                staged_notes_replaced=r.claim_id in DB24_NOTES,
            )
        )
    cols = TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]
    pd.DataFrame(rows, columns=cols).to_csv(CLAIMS / "claims_pap2b_db24.csv", index=False, quoting=csv.QUOTE_ALL)

    # RLB-002 / RLB-003: identical but for the capture reference and the note
    B = Builder(store_root)
    out = []
    for eid in ("RLB-002", "RLB-003"):
        if eid in B.gone:
            raise SystemExit(f"{eid} is already superseded")
        c = B.as_claim(eid)
        cid, hand, loc, tok = place("PAPER_socha2021.pdf", c["quote"])
        if not (cid or hand):
            raise SystemExit(f"{eid}: quote not placed in the Socha capture: STOP and report")
        new = B.next_id(eid)
        note = (
            f"{D} 3: basis restored to the hashed original, Quinn's institutional copy PAPER_socha2021.pdf (sha256 "
            f"09fb43d1611de386...; private capture, store only, never committed). The quote is verbatim on PDF p.1 (independent "
            f"check, lead 7 Dec; evkit locator: {loc}; token check: {tok}); it does not contradict the row (no value; "
            f"{'quadrature / independent' if eid == 'RLB-002' else 'linear / systematic'} case). This PDF is not the corpus "
            f"payload {CORPUS_SOCHA} (sha256 12853538...), on which the mechanical verifier had reported 'quote not found'. "
            f"Lifts the hold of svc.drift_combine (verify_gate.PENDING_FADE, D-RS-VER-04) for this row."
        )
        c.update(claim_id=new, supersedes=eid, verifier_status="unverified", notes=(c["notes"] + " " + note).strip())
        out.append(dict(c, capture_id=cid, capture_id_hand_attached=hand, labels_from=""))
        report.append(
            dict(
                stg_id="",
                house_id=new,
                action="supersedes (capture reference only)",
                supersedes=eid,
                corrected_fields="",
                quote_words=_words(c["quote"]),
                locator_status=loc,
                token_check=tok,
                capture_id=cid,
                capture_id_hand_attached=hand,
                staged_notes_replaced=False,
            )
        )
    pd.DataFrame(out, columns=cols).to_csv(CLAIMS / "claims_pap2b_rlb.csv", index=False, quoting=csv.QUOTE_ALL)
    pd.DataFrame(report).to_csv(OUT / "PAP2B_ROWS.csv", index=False)
    print(pd.DataFrame(report)[["house_id", "locator_status", "token_check", "capture_id", "capture_id_hand_attached"]].to_string())


# ---- private: undo the ingest's raw-layer export ----------------------------------------------------------------------------------
def cmd_private(prefix: str, log_name: str = "PAP2B_PRIVATE.csv") -> None:
    """Mark the raw-layer manifest rows added since the prefix file as private captures."""
    priv = set(captures().values())
    man = ROOT / "raw" / "manifests" / "captures.csv"
    before = Path(prefix).read_bytes()
    log = []
    now = list(csv.DictReader(open(man, encoding="utf-8")))
    old = {(r["source_id"], r["capture_id"]) for r in csv.DictReader(before.decode("utf-8").splitlines())}
    for r in now:
        if (r["source_id"], r["capture_id"]) not in old:
            if r["capture_id"] not in priv:
                raise SystemExit(f"captures.csv gained a non-private row {r['capture_id']}: not expected here")
            log.append(dict(capture_id=r["capture_id"], source_id=r["source_id"], action="captures.csv row dropped (private)"))
    for cid in sorted(priv):
        for d in (ROOT / "raw" / "sources").glob(f"*/captures/{cid}"):
            shutil.rmtree(d)
            log.append(dict(capture_id=cid, source_id=d.parent.parent.name, action="raw-layer copy removed (private)"))
    man.write_bytes(before)
    left = [str(d) for cid in priv for d in (ROOT / "raw" / "sources").glob(f"*/captures/{cid}")]
    log.append(dict(capture_id="", source_id="", action=f"captures.csv restored to its pre-ingest bytes; raw-layer copies left: {len(left)}"))
    pd.DataFrame(log).to_csv(OUT / log_name, index=False)
    print(pd.DataFrame(log).to_string())


# ---- fix01b: superseding rows for the second-model check's lows (D-RS-PAP2B-01b 2) -------------------------------------------------------------------
PATH_NOTE = re.compile(r"evkit capture (C-[0-9a-f]{16}) \(raw/sources/[^)]*\)\.")
LIFT = "Lifts the hold of svc.drift_combine (verify_gate.PENDING_FADE, D-RS-VER-04) for this row."
HOLD = (
    "D-RS-PAP2B-01b: the hold of svc.drift_combine (verify_gate.PENDING_FADE, D-RS-VER-04) stays: the quote is verbatim under "
    "pdftotext's reading order, but evkit's extraction column order fails it mechanically; it waits for main's visual ruling "
    "or a registered reading-order fallback (01a's lift withdrawn)."
)
Q004 = (
    "Overlay control parameters made accessible via the external control interface (OVO4)",
    "Overlay control parameters exposed to the fab via the external control interface (OVO4)",
)


def cmd_fix01b(store_root: Path) -> None:
    """Write superseding rows for QS-DB24-001..007 and RLB-002/003-l1 (D-RS-PAP2B-01b)."""
    from pipeline.restructure.stg_round2 import Builder
    from pipeline.restructure.stg_ingest import TEMPLATE

    B = Builder(store_root)
    out, rep = [], []
    for eid in [f"QS-DB24-00{i}" for i in range(1, 8)] + ["RLB-002-l1", "RLB-003-l1"]:
        if eid in B.gone:
            raise SystemExit(f"{eid} is already superseded")
        c = B.as_claim(eid)
        lf = __import__("json").loads(B.Ei.loc[eid].legacy_fields)
        hand = lf.get("capture_id_hand_attached", "")
        changed = []
        if eid.startswith("QS-DB24"):
            m = PATH_NOTE.search(c["notes"])
            if not m:
                raise SystemExit(f"{eid}: no raw-layer path note")
            c["notes"] = PATH_NOTE.sub(f"evkit capture {m.group(1)} (private capture: store only, no raw-layer copy; D-RS-PAP2B-01b).", c["notes"])
            changed.append("note: raw-layer path -> capture id")
            if eid == "QS-DB24-004":
                if c["quantity"] != Q004[1]:
                    raise SystemExit("004's quantity is not the expected one")
                c["quantity"] = Q004[0]
                c["notes"] += (
                    " D-RS-PAP2B-01b (Fable FB-P2B, low): quantity 'exposed to the fab' -> 'made accessible'; that the "
                    "fab's own APC uses these parameters is our inference, not the paper's statement."
                )
                changed.append("quantity: 'exposed to the fab' -> 'made accessible' (our inference noted)")
        else:
            if LIFT not in c["notes"]:
                raise SystemExit(f"{eid}: lift sentence not found")
            c["notes"] = c["notes"].replace(LIFT, HOLD)
            changed.append("note: hold lifted -> hold stays")
        new = B.next_id(eid.rsplit("-l", 1)[0] if eid.startswith("RLB") else eid)
        c.update(claim_id=new, supersedes=eid, verifier_status="unverified")
        out.append(dict(c, capture_id_hand_attached=hand, labels_from=""))
        rep.append(dict(house_id=new, supersedes=eid, changes="; ".join(changed), capture_id=c.get("capture_id", ""), capture_id_hand_attached=hand))
    cols = TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]
    pd.DataFrame(out, columns=cols).to_csv(CLAIMS / "claims_pap2b_01b.csv", index=False, quoting=csv.QUOTE_ALL)
    pd.DataFrame(rep).to_csv(OUT / "PAP2B_ROWS_01b.csv", index=False)
    print(pd.DataFrame(rep).to_string())


# ---- kk_claims: STG-KK-001..006 (D-RS-PAP2B-03) ---------------------------------------------------------------------------------
KK_STAGED = COMMS / "to_mini" / "claims_staged" / "claims_klinkhamer_kubis_2026-12-07.csv"
KK_PAPER = {
    1: "PAPER_klinkhamer2022.pdf",
    2: "PAPER_klinkhamer2022.pdf",
    3: "PAPER_klinkhamer2022.pdf",
    4: "PAPER_klinkhamer2022.pdf",
    5: "PAPER_kubis2020.pdf",
    6: "PAPER_kubis2020.pdf",
}
FUTURE = (
    "Abstract (p.1) says 'fully incorporated'; the body (p.3, p.9) says the manipulator control 'will be fully embedded' "
    "in the scanner software (future tense): forward-looking, weak support for the software-keeps-running assumption. "
    "Context for tier S (S is empty); no move."
)
KK_FIX = {
    "STG-KK-001": (
        dict(
            quote="distortion control is fully incorporated in the scanner software and allows for lens fingerprint "
            "optimization, better dynamic lens heating control, and scanner stability control"
        ),
        FUTURE + " The paper does not say whether recalibrating the manipulator needs ASML service. Quote cut to 24 "
        "words (the sentence ends 'to maintain overlay performance over time').",
    ),
    "STG-KK-002": (
        dict(quote="external scanner overlay optimization interface is made available that enables machine-to-machine matching within the immersion platform"),
        FUTURE + " The interface makes matching corrections available (also for cross-matching to the EUV platform, "
        "same sentence); it is not evidence that the fab runs them routinely without ASML. Quote cut to 18 words.",
    ),
    "STG-KK-003": (
        dict(
            page_or_figure="p.4 §4 (Simulation results), Fig. 4",
            quote="By taking the distortion data after full scanner setup, the residual (lens) fingerprint of the "
            "scanner without high order distortion manipulator is captured",
        ),
        "Main's wording (10:35): the quote sits in section 4 'Simulation results'; 'after full scanner setup' is never "
        "defined as installation, and the fingerprint captured is the OTHER scanner's (the one without the high-order "
        "distortion manipulator); the paper is silent on recurrence or re-matching in the field. The 'install-time, not "
        "recurring' reading is OUR inference from silence: consistent with D-RS-FADE-07d's matching -> O, not "
        "strengthening it. 07d's flip condition: checked, not met (silent). The staged note's 'a vendor step' is "
        "dropped as unstated. Quote cut to its first sentence (23 words); the next says the correction can be fed to "
        "the scanner via its interface.",
    ),
    "STG-KK-004": (
        dict(
            quote="external overlay control can be optimized combining scanner data, data from overlay metrology "
            "targets after litho, and data from on-device overlay metrology after etch"
        ),
        "The paper presents it as 'a possible control scheme' (p.3, Fig. 3); 'fab-run APC' is not stated: OUR inference. Quote starts after 'The' (25 words).",
    ),
    "STG-KK-005": (
        dict(quote="Scanner monitor wafers with etched reference marks have been modified to create a variety of global warp levels"),
        "Main's wording (10:35): verbatim (p.1 abstract, restated p.2 section 2), so it lifts the UNVERIFIED flag on "
        "this quote only. That flag was carried by the briefing note baseliner_reference_wafers.md; no evidence row "
        "held the quote, so none is superseded (D-RS-PAP2B-03 2). It verifies the quote, NOT a remake cadence: the "
        "paper says nothing about who makes, remakes, owns or requalifies monitor / reference wafers, or how often; "
        "the wafers were modified once for the experiment; its 'flat reference wafers' are bare-Si controls. Context "
        "for coupling only: coupling-in-F's basis is unchanged (QS-RW-016 / FADE-216-R02, the patents) and the "
        "coupling-O state stays always shown. Authors: Kubis, Jin, Steen, Beckers (ASML); Shaikh, van Schravendijk "
        "(Lam). Quote cut to 18 words (the sentence goes on with the bow range +300 to -550 um).",
    ),
    "STG-KK-006": (
        dict(page_or_figure="p.3 §3, Fig. 1 (overlay m3s residuals)"),
        "5.4 nm is the Fig. 1 m3s residual of the flat reference wafer (8.6 nm for the +200 um bowl, 13 nm for the "
        "-350 um umbrella, p.3 / p.4). The abstract's 'about 1nm' for flat reference wafers is a different metric "
        "(non-linear residuals): not conflated.",
    ),
}
KK_NOTES = {  # staged notes with a reading the paper does not support: replaced
    "STG-KK-001": "Full-text confirmation of the abstract sentence previously graded from the abstract only.",
    "STG-KK-002": "Bears on the matching rows' tier (S / F / O).",
    "STG-KK-003": "Bears on the matching rows' tier (07d: matching -> O).",
    "STG-KK-004": "Inputs: scanner data plus fab metrology (overlay targets after litho, on-device after etch).",
    "STG-KK-005": "Reference-wafer tiering: context only.",
}


def cmd_kk_claims(store_root: Path) -> None:
    """Write the claims for the third batch of papers, each quote located in its own capture."""
    from pipeline.evkit.capture import Store
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote
    from pipeline.restructure.stg_ingest import TEMPLATE
    from pipeline.restructure.stg_round2 import token_check

    store = Store(store_root)
    caps = captures(("PAP2B_CAPTURES_03.csv",))
    docs, plain = {}, {}
    for f, c in caps.items():
        cap = store.load(c)
        docs[f] = extract(store.payload(cap), "application/pdf", cap.final_url)
        plain[f] = " ".join(subprocess.run(["pdftotext", str(store.root / cap.payload_path), "-"], capture_output=True, text=True).stdout.split())
    S = pd.read_csv(KK_STAGED, dtype=str, keep_default_na=False)
    rows, rep = [], []
    for r in S.itertuples():
        n = int(r.claim_id.rsplit("-", 1)[1])
        f = KK_PAPER[n]
        row = {k: getattr(r, k) for k in TEMPLATE}
        fix, why = KK_FIX.get(r.claim_id, ({}, ""))
        before = {k: row[k] for k in fix}
        row.update(fix)
        row.update(source_type=DB24_SOURCE_TYPE, supersedes="", verifier_notes="")
        if _words(row["quote"]) > MAX_RUN:
            raise SystemExit(f"{r.claim_id}: quote over {MAX_RUN} words")
        qm = find_quote(docs[f], row["quote"])
        ok, _ = token_check([(s.locator, s.text) for s in docs[f].segments], row["quote"])
        cid = hand = ""
        if qm.status in ("exact", "normalised"):
            cid, how = caps[f], f"placed by evkit's locator ({qm.status})"
        elif ok or " ".join(row["quote"].split()) in plain[f]:
            hand, how = (
                caps[f],
                (
                    f"evkit's locator: {qm.status}; placed by "
                    + ("the number-exact token check" if ok else "pdftotext reading order")
                    + " (column capture_id_hand_attached, D-RS-STG-02 3(e))"
                ),
            )
        else:
            raise SystemExit(f"{r.claim_id}: quote not placed: STOP and report")
        hid = "QS-KK-" + r.claim_id.rsplit("-", 1)[1]
        row["notes"] = " ".join(
            x
            for x in [
                f"{D3} 2: Quinn's staged {r.claim_id} (claims_klinkhamer_kubis_2026-12-07.csv; provenance vendor, grade B as staged; "
                f"source type '{r.source_type}' -> '{DB24_SOURCE_TYPE}'). ASML-authored.",
                why,
                f"evkit capture {caps[f]} (private capture: store only, no raw-layer copy; {how}); independent quote check (lead, 7 Dec): verbatim, on the stated page. Private capture "
                f"(licensed full text): store only, never committed.",
                KK_NOTES.get(r.claim_id, r.notes),
            ]
            if x
        )
        rows.append(dict(row, claim_id=hid, capture_id=cid, capture_id_hand_attached=hand, labels_from=""))
        rep.append(
            dict(
                stg_id=r.claim_id,
                house_id=hid,
                paper=f,
                corrected_fields=";".join(_change(k, before[k], fix[k]) for k in fix),
                quote_words=_words(row["quote"]),
                placement=how,
                capture_id=cid,
                capture_id_hand_attached=hand,
                staged_notes_replaced=r.claim_id in KK_NOTES,
                moves_row="no",
            )
        )
    cols = TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]
    pd.DataFrame(rows, columns=cols).to_csv(CLAIMS / "claims_pap2b_kk.csv", index=False, quoting=csv.QUOTE_ALL)
    pd.DataFrame(rep).to_csv(OUT / "PAP2B_KK.csv", index=False)
    print(pd.DataFrame(rep)[["house_id", "quote_words", "placement"]].to_string())


# ---- socha: recapture_wanted closure -----------------------------------------------------------------------------------------------
def cmd_socha() -> None:
    """Report the wanted rows' in-force status and verifier results."""
    from pipeline.evidence.inforce import in_force

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    R = pd.read_csv(ROOT / "evidence" / "tables" / "verification_results.csv", dtype=str, keep_default_na=False)
    W = pd.read_csv(WANTED, dtype=str, keep_default_na=False)
    C = pd.read_csv(CHECK, dtype=str, keep_default_na=False)
    last = C.groupby("id").tail(1).set_index("id")
    inf = in_force(E)
    Ei = E.set_index("evidence_id")
    out = []
    for r in W.itertuples():
        v = last.verdict.get(r.id, "")
        rows = inf.get(r.id, [r.id])
        st = [Ei.verification_status.get(x, "") for x in rows]
        caps = []
        for x in rows:
            lf = Ei.legacy_fields.get(x, "")
            m = re.findall(r'"capture_id(?:_hand_attached)?": "(C-[0-9a-f]{16})"', lf)
            caps += m
        res = R[R.evidence_id.isin(rows)].groupby("evidence_id").tail(1)
        out.append(
            dict(
                id=r.id,
                check_verdict_last=v,
                in_force=";".join(rows),
                in_force_status=";".join(st),
                in_force_capture=";".join(dict.fromkeys(caps)),
                verifier_last=";".join(f"{a}:{b}" for a, b in zip(res.evidence_id, res.result)),
                hashed_original=bool(caps),
                # closed: the independent check's last verdict is PASS, or the in-force row cites a capture and is not
                # flagged 'no capture' (QS-CTS-022 / -023: FAIL on -l2, restored as -l3 / -l4, D-RS-PAY-03a 4)
                closed_by="check PASS" if v == "PASS" else ("in-force row with a capture" if caps and "no capture" not in ";".join(st) else ""),
                closed=v == "PASS" or (bool(caps) and "no capture" not in ";".join(st)),
            )
        )
    df = pd.DataFrame(out)
    # D-RS-PAP2B-01b 3 (FB-P2B): what the closure means
    df["closure_meaning"] = (
        "closed = a hashed original exists for the id (independent check PASS on a hashed capture, or the "
        "in-force row cites a capture); it does NOT mean the row verifies: in_force_status and verifier_last "
        "are the verification reading (RLB-002 / -003: mechanical FAIL, svc.drift_combine held)"
    )
    df.to_csv(OUT / "PAP2B_SOCHA.csv", index=False)
    print(df[["id", "check_verdict_last", "in_force", "hashed_original", "closed"]].to_string())
    print(f"closed {int(df.closed.sum())} / {len(df)}; with a capture in force {int(df.hashed_original.sum())} / {len(df)}")


# ---- report: tiers and throughput (report only; no row moves) ----------------------------------------------------------------------
def _param(pid: str) -> tuple[str, str, str, str]:
    for f in sorted((ROOT / "params").glob("*.csv")):
        P = pd.read_csv(f, dtype=str, keep_default_na=False)
        if "param" in P and pid in set(P.param):
            r = P[P.param == pid].iloc[0]
            return r.value_low, r.value_central, r.value_high, r.unit
    raise KeyError(pid)


def cmd_report() -> None:
    """Report how the papers bear on the reach tiers and the scanner drift row (report only)."""
    import yaml

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    reach = cfg["china"]["reach"]
    tf, to = reach.get("tier_F", []), reach.get("tier_O", [])
    D_ = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False).groupby("param_id").tail(1)
    grid_reason = D_[D_.param_id == "svc.scanner_q1.grid.drift_q"].reason.iloc[0]
    nets_loop = "escapes the fab's loop" in grid_reason
    g = _param("svc.scanner_q1.grid.drift_q")
    tiers = [
        dict(
            item="correctable overlay (DB24 p.2)",
            evidence_id="QS-DB24-005",
            paper_says="the correctable (low-frequency) part improved mainly through overlay feedback control (APC), in-line "
            "feedforwards (reticle / lens heating) and improved alignment / image-align sensors (HW and SW)",
            paper_does_not_say="who runs APC (fab or vendor); 'fab-run' is our inference",
            model_row="Q1 drift rows (e.g. svc.scanner_q1.grid.drift_q " + "|".join(g[:3]) + ")",
            model_reading=(
                "Q1's rows are the residual that escapes the fab's loop (derivation reason of svc.scanner_q1.grid."
                f"drift_q names it: {nets_loop}); fab-run intra-field APC is already netted"
            ),
            verdict="consistent (indirect): compatible with fab-run intra-field APC netted in Q1's loop; not direct evidence of it",
            moves_row="no",
        ),
        dict(
            item="high-frequency overlay / grid (DB24 p.2)",
            evidence_id="QS-DB24-006",
            paper_says="reducing the high-frequency part needs scanner hardware (stages, position control, clamps, optical column "
            "control) combined with system metrology, esp. spatial high-frequency grid calibrations",
            paper_does_not_say="who runs grid calibration in the field, nor how often (no recurrence statement)",
            model_row=f"china.reach tiers on this base (configs/toy.yaml): grid in tier_F = {'grid' in tf}, in tier_O = {'grid' in to}",
            model_reading=(
                "D-RS-FADE-07d / -07e (restructure/fadedefault, not on this base 8904cb49) put grid in tier O: Q1's "
                "grid residual escapes to the complete grid calibration with machine-matched wafers (W1-126 / W1-213, "
                "QS-RW-021), condition-triggered (W1-187)"
            ),
            verdict="corroborates that the high-frequency grid residual needs system metrology (the grid -> O mechanism of "
            "07d / 07e); silent on who runs it in the field",
            moves_row="no (no recurrence statement for a fab-run grid calibration)",
        ),
        dict(
            item="reticle-stage grid calibration (DB24 p.7)",
            evidence_id="(not ingested; context)",
            paper_says="better reticle-stage grid calibrations listed as a design improvement for a future tool",
            paper_does_not_say="anything on field practice",
            model_row="none",
            model_reading="",
            verdict="context only",
            moves_row="no",
        ),
        dict(
            item="exposed overlay parameters (DB24 p.3)",
            evidence_id="QS-DB24-004",
            paper_says="OVO4 makes as many as 57 overlay parameters accessible (OVO3: 38) for intra-field corrections",
            paper_does_not_say="that the fab runs the underlying lens / grid calibration",
            model_row="none (Q1's netting of the fab loop)",
            model_reading="",
            verdict="context: the size of the intra-field correction interface",
            moves_row="no",
        ),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(tiers).to_csv(OUT / "PAP2B_TIERS.csv", index=False)

    # throughput: the model's rows on scanner throughput, and the ratios the DB24 figures imply
    lo, c, hi, unit = _param("litho.tau_D_rel")
    lo, c, hi = float(lo), float(c), float(hi)
    western = {"NXT:1980Di/i (litho.tau_D_rel's note)": 275.0, "NXT:2100i (QS-DB24-002)": 295.0, "NXT:1980Fi (QS-DB24-003)": 330.0}
    domestic = {
        "NXT:1950i level (EVK32-Q3-D-051-c1 low; P2S-019-q1, P2A-016-q1)": 175.0,
        "NXT:1950i with extensions (EVK32-Q3-D-051-c1 high)": 200.0,
        "testimony (XLG-012-q1, C)": 80.0,
    }
    tp = []
    for dn, dv in domestic.items():
        for wn, wv in western.items():
            r = dv / wv
            base = dv / western["NXT:1980Di/i (litho.tau_D_rel's note)"]
            if "QS-DB24" not in wn:
                ww = "n/a (no DB24 figure in this pair)"
            elif lo <= r <= hi:
                ww = "no (inside the range)"
            else:
                ww = (
                    f"no: outside the range only because the numerator is the extended 1950i (200 wph), already outside "
                    f"against the 275 the row uses ({base:.3f}); DB24's larger denominator lowers it, and DB24's wph rows are "
                    f"off the row's basis"
                )
            tp.append(
                dict(
                    param="litho.tau_D_rel",
                    range=f"{lo}|{c}|{hi}",
                    unit=unit,
                    domestic=dn,
                    domestic_wph=dv,
                    western=wn,
                    western_wph=wv,
                    implied_ratio=round(r, 3),
                    outside_range=not (lo <= r <= hi),
                    would_widen=ww,
                )
            )
    wpd = 6000.0
    tp.append(
        dict(
            param="(none: no wafers-per-day or scanner utilisation row)",
            range="",
            unit="",
            domestic="",
            domestic_wph="",
            western="NXT:2100i '>6,000 wafers per day at HVM customers' (QS-DB24-001)",
            western_wph=295.0,
            implied_ratio=round(wpd / 24 / 295.0, 3),
            outside_range="",
            would_widen="n/a: 6,000 / 24 h = 250 wph, about 0.85 of nameplate; no model row on this basis",
        )
    )
    df = pd.DataFrame(tp)
    df["range_rule"] = (
        "DB24's wph rows are off the row's basis (unit wafers/hour vs ratio; pipeline.derivations.basis): they "
        "count for nothing toward a narrowing or a moved central, and one vendor B source could only widen; "
        "a widening needs a recorded ratio outside the range"
    )
    df.to_csv(OUT / "PAP2B_THROUGHPUT.csv", index=False)
    print(pd.DataFrame(tiers)[["item", "verdict", "moves_row"]].to_string())
    print(df[["domestic", "western", "implied_ratio", "would_widen"]].to_string())


# ---- scan: no long verbatim runs ----------------------------------------------------------------------------------------------------
def _tok(s: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Za-z0-9]+", s)]


# D-RS-PAP2B-04 3: hits reviewed and recorded (path -> reason); any other hit fails the scan
REVIEWED = {
    "sourcing/captures_2026-12-06/1d4797af8f1c802e.html": "the publisher's public landing page for Klinkhamer 2022 (abstract only; at base since 445f8339, FADEREACH); overlap is "
    "the page-1 abstract, no body text (Fable FB-P2B-17); reviewed, D-RS-PAP2B-04"
}


def _blobs():
    """(path, bytes) of every index entry (HEAD plus staged), read from git objects, not the sparse working tree
    (D-RS-PAP2B-04 3)."""
    ls = subprocess.run(["git", "ls-files", "-s", "-z"], cwd=ROOT, capture_output=True).stdout.split(b"\0")
    ents = []
    for e in ls:
        if not e:
            continue
        meta, path = e.split(b"\t", 1)
        mode, sha, _ = meta.split()
        if mode in (b"100644", b"100755"):
            ents.append((path.decode("utf-8", "replace"), sha.decode()))
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for path, sha in ents:
        proc.stdin.write(sha.encode() + b"\n")
        proc.stdin.flush()
        head = proc.stdout.readline().split()
        size = int(head[2])
        data = proc.stdout.read(size)
        proc.stdout.read(1)
        yield path, data
    proc.stdin.close()
    proc.wait()


def private_payload_shas(store_root: Path) -> dict[str, str]:
    """sha256 -> capture id of every capture in PRIVATE_CAPTURES.csv: from the tracked index.jsonl's sha, and capture.json's
    payload_sha256 where the store has it (D-RS-PAP2B-05 2(a))."""
    import json

    priv = {r["capture_id"] for r in csv.DictReader(open(PRIVATE, encoding="utf-8"))}
    out: dict[str, str] = {}
    for line in open(store_root / "index.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d.get("cid") in priv and d.get("sha"):
            out[d["sha"]] = d["cid"]
    for cid in priv:
        f = store_root / cid[2:4] / cid / "capture.json"
        if f.exists():
            out[json.loads(f.read_text())["payload_sha256"]] = cid
    return out


def _pdf_text(data: bytes) -> str:
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
        t.write(data)
        t.flush()
        return subprocess.run(["pdftotext", t.name, "-"], capture_output=True, text=True, errors="ignore").stdout


def cmd_scan(store_root: Path) -> None:
    """Check tracked files for word runs shared with the private captures' text."""
    import gzip
    from pipeline.evkit.capture import Store

    store = Store(store_root)
    grams: dict[str, set] = {}
    for f, cid in captures().items():
        pdf = str(store.root / store.load(cid).payload_path)
        txt = "\n".join(subprocess.run(["pdftotext", *o, pdf, "-"], capture_output=True, text=True).stdout for o in ([], ["-layout"], ["-raw"]))
        w = _tok(re.sub(r"-\n", "", txt))
        grams[f] = {tuple(w[i : i + MAX_RUN + 1]) for i in range(len(w) - MAX_RUN)}
    starts = {g[0] for gs in grams.values() for g in gs}
    shas = private_payload_shas(store_root)
    out, same_bytes = [], []
    n = dict(blobs=0, text=0, pdf=0, gz=0, binary_skipped=0, over_200mb_hashed_not_read=0)
    parquet: list[str] = []
    for path, b in _blobs():
        n["blobs"] += 1
        h = hashlib.sha256(b).hexdigest()
        if h in shas:
            same_bytes.append(dict(file=path, capture_id=shas[h]))
        if len(b) > 200 * 2**20:
            n["over_200mb_hashed_not_read"] += 1
            continue
        if path.endswith(".parquet"):
            parquet.append(path)
            continue
        kind = "text"
        if path.endswith(".gz"):
            try:
                b = gzip.decompress(b)
                n["gz"] += 1
                kind = "gz"
            except OSError:
                n["binary_skipped"] += 1
                continue
        if b[:5] == b"%PDF-":
            text = _pdf_text(b)
            n["pdf"] += 1
        elif b"\0" in b[:8000]:
            n["binary_skipped"] += 1
            continue
        else:
            text = b.decode("utf-8", "ignore")
            n["text"] += kind == "text"
        w = _tok(text)
        for paper, g in grams.items():
            hits = sum(1 for i in range(len(w) - MAX_RUN) if w[i] in starts and tuple(w[i : i + MAX_RUN + 1]) in g)
            if hits:
                out.append(dict(file=path, paper=paper, runs_over_25_words=hits, reviewed=REVIEWED.get(path, "")))
    df = pd.DataFrame(out, columns=["file", "paper", "runs_over_25_words", "reviewed"])
    df.to_csv(OUT / "PAP2B_SCAN.csv", index=False)
    bad = df[df.reviewed == ""]
    summ = [dict(item=k, value=v) for k, v in n.items()]
    summ += [
        dict(item="private payload sha256 compared", value=len(shas)),
        dict(item="tracked blobs byte-identical to a private payload", value=len(same_bytes)),
        dict(item="private PDFs (26-token windows)", value=len(grams)),
        dict(item="files with a run over 25 words", value=len(df)),
        dict(item="of which reviewed", value=len(df) - len(bad)),
        dict(item="parquet blobs skipped (not read)", value=len(parquet)),
    ]
    summ += [dict(item="parquet skipped", value=p) for p in parquet]
    summ += [dict(item="BYTE-IDENTICAL TO PRIVATE PAYLOAD", value=f"{x['file']} = {x['capture_id']}") for x in same_bytes]
    pd.DataFrame(summ).to_csv(OUT / "PAP2B_SCAN_SUMMARY.csv", index=False)
    print(
        f"verbatim / privacy scan (git objects, index = HEAD + staged): {n}; parquet skipped {len(parquet)}; private payload "
        f"shas {len(shas)}, byte-identical blobs {len(same_bytes)}; runs over {MAX_RUN} words in {len(df)} files "
        f"({len(df) - len(bad)} reviewed)"
    )
    if len(bad) or same_bytes:
        print(bad.to_string(), same_bytes)
        raise SystemExit(1)


def main() -> None:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["import", "claims", "private", "socha", "report", "scan", "fix01b", "kk_import", "kk_claims"])
    ap.add_argument("--log", default="PAP2B_PRIVATE.csv")
    ap.add_argument("--store", default=str(STORE))
    ap.add_argument("--prefix", default="")
    a = ap.parse_args()
    {
        "import": lambda: cmd_import(Path(a.store)),
        "claims": lambda: cmd_claims(Path(a.store)),
        "private": lambda: cmd_private(a.prefix, a.log),
        "fix01b": lambda: cmd_fix01b(Path(a.store)),
        "kk_import": lambda: cmd_import(Path(a.store), KK_FILES, "PAP2B_CAPTURES_03.csv", D3),
        "kk_claims": lambda: cmd_kk_claims(Path(a.store)),
        "socha": cmd_socha,
        "report": cmd_report,
        "scan": lambda: cmd_scan(Path(a.store)),
    }[a.cmd]()


if __name__ == "__main__":
    main()
