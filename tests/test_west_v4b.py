"""v4 West channel ai_board and the chip margin's path (MOD-W2; docs/writeup/v3/tonight/PLAN_TONIGHT_v2.md sec. 7,
tonight/v2/P2b/BOARD.md and verify.md, MAG/verify.md, CM1/CM1.md and verify.md; log tonight/MOD_W2_LOG.md).

ai_board: AI server boards as a hardware input of the chips layer, in in_gate, cut in R4 and R4d only; while it is listed,
west.electronics.china_share and .dc_share read their .v4 twins (electronics without the AI boards). model.west_margin_path drift
(variant west_margin_drift): the margin is west.chip_margin + west.chip_margin_drift x years since 2027Q1, clamped to [-0.40, +0.25].
Rows absent from params/ are added in memory (test_west_v4.ROWS), so the tests run before and after ROWS2's append."""

import numpy as np
import pytest

from model import batch, bwest, west
from model.core import MARGIN_CLAMP, make_grid, margin_path, unread_rows, v4_cfg, v4_inputs, v4_rows, values
from model.scenarios import variant_cfg
from tests.test_west_v4 import _P, AI_BOARD_ROWS, DEFAULT, _c_under, _same, _setup, _texts, _with

NOBOARD = ["optics", "yttrium", "power2"]


def _drop_board(cfg):
    """The config with ai_board taken out of west.v4 altogether (the rule before the channel existed)."""
    return dict(cfg, west=dict(cfg["west"], v4={k: d for k, d in cfg["west"]["v4"].items() if k != "ai_board"}))


# --- ai_board ------------------------------------------------------------------------------------------------------------------------


def test_ai_board_merge():
    cfg, *_ = _setup()
    c = v4_cfg(_with(cfg, west_v4=DEFAULT))
    for k in ("sites", "sites_p3"):
        s = c["west"][k]
        assert s["hardware"]["chips"][-1] == "ai_board" and "ai_board" in s["in_gate"]
        assert "ai_board" not in s["outbid_upstream"] and "ai_board" not in s.get("soften_delayed", [])
    assert "ai_board" not in cfg["west"]["sites_p3"]["hardware"]["chips"]  # the config untouched


def test_electronics_is_read_by_default_and_reads_its_twins_under_ai_board():
    """west.electronics is a site input under the default (west_mode sites; west_subtier false only drops the segments-mode sub-tier),
    so its rows are read and the twins change something. With ai_board listed, the two re-centred rows are read from their twins."""
    cfg, _, new, _, _ = _setup()
    u0 = unread_rows(_with(cfg, west_v4=NOBOARD), new.index)
    assert "west.electronics.china_share" not in u0 and "west.electronics.dc_share" not in u0
    assert "west.electronics.china_share.v4" in u0 and all(k in u0 for k in AI_BOARD_ROWS if k.startswith("west.ai_board."))
    u1 = unread_rows(_with(cfg, west_v4=DEFAULT), new.index)
    assert "west.electronics.china_share" in u1 and "west.electronics.dc_share" in u1
    assert not any(k in u1 for k in AI_BOARD_ROWS)
    assert "west.electronics.supply_own" not in u1  # the other electronics rows stay read


@pytest.mark.parametrize("chs", [[], NOBOARD])
def test_ai_board_off_is_bit_identical(chs):
    """With ai_board not listed, a config whose west.v4 has the channel equals one that has never heard of it, for every text."""
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    a_cfg, b_cfg = _with(cfg, west_v4=chs), _drop_board(_with(cfg, west_v4=chs))
    a, b = west.simulate(p, a_cfg, grid), west.simulate(p, b_cfg, grid)
    assert _same(a["C"], b["C"])
    for r, t in _texts(cfg).items():
        if r == "R0":
            continue
        assert _same(west.simulate(p, a_cfg, grid, {**t, "sunset": False}, base=a)["C"], west.simulate(p, b_cfg, grid, {**t, "sunset": False}, base=b)["C"]), r


