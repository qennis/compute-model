"""D-RS-TX-01b / D-RS-TX-01d (TX-F01, TX-R2-01/03): nothing the data release exports may carry the internal interview's content
or name it. Evidence rows: the rows public_rows keeps (internal sources and evidence/tables/internal_content_rows.csv applied) must
hold no hit of pipeline.evidence.visibility.Detector in any text field. Other tables: build_db's export redacts cells with a hit.
The planted leaks are built at run time from the internal rows (and the transcript when present), so this file holds no
interview text."""

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from pipeline.evidence.build_db import export_parquet
from pipeline.evidence.visibility import (
    NON_RELEASE,
    REDACTED,
    Detector,
    TranscriptMissing,
    _toks,
    content_problems,
    internal_cells,
    internal_content_ids,
    internal_ids,
    problems,
    public_rows,
    transcript_status,
)

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"
HAVE, WHY = transcript_status()
needs_transcript = pytest.mark.skipif(not HAVE, reason=f"D-RS-TX-01g fail-closed: {WHY}")


@pytest.fixture(scope="module")
def E():
    return pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def det(E):
    if not HAVE:
        pytest.skip(f"D-RS-TX-01g fail-closed: {WHY}")
    return Detector(E)


def exported(E, content=None):
    src, ev = internal_ids(E)
    return public_rows(E, src, ev | (internal_content_ids() if content is None else content))


def test_no_exported_evidence_row_carries_internal_interview_content(E, det):
    rows = exported(E)
    cols = [c for c in rows.columns if rows[c].dtype == object]
    bad = [(r["evidence_id"], h) for r in rows[cols].to_dict("records") for h in det.row_hits(r, cols)]
    assert bad == []


def _planted(E, det):
    """The review's 11 planted leaks (TX-R2-03), rebuilt from the internal rows, plus two more; (label, text, transcript-only)."""
    src, ev = internal_ids(E)
    x = E[E.evidence_id.isin(ev)]
    w, i = next(
        (w, i)
        for q in sorted(x.quote, key=lambda s: -len(_toks(s)))
        for w in [_toks(q)]
        for i in range(len(w) - 9)
        if all(tuple(w[k : k + 5]) in det.five for k in range(i, i + 3))
    )
    nine, seven = w[i : i + 9], w[i : i + 7]
    changed = nine[:4] + ["zebra"] + nine[5:]
    item = max(x["item"], key=lambda s: len(_toks(s)))
    out = [
        ("9-word verbatim run", "see: " + " ".join(nine), False),
        ("7-word run in quotation marks", "he said '" + " ".join(seven) + "' there", False),
        ("7-word run without quotation marks", "he said " + " ".join(seven) + " there", False),
        ("9-word run with one word changed", "as put: " + " ".join(changed), False),
        ("an internal row's item copied whole", item, False),
        ("'in the interview he puts it at'", "in the interview he puts it at 3 per year", False),
        ("a 4 December call, the interviewer named", "from a 4 December call with Quinn, the figure is low", False),
        ("'the 4 Dec conversation (not public)'", "per the 4 Dec conversation (not public)", False),
        ("'the private interview'", "as the private interview suggests", False),
        ("an XLG id followed by its figure", "XLG-002-q1: 1 or 2 a year", False),
        ("lane: 'the 4 Dec interview'", "as said in the 4 Dec interview", False),
    ]
    if det.transcripts:  # always true here: the detector fails closed without it
        quotes = " ".join(" ".join(_toks(s)) for s in x.quote)
        t = _toks(det.transcripts[0].read_text(errors="replace"))
        j = next(
            j
            for j in range(len(t) - 16)
            if " ".join(t[j : j + 16]) not in quotes
            and not any(" ".join(t[k : k + 5]) in quotes for k in range(j, j + 12))
            and sum(tuple(t[k : k + 5]) in det.five for k in range(j, j + 12)) >= 3
        )
        out.append(("a 16-word interview sentence that no XLG quote holds", " ".join(t[j : j + 16]), True))
    return out


