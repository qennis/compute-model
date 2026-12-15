"""Tests of the validation code (reorganisation, step 7): forecast scoring and the freeze of registered forecasts."""

from __future__ import annotations

import numpy as np
import pytest


def test_crps_of_an_ensemble_matches_the_closed_form_for_a_normal():
    """CRPS of N(0,1) at y: y(2Phi(y) - 1) + 2phi(y) - 1/sqrt(pi); a large ensemble from it should come close."""
    import math

    from scipy.stats import norm

    from pipeline.validation.score_forecasts import brier, crps_ensemble, log_score

    x = norm.ppf((np.arange(20000) + 0.5) / 20000)
    for y in (-1.3, 0.0, 0.7, 2.5):
        exact = y * (2 * norm.cdf(y) - 1) + 2 * norm.pdf(y) - 1 / math.sqrt(math.pi)
        assert abs(crps_ensemble(x, y) - exact) < 2e-3
    assert crps_ensemble(np.array([1.0, 1.0]), 1.0) == 0.0
    assert brier(0.2, True) == pytest.approx(0.64) and log_score(0.2, False) == pytest.approx(-math.log(0.8))


def test_registered_forecasts_are_frozen():
    import json

    import yaml

    from pipeline.validation.forecasts import FROZEN, OUT, frozen_hash

    assert json.loads(FROZEN.read_text())["sha256"] == frozen_hash(yaml.safe_load(OUT.read_text()))


def test_cooke_scoring_weights_the_calibrated_expert_most():
    from pipeline.validation.cooke import selftest

    selftest()


def test_the_experts_questionnaire_has_no_seed_answers_and_every_question_once():
    import pandas as pd
    import yaml

    from pipeline.validation.elicitation_package import MODULES, QFILE, module_questions, paths

    doc = yaml.safe_load(QFILE.read_text())
    seen = []
    for module in MODULES:  # one copy per module (D-HC-03), each holding its own questions
        p = paths(module)
        key = pd.read_csv(p["key"])
        ids = [q["id"] for q in module_questions(doc, module)]
        assert sorted(key.question_id) == sorted(ids)
        seen += ids
        text = p["copy"].read_text()
        for q in doc["seed_questions"]:  # no seed answer of either module in either copy
            assert f"{q['answer']}" not in text.replace("2025", "").replace("2026", "").replace("2027", "")
        for q in doc["target_questions"] + (doc.get("spec_questions") or []):  # leg 2 (D-HC-38) too
            assert not q["parameter"] or q["parameter"] not in text
    assert sorted(seen) == sorted(q["id"] for q in doc["seed_questions"] + doc["target_questions"] + (doc.get("spec_questions") or []))


def test_the_west_module_holds_the_west_side_targets_and_its_own_captured_seeds():
    import yaml

    from pipeline.validation.elicitation_package import QFILE, module_questions

    doc = yaml.safe_load(QFILE.read_text())
    west = module_questions(doc, "west")
    # block WS (D-HC-03): the West-side targets (west.*) and only they; QV7: T42 alone; QV8: T53 (its exposure factor) alone; QV9: T53, T60, T61, T62; QV10: T53, T60, T65; ally.leakage.* and reach.* are equipment's
    assert {q["parameter"] for q in west if q["kind"] == "target"} == {q["parameter"] for q in doc["target_questions"] if q["parameter"].startswith("west.")}
    assert {q["id"] for q in west if q["kind"] == "target"} == {"T53", "T60", "T65"}
    seeds = [q for q in west if q["kind"] == "seed"]
    assert 6 <= len(seeds) <= 8
    for q in seeds:  # each answer quoted from an evkit capture, with its source
        assert q["captures"] and all(c.startswith("C-") for c in q["captures"]) and q["source"].strip()
    assert all(q["module"] == "equipment" for q in module_questions(doc, "equipment"))


def test_the_package_refuses_a_seed_answer_in_either_modules_copy_or_a_question_without_a_module(tmp_path):
    import yaml

    from pipeline.validation.elicitation_package import build, paths

    def doc(**west_target):
        t = dict(id="T2", kind="target", module="west", parameter="p.w", question="How long (quarters)?", unit="quarters")
        return dict(
            scenario="A scenario.",
            modules=dict(west=dict(uses_scenario=False)),
            seed_questions=[
                dict(id="S1", kind="seed", module="equipment", question="How many tools?", unit="tools", answer=1627),
                dict(id="S2", kind="seed", module="west", question="How many tonnes?", unit="t", answer=57401.342),
            ],
            target_questions=[dict(id="T1", kind="target", module="equipment", parameter="p.e", question="When?", unit="year"), t | west_target],
        )

    def run(d, sub):
        q = tmp_path / f"{sub}.yaml"
        q.write_text(yaml.safe_dump(d))
        build(q, tmp_path / sub, tmp_path / sub)
        return tmp_path / sub

    out = run(doc(), "ok")
    assert paths("equipment", out, out)["copy"].exists() and paths("west", out, out)["copy"].exists()
    assert "A scenario." in paths("equipment", out, out)["copy"].read_text()
    assert "A scenario." not in paths("west", out, out)["copy"].read_text()
    with pytest.raises(SystemExit, match="S1 in the west copy"):  # the equipment seed's answer in the West copy
        run(doc(question="Given 1,627 tools, how long?"), "leak_equipment_seed")
    with pytest.raises(SystemExit, match="S2 in the west copy"):  # the West seed's answer, with separators
        run(doc(question="Given 57,401.342 tonnes, how long?"), "leak_west_seed")
    assert not (tmp_path / "leak_west_seed").exists()  # nothing written on refusal
    with pytest.raises(SystemExit, match="no module"):
        run(doc(module="other"), "bad_module")
