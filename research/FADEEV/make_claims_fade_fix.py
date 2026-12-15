"""Lane FADEEV, D-RS-FADE-05: the fixes from Fable's check (validation/restructure/fadeev/CHECK_FADEEV_FABLE.csv) and main's F-2
ruling, as superseding evidence rows (evidence rows are append-only). Run from the repository root.

  python research/FADEEV/make_claims_fade_fix.py          writes research/FADEEV/claims_fade_fix.csv (id = old id + "-f1",
                                                           supersedes = old id), from claims_fade.csv's rows and FQ1130-003's
                                                           stored legacy_fields
  python -m pipeline.evidence.ingest research/FADEEV/claims_fade_fix.csv --collection FADEEV --extractor ... --no-fetch
  python research/FADEEV/make_claims_fade_fix.py --post   after the ingest: sets source_ids_extra on the named new rows only (the
                                                           ingest cannot; precedent research/PT/carry_regrade_fields.py: only those
                                                           rows' lines change), appends the legacy_row_map rows and the two
                                                           sources' corrections (evidence/tables/source_corrections.csv)

  D-RS-FADE-05a (Fable re-check R-1): --pointer writes research/FADEEV/claims_fade_fix2.csv, the one pointer row FADE-203-06-f1
  (supersedes FADE-203-06, folded into FQ1130-003-f1); after its ingest, --post-pointer sets its source_ids_extra and map row.

No value, range or grade of a value row changes; no derivation cites a FADE or FQ1130 id."""
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_CLAIMS = ROOT / "research/FADEEV/claims_fade.csv"
OUT = ROOT / "research/FADEEV/claims_fade_fix.csv"
EV, SRCS = ROOT / "evidence/tables/evidence.csv", ROOT / "evidence/tables/sources.csv"
MAP, CORR = ROOT / "evidence/tables/legacy_row_map.csv", ROOT / "evidence/tables/source_corrections.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id", "corpus_sha256"]
FIX = " Lane FADEEV, D-RS-FADE-05 (Fable check {f}):"
SVC_SCOPE = (" Scope (note 205): 'uncontrolled' = the BaseLiner-type feedback loop OFF with ASML service, PMs and calibrations "
             "continuing; drift between routine calibrations with service intact, NOT drift without OEM service.")
CEO = "S-64f61e70f9"          # ceointerviews.ai transcript of the Semafor session: same source as S-f2a1b8fd59
LITHOS = "T-b6af7911ac"       # the Lithos interview (XLG-*): same person as LithoWar
EXTRA = {"FQ1130-003-f1": CEO, "FADE-203-07-f1": CEO, "FADE-203-08-f1": LITHOS, "FADE-203-09-f1": LITHOS, "FADE-203-10-f1": LITHOS}
FEARING = "S-821210a314"


