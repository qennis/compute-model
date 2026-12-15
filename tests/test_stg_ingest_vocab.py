"""D-RS-STG-01: evkit's external-capture import, the provenance value "vendor" and the unit vocabulary additions."""

from __future__ import annotations

import hashlib

import pydantic
import pytest


def test_external_capture_keeps_the_original_hash_and_date(tmp_path):
    from pipeline.evkit.capture import Store, external_capture

    store = Store(tmp_path / "store")
    f = tmp_path / "abc.html"
    f.write_bytes(b"<html><body>The overlay drift is 13 nm without control.</body></html>")
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    cap = external_capture(store, f, "https://example.org/paper", sha, "2026-12-06T14:38:30-0500", "curl", content_type="text/html")
    assert cap.payload_sha256 == sha
    assert cap.fetched_at == "2026-12-06T14:38:30-0500"  # the capturer's time, not the import's
    assert cap.tier == "import" and cap.tool == "external capture (curl)" and cap.payload_kind == "external"
    assert "imported_at" in cap.extra
    assert store.verify_problem(store.load(cap.capture_id)) == ""  # intact: hash, content address, index chain, WARC


def test_external_capture_refuses_a_wrong_hash_an_empty_file_and_an_error_page(tmp_path):
    from pipeline.evkit.capture import Store, external_capture

    store = Store(tmp_path / "store")
    f = tmp_path / "a.html"
    f.write_bytes(b"<html>page</html>")
    with pytest.raises(ValueError, match="differs"):
        external_capture(store, f, "https://example.org/a", "0" * 64, "2026-12-06", "curl")
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="HTTP 403"):
        external_capture(store, f, "https://example.org/a", sha, "2026-12-06", "curl", http_status=403)
    with pytest.raises(ValueError, match="retrieval time"):
        external_capture(store, f, "https://example.org/a", sha, "", "curl")
    e = tmp_path / "e.html"
    e.write_bytes(b"")
    with pytest.raises(ValueError, match="empty"):
        external_capture(store, e, "https://example.org/e", hashlib.sha256(b"").hexdigest(), "2026-12-06", "curl")


def test_vendor_is_a_provenance_value_everywhere():
    from pipeline.evidence.ingest import Claim
    from pipeline.evidence.normalize import classify_provenance
    from pipeline.evidence.schema import PROVENANCE

    assert "vendor" in PROVENANCE
    assert Claim(claim_id="X-1", quantity="q", grade="A", url="https://www.cymer.com/x.pdf", quote="q", provenance="vendor").provenance == "vendor"
    assert classify_provenance("vendor", "patent", "https://patents.google.com/patent/US1") == "vendor"
    # never inferred: an unlabelled ASML patent stays as before (official by domain)
    assert classify_provenance("", "patent", "https://patents.google.com/patent/US1") == "official"
    with pytest.raises(pydantic.ValidationError):  # RCB-14: the model's own validation error, not any exception
        Claim(claim_id="X-2", quantity="q", grade="A", provenance="vendr")


@pytest.mark.parametrize(
    "text,expr,dim",
    [
        ("pp", "percentage_point", "[percentage_point]"),  # not pint's typographic point (a length)
        ("percentage points", "percentage_point", "[percentage_point]"),
        ("fm", "femtometer", "[length]"),
        ("index", "index_point", "[index_point]"),  # an index is not a count
        ("per week", "1/week", "1 / [time]"),
        ("units (systems)", "tool", "[tool]"),
    ],
)
def test_unit_vocabulary_keeps_the_quantity(text, expr, dim):
    from pipeline.evidence.units import dimensionality, evidence_unit

    got, ok = evidence_unit(text)
    assert ok and got == expr
    assert dimensionality(got) == dim
    assert dimensionality(evidence_unit("percent")[0]) != dimensionality(evidence_unit("pp")[0])


