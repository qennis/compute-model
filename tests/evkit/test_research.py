"""evkit research helpers: plan-gated search, the definition check, preflight, the linter and the blind view."""

import pytest

from pipeline.evkit.ledger import Ledger
from pipeline.evkit.research import definition_check, lint, preflight, search


def test_search_requires_plan_and_autologs(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "S-aaaaaaaaaa-1234-v3.txt").write_text("grain-oriented electrical steel imports 90%")
    camp = tmp_path / "c"
    with pytest.raises(RuntimeError):
        search(camp, "corpus", "electrical steel", corpus)
    Ledger(camp / "ledger.jsonl").plan("p", {}, "a", "b", ["corpus: electrical steel"], ["x"], "stop")
    hits = search(camp, "corpus", "electrical steel", corpus)
    assert hits and hits[0]["source_id"] == "S-aaaaaaaaaa"
    recs = Ledger(camp / "ledger.jsonl").records()
    q = [r for r in recs if r["type"] == "query"][0]
    assert q["planned"] is True and any(r["type"] == "result" and r["disposition"] == "seen" for r in recs)


def test_definition_check_flags_placeholder():
    assert definition_check("west.tungsten.sub_end_yr", "Used only with model.west_hardware. Placeholder.")


def test_preflight_discovery_only(tmp_path):
    (tmp_path / "x.txt").write_text("nothing relevant")
    r = preflight(
        {
            "west.goes.dc_share": {
                "definition": "Data centres' share of grain-oriented electrical steel market demand in the US, by tonnage, latest year.",
                "keywords": ["electrical steel"],
            }
        },
        tmp_path,
    )
    assert r[0]["verdict"].startswith("discovery-only")


def test_lint_catches_import_share_against_supply():
    p = {
        "packet_id": "W",
        "target_parameter": "west.goes.supply_own",
        "quantity": "q",
        "value": 0.9,
        "unit": "share",
        "scale": "percent->fraction",
        "as_of": "2024",
        "capture_id": "C-x",
        "quote": "About 90% import reliance for high-grade GOES",
        "source_type": "news",
        "provenance": "independent",
        "direction": "widens",
        "extractor": "t",
    }
    assert any("inversion" in x for x in lint(p))


def test_blind_view_redacts_range():
    from pipeline.evkit.blind import blind_packet

    p = {
        "packet_id": "W",
        "direction": "widens",
        "quantity": "Import reliance 90%, implying supply below the 0.65 low end. Measured 2024.",
        "target_parameter": "x",
        "quote": "About 90% import reliance",
    }
    b = blind_packet(p, [0.65, 0.9, 1.5])
    assert "direction" not in b and "0.65" not in b["quantity"] and "low end" not in b["quantity"]
    assert b["quote"] == p["quote"]


def test_plan_queries_validated_and_refinements_planned(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "S-bbbbbbbbbb-1-v3.txt").write_text("excimer laser chamber lifetime 9 months at the fab")
    camp = tmp_path / "c"
    with pytest.raises(ValueError):
        Ledger(camp / "ledger.jsonl").plan("p", {}, "a", "b", [{"text": "no engine"}], ["x"], "stop")
    Ledger(camp / "ledger.jsonl").plan("p", {}, "a", "b", [{"engine": "corpus", "text": "excimer"}], ["x"], "stop")
    search(camp, "corpus", "excimer laser chamber", corpus, params=["p"])
    search(camp, "corpus", "no such thing at all", corpus, params=["p"])
    recs = Ledger(camp / "ledger.jsonl").records()
    q = [r for r in recs if r["type"] == "query"]
    assert q[0]["planned"] is True and q[1]["planned"] is False
    assert Ledger(camp / "ledger.jsonl").audit()["zero_hit_queries_by_param"] == {"p": 1}


def test_show_only_after_a_logged_hit(tmp_path):
    from pipeline.evkit.research import show

    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "S-cccccccccc-1-v3.txt").write_text("x" * 50 + " chamber life 9 months " + "y" * 50)
    camp = tmp_path / "c"
    Ledger(camp / "ledger.jsonl").plan("p", {}, "a", "b", ["corpus: chamber"], ["x"], "stop")
    with pytest.raises(PermissionError):
        show(camp, "S-cccccccccc", "chamber", corpus)
    search(camp, "corpus", "chamber", corpus)
    assert "9 months" in show(camp, "S-cccccccccc", "chamber", corpus)[0]
