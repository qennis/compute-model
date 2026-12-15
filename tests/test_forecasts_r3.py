"""Block VOL's F15 (D264): the third registration loads, is frozen without moving the earlier hashes, and reproduces from the run."""

from __future__ import annotations

import json

import yaml

from pipeline.validation import forecasts_r2 as r2
from pipeline.validation import forecasts_r3 as r3
from pipeline.validation.forecasts import FROZEN, OUT, frozen_hash


def test_f15_loads_with_every_field():
    doc = yaml.safe_load(OUT.read_text())
    (f,) = [f for f in doc["forecasts"] if f["id"] == "F15"]
    assert f["kind"] == "continuous" and f["scoring"] == "CRPS" and f["evidence"] and f["resolution_date"] == "2027-10-31"
    q = [f["predictive"][k] for k in ("q05", "q25", "q50", "q75", "q95")]
    assert q == sorted(q) and 0.2 < q[0] < q[-1] < 0.6
    assert [r["id"] for r in doc["registrations"]] == ["R2", "R3"]
    assert doc["resolutions"]["F15"] == {"observed": None, "resolved_on": None, "source": None, "condition_held": None}


def test_r3_is_frozen_and_an_edit_to_it_moves_only_its_own_hash():
    doc = yaml.safe_load(OUT.read_text())
    frozen = json.loads(FROZEN.read_text())
    assert frozen["registrations"]["R3"]["sha256"] == r3.reg_hash(doc, "R3")
    edited = yaml.safe_load(OUT.read_text())
    next(f for f in edited["forecasts"] if f["id"] == "F15")["predictive"]["q50"] += 1
    assert r3.reg_hash(edited, "R3") != r3.reg_hash(doc, "R3")
    assert r2.reg_hash(edited) == r2.reg_hash(doc) and frozen_hash(edited) == frozen_hash(doc)


def test_the_ensemble_and_quantiles_reproduce_from_the_run():
    assert r3.problems() == []
