"""Phase 8b's report steps (model.p8bout; docs/prompts/TOY_MODEL_PHASE8B_Q8.md 6.3, 6.4) and PHASE8B_STATUS.md's inputs
(pipeline.reports.phase8b_status): the certification x BIS response grid reports only coherent pairs, a response that leaves the reach
as drawn equals the unspecified rows, every counsel reading is a model setting traced to its rows of COUNSEL_MAP.csv, and the readings
of a question run on the same draws."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import cert, p8bout, phase2, reach
from model.core import load_params, make_grid, ranged
from pipeline.reports import phase8b_status as status

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def test_each_response_goes_with_its_coherent_scenarios():
    assert p8bout.coherent("unspecified") == list(cert.SCENARIOS)
    assert p8bout.coherent("R-direct") == p8bout.coherent("R-component") == ["C-B-fast", "C-B-slow", "C-B-partial"]
    assert p8bout.coherent("R-slow") == ["C-B-slow"] and p8bout.coherent("R-modify") == ["C-B-partial"]
    C = p8bout.combinations()
    assert len(C) == len(cert.SCENARIOS) * len(reach.RESPONSES)
    assert set(C[C.status == "incoherent"].apply(lambda r: (r.cert, r.response), axis=1)) == {
        ("C-B-fast", "R-slow"),
        ("C-B-fast", "R-modify"),
        ("C-B-slow", "R-modify"),
        ("C-B-partial", "R-slow"),
    }
    assert (C[C.cert.isin(["C-A", "C-none"]) & (C.response != "unspecified")].reported == "as unspecified").all()


def test_regime_and_policy_of_a_pair():
    assert p8bout.regime_policy("M") == ("hold", "none")
    assert p8bout.regime_policy("M-full") == ("hold", "full")
    assert p8bout.regime_policy("M-fold") == ("fold", "none")
    assert p8bout.regime_policy("M-floor-fold") == ("fold", "floor")


def test_response_cfg_runs_the_default_scenario_as_the_pair_itself(setup):
    cfg, _, _ = setup
    pairs = [("M", "TC"), ("M-fold", "TCf")]
    c = p8bout.response_cfg(cfg, "R-direct", p8bout.coherent("R-direct"), pairs)
    assert c["model"]["bis_response"] == "R-direct" and phase2.cert_default(c) == "C-B-slow"  # D-HC-49: S. 4281's own timing
    assert {a for a, _, _, _ in phase2.cert_pairs(c)} == {"M~C-B-fast", "M~C-B-partial", "M-fold~C-B-fast", "M-fold~C-B-partial"}
    c = p8bout.response_cfg(cfg, "R-modify", ["C-B-partial"], pairs)  # the default (C-B-slow) is incoherent with R-modify: not run
    assert phase2.cert_default(c) == "C-B-partial" and phase2.cert_pairs(c) == []
    assert c["model"]["smic_op"] == "defect" and c["model"]["setup_p"] == "central"


# --- the counsel readings ----------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def readings(setup):
    cfg, _, _ = setup
    return p8bout.load_readings(cfg)


def test_every_counsel_question_has_readings_traced_to_the_map(setup, readings):
    cfg, table, _ = setup
    M = pd.read_csv(ROOT / "docs" / "phase8b" / "COUNSEL_MAP.csv", dtype=str, keep_default_na=False)
    assert list(readings) == [f"Q{i}" for i in range(1, 13)]
    used = set()
    for qid, q in readings.items():
        assert len(q["readings"]) >= 2, qid
        for rd in q["readings"]:
            assert rd["source"], (qid, rd["reading"])
            for n in rd["source"]:
                assert M.iloc[n - 1].counsel_q == qid, (qid, n)
                used.add(n)
            for k in {**(q.get("base") or {}), **(rd.get("set") or {})}:
                assert k in cfg["model"], (qid, k)  # a switch the model has
            for name, end in (rd.get("hold") or {}).items():
                assert end in ("low", "central", "high"), (qid, name)
                assert name in ranged(table), (qid, name)  # a ranged row: holding it is a setting
    # every row of the map that moves a setting is used by some reading, or said in the question's `unread`
    for i, r in M.iterrows():
        n = i + 1
        if n not in used:
            text = readings[r.counsel_q].get("unread", "")
            assert (
                any(tok in text for tok in r.parameter_or_switch.replace(";", " ").split() if "." in tok)
                or r.reading == "either"
                or "model.bis_response" in r.parameter_or_switch
                or "cert_scenario" in r.parameter_or_switch
            ), (n, r.parameter_or_switch)


def test_the_cert_scenarios_the_readings_set_are_valid(setup, readings):
    cfg, table, _ = setup
    for qid, q in readings.items():
        for rd in q["readings"]:
            model, _ = p8bout.reading_setting(table, cfg, q, rd)
            c = dict(cfg, model={**cfg["model"], **model})
            for ally in cert.ALLIES:
                assert cert.scenario_of(c, ally) in cert.SCENARIOS, (qid, rd["reading"], ally)


def test_held_values_are_the_rows_own_ends(setup):
    _, table, _ = setup
    v = p8bout.held_values(table, {"reach.cb.ally_home": "low", "reach.us.us_firm": "high", "NL.service_reach_if_NL_adopts_denial": "central"})
    assert v == {
        "reach.cb.ally_home": float(table.loc["reach.cb.ally_home", "value_low"]),
        "reach.us.us_firm": float(table.loc["reach.us.us_firm", "value_high"]),
        "NL.service_reach_if_NL_adopts_denial": float(table.loc["NL.service_reach_if_NL_adopts_denial", "value_central"]),
    }


def test_spread_is_between_the_readings_medians():
    a, b = np.zeros((3, 17)), np.zeros((3, 17))  # draws x quarters
    a[:, 16] = [1, 2, 3]  # reading 1 at 16 quarters (median 2)
    b[:, 16] = [4, 4, 7]  # reading 2: median 4; paired spread 3, 2, 4 (median 3)
    draws = {("Qx", "M", "TC"): [a, b]}
    R = pd.DataFrame([dict(question="Qx", allied="M", retaliation="TC", reading=r, settings=s, held="") for r, s in (("one", "a"), ("two", "b"))])
    Q = {"Qx": {"title": "t", "readings": [{"reading": "one"}, {"reading": "two"}]}}
    S = p8bout.spread(R, draws, Q, [16])
    r = S.iloc[0]
    assert r.spread == 2.0 and r.paired_spread_p50 == 3.0 and r.low_reading == "one" and r.high_reading == "two" and r.moves_a_setting


@pytest.mark.slow
def test_responses_and_readings_on_the_same_draws(setup, tmp_path):
    cfg, table, grid = setup
    cfg = dict(
        cfg,
        stochastic=dict(cfg["stochastic"], draws=8),
        morris=dict(cfg["morris"], workers=2),
        phase8b=dict(cfg["phase8b"], headline_pairs=[["M", "TC"]], counsel_pairs=[["M", "TC"]], quarters=[16]),
    )
    res = p8bout.headline(table, cfg, grid, tmp_path)
    g = res[(res.series == "relative_installed") & (res.q_since_cut == 16)].set_index(["cert", "response"])
    assert g.loc[("C-B-slow", "R-slow"), "p50"] == g.loc[("C-B-slow", "unspecified"), "p50"]  # R-slow leaves the reach as drawn
    assert g.loc[("C-B-partial", "R-modify"), "p50"] == g.loc[("C-B-partial", "unspecified"), "p50"]
    assert g.loc[("C-B-fast", "R-component"), "p50"] <= g.loc[("C-B-fast", "unspecified"), "p50"] <= g.loc[("C-B-fast", "R-direct"), "p50"]
    assert set(g.index) == {(c, r) for c, r, s in reach.combinations() if s == "coherent"}
    assert (tmp_path / "cert_headline8b_combinations.csv").exists()


# --- the status ----------------------------------------------------------------------------------------------------------------


def test_counsel_tags_read_the_first_sentence():
    assert status.counsel_tags("Grade C. counsel_q: Q7; Q6.") == ["Q6", "Q7"]
    assert status.counsel_tags("counsel_q: Q5 (as the 3(c)(1) cell), Q8 (J1 narrows it).") == ["Q5", "Q8"]
    assert status.counsel_tags("counsel_q: Q7 (an implied reasonable time); Q6 (the APA overlay). Derived from t.allied_rule (Q9).") == ["Q6", "Q7"]
    assert status.counsel_tags("counsel_q: none (EAR plain text).") == []
    assert status.counsel_tags("no tag here, Q3") == []


def test_every_tagged_parameter_is_a_row():
    T = status.tagged()
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    assert set(T.param) <= set(D.param_id)
    assert {"reach.cb.ally_home", "reach.us.a5_us"} <= set(T[T.question == "Q5"].param)
    assert "t.apa_overlay" in set(T[T.question == "Q6"].param)


def test_the_status_items_cover_every_numbered_item_of_the_prompt():
    items = yaml.safe_load((ROOT / "docs" / "phase8b" / "items.yaml").read_text())["items"]
    ids = [it["id"] for it in items]
    want = (
        ["1.1", "1.2", "1.3", "2.1", "2.2", "2.3", "2.4", "2.5"]
        + [f"3.{i}" for i in range(1, 8)]
        + ["4"]
        + [f"5.{i}" for i in range(1, 5)]
        + [f"6.{i}" for i in range(1, 6)]
    )
    assert [i for i in want if i not in ids] == []
    assert all(it["status"] in ("done", "partly done", "not done", "pending") for it in items)


def test_cert_tables_mark_the_bounding_pair_and_the_incoherent_pairs():
    rows = [
        dict(response=r, cert=c, regime="hold", policy="none", series="relative_installed", q_since_cut=16, p05=0.0, p50=1.0, p95=2.0)
        for c, r, s in reach.combinations()
        if s == "coherent"
    ]
    lines = status.cert_tables(pd.DataFrame(rows), p8bout.combinations())
    row = next(ln for ln in lines if ln.startswith("| hold | C-B-fast"))
    assert "**(b)**" in row and "incoherent" in row
    assert "as unspecified" in next(ln for ln in lines if ln.startswith("| hold | C-none"))