def build() -> None:
    old = {r["claim_id"]: r for r in csv.DictReader(open(SRC_CLAIMS, encoding="utf-8"))}
    ev = {r["evidence_id"]: r for r in csv.DictReader(open(EV, encoding="utf-8")) if r["evidence_id"] in ("FQ1130-003", "FQ1130-001")}
    rows = []

    def fix(oid: str, why: str, **k) -> None:
        r = {c: old[oid].get(c, "") for c in COLS}
        r.update(claim_id=oid + "-f1", supersedes=oid)
        r.update(k)
        r["notes"] = r["notes"] + why
        rows.append(r)

    # F-2 (main's ruling): FADE-203-06 folds into FQ1130-003 at D
    fq = json.loads(ev["FQ1130-003"]["legacy_fields"])
    r = {c: str(fq.get(c, "")) for c in COLS}
    r.update(claim_id="FQ1130-003-f1", supersedes="FQ1130-003", grade="D", provenance="official", capture_id="", corpus_sha256="",
             page_or_figure="00:11:55-00:12:05 (also the ceointerviews.ai transcript of the session, "
                            "https://ceointerviews.ai/interview/3397537/, source S-64f61e70f9, capture pending: HTTP 403)",
             depends_on="W2-061; W2-175; FADE-203-06",
             notes="Lane FADEEV, D-RS-FADE-05 (main's F-2 ruling, 6 Dec 2026): attribution solid (named, on record); claim "
                   "unevidenced: no data shown. Grade D, widen-only. Folds and supersedes FADE-203-06 (the same sentence from the same "
                   "session, ingested at B under the ceointerviews.ai key S-64f61e70f9): cite this row, not FADE-203-06. Same session "
                   "as FQ1130-001, -002, -004. Every other field as FQ1130-003. " + str(fq.get("notes", "")))
    rows.append(r)
    t = ev["FQ1130-001"]
    rows.append({**{c: "" for c in COLS}, **dict(
        claim_id="FADE-203-07-f1", supersedes="FADE-203-07",
        quantity="ASML CEO: the only consequence of stopping service is losing control of the equipment (interested party's claim, "
                 "no data shown)",
        item="unserviced fab: uptime (interested party)", uncertainty_type="qualitative", as_of="2026-11", source_title=t["source_title"],
        url=t["url"], date="2026-11-16",
        page_or_figure="00:12:21-00:12:24 (project Whisper transcript, cue 158; also the ceointerviews.ai transcript, "
                       "https://ceointerviews.ai/interview/3397537/, source S-64f61e70f9, capture pending: HTTP 403)",
        quote="The only thing that happened is you lose control of your equipment.", source_type="other", provenance="official",
        grade="D", verifier_status="unverified",
        notes="Lane FADEEV, D-RS-FADE-05 (main's F-2 ruling applied to the other Fouquet row). Not a duplicate of FQ1130-001..004: the "
              "next sentence of the same answer (FQ1130-003 is the one before it). Re-keyed to the Semafor video (S-f2a1b8fd59, as "
              "FQ1130); quote as in the project's transcript (evidence/provenance/transcripts/2026-11-16_semafor_helberg_fouquet__"
              "vfwHCXtHxc.whisper.srt, cue 158), where Quinn's ceointerviews.ai reading has 'The only thing that happens is you lose "
              "control of your equipment.' D: the same kind of claim as FQ1130-003, an interested party's characterisation of what "
              "service loss does, with no data or mechanism shown; the named, on-record attribution does not lift the claim's weight "
              "(main's ruling). Widen-only. Speaker: ASML CEO Christophe Fouquet, arguing against the MATCH Act's servicing "
              "provision. Context only for litho.service_loss, service.scanner.cover and the section 4 question: not on the row's "
              "basis; cannot narrow a range or move a central under CONVENTIONS section 2(a).")})
    # F-1: LithoWar keyed to Lithos in the data (source_ids_extra set in --post)
    for oid in ("FADE-203-08", "FADE-203-09", "FADE-203-10"):
        fix(oid, FIX.format(f="F-1") + f" source_ids_extra = {LITHOS} (the Lithos interview, XLG-*), so the shared key is in the data.")
    # labels: provenance official on interested-party and vendor rows
    for oid in ("FADE-203-21", "FADE-203-22"):
        fix(oid, FIX.format(f="P-5a") + " provenance official (the company's own statement, an interested party), not independent.",
            provenance="official")
    # F-3: Cymer locators, plus the vendor provenance
    cy = FIX.format(f="P-5a") + " provenance official (the vendor's own paper), not independent."
    fix("FADE-204-10", FIX.format(f="F-3") + " page 76401Q-3 (was p. 2)." + cy, provenance="official", page_or_figure="p. 76401Q-3")
    fix("FADE-204-11", cy, provenance="official")
    fix("FADE-204-12", FIX.format(f="F-3") + " page 76401Q-5, the Figure 6 caption (was p. 4)." + cy, provenance="official",
        page_or_figure="p. 76401Q-5, Figure 6 caption")
    for i in range(1, 9):
        fix(f"FADE-208-0{i}", FIX.format(f="P-5a") + " provenance official (the vendor's own paper, Gigaphoton), not independent.",
            provenance="official")
    # scope sentence dropped where both arms run a loop
    scope = {"FADE-205-09": "both tools under the normal APC controller (loop on), service intact; not a loop-off figure",
             "FADE-207-03": "both arms run a loop (standard BaseLiner 1.0 vs BMMO), service intact; a matching spread, not a loop-off "
                            "figure",
             "FADE-207-04": "the Baseliner loop running and its KPIs passed, service intact; not a loop-off figure",
             "FADE-207-05": "the routine control regime with service intact (loops running; drift to a limit, then base calibration); "
                            "not a loop-off figure"}
    for oid, s in scope.items():
        assert SVC_SCOPE in old[oid]["notes"], oid
        r0 = old[oid]["notes"].replace(SVC_SCOPE, f" Scope: {s}.")
        fix(oid, FIX.format(f="P-5c") + " the note-205 loop-off scope sentence dropped (both arms run a loop).", notes=r0)
    # Fearing: a single-author MIT thesis
    for oid in ("FADE-209-01", "FADE-209-02", "FADE-209-03"):
        fix(oid, FIX.format(f="P-5b") + " source_type thesis (single-author MIT thesis), author not 'et al.'.", source_type="thesis",
            source_title=old[oid]["source_title"].replace("Rebecca Cassler Fearing et al.,", "Rebecca Cassler Fearing,"))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT.relative_to(ROOT)}")


OUT2 = ROOT / "research/FADEEV/claims_fade_fix2.csv"
EXTRA2 = {"FADE-203-06-f1": CEO}


