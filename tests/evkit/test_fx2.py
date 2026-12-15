"""Block FX2 (D-HC-23; docs/hillclimb/readings/AR.md P1, P2, P5): resolutions in the ledger, the cross-page locator's limits, and the
card redaction of written ranges."""

import json

import pandas as pd
import pytest

from pipeline.evkit.blind import redact_card
from pipeline.evkit.cli import resolution_sha
from pipeline.evkit.extract import Document, Segment
from pipeline.evkit.locate import find_quote

from .test_cli_e2e import _needs_human_setup, run


def _ledger_resolutions(camp):
    return [r for r in (json.loads(x) for x in (camp / "ledger.jsonl").read_text().splitlines()) if r["type"] == "resolution"]


# ---- P1: resolutions in the ledger --------------------------------------------------------------------------------------------


def test_resolution_is_recorded_in_the_ledger_and_propose_reads_only_those(tmp_path, monkeypatch, capsys):
    """resolve records each resolution in the ledger with its line's hash; propose ignores a resolutions.jsonl line the ledger does
    not record (edited after it was recorded) and a second resolution of the same packet."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    run(
        tmp_path,
        "resolve",
        "camp",
        h["P1"],
        "--status",
        "accepted",
        "--grade",
        "B",
        "--mapped-low",
        "40",
        "--mapped-high",
        "40",
        "--by",
        "lead",
        "--reason",
        "fits as a lower bound",
    )
    line = json.loads((camp / "verify" / "resolutions.jsonl").read_text())
    (rec,) = _ledger_resolutions(camp)
    assert rec["packet_sha"] == h["P1"] and rec["resolution_sha"] == resolution_sha(line) and rec["answers_verdict"] == h["P1"]
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "P1" in set(pd.read_csv(camp / "claims.csv").claim_id)
    # a second line for the same packet, written by hand: refused, the first stands
    with open(camp / "verify" / "resolutions.jsonl", "a") as f:
        f.write(json.dumps({**line, "grade": "A", "reason": "upgraded by hand"}) + "\n")
    capsys.readouterr()
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "a second resolution of the same packet" in capsys.readouterr().out
    assert pd.read_csv(camp / "claims.csv").set_index("claim_id").loc["P1", "grade"] == "B"
    # the recorded line edited in place: not the line the ledger recorded, so ignored
    (camp / "verify" / "resolutions.jsonl").write_text(json.dumps({**line, "grade": "A"}) + "\n")
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "not recorded in the ledger" in capsys.readouterr().out
    assert "P1" not in set(pd.read_csv(camp / "claims.csv").claim_id)
    # the ledger alone refuses a second resolution through resolve, even with the file emptied
    (camp / "verify" / "resolutions.jsonl").write_text("")
    with pytest.raises(SystemExit, match="already resolved"):
        run(tmp_path, "resolve", "camp", h["P1"], "--status", "rejected", "--grade", "D", "--by", "lead", "--reason", "r")


def test_a_hand_written_resolution_of_a_signed_needs_human_verdict_is_ignored(tmp_path, monkeypatch, capsys):
    """P1's verdict is a signed needs-human verdict, but a resolutions.jsonl line the ledger does not record does not count."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    (camp / "verify" / "resolutions.jsonl").write_text(
        json.dumps(
            {"packet_id": "P1", "packet_sha": h["P1"], "status": "accepted", "grade": "A", "mapped_low": 40, "mapped_high": 40, "by": "lead", "reason": "r"}
        )
        + "\n"
    )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "REFUSED: resolution P1: not recorded in the ledger" in capsys.readouterr().out
    assert "P1" not in set(pd.read_csv(camp / "claims.csv").claim_id)