def test_ai_board_on_runs_and_moves_r4_only():
    """On these 12 draws only R4 moves. Not true of every draw: on 1,000 draws a few TC / R2w draws move through the catch-up after a
    cut (a new in_gate input has no spare above the baseline's order), as optics did (MOD_W2_LOG, check_v4_default2)."""
    cfg, _, _, grid, _ = _setup()
    base, on = _with(cfg, west_v4=NOBOARD), _with(cfg, west_v4=DEFAULT)
    assert bwest.supports(on)
    P = _P("new", 12, 21)
    A, B = bwest.simulate(P, base, grid), bwest.simulate(P, on, grid)
    np.testing.assert_allclose(B["C"], A["C"], rtol=1e-12, atol=0)  # no cut: the baseline stays
    ret = _texts(cfg)
    for r in ("TC", "TCf", "TC6", "R2w", "R3", "R4opt", "R4fab", "TCw"):
        sa = bwest.simulate(P, base, grid, {**ret[r], "sunset": False}, base=A)["C"]
        sb = bwest.simulate(P, on, grid, {**ret[r], "sunset": False}, base=B)["C"]
        assert _same(sa, sb), r
    sa = bwest.simulate(P, base, grid, {**ret["R4"], "sunset": False}, base=A)["C"]
    sb = bwest.simulate(P, on, grid, {**ret["R4"], "sunset": False}, base=B)["C"]
    assert np.all(np.isfinite(sb)) and np.all(sb >= 0) and not _same(sa, sb)  # R4 moves
    p = batch.draw(P, 0)  # batch equals per draw (E5)
    b1 = west.simulate(p, on, grid)
    assert _same(B["C"][0], b1["C"])
    assert _same(
        bwest.simulate(P, on, grid, {**ret["R4"], "sunset": False}, base=B)["C"][0], west.simulate(p, on, grid, {**ret["R4"], "sunset": False}, base=b1)["C"]
    )


def test_ai_board_direction():
    """With the electronics twins set to their rows (no re-centring), listing ai_board never gives R4 more compute (one more input
    cut); with the boards' China share at 1 and no stock, R4 loses more over the horizon than at the drafts."""
    cfg, _, new, grid, _ = _setup()
    p = dict(values(new))
    for r in ("west.electronics.china_share", "west.electronics.dc_share"):
        p[f"{r}.v4"] = p[r]
    r4 = _texts(cfg)["R4"]
    b0, s0 = _c_under(p, _with(cfg, west_v4=NOBOARD), grid, r4)
    on = _with(cfg, west_v4=DEFAULT)
    b1, s1 = _c_under(p, on, grid, r4)
    assert _same(b0, b1) and np.all(s1 <= s0 * (1 + 1e-12))
    big = dict(p, **{"west.ai_board.china_share": 1.0, "west.ai_board.stock_months": 0.0, "west.ai_board.pre_cut": 0.0})
    b2, s2 = _c_under(big, on, grid, r4)
    assert (1 - s2 / b2).sum() > (1 - s1 / b1).sum() + 1e-6


def test_ai_board_rows_must_exist_when_listed():
    """core.v4_rows asserts the rows of a listed channel's input and its twins exist (no silent fallback)."""
    cfg, _, new, _, _ = _setup()
    p = values(new)
    on = _with(cfg, west_v4=DEFAULT)
    assert v4_inputs(on)[-1] == "ai_board" and "ai_board" not in v4_inputs(_with(cfg, west_v4=NOBOARD))
    assert v4_rows(p, on)["west.electronics.china_share"] == p["west.electronics.china_share.v4"]
    for drop in ("west.ai_board.china_share", "west.electronics.dc_share.v4"):
        with pytest.raises(AssertionError):
            v4_rows({k: x for k, x in p.items() if k != drop}, on)
    v4_rows({k: x for k, x in p.items() if not k.startswith("west.ai_board.")}, _with(cfg, west_v4=NOBOARD))  # not listed: not needed


def test_noboard_variant():
    cfg, *_ = _setup()
    assert variant_cfg(cfg, "west_v4_noboard")["model"]["west_v4"] == NOBOARD


