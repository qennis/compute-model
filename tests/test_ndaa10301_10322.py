"""FY27 NDAA Secs. 10301-10306 (Chip Security Act), 10322 (ECRA enforcement) and 10311-10316 (BLADE) (D-RS-P3NDAA-01..03).

Pins, per provision: what it hits (the channel), when (the dates, in quarters), inertness where stated, and that the old entries
(the SA 6691 / sec. 6040 history and the old CSA measure) are unchanged. Text basis: the House text, H.R. 11244, 8 Dec 2026 5:30 pm (evkit
capture C-5395c35429c10b01, SECTIONS.csv); a value change goes through a new decision entry, not an edit here."""

from __future__ import annotations

import functools
import hashlib

import numpy as np
import pytest
import yaml

from library import LibraryError, default_context, load_library, to_model_inputs
from library.schema import STATUSES
from pipeline.restructure import policy_run as pr

ROOT = pr.ROOT
CSA, ENF, BLADE = "csa_ndaa10301", "enf_ndaa10322", "blade_ndaa10311"
DAY150_Q = 1.67  # enactment to day 150: the cut-start convention (scenario.cut_start_q)

# The history entries, byte for byte as at integration 51089fc7 (never edit them; add new entries).
OLD_FILES = {
    "library/policies/text_sa6691.yaml": "bcf3ea4cbcd0869d7867432440811f2576521fc439a1309f9d26e39788c3a503",
    "library/policies/match_ndaa6040.yaml": "770b4a64b9119da00d6d75867cc28ed776765390b179284b2ccf5a06262b1107",
    "library/policies/match_ndaa6040_text.yaml": "da9c0e43b794532469945a29801573f9c2f88ec1dac21308234424b98e75daa1",
    "library/policies/match_ndaa6040_text_measures.yaml": "7a813867b033403bfce93469a95bb5ffdd95250bca8f860249d73133cd93f1f6",
    "library/policies/match_ndaa6040_all_measures.yaml": "a286cf8aef4f2c20731c41d74888d36c7c0d99b71914b9d3c5771b919f91a17a",
    "library/policies/match_measures_all.yaml": "73fd266f5261a0b49a7d4ce5b1f93e44159304f16841a724f3a660ce9f4d5acb",
}
OLD_CSA_MEASURE = {"CHIPS_smuggled": 1, "reach:CHIPS_smuggled": "nonfab.smuggled.reach.NDAA", "lag:CHIPS_smuggled": "nonfab.smuggled.csa_lag_q"}


@functools.cache
def lib():
    return pr.library()


@functools.cache
def table():
    from model.core import load_params

    return load_params([ROOT / "params", ROOT / "params_resp"])  # the grid's PARAM_DIRS (the new rows are in params_resp/)


def row(name):
    r = table().loc[name]
    return float(r.value_low), float(r.value_central), float(r.value_high)


# --- the old entries are unchanged ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", sorted(OLD_FILES))
def test_old_entries_unchanged(path):
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == OLD_FILES[path]


def test_old_csa_measure_and_rows_unchanged():
    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    assert cfg["measures"]["CSA"] == OLD_CSA_MEASURE
    assert row("nonfab.smuggled.reach.NDAA") == (0.0, 0.25, 0.5)
    assert row("nonfab.smuggled.csa_lag_q") == (2.0, 2.33, 6.33)
    for i in ("text_sa6691", "match_ndaa6040", "match_ndaa6040_text", "match_ndaa6040_text_measures", "match_ndaa6040_all_measures"):
        assert lib().get(i)["status"] == "example"


def test_new_labels_use_the_final_section_numbers():
    for i, lab in (
        (CSA, "FY27 NDAA Secs. 10301-10306 (Chip Security Act)"),
        (ENF, "FY27 NDAA Sec. 10322 (ECRA enforcement)"),
        (BLADE, "FY27 NDAA Secs. 10311-10316 (BLADE)"),
    ):
        e = lib().get(i)
        assert e["label"] == lab and e["kind"] == "policy"
        assert not any(s in e["label"] + e.get("note", "") for s in ("6040", "SA 6691", "S.4281", "S. 4281"))


# --- Secs. 10301-10306: the Chip Security Act -----------------------------------------------------------------------------------


def test_csa_channel_is_the_smuggled_stream_only():
    mi = to_model_inputs(lib().get(CSA))
    assert lib().get(CSA)["status"] == "example"
    assert mi.c_A == {
        "CHIPS_smuggled": 1,
        "reach:CHIPS_smuggled": "nonfab.smuggled.reach.csa10301",
        "lag:CHIPS_smuggled": "nonfab.smuggled.csa10301_lag_q",
        "sunset": False,
    }
    assert mi.cfg_model == {} and mi.triggers == [] and mi.c_Z == {} and not mi.west_econ
    assert "measures" not in mi.cfg_model  # standalone: not through model.measures (one reach row per lever key)


def test_csa_size_and_dates_preregistered():
    reach, lag = row("nonfab.smuggled.reach.csa10301"), row("nonfab.smuggled.csa10301_lag_q")
    assert reach == (0.0, 0.2, 0.5)  # D-RS-P3NDAA-02a (the House text)
    assert lag == (2.0, 2.33, 6.33)
    # from enactment: Sec. 10306(a)(1) / (a)(3)(B), one year = 4 q (a month early, on time, a year late)
    assert np.allclose(np.array(lag) + DAY150_Q, (3.67, 4.0, 8.0), atol=0.005)