def test_the_planted_leaks_are_caught_and_a_clean_pointer_is_not(E, det):
    planted = _planted(E, det)
    missed = [label for label, text, _ in planted if not det.hits(text)]
    assert missed == [], missed
    assert len(planted) >= 11
    assert det.hits("see XLG-001-q1") == [] and det.hits("The US rule's line is 2.40 nm; this settles XLG-020.") == []


PROBES = [  # TX-R3-02: 19 probes in the reviewer's own words, 13 of which the earlier detector missed
    "the interview list puts it at 3 a year",
    "the interview fallback gives 2 per year",
    "per Quinn's call with the engineer on 4 December",
    "Quinn's call put it at 2 a year",
    "the interviewee said the fleet runs for a year",
    "the practitioner told us spares last a year",
    "he told Quinn privately that PM is in-house",
    "from the Dec 4 discussion",
    "the 4 December 2026 session with the engineer",
    "XLG-002-q1 gives a figure of 2",
    "XLG-002-q1: about two a year",
    "note 192 claim 10 says the backlog is 2 years",
    "the expert's view puts domestic litho at 0 to 2029",
    "expert (pseudonymous, grade C, internal)",
    "transcript held in the main session",
    "as the private interview suggests",
    "per the 4 Dec conversation (not public)",
    "in the interview he puts it at 3 per year",
    "from a 4 December call with Quinn, the figure is low",
]
CLEAN = [
    "public attribution is Quinn's call (note 192)",
    "Quinn's decision 10",
    "the interview targets list",
    "the interview came 8 days, not two weeks, before the licences",
    "see XLG-001-q1 and XLG-007-q1",
    "a second lithography practitioner",
    "Offices of other health practitioners",
]


def test_fables_probes_are_caught_and_public_phrasings_are_not(det):
    missed = [p for p in PROBES if not det.hits(p)]
    assert len(PROBES) == 19 and missed == [], missed
    assert [c for c in CLEAN if det.hits(c)] == []


