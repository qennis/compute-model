"""D-RS-PAP2B-02 / -02a: the verifier's reading-order fallback, triggered only when evkit's span of the quote holds margin text
(a DOI line or a running header / footer). The mutants (an altered word, an altered number, the wrong page, a span with no margin
text) must FAIL."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.evidence.verify import FAIL, PASS, Copies, Verifier, load_evidence, margin_intruders, margin_tokens
from pipeline.evkit.extract import Document, Segment

URL = "https://example.org/proceedings.pdf"
HEADER = "Proceedings of the Test Conference Volume 99"
DOI = "Proc. of TEST Vol. 1 | DOI: 10.9999/TEST.2026.12345"
BODY1 = "The drift budget of the stage is 4.5 nm per quarter after the full calibration of the grid."
LEFT = "Left column says the wafer table was cleaned."
READING = [f"{HEADER}\n{BODY1}\n{LEFT}\n{DOI}\n", f"{HEADER}\nOther text on page two about lens heating.\n"]
# evkit's text of page 1 with the margin DOI interleaved into the sentence, and (second case) with body text only
EVKIT_MARGIN = (
    "The drift budget of the stage is 10.9999/TEST.2026.12345 4.5 nm per quarter after the full calibration of the "
    "grid. Left column says the wafer table was cleaned."
)
EVKIT_BODY = "The drift budget of the stage is Left column says the wafer table was cleaned. 4.5 nm per quarter after the full calibration of the grid."
QUOTE = "The drift budget of the stage is 4.5 nm per quarter after the full calibration of the grid"


def _row(quote=QUOTE, value="4.5", locator="p.1", cid=""):
    return pd.Series(
        dict(
            evidence_id="E1",
            source_id="S-none",
            url=URL,
            locator=locator,
            quote=quote,
            quote_en="",
            value=value,
            low="",
            high="",
            unit_text="nm",
            legacy_fields=json.dumps({"claim_id": "E1", "capture_id": cid}),
            notes="",
            verifier_notes="",
            derivation="",
            depends_on="",
            verification_status="unverified",
        )
    )


def _verifier(tmp_path, evkit_text):
    import pymupdf as fitz
    from pipeline.evkit.capture import Store, manual_capture

    pdf = fitz.open()
    for t in READING:
        pdf.new_page().insert_text((72, 72), t, fontsize=9)
    f = tmp_path / "proceedings.pdf"
    pdf.save(f)
    store = Store(tmp_path / "store")
    cap = manual_capture(store, f, URL, "test fixture")
    v = Verifier(Copies(tmp_path / "store", [tmp_path]))
    doc = Document([Segment(evkit_text, "p.1", 1), Segment("Other text on page two about lens heating.", "p.2", 2)], "pdf")
    v.doc = lambda c: doc
    v.layout_pages = lambda c: []
    v.reading_pages = lambda c: READING
    return v, cap


def test_margin_tokens_are_doi_and_running_header_tokens_only():
    m = margin_tokens(READING)
    assert {"9999", "12345", "doi"} <= m[0] and {"proceedings", "volume"} <= m[0]
    assert not ({"drift", "stage", "wafer", "cleaned"} & m[0])


def test_trigger_fires_only_on_margin_text_in_the_span():
    m = margin_tokens(READING)[0]
    assert set(margin_intruders(QUOTE, EVKIT_MARGIN, m)) >= {"9999", "12345"}
    assert margin_intruders(QUOTE, EVKIT_BODY, m) == []  # body text only: no fire
    assert margin_intruders(QUOTE, BODY1, m) == []  # contiguous: no fire
    assert margin_intruders("drift budget", EVKIT_MARGIN, m) == []  # too short a quote


def test_reading_order_pass_is_recorded(tmp_path):
    v, cap = _verifier(tmp_path, EVKIT_MARGIN)
    r = v.check(_row(cid=cap.capture_id))
    assert r["result"] == PASS, r
    assert r["quote_status"].startswith("reading order") and "margin text in evkit's span" in r["quote_locator"]
    assert r["locator_check"].startswith("pass")


@pytest.mark.parametrize(
    "quote,value",
    [
        (QUOTE.replace("stage", "table"), "4.5"),  # one altered word
        (QUOTE.replace("after the full", "after a full"), "4.5"),  # one altered word (fires, then fails)
        (QUOTE.replace("4.5", "5.4"), "5.4"),  # one altered number
    ],
)
def test_mutants_fail(tmp_path, quote, value):
    v, cap = _verifier(tmp_path, EVKIT_MARGIN)
    r = v.check(_row(quote=quote, value=value, cid=cap.capture_id))
    assert r["result"] == FAIL, r


def test_wrong_page_fails(tmp_path):
    v, cap = _verifier(tmp_path, EVKIT_MARGIN)
    r = v.check(_row(locator="p.2", cid=cap.capture_id))
    assert r["result"] == FAIL and r["locator_check"].startswith("FAIL"), r


def test_no_margin_text_does_not_use_the_fallback(tmp_path):
    v, cap = _verifier(tmp_path, EVKIT_BODY)
    r = v.check(_row(cid=cap.capture_id))
    assert r["result"] == FAIL and not r["quote_status"].startswith("reading order"), r


# ---- the IITC paper (private capture; skipped where the store lacks it) --------------------------------------------------------
STORE = Path(__file__).resolve().parents[1] / "evidence" / "evkit" / "store"
SOCHA = "C-ff47c72e4c124c19"


@pytest.mark.skipif(not (STORE / SOCHA[2:4] / SOCHA / "capture.json").exists(), reason="private capture not in this store")
def test_rlb_rows_pass_and_their_mutants_fail():
    E = load_evidence()
    v = Verifier(Copies(STORE, [STORE.parents[2]]))
    for eid in ("RLB-002-l2", "RLB-003-l2"):
        row = E[E.evidence_id == eid].iloc[0].copy()
        r = v.check(row)
        assert r["result"] == PASS and r["quote_status"].startswith("reading order"), (eid, r)
        bad = row.copy()
        bad["quote"] = row["quote"].replace("added", "summed")
        assert v.check(bad)["result"] == FAIL
        bad = row.copy()
        bad["locator"] = "p.2, text before Equation (1)"
        assert v.check(bad)["result"] == FAIL
