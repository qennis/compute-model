"""Block FC (D223): the second registration of forecasts (F8-F14) loads, is frozen, and reproduces from the canonical run's draws."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from pipeline.validation import forecasts_r2 as r2
from pipeline.validation.forecasts import FROZEN, OUT, frozen_hash


def _doc():
    return yaml.safe_load(OUT.read_text())


def test_the_new_forecasts_load_with_every_field_and_resolve_by_mid_2027():
    doc = _doc()
    ids = [f["id"] for f in doc["forecasts"]]
    assert ids == [f"F{i}" for i in range(1, 16)]  # F15: the third registration (R3, D264)
    reg = doc["registrations"][0]
    assert reg["id"] == "R2" and reg["forecasts"] == r2.IDS and reg["run"] == r2.RUN and reg["draws"] == 1000
    for f in (f for f in doc["forecasts"] if f["id"] in r2.IDS):
        assert f["kind"] == "continuous" and f["scoring"] == "CRPS" and f["condition"].endswith("void.") and f["evidence"]
        q = [f["predictive"][k] for k in ("q05", "q25", "q50", "q75", "q95")]
        assert q == sorted(q) and q[0] < q[-1]
        assert "2027-02-28" <= f["resolution_date"] <= "2027-08-31"
        assert doc["resolutions"][f["id"]] == {"observed": None, "resolved_on": None, "source": None, "condition_held": None}


def test_both_registrations_are_frozen_and_the_first_hash_ignores_later_ones():
    doc = _doc()
    frozen = json.loads(FROZEN.read_text())
    assert frozen["sha256"] == frozen_hash(doc) == "0e1f53ae7bb5ab503fb3a5890e9eb96855006cb866ad7f41c2af907eb42db049"
    assert frozen["registrations"]["R2"]["sha256"] == r2.reg_hash(doc)
    edited = yaml.safe_load(OUT.read_text())
    next(f for f in edited["forecasts"] if f["id"] == "F14")["predictive"]["q50"] += 1  # an edit to R2 changes R2's hash, not the first one's
    assert r2.reg_hash(edited) != r2.reg_hash(doc) and frozen_hash(edited) == frozen_hash(doc)
    edited["forecasts"][0]["predictive"]["q50"] += 1  # an edit to F1 changes the first hash
    assert frozen_hash(edited) != frozen_hash(doc)


def test_the_ensemble_and_quantiles_reproduce_from_the_run():
    assert r2.problems() == []


def test_the_mappings_use_the_fleets_of_the_rows_derivations():
    der = pd.read_csv(r2.ROOT / "evidence" / "tables" / "derivations.csv", dtype=str).set_index("param_id")
    inputs = json.loads(der.loc["etch.rate_q", "args"])["inputs"]
    assert inputs["c"][1] == r2.ETCH_2019_2025 and inputs["j"][1] == r2.ETCH_JA and r2.ETCH_FLEET == 12114
    assert r2.NL_FLEET == 1385.5
    D = pd.DataFrame(
        {"etch.rate_q": [0.033], "litho.M0": [16.0], "litho.N_W0": [390.0], "west.nd_magnet.origin_share": [0.85], "west.transformer.china_share": [0.04]}
    )
    e = r2.ensemble(D).iloc[0]
    assert np.isclose(e.F9, 0.033 * 12114) and np.isclose(e.F8, 1052 + 4 / 3 * e.F9)
    assert np.isclose(e.F11, 16 / 390 * 1385.5) and np.isclose(e.F10, 117 + 4 / 3 * e.F11)
    assert e.F12 == e.F13 == 0.85 and e.F14 == 0.04


def test_scoring_reads_every_registrations_ensemble():
    from pipeline.validation.score_forecasts import ensembles, score

    doc = _doc()
    ens = ensembles(doc)
    assert {f["id"] for f in doc["forecasts"] if f["kind"] == "continuous" or f["id"] == "F7"} <= set(ens.columns)
    doc["resolutions"]["F9"] = {"observed": 400, "resolved_on": "2027-05-01", "source": "test", "condition_held": True}
    doc["resolutions"]["F12"] = {"observed": 0.8, "resolved_on": "2027-03-01", "source": "test", "condition_held": False}
    out = score(doc, ens).set_index("id")
    assert out.loc["F9", "status"] == "scored" and out.loc["F9", "crps"] > 0 and 0 < out.loc["F9", "pit"] < 1
    assert out.loc["F12", "status"] == "void (condition failed)" and out.loc["F14", "status"] == "pending"
