"""End to end through the CLI: plan -> query/result -> packet -> gate -> blind -> verdict -> propose -> claims.csv,
plus the review's C1 attack (a packet edited after gating) and C13 attack (a packet for an unplanned parameter)."""

import json

import pandas as pd

from pipeline.evkit.capture import Store, manual_capture
from pipeline.evkit.cli import main

FILL = "<p>Background paragraph about supply chains and fabs. </p>" * 40


def setup(tmp_path):
    (tmp_path / "evkit.toml").write_text('store = "store"\nuser_agent = "t (t@example.org)"\n')
    st = Store(tmp_path / "store")
    f = tmp_path / "src.html"
    f.write_text(
        "<html><body><p>Refined gallium output was 40 tonnes per year in 2025, the bulletin said.</p>"
        "<p>A second survey put refined gallium output at 44 tonnes per year in 2025.</p>" + FILL + "</body></html>"
    )
    c = manual_capture(st, f, "https://example.org/bulletin", "test")
    params = tmp_path / "params"
    params.mkdir()
    pd.DataFrame([{"param": "ga.output", "value_low": 10, "value_central": 30, "value_high": 90, "unit": "t"}]).to_csv(params / "p.csv", index=False)
    camp = tmp_path / "camp"
    camp.mkdir()
    (tmp_path / "plan.json").write_text(
        json.dumps(
            {
                "parameter": "ga.output",
                "current": {"ga.output": "10|30|90"},
                "narrows_if": "a statistic",
                "widens_if": "a conflicting one",
                "queries": ["corpus: gallium output"],
                "source_classes": ["statistics"],
                "stop_rule": "10 queries",
                "point_margins": {"ga.output": 0.2},
            }
        )
    )
    return st, c, camp, params


def run(tmp_path, *args):
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        return main(list(args))
    finally:
        os.chdir(cwd)


def packet(c, pid="P1", **kw):
    p = {
        "packet_id": pid,
        "target_parameter": "ga.output",
        "quantity": "refined gallium output",
        "value": 40,
        "unit": "t/yr",
        "as_of": "2025",
        "capture_id": c.capture_id,
        "query_id": "q001",
        "quote": "Refined gallium output was 40 tonnes per year in 2025",
        "source_type": "government",
        "provenance": "official",
        "direction": "narrows",
        "extractor": "r1",
    }
    p.update(kw)
    return p


