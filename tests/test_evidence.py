"""Tests of the evidence store, the raw layer's manifests and the parameter derivations (reorganisation, steps 2-3)."""

from __future__ import annotations

import csv
import glob
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"

# Builds files in build/ and evidence/ (generate, the database): one xdist worker runs the whole module (pipeline.checks).
pytestmark = pytest.mark.xdist_group("build")


@pytest.fixture(scope="module")
def evidence() -> pd.DataFrame:
    return pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def sources() -> pd.DataFrame:
    return pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False)


def test_every_legacy_row_is_stored_verbatim(evidence):
    """No information lost in the migration: every row of every legacy file is in some evidence row's legacy_fields,
    byte for byte as JSON, or is a side-ledger duplicate identical to the combined ledger's row."""
    stored: dict[tuple[str, int], set[str]] = {}
    for r in evidence.itertuples():
        stored.setdefault((r.legacy_file, int(r.legacy_row)), set()).add(r.legacy_fields)
    from pipeline.audit.path_mapping import current_path

    rowmap = pd.read_csv(TABLES / "legacy_row_map.csv", dtype=str, keep_default_na=False)
    dup = {(r.legacy_file, int(r.legacy_row)) for r in rowmap.itertuples() if r.how.startswith("duplicate")}
    # legacy paths as the rows record them (TEXT_DIFF.csv is docs/history/TEXT_DIFF.csv since phase 7): read through archive/PATH_MAPPING.csv
    expected = set(
        glob.glob("pair*/ledger_*.csv", root_dir=ROOT)
        + glob.glob("sourcing/*.csv", root_dir=ROOT)
        + glob.glob("research/**/claims*.csv", root_dir=ROOT, recursive=True)
        + ["TEXT_DIFF.csv", "trade_data/out/ledger_updates.csv"]
    )
    # research claims that came in through the ingest script after the migration (their rows are in the converted file's
    # legacy_fields; tests/test_phase8b_ev8b.py checks them): phase 8b's Q8. Every other research claims file (claims*.csv,
    # the restructure's ones included, D-RS-INT-16/17) is mapped in legacy_row_map.csv and checked verbatim here
    expected -= {"research/Q8/claims.csv"}
    assert expected <= set(rowmap.legacy_file)
    combined = {}
    for f in glob.glob(str(ROOT / "pair*" / "ledger_combined.csv")):
        for row in pd.read_csv(f, dtype=str, keep_default_na=False).to_dict("records"):
            combined[row["id"]] = row
    for f in sorted(expected):
        for i, row in enumerate(pd.read_csv(current_path(f), dtype=str, keep_default_na=False).to_dict("records"), start=2):
            if (f, i) in dup:
                assert all(combined[row["id"]].get(k) == v for k, v in row.items()), (f, i)
                continue
            assert json.dumps(row, ensure_ascii=False) in stored.get((f, i), set()), (f, i)


def test_tables_satisfy_their_schemas(evidence, sources):
    from pipeline.evidence.schema import Evidence, Sources

    e = evidence.copy()
    for c in ("value", "low", "high"):
        e[c] = pd.to_numeric(e[c].replace("", None))
    e["legacy_row"] = e.legacy_row.astype(int)
    e["unit_valid"] = e.unit_valid.map({"True": True, "False": False})
    Evidence.validate(e, lazy=True)
    s = sources.copy()
    s["cited_by_count"] = s.cited_by_count.astype(int)
    Sources.validate(s, lazy=True)


def test_every_cited_source_exists(evidence, sources):
    ids = set(sources.source_id)
    cited = {x for v in evidence.source_id.tolist() + evidence.source_ids_extra.tolist() for x in v.split(";") if x}
    assert cited <= ids


def test_evidence_units_marked_valid_parse_in_pint(evidence):
    from pipeline.evidence.units import registry

    ureg = registry()
    for u in set(evidence[evidence.unit_valid == "True"].unit):
        ureg.parse_expression(u)


def test_every_parameter_unit_maps_to_pint():
    from pipeline.evidence.units import param_unit

    for f in glob.glob(str(ROOT / "params*" / "*.csv")):
        for r in csv.DictReader(open(f)):
            param_unit(r["unit"])


def test_derivations_regenerate_the_params_files_byte_for_byte(tmp_path):
    """Parameters change only through derivations: regenerating every params file and config override block from
    evidence/tables/derivations.csv must give exactly the committed files."""
    r = subprocess.run(
        [sys.executable, "-m", "pipeline.derivations.generate", "--check", "--out", str(tmp_path / "params")], cwd=ROOT, capture_output=True, text=True
    )
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]