def test_csa_weaker_than_the_old_measure_same_timing():
    # weaker by the penalty split only (Sec. 10322(a) carries the penalty); the timing is SA 6691's on the text (D-RS-P3NDAA-02a)
    new_r, old_r = row("nonfab.smuggled.reach.csa10301"), row("nonfab.smuggled.reach.NDAA")
    new_l, old_l = row("nonfab.smuggled.csa10301_lag_q"), row("nonfab.smuggled.csa_lag_q")
    assert all(n <= o for n, o in zip(new_r, old_r)) and new_r[1] < old_r[1]
    assert new_l == old_l
    assert new_r[2] < row("nonfab.smuggled.reach")[2]  # below the generic enforcement reach's high, as the old row


@functools.cache
def _sim_setup():
    from model.core import apply_overrides, load_params, make_grid

    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    tab = apply_overrides(load_params([ROOT / cfg["params_dir"], ROOT / "params_resp"]), cfg.get("overrides"))
    return cfg, tab, make_grid(cfg["horizon"])


def test_csa_standalone_cuts_only_smuggling_from_its_lag():
    from model import batch, china
    from model.core import sample, sampling_args

    cfg, tab, grid = _sim_setup()
    c_A = to_model_inputs(lib().get(CSA)).c_A
    names, X = sample(tab, 3, 31, *sampling_args(cfg))
    P = batch.values_batch(tab, names, X)
    hit = 0
    for i in range(3):
        p = batch.draw(P, i)
        base = china.simulate(p, cfg, grid)
        s = china.simulate(p, cfg, grid, c_A, base=base)
        for k in s["nonfab"]:
            if k != "smuggled":
                assert np.allclose(s["nonfab"][k], base["nonfab"][k], rtol=1e-12, atol=0), k
        on = grid.cut_step(p) + grid.steps(p["nonfab.smuggled.csa10301_lag_q"])
        sm, b = s["nonfab"]["smuggled"], base["nonfab"]["smuggled"]
        assert np.allclose(sm[:on], b[:on], rtol=1e-12, atol=0)  # nothing before the requirement bites
        assert np.all(sm <= b + 1e-15)
        live = b[on:] > 0
        assert np.allclose(sm[on:][live], b[on:][live] * (1 - p["nonfab.smuggled.reach.csa10301"]), rtol=1e-9)
        hit += int(live.any() and p["nonfab.smuggled.reach.csa10301"] > 0)
    assert hit  # the check was not vacuous


# --- Sec. 10322 and Secs. 10311-10316: out of scope, inert -----------------------------------------------------------------------


@pytest.mark.parametrize("entry", [ENF, BLADE])
def test_out_of_scope_entries_are_inert(entry):
    e = lib().get(entry)
    assert e["status"] == "out_of_scope" and "out_of_scope" in STATUSES
    assert e["hits"] == {} and not e.get("model_flags") and not e.get("triggers") and e.get("base") is None
    mi = to_model_inputs(e)
    assert mi.c_A == {} and mi.c_Z == {} and mi.cfg_model == {} and mi.triggers == [] and not mi.west_econ
    assert len(e["note"].split()) > 20  # the reason is written
    assert entry not in lib().ids(status="example")


def test_enforcement_has_no_params_row():
    assert not [r for r in table().index if "10322" in r or r.endswith(".ECRA")]


def test_out_of_scope_must_stay_inert(tmp_path):
    (tmp_path / "policies").mkdir()
    bad = {
        "id": "x_oos",
        "kind": "policy",
        "label": "x",
        "status": "out_of_scope",
        "sources": ["D-RS-P3NDAA-01"],
        "hits": {"china": {"CHIPS_smuggled": {"value": 1, "source": "D-RS-P3NDAA-01"}}},
        "note": "a reason",
    }
    (tmp_path / "policies" / "x_oos.yaml").write_text(yaml.safe_dump(bad))
    with pytest.raises(LibraryError, match="out_of_scope"):
        load_library(tmp_path, default_context(extra_rows=tuple(pr.module_table().index)))
    bad.update(hits={}, note="")
    (tmp_path / "policies" / "x_oos.yaml").write_text(yaml.safe_dump(bad))
    with pytest.raises(LibraryError, match="reason"):
        load_library(tmp_path, default_context(extra_rows=tuple(pr.module_table().index)))


# --- the grid plan -------------------------------------------------------------------------------------------------------------


def test_plan_builds_csa_and_stubs_the_out_of_scope_entries():
    from grid.build import plan, setup

    cfg, _t, _g, L = setup()
    P = plan(L, cfg)
    core = {c["combo"]: c for c in P["core"]}
    assert {"csa_ndaa10301", "csa_ndaa10301+retal_tc"} <= set(core)
    assert core["csa_ndaa10301"]["retal"] == "R0" and core["csa_ndaa10301"]["c_A"]["CHIPS_smuggled"] == 1
    stubs = {s["entry"]: s for s in P["stub"]}
    for i in (ENF, BLADE):
        assert i in stubs and "out_of_scope" in stubs[i]["reason"]
        assert not any(c["entry"] == i for c in P["core"])
