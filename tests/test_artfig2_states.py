"""A23 / A27 named states are run-time overrides (D-RS-ARTFIG2-02, -03): pure c_A copies, the library left as loaded. No model run."""

import copy
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "validation" / "restructure" / "artfig2" / "src" / "a23_a27_states.py"


@pytest.fixture(scope="module")
def S():
    spec = importlib.util.spec_from_file_location("a23_a27_states", SRC)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def lib():
    from grid import build as gb

    return gb.library()


def _cA(lib, i):
    from grid import build as gb

    return dict(gb._mi(lib, i).c_A)


def test_policies_and_responses_exist(S, lib):
    for policy, ref, states in S.FIGS.values():
        assert ref in states
        lib.get(policy)
        for realloc, _, pov in states.values():
            assert lib.get(realloc)["kind"] == "response"
            if pov:
                assert lib.get(pov)["kind"] == "policy"


def test_usonly_zeroes_only_the_allied_levers(S, lib):
    c = _cA(lib, "ndaa_fy27_final")
    before = copy.deepcopy(c)
    u = S.usonly(c)
    assert c == before  # a copy: the entry's dict is untouched
    assert all(u[L] == 0 for L in S.ALLIES)
    assert {k: v for k, v in u.items() if k not in S.ALLIES} == {k: v for k, v in c.items() if k not in S.ALLIES}
    assert any(c[L] for L in S.ALLIES) and c.get("US")  # the package does cut on the allied levers and on the US one


def test_usonly_refuses_item_shares(S):
    with pytest.raises(ValueError):
        S.usonly({"US": 1, "NL": 1, "JP": 1, "KR": 1, "SG": 1, "tool:litho": 1})


def test_no_service_and_goods(S, lib):
    c = _cA(lib, "match_ndaa10323")
    before = copy.deepcopy(c)
    ns = S.no_service(c)
    assert ns["service:US"] == 0.0 and all(ns[f"service_cbc:{L}"] == 0.0 and ns[f"service:{L}"] == 0.0 for L in S.ALLIES)
    g = S.goods(c, ["light_src_us", "esc"], ["litho", "etch"], [("NL", "part:optics")])
    for k in ("off:part:light_src_us", "off:part:esc", "off:part:dom_litho", "off:part:dom_etch", "off:part:optics"):
        assert g[k] is True
    assert not any(k.startswith("off:tool") for k in g)  # tools stay cut
    assert c == before


def test_library_unchanged_by_state_inputs(S, lib):
    from grid import build as gb

    before = copy.deepcopy(lib.get("ndaa_fy27_final"))
    cfg0 = gb.setup()[0]
    S.state_inputs(gb, lib, cfg0, "ndaa_fy27_final", "realloc_mix", "usonly", None)
    assert lib.get("ndaa_fy27_final") == before


def test_kinds_off_zeros_and_restores():
    """D-RS-ARTFIG2-05 (b): KindsOff zeros the switched-off cut kinds (and the parts' legal clock under 'part') and restores _Cuts."""
    import sys

    import numpy as np

    from model import bchina

    sys.path.insert(0, str(SRC.parent))
    spec = importlib.util.spec_from_file_location("addendum6", SRC.parent / "addendum6.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    orig = (bchina._Cuts.cut, bchina._Cuts.legal)
    fake = type("F", (), {"N": 2, "T": 3})()
    with m.KindsOff(("tool", "part")):
        assert not np.any(bchina._Cuts.cut(fake, "US", "tool:litho"))
        assert not np.any(bchina._Cuts.cut(fake, "US", "tool:litho", "tool"))
        assert not np.any(bchina._Cuts.legal(fake, "US", "part:x"))
        assert bchina._Cuts.cut(fake, "US", "part:x", "part").shape == (2, 3)
    assert (bchina._Cuts.cut, bchina._Cuts.legal) == orig
    with m.KindsOff(()):
        assert (bchina._Cuts.cut, bchina._Cuts.legal) == orig
    assert set(m.A27B) >= {"goods", "all", "tools_k", "parts_only", "service_only"}
    assert all(m.KEPT[s] not in m.A27B[s][1] for s in m.KEPT)
