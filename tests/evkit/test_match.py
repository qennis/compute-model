"""evkit inside MATCH (docs/evkit/README.md): the configuration, the raw-layer bridge, the range rule with a parameter's existing
evidence, and the project's own data as a searchable corpus. Nothing here touches the network."""

from __future__ import annotations

import pytest

from pipeline.evkit.cli import PLACEHOLDER_UA, load_config, main


def test_placeholder_user_agent_refuses_every_live_request(tmp_path, monkeypatch):
    """Until the owner confirms the contact address, evkit.toml carries a placeholder and no request leaves the machine."""
    (tmp_path / "evkit.toml").write_text(f'store = "store"\nuser_agent = "{PLACEHOLDER_UA}"\n')
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="placeholder"):
        main(["capture", "https://www.sec.gov/"])
    with pytest.raises(SystemExit, match="placeholder"):
        main(["capture", "https://www.sec.gov/", "--browser"])
    assert load_config(None)["user_agent"] == PLACEHOLDER_UA


def test_default_user_agent_carries_no_address(tmp_path):
    cfg = load_config(str(tmp_path / "absent.toml"))
    assert cfg["user_agent"] == PLACEHOLDER_UA and "@" not in cfg["user_agent"]


def test_repository_config_points_at_the_tracked_registry_and_index():
    """evkit.toml: the store and the plan registry are tracked files under evidence/evkit; no key; the one address it holds is the
    User-Agent's contact confirmed on 2026-10-22 (a burner whose inbox nobody reads: docs/evkit/SMOKE.md), and no other."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    text = (root / "evkit.toml").read_text()
    assert "key" not in text.lower().replace("keys come only from", "").replace("penkey850", "")
    cfg = load_config(str(root / "evkit.toml"))
    assert cfg["user_agent"] == "MATCH-research/0.1 (contact: penkey850@gmail.com)"
    assert set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)) == {"penkey850@gmail.com"}
    assert Path(cfg["store"]) == root / "evidence" / "evkit" / "store"
    assert Path(cfg["plan_registry"]) == root / "evidence" / "evkit" / "plans.jsonl"
    assert (root / "evidence" / "evkit" / "plans.jsonl").exists() and (root / "evidence" / "evkit" / "store" / "index.jsonl").exists()


def test_registry_records_the_campaign_relative_to_itself(tmp_path):
    import json

    from pipeline.evkit.ledger import Ledger

    reg = tmp_path / "evidence" / "evkit" / "plans.jsonl"
    led = Ledger(tmp_path / "campaigns" / "c1" / "ledger.jsonl", registry=reg)
    led.plan("p", {}, "a", "b", ["corpus: x"], ["s"], "stop")
    rec = json.loads(reg.read_text().splitlines()[0])
    assert rec["campaign"] == "../../campaigns/c1" and str(tmp_path) not in reg.read_text()
    assert led.preregistered() == ""


# ---- 1.5: ingest --capture-id and the raw layer's later captures (FIX-039) ------------------------------------------------

PAGE = (
    "<html><body><p>Refined gallium output was 40 tonnes per year in 2025, the bulletin said.</p>"
    + "<p>Background paragraph about supply chains and fabs.</p>" * 30
    + "</body></html>"
)


def _claims(path, **over):
    import pandas as pd

    from pipeline.evidence.ingest import TEMPLATE_COLUMNS

    row = {k: "" for k in TEMPLATE_COLUMNS}
    row.update(
        claim_id="EVK-T-001",
        quantity="Refined gallium output, 2025",
        item="ga.output",
        value="40",
        unit="t/yr",
        as_of="2025",
        source_title="Gallium bulletin",
        url="https://example.org/bulletin",
        quote="Refined gallium output was 40 tonnes per year in 2025",
        source_type="statistics",
        provenance="official",
        grade="A",
        verifier_status="accepted",
    )
    row.update(over)
    pd.DataFrame([row]).to_csv(path, index=False)
    return path


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A copy of the evidence tables, an empty raw layer and an evkit store holding one capture of the bulletin; fetching is an error."""
    import shutil
    from pathlib import Path

    import pipeline.evidence.ingest as ingest
    import pipeline.raw.fetch_sources as fetch_sources
    from pipeline.evkit.capture import Store, manual_capture

    root = Path(__file__).resolve().parents[2]
    tables = tmp_path / "tables"
    shutil.copytree(root / "evidence" / "tables", tables)
    raw_root = tmp_path / "proj"
    (raw_root / "raw" / "manifests").mkdir(parents=True)
    page = tmp_path / "bulletin.html"
    page.write_text(PAGE)
    store = Store(tmp_path / "store")
    cap = manual_capture(store, page, "https://example.org/bulletin", "test")
    monkeypatch.setattr(ingest, "TABLES", tables)
    monkeypatch.setattr(ingest, "RAW_ROOT", raw_root)

    def no_fetch(*a, **k):
        raise AssertionError("ingest fetched a source that came with an evkit capture")

    monkeypatch.setattr(fetch_sources, "fetch_one", no_fetch)
    return {"tables": tables, "raw_root": raw_root, "store": store, "cap": cap, "tmp": tmp_path}


