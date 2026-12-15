"""The kit's trial 2, ported (pipeline.evkit.relocate): rows the project's quote check accepts and evkit's locator refuses."""

import json

import pandas as pd

from pipeline.evidence import quote_check as qc
from pipeline.evkit import relocate as R

PAD = " Background on fabs, tools and supply chains." * 20


def _root(tmp_path):
    src = tmp_path / "raw" / "sources"
    pages = {
        "S-a": "<html><body><p>Capital expenditure was RMB52.8 billion, up 176% YoY." + PAD + "</p></body></html>",
        "S-b": "<html><body><p>The fleet reached 1,250 immersion systems at year end, up from 1,100." + PAD + "</p></body></html>",
        "S-c": "<html><body><p>Shipments of scanners to China did not fall in 2025. Demand rose sharply in China." + PAD + "</p></body></html>",
    }
    man = []
    for sid, html in pages.items():
        (src / sid).mkdir(parents=True)
        (src / sid / "payload.html").write_text(html)
        man.append(dict(source_id=sid, archive_path=f"raw/sources/{sid}/payload.html", content_type="text/html"))
    (tmp_path / "raw" / "manifests").mkdir(parents=True)
    pd.DataFrame(man).to_csv(tmp_path / "raw" / "manifests" / "sources.csv", index=False)
    ev = pd.DataFrame(
        [
            dict(
                evidence_id="E1",
                source_id="S-a",
                grade="C",
                value="52.8",
                low="",
                high="",
                quote="Capital expenditure was RMB 52.8 billion, up 176% YoY",
                legacy_fields=json.dumps({}),
            ),
            dict(
                evidence_id="E2",
                source_id="S-b",
                grade="A",
                value="250",
                low="",
                high="",  # a digit dropped: 1,250 -> 250
                quote="The fleet reached 250 immersion systems at year end",
                legacy_fields=json.dumps({}),
            ),
            dict(
                evidence_id="E3",
                source_id="S-c",
                grade="B",
                value="",
                low="",
                high="",  # the elision drops 'did not'
                quote="Shipments of scanners to China ... fall in 2025. Demand rose sharply in China",
                legacy_fields=json.dumps({}),
            ),
            dict(
                evidence_id="E4",
                source_id="S-b",
                grade="A",
                value="1250",
                low="",
                high="",  # corrects E2
                quote="The fleet reached 1,250 immersion systems at year end",
                legacy_fields=json.dumps({"supersedes": "E2"}),
            ),
        ]
    )
    (tmp_path / "evidence" / "tables").mkdir(parents=True)
    ev.to_csv(tmp_path / "evidence" / "tables" / "evidence.csv", index=False)
    checks = pd.DataFrame(
        dict(
            evidence_id=["E1", "E2", "E3", "E4"],
            status=["normalised", "fuzzy", "exact", "exact"],
            similarity=[1.0, 0.95, 1.0, 1.0],
            text_basis="archived source (live capture)",
        )
    )
    return checks


def test_relocation_worklist(tmp_path, monkeypatch):
    checks = _root(tmp_path)
    monkeypatch.setattr(R, "ROOT", tmp_path)
    monkeypatch.setattr(qc, "ROOT", tmp_path)
    monkeypatch.setattr(qc, "TEXT", tmp_path / ".cache" / "source_text")
    rows = R.rows(tmp_path)
    assert list(rows.evidence_id) == ["E1", "E2", "E3", "E4"] and rows.archive_path.str.startswith("raw/sources/").all()
    assert list(rows.superseded_by) == ["", "E4", "", ""]
    out = R.run(checks, rows, workers=1)
    ev = dict(zip(out.evidence_id, out.evkit))
    assert ev["E1"] in ("exact", "normalised", "fuzzy")
    assert ev["E2"] == "meaning differs"
    assert ev["E3"] == "elision drops a negation"
    assert ev["E4"] == "exact"
    w = R.worklist(out)
    assert sorted(w.evidence_id) == ["E3"]  # E2 is refused, but E4 supersedes it
    assert {"evkit_basis", "evkit_note", "quote"} <= set(w.columns)
    cached = R.run(checks, rows, workers=1, cached_only=True)
    assert set(cached.evkit_basis) == {"cached text"}