def test_full_loop_and_attacks(tmp_path, capsys):
    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    run(tmp_path, "query", "camp", "q001", "corpus", "gallium output", "1")
    run(tmp_path, "result", "camp", "q001", "https://example.org/bulletin", "captured", "--capture", c.capture_id)
    with open(camp / "packets.jsonl", "w") as f:
        f.write(json.dumps(packet(c)) + "\n")
        f.write(json.dumps(packet(c, "P9", target_parameter="unplanned.param")) + "\n")
    run(tmp_path, "gate", "camp")
    gates = {g["packet_id"]: g for g in map(json.loads, (camp / "gates.jsonl").read_text().splitlines())}
    assert gates["P1"]["passed"]
    assert not gates["P9"]["passed"] and "not a planned parameter" in gates["P9"]["checks"]["G0"]

    run(tmp_path, "blind", "camp", "--params-dir", "params")
    from pipeline.evkit.claims import packet_sha

    blind = [json.loads(x) for x in (camp / "verify" / "packets_blind.jsonl").read_text().splitlines()]
    assert all("direction" not in b and not b["packet_id"].startswith("P") for b in blind)
    b1 = next(b for b in blind if b["packet_sha"] == packet_sha(packet(c)))
    (camp / "verify" / "verdicts.jsonl").write_text(
        json.dumps(
            {
                "packet_id": "P1",
                "packet_sha": b1["packet_sha"],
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
    prop = pd.read_csv(camp / "proposals.csv")
    assert prop.loc[0, "action"] == "narrow" and prop.loc[0, "after"] == "32 | 40 | 48"
    claims = pd.read_csv(camp / "claims.csv")
    assert list(claims.claim_id) == ["P1"]

    # C1: edit P1 after gating and verification (same id, new number and quote) -> not carried
    lines = (camp / "packets.jsonl").read_text().splitlines()
    lines[0] = json.dumps(packet(c, value=7, quote="A second survey put refined gallium output at 44 tonnes"))
    (camp / "packets.jsonl").write_text("\n".join(lines) + "\n")
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert pd.read_csv(camp / "claims.csv").empty

    # C1 variant: a second filing under the same id is refused at the gate
    with open(camp / "packets.jsonl", "a") as f:
        f.write(json.dumps(packet(c, value=44, quote="A second survey put refined gallium output at 44 tonnes")) + "\n")
    run(tmp_path, "gate", "camp")
    last = json.loads((camp / "gates.jsonl").read_text().splitlines()[-1])
    assert not last["passed"] and "appears" in last["checks"].get("ids", "")


def test_forged_gate_record_does_not_help(tmp_path, capsys):
    """Review 3 C2: a hand-written gates.jsonl line for an unplanned, unlogged packet must not reach the proposals."""
    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    from pipeline.evkit.claims import packet_sha

    bad = packet(c, "PX", target_parameter="ga.output", query_id="q999")
    (camp / "packets.jsonl").write_text(json.dumps(bad) + "\n")
    (camp / "gates.jsonl").write_text(
        json.dumps({"packet_id": "PX", "packet_sha": packet_sha(bad), "passed": True, "capture_id": c.capture_id, "checks": {}}) + "\n"
    )
    (camp / "verify").mkdir()
    (camp / "verify" / "verdicts.jsonl").write_text(
        json.dumps(
            {
                "packet_id": "PX",
                "packet_sha": packet_sha(bad),
                "status": "accepted",
                "grade": "A",
                "primary": True,
                "independence_key": "x",
                "matched_independent_copy": True,
                "notes": "n",
            }
        )
        + "\n"
    )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert pd.read_csv(camp / "claims.csv").empty
    assert "REFUSED" in capsys.readouterr().out


def test_same_document_is_one_source(tmp_path):
    """Review 3 M1/M2: two grade-B packets from one capture are one source; one B never narrows alone."""
    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    run(tmp_path, "query", "camp", "q001", "corpus", "gallium output", "1")
    run(tmp_path, "result", "camp", "q001", "https://example.org/bulletin", "captured", "--capture", c.capture_id)
    p1 = packet(c, "P1", value=None, low=40, high=44, quote="Refined gallium output was 40 tonnes per year in 2025 ... refined gallium output at 44 tonnes")
    p2 = packet(
        c, "P2", value=None, low=40, high=44, quote="Refined gallium output was 40 tonnes per year in 2025 ... refined gallium output at 44 tonnes per year"
    )
    (camp / "packets.jsonl").write_text(json.dumps(p1) + "\n" + json.dumps(p2) + "\n")
    run(tmp_path, "gate", "camp")
    run(tmp_path, "blind", "camp", "--params-dir", "params")
    from pipeline.evkit.claims import packet_sha

    with open(camp / "verify" / "verdicts.jsonl", "w") as f:
        for p, k in ((p1, "analysts A"), (p2, "analysts B")):
            f.write(
                json.dumps(
                    {
                        "packet_id": p["packet_id"],
                        "packet_sha": packet_sha(p),
                        "status": "accepted",
                        "grade": "B",
                        "primary": True,
                        "independence_key": k,
                        "notes": "n",
                    }
                )
                + "\n"
            )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    prop = pd.read_csv(camp / "proposals.csv")
    assert prop.loc[0, "action"] != "narrow" and prop.loc[0, "independent_sources"] == 1


def test_review4_mirror_copy_and_typed_grouping(tmp_path):
    """Review 4: the same bytes under a second URL are one source; a group space typed into a quote cannot turn
    'Line 3 400 tonnes' into 3,400."""
    st, c, camp, params = setup(tmp_path)
    f = tmp_path / "src.html"
    c2 = manual_capture(st, f, "https://mirror.example.net/copy", "same bytes")
    assert c2.payload_sha256 == c.payload_sha256 and c2.capture_id != c.capture_id
    from pipeline.evkit.claims import ClaimPacket, verify_packet

    g = tmp_path / "line.html"
    g.write_text("<html><body><p>Output at Line 3 400 tonnes of refined gallium in 2025, said the plant.</p>" + FILL + "</body></html>")
    c3 = manual_capture(st, g, "https://example.org/line", "t")
    p = ClaimPacket(
        packet_id="Q",
        target_parameter="ga.output",
        quantity="q",
        value=3400,
        unit="t",
        as_of="2025",
        capture_id=c3.capture_id,
        quote="Output at Line 3 400 tonnes of refined gallium in 2025",
        source_type="government",
        provenance="official",
        extractor="r",
        query_id="q001",
    )
    assert not verify_packet(p, st).passed


def _needs_human_setup(tmp_path, monkeypatch, key="k"):
    """P1 (40 t) needs-human, P2 (44 t) accepted, P3 (44 t, a re-filing of P1) not yet seen by the verifier; signed verdicts."""
    from pipeline.evkit.claims import packet_sha
    from pipeline.evkit.cli import verdict_sig

    monkeypatch.setenv("EVKIT_VERIFIER_KEY", key)
    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    run(tmp_path, "query", "camp", "q001", "corpus", "gallium output", "1")
    run(tmp_path, "result", "camp", "q001", "https://example.org/bulletin", "captured", "--capture", c.capture_id)
    q44 = "A second survey put refined gallium output at 44 tonnes per year in 2025"
    p1, p2, p3 = packet(c, "P1"), packet(c, "P2", value=44, quote=q44), packet(c, "P3", value=44, quote=q44 + ".")
    (camp / "packets.jsonl").write_text("".join(json.dumps(p) + "\n" for p in (p1, p2, p3)))
    run(tmp_path, "gate", "camp")
    (camp / "verify").mkdir()
    with open(camp / "verify" / "verdicts.jsonl", "w") as f:
        for p, st_ in ((p1, "needs-human"), (p2, "accepted")):
            v = {
                "packet_id": p["packet_id"],
                "packet_sha": packet_sha(p),
                "status": st_,
                "grade": "B",
                "primary": False,
                "independence_key": "bulletin",
                "notes": "definition fit is a person's call",
            }
            v["sig"] = verdict_sig(v, key)
            f.write(json.dumps(v) + "\n")
    return camp, {p["packet_id"]: packet_sha(p) for p in (p1, p2, p3)}


def test_resolve_refused_unless_needs_human(tmp_path, monkeypatch):
    import pytest

    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="not needs-human"):
        run(tmp_path, "resolve", "camp", h["P2"], "--status", "rejected", "--grade", "D", "--by", "lead", "--reason", "r")
    with pytest.raises(SystemExit, match="no verifier verdict"):
        run(tmp_path, "resolve", "camp", h["P3"], "--status", "accepted", "--grade", "B", "--by", "lead", "--reason", "r")
    with pytest.raises(SystemExit, match="re-filed packet"):  # --refiles must point at a needs-human verdict
        run(tmp_path, "resolve", "camp", h["P3"], "--refiles", h["P2"], "--status", "accepted", "--grade", "B", "--by", "lead", "--reason", "r")
    with pytest.raises(SystemExit, match="mapped bound"):  # the mapped bounds must follow from the gated number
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
            "30",
            "--mapped-high",
            "30",
            "--by",
            "lead",
            "--reason",
            "r",
        )
    assert not (camp / "verify" / "resolutions.jsonl").exists()
    before = (camp / "verify" / "verdicts.jsonl").read_text()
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
    assert (camp / "verify" / "verdicts.jsonl").read_text() == before  # verdicts are never altered
    with pytest.raises(SystemExit, match="already resolved"):
        run(tmp_path, "resolve", "camp", h["P1"], "--status", "rejected", "--grade", "D", "--by", "lead", "--reason", "r")


def test_propose_carries_resolved_and_not_unresolved(tmp_path, monkeypatch):
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert list(pd.read_csv(camp / "claims.csv").claim_id) == ["P2"]  # an unresolved needs-human packet stays out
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
    run(
        tmp_path,
        "resolve",
        "camp",
        h["P3"],
        "--refiles",
        h["P1"],
        "--status",
        "accepted",
        "--grade",
        "C",
        "--by",
        "lead",
        "--reason",
        "re-filed against the original",
        "--source-title",
        "the bulletin",
    )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    claims = pd.read_csv(camp / "claims.csv").set_index("claim_id")
    assert sorted(claims.index) == ["P1", "P2", "P3"]
    assert claims.loc["P1", "verifier_notes"].startswith("needs-human (blind verifier), accepted by the lead: fits as a lower bound")
    assert claims.loc["P1", "verifier_status"] == "accepted" and claims.loc["P1", "grade"] == "B"
    assert "re-filed from packet " + h["P1"] in claims.loc["P3", "verifier_notes"]
    assert claims.loc["P3", "grade"] == "C" and claims.loc["P3", "source_title"] == "the bulletin"
    assert "definition fit is a person's call" in claims.loc["P2", "verifier_notes"]


def test_forged_resolution_of_an_unsigned_verdict_is_ignored(tmp_path, monkeypatch, capsys):
    """A hand-written resolutions.jsonl line cannot accept a packet whose signed verdict is not needs-human."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    with open(camp / "verify" / "verdicts.jsonl", "a") as f:  # a needs-human verdict for P3 without the key's signature
        f.write(
            json.dumps(
                {"packet_id": "P3", "packet_sha": h["P3"], "status": "needs-human", "grade": "B", "primary": False, "independence_key": "x", "notes": "n"}
            )
            + "\n"
        )
    (camp / "verify" / "resolutions.jsonl").write_text(
        json.dumps({"packet_id": "P3", "packet_sha": h["P3"], "status": "accepted", "grade": "A", "by": "lead", "reason": "r"}) + "\n"
    )
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    assert "P3" not in set(pd.read_csv(camp / "claims.csv").claim_id)
    assert "REFUSED: resolution P3" in capsys.readouterr().out


def test_kind_from_verdict_and_resolution(tmp_path, monkeypatch):
    """Block RR: `evkit resolve --kind` and a verdict's `kind` reach the range rule and claims.csv; no kind = point."""
    import pytest

    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    with pytest.raises(SystemExit):
        run(tmp_path, "resolve", "camp", h["P1"], "--status", "accepted", "--grade", "B", "--kind", "estimate", "--by", "lead", "--reason", "r")
    run(
        tmp_path,
        "resolve",
        "camp",
        h["P1"],
        "--status",
        "accepted",
        "--grade",
        "B",
        "--kind",
        "attainable",
        "--by",
        "lead",
        "--reason",
        "an observed instance, not an estimate",
    )
    assert json.loads((camp / "verify" / "resolutions.jsonl").read_text())["kind"] == "attainable"
    run(tmp_path, "propose", "camp", "--params-dir", "params")
    claims = pd.read_csv(camp / "claims.csv").set_index("claim_id")
    assert claims.loc["P1", "uncertainty_type"] == "attainable" and claims.loc["P2", "uncertainty_type"] == "point"
    prop = pd.read_csv(camp / "proposals.csv")
    assert "attainable values P1 40" in prop.loc[0, "note"] and set(prop.loc[0, "basis"].split(";")) == {"P1", "P2"}
    # the verifier's verdict carries a kind too, validated before it is written
    v = {
        "packet_id": "P3",
        "packet_sha": h["P3"],
        "status": "accepted",
        "grade": "B",
        "primary": False,
        "independence_key": "bulletin",
        "notes": "n",
        "kind": "maximum",
    }
    (tmp_path / "v.json").write_text(json.dumps(v))
    with pytest.raises(ValueError):
        run(tmp_path, "verdict", "camp", "v.json")
    (tmp_path / "v.json").write_text(json.dumps({**v, "kind": "upper_bound"}))
    run(tmp_path, "verdict", "camp", "v.json")
    assert json.loads((camp / "verify" / "verdicts.jsonl").read_text().splitlines()[-1])["kind"] == "upper_bound"


def test_regate_gates_again_only_packets_whose_last_gating_failed(tmp_path, capsys):
    """A packet that failed for a reason since fixed (here: its query not yet logged) passes on --regate; a passed one is left alone."""
    st, c, camp, params = setup(tmp_path)
    run(tmp_path, "plan", "camp", "plan.json")
    (camp / "packets.jsonl").write_text(json.dumps(packet(c)) + "\n")
    run(tmp_path, "gate", "camp")
    assert not json.loads((camp / "gates.jsonl").read_text().splitlines()[-1])["passed"]
    run(tmp_path, "query", "camp", "q001", "corpus", "gallium output", "1")
    run(tmp_path, "result", "camp", "q001", "https://example.org/bulletin", "captured", "--capture", c.capture_id)
    run(tmp_path, "gate", "camp")
    assert len((camp / "gates.jsonl").read_text().splitlines()) == 1  # without --regate nothing is gated again
    run(tmp_path, "gate", "camp", "--regate")
    assert json.loads((camp / "gates.jsonl").read_text().splitlines()[-1])["passed"]
    run(tmp_path, "gate", "camp", "--regate")
    assert len((camp / "gates.jsonl").read_text().splitlines()) == 2  # a passed packet is not gated again