def _ingest(project, claims, *extra):
    import sys

    import pipeline.evidence.ingest as ingest

    argv = ["ingest", str(claims), "--collection", "EVK", "--extractor", "test", "--evkit-store", str(project["store"].root), *extra]
    old = sys.argv
    sys.argv = argv
    try:
        ingest.main()
        return 0
    except SystemExit as e:
        return e.code
    finally:
        sys.argv = old


def test_ingest_with_a_capture_id_checks_its_bytes_and_adds_it_beside_the_first(project, capsys):
    import json

    import pandas as pd

    from pipeline.evidence.normalize import source_id_for_url
    from pipeline.raw.verify import check

    cid = project["cap"].capture_id
    assert _ingest(project, _claims(project["tmp"] / "c.csv"), "--capture-id", cid) in (0, None)
    sid = source_id_for_url("https://example.org/bulletin")
    dest = project["raw_root"] / "raw" / "sources" / sid / "captures" / cid
    assert (dest / "payload.html").read_bytes() == PAGE.encode() and (dest / "capture.warc.gz").exists()
    assert not (project["raw_root"] / "raw" / "sources" / sid / "fetch.json").exists()  # nothing fetched, no first capture made
    man = pd.read_csv(project["raw_root"] / "raw" / "manifests" / "captures.csv", dtype=str, keep_default_na=False)
    assert list(man.capture_id) == [cid] and man.archive_path[0] == f"raw/sources/{sid}/captures/{cid}/payload.html"
    e = pd.read_csv(project["tables"] / "evidence.csv", dtype=str, keep_default_na=False)
    row = e[e.evidence_id == "EVK-T-001"].iloc[0]
    assert json.loads(row.legacy_fields)["capture_id"] == cid and f"evkit capture {cid}" in row.notes
    assert check(project["raw_root"]) == (2, 0, [])
    (dest / "payload.html").write_bytes(PAGE.encode() + b" ")  # the raw layer's check sees an edit
    assert check(project["raw_root"])[2] == [f"hash differs: raw/sources/{sid}/captures/{cid}/payload.html"]


def test_ingest_refuses_a_capture_that_does_not_hold_the_claim(project):
    import pandas as pd

    cid = project["cap"].capture_id
    n = len(pd.read_csv(project["tables"] / "evidence.csv", dtype=str))
    bad_quote = _claims(project["tmp"] / "q.csv", quote="Refined gallium output was 44 tonnes per year in 2025")
    assert _ingest(project, bad_quote, "--capture-id", cid) == 1
    other_url = _claims(project["tmp"] / "u.csv", url="https://example.org/another-page")
    assert _ingest(project, other_url, "--capture-id", cid) == 1
    assert _ingest(project, _claims(project["tmp"] / "x.csv", capture_id="C-" + "0" * 16)) == 1  # not in the store
    assert len(pd.read_csv(project["tables"] / "evidence.csv", dtype=str)) == n
    assert not (project["raw_root"] / "raw" / "sources").exists()