# --- the chip margin's path ----------------------------------------------------------------------------------------------------------


def test_margin_path_form():
    cfg, *_ = _setup()
    grid = make_grid(cfg["horizon"])
    assert margin_path(0.1, lambda: 1 / 0, cfg, grid) is None  # constant: the drift row is not read
    d = _with(cfg, west_margin_path="drift")
    m = margin_path(-0.1, lambda: 0.02, d, grid)
    assert m.shape == (grid.n,) and m[0] == 0.9 and np.isclose(m[4], 0.92) and np.isclose(m[-1], 1 - 0.1 + 0.02 * (grid.n - 1) / 4)
    assert margin_path(-0.35, lambda: -0.04, d, grid).min() == 1 + MARGIN_CLAMP[0]
    assert margin_path(0.2, lambda: 0.07, d, grid).max() == 1 + MARGIN_CLAMP[1]
    mb = margin_path(np.array([-0.1, 0.2]), lambda: np.array([0.02, 0.07]), d, grid)
    assert mb.shape == (grid.n, 2) and np.allclose(mb[:, 0], m)
    with pytest.raises(AssertionError):
        margin_path(0.0, lambda: 0.0, _with(cfg, west_margin_path="linear"), grid)


def test_margin_constant_is_the_rule_before():
    """constant equals a config with no key, bit for bit, every text; drift with a zero drift row equals constant."""
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    nokey = dict(cfg, model={k: x for k, x in cfg["model"].items() if k != "west_margin_path"})
    cst = _with(cfg, west_margin_path="constant")
    zero = dict(p, **{"west.chip_margin_drift": 0.0})
    drift = _with(cfg, west_margin_path="drift")
    a, b, z = west.simulate(p, nokey, grid), west.simulate(p, cst, grid), west.simulate(zero, drift, grid)
    assert _same(a["C"], b["C"]) and np.allclose(z["C"], a["C"], rtol=1e-12, atol=0)
    for r in ("TC", "R3", "R4", "R2w"):
        t = {**_texts(cfg)[r], "sunset": False}
        sa = west.simulate(p, nokey, grid, t, base=a)["C"]
        assert _same(sa, west.simulate(p, cst, grid, t, base=b)["C"]), r
        np.testing.assert_allclose(west.simulate(zero, drift, grid, t, base=z)["C"], sa, rtol=1e-12, atol=0)


def test_margin_drift_moves_and_batch_equals_per_draw():
    cfg, _, _, grid, _ = _setup()
    cfg = variant_cfg(cfg, "west_core_buildout")  # D-RS-C2-14: the margin path sizes the build-out's chips; the core reads no drift
    d = variant_cfg(cfg, "west_margin_drift")
    assert d["model"]["west_margin_path"] == "drift" and bwest.supports(d)
    P = _P("new", 8, 31)
    A, D = bwest.simulate(P, cfg, grid), bwest.simulate(P, d, grid)
    assert not np.allclose(A["C"], D["C"])
    # a draw drifting up gains compute where it was chip-bound; drifting down loses it
    up, dn = dict(batch.draw(P, 0)), dict(batch.draw(P, 0))
    up.update({"west.chip_margin": -0.2, "west.chip_margin_drift": 0.07})
    dn.update({"west.chip_margin": -0.2, "west.chip_margin_drift": -0.04})
    c0 = west.simulate({**up, "west.chip_margin_drift": 0.0}, d, grid)["C"]
    assert west.simulate(up, d, grid)["C"].sum() > c0.sum() > west.simulate(dn, d, grid)["C"].sum()
    ret = _texts(cfg)
    for r in ("TC", "R4"):
        t = {**ret[r], "sunset": False}
        S = bwest.simulate(P, d, grid, t, base=D)
        for i in range(3):
            p = batch.draw(P, i)
            b1 = west.simulate(p, d, grid)
            assert _same(D["C"][i], b1["C"]) and _same(S["C"][i], west.simulate(p, d, grid, t, base=b1)["C"]), (r, i)