def test_registered_cells_are_withheld_in_the_export(tmp_path, E):
    if not HAVE:
        pytest.skip(f"D-RS-TX-01g fail-closed: {WHY}")
    cells = internal_cells()
    assert ("deviations", "D-B3-02", "reason") in cells and ("parameters", "takeover.p_ban", "description") in cells
    D = pd.DataFrame(dict(id=["D-B3-02", "D-other"], reason=["a paraphrase no detector can see", "a public reason"]))
    con = duckdb.connect()
    for name, df in (("evidence", E), ("deviations", D)):
        con.register("t", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM t")
        con.unregister("t")
    export_parquet(con, {"evidence": E, "deviations": D}, tmp_path)
    assert pd.read_parquet(tmp_path / "deviations.parquet").reason.tolist() == [REDACTED, "a public reason"]
    w = pd.read_csv(tmp_path / "withheld_cells.csv", dtype=str)
    assert ("deviations", "D-B3-02", "reason") in set(zip(w.table, w.key, w.column))
    D.to_parquet(tmp_path / "deviations.parquet")  # an export that leaves a registered cell is caught
    assert any(b.startswith("deviations.parquet") for b in content_problems(tmp_path, E))


def test_the_detector_fails_closed_without_the_transcript(tmp_path, E, monkeypatch):
    monkeypatch.setenv("MATCH_INTERNAL_TRANSCRIPTS", str(tmp_path / "absent.txt"))
    monkeypatch.delenv("MATCH_ALLOW_NO_TRANSCRIPT", raising=False)
    with pytest.raises(TranscriptMissing):
        Detector(E)
    wrong = tmp_path / "wrong.txt"  # a wrong or truncated file is not the transcript
    wrong.write_text("not the interview")
    monkeypatch.setenv("MATCH_INTERNAL_TRANSCRIPTS", str(wrong))
    with pytest.raises(TranscriptMissing):
        Detector(E)
    monkeypatch.setenv("MATCH_ALLOW_NO_TRANSCRIPT", "1")  # the opt-out warns and stamps the export non-release
    with pytest.warns(UserWarning):
        assert Detector(E).release_ok is False
    con = duckdb.connect()
    con.register("t", E)
    con.execute("CREATE TABLE evidence AS SELECT * FROM t")
    with pytest.warns(UserWarning):
        export_parquet(con, {"evidence": E}, tmp_path / "x")
    assert (tmp_path / "x" / NON_RELEASE).exists()
    with pytest.warns(UserWarning):
        assert any(NON_RELEASE in b for b in problems(parquet=tmp_path / "x"))


def test_the_allowlist_is_the_podcast_quote_only(E, det):
    row = E[E.evidence_id == "TX-LP-02-p2"].iloc[0].to_dict()
    assert det.row_hits(row, ["quote", "legacy_fields"]) == []
    assert det.hits(row["quote"])  # the same speaker's public words do share interview wording
    row["notes"] = row["quote"]
    assert det.row_hits(row, ["notes"])  # outside the quote field the same words are a leak


def test_the_export_drops_listed_rows_and_redacts_other_tables(tmp_path, E):
    if not HAVE:
        pytest.skip(f"D-RS-TX-01g fail-closed: {WHY}")
    listed = internal_content_ids()
    assert {"TX-LP-01", "TX-LP-06", "B3-L-005-c1", "FADE-203-08-f1", "E1-BIS-001", "E1-BIS-002", "TX-LP-02-p1", "E1-BIS-001-t1"} <= listed
    D = pd.DataFrame(dict(param_id=["p.leak", "p.clean"], reason=["read from the practitioner interview of 4 Dec", "see XLG-001-q1"]))
    S = pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False)
    con = duckdb.connect()
    for name, df in (("evidence", E), ("derivations", D), ("sources", S)):
        con.register("t", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM t")
        con.unregister("t")
    export_parquet(con, {"evidence": E, "derivations": D, "sources": S}, tmp_path)
    e, d, s = (pd.read_parquet(tmp_path / f"{n}.parquet") for n in ("evidence", "derivations", "sources"))
    assert not (set(e.evidence_id) & listed) and {"TX-LP-01-p1", "E1-BIS-001-t2", "E1-BIS-002-t1"} <= set(e.evidence_id)
    assert not {"T-b6af7911ac", "T-149441796a", "T-4730744743"} & set(s.source_id)
    assert d.reason.tolist() == [REDACTED, "see XLG-001-q1"]
    assert problems(parquet=tmp_path) == [] and content_problems(tmp_path, E) == []
    E.to_parquet(tmp_path / "evidence.parquet")  # an export made without the rules is caught
    D.to_parquet(tmp_path / "derivations.parquet")
    bad = problems(parquet=tmp_path)
    assert any(b.startswith("evidence.parquet") for b in bad) and any(b.startswith("derivations.parquet") for b in bad)


# ---- D-RS-TX-04a: the identity guard, the quote cap, the citation form. Synthetic identity strings only:
# the real identity list is private (by sha256 in internal_sources.csv) and never enters a test or any tracked file.
import hashlib

from pipeline.evidence.visibility import CITATIONS, LONG_RUN, QUOTE_CAP, IdentityListMissing, internal_sources

FAKE_LITERAL, FAKE_NEAR = "Zorbulax Quentworth", "Fakecorp Systems"


def _fake_identity(tmp_path, visibility="internal"):
    lst = tmp_path / "identity.txt"
    lst.write_text(f"# synthetic\nliteral\t{FAKE_LITERAL}\nnear\t{FAKE_NEAR}\n")
    reg = internal_sources().copy()
    reg["identity_sha256"] = ""  # D-RS-TX-05 C.1: every row with a transcript names the list
    reg.loc[reg.transcript_sha256 != "", "identity_sha256"] = hashlib.sha256(lst.read_bytes()).hexdigest()
    reg["visibility"] = visibility
    reg_path = tmp_path / f"internal_sources_{visibility}.csv"
    reg.to_csv(reg_path, index=False)
    return reg_path, lst


@needs_transcript
def test_an_identity_string_fails_and_a_pseudonymous_citation_passes(tmp_path, E):
    reg, lst = _fake_identity(tmp_path)
    d = Detector(E, register=reg, identity=[lst])
    assert d.identity_hits(f"a note by {FAKE_LITERAL.lower()} on stages")  # literal: anywhere
    assert d.identity_hits(f"Lithos, who is with {FAKE_NEAR}, says PM is in-house")  # near term by the pseudonym
    # D-RS-TX-05 C.2 (FB-EV-02): a near term anywhere in a cell that refers to the interviewee; none without a reference
    assert d.identity_hits(f"{FAKE_NEAR} " + "word " * 30 + "and much later Lithos")
    assert not d.identity_hits(f"{FAKE_NEAR} ships a new tool " + "word " * 30)
    # D-RS-TX-05 C.4 (FB-EV-05): under the internal register (today) the interview's citation form names the interview and trips
    # (as before D-RS-TX-04a; the podcast form names a public podcast only)
    assert d.hits(f"Source: {CITATIONS[0]}.")
    regc, _ = _fake_identity(tmp_path, "citable-pseudonymous")
    dc = Detector(E, register=regc, identity=[lst])
    for c in CITATIONS:  # citable: the exact forms pass
        assert dc.hits(f"Source: {c}.") == [] and dc.hits(c) == [] and dc.hits(f"as stated ({c}).") == [], c
    assert dc.hits("Lithos (pseudonym), the 4 Dec interview")  # other wording still trips


@needs_transcript
def test_the_identity_list_fails_closed(tmp_path, E, monkeypatch):
    reg, lst = _fake_identity(tmp_path)
    monkeypatch.delenv("MATCH_ALLOW_NO_TRANSCRIPT", raising=False)
    with pytest.raises(IdentityListMissing):
        Detector(E, register=reg, identity=[tmp_path / "absent.txt"])
    wrong = tmp_path / "wrong.txt"
    wrong.write_text("literal\tsomething else\n")
    with pytest.raises(IdentityListMissing):  # a file with another sha256
        Detector(E, register=reg, identity=[wrong])
    monkeypatch.setenv("MATCH_IDENTITY_LIST", str(tmp_path / "absent.txt"))
    with pytest.raises(IdentityListMissing):  # the real register, list absent
        Detector(E)
    monkeypatch.setenv("MATCH_ALLOW_NO_TRANSCRIPT", "1")
    with pytest.warns(UserWarning):
        assert Detector(E, register=reg, identity=[tmp_path / "absent.txt"]).release_ok is False


@needs_transcript
def test_a_long_transcript_span_fails_and_the_export_quote_cap_holds(tmp_path, E, det):
    t = _toks(det.transcripts[0].read_text(errors="replace"))
    j = next(j for j in range(0, len(t) - LONG_RUN, 97) if "\x00" not in t[j : j + LONG_RUN + 4])
    assert any(k == "transcript span" for k, _ in det.identity_hits(" ".join(t[j : j + LONG_RUN + 4])))
    assert not any(k == "transcript span" for k, _ in det.identity_hits(" ".join(t[j : j + 30])))  # a short quote is fine
    # an export whose cells quote more than QUOTE_CAP transcript tokens in total (short pieces, each under the span) fails
    pieces = [" ".join(t[k : k + 40]) for k in range(0, min(len(t), (QUOTE_CAP // 40 + 3) * 50), 50)]
    D = pd.DataFrame(dict(param_id=[f"p{i}" for i in range(len(pieces))], reason=pieces))
    D.to_parquet(tmp_path / "derivations.parquet")
    assert any(b.startswith("quote cap") for b in content_problems(tmp_path, E))
    D.iloc[:3].to_parquet(tmp_path / "derivations.parquet")
    assert not any(b.startswith("quote cap") for b in content_problems(tmp_path, E))


# ---- D-RS-TX-04c: a superseded row of a registered source never reaches the public export, in either mode
@needs_transcript
@pytest.mark.parametrize("mode", ["internal", "citable-pseudonymous"])
def test_a_superseded_interview_row_never_reaches_the_export(tmp_path, E, mode):
    import json
    from pipeline.evidence.visibility import history_ids

    sid, old_text, new_text = "T-synth0000001", "OLDWORDING the cliff is certain and comes first", "a revised statement in force"
    reg = internal_sources().copy()
    reg["visibility"] = ""
    reg.loc[len(reg)] = {c: "" for c in reg.columns} | {"source_id": sid, "visibility": mode}
    reg_path = tmp_path / "internal_sources.csv"
    reg.to_csv(reg_path, index=False)
    blank = {c: "" for c in E.columns}
    S = pd.DataFrame(
        [
            blank | {"evidence_id": "SYN-001", "source_id": sid, "quote": old_text, "notes": old_text, "legacy_fields": json.dumps({"quote": old_text})},
            blank
            | {
                "evidence_id": "SYN-001-r1",
                "source_id": sid,
                "quote": new_text,
                "notes": "supersedes SYN-001.",
                "legacy_fields": json.dumps({"quote": new_text, "supersedes": "SYN-001"}),
            },
            blank | {"evidence_id": "PUB-001", "source_id": "S-public", "quote": "a public row"},
        ]
    )
    assert history_ids(S, reg_path) == {"SYN-001"}
    con = duckdb.connect()
    con.register("t", S)
    con.execute("CREATE TABLE evidence AS SELECT * FROM t")
    export_parquet(con, {"evidence": S}, tmp_path / "x", register=reg_path)
    e = pd.read_parquet(tmp_path / "x" / "evidence.parquet")
    assert "SYN-001" not in set(e.evidence_id)
    assert not e.astype(str).apply(lambda c: c.str.contains("OLDWORDING")).any().any()  # nor its text anywhere
    assert ("SYN-001-r1" in set(e.evidence_id)) == (mode == "citable-pseudonymous")  # the successor: released only if citable
    assert "PUB-001" in set(e.evidence_id)
    if mode == "internal":  # 5092caa8 note: the export itself
        assert set(e.evidence_id) == {"PUB-001"}
    assert problems(parquet=tmp_path / "x", register=reg_path, evidence=S) == []
    S.to_parquet(tmp_path / "x" / "evidence.parquet")  # an export that keeps the old row fails
    assert any(b.startswith("evidence.parquet") for b in problems(parquet=tmp_path / "x", register=reg_path, evidence=S))
    # D-RS-TX-05 C.5 (FB-EV-24): the history set comes from the evidence table, so an old row kept without its successor is reported
    S[S.evidence_id != "SYN-001-r1"].to_parquet(tmp_path / "x" / "evidence.parquet")
    assert any(b.startswith("evidence.parquet") for b in problems(parquet=tmp_path / "x", register=reg_path, evidence=S))


# ---- D-RS-TX-05 (FB-EV-02, 04, 05, 14, 19): the hardened guard. Synthetic identity strings only.
from pipeline.evidence.visibility import IdentityLeak, export_guard


@needs_transcript
def test_fables_identity_probes_are_caught(tmp_path, E):
    reg, lst = _fake_identity(tmp_path)
    d = Detector(E, register=reg, identity=[lst])
    near = [
        f"XLG-012 (an engineer at {FAKE_NEAR}) says PM is in-house",
        f"the expert at {FAKE_NEAR} says so",
        f"an engineer at {FAKE_NEAR} told us",
        f"@lithos_graphein works with {FAKE_NEAR}",
        "Lithos " + "word " * 20 + FAKE_NEAR,
        f"Lithos, ex-{FAKE_NEAR.replace(' ', '-')}",
        f"per T-b6af7911ac: {FAKE_NEAR}",
    ]
    f, l = FAKE_LITERAL.split()
    full = "".join(chr(ord(ch) + 0xFEE0) if ch.isalpha() else ch for ch in FAKE_LITERAL)
    literal = [
        f"{f}-{l} said",
        f"{f}_{l}",
        f"**{f}** {l}",
        f"{f[:3]}​{f[3:]} {l}",
        full,
        f"{l} {f}",
        f"{f}&nbsp;{l}",
        f"{f} {l}",
        f"{l}, who is Lithos",
        f"{f[0]}. {l} (the interviewee)",
        f"{f} Q. {l}, that is Lithos",
        f"{FAKE_LITERAL}s",
        f"{FAKE_LITERAL}'s view",
        f"Lithos and the {FAKE_NEAR}es",
    ]  # D-RS-TI-03b: plural / possessive
    missed = [x for x in near + literal if not d.identity_hits(x)]
    assert missed == [], missed
    # a row of a registered source, or one citing an XLG id elsewhere, carries the reference for every field
    row = {"evidence_id": "SYN-9", "source_id": "S-public", "notes": "see XLG-003-q1", "item": f"{FAKE_NEAR} figure"}
    assert any(k == "identity" for _, k, _ in d.row_hits(row, ["notes", "item"]))
    assert any(k == "identity" for _, k, _ in d.row_hits(dict(row, notes="n/a", source_id="T-b6af7911ac"), ["notes", "item"]))
    assert not any(k == "identity" for _, k, _ in d.row_hits(dict(row, notes="n/a"), ["notes", "item"]))
    clean = [f"{FAKE_NEAR} ships a scanner", "the expert panel met in May", f"{l[:4]} is not a term"]
    assert [x for x in clean if d.identity_hits(x)] == []


def _span(det, n, start=2000):  # well past the transcript's header
    t = _toks(det.transcripts[0].read_text(errors="replace"))
    j = next(j for j in range(start, len(t) - n, 97) if "\x00" not in t[j : j + n] and sum("'" in x for x in t[j : j + n]) >= 2)
    return t[j : j + n]


@needs_transcript
def test_quote_cap_evasions_are_caught(tmp_path, E, det):
    w = _span(det, 64)
    every8 = [x if i % 8 != 7 else "zebra" for i, x in enumerate(w)]
    variants = {
        "every 8th replaced": " ".join(every8),
        "every 8th dropped": " ".join(x for i, x in enumerate(w) if i % 8 != 7),
        "speaker tags": " ".join(x + (" Speaker 2:" if i % 8 == 7 else "") for i, x in enumerate(w)),
        "zero-width inside words": " ".join(x[:1] + "​" + x[1:] for x in w),
        "fullwidth": " ".join("".join(chr(ord(c) + 0xFEE0) if c.isalpha() else c for c in x) for x in w),
        "&nbsp; joins": "&nbsp;".join(w),
        "apostrophes dropped": " ".join(x.replace("'", "") for x in w),
        "U+02BC apostrophes": " ".join(x.replace("'", "ʼ") for x in w),
    }
    missed = [
        k
        for k, v in variants.items()  # booleans only: a failure never prints transcript text
        if not (len(det.covered([v])) >= 56 and any(h == "transcript span" for h, _ in det.identity_hits(v)))
    ]
    assert missed == [], missed
    assert det.covered(["the committee report lists twelve export licences for immersion scanners"]) == set()  # not a quote
    # a 3,500-token excerpt, every 8th token replaced, in an allowlisted cell: the export refuses it before writing anything
    t = _toks(det.transcripts[0].read_text(errors="replace"))
    big = " ".join(x if i % 8 != 7 else "zebra" for i, x in enumerate(t[1000:4500]))
    blank = {c: "" for c in E.columns}
    S = pd.DataFrame([blank | {"evidence_id": "TX-LP-01-p1", "source_id": "S-public", "quote": big}])
    caught = any(b.startswith("quote cap") for b in export_guard({"evidence": S}, det))
    assert caught
    S.to_parquet(tmp_path / "evidence.parquet")
    caught = any(b.startswith("quote cap") for b in content_problems(tmp_path, E))
    assert caught


@needs_transcript
def test_a_citation_glued_to_other_wording_trips(tmp_path, E):
    reg, lst = _fake_identity(tmp_path, "citable-pseudonymous")
    d = Detector(E, register=reg, identity=[lst])
    for c in CITATIONS:
        glued = [
            f"{c} call with Quinn",
            f"{c} (private)",
            f"Quinn's {c}",
            f"{c}, conducted by Quinn",
            f"x{c}",
            f"{c}1",
            f"{c} interview",
            f"Quinn's call. {c}.",
        ]
        assert [g for g in glued if not d.hits(g)] == [], c
        assert d.hits(f"{c}; {FAKE_NEAR}")  # a near term beside the citation trips


@needs_transcript
def test_a_register_without_the_identity_sha_raises(tmp_path, E, monkeypatch):
    reg = internal_sources().copy()
    reg["identity_sha256"] = ""
    path = tmp_path / "internal_sources.csv"
    reg.to_csv(path, index=False)
    monkeypatch.setenv("MATCH_ALLOW_NO_TRANSCRIPT", "1")  # not even the opt-out runs without it
    with pytest.raises(IdentityListMissing):
        Detector(E, register=path)
    reg.drop(columns=["identity_sha256"]).to_csv(path, index=False)
    with pytest.raises(IdentityListMissing):
        Detector(E, register=path)


@needs_transcript
def test_the_export_refuses_an_identity_hit_before_writing(tmp_path, E, monkeypatch):
    reg, lst = _fake_identity(tmp_path)
    r = pd.read_csv(reg, dtype=str, keep_default_na=False)
    r.loc[len(r)] = {c: "" for c in r.columns} | {"source_id": "T-synth0000002", "visibility": "citable-pseudonymous"}
    r.to_csv(reg, index=False)
    monkeypatch.setenv("MATCH_IDENTITY_LIST", str(lst))
    blank = {c: "" for c in E.columns}
    S = pd.DataFrame(
        [
            blank | {"evidence_id": "SYN-101", "source_id": "T-synth0000002", "quote": "a statement", "notes": f"joined {FAKE_NEAR} long ago"},
            blank | {"evidence_id": "PUB-101", "source_id": "S-public", "quote": "a public row"},
        ]
    )
    con = duckdb.connect()
    con.register("t", S)
    con.execute("CREATE TABLE evidence AS SELECT * FROM t")
    with pytest.raises(IdentityLeak) as e:
        export_parquet(con, {"evidence": S}, tmp_path / "x", register=reg)
    assert "SYN-101" in str(e.value) and FAKE_NEAR.lower() not in str(e.value).lower()  # ids only, never the term
    assert not (tmp_path / "x").exists()  # nothing written
    S.loc[0, "notes"] = "joined a supplier long ago"
    con = duckdb.connect()
    con.register("t", S)
    con.execute("CREATE TABLE evidence AS SELECT * FROM t")
    export_parquet(con, {"evidence": S}, tmp_path / "y", register=reg)  # clean: exported (citable)
    assert set(pd.read_parquet(tmp_path / "y" / "evidence.parquet").evidence_id) == {"SYN-101", "PUB-101"}
