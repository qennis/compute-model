"""PHASE7_STATUS.md's replication section (pipeline.reports.phase7_status; phase 7, G.4): every field of the record is shown."""

import json
from pathlib import Path

from pipeline.reports.phase7_status import replication_section

ROOT = Path(__file__).resolve().parents[1]


def _labels(d: dict) -> set[str]:
    out = set()
    for k, v in d.items():
        out.add(k.replace("_", " "))
        if isinstance(v, dict):
            out |= _labels(v)
    return out


def test_the_replication_section_has_a_row_per_replication_and_every_field_of_the_record():
    r = json.loads((ROOT / "docs" / "phase7" / "replication.json").read_text())
    text = "\n".join(replication_section(r))
    rows = [x for x in text.splitlines() if x.startswith("| `")]
    assert len(rows) == len(r["replications"]) and all(f"`{x['run_id']}`" in text for x in r["replications"])
    assert ("### From a fresh checkout (E.2)" in text) == ("fresh_checkout" in r) and ("### On a second platform (E.1)" in text) == ("second_platform" in r)
    elsewhere = {"what", "commit", "canonical run", "draws", "tolerance", "replications", "verdict", "fresh checkout", "second platform"}
    assert not [k for k in _labels({k: v for k, v in r.items() if k != "replications"}) - elsewhere if f"**{k}:**" not in text]
