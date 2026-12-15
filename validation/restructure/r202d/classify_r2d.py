"""D-RS-R2D-01: the mechanical first pass of R2-02d's per-row classification, from each row's STORED quote.
Run from the worktree root: python validation/restructure/r202d/classify_r2d.py  -> ~/match_data/scratch_r202d/r2d_pass1.csv
Scope: every news-scoped evidence row (elicitation.is_news on source_type) cited by any derivation in derivations.csv, plus the
real rows tests/test_elicitation_rule.py names. Reading: the quote (quote_en when given, else quote). records: the quote itself
attributes the number to cited records or data (RECORDS cue) and has no cue of what people said; said: a SAID cue and no records
cue; unknown: neither, or both. The cue matched is the reason; the matched words are the quote basis. Every records call is then
read by hand, and the rows whose quote names a source in words the cues miss: R2D_OVERRIDES below, each with its reason.
The reading: records = figures or data from a cited record (filing, prospectus, customs / official statistics, bills of
lading, a dataset) or a named research / analyst firm's report, data, tracker or model (a document, not a person's words); said =
a person or people (named or anonymous, an executive, sources, a company's or official's statement); a quantity an outlet or an
unnamed report "said" or "reported", with nothing on what it rests on, is unknown.
Writes the scratch pass and, with --write, evidence/tables/quantity_basis.csv and validation/restructure/r202d/R2D_ROWS.csv."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from pipeline.derivations import elicitation as E
from pipeline.evkit.value_check import superseded_ids
from pipeline.paths import data_dir

R2D_OVERRIDES = {
    # records: the quote cites data, a record or a named research firm's report / tracker in words the cue list misses
    "RENF-031": ("records", "The data also showed"),
    "RT6c-032": ("records", "According to Xi'an Customs' March 2026 statistical bulletin"),
    "RAIU-K03": ("records", "According to Korea Customs' TRASS export data"),
    "W2R10-009": ("records", "according to 36 bills of lading recorded by trade platforms"),
    # said: a person or people, in words the cue list misses
    "Q3-I-081": ("said", "The reporter learned"),
    "Q7-A-075": ("said", "According to Fellis"),
    "RMK-023": ("said", "According to the manufacturer"),
    "RDR-031": ("said", "according to The Information's sources"),
    "RDR-023": ("said", "the sources"),
    "RT8-041": ("said", "According to Hou"),
    "P1a-004": ("said", "\u201cbasically sidelined\u201d"),
    "P1a-022": ("said", "Datacom is probably running a little bit ahead of telecom"),
    # unknown: the cue's subject is an outlet or an unnamed report, not a person; what it rests on is not in the quote
    "RT6b-009": ("unknown", "the report says"),
    "PW-PV-047": ("unknown", "said the report"),
    "RDR-027": ("unknown", "The newspaper said"),
    "RDR-029": ("unknown", "the Information report said"),
    "RDR-038": ("unknown", "the Information said"),
    "R2-018": ("unknown", "In its February letter to lenders, BDC said"),
    # D-RS-R2D-01b: re-reads after review findings R2D-U03 / R2D-F02, and the rows newly news-scoped by the widened NEWS_TYPE
    "PW-PV-035": ("unknown", "according to figures from the report"),
    "N1-032": ("unknown", "the report said"),
    "PX3-NF-011": ("said", "Miti clarified"),
    "Q6-V-003": ("said", "we'll be remedying that situation"),
    "PW-YTT-028": ("said", '"So far, we have not seen any direct impact on our supply chains.'),
    "PW-NEWB-006": ("records", "The January operating permit lists 62 emergency generators"),
}
# The ruling on R2D-U01 (D-RS-R2D-01c): a named analyst firm's quantity is records only when it is tracked or counted data the firm
# compiled AND its method or counts are stated or citable; forecasts, projections, unexplained estimates and bare assertions are
# testimony ('said') in the class "analyst" (interested_party y where the firm sells to, or is paid by, a party with a stake).
# Per quantity: (evidence id) -> (the quote's words, speaker key, interested_party).
ANALYST_SAID = {
    "RVOL-003": ("predicts in a newly released report", "firm:mizuho", "n"),
    "CM1-011": ("SemiAnalysis predicts", "firm:semianalysis", "n"),
    "RWSR-105": ("BNEF said", "firm:bnef", "n"),
    "PW-BAT-041": ("BNEF said", "firm:bnef", "n"),
    "RWSR-102": ("according to Enverus", "firm:enverus", "n"),
    "PW-YTT-057": ("according to Enverus", "firm:enverus", "n"),
    "RT6b-001": ("According to TrendForce", "firm:trendforce", "n"),
    "RT6b-004": ("according to TrendForce", "firm:trendforce", "n"),
    "RT6b-005": ("according to TrendForce", "firm:trendforce", "n"),
    "PW-TRF-020": ("The energy research firm estimates", "firm:wood-mackenzie", "n"),
    "Q7-A-090": ("SemiAnalysis also said, in its June 2026 analysis", "firm:semianalysis", "n"),
    # the other analyst-firm rows re-checked against "method or counts stated or citable": estimates with no method stated
    "c2-006": ("Bernstein's report sets out", "firm:bernstein", "n"),
    "D1E-SA-001": ("SemiAnalysis says its Accelerator Model has tracked", "firm:semianalysis", "n"),
    # analyst-firm forecasts found in the re-read and among the newly scoped rows
    "RAIU-E04": ("Our industry discussions suggest", "firm:ubs", "n"),
    "RNDM-014": ("according to an ICRA report", "firm:icra", "n"),
    # D-RS-R2D-01e: one Reuters (via AJOT) article "citing Wood Mackenzie" (PW-NEWA-018's source title): the firm's key
    "PW-NEWA-014": ("according to Boucher", "firm:wood-mackenzie", "n"),
    "PW-NEWA-018": ("the consultancy firm said", "firm:wood-mackenzie", "n"),
    # D-RS-R2D-01f: the ruling on R-U02: said / analyst until the Cleanview tracker page is captured
    "PW-GATE-034": ("according to Cleanview's project tracker", "firm:cleanview", "n"),
    # D-RS-R2D-01h: an issuer-commissioned industry report about the issuer itself: interested
    "P2b-B01": ("citing data from consulting firm Frost & Sullivan", "firm:frost-sullivan", "y"),
}
# D-RS-R2D-01f (the ruling on R-U01): one firm is one source key on records rows too; the firm or organisation that compiled
# the data, for records rows from a named one (customs, filings, permits, government data and trade platforms keep none)
RECORDS_FIRM = {"RWSR-101": "firm:wood-mackenzie", "RWSR-106": "firm:bnef", "PW-YTT-032": "firm:argus", "PW-YTT-034": "firm:argus", "PW-PV-032": "firm:cpia"}
# reasons extended by a ruling, and the D-number of each change
REASON_NOTE = {
    "P2b-B01": (
        "; interested y: Frost & Sullivan's figure in Victory Giant's prospectus is the issuer's own market share, from an "
        "issuer-commissioned industry report, no method stated (main's ruling, D-RS-R2D-01h)"
    ),
    "PW-GATE-034": (
        "; candidate to re-tag as records once the Cleanview tracker page itself is captured and shows the share's "
        "basis (counts or method) (main's ruling, D-RS-R2D-01f)"
    ),
    "RNDM-014": (
        "; interested n: the quantity is the auto sector's magnet inventories, and the stored quote shows no issuer ICRA "
        "rates as its subject (interested only for a quantity about a party paying the firm, D-RS-R2D-01f)"
    ),
    "RAIU-E04": (
        "; interested n: the quantity is the combined capacity of China's advanced fabs, and the stored quote shows no "
        "firm UBS underwrites or advises as its subject (interested only for a quantity about a party paying the firm, "
        "D-RS-R2D-01f)"
    ),
}
ROW_DECISION = {
    "P2b-B01": "D-RS-R2D-01h",
    "PW-NEWA-014": "D-RS-R2D-01e",
    "PW-NEWA-018": "D-RS-R2D-01e",
    "PW-GATE-034": "D-RS-R2D-01f",
    "RNDM-014": "D-RS-R2D-01f",
    "RAIU-E04": "D-RS-R2D-01f",
    **{k: "D-RS-R2D-01f" for k in RECORDS_FIRM if k != "P2b-B01"},
}
ANALYST_RECORDS = {  # tracked / counted data with the counts or tracker stated (kept as records under D-RS-R2D-01c)
    "RWSR-101": "being tracked by Wood Mackenzie",
    "RWSR-106": "BloombergNEF has tracked",
}
TEST_ROWS = {"FT196-001", "FT196-002", "Q3-I-046", "B3-L-005", "FQ1130-001"}
SAID = re.compile(
    r"\b(said|says|say|saying|told|tells|telling|according to (?:people|sources?|an? (?:person|official|executive|"
    r"engineer|analyst|insider|employee|manager|spokesperson|source)|insiders|industry (?:sources|insiders|officials)|"
    r"officials|executives|analysts|engineers|employees|him|her|them)|people (?:familiar|with knowledge|briefed)|"
    r"sources? (?:said|say|familiar|close)|interview|estimated? by|in an? (?:interview|statement)|declined to|"
    r"claimed|claims|stated|remarks?|commented|believes?|expects?|expected by|reckons?|quoted)\b",
    re.I,
)
RECORDS = re.compile(
    r"\b(customs data|trade data|customs (?:statistics|figures)|official (?:data|statistics|figures)|statistics|"
    r"data (?:from|showed|show|shows)|(?:according to|figures from|cited) (?:the )?(?:data|statistics|figures|filings?|"
    r"report|annual report|financial (?:report|statements?)|prospectus|survey|census|registry|register|tender|"
    r"disclosures?|results)|filings?|filed (?:with|to)|annual report|half-year report|quarterly report|prospectus|"
    r"financial (?:report|statements?)|disclosed in|exchange filing|tender (?:notice|document|results)|registry|"
    r"(?:trendforce|counterpoint|idc|omdia|gartner|yole|semi|knometa|techinsights|bloombergnef|bnef|woodmac|"
    r"wood mackenzie|argus|fastmarkets|smm|benchmark|ic insights|canalys|sia|wsts)(?:'s)? (?:data|report|"
    r"research|figures|estimates?|statistics|survey|analysis)|(?:data|report|survey|figures|statistics) (?:by|from) "
    r"[A-Z])",
    re.I,
)


# D-RS-R2D-01e (R-F02): word-order variants too ("(original English)", "English version", "as above", "same as quote")
PLACEHOLDER = re.compile(
    r"^\W*(same\b.*|\(?english( original| translation)?\b.*\)?|(?:\(?\s*(?:english|original|translation|translated|version)\b[\s,;()]*)+\)?|"
    r"as above|see (?:the )?quote|see [\w.-]+)\W*$",
    re.I,
)


def stored_quote(r) -> str:
    """The stored quote to read (D-RS-R2D-01b, R2D-F02): quote_en unless empty or a placeholder ("same", "(English original)",
    "see X", ...), then quote."""
    en = (r.quote_en or "").strip()
    return (r.quote or "").strip() if not en or PLACEHOLDER.match(en) else en


def classify() -> pd.DataFrame:
    """First-pass basis of every cited news-scoped evidence row, with overrides applied."""
    ev = pd.read_csv("evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
    der = pd.read_csv("evidence/tables/derivations.csv", dtype=str, keep_default_na=False)
    cited: dict[str, list[str]] = {}
    for r in der.itertuples():
        for i in r.evidence_ids.replace(",", ";").split(";"):
            if i.strip():
                cited.setdefault(i.strip(), []).append(r.param_id)
    sup = superseded_ids(ev)
    reg = E.read_testimony()
    out = []
    for r in ev.itertuples():
        if not E.is_news(r.source_type) or not (r.evidence_id in cited or r.evidence_id in TEST_ROWS):
            continue
        q = stored_quote(r)
        s, rec = SAID.search(q), RECORDS.search(q)
        how, cls, inter, spk, dec = "cue", "", "", "", "D-RS-R2D-01"
        if r.evidence_id in ANALYST_SAID:
            words, spk, inter = ANALYST_SAID[r.evidence_id]
            if words not in q:
                raise ValueError(f"{r.evidence_id}: the words are not in the stored quote: {words!r}")
            basis, cls, how, dec = "said", "analyst", "main's ruling", "D-RS-R2D-01c"
            reason = (
                f"main's ruling on R2D-U01: an analyst firm's forecast / estimate / assertion with no method or counts stated "
                f"('{words}') is testimony in the class analyst"
            )
        elif r.evidence_id in ANALYST_RECORDS:
            words = ANALYST_RECORDS[r.evidence_id]
            if words not in q:
                raise ValueError(f"{r.evidence_id}: the words are not in the stored quote: {words!r}")
            basis, how, dec = "records", "main's ruling", "D-RS-R2D-01c"
            reason = f"main's ruling on R2D-U01: tracked / counted data the firm compiled, the tracker or counts stated ('{words}')"
        elif r.evidence_id in R2D_OVERRIDES:
            basis, words = R2D_OVERRIDES[r.evidence_id]
            if words not in q:
                raise ValueError(f"{r.evidence_id}: the override's words are not in the stored quote: {words!r}")
            how = "lane read"
            reason = {
                "records": f"lane read: the quote cites records / data or a named research firm's report ('{words}')",
                "said": f"lane read: the quote attributes the quantity to a person or people ('{words}')",
                "unknown": (f"lane read: '{words}' names an outlet or an unnamed report, not what the quantity rests on: testimony by the unknown rule"),
            }[basis]
            if basis == "unknown":
                words = ""
        elif rec and not s:
            basis, reason, words = "records", f"records cue '{rec.group(0)}' in the stored quote; no cue of what people said", rec.group(0)
        elif s and not rec:
            basis, reason, words = "said", f"said cue '{s.group(0)}' in the stored quote; no cited records or data", s.group(0)
        elif s and rec:
            basis, reason, words = (
                "unknown",
                (f"both a said cue '{s.group(0)}' and a records cue '{rec.group(0)}': not separable from the stored quote; testimony by the unknown rule"),
                "",
            )
        elif not q:
            basis, reason, words = "unknown", "no quote stored: testimony by the unknown rule", ""
        else:
            basis, reason, words = (
                "unknown",
                ("the stored quote attributes the quantity to no one and to no cited record or data: testimony by the unknown rule"),
                "",
            )
        if basis == "records" and r.evidence_id in RECORDS_FIRM:
            spk = RECORDS_FIRM[r.evidence_id]
        reason += REASON_NOTE.get(r.evidence_id, "")
        dec = ROW_DECISION.get(r.evidence_id, dec)
        out.append(
            dict(
                evidence_id=r.evidence_id,
                source_id=r.source_id,
                source_type=r.source_type,
                source_title=r.source_title,
                grade=r.grade,
                in_force="n" if r.evidence_id in sup else "y",
                register=("testimony" if reg[r.source_id]["testimony"] else "document") if r.source_id in reg else "",
                cited_by=";".join(sorted(set(cited.get(r.evidence_id, [])))),
                test_row="y" if r.evidence_id in TEST_ROWS else "",
                basis=basis,
                incentive_class=cls,
                interested_party=inter,
                speaker_key=spk,
                decision=dec,
                how=how,
                reason=reason,
                quote_basis=words,
                quote=q,
            )
        )
    return pd.DataFrame(out)


def treatments(df: pd.DataFrame, basis: dict | None) -> list[str]:
    """Each row's (b) treatment by this tree's b_source, with the given basis map (None: the table on disk)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("count_r2d", Path(__file__).with_name("count_r2d.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    reg = E.read_testimony()
    return [
        m.treatment(E.b_source(r.evidence_id, "C", 0, 0, 0, r.source_id or r.evidence_id, r.source_type, r.source_title, [], reg, basis))
        for r in df.itertuples()
    ]


def main() -> None:
    """Write the scratch pass and, with --write, the quantity-basis table and R2D_ROWS.csv."""
    import sys

    df = classify()
    p = data_dir() / "scratch_r202d/r2d_pass1.csv"
    df.to_csv(p, index=False)
    print(p, len(df), df.basis.value_counts().to_dict(), df.how.value_counts().to_dict())
    if "--write" not in sys.argv:
        return
    # append-only (D-RS-R2D-01b): existing rows are kept byte for byte; a new evidence id gets a new row, a changed call a row that
    # supersedes the in-force one; its decision is the D-number the change comes from (01b fixes, 01c the ruling)
    old = pd.read_csv(E.QUANTITY_BASIS_TABLE, dtype=str, keep_default_na=False)
    force = E.read_quantity_basis()
    fields = ["basis", "incentive_class", "interested_party", "speaker_key", "reason", "quote_basis"]
    n, add = len(old), []
    for r in df.itertuples():
        cur = force.get(r.evidence_id)
        if cur is not None and all(cur[f] == getattr(r, f) for f in fields):
            continue
        dec = r.decision if r.decision != "D-RS-R2D-01" else "D-RS-R2D-01b"
        n += 1
        add.append(
            dict(
                basis_id=f"QB-{n:04d}",
                evidence_id=r.evidence_id,
                **{f: getattr(r, f) for f in fields},
                decision=dec,
                supersedes=cur["basis_id"] if cur is not None else "",
            )
        )
    if add:
        with open(E.QUANTITY_BASIS_TABLE, "a", newline="") as fh:
            pd.DataFrame(add)[E.QUANTITY_BASIS_COLUMNS].to_csv(fh, header=False, index=False, lineterminator="\n")
    print(f"appended {len(add)} rows ({sum(1 for a in add if a['supersedes'])} superseding)")
    force = E.read_quantity_basis()
    qb = pd.DataFrame(dict(basis_id=[force[i]["basis_id"] for i in df.evidence_id]))
    m = E.read_quantity_basis()
    before = pd.read_csv(data_dir() / "scratch_r202d/R2D_TREATMENT_before.csv", dtype=str).set_index("evidence_id")
    prev = pd.read_csv(data_dir() / "scratch_r202d/R2D_TREATMENT_after.csv", dtype=str).set_index("evidence_id")
    rows = df.assign(
        basis_id=qb.basis_id.values,
        treatment_before=[before.treatment.get(i, "") for i in df.evidence_id],
        treatment_after_01a=[prev.treatment.get(i, "") for i in df.evidence_id],
        treatment_after=treatments(df, m),
    )
    cols = [
        "evidence_id",
        "basis_id",
        "basis",
        "incentive_class",
        "interested_party",
        "speaker_key",
        "decision",
        "how",
        "reason",
        "quote_basis",
        "treatment_before",
        "treatment_after_01a",
        "treatment_after",
        "grade",
        "in_force",
        "source_id",
        "source_type",
        "source_title",
        "register",
        "test_row",
        "cited_by",
        "quote",
    ]
    rows[cols].to_csv("validation/restructure/r202d/R2D_ROWS.csv", index=False, lineterminator="\n")
    print(pd.crosstab(rows.treatment_before, rows.treatment_after))
    print(pd.crosstab(rows.treatment_after_01a, rows.treatment_after))


if __name__ == "__main__":
    main()