def test_refiles_needs_the_verifiers_key(tmp_path, monkeypatch):
    """--refiles answers another packet's needs-human verdict: that verdict must be signed, so the key must be there to check it."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    monkeypatch.delenv("EVKIT_VERIFIER_KEY")
    with pytest.raises(SystemExit, match="must be signed"):
        run(tmp_path, "resolve", "camp", h["P3"], "--refiles", h["P1"], "--status", "accepted", "--grade", "C", "--by", "lead", "--reason", "re-filed")
    assert not _ledger_resolutions(camp) and not (camp / "verify" / "resolutions.jsonl").exists()
    monkeypatch.setenv("EVKIT_VERIFIER_KEY", "k")
    run(tmp_path, "resolve", "camp", h["P3"], "--refiles", h["P1"], "--status", "accepted", "--grade", "C", "--by", "lead", "--reason", "re-filed")
    assert _ledger_resolutions(camp)[0]["refiles"] == h["P1"]


def test_refiles_in_propose_needs_the_key(tmp_path, monkeypatch, capsys):
    """A recorded re-filing is not applied by a propose run without the key (the answered verdict's signature is unchecked)."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    run(tmp_path, "resolve", "camp", h["P3"], "--refiles", h["P1"], "--status", "accepted", "--grade", "C", "--by", "lead", "--reason", "re-filed")
    monkeypatch.delenv("EVKIT_VERIFIER_KEY")
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "must be signed" in capsys.readouterr().out
    assert "P3" not in set(pd.read_csv(camp / "claims.csv").claim_id)


def test_record_resolutions_backfills_once(tmp_path, monkeypatch, capsys):
    """A resolution made before the ledger recorded them is recorded once, marked backfilled with the reason; propose then reads it.
    Two lines for one packet are refused."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    line = {
        "t": "2026-10-23T06:16:32Z",
        "packet_id": "P1",
        "packet_sha": h["P1"],
        "status": "accepted",
        "grade": "B",
        "mapping_expr": "",
        "mapped_low": 40,
        "mapped_high": 40,
        "primary": False,
        "refiles": "",
        "source_title": "",
        "source_date": "",
        "independence_key": "",
        "by": "lead",
        "reason": "fits",
        "answers_verdict": h["P1"],
    }
    (camp / "verify" / "resolutions.jsonl").write_text(json.dumps(line) + "\n" + json.dumps({**line, "grade": "A"}) + "\n")
    with pytest.raises(SystemExit, match="more than one resolution"):
        run(tmp_path, "record-resolutions", "camp", "--reason", "made before the ledger recorded resolutions")
    (camp / "verify" / "resolutions.jsonl").write_text(json.dumps(line) + "\n")
    with pytest.raises(SystemExit):
        run(tmp_path, "record-resolutions", "camp", "--reason", " ")
    run(tmp_path, "record-resolutions", "camp", "--reason", "made before the ledger recorded resolutions")
    (rec,) = _ledger_resolutions(camp)
    assert rec["backfilled"] == "made before the ledger recorded resolutions" and rec["resolution_sha"] == resolution_sha(line)
    run(tmp_path, "record-resolutions", "camp", "--reason", "again")
    assert len(_ledger_resolutions(camp)) == 1  # recorded once
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "P1" in set(pd.read_csv(camp / "claims.csv").claim_id)
    (camp / "verify" / "resolutions.jsonl").write_text(json.dumps({**line, "grade": "A"}) + "\n")
    with pytest.raises(SystemExit, match="differs from the line the ledger recorded"):
        run(tmp_path, "record-resolutions", "camp", "--reason", "again")


# ---- P2: the cross-page locator's limits ----------------------------------------------------------------------------------------

P1_TEXT = "Purchases of main raw materials in the reporting period were as follows. Total purchases 536,617.41 in 2025.\n"
P2_TEXT = "Inventory at 2025-12-31: raw materials 448,756.97 of book value.\n"
QUOTE = "Purchases of main raw materials in the reporting period ... Inventory at 2025-12-31: raw materials 448,756.97"


def _doc(far_page: int, extra: list[Segment] = ()) -> Document:
    return Document([Segment(P1_TEXT, "p.1", 1), *extra, Segment(P2_TEXT, f"p.{far_page}", far_page)], "pdf")


def test_cross_page_span_is_limited():
    assert find_quote(_doc(3), QUOTE).status in ("normalised", "fuzzy")
    assert find_quote(_doc(41), QUOTE).status in ("normalised", "fuzzy")  # 40 pages apart: inside the default limit (FX3, AR2 E4)
    assert find_quote(_doc(42), QUOTE).status == "not found"  # 41 pages apart: refused
    assert find_quote(_doc(97), QUOTE).status == "not found"  # c8's 96-page join would now be refused
    assert find_quote(_doc(202), QUOTE, max_page_span=500).status in ("normalised", "fuzzy")
    assert find_quote(_doc(5), QUOTE, max_page_span=2).status == "not found"


def test_cross_page_never_overrides_meaning_differs_on_one_page():
    """A single page that states the passage with a different number decides: no join of fragments from other pages replaces it."""
    differs = Segment("Purchases of main raw materials in the reporting period ... Inventory at 2025-12-31: raw materials 448,756.79 of book value.", "p.2", 2)
    qm = find_quote(_doc(3, [differs]), QUOTE)
    assert qm.status == "meaning differs" and qm.locator == "p.2"


# ---- P5: the card redaction of written ranges -----------------------------------------------------------------------------------


def test_redact_card_removes_written_ranges():
    card = (
        "Current: 1 | 6 | 16 quarters. The neighbouring row west.battery.stock_months is 0.5-1 months; another 0.5 to 1; a third "
        "2–4 and 3 — 5 and -1 to -0.5. Data for 2019-2025 and the 2025-12-31 balance; one figure 0.93 stays."
    )
    out = redact_card(card, [])
    for gone in ("1 | 6 | 16", "0.5-1", "0.5 to 1", "2–4", "3 — 5", "-1 to -0.5"):
        assert gone not in out, gone
    assert out.count("[redacted range]") == 6
    assert "2019-2025" in out and "2025-12-31" in out and "0.93" in out  # years and dates are not ranges


def test_redact_card_removes_unit_ranges_between_and_labelled_values():
    """Hill-climb FX3 (AR2 E3): percent and multiple ranges, "between a and b" and labelled low / central / high values."""
    card = (
        "Shares 50%-80% and 60 % to 90 %; a multiple 1.2x-1.8x and 2×–3×; between 0.6 and 1.8 of demand; a neighbour's row: "
        "low 0.6, central 0.85, high 0.97 (mode: 0.8). Between 2019 and 2025 the line grew; 12% of the fleet; 3 machines."
    )
    out = redact_card(card, [])
    for gone in ("50%-80%", "60 % to 90 %", "1.2x-1.8x", "2×–3×", "0.6 and 1.8", "0.85", "0.97", "0.8)"):
        assert gone not in out, (gone, out)
    assert "low [redacted]" in out and "central [redacted]" in out and "high [redacted]" in out
    assert "Between 2019 and 2025" in out and "12% of the fleet" in out and "3 machines" in out  # years and lone numbers kept


def test_a_later_verdict_is_logged_as_superseding_the_earlier_one(tmp_path, monkeypatch, capsys):
    """Hill-climb FX4 (AR3 P6): a second verdict for a packet is recorded in the ledger as a supersede record naming the replaced
    line (its number, hash, status and mapping) before it is appended; the earlier line is kept and propose reads the later one."""
    from pipeline.evkit.cli import resolution_sha

    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    vfile = camp / "verify" / "verdicts.jsonl"
    before = vfile.read_text().splitlines()
    old = json.loads(before[1])  # P2's accepted verdict, line 2
    new = {k: old[k] for k in ("packet_id", "packet_sha", "primary", "independence_key")} | {
        "status": "rejected",
        "grade": "D",
        "notes": "on a second reading the definition does not fit",
    }
    (tmp_path / "v.json").write_text(json.dumps(new))
    run(tmp_path, "verdict", "camp", "v.json")
    assert "supersedes 1 earlier verdict(s) of P2" in capsys.readouterr().out
    after = vfile.read_text().splitlines()
    assert after[:2] == before and len(after) == 3  # append-only: the earlier line kept
    (rec,) = [r for r in (json.loads(x) for x in (camp / "ledger.jsonl").read_text().splitlines()) if r["type"] == "supersede"]
    assert rec["what"] == "verdict" and rec["packet_id"] == "P2" and rec["packet_sha"] == h["P2"]
    assert rec["replaced"] == [
        {
            "line": 2,
            "line_sha": resolution_sha(old),
            "status": "accepted",
            "grade": "B",
            "kind": None,
            "mapping_expr": None,
            "mapped_low": None,
            "mapped_high": None,
        }
    ]
    assert rec["new"]["line"] == 3 and rec["new"]["status"] == "rejected" and rec["new"]["line_sha"] == resolution_sha(json.loads(after[2]))
    # a first verdict for a packet (P3) supersedes nothing
    (tmp_path / "v.json").write_text(json.dumps(new | {"packet_id": "P3", "packet_sha": h["P3"]}))
    run(tmp_path, "verdict", "camp", "v.json")
    assert sum(json.loads(x)["type"] == "supersede" for x in (camp / "ledger.jsonl").read_text().splitlines()) == 1


def test_redact_card_removes_slash_bracket_bound_and_percentile_forms():
    """Hill-climb FX4 (AR3 E10): the forms the third review found still visible."""
    card = (
        "A neighbour 0.6/0.85/0.97; another [0.6, 0.97] and (0.6, 0.85, 0.97); at least 0.6 and at most 0.97; no more than 12%; "
        "p5 0.6 p95 0.97; ≥ 0.6 and ≤ 0.97; >= 2 and <= 5; 0.6 ~ 0.97. One in 1/3 of fabs (2019) stays; 3 machines; p95 of what."
    )
    out = redact_card(card, [])
    for gone in (
        "0.6/0.85/0.97",
        "[0.6, 0.97]",
        "(0.6, 0.85, 0.97)",
        "least 0.6",
        "most 0.97",
        "than 12%",
        "p5 0.6",
        "p95 0.97",
        "≥ 0.6",
        "≤ 0.97",
        ">= 2",
        "<= 5",
        "0.6 ~ 0.97",
    ):
        assert gone not in out, (gone, out)
    for kept in ("1/3 of fabs", "(2019)", "3 machines", "p95 of what"):
        assert kept in out, (kept, out)


def test_write_cards_reports_targets_without_a_card(tmp_path, capsys):
    """Hill-climb FX4 (AR3 E10): a target with no card is reported (stderr and the return), not silently skipped."""
    import json

    from pipeline.evkit.blind import write_cards

    camp, cards = tmp_path / "camp", tmp_path / "cards"
    camp.mkdir()
    cards.mkdir()
    (camp / "packets.jsonl").write_text("".join(json.dumps({"target_parameter": t}) + "\n" for t in ("a.x", "b.y", "c.z")))
    (cards / "a.x.md").write_text("A card.")
    assert write_cards(camp, cards, {}) == (["a.x"], ["b.y", "c.z"])
    err = capsys.readouterr().err
    assert "b.y" in err and "c.z" in err and "a.x" not in err
