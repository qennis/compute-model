"""D-RS-GRID-30a: the LFP reason code names only the still-open TW block, drops the stale 32x text, and disappears when no
economy is open."""

from grid import build as gb


def _r(combo):
    return {"combo": combo, "side": "west", "axis": "usd", "line": "output_va", "level": "diff", "horizon": "2027", "sector": "", "status": "ok"}


def test_lfp_code_tw_only(monkeypatch):
    assert gb.LFP_OPEN == ("TW",)
    rc = gb.reason_code(_r("rv2_S4_policed_Tc0"), {"kind": "v2"}, True)
    assert "D-RS-A2-07 (TW block only)" in rc and "32x" not in rc
    assert "D-RS-A2-07" not in gb.reason_code(_r("rv2_S0q_squeezed_Tc0"), {"kind": "v2"}, True)
    monkeypatch.setattr(gb, "LFP_OPEN", ())
    assert "D-RS-A2-07" not in gb.reason_code(_r("rv2_S4_policed_Tc0"), {"kind": "v2"}, True)