def test_json_quote_reads_records_in_evkits_flattened_form():
    """D-RS-STG-01d: a raw-JSON quote becomes the record's fields as evkit flattens them, one unbroken run; no record, no quote."""
    import json as _json

    from pipeline.restructure.stg_ingest import _flat, json_quote

    payload = _json.dumps(
        {
            "items": [
                {"hsSgn": "854232", "cntyNm": "HK", "flag": None, "expUsdAmt": "  9"},
                {"hsSgn": "854232", "cntyNm": "CN", "flag": None, "expUsdAmt": "  2,085,275"},
            ]
        }
    ).encode()
    text = "\n".join(f"{p}: {'None' if v is None else v}" for p, v in _flat(_json.loads(payload)))
    q = json_quote(payload, '"hsSgn":"854232","cntyNm":"CN"...,"expUsdAmt":"2,085,275"', text)
    assert q == "$.items[1].hsSgn: 854232 $.items[1].cntyNm: CN $.items[1].flag: None $.items[1].expUsdAmt:   2,085,275"  # verbatim (padding kept)
    assert json_quote(payload, '"hsSgn":"854232","cntyNm":"JP"', text) == ""
    assert json_quote(b"not json", '"a":"b"', text) == ""


def test_a_derivation_citing_a_row_with_no_capture_is_refused():
    """D-RS-STG-02 5 (SG-F02): verification_status 'unverified: no capture' is machine-readable, and the derivation gate refuses a
    derivation citing such a row; the same derivation on a row with a capture passes the gate."""
    import pandas as _pd
    import pytest

    from pipeline.derivations.generate import evaluate
    from pipeline.derivations.methods import Context
    from pipeline.evidence.schema import NO_CAPTURE

    rows = _pd.DataFrame([dict(param_id="p1", name="x.y", context="other")])
    der = _pd.DataFrame([dict(param_id="p1", function="pipeline.derivations.methods:no_such_function", evidence_ids="E1", args="")])
    flagged = Context(evidence={"E1": dict(fields={}, grade="A", verification_status=NO_CAPTURE, depends_on="")})
    with pytest.raises(ValueError, match="no capture"):
        evaluate(rows, der, flagged)
    ok = Context(evidence={"E1": dict(fields={}, grade="A", verification_status="unverified", depends_on="")})
    with pytest.raises(Exception) as e:  # past the gate: fails only on the made-up function
        evaluate(rows, der, ok)
    assert "no capture" not in str(e.value)


def test_the_ingest_accepts_the_no_capture_flag_and_keeps_it():
    """D-RS-STG-02 5: the ingest's verifier_status vocabulary has the registered flag, and normalize_status keeps it as written."""
    from pipeline.evidence.ingest import Claim
    from pipeline.evidence.normalize import normalize_status
    from pipeline.evidence.schema import NO_CAPTURE

    c = Claim(claim_id="X-1", quantity="q", value="1", unit="units (systems)", source_title="t", grade="C", verifier_status=NO_CAPTURE)
    assert normalize_status(c.verifier_status) == NO_CAPTURE


def _gate_ctx(**over):
    from pipeline.derivations.methods import Context
    from pipeline.evidence.schema import NO_CAPTURE

    ev = {
        "X": dict(fields={}, grade="A", verification_status="unverified", depends_on=""),
        "X-l1": dict(fields={"supersedes": "X"}, grade="A", verification_status=NO_CAPTURE, depends_on="X"),
        "Y": dict(fields={}, grade="B", verification_status="unverified", depends_on="X"),
        "Z": dict(fields={}, grade="B", verification_status="unverified", depends_on=""),
    }
    ev.update(over)
    return Context(evidence=ev)


def _gate(ctx, cited):
    from pipeline.derivations.generate import no_capture_gate

    no_capture_gate("p1", cited, ctx, {})


