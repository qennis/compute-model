"""Lane A3 (D-RS-A3-01..08): the response entries (library/responses/). Structural checks only (no model run): each entry loads, maps to
the keys today's scenario names and named variants set, combines with a policy text without clashes, and the stubs are wired once
their flags exist. The numeric gate (bit for bit against today's names on the same draws) is pipeline/validation/a3_responses.py."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from library import LibraryError, load_library, load_vocab, to_model_inputs
from pipeline.validation.a3_responses import FLAG_GATE, FOLD, HOLD, REALLOC, combine, policy_core, today_name

ROOT = Path(__file__).resolve().parents[1]
WANTED = {
    "realloc_none",
    "realloc_mix",
    "realloc_floor",
    "realloc_full",
    "idle_tools",
    "idle_tools_net_ai",
    "buy_ahead",
    "buy_ahead_none",
    "demand_response",
    "demand_response_none",
    "service_local",
    "teardown",
    "fleet_takeover",
    "takeover_no_unlock",
    "resp_teardown_denial",
    "resp_teardown_denial_f",
    "resp_teardown_denial_s",
    "resp_aishengna",
    "resp_aishengna_f",
    "resp_aishengna_s",
    "resp_service_local_f",
    "resp_service_local_s",
}


@pytest.fixture(scope="module")
def lib():
    return load_library()


@pytest.fixture(scope="module")
def cfg():
    return yaml.safe_load((ROOT / "configs/toy.yaml").read_text())


def test_every_response_entry(lib):
    assert WANTED <= set(lib.ids(kind="response"))
    for i in WANTED:
        e = lib.get(i)
        assert e["kind"] == "response" and not (e["hits"] or {}).get("west") and not (e["hits"] or {}).get("west_econ"), i


def test_realloc_entries_set_the_scenario_key(lib, cfg):
    from model import phase2

    allied, _, _ = phase2.specs(dict(cfg, phase2=cfg["phase6"]))
    for pol, rid in REALLOC.items():
        mi = to_model_inputs(lib.get(rid))
        assert mi.c_A == {"realloc": pol} and mi.cfg_model == {}, rid
        for text, _ret in (HOLD, FOLD):
            c_A, flags = combine(lib, policy_core(allied[text], lib), [rid])
            assert c_A == allied[today_name(text, pol)] and flags == {}, (text, pol)


def test_flag_entries_equal_the_named_variants(lib, cfg):
    from model.scenarios import variant_cfg

    for rid, variant in FLAG_GATE.items():
        mi = to_model_inputs(lib.get(rid))
        assert mi.c_A == {}, rid
        assert dict(cfg["model"], **mi.cfg_model) == variant_cfg(cfg, variant)["model"], (rid, variant)


def test_combine_refuses_clashes(lib):
    with pytest.raises(LibraryError, match="clashes"):
        combine(lib, {}, ["realloc_mix", "realloc_full"])
    with pytest.raises(LibraryError, match="clashes"):
        combine(lib, {}, ["buy_ahead", "buy_ahead_none"])
    with pytest.raises(LibraryError, match="retired"):
        combine(lib, {}, ["teardown"])
    c_A, flags = combine(lib, {"US": 1}, ["realloc_mix", "idle_tools_net_ai", "service_local"])
    assert c_A == {"US": 1, "realloc": "mix"} and flags == {"idle_tools": True, "idle_pool": "net_ai", "service_local": True}


def test_policy_text_loses_only_the_response_keys(lib):
    assert policy_core({"US": 1, "realloc": "none", "brick": True}, lib) == {"US": 1, "brick": True}


def test_fleet_takeover_wired(lib):
    """Lane E2's flag (model.fleet_takeover, D-RS-E2-2): once it is in the config, the stub must carry it and run."""
    e = lib.get("fleet_takeover")
    if "fleet_takeover" not in load_vocab().model_flags:
        assert e["status"] == "stub" and not e.get("model_flags")
        pytest.skip("model.fleet_takeover not in configs/toy.yaml yet (lane E2)")
    mi = to_model_inputs(e)
    # D-RS-INT-TAKEOVER: wired to E2's flags but retired as a grid entry (diagnostic only); its legs ship as takeover_no_unlock (stub
    # until built)
    assert e["status"] == "retired" and mi.cfg_model.get("fleet_takeover") is True, "fleet_takeover keeps E2's flags as a diagnostic"
    # D-RS-INT-A3-01: the spec is built (takeover_legs no_unlock: GATE and ALPHA)
    e = lib.get("takeover_no_unlock")
    assert e["status"] == "example" and to_model_inputs(e).cfg_model == {"fleet_takeover": True, "takeover_legs": "no_unlock"}


def test_takeover_no_unlock_refuses_service_local(lib, cfg):
    """D-RS-INT-TAKEOVER item 2: cover is additive and clipped, so the spec refuses service_local (and mechanisms_all, which sets it)."""
    from model.scenarios import variant_cfg

    for v in ("service_local", "mechanisms_all"):
        assert variant_cfg(cfg, v)["model"].get("service_local") is True
    _, flags = combine(lib, {}, ["takeover_no_unlock", "service_local"])  # the library combines them; the engine refuses
    from types import SimpleNamespace

    from model import bchina

    c = dict(cfg, model=dict(cfg["model"], **flags))
    # D-RS-FADE-07a: the default fade_form is reach since, whose rows bchina checks first; the hand-made table carries them
    p = {
        "takeover.p_ban": 0.5,
        "svc.scanner_q1.repair_down": 0.0,
        **{f"svc.scanner_q1.reach_{t}.{lv}": v for t in "FO" for lv, v in (("none", 0.0), ("half", 0.5), ("all", 1.0))},
    }
    with pytest.raises(ValueError, match="refuses service_local"):
        bchina._groups(p, c, SimpleNamespace(n=1), SimpleNamespace(cut=None, new=None, first=None), {}, 1, None)


def test_teardown_wired(lib):
    """model.teardown (D362, 7c0eb5c5; default brick): named in the config (D-RS-INT-A3-03), the runnable entry is
    resp_teardown_denial; the A3 stub `teardown` is retired. resp_aishengna composes it with service_local."""
    assert "teardown" in load_vocab().model_flags
    assert lib.get("teardown")["status"] == "retired"
    assert to_model_inputs(lib.get("resp_teardown_denial")).cfg_model == {"teardown": "denial"}
    assert to_model_inputs(lib.get("resp_aishengna")).cfg_model == {"teardown": "denial", "service_local": True}
    for x, c in (("f", "C-B-fast"), ("s", "C-B-slow")):
        cert = {"cert_scenario": {"NL": c, "JP": c, "rest": "as_NL"}}
        assert to_model_inputs(lib.get(f"resp_aishengna_{x}")).cfg_model == {"teardown": "denial", "service_local": True, **cert}
        assert to_model_inputs(lib.get(f"resp_teardown_denial_{x}")).cfg_model == {"teardown": "denial", **cert}
        assert to_model_inputs(lib.get(f"resp_service_local_{x}")).cfg_model == {"service_local": True, **cert}
