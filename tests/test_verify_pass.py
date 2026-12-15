"""D-RS-VER-01 / 01a: the mechanical verifier's checks and the in-force read of its results table."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from pipeline.evidence.inforce import status_in_force
from pipeline.evidence.schema import NO_CAPTURE
from pipeline.evidence.verify import FAIL, NOT_CHECKABLE, PASS, Copies, Verifier, printed_numbers, row_digest, stated_pages

URL = "https://example.org/report.html"
HTML = (
    b"<html><body><main><p>The fleet of 343 immersion tools ran at 83% availability in 2025.</p>"
    b"<p>Chambers are exchanged every 8 months.</p></main></body></html>"
)


def _row(
    eid="E1",
    quote="The fleet of 343 immersion tools ran at 83% availability",
    value="343",
    low="",
    high="",
    cid="",
    status="unverified",
    notes="",
    derivation="",
    depends_on="",
    url=URL,
    source_id="S-none",
):
    lf = {"claim_id": eid, "capture_id": cid} if cid else {"claim_id": eid}
    return dict(
        evidence_id=eid,
        source_id=source_id,
        url=url,
        locator="",
        quote=quote,
        quote_en="",
        value=value,
        low=low,
        high=high,
        unit_text="count",
        legacy_fields=json.dumps(lf),
        notes=notes,
        verifier_notes="",
        derivation=derivation,
        depends_on=depends_on,
        verification_status=status,
    )


@pytest.fixture()
def verifier(tmp_path):
    from pipeline.evkit.capture import Store, manual_capture

    store = Store(tmp_path / "store")
    f = tmp_path / "report.html"
    f.write_bytes(HTML)
    cap = manual_capture(store, f, URL, "test fixture")
    return Verifier(Copies(tmp_path / "store", [tmp_path])), cap


def test_exact_quote_and_value_pass(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, notes=f"capture sha256 {cap.payload_sha256}")))
    assert r["result"] == PASS and r["status"] == "verified" and r["check_c"] == "pass", r


def test_fuzzy_quote_fails(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, quote="The fleet of 343 immersion tool ran at 83% availabilty", value="")))
    assert r["result"] == FAIL and "(b)" in r["reason"] and r["status"] == "unverified", r


def test_value_not_in_quote_fails_and_derived_is_exempt(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, value="350")))
    assert r["result"] == FAIL and "(c)" in r["reason"]
    r = v.check(pd.Series(_row(cid=cap.capture_id, value="350", derivation="343 plus 7 from E9")))
    assert r["result"] == PASS and r["check_c"] == "exempt (derived)"


def test_rounded_value_still_fails(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, quote="ran at 83% availability in 2025", value="0.8")))
    assert r["result"] == FAIL and r["check_c"] == "FAIL (rounded)"


def test_row_stated_sha_must_match(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, notes="capture sha256 " + "ab" * 32)))
    assert r["result"] == FAIL and r["reason"].startswith("(a)")


def test_tampered_payload_fails(verifier, tmp_path):
    v, cap = verifier
    (tmp_path / "store" / cap.payload_path).write_bytes(HTML.replace(b"343", b"344"))
    r = v.check(pd.Series(_row(cid=cap.capture_id)))
    assert r["result"] == FAIL and "payload hash" in r["reason"]


def test_url_mismatch_and_missing_capture(verifier):
    v, cap = verifier
    r = v.check(pd.Series(_row(cid=cap.capture_id, url="https://example.org/other.html")))
    assert r["result"] == FAIL and "not of the row's URL" in r["reason"]
    r = v.check(pd.Series(_row(cid="C-0000000000000000")))
    assert r["result"] == NOT_CHECKABLE


def test_pages():
    # D-RS-VER-02a 4: pages are strings (a section-page token is not a number)
    assert stated_pages("section 4.1.2, p. 39") == {"39"}
    assert stated_pages("pp. 12-14, 20") == {"12", "13", "14", "20"}
    assert stated_pages("p. 76401Q-5") == {"5"}
    assert stated_pages("p.6-1-38") == {"6-1-38"}
    assert stated_pages("job description") == set()
    assert printed_numbers("4.1. Preparation        39\nbody text\nlast line 52") == {"39", "52"}
    assert printed_numbers("- 15 -\nbody") == {"15"}
    assert printed_numbers("56 / 276\nbody") == {"56"}
    assert printed_numbers("body\nPage 7 of 30") == {"7"}
    assert printed_numbers("Annual report 2025\nbody") == set()
    assert printed_numbers("body\ntext") == set()


def _line(eid, sha, status, **kw):
    """A consistent results line (D-RS-VER-02a 1): PASS + the registered verifier + a copy sha for 'verified'."""
    from pipeline.evidence.verify import VERIFIER

    d = dict(
        evidence_id=eid,
        row_sha256=sha,
        status=status,
        result="PASS" if status == "verified" else "FAIL",
        verifier=VERIFIER,
        copy_sha256="ab" * 32,
        decision="D-RS-VER-01",
    )
    d.update(kw)
    return d


def _E(*rows):
    return pd.DataFrame([_row(**r) for r in rows])


def test_overlay_lifts_unverified_only():
    E = _E(dict(eid="A"), dict(eid="B", status=NO_CAPTURE), dict(eid="C", status="rejected"), dict(eid="D"))
    R = pd.DataFrame([_line(E.evidence_id[k], row_digest(E.iloc[k]), "verified") for k in range(3)])
    st = status_in_force(E, R)
    assert st == {"A": "verified", "B": NO_CAPTURE, "C": "rejected", "D": "unverified"}


def test_overlay_digest_mismatch_ignored_and_last_line_wins():
    E = _E(dict(eid="A"), dict(eid="B"))
    dA = row_digest(E.iloc[0])
    dB = row_digest(E.iloc[1])
    R = pd.DataFrame([_line("A", "0" * 64, "verified"), _line("B", dB, "verified"), _line("B", dB, "unverified"), _line("A", dA, "unverified")])
    st = status_in_force(E, R)
    assert st == {"A": "unverified", "B": "unverified"}
    assert status_in_force(E, None) == {"A": "unverified", "B": "unverified"}


def test_digest_covers_the_verified_fields():
    a = _row()
    assert row_digest(a) == row_digest(dict(a))
    for k in ("quote", "value", "low", "high", "url", "locator", "legacy_fields"):
        assert row_digest(a | {k: a[k] + "x"}) != row_digest(a), k


def test_build_db_exports_status_in_force(tmp_path, monkeypatch):
    from pipeline.evidence import build_db
    from pipeline.evidence.verify import RESULT_COLUMNS, append_results

    E = _E(dict(eid="A"), dict(eid="B"), dict(eid="C", status=NO_CAPTURE))
    rows = [
        {k: "" for k in RESULT_COLUMNS} | _line("A", row_digest(E.iloc[0]), "verified", locator_check="pass (page 3)"),
        {k: "" for k in RESULT_COLUMNS} | _line("C", row_digest(E.iloc[2]), "verified"),
    ]
    append_results(rows, tmp_path / "verification_results.csv")
    monkeypatch.setattr(build_db, "TABLES", tmp_path)
    S = build_db.evidence_status(E).set_index("evidence_id")
    assert S.status_in_force.to_dict() == {"A": "verified", "B": "unverified", "C": NO_CAPTURE}
    from pipeline.evidence.verify import VERIFIER

    assert S.verifier_in_force.to_dict() == {"A": VERIFIER, "B": "", "C": ""}
    assert S.locator_checked.to_dict() == {"A": True, "B": False, "C": False}


# ---- D-RS-VER-02a 1 (FB-VER-02): the review's probes lift nothing--------------------------------------------------------------
def test_inconsistent_lines_lift_nothing():
    E = _E(dict(eid="A"), dict(eid="B"), dict(eid="C"))
    d = [row_digest(E.iloc[k]) for k in range(3)]
    R = pd.DataFrame(
        [
            _line("A", d[0], "verified", result="FAIL"),  # a FAIL line with status verified
            _line("B", d[1], "verified", verifier="anyone"),  # an arbitrary verifier
            _line("C", d[2], "verified", result="NOT CHECKABLE", copy_sha256=""),
        ]
    )  # not checkable, no copy
    assert status_in_force(E, R) == {"A": "unverified", "B": "unverified", "C": "unverified"}
    R2 = pd.DataFrame([_line("A", d[0], "verified", copy_sha256="")])  # PASS without a copy sha
    assert status_in_force(E, R2)["A"] == "unverified"


def test_failed_verification_needs_a_genuine_decision():
    E = _E(dict(eid="A"))
    R = pd.DataFrame([_line("A", row_digest(E.iloc[0]), "failed verification", decision="D-RS-VER-01")])
    assert status_in_force(E, R)["A"] == "unverified"
    R = pd.DataFrame([_line("A", row_digest(E.iloc[0]), "failed verification", decision="D-RS-VER-02")])
    assert status_in_force(E, R)["A"] == "failed verification"


# ---- D-RS-VER-02a 2 (FB-VER-04), D-RS-VRM-01: append-only against git history, merge-aware -------------------------------------
def test_verification_results_is_append_only_against_git_history():
    import subprocess
    from pipeline.evidence.verify import RESULTS, ROOT

    rel = str(RESULTS.relative_to(ROOT))
    try:
        shas = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--", rel], capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("no git history")
    if not shas:
        pytest.skip("not committed yet")
    from pipeline.evidence.eol import history_violations

    # D-RS-EOL-01: record ends (CRLF vs LF, outside quoted fields) not distinguished; every field byte compared.
    # D-RS-VRM-01: every one-parent edge is a prefix (so on linear history every version is a prefix of the current file, as
    # before); a merge holds its first parent's file, then each other parent's records appended since the merge base, in order.
    bad = history_violations(ROOT, rel, "HEAD", RESULTS.read_bytes())
    assert not bad, "\n".join(bad[:20])


# ---- D-RS-VRM-01 4: mutants of the merge-aware rule, in a temporary git repo -------------------------------------------------------
_H = b"evidence_id,reason\r\n"
_BASE = _H + b"A,one\r\nB,two\r\n"
_P1 = _BASE + b"C,three\r\n"
_P2 = [_BASE + b"X,ex\r\n", _BASE + b"X,ex\r\nY,why\r\n", _BASE + b"X,ex\r\nY,why\r\nZ,zed\r\n"]
_GOOD = _P1 + b"X,ex\r\nY,why\r\nZ,zed\r\n"


def _repo(tmp_path, merged, p2=_P2, after=()):
    """base -> P1 on main; base -> three appends on side; side merged into main with `merged` as the file; then `after`."""
    import subprocess

    r = tmp_path / "repo"
    r.mkdir()

    def git(*a):
        subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True)

    def commit(data, msg):
        (r / "v.csv").write_bytes(data)
        git("add", "v.csv")
        git("commit", "-q", "--allow-empty", "-m", msg)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.org")
    git("config", "user.name", "t")
    git("config", "core.autocrlf", "false")
    commit(_BASE, "base")
    git("checkout", "-q", "-b", "side")
    for k, d in enumerate(p2):
        commit(d, f"side {k}")
    git("checkout", "-q", "main")
    commit(_P1, "p1")
    subprocess.run(["git", "-C", str(r), "merge", "-q", "--no-ff", "--no-commit", "side"], capture_output=True)
    commit(merged, "merge")
    for k, d in enumerate(after):
        commit(d, f"after {k}")
    return r, (r / "v.csv").read_bytes()


def test_merge_aware_clean_two_branch_append_passes(tmp_path):
    from pipeline.evidence.eol import history_violations

    r, now = _repo(tmp_path, _GOOD, after=[_GOOD + b"W,more\r\n"])
    assert history_violations(r, "v.csv", "HEAD", now) == []
    assert history_violations(r, "v.csv", "HEAD", now + b"V,new\n") == []


def test_merge_aware_crlf_to_lf_rewrite_passes(tmp_path):
    from pipeline.evidence.eol import history_violations, record_ends_to_lf

    r, now = _repo(tmp_path, _GOOD, after=[record_ends_to_lf(_GOOD)])
    assert b"\r" not in now and history_violations(r, "v.csv", "HEAD", now) == []


@pytest.mark.parametrize(
    "case",
    [
        "p2_row_edited_in_merge",
        "p2_row_edited_on_side",
        "base_row_deleted_in_merge",
        "base_row_deleted_on_side",
        "p2_rows_reordered",
        "p2_row_dropped",
        "p2_before_p1",
        "linear_old_row_edited_after",
    ],
)
def test_merge_aware_mutants_fail(tmp_path, case):
    from pipeline.evidence.eol import history_violations

    p2, merged, after = _P2, _GOOD, ()
    if case == "p2_row_edited_in_merge":
        merged = _P1 + b"X,ex\r\nY,WHY\r\nZ,zed\r\n"
    elif case == "p2_row_edited_on_side":  # an old side row edited by a later side commit, carried into the merge
        p2 = _P2[:2] + [_BASE + b"X,EX\r\nY,why\r\nZ,zed\r\n"]
        merged = _P1 + b"X,EX\r\nY,why\r\nZ,zed\r\n"
    elif case == "base_row_deleted_in_merge":
        merged = _H + b"A,one\r\nC,three\r\nX,ex\r\nY,why\r\nZ,zed\r\n"
    elif case == "base_row_deleted_on_side":
        p2 = _P2[:2] + [_H + b"A,one\r\nX,ex\r\nY,why\r\nZ,zed\r\n"]
        merged = _P1 + b"X,ex\r\nY,why\r\nZ,zed\r\n"
    elif case == "p2_rows_reordered":
        merged = _P1 + b"Y,why\r\nX,ex\r\nZ,zed\r\n"
    elif case == "p2_row_dropped":
        merged = _P1 + b"X,ex\r\nZ,zed\r\n"
    elif case == "p2_before_p1":
        merged = _BASE + b"X,ex\r\nY,why\r\nZ,zed\r\nC,three\r\n"
    elif case == "linear_old_row_edited_after":
        after = [_GOOD.replace(b"A,one", b"A,0ne")]
    r, now = _repo(tmp_path, merged, p2=p2, after=after)
    assert history_violations(r, "v.csv", "HEAD", now), case


def test_merge_aware_working_tree_edit_fails(tmp_path):
    from pipeline.evidence.eol import history_violations

    r, now = _repo(tmp_path, _GOOD)
    assert history_violations(r, "v.csv", "HEAD", now.replace(b"Y,why", b"Y,wHy"))
    assert history_violations(r, "v.csv", "HEAD", now[:-3])


# ---- D-RS-EOL-01 2: mutants of the eol-aware append-only check -------------------------------------------------------------------
_OLD = b'evidence_id,reason\r\nA,"one"\r\nB,"two\r\nlines"\r\nC,three\r\n'


def test_eol_append_only_pure_crlf_to_lf_rewrite_passes():
    from pipeline.evidence.eol import is_append_only, record_ends_to_lf

    lf = b'evidence_id,reason\nA,"one"\nB,"two\r\nlines"\nC,three\n'
    assert record_ends_to_lf(_OLD) == lf  # the content CRLF inside B's field is kept
    assert is_append_only(_OLD, lf) and is_append_only(_OLD, lf + b"D,four\n")
    assert is_append_only(_OLD, _OLD + b"D,four\n")  # the old byte-prefix case still passes


def test_eol_append_only_edited_old_row_fails():
    from pipeline.evidence.eol import is_append_only

    assert not is_append_only(_OLD, b'evidence_id,reason\nA,"0ne"\nB,"two\r\nlines"\nC,three\nD,four\n')


@pytest.mark.parametrize(
    "now",
    [
        b'evidence_id,reason\nA,"one"\nC,three\nD,four\n',  # B removed
        b'evidence_id,reason\nA,"one"\nC,three\nB,"two\r\nlines"\n',  # B and C swapped
        b'evidence_id,reason\nA,"one"\nB,"two\nlines"\nC,three\n',  # content CR dropped
        b'evidence_id,reason\nA,"one"\nB,"two\r\nlines"\nC,thre',
    ],  # last row truncated
    ids=["removed", "reordered", "content_cr_changed", "truncated"],
)
def test_eol_append_only_other_mutants_fail(now):
    from pipeline.evidence.eol import is_append_only

    assert not is_append_only(_OLD, now)


def test_results_schema():
    from pandera import errors as pa_errors

    from pipeline.evidence import schema
    from pipeline.evidence.verify import RESULTS, load_results

    schema.VerificationResults.validate(load_results(RESULTS))
    bad = pd.DataFrame(
        [{k: "" for k in schema.VerificationResults.to_schema().columns} | dict(evidence_id="A", row_sha256="ab" * 32, result="FAIL", status="verified")]
    )
    with pytest.raises(pa_errors.SchemaError):  # RCB-14: the schema's own error, not any exception
        schema.VerificationResults.validate(bad)


# ---- D-RS-VER-02a 3 (FB-VER-09), 6 (FB-VER-08), D-RS-VER-03 0 (layout) ----------------------------------------------------------
def test_cjk_whitespace_free(tmp_path):
    from pipeline.evkit.capture import Store, manual_capture

    html = "<html><body><main><p>2025年营业收入为 110 亿元，同比增长。</p></main></body></html>".encode()
    f = tmp_path / "cn.html"
    f.write_bytes(html)
    cap = manual_capture(Store(tmp_path / "store"), f, URL, "fixture")
    v = Verifier(Copies(tmp_path / "store", [tmp_path]))
    r = v.check(pd.Series(_row(cid=cap.capture_id, quote="营业收入为110亿元", value="")))
    assert r["result"] == PASS and r["quote_status"] == "normalised (whitespace-free, CJK)", r


def test_value_reading_is_restricted_to_the_declared_unit_scale():
    from pipeline.evidence.verify import unit_scale, value_reading

    assert value_reading("see Table 3", [3000], "units") == ""  # a label number is not read at x1000
    assert value_reading("in 3 fabs", [3e6], "fabs") == ""
    assert value_reading("revenue of 5.7 billion", [5700], "USD m")
    assert value_reading("45k wspm", [45000], "wspm")
    assert value_reading("Bookings of approximately 2.3GW", [2300], "MW IT")  # an SI prefix written in the quote
    assert value_reading("use 15M (7–26M) stacks", [15e6, 7e6, 26e6], "stacks")  # a range with one suffix
    assert value_reading("2.3GW", [2300], "GWh") == ""
    # D-RS-VER-03a 1(c)-(d): a machine line's literal numbers; a central at the midpoint of the quoted low and high
    assert value_reading("186000000000,8000000000000,2.526528549772612,37000.0", [37000], "USD")
    assert value_reading("revenue was 1,234,567 in total", [234], "USD") == ""
    assert (
        value_reading("demand reached approximately 9,000–10,000 tons", [9500, 9000, 10000], "t/year")
        == "declared unit scale: midpoint of the quoted range '9,000–10,000'; '9,000' x1; '10,000' x1"
    )  # D-RS-VER-04 4c names the span
    assert value_reading("demand reached approximately 9,000–10,000 tons", [9600, 9000, 10000], "t/year") == ""
    assert value_reading("demand reached approximately 9,000 tons", [9500, 9000, 10000], "t/year") == ""
    assert value_reading("83% availability", [0.83], "share")
    assert value_reading("primaryValue: 5737816405.0", [5737.816405], "USD m (CIF)")
    assert unit_scale("m") == 1.0 and unit_scale("USD m") == 1e6 and unit_scale("亿元") == 1e8


def test_layout_fallback(monkeypatch, tmp_path):
    from pipeline.evkit.extract import Document, Segment

    v = Verifier(Copies(tmp_path / "store", [tmp_path]))
    doc = Document([Segment("Equipment revenue 2,457.5 Spares 715.7 2,303.3 629.4", "p.1", 1), Segment("other page", "p.2", 2)], "pdf")
    monkeypatch.setattr(v, "layout_pages", lambda c: ["other page", "Equipment revenue   2,457.5   2,303.3\n   7\n"])
    hit = v._fallback(dict(data=b"%PDF-", sha="x", path="x"), doc, "Equipment revenue 2,457.5 2,303.3")
    assert hit is not None and hit[0].status.startswith("layout") and hit[0].page == 2
    assert v._locator("p. 7", doc, hit[0], None, hit[1]).startswith("pass")
    assert v._fallback(dict(data=b"%PDF-", sha="x", path="x"), doc, "Equipment revenue 9,999.9") is None


# ---- D-RS-VER-04 3-4 (FB-VER2-03 / -05): range dash, number words, and the review's false-PASS mutants---------------------------
def test_range_dash_is_not_a_sign():
    from pipeline.evidence.verify import value_reading

    q = "so these chips use 1.13M (780k–1.50M) units"
    assert value_reading(q, [1130000, 780000, 1500000], "B300e")
    assert value_reading("a loss of -1.5 per share", [1.5], "USD") == ""


def test_number_words_read_only_their_own_value():
    from pipeline.evidence.verify import number_words, value_reading

    cases = {
        "three to five years": [4, 3, 5],
        "negen vergunningen": [9],
        "more than tenfold": [10],
        "a lag of one quarter": [0.25],
        "twenty-five fabs": [25],
        "a threefold rise": [3],
        "a 4-fold rise": [4],
        "three quarters of it": [0.75],
    }
    for q, vs in cases.items():
        assert value_reading(q, vs, ""), q
    for q, vs in {
        "negen": [19],
        "tenfold": [100],
        "one quarter": [0.5],
        "three to five years": [4.5, 3, 5],
        "twenty-five": [52],
        "een vergunning": [1],
    }.items():
        assert value_reading(q, vs, "") == "", q
    # every word reads exactly one value, and never another
    for v, txt, _ in number_words("three, tenfold, negen, one quarter, half"):
        assert {"three": 3, "tenfold": 10, "negen": 9, "one quarter": 0.25, "one": 1, "half": 0.5}[
            txt
        ] == v  # "one quarter" also reads "one" (a lag of one quarter)


def test_scaled_token_never_also_read_at_x1():
    from pipeline.evidence.verify import value_reading

    assert value_reading("$3 billion", [3], "USD million") == ""
    assert value_reading("$3 billion", [3000], "USD million")
    assert value_reading("45k wspm", [45], "wspm") == ""
    assert value_reading("300 K", [300000], "x") == ""  # a spaced K is not a suffix


def test_machine_line_needs_a_real_delimited_row():
    from pipeline.evidence.verify import value_reading

    assert value_reading("186000000000,8000000000000,2.526528549772612,37000.0", [37000], "USD")
    assert value_reading("45,000 wspm (notes 2,3)", [45], "wspm") == ""
    assert value_reading("1.234,56", [1.234], "x") == ""
    assert value_reading("revenue was 1,234,567 in total", [234], "USD") == ""


def test_midpoint_needs_an_explicit_range():
    from pipeline.evidence.verify import value_reading

    assert value_reading("from 10 in March to 50 by December", [30, 10, 50], "x") == ""
    assert value_reading("in 2020, and again in 2030", [2025, 2020, 2030], "x") == ""
    assert value_reading("a range of 25k to 35k", [30000, 25000, 35000], "USD")
    assert value_reading("between 10 and 50", [30, 10, 50], "x")


def test_declared_band():
    # D-RS-VER-04a 1: 'x, plus or minus p%' gives low / high at x's decimals; a mutant band fails
    from pipeline.evidence.verify import value_reading

    q = "Revenue is expected to be $130.0 billion, plus or minus 3%."
    assert value_reading(q, [130.0, 126.1, 133.9], "USD billion")
    assert value_reading(q, [130.0, 123.5, 136.5], "USD billion") == ""  # 5%, not the declared 3%
    assert value_reading(q, [130.0, 126.0, 134.0], "USD billion") == ""  # not at the decimals written
    assert value_reading("Revenue of $130.0 billion.", [130.0, 126.1, 133.9], "USD billion") == ""


# ---- D-RS-VER-05 1 (FB-VER3-06): the review's synthetic false PASSes, each a test-------------------------------------------
def test_grouped_number_never_splits_into_fields():
    from pipeline.evidence.verify import value_reading

    for q in ("revenue was 1,234,567.", "revenue was 1,234,567.89", "$1,234,567.", "1,234,567%", "sales of 1,234,567, up 5%"):
        assert value_reading(q, [234], "USD") == "", q
        assert value_reading(q, [567], "USD") == "", q
    assert value_reading("revenue was 1,234,567t", [1], "USD") == ""
    assert value_reading("revenue was 1,234,567.", [1234567], "USD")
    assert value_reading("186000000000,8000000000000,2.5265,37000.0", [2.5265], "USD")  # a real delimited row still reads


def test_a_dash_spaced_on_the_left_only_is_a_sign():
    from pipeline.evidence.verify import explicit_ranges, value_reading

    q = "Operating income 12.3 -5.2 8.1"
    assert value_reading(q, [-5.2], "USD") and value_reading(q, [5.2], "USD") == ""
    assert value_reading("2025 -5%", [-0.05], "fraction") and value_reading("2025 -5%", [0.05], "fraction") == ""
    assert not explicit_ranges(q)
    for q, v in (("5-10%", 0.10), ("5 - 10", 10), ("5–10", 10), ("5 – 10", 10), ("780k–1.50M", 1.5e6)):
        assert value_reading(q, [v], "fraction" if "%" in q else "x"), q  # range dashes carry no sign
    # D-RS-VR-01 1: an en dash follows the hyphen's rule; spaced on the left only it is a sign (was: a range, FB-VER4-02)
    assert value_reading("5 –10", [-10], "x") and value_reading("5 –10", [10], "x") == ""
    assert value_reading("a change of -5%", [-0.05], "fraction")


def test_count_noun_guard_on_number_words():
    from pipeline.evidence.verify import value_reading

    for q, v in (
        ("ASML is one of the largest suppliers", 1),
        ("no one knows", 1),
        ("some one said", 1),
        ("someone said", 1),
        ("the one that ships", 1),
        ("in the first half of 2025", 0.5),
        ("in the second half", 0.5),
        ("three quarters of 2025", 3),
        ("three quarters of 2025", 0.75),
        ("a half-year result", 0.5),
        ("a one-off charge", 1),
    ):
        assert value_reading(q, [v], "x") == "", (q, v)
    for q, v in (("one supplier", 1), ("half of its revenue", 0.5), ("three suppliers", 3), ("three quarters of it", 0.75), ("tenfold", 10)):
        assert value_reading(q, [v], "x"), (q, v)


def test_following_scale_binds_to_its_number():
    from pipeline.evidence.verify import value_reading

    assert value_reading("2.3 GW", [2.3], "MW") == "" and value_reading("2.3 GW", [2300], "MW")
    assert value_reading("2.3GW", [2300], "MW") and value_reading("5 TWh", [5000], "GWh") and value_reading("2.3 GW", [2.3e9], "W")
    for q in ("3 to 5 billion", "3-5 billion", "between 3 and 5 billion", "3–5bn"):
        assert value_reading(q, [3], "USD") == "", q
        assert value_reading(q, [3e9, 5e9], "USD"), q
    assert value_reading("between 290,000 and 1.6 million", [290000, 1.6e6], "x")  # a larger first end keeps its own scale
    assert value_reading("between 290,000 and 1.6 million", [2.9e11], "x") == ""
    for q, v in (("5 MM", 5e6), ("5 Mio.", 5e6), ("5 miljoen", 5e6), ("5 miljard", 5e9), ("5 Mrd.", 5e9), ("$5m", 5e6), ("5 crore", 5e7)):
        assert value_reading(q, [5], "x") == "", q
        assert value_reading(q, [v], "x"), q
    for q in ("5m", "5兆円"):  # ambiguous scales: refused, never x1
        assert value_reading(q, [5], "x") == "", q
    assert value_reading("5 mm", [5], "mm") and value_reading("5m", [5], "m")  # millimetres, metres
    for q, v in (("$3 billion", 3e9), ("45k", 45e3), ("5 bn", 5e9), ("10亿元", 1e9)):
        assert value_reading(q, [v], "x"), q


def test_band_decimals_from_p_rounded_half_up():
    from pipeline.evidence.verify import value_reading

    assert value_reading("100 ± 2.5%", [100, 97.5, 102.5], "x")
    assert value_reading("100 ± 2.5%", [100, 98, 102], "x") == ""
    assert value_reading("40,000 plus or minus 10%", [40000, 36000, 44000], "x")
    assert value_reading("2.5 ± 10%", [2.5, 2.3, 2.8], "x")  # 2.25 -> 2.3 half up (half-even: 2.2)
    assert value_reading("2.5 ± 10%", [2.5, 2.2, 2.8], "x") == ""


def test_a_change_or_a_label_is_not_a_range():
    from pipeline.evidence.verify import value_reading

    for q in ("up from 10 to 50", "revenue rose sharply from 10 to 50", "Table 10-50", "see pp. 10-50"):
        assert value_reading(q, [30, 10, 50], "x") == "", q
    for q in ("ranging from 10 to 50", "between 10 and 50", "10 to 50", "10–50"):
        assert value_reading(q, [30, 10, 50], "x"), q


# ---- D-RS-VER-05 2 (FB-VER3-07): a later line never masks a genuine failure ----------------------------------------------------
def test_later_line_does_not_mask_a_failure():
    from pipeline.evidence.inforce import clears_failure

    E = _E(dict(eid="A"), dict(eid="B"))
    E.loc[1, "legacy_fields"] = json.dumps({"claim_id": "B", "supersedes": "A2"})
    dA, dB = row_digest(E.iloc[0]), row_digest(E.iloc[1])
    fail = _line("A", dA, "failed verification", decision="D-RS-VER-02")
    for later in (
        _line("A", dA, "unverified"),  # a plain mechanical line
        _line("A", dA, "unverified", decision="D-RS-VER-04", reason="unresolved: x"),
        _line("A", dA, "unverified", decision="D-RS-VER-04", reason="artefact (superseded; D-RS-VER-03)"),  # in force
        _line("A", dA, "unverified", decision="D-RS-VER-01", reason="re-attach: x"),
    ):  # not a classification
        assert status_in_force(E, pd.DataFrame([fail, later]))["A"] == "failed verification", later
    for later in (_line("A", dA, "verified"), _line("A", dA, "unverified", decision="D-RS-VER-04", reason="re-attach: x")):
        assert status_in_force(E, pd.DataFrame([fail, later]))["A"] == later["status"], later
    assert clears_failure("unverified", "D-RS-VER-04", "artefact (superseded; D-RS-VER-03)", True)
    assert not clears_failure("unverified", "D-RS-VER-04", "artefact (superseded; D-RS-VER-03)", False)


def test_ingest_corpus_check_reads_pdftotext_layout(tmp_path, monkeypatch):
    # D-RS-VER-04a 4: ingest's corpus check also accepts the quote in pdftotext -layout of the same file
    import subprocess
    from pipeline.evidence import ingest

    f = tmp_path / "x.pdf"
    f.write_bytes(b"%PDF-1.4 fake")
    monkeypatch.setattr(ingest, "Path", ingest.Path)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/pdftotext")
    page = "Post-sales other   99,092   29,594\n   (note) 2\n"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: type("R", (), {"stdout": ("cover\f" + page).encode()})())
    assert ingest.layout_found("Post-sales other 99,092 29,594", f)
    assert not ingest.layout_found("Post-sales other 99,092 29,595", f)
    g = tmp_path / "y.html"
    g.write_bytes(b"<html>Post-sales other 99,092 29,594</html>")
    assert not ingest.layout_found("Post-sales other 99,092 29,594", g)  # PDFs only


def test_no_forged_status_line():
    # D-RS-VER-04 4d, -05 2 (FB-VER3-07): every status change the results table makes is re-run, in both directions:
    # - every row read 'verified' over its own 'unverified' (in force or superseded): Verifier.check passes, else the
    #   D-RS-VER-02 classification (a corrected locator, a declared precision) gives 'verified';
    # - every in-force row read 'failed verification': the classification finds it genuine;
    # - every row whose 'failed verification' line a later line cleared: the classification gives that line's class
    #   (re-attach / re-capture), or the row is superseded and the line is the superseded-artefact line.
    from pipeline.evidence.inforce import CLEARING_CLASSES, FAILED_VERIFICATION, consistent_line, status_in_force, steps
    from pipeline.evidence.verify import DEFAULT_RAW_ROOTS, DEFAULT_STORE, RESULTS, Copies, Verifier, load_evidence, load_results, row_digest
    from pipeline.evidence.verify_genuine import classify

    if not DEFAULT_STORE.exists():
        pytest.skip("capture store not present")
    E = load_evidence()
    R = load_results(RESULTS)
    st = status_in_force(E, R)
    sup = steps(E)
    own = dict(zip(E.evidence_id, E.verification_status))
    Ei = E.set_index("evidence_id", drop=False)
    dig = {i: row_digest(Ei.loc[i]) for i in Ei.index if own.get(i) == "unverified"}
    history: dict[str, list] = {}
    for ln in R.itertuples():
        if dig.get(ln.evidence_id) == ln.row_sha256 and consistent_line(ln.result, ln.status, ln.verifier, ln.copy_sha256, ln.decision):
            history.setdefault(ln.evidence_id, []).append(ln)
    lifted = [i for i, s in st.items() if s == "verified" and own.get(i) == "unverified"]
    failed = [i for i, s in st.items() if s == FAILED_VERIFICATION and own.get(i) == "unverified" and not sup.get(i)]
    cleared = [i for i, h in history.items() if st[i] == "unverified" and any(x.status == FAILED_VERIFICATION for x in h)]
    assert lifted and failed and cleared
    v = Verifier(Copies(DEFAULT_STORE, DEFAULT_RAW_ROOTS))
    bad = []
    for i in lifted:
        r = Ei.loc[i]
        res = v.check(r)
        if res["row_sha256"] != row_digest(r):
            bad.append((i, "digest", ""))
        elif res["result"] != PASS:
            g, _ = classify(v, r, None)
            if g["status"] != "verified":
                bad.append((i, "lifted to verified: " + g["klass"], g["reason"][:120]))
    for i in failed:
        g, _ = classify(v, Ei.loc[i], None)
        if g["status"] != FAILED_VERIFICATION:
            bad.append((i, "read failed verification: " + g["klass"], g["reason"][:120]))
    for i in cleared:
        last = history[i][-1]
        if last.reason.startswith(CLEARING_CLASSES):
            g, _ = classify(v, Ei.loc[i], None)
            if not last.reason.startswith(g["klass"]):
                bad.append((i, f"failure cleared as {last.reason[:20]}: {g['klass']}", g["reason"][:120]))
        elif not (sup.get(i) and last.reason.startswith("artefact (superseded")):
            bad.append((i, "failure cleared by " + last.reason[:40], ""))
    assert not bad, bad[:10]


# ---- D-RS-EOL-01b 2 (low): a stray quote in an unquoted field does not flip the quote state -------------------------------
_STRAY = b'evidence_id,reason\r\nA,b"c\r\nB,"x\r\ny"\r\n'


def test_eol_stray_quote_content_crlf_change_fails_closed():
    from pipeline.evidence.eol import is_append_only, record_ends_to_lf

    assert record_ends_to_lf(_STRAY) == b'evidence_id,reason\nA,b"c\nB,"x\r\ny"\n'  # B's content CRLF kept
    assert is_append_only(_STRAY, b'evidence_id,reason\nA,b"c\nB,"x\r\ny"\nC,z\n')
    assert not is_append_only(_STRAY, b'evidence_id,reason\nA,b"c\nB,"x\ny"\n')  # content CRLF -> LF: caught
    # two balancing stray quotes: the old toggle-on-every-quote scan read B's content CRLF as a record end and passed this
    two = b'h\r\nA,b"c\r\nB,"x\r\ny"\r\nC,d"e\r\n'
    assert not is_append_only(two, b'h\r\nA,b"c\r\nB,"x\ny"\r\nC,d"e\r\n')


@pytest.mark.parametrize("data", [_STRAY, _OLD, b'a,b\r\n"q""\r\n",x"y\r\n"",z\r\n', b'a\r\n"\r"\r\n'])
def test_eol_classify_agrees_with_csv_reader(data):
    import csv
    import io
    from pipeline.evidence.eol import classify

    k = classify(data)
    in_fields = sum(f.count("\r") for rec in csv.reader(io.StringIO(data.decode(), newline="")) for f in rec)
    assert k["field_crlf"] + k["field_lone_cr"] == in_fields


# ---- D-RS-VR-01: en dash, shared scale, number words (post-freeze item 5) ------------------------------------------------------
def test_vr_en_dash_range_and_sign():
    from pipeline.evidence.verify import explicit_ranges, value_reading

    assert value_reading("12.3 –5.2 8.1", [-5.2], "USD") and value_reading("12.3 —5.2 8.1", [-5.2], "USD")
    assert value_reading("2025 –5%", [-0.05], "fraction") and value_reading("a change of –5%", [-0.05], "fraction")
    assert value_reading("5–10", [5, 10], "x") and value_reading("5 – 10", [10], "x")
    assert value_reading("约130万—140万卡", [1.35e6, 1.3e6, 1.4e6], "chip")  # CJK scale on both ends; midpoint
    q = "increase from approximately 70,000 wafers in 2025 to 130,000–140,000 wafers by the end of 2026"
    assert "130,000–140,000" in explicit_ranges(q)  # its first end was used by 'to'
    assert value_reading(q, [135000, 130000, 140000], "wafers per month")


def test_vr_en_dash_negatives_still_fail():
    from pipeline.evidence.verify import value_reading

    for q, vs, unit in (
        ("12.3 –5.2 8.1", [5.2], "USD"),
        ("12.3 —5.2 8.1", [5.2], "USD"),
        ("2025 –5%", [0.05], "fraction"),
        ("Q1 5.2 –12.3", [8.75, 5.2, 12.3], "x"),
        ("5–10", [7], "x"),
        ("5–10", [-10], "x"),
        ("约130万—140万卡", [1.36e6, 1.3e6, 1.4e6], "chip"),
        ("130万—140万", [140], "x"),
    ):
        assert value_reading(q, vs, unit) == "", (q, vs)


def test_vr_shared_scale_over_a_list():
    # the list rule (D-RS-VR-01 2a) was removed by D-RS-VR-01b 2 (it lifted no real quote; FB-VR-06): CJK sharing only
    from pipeline.evidence.verify import value_reading

    assert value_reading("2026 年昇腾芯片总出货量上修至115–120 万颗", [1.175e6, 1.15e6, 1.2e6], "chip")  # a CJK scale after the range
    assert value_reading("新增月产 10 万片", [1e5], "wafers")  # a CJK scale after one space


def test_vr_shared_scale_negatives_still_fail():
    from pipeline.evidence.verify import value_reading

    for q, vs in (
        ("3%, 5 and 7 billion", [5e9]),
        ("3%, 5 and 7 billion", [0.03e9]),
        ("in 2023, 5 and 7 billion", [5e9]),
        ("300,000, 5 and 7 billion", [5e9]),
        ("3 units, 5 and 7 billion", [3e9]),
        ("3 units, 5 and 7 billion", [5e9]),
        ("3 and 7 billion", [3e9]),  # ('3, 5 and 7 billion' for 3 at x1: dropped with rule 2a, D-RS-VR-01b 2)
        ("2,000, 3,000 and 4,000 million", [2e9]),
        ("新增月产 10 万片", [10]),
    ):
        assert value_reading(q, vs, "USD" if "$" in q or "billion" in q or "million" in q else "x") == "", (q, vs)


def test_vr_number_words_table():
    from pipeline.evidence.verify import value_reading

    for q, v in (
        ("cuts it by only about a fifth, because", 0.2),
        ("a fifth of magnet demand", 0.2),
        ("two fifths of sales", 0.4),
        ("one tenth of output", 0.1),
        ("three tenths of it", 0.3),
        ("about three-fourths of bids", 0.75),
        ("whittled that down to less than one third", 0.33),
        ("less than one third", 0.333),
        ("two thirds of capex", 0.67),
        ("two-thirds of their required supply", 0.667),
        ("over three dozen chokepoint items", 36),
        ("a dozen tools", 12),
        ("typically one or two times a week", 1),
        ("in three to five years", 3),
    ):
        assert value_reading(q, [v], "share" if v < 1 else "x"), (q, v)


def test_vr_number_words_negatives_still_fail():
    from pipeline.evidence.verify import value_reading

    for q, v in (
        ("two suppliers", 3),
        ("three suppliers", 2),
        ("one third", 0.3),
        ("two thirds", 0.66),
        ("one third", 0.34),
        ("a fifth generation tool", 0.2),
        ("its stake in a fifth.", 0.2),
        ("in the fifth year", 0.2),
        ("three dozen items", 3),
        ("three dozen items", 12),
        ("a third party", 0.33),
        ("one or two of the", 1),
        ("no one or two people", 1),
        ("a tenth anniversary", 0.1),
    ):
        assert value_reading(q, [v], "x") == "", (q, v)


def test_vr_unit_written_as_100_million_is_yi():
    """D-RS-VR-01a: a currency unit '100 million' / '100m' reads as 亿 (1e8), '10k' as 万 (1e4)."""
    from pipeline.evidence.verify import unit_scale, value_reading

    assert unit_scale("CNY 100 million") == 1e8 and unit_scale("RMB 100m (亿元)") == 1e8 and unit_scale("USD 100 mn") == 1e8
    assert unit_scale("RMB 10k (万元)") == 1e4 and unit_scale("KRW 100 million (억 원)") == 1e8
    assert unit_scale("TC bonders per 10k DRAM wafer starts/month") == 1.0 and unit_scale("100m sprint") == 1.0
    assert value_reading("市场规模达到约 30 亿元", [30], "RMB 100 million")
    assert value_reading("市场规模达到约 30 亿元", [3000], "RMB 100 million") == ""


# ---- D-RS-VR-01b: the VERRES check (FB-VR-04 / -06 / -08) and the bound words ------------------------------------------------
def test_vr01b_unit_scale_anchored():
    from pipeline.evidence.verify import unit_scale

    assert unit_scale("USD 1,100 million") == 1e6 and unit_scale("USD million; 100 mn cap") == 1e6
    assert unit_scale("USD per 100m tokens") != 1e8 and unit_scale("USD per 10k wafers") != 1e4
    for u in ("CNY 100 million", "CNY 100m (亿元)", "RMB 100m (亿元) per year", "100m USD", "USD 100 mn", "TWD 100 million", "KRW 100 million (억 원)"):
        assert unit_scale(u) == 1e8, u
    for u in ("RMB 10k", "10k RMB (万元)", "tools (units); RMB 10k"):
        assert unit_scale(u) == 1e4, u


def test_vr01b_list_rule_removed():
    from pipeline.evidence.verify import value_reading

    assert value_reading("on May 3, 5 and 7 billion shares", [3e9], "shares") == ""
    assert value_reading("Tables 2, 3 and 5 million", [2e6], "x") == ""
    assert value_reading("$3, 5 and 7 billion", [3e9], "USD") == ""


def test_vr01b_number_word_negatives():
    from pipeline.evidence.verify import value_reading

    for q, v in (("half a dozen tools", 12), ("moved to a fifth.", 0.2), ("sold to a third.", 0.33), ("one fourth of July", 0.25)):
        assert value_reading(q, [v], "x") == "", (q, v)
    assert value_reading("a dozen tools", [12], "x") and value_reading("cuts it by about a fifth,", [0.2], "share")


# ---- D-RS-VR-01c: the bound rule withdrawn (its test with it); FB-VR-18 month guard and 'half a dozen' -------------------------
def test_vr01c_month_guard_whole_word_date_only():
    from pipeline.evidence.verify import value_reading

    for q, v in (
        ("a fifth of marginal output", 0.2),
        ("a fifth of May output", 0.2),
        ("a tenth of Marchetti's sales", 0.1),
        ("a fifth of market demand", 0.2),
        ("a fifth of novel designs", 0.2),
    ):
        assert value_reading(q, [v], "share"), (q, v)
    for q, v in (("one fourth of July", 0.25), ("one fourth of July.", 0.25), ("a tenth of May 2025", 0.1), ("a fifth of Jan. 3", 0.2)):
        assert value_reading(q, [v], "share") == "", (q, v)


def test_vr01c_half_a_dozen_normalised():
    from pipeline.evidence.verify import value_reading

    for q in ("half a dozen tools", "half-a-dozen tools", "half  a dozen tools", "Half - a dozen tools"):
        assert value_reading(q, [12], "tools") == "", q
    assert value_reading("a  dozen tools", [12], "tools") and value_reading("three-dozen tools", [36], "tools")


def test_vr01c_bound_phrases_read_as_before():
    # D-RS-VR-01c 1: digits and words after a bound phrase read alike, as before 01b (the policy is an open item)
    from pipeline.evidence.verify import value_reading

    assert value_reading("whittled that down to less than one third", [0.33], "share")
    assert value_reading("has risen more than tenfold", [10], "dimensionless")
    assert value_reading("has risen more than 10 times", [10], "dimensionless")


# ---- D-RS-VRM-01a (FB-VRM-01 / 02): DAGs built with commit-tree ------------------------------------------------------------------
def _dag(tmp_path, spec):
    """spec: [(name, [parent names], rows or None)] in order; rows -> v.csv = header + one record per row (CRLF ends). Returns
    (repo, {name: sha}). A commit with rows None holds no v.csv; every commit also holds a file naming it (trees differ)."""
    import subprocess

    r = tmp_path / "dag"
    r.mkdir()

    def git(*a, data=None):
        return subprocess.run(["git", "-C", str(r), *a], input=data, capture_output=True, check=True).stdout.decode().strip()

    git("init", "-q")
    sha = {}
    for name, parents, rows in spec:
        ents = [f"100644 blob {git('hash-object', '-w', '--stdin', data=name.encode())}\tname"]
        if rows is not None:
            body = _H + b"".join(f"{x},{x}\r\n".encode() for x in rows)
            ents.append(f"100644 blob {git('hash-object', '-w', '--stdin', data=body)}\tv.csv")
        tree = git("mktree", data=("\n".join(ents) + "\n").encode())
        args = [a for p in parents for a in ("-p", sha[p])]
        sha[name] = subprocess.run(
            ["git", "-C", str(r), "-c", "user.name=t", "-c", "user.email=t@example.org", "commit-tree", tree, *args, "-m", name],
            capture_output=True,
            check=True,
            text=True,
        ).stdout.strip()
    return r, sha


def _twice(m2):  # (a) side merged, appended to, merged again
    return [
        ("A", [], ["a"]),
        ("c", ["A"], ["a", "c"]),
        ("x", ["A"], ["a", "x"]),
        ("M1", ["c", "x"], ["a", "c", "x"]),
        ("y", ["x"], ["a", "x", "y"]),
        ("M2", ["M1", "y"], m2),
    ]


def _backmerge(m):  # (b) side back-merges main, then main merges side
    return [("A", [], ["a"]), ("c", ["A"], ["a", "c"]), ("x", ["A"], ["a", "x"]), ("S", ["x", "c"], ["a", "x", "c"]), ("M", ["c", "S"], m)]


def _octopus(m):  # (c) octopus, P3 descends from P2
    return [("A", [], ["a"]), ("c", ["A"], ["a", "c"]), ("x", ["A"], ["a", "x"]), ("y", ["x"], ["a", "x", "y"]), ("M", ["c", "x", "y"], m)]


def _crisscross(m):  # (d) two merge bases whose files differ (a+c and a)
    return [
        ("A", [], ["a"]),
        ("m1", ["A"], ["a", "c"]),
        ("s1", ["A"], ["a"]),
        ("X", ["m1", "s1"], ["a", "c"]),
        ("Y", ["s1", "m1"], ["a", "c"]),
        ("P", ["X"], ["a", "c", "p"]),
        ("Q", ["Y"], ["a", "c", "q"]),
        ("M", ["P", "Q"], m),
    ]


@pytest.mark.parametrize(
    "spec",
    [
        _twice(["a", "c", "x", "y"]),
        _backmerge(["a", "c", "x"]),
        _octopus(["a", "c", "x", "y"]),
        _crisscross(["a", "c", "p", "q"]),
        _crisscross(["a", "c", "p", "q", "z"]),
    ],
    ids=["merged_twice", "back_merge", "octopus_p3_from_p2", "criss_cross", "criss_cross_then_append"],
)
def test_merge_aware_legitimate_histories_pass(tmp_path, spec):
    from pipeline.evidence.eol import history_violations

    r, sha = _dag(tmp_path, spec)
    assert history_violations(r, "v.csv", sha[spec[-1][0]]) == []


@pytest.mark.parametrize(
    "spec",
    [
        _twice(["a", "c", "x"]),  # y dropped in the second merge
        _twice(["a", "c", "x", "x", "y"]),  # x counted twice
        _twice(["a", "c", "y", "x"]),  # side rows reordered
        _twice(["a", "x", "y"]),  # P1's row c dropped (merge took only P2)
        _backmerge(["a", "x", "c"]),  # P1's order broken (P2's file taken)
        _backmerge(["a", "c"]),  # x dropped
        _octopus(["a", "c", "x"]),  # P3's row dropped
        _octopus(["a", "c", "y", "x"]),  # P3's row before P2's
        _octopus(["a", "c", "x", "Y"]),  # P3's row edited
        _octopus(["a", "z", "c", "x", "y"]),  # evil merge inserting a row inside P1's part
        _octopus(["A", "c", "x", "y"]),  # base row edited in the merge
        _crisscross(["a", "c", "p"]),  # q dropped
        _crisscross(["a", "c", "q", "p"]),  # P2 before P1
        _crisscross(["a", "c", "p", "Q"]),  # q edited
        [("A", [], ["a"]), ("c", ["A"], ["a", "c"]), ("d", ["A"], ["a", "c"]), ("M", ["c", "d"], ["a", "C"])],  # P2 == P1, merge edits
        [("A", [], ["a"]), ("B", [], ["b"]), ("M", ["A", "B"], ["a", "b"])],  # unrelated histories
    ],
    ids=[
        "twice_dropped",
        "twice_double",
        "twice_reordered",
        "twice_only_p2",
        "back_p2_file",
        "back_dropped",
        "oct_dropped",
        "oct_misplaced",
        "oct_edited",
        "oct_evil_insert",
        "oct_base_edited",
        "cc_dropped",
        "cc_p2_first",
        "cc_edited",
        "same_blob_edit",
        "unrelated",
    ],
)
def test_merge_aware_dag_corruptions_fail(tmp_path, spec):
    from pipeline.evidence.eol import history_violations

    r, sha = _dag(tmp_path, spec)
    assert history_violations(r, "v.csv", sha[spec[-1][0]])


def test_records_split_outside_quotes_only():
    from pipeline.evidence.eol import records

    d = b'h,q\nA,"two\nlines"\nB,"x""\ny"\nC,plain\nD,"trunc'
    assert records(d) == [b"h,q\n", b'A,"two\nlines"\n', b'B,"x""\ny"\n', b"C,plain\n", b'D,"trunc']
    assert b"".join(records(_OLD)) == _OLD