def test_the_no_capture_gate_resolves_supersession_follows_depends_on_and_fails_closed():
    """D-RS-STG-02b 1 (SG-R2-C01): refused when citing the flagged row, its superseded original, or a row that depends on the
    original; passes an unrelated row; refuses a Context entry without verification_status."""
    import pytest

    for cited in (["X-l1"], ["X"], ["Y"]):
        with pytest.raises(ValueError, match="no capture"):
            _gate(_gate_ctx(), cited)
    _gate(_gate_ctx(), ["Z"])
    with pytest.raises(ValueError, match="fails closed"):
        _gate(_gate_ctx(Z=dict(fields={}, grade="B", depends_on="")), ["Z"])


def test_one_in_force_rule_for_grading_proposals_relocate_and_the_census_rule(tmp_path):
    """D-RS-STG-02b 2 (SG-R2-F02): a chain A -> A-l1 -> A-l2 and a split S -> S-l1, S-l1b read the same in the shared rule, the
    census rule's successors, relocate's superseded_by and proposals' adopted check; a superseded id grades at the weakest of its
    in-force set, a cited part of a split at its own grade."""
    import json as _json

    import pandas as _pd

    from pipeline.derivations.grades import grade_of
    from pipeline.evidence.inforce import grades_in_force, in_force, read_in_force, steps
    from pipeline.evkit import relocate
    from pipeline.validation import census_rule

    rows = [("A", "", "B"), ("A-l1", "A", "B"), ("A-l2", "A-l1", "C"), ("S", "", "B"), ("S-l1", "S", "C"), ("S-l1b", "S", "D")]
    E = _pd.DataFrame(
        [
            dict(
                evidence_id=i,
                collection="QA",
                grade=g,
                quote="q " + i,
                source_id="S-x",
                value="",
                low="",
                high="",
                legacy_fields=_json.dumps({"supersedes": s} if s else {}),
            )
            for i, s, g in rows
        ]
    )
    want = {"A": ["A-l2"], "A-l1": ["A-l2"], "S": ["S-l1", "S-l1b"]}
    assert in_force(E) == want
    assert census_rule.successors(E) == want
    assert census_rule.supersession(E)["S"][0] == "S-l1" and census_rule.supersession(E)["A"][0] == "A-l2"
    (tmp_path / "evidence" / "tables").mkdir(parents=True)
    (tmp_path / "raw" / "manifests").mkdir(parents=True)
    E.assign(depends_on="").to_csv(tmp_path / "evidence" / "tables" / "evidence.csv", index=False)
    _pd.DataFrame([dict(source_id="S-x", archive_path="", content_type="")]).to_csv(tmp_path / "raw" / "manifests" / "sources.csv", index=False)
    R = relocate.rows(tmp_path).set_index("evidence_id")
    assert {k: R.loc[k, "superseded_by"].split(";") for k in want} == want and R.loc["S-l1b", "superseded_by"] == ""
    st = steps(E)
    assert read_in_force("S", ["S-l1b"], st) and read_in_force("A", ["A-l2"], st) and not read_in_force("A", ["S-l1"], st)
    g = grades_in_force(dict(zip(E.evidence_id, E.grade)), st)
    assert g["A"] == "C" and g["S"] == "D" and g["S-l1"] == "C"
    assert grade_of("transformation", "S", g, "") == "D" and grade_of("transformation", "S-l1", g, "") == "C"


def test_keep_superseded_labels_takes_the_superseded_rows_labels_or_an_earlier_rows_on_the_chain():
    """D-RS-STG-02b 5 (SG-R2-H02): with --keep-superseded-labels a superseding row keeps collection, extractor, verifier and the
    legacy corpus_sha256 / stg_* fields of the row it supersedes, or of labels_from on the same chain; a row off the chain is refused."""
    import json as _json

    import pandas as _pd
    import pytest

    from pipeline.evidence.ingest import inherited_labels
    from pipeline.evidence.normalize import normalize_status

    E = _pd.DataFrame(
        [
            dict(evidence_id="R-1", collection="RHBM2", extractor="lane R", verifier="V", legacy_fields=_json.dumps({"corpus_sha256": "ab"})),
            dict(evidence_id="R-1-l1", collection="QS", extractor="lane S", verifier="", legacy_fields=_json.dumps({"supersedes": "R-1"})),
            dict(evidence_id="O-1", collection="X", extractor="x", verifier="", legacy_fields="{}"),
        ]
    )
    cols, extra = inherited_labels("R-1-l1", "R-1", E, "lane S r3", "QS")
    assert cols == dict(collection="RHBM2", extractor="lane R", verifier="V")
    assert extra["corpus_sha256"] == "ab" and extra["amended_by"] == "lane S r3" and extra["labels_from"] == "R-1"
    assert inherited_labels("R-1-l1", "", E, "e", "QS")[0]["collection"] == "QS"
    with pytest.raises(ValueError, match="not on the supersession chain"):
        inherited_labels("R-1-l1", "O-1", E, "e", "QS")
    assert normalize_status("upheld") == "upheld"


