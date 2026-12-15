"""Corrections to the source registry are append-only rows applied over sources.csv (evkit prompt item 3.5)."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from pipeline.evidence import source_corrections as sc

S = pd.DataFrame(
    [
        dict(
            source_id="S-0000000001",
            title="sourcing/CTS_DUV_2026.pdf (Brown and Khan 2026); https://x/p/a",
            source_type="analyst report",
            provenance_type="third-party commercial",
            csl_json=json.dumps({"id": "S-0000000001", "title": "old"}),
        )
    ]
)


def _write(tmp_path, rows):
    pd.DataFrame(rows, columns=sc.COLUMNS).to_csv(tmp_path / "source_corrections.csv", index=False)


def test_correction_applies_in_order_and_keeps_csl_in_step(tmp_path):
    _write(
        tmp_path,
        [
            dict(
                source_id="S-0000000001",
                field="title",
                before=S.title[0],
                after="Huawei Ascend Production Ramp",
                evidence="raw/sources/S-0000000001/payload.html <title>",
                date="2026-10-22",
                by="t",
                reason="r",
            ),
            dict(
                source_id="S-0000000001", field="title", before="Huawei Ascend Production Ramp", after="B", evidence="e", date="2026-10-22", by="t", reason="r"
            ),
        ],
    )
    out = sc.corrected(S, tmp_path)
    assert out.title[0] == "B" and json.loads(out.csl_json[0])["title"] == "B"
    assert S.title[0].startswith("sourcing/")  # the registry itself is not touched


def test_correction_must_name_the_current_value(tmp_path):
    _write(tmp_path, [dict(source_id="S-0000000001", field="title", before="something else", after="x", evidence="e", date="d", by="t", reason="r")])
    with pytest.raises(ValueError, match="not 'something else'"):
        sc.corrected(S, tmp_path)
    _write(tmp_path, [dict(source_id="S-0000000001", field="url", before="", after="x", evidence="e", date="d", by="t", reason="r")])
    assert "cannot be corrected here" in sc.problems(S, sc.load(tmp_path))[0]


def test_repository_corrections_apply():
    S = pd.read_csv(sc.TABLES / "sources.csv", dtype=str, keep_default_na=False)
    assert sc.problems(S, sc.load()) == []
