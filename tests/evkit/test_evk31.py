"""EVKIT 3.1 (evkit prompt items 3.1, 3.4, 3.5) as recorded in the repository: every re-checked row names the capture its quote was
read from, the capture is in the raw layer's captures manifest, the derivations read the re-checked rows, and the source registry's
corrections apply. Reads the tracked tables only."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "evidence" / "tables"


def _csv(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def test_every_evk31_row_names_a_capture_in_the_raw_layer_manifest():
    E = _csv(T / "evidence.csv")
    C = _csv(ROOT / "raw" / "manifests" / "captures.csv").set_index("capture_id")
    rows = E[E.collection == "EVK31"]
    assert len(rows) == 159  # 155 re-checks and 4 values put in their quotes
    for r in rows.itertuples():
        lf = json.loads(r.legacy_fields)
        cid = lf["capture_id"]
        assert cid in C.index and C.loc[cid, "source_id"] == r.source_id, r.evidence_id
        assert lf["supersedes"] and r.notes.startswith(f"supersedes {lf['supersedes']}. Corrects {lf['supersedes']}: ")


def test_no_derivation_reads_a_row_evk31_supersedes():
    E = _csv(T / "evidence.csv")
    old = {json.loads(lf)["supersedes"] for lf in E[E.collection == "EVK31"].legacy_fields}
    D = _csv(T / "derivations.csv")
    stale = {(p, i) for p, ids in zip(D.param_id, D.evidence_ids) for i in ids.split(";") if i in old}
    assert stale == set()


def test_the_mislabelled_cts_title_is_corrected():
    from pipeline.evidence.source_corrections import corrected

    S = corrected(_csv(T / "sources.csv"), T).set_index("source_id")
    assert S.loc["S-be3e39e356", "title"].startswith("SemiAnalysis, Huawei Ascend Production Ramp")
    assert not any(S.loc[s, "title"].startswith("sourcing/") for s in S.index if S.loc[s, "kind"] == "url")