def test_ingest_refuses_a_tampered_capture_and_reads_the_note_evkit_writes(project):
    cap, store = project["cap"], project["store"]
    note = f"evkit capture {cap.capture_id} sha256 {cap.payload_sha256} tier manual; packet x"
    assert _ingest(project, _claims(project["tmp"] / "n.csv", notes=note), "--dry-run") in (0, None)
    (store.root / cap.payload_path).write_bytes(PAGE.encode().replace(b"40 tonnes", b"44 tonnes"))
    assert _ingest(project, _claims(project["tmp"] / "n.csv", notes=note)) == 1


def test_raw_verify_refuses_a_capture_outside_its_own_folder(tmp_path):
    from pipeline.evkit.project import CAPTURE_COLUMNS
    from pipeline.raw.verify import check

    (tmp_path / "raw" / "manifests").mkdir(parents=True)
    row = dict.fromkeys(CAPTURE_COLUMNS, "")
    row.update(source_id="S-aaaaaaaaaa", capture_id="C-" + "1" * 16, archive_path="raw/sources/S-bbbbbbbbbb/payload.html", sha256="x")
    import csv

    with open(tmp_path / "raw" / "manifests" / "captures.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAPTURE_COLUMNS)
        w.writeheader()
        w.writerow(row)
    assert any("not in its own capture folder" in p for p in check(tmp_path)[2])


def test_quote_check_reads_a_row_against_the_capture_it_names(project, monkeypatch):
    """quote_check: a row whose legacy_fields name a capture is read against that capture, not the source's first copy."""
    import pipeline.evidence.quote_check as qc

    cid = project["cap"].capture_id
    assert _ingest(project, _claims(project["tmp"] / "c.csv"), "--capture-id", cid) in (0, None)
    monkeypatch.setattr(qc, "ROOT", project["raw_root"])
    monkeypatch.setattr(qc, "TEXT", project["tmp"] / "text_cache")
    import pandas as pd

    man = pd.read_csv(project["raw_root"] / "raw" / "manifests" / "captures.csv", dtype=str, keep_default_na=False)
    out = qc.check(
        dict(
            evidence_id="EVK-T-001",
            source_id=man.source_id[0],
            quote="Refined gallium output was 40 tonnes per year in 2025",
            archive_path=man.archive_path[0],
            access_status="ok",
            excerpt="",
        )
    )
    assert out["status"] == "exact" and out["text_basis"] == "archived source (evkit capture)"


# ---- 1.6: a parameter's existing evidence in the range rule ---------------------------------------------------------------


def _tables(tmp_path, rows):
    import pandas as pd

    t = tmp_path / "tables"
    t.mkdir(exist_ok=True)
    pd.DataFrame(
        [
            {
                "param_id": "ga.output",
                "method": "transformation",
                "function": "pipeline.derivations.methods:adopt_range",
                "evidence_ids": ";".join(r["evidence_id"] for r in rows),
                "args": "{}",
                "reason": "r",
            }
        ]
    ).to_csv(t / "derivations.csv", index=False)
    cols = ["evidence_id", "grade", "value", "low", "high", "unit", "unit_text", "url", "source_id"]
    pd.DataFrame([{c: r.get(c, "") for c in cols} for r in rows]).to_csv(t / "evidence.csv", index=False)
    return t


def test_existing_claims_keep_only_rows_on_the_parameters_scale(tmp_path):
    from pipeline.evkit.existing import existing_claims

    t = _tables(
        tmp_path,
        [
            dict(evidence_id="E1", grade="A", low="12", high="20", url="https://stats.example.gov/ga/2024"),
            dict(evidence_id="E2", grade="B", value="2900", unit="kg/d"),
            dict(evidence_id="E3", grade="", value="30"),
            dict(evidence_id="E4", grade="C"),
        ],
    )
    used, unused = existing_claims("ga.output", 10, 90, t)
    assert [(c.claim_id, c.grade, c.low, c.high, c.independence_key, c.primary) for c in used] == [
        ("existing:E1", "A", 12.0, 20.0, "dom:example.gov", True)
    ]  # keyed to the producer (block RR)
    assert [u.split(":")[0] for u in unused] == ["E2", "E3", "E4"]


def test_propose_loads_existing_evidence_and_says_when_it_does_not(tmp_path, capsys):
    """A new grade-A point (40, margin 0.2) alone narrows 10-90 to 32-48; with the derivation's grade-A row at 12-20 behind the range
    the two conflict and the range only widens (here: stays), and the proposal names the row it loaded."""
    import json

    import pandas as pd

    from pipeline.evkit.claims import packet_sha
    from tests.evkit.test_cli_e2e import packet, run, setup

    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    run(tmp_path, "query", "camp", "q001", "corpus", "gallium output", "1")
    run(tmp_path, "result", "camp", "q001", "https://example.org/bulletin", "captured", "--capture", c.capture_id)
    (camp / "packets.jsonl").write_text(json.dumps(packet(c)) + "\n")
    run(tmp_path, "gate", "camp")
    run(tmp_path, "blind", "camp", "--params-dir", "params")
    (camp / "verify" / "verdicts.jsonl").write_text(
        json.dumps(
            {
                "packet_id": "P1",
                "packet_sha": packet_sha(packet(c)),
                "status": "accepted",
                "grade": "A",
                "primary": True,
                "independence_key": "bulletin 2025",
                "matched_independent_copy": True,
                "notes": "checked",
            }
        )
        + "\n"
    )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    prop = pd.read_csv(camp / "proposals.csv", dtype=str, keep_default_na=False)
    assert prop.after[0] == "32 | 40 | 48" and prop.existing_evidence_loaded[0].startswith("no: ")
    _tables(tmp_path, [dict(evidence_id="E1", grade="A", low="12", high="20", url="https://stats.example.gov/ga/2024")])
    run(tmp_path, "propose", "camp", "--params-dir", "params", "--tables", "tables")
    prop = pd.read_csv(camp / "proposals.csv", dtype=str, keep_default_na=False)
    assert prop.existing_evidence_loaded[0] == "yes: E1" and prop.after[0] == "10 | 30 | 90" and "do not overlap" in prop.conflicts[0]


# ---- 1.7: the project's own data as a corpus ------------------------------------------------------------------------------


def _data_project(tmp_path):
    out = tmp_path / "trade_data" / "out"
    out.mkdir(parents=True)
    (out / "A3_litho_from_NL.csv").write_text("year,hs_code,partner,value_usd\n2023,848620,NLD,7100000000\n2024,848620,NLD,8900000000\n")
    (out / "A1_stockpiling.png").write_bytes(b"\x89PNG\0\0 848620")
    tables = tmp_path / "research" / "Q3"
    tables.mkdir(parents=True)
    (tables / "notes.md").write_text("848620 in a markdown note is not a table")
    (tables / "episodes.csv").write_text("episode,lag_q\nNL 2023 DUV rule,3\n")
    (tmp_path / "evkit.toml").write_text('store = "store"\nuser_agent = "t (t@example.org)"\ndata_corpus = ["trade_data/out", "research"]\n')
    return tmp_path


def test_data_search_logs_hits_with_their_columns_and_show_reads_whole_lines(tmp_path, monkeypatch, capsys):
    import json

    from pipeline.evkit.ledger import Ledger
    from pipeline.evkit.research import data_id, preflight, search, show

    root = _data_project(tmp_path)
    camp = root / "camp"
    roots = [root / "trade_data" / "out", root / "research"]
    Ledger(camp / "ledger.jsonl").plan("allies.nl.leak", {}, "a", "b", ["data: 848620"], ["customs"], "stop")
    hits = search(camp, "data", "848620", params=["allies.nl.leak"], data_roots=roots, data_base=root)
    sid = data_id("trade_data/out/A3_litho_from_NL.csv")
    assert [(h["source_id"], h["url"], h["matches"]) for h in hits] == [(sid, "match:trade_data/out/A3_litho_from_NL.csv", 2)]
    assert hits[0]["snippets"][0] == "[columns] year,hs_code,partner,value_usd" and "2023,848620,NLD,7100000000" in hits[0]["snippets"][1]
    recs = Ledger(camp / "ledger.jsonl").records()
    assert any(r["type"] == "result" and r.get("capture_id") == f"SRC:{sid}" for r in recs)
    assert show(camp, sid, "2024", None, data_roots=roots, data_base=root) == [
        "trade_data/out/A3_litho_from_NL.csv\nyear,hs_code,partner,value_usd\n2024,848620,NLD,8900000000"
    ]
    other = data_id("research/Q3/episodes.csv")
    with pytest.raises(PermissionError):  # only what a logged search returned
        show(camp, other, "DUV", None, data_roots=roots, data_base=root)
    pf = preflight({"allies.nl.leak": {"definition": "x" * 80, "keywords": ["DUV rule"]}}, None, roots, root)
    assert pf[0]["corpus_hits_by_keyword"] == {"DUV rule": {"data_files": 1}} and pf[0]["verdict"] == "researchable"
    monkeypatch.chdir(root)
    assert main(["search", "camp", "data", "DUV rule", "--params", "allies.nl.leak"]) == 0  # the CLI reads evkit.toml's data_corpus
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["source_id"] == other


def test_blind_skips_text_valued_parameters():
    """MATCH's parameter table has text rows (a country code, a switch); `evkit blind` crashed on them. They are no range to redact."""
    import pandas as pd

    from pipeline.evkit.cli import current_values

    pt = pd.DataFrame({"value_low": ["0.1", "", "-"], "value_central": ["0.5", "US", "3"], "value_high": ["0.9", "", "-"]}, index=["a", "b", "c"])
    assert current_values(pt) == {"a": [0.1, 0.5, 0.9], "b": [], "c": [3.0]}


def test_blind_writes_redacted_cards_for_the_verifier(tmp_path):
    """D-HC-08: campaign 1's verifier read current ranges in docs/evkit/cards/. blind copies the campaign's cards into verify/cards/
    with every "low | central | high" triple, range reference and the target's current values removed."""
    import json

    from pipeline.evkit.blind import write_cards

    camp = tmp_path / "camp"
    camp.mkdir()
    (camp / "packets.jsonl").write_text(json.dumps({"target_parameter": "a.x"}) + "\n")
    cards = tmp_path / "cards"
    cards.mkdir()
    (cards / "a.x.md").write_text("Rises from `b` (0.03 | 0.05 | 0.3) to the end. Current 2 | 4 | 12, judgement. Central 4 quarters.")
    (cards / "other.md").write_text("not copied")
    assert write_cards(camp, cards, {"a.x": [2.0, 4.0, 12.0]}) == (["a.x"], [])
    t = (camp / "verify" / "cards" / "a.x.md").read_text()
    assert "0.05" not in t and "| 4 |" not in t and "4 quarters" not in t and "[redacted range]" in t
    assert not (camp / "verify" / "cards" / "other.md").exists()


def test_a_rekey_points_a_misfiled_registration_to_its_campaign(tmp_path):
    """Campaign c7's plan was registered under a bare name resolved against the working directory. A re-key (appended once, with its
    reason) points the existing registration to the right campaign key, keeping the registration's own time; it never creates one."""
    import json

    import pytest

    from pipeline.evkit.ledger import registry_lookup, rekey

    reg = tmp_path / "plans.jsonl"
    reg.write_text(json.dumps({"plan_hash": "h1", "campaign": "../../c7", "t": "2026-10-23T06:56:30Z", "parameter": "x"}) + "\n")
    assert registry_lookup("h1", reg, "campaigns/c7") is None
    with pytest.raises(ValueError):
        rekey("h1", "../../other", "campaigns/c7", "why", reg)  # no such registration
    rekey("h1", "../../c7", "campaigns/c7", "bare name resolved against the cwd", reg)
    r = registry_lookup("h1", reg, "campaigns/c7")
    assert r["t"] == "2026-10-23T06:56:30Z" and r["rekeyed"]["from"] == "../../c7"
    with pytest.raises(ValueError):
        rekey("h1", "../../c7", "campaigns/c8", "again", reg)  # once per plan
    assert registry_lookup("h2", reg, "campaigns/c7") is None