def test_the_hand_attach_check_reads_numbers_exactly():
    """D-RS-STG-02b 3 (SG-R2-D02): the review's altered-number probes fail; the true quote (with an editor's [€]) passes."""
    from pipeline.restructure.stg_round2 import token_check

    page = [("p.30", "one hour of machine downtime can cost up to e72,000 (asml holding n.v., 2014). mtbf is 150 hours, 85 units")]
    assert token_check(page, "one hour of machine downtime can cost up to [€]72,000")[0]
    assert not token_check(page, "can cost up to 2,000")[0]
    assert not token_check(page, "can cost up to 72,001")[0]
    assert not token_check(page, "mtbf is 50 hours")[0]
    assert not token_check(page, "150 hours, 58 units")[0]
    assert token_check(page, "150 hours, 85 units")[0]


def test_a_superseding_row_lifts_a_flag_and_a_still_flagged_row_is_refused():
    """D-RS-STG-02d 2 (SG-R3-C02): the ingest's back-link (depends_on = the superseded id) is not a dependency, and a cited id is
    read in force: once X-l2 (unflagged) supersedes the flagged X-l1, citing X, X-l1, X-l2 or Y (depends on X) passes; W-l1, still
    flagged, is refused, directly, through its original W and through V's depends_on."""
    import pytest

    from pipeline.evidence.schema import NO_CAPTURE

    lifted = _gate_ctx(
        **{
            "X-l2": dict(fields={"supersedes": "X-l1"}, grade="A", verification_status="unverified", depends_on="X-l1"),
            "W": dict(fields={}, grade="A", verification_status="unverified", depends_on=""),
            "W-l1": dict(fields={"supersedes": "W"}, grade="A", verification_status=NO_CAPTURE, depends_on="W"),
            "V": dict(fields={}, grade="B", verification_status="unverified", depends_on="W"),
        }
    )
    for cited in (["X"], ["X-l1"], ["X-l2"], ["Y"]):
        _gate(lifted, cited)
    for cited in (["W"], ["W-l1"], ["V"]):
        with pytest.raises(ValueError, match="no capture"):
            _gate(lifted, cited)


def test_the_gate_fails_closed_on_missing_fields_depends_on_or_a_none_status():
    """D-RS-STG-02d 4 (SG-R3-C03): a Context entry without fields, a reached entry without depends_on, a reached status of None,
    or a dependency not in the Context is refused, each even when nothing is flagged."""
    import pytest

    cases = [
        _gate_ctx(Z=dict(grade="B", verification_status="unverified", depends_on="")),
        _gate_ctx(Z=dict(fields={}, grade="B", verification_status="unverified")),
        _gate_ctx(Z=dict(fields={}, grade="B", verification_status=None, depends_on="")),
        _gate_ctx(Z=dict(fields={}, grade="B", verification_status="unverified", depends_on="NOT-THERE")),
    ]
    for ctx in cases:
        with pytest.raises(ValueError, match="fails closed"):
            _gate(ctx, ["Z"])