def test_every_derivation_names_a_known_function_and_existing_evidence(evidence):
    from pipeline.derivations.methods import FUNCTIONS

    der = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    rows = pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False)
    assert set(der.param_id) == set(rows.param_id)
    assert set(der.function) <= set(FUNCTIONS)
    ids = set(evidence.evidence_id)
    for v in der.evidence_ids:
        assert {x for x in v.split(";") if x} <= ids
    judgement = der[der.method == "judgement"]
    assert (judgement.reason.str.len() > 20).all()


def test_raw_manifests_hash_check_passes():
    r = subprocess.run([sys.executable, "-m", "pipeline.raw.verify"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_no_key_file_or_key_value_in_the_tree():
    assert not list(ROOT.glob("*apikey.txt"))
    r = subprocess.run([sys.executable, "-m", "pipeline.audit.secret_scan"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_ingest_stores_a_corpus_claim_verbatim_with_the_filled_url_only_in_the_url_column(tmp_path, monkeypatch):
    """D-RS-INT-18: a claim read from a corpus document with an empty url gets the document's url in the evidence row's url
    column, and its legacy_fields are the input row verbatim (the filled url never overwrites the input's empty one)."""
    import shutil

    import pipeline.corpus.lookup as lookup
    import pipeline.evidence.ingest as ingest

    tables = tmp_path / "tables"
    shutil.copytree(ROOT / "evidence" / "tables", tables)
    raw_root = tmp_path / "proj"
    payload = raw_root / "raw" / "filings" / "t" / "doc.txt"
    payload.parent.mkdir(parents=True)
    payload.write_text("Test filing: refined gallium output was 40 tonnes in 2025.\n")
    sha = lookup.body_sha256(payload)
    doc_url = "https://example.org/filings/doc-int18"
    doc = lookup.Doc(sha, "raw/filings/t/doc.txt", doc_url, "t", "annual report", "2025", "2026-01-01", "en", "Test filing", "", "filings_west", "filing")
    monkeypatch.setattr(lookup, "docs", lambda: {sha: doc})
    monkeypatch.setattr(ingest, "TABLES", tables)
    monkeypatch.setattr(ingest, "RAW_ROOT", raw_root)
    row = {k: "" for k in ingest.TEMPLATE_COLUMNS}
    row.update(
        claim_id="INT18-T-001",
        quantity="Refined gallium output, 2025",
        item="ga.output",
        value="40",
        unit="t/yr",
        as_of="2025",
        source_title="Test filing",
        url="",
        source_type="annual report",
        provenance="official",
        grade="C",
        verifier_status="unverified",
        corpus_sha256=sha,
    )
    claims = tmp_path / "claims.csv"
    pd.DataFrame([row]).to_csv(claims, index=False)
    monkeypatch.setattr(sys, "argv", ["ingest", str(claims), "--collection", "INT18", "--extractor", "test", "--no-fetch"])
    ingest.main()
    e = pd.read_csv(tables / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    r = e.loc["INT18-T-001"]
    assert r.url == doc_url
    stored = pd.read_csv(claims, dtype=str, keep_default_na=False).iloc[0].to_dict()
    assert r.legacy_fields == json.dumps(stored, ensure_ascii=False)
    assert json.loads(r.legacy_fields)["url"] == ""


def test_ingest_appends_valid_claims_and_refuses_duplicates(tmp_path):
    """The ingest script (CONVENTIONS.md rule 1) appends new claims and sources to a copy of the tables, keeps the schema valid,
    and refuses a second ingest of the same claim ids."""
    import shutil

    tables = tmp_path / "tables"
    shutil.copytree(ROOT / "evidence" / "tables", tables)
    env = dict(__import__("os").environ, MATCH_EVIDENCE_TABLES=str(tables))
    cmd = [sys.executable, "-m", "pipeline.evidence.ingest", "docs/templates/claims_template.csv", "--collection", "Q8", "--extractor", "test", "--no-fetch"]
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    e = pd.read_csv(tables / "evidence.csv", dtype=str, keep_default_na=False)
    assert {"Q8-A-001", "Q8-A-002"} <= set(e.evidence_id)
    assert (e[e.evidence_id == "Q8-A-002"].depends_on == "Q6-D-001").all()
    before = len(e)
    r2 = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    assert r2.returncode == 1 and "already exists" in r2.stdout
    assert len(pd.read_csv(tables / "evidence.csv", dtype=str, keep_default_na=False)) == before
    from pipeline.evidence.schema import Evidence

    e2 = e.copy()
    for c in ("value", "low", "high"):
        e2[c] = pd.to_numeric(e2[c].replace("", None))
    e2["legacy_row"] = e2.legacy_row.astype(int)
    e2["unit_valid"] = e2.unit_valid.map({"True": True, "False": False})
    Evidence.validate(e2, lazy=True)


def test_wayback_pass_copies_a_capture_found_before_and_stops_on_http_429(tmp_path, monkeypatch):
    import threading

    from pipeline.raw import wayback_pass as wp

    class Response:
        def __init__(self, status: int):
            self.status_code, self.headers = status, {"Content-Type": "text/html"}

    def blocked_source(sid: str) -> Path:
        (tmp_path / sid).mkdir()
        m = dict(
            source_id=sid,
            url=f"https://example.com/{sid}",
            access_status="blocked (HTTP 403)",
            cdx_lookup="ok",
            wayback_url=f"http://web.archive.org/web/20260101000000/https://example.com/{sid}",
            wayback_timestamp="20260101000000",
        )
        (tmp_path / sid / "fetch.json").write_text(json.dumps(m))
        return tmp_path / sid / "fetch.json"

    a, b, c = (blocked_source(s) for s in ("S-a", "S-b", "S-c"))
    asked: list[str] = []
    monkeypatch.setattr(wp, "STOP", threading.Event())
    monkeypatch.setattr(wp, "_throttle", lambda host, gap: None)
    monkeypatch.setattr(wp, "_warc", lambda path, r, body: path.write_bytes(b"warc"))
    monkeypatch.setattr(wp, "cdx_latest", lambda url: pytest.fail("a capture found before is not looked up again"))
    monkeypatch.setattr(wp, "_get", lambda url: (asked.append(url), (Response(200), b"<p>copy</p>", ""))[1])
    assert wp.one(a) == "copy archived"
    assert asked == ["http://web.archive.org/web/20260101000000id_/https://example.com/S-a"]
    m = json.loads(a.read_text())
    assert m["wayback_copy"] == "ok" and m["access_status"] == "archived copy from the Wayback Machine (live: blocked (HTTP 403))"
    assert (a.parent / "wayback.html").read_bytes() == b"<p>copy</p>" and m["wayback_payload"] == "raw/sources/S-a/wayback.html"
    monkeypatch.setattr(wp, "_get", lambda url: (Response(429), b"flagged as a robot", ""))
    assert wp.one(b) == "snapshot recorded; copy failed (HTTP 429)"
    assert json.loads(b.read_text())["wayback_copy"] == "failed: HTTP 429" and not (b.parent / "wayback.html").exists()
    before = c.read_text()
    assert wp.one(c).startswith("not reached") and c.read_text() == before


def test_quote_check_reads_a_gzip_encoded_payload(tmp_path):
    import gzip

    from pipeline.evidence.quote_check import extract, find

    page = tmp_path / "wayback.html"
    page.write_bytes(gzip.compress(b"<html><body><p>Utilisation was 92.5% in the quarter.</p></body></html>"))
    assert find("Utilisation was 92.5% in the quarter", extract(page))[0] == "exact"


def test_quote_check_text_is_the_same_fresh_or_cached(tmp_path, monkeypatch):
    from pipeline.evidence import quote_check as qc

    monkeypatch.setattr(qc, "TEXT", tmp_path / "cache")
    page = tmp_path / "payload.txt"  # an HTML parser would turn the carriage returns into "\n" itself; a PDF's text keeps them
    page.write_bytes(b"first line\r\nsecond line\rthird")
    fresh = qc.source_text("S-x", str(page))
    assert qc.source_text("S-x", str(page)) == fresh and "\r" not in fresh


def test_quote_check_handles_pdf_hyphenation_cjk_spacing_and_marked_notes():
    from pipeline.evidence.quote_check import check, find

    assert find("semiconductor manufacturing equipment", "the semiconductor manu-\nfacturing equipment market")[0] == "normalised"
    assert find("在华员工超过1,900名", "目前 在 华 员 工 超 过 1,900 名，")[0] == "normalised"
    assert find("completely different words here", "nothing alike at all in this text body")[0] == "mismatch"
    assert find("a hyphen-ated word", "a hyphen-ated word")[0] == "exact"
    row = dict(evidence_id="X", source_id="", quote="[derivation] computed from two rows", archive_path="", excerpt="")
    assert check(row)["status"] == "not a verbatim quote"


def test_quote_check_caches_a_text_with_surrogates(tmp_path, monkeypatch):
    """D-RS-QC-01: pypdf returns surrogate code points for some fonts (QS-SP-024's capture); writing such a text to the cache raised
    UnicodeEncodeError and stopped the whole run. A valid pair becomes its character, a lone surrogate U+FFFD."""
    from pipeline.evidence import quote_check as qc

    monkeypatch.setattr(qc, "TEXT", tmp_path / "cache")
    monkeypatch.setattr(qc, "_extract", lambda path: "NA为0.82 𝐀 lone \udc00 end")
    page = tmp_path / "payload.pdf"
    page.write_bytes(b"%PDF-1.4 stand-in")
    text = qc.source_text("S-x", str(page))
    assert text == "NA为0.82 \U0001d400 lone � end"
    assert qc.source_text("S-x", str(page)) == text  # read back from the cache unchanged
    assert qc.find("NA为0.82", text)[0] == "exact"


def test_quote_check_reads_json_as_evkit_flattens_it(tmp_path):
    """D-RS-QC-01: a JSON capture is read as evkit's locator reads it ("$.path: value" lines, pipeline.evkit.extract.flatten_json),
    so a quote in that form (QS-HBM-001..007, -011, -013) is found by both; JSON that does not parse is read as text."""
    from pipeline.evidence.quote_check import extract, find
    from pipeline.evkit.extract import extract as evkit_extract

    data = json.dumps(
        {"items": [{"hsSgn": "854231", "expDlr": 1}, {"hsSgn": "854232", "hsSgnGrpCol": "", "statCd": "CN", "expDlr": 2085275000, "note": None}]}
    ).encode()
    page = tmp_path / "payload.json"
    page.write_bytes(data)
    ours, theirs = extract(page), evkit_extract(data, "application/json").full_text()
    assert ours == theirs
    quote = "$.items[1].hsSgn: 854232 $.items[1].hsSgnGrpCol: $.items[1].statCd: CN $.items[1].expDlr: 2085275000 $.items[1].note: None"
    assert find(quote, ours)[0] == "normalised" and find(quote, theirs)[0] == "normalised"
    bad = tmp_path / "broken.json"
    bad.write_bytes(b'{"hsSgn": "854232", cut off')
    assert find('"hsSgn": "854232"', extract(bad))[0] == "exact"


def test_quote_check_decodes_html_by_its_charset_as_evkit_does(tmp_path):
    """D-RS-QC-01: MOPS's revenue tables (QS-HBM-014, -019) are Big5 with an extension character (0xF9D6) that lxml cannot decode
    from bytes: it returned an empty document, so the rows were 'not checkable'. The bytes are decoded first as evkit decodes them
    (pipeline.evkit.extract.decode_html), then parsed."""
    from pipeline.evidence.quote_check import extract, find
    from pipeline.evkit.extract import extract as evkit_extract

    data = (
        b"<html><head><meta http-equiv='Content-Type' content='text/html;charset=big5'></head><body><table>"
        + "<tr><td>2353</td><td>".encode("big5")
        + b"\xa7\xbb\xf9\xd6"
        + "</td></tr><tr><td>3035</td><td>智原</td><td>3,482,593</td></tr></table></body></html>".encode("big5")
    )
    page = tmp_path / "payload.html"
    page.write_bytes(data)
    quote = "3035 智原 3,482,593"
    assert find(quote, extract(page))[0] in ("exact", "normalised")
    assert "智原" in evkit_extract(data, "text/html").full_text()


def test_proposals_are_well_formed_and_their_derivations_compute():
    """Phase 7, A.1: every proposal of the research handoffs (evidence/proposals/<block>.yaml) is well formed, cites evidence that
    exists, is ingested as an evidence row when it proposes values, and that row's derivation gives exactly the proposed values;
    an adopted proposal is its parameter's live derivation."""
    from pipeline.evidence import proposals

    assert proposals.check() == []


def test_save_page_now_waits_a_minute_and_stops_at_the_first_refusal(tmp_path):
    """Decision 4 (phase 7): one request a minute at most, and the first refusal (HTTP 429 or 403) stops the submissions."""
    from pipeline.raw import save_page_now as spn

    for i, (lookup, wb) in enumerate(
        [("ok, no capture with status 200", ""), ("ok", "http://web.archive.org/web/1/x"), ("failed: HTTP 429", ""), ("ok, no capture with status 200", "")]
    ):
        d = tmp_path / "sources" / f"S-{i}"
        d.mkdir(parents=True)
        (d / "fetch.json").write_text(json.dumps({"source_id": f"S-{i}", "url": f"https://example.org/{i}", "cdx_lookup": lookup, "wayback_url": wb}))
    items = spn.candidates(tmp_path / "sources", tmp_path / "log.csv")
    assert [s for s, _ in items] == ["S-0", "S-2", "S-3"]  # S-1 has a capture
    slept, sent = [], []
    replies = iter([(200, "https://web.archive.org/web/2/x", ""), (429, "", ""), (200, "", "")])
    send = lambda url: (sent.append(url), next(replies))[1]
    counts = spn.run(items, gap=5, log=tmp_path / "log.csv", send=send, sleep=slept.append)
    assert sent == ["https://example.org/0", "https://example.org/2"] and counts == {"200": 1, "429": 1}
    assert slept == [60.0]  # never faster than a minute, whatever --gap says
    assert [s for s, _ in spn.candidates(tmp_path / "sources", tmp_path / "log.csv")] == ["S-3"]


def test_adopt_values_and_covers_evidence_check_what_the_evidence_states():
    """B.4 (phase 7): the two methods that link a judgement to its evidence check that the row states every number they rely on."""
    from pipeline.derivations.methods import Context, adopt_values, covers_evidence

    ctx = Context(evidence={"E1": dict(fields={"value": "0.2|0.45|0.7 (share)", "notes": "lever JP"}, grade="B")})
    assert adopt_values(ctx, ["E1"], {"value_low": "0.2", "value_central": "0.45", "value_high": "0.7", "from": {"E1": [0.2, 0.45, 0.7]}}) == (
        "0.2",
        "0.45",
        "0.7",
    )
    assert covers_evidence(ctx, ["E1"], {"value_low": "0.1", "value_central": "0.4", "value_high": "0.9", "covers": {"E1": [0.2, 0.7]}})[1] == "0.4"
    for bad in ({"value_low": "0.2", "value_central": "0.5", "value_high": "0.7", "from": {"E1": [0.5]}},):  # 0.5 is not in the row
        with pytest.raises(ValueError):
            adopt_values(ctx, ["E1"], bad)
    with pytest.raises(ValueError):  # 0.7 lies outside the range
        covers_evidence(ctx, ["E1"], {"value_low": "0.1", "value_central": "0.4", "value_high": "0.6", "covers": {"E1": [0.2, 0.7]}})


def test_phase7_links_apply_and_leave_the_values_unchanged():
    """B.4 (phase 7): the reviewed links of judgement rows to the evidence they match (pipeline.derivations.links) are all in
    derivations.csv. Applied again, each gives exactly the values of the judgement it replaced and changes nothing, and its outcome
    (applied, not applied or held, with the reason) is the one derivation_links.csv records."""
    from pipeline.derivations import links

    assert links.check() == []


def test_phase7_link_checks_refuse_numbers_the_row_does_not_write():
    """B.4 (phase 7): a link relies only on numbers written in the cited row (4 is not in 0.04; 12% is 0.12), and an adopted link only
    on values the row states."""
    from pipeline.derivations import links
    from pipeline.derivations.methods import Context

    ctx = Context(evidence={"E1": dict(fields={"value": "0.04|0.5 (share); 12-24 months", "notes": "6.1% of the segment"}, grade="C")})
    assert all(links._writes(ctx, "E1", x) for x in (0.04, 0.5, 12, 24, 6.1, 0.061))
    assert not any(links._writes(ctx, "E1", x) for x in (4, 0.05, 2))
    assert links._why_not(ctx, "adopt_values", "E1", {"from": {"E1": [0.04, 0.5]}}, ("0.04", "0.5", "0.7")) == "the value 0.7 is not stated by the evidence"
    assert links._why_not(ctx, "covers_evidence", "E1", {"covers": {"E1": [4]}}, ("0", "1", "5")) == "E1 does not write the number 4"
    assert links._why_not(ctx, "covers_evidence", "E1", {"covers": {"E1": [0.04, 0.5]}}, ("0", "0.3", "1")) == ""


def test_computed_evaluates_whitelisted_arithmetic_over_numbers_the_rows_write():
    """B.4 (phase 7): `computed` takes each input from a number its row writes, evaluates the formula over a whitelist of nodes
    (+ - * /, parentheses, numbers, the input names, min, max, round; parsed with ast, never eval), and must give exactly the
    parameter's values as the params file writes them."""
    from pipeline.derivations.methods import Context, computed, formula_value

    ctx = Context(evidence={"E1": dict(fields={"value": "3-24 months; 0.5 (share)", "notes": "0.04 of the segment"}, grade="C")})
    args = {
        "value_low": "1",
        "value_central": "",
        "value_high": "8",
        "inputs": {"m_lo": ["E1", 3], "m_hi": ["E1", 24]},
        "formula": {"low": "m_lo / 3", "high": "m_hi / 3"},
    }
    assert computed(ctx, ["E1"], args) == ("1", "", "8")  # a unit conversion, months / 3
    assert formula_value("max(0, 1 - p / a) + round(w * 2.5, 1) - -1", {"p": 0.55, "a": 0.25, "w": 0.5}) == 2.2
    for expr in ("__import__('os')", "w.real", "w ** 2", "lambda: 1", "'w'", "[w]", "w if w else 1", "w < 1", "open('f')", "v", "True", "1 / 0", "w +"):
        with pytest.raises(ValueError):  # outside the whitelist, or not a number
            formula_value(expr, {"w": 0.5})
    with pytest.raises(ValueError):  # 4 is not written in the row (only 0.04)
        computed(ctx, ["E1"], {**args, "inputs": {"m_lo": ["E1", 4], "m_hi": ["E1", 24]}})
    with pytest.raises(ValueError):  # the input's row is not cited
        computed(ctx, [], args)
    with pytest.raises(ValueError):  # a wrong formula: 24 / 4 = 6, not 8
        computed(ctx, ["E1"], {**args, "formula": {"low": "m_lo / 3", "high": "m_hi / 4"}})


def test_phase7_computed_links_leave_the_values_unchanged():
    """B.4 (phase 7): every parameter whose values the links compute (`computed`: sums of rows, weighted means, 1 - w, unit
    conversions, by a formula written in the row's note, the evidence row's notes or its sourcing memo) gets from its derivation
    exactly the values its params file holds; the judgements kept beside them keep their values."""
    from pipeline.derivations import links
    from pipeline.derivations.generate import load
    from pipeline.derivations.methods import call

    rows, der, ctx = load()
    d, r = der.set_index("param_id"), rows.set_index("param_id")
    files: dict[str, dict[str, tuple[str, str, str]]] = {}
    for pid in list(links.P7_COMPUTED) + list(links.P7_KEPT):
        f = r.loc[pid, "file"]
        if f not in files:
            with open(ROOT / f, newline="") as fh:
                files[f] = {x["param"]: (x["value_low"], x["value_central"], x["value_high"]) for x in csv.DictReader(fh)}
        x = d.loc[pid]
        # a derivation the corpus re-derivation reviewed since (D-HC-41) holds that review's method, not the link's; its values
        # must still be exactly the params file's (checked below for every row)
        if not links.REDERIVED.search(x.reason):
            assert x.function.endswith(":computed" if pid in links.P7_COMPUTED else ":judgement"), pid
        assert call(x.function, ctx, [i for i in x.evidence_ids.split(";") if i], x.args) == files[f][r.loc[pid, "name"]], pid


def test_phase7_links_follow_later_corrections_of_their_rows():
    """A phase-7 link does not bring back a row the derivation reads a correction of, and a census correction corrected again
    (evkit's repairs) still holds its link."""
    from pipeline.derivations.links import P7_MARK, _corrected_from, _corrections, _informed_reason
    from pipeline.derivations.methods import Context

    ev = {"a": {}, "a-c1": {"supersedes": "a"}, "EVK32-a-c1": {"supersedes": "a-c1"}, "b": {}}
    ctx = Context(evidence={k: dict(fields=v, grade="C") for k, v in ev.items()})
    assert _corrections(ctx, "a") == {"a-c1", "EVK32-a-c1"} and _corrections(ctx, "b") == set()
    assert _corrected_from(ctx, "EVK32-a-c1", {"a-c1"}) == "a-c1" and _corrected_from(ctx, "b", {"a-c1"}) == ""
    r = "Judgement." + P7_MARK + "Informed by a. Census rule (phase 8, ...): reads EVK32-a-c1."
    assert _informed_reason(r, "a", "Informed by a.") == r