def pointer() -> None:
    fq = {r["claim_id"]: r for r in csv.DictReader(open(OUT, encoding="utf-8"))}["FQ1130-003-f1"]
    r = {c: "" for c in COLS}
    r.update(claim_id="FADE-203-06-f1", supersedes="FADE-203-06", quantity=fq["quantity"], item=fq["item"],
             uncertainty_type=fq["uncertainty_type"], as_of=fq["as_of"], source_title=fq["source_title"], url=fq["url"], date=fq["date"],
             page_or_figure="00:11:55-00:12:05", quote=fq["quote"], source_type=fq["source_type"], provenance="official", grade="D",
             verifier_status="unverified",
             notes="Lane FADEEV, D-RS-FADE-05a (Fable re-check R-1): folded into FQ1130-003-f1 per main's F-2 ruling: cite that row. "
                   "A pointer row only, so that FADE-203-06 (the same sentence, ingested at B under the ceointerviews.ai key "
                   "S-64f61e70f9) is out of force for every reader of `supersedes`. Grade D, widen-only, as FQ1130-003-f1.")
    assert r["quote"] == "We have many data that show if you stop service, the fab keeps going."
    with open(OUT2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerow(r)
    print(f"1 row -> {OUT2.relative_to(ROOT)}")


def post(out: Path = OUT, extra_map: dict = EXTRA, corrections: bool = True) -> None:
    text = EV.read_bytes().decode("utf-8")          # bytes as written: the ingest ends its rows with \r\n
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    cols = list(rows[0])
    ids = [r["evidence_id"] for r in rows]
    nxt = {a: (ids[i + 1] if i + 1 < len(ids) else None) for i, a in enumerate(ids)}
    by = {r["evidence_id"]: r for r in rows}
    for eid, extra in extra_map.items():
        r = by[eid]
        assert r["collection"] == "FADEEV" and r["legacy_file"] == str(out.relative_to(ROOT)), eid
        if r["source_ids_extra"] == extra:
            continue
        assert r["source_ids_extra"] == "", eid
        start = text.index(f'\n"{eid}",') + 1
        end = text.index(f'\n"{nxt[eid]}",', start) + 1 if nxt[eid] else len(text)
        before = text[start:end]
        r["source_ids_extra"] = extra
        buf = io.StringIO()
        csv.DictWriter(buf, fieldnames=cols, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\r\n" if before.endswith("\r\n") else "\n").writerow(
            {**r, "legacy_row": int(r["legacy_row"])})
        assert text.count(before) == 1
        text = text.replace(before, buf.getvalue())
    EV.write_bytes(text.encode("utf-8"))
    # legacy_row_map: one row per claims row
    have = {(r["legacy_file"], r["legacy_row"]) for r in csv.DictReader(open(MAP, encoding="utf-8"))}
    new = [(str(out.relative_to(ROOT)), str(i), r["claim_id"], "ingested after the migration (lane build script); stored verbatim")
           for i, r in enumerate(csv.DictReader(open(out, encoding="utf-8")), start=2)]
    with open(MAP, "a", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(x for x in new if (x[0], x[1]) not in have)
    if not corrections:
        print(f"source_ids_extra set on {len(extra_map)} rows; legacy_row_map rows {len(new)}")
        return
    # source corrections (append-only): the ceointerviews transcript marked as the same source; Fearing typed as a thesis
    S = {r["source_id"]: r for r in csv.DictReader(open(SRCS, encoding="utf-8"))}
    done = {(r["source_id"], r["field"]) for r in csv.DictReader(open(CORR, encoding="utf-8"))}
    by_ = "lane FADEEV (D-RS-FADE-05)"
    corr = [
        (CEO, "provenance_type", S[CEO]["provenance_type"], "official",
         "S-f2a1b8fd59 (the Semafor video of the same session) is official; FQ1130-001..004",
         "a third-party transcript of the ASML CEO's own on-record remarks: the same source as S-f2a1b8fd59, typed as FQ1130 is "
         "(Fable check F-2)"),
        (CEO, "title", S[CEO]["title"], S[CEO]["title"] + "; a third-party transcript of the same session as S-f2a1b8fd59, not an "
         "independent source",
         "evidence/provenance/transcripts/2026-11-16_semafor_helberg_fouquet__vfwHCXtHxc.whisper.txt: the same sentences "
         "(FQ1130-003, FADE-203-07-f1)", "marks the ceointerviews.ai transcript as the same source as the Semafor video (Fable check F-2; "
         "D-RS-FADE-05); it stays cited by the superseded FADE-203-06 / -07"),
        (FEARING, "source_type", S[FEARING]["source_type"], "thesis",
         "raw/manifests/papers.csv (the FADEEV Fearing row, private copy): MIT thesis, DSpace hdl 1721.1/37138",
         "a single-author MIT thesis, not a journal article (Fable check P-5b)"),
        (FEARING, "title", S[FEARING]["title"], S[FEARING]["title"].replace("Rebecca Cassler Fearing et al.,", "Rebecca Cassler Fearing,"),
         "the thesis title page (private copy): one author", "single author, not 'et al.' (Fable check P-5b)")]
    with open(CORR, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        for sid, field, before, after, evid, reason in corr:
            if (sid, field) not in done:
                assert before != after, (sid, field)
                w.writerow([sid, field, before, after, evid, "2026-12-06", by_, reason])
    print(f"source_ids_extra set on {len(EXTRA)} rows; legacy_row_map rows {len(new)}; source corrections {len(corr)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--post"]:
        post()
    elif a == ["--pointer"]:
        pointer()
    elif a == ["--post-pointer"]:
        post(OUT2, EXTRA2, corrections=False)
    else:
        build()