def test_the_hand_attach_check_reads_bracketed_numbers_and_whole_tokens_at_the_window_edge():
    """D-RS-STG-02d 1 (SG-R3-D02): numbers in [brackets] are checked (Table 26 probes: 85 -> 58, [60, 80, 100], [1, 2, 3] fail),
    and a number at the window's edge is read whole ('up to 72' on 'up to e72,000'; '5% in 2015' on '2.5% in 2015' fail)."""
    from pipeline.restructure.stg_round2 import token_check

    page = [("p.92", "table 26 arfi china shipments 306 395 514 8 10 13 66 85 111 total")]
    assert token_check(page, "ArFi China shipments [306, 395, 514] [8, 10, 13] [66, 85, 111]")[0]
    for q in ("ArFi China shipments [306, 395, 514] [8, 10, 13] [66, 58, 111]", "ArFi China shipments [60, 80, 100]", "ArFi China shipments [1, 2, 3]"):
        assert not token_check(page, q)[0], q
    edge = [("p", "costs up to e72,000 (asml). growth was 2.5% in 2015")]
    assert not token_check(edge, "cost up to 72")[0]
    assert not token_check(edge, "5% in 2015")[0]
    assert token_check(edge, "up to [€]72,000")[0] and token_check(edge, "2.5% in 2015")[0]


def test_the_ingest_refuses_a_depends_on_on_a_superseded_id_but_not_its_own_back_link():
    """D-RS-STG-02f 3 (SG-R4-D03): a depends_on naming a superseded id is refused; the claim's own supersedes id is not."""
    from pipeline.evidence.ingest import KEPT_LEGACY, superseded_dependencies

    sup = {"A", "B"}
    assert superseded_dependencies("A;C", "", sup) == ["A"]
    assert superseded_dependencies("B; C", "B", sup) == []
    assert superseded_dependencies("C", "", sup) == []
    assert "stg_row" not in KEPT_LEGACY


def test_the_detector_catches_a_possessive_interviewee():
    """D-RS-STG-02f 1(c) (SG-R4-P01): "<word>'s interviewee", "our interviewee" and "my interviewee" name the internal interview;
    a public interview line without a possessive does not."""
    from pipeline.evidence.visibility import _names

    pat = _names(set())
    for t in ("Pseudonymous 30-year veteran (the team's interviewee); opinion.", "as our interviewee put it", "my interviewee said", "Quinn's interviewee"):
        assert pat.search(t), t
    assert not pat.search("a public podcast interview with the CEO")


def test_the_hand_attach_check_matches_whole_numbers_in_the_sentence():
    """D-RS-STG-02f 2 (SG-R4-D03): whole numbers ('150' not in '2150', '1500', 'nxt:2000i'), a leading minus, a space-grouped
    thousand, and the sentence window (an earlier 'it' and an 'h1' far before do not make a quote pass)."""
    from pipeline.restructure.stg_round2 import token_check

    slide = [("p.4", "nxt:2000i 8 november 2018 slidepublic4 reliability (13wk) 150 hours reached in 15 weeks 2150 1500")]
    assert token_check(slide, "150 hours")[0]
    for q in ("2000 hours", "2018 hours", "8 hours", "4 hours", "15 hours", "1500 hours"):
        assert not token_check(slide, q)[0], q
    page = [("html", "it's calculated in h1 2026 from the filings. later text. it brought in €8,193.0 million in 2025, 25.1% of total net sales.")]
    assert token_check(page, "It brought in €8,193.0 million in 2025, 25.1% of total net sales.")[0]
    assert not token_check(page, "It brought in €8,193.0 million in 2025, 1% of total net sales.")[0]
    assert not token_check([("p", "growth of -3% in 2016")], "3% in 2016")[0]
    assert token_check([("p", "growth of -3% in 2016")], "-3% in 2016")[0]
    assert not token_check([("p", "about 72 000 units shipped")], "72 units")[0]


def test_the_gate_refuses_a_row_whose_payload_is_lost():
    """D-RS-PAY-01 3: verification_status 'unverified: payload lost' is refused like 'unverified: no capture': cited directly, through
    the superseded original, and through depends_on; an unrelated row passes; the ingest accepts the status and keeps it."""
    import pytest

    from pipeline.derivations.methods import Context
    from pipeline.evidence.ingest import Claim
    from pipeline.evidence.normalize import normalize_status
    from pipeline.evidence.schema import PAYLOAD_LOST, REFUSED_STATUSES

    assert PAYLOAD_LOST == "unverified: payload lost" and PAYLOAD_LOST in REFUSED_STATUSES
    ctx = _gate_ctx(**{"X-l1": dict(fields={"supersedes": "X"}, grade="A", verification_status=PAYLOAD_LOST, depends_on="X")})
    for cited in (["X-l1"], ["X"], ["Y"]):
        with pytest.raises(ValueError, match="payload lost"):
            _gate(ctx, cited)
    _gate(ctx, ["Z"])
    lifted = Context(evidence={**ctx.evidence, "X-l2": dict(fields={"supersedes": "X-l1"}, grade="A", verification_status="unverified", depends_on="X-l1")})
    _gate(lifted, ["X"])  # a later row with a capture lifts it
    c = Claim(claim_id="X-1", quantity="q", value="1", unit="units (systems)", source_title="t", grade="C", verifier_status=PAYLOAD_LOST)
    assert normalize_status(c.verifier_status) == PAYLOAD_LOST


def test_a_nonevidence_capture_is_never_citable(tmp_path, monkeypatch):
    """D-RS-PAY-02 3: a capture listed in NONEVIDENCE_CAPTURES.csv (a bot-challenge page) is refused by the ingest's capture check,
    even though it is intact in the store; the same capture unlisted passes; the committed list names the 36kr challenge page."""
    import pipeline.evkit.capture as capmod
    from pipeline.evidence.ingest import Claim, capture_problems

    assert "C-db4b2ace7a79a637" in capmod.nonevidence()
    store = capmod.Store(tmp_path / "store")
    f = tmp_path / "p.html"
    f.write_bytes(b"<html><body>The overlay drift is 13 nm without control.</body></html>")
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    cap = capmod.external_capture(store, f, "https://example.org/paper", sha, "2026-12-06T14:38:30Z", "curl", content_type="text/html")
    c = Claim(
        claim_id="X-1", quantity="q", grade="C", url="https://example.org/paper", quote="The overlay drift is 13 nm without control.", capture_id=cap.capture_id
    )
    lst = tmp_path / "NONEVIDENCE_CAPTURES.csv"
    lst.write_text("capture_id,reason,decision\n")
    monkeypatch.setattr(capmod, "NONEVIDENCE_CAPTURES", lst)
    assert capture_problems(c, tmp_path / "store")[0] == []
    lst.write_text(f"capture_id,reason,decision\n{cap.capture_id},bot-challenge page,D-RS-PAY-02\n")
    errs, _ = capture_problems(c, tmp_path / "store")
    assert errs and "not evidence" in errs[0]


def test_optional_value_text_is_kept_verbatim_and_numbers_stay_validated():
    """D-RS-RQ-01a: a claims row may carry value_text (kept verbatim in the evidence row); value / low / high are still numbers,
    and a row without the column writes the same legacy fields as before."""
    import json
    from pydantic import ValidationError
    from pipeline.evidence.ingest import Claim, legacy_fields

    c = Claim(
        claim_id="X-1",
        quantity="q",
        low="5000",
        unit="chambers",
        source_title="t",
        grade="A",
        value_text="CCP etch: >1,000 chambers shipped; >5,000 cumulative",
    )
    assert c.value_text.startswith("CCP etch") and c.low == "5000"
    with pytest.raises(ValidationError):
        Claim(claim_id="X-2", quantity="q", value=">5,000", source_title="t", grade="A", value_text="x")
    plain = Claim(claim_id="X-3", quantity="q", value="1", source_title="t", grade="C")
    assert "value_text" not in json.loads(legacy_fields({"claim_id": "X-3"}, plain))
    assert json.loads(legacy_fields({"claim_id": "X-1"}, c))["value_text"] == c.value_text
