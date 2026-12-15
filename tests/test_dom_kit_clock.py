"""FIX-100 (DTP_PREREG.md; DTP_VERIFY sec. 4): under model.dom_tool_parts lever each lever's stock and localisation clock
starts at that lever's own first cut step (model.dom_kit_clock lever, default), not the scenario's cut start (scenario, the rule
before). Bars: a constructed JP lever starting later gets its full stock period after its own start (checked to the step, against the
rule before); with dom_tool_parts none the clock setting reads nothing; the US lever (no lag) is unchanged; batch equals per draw."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, phase2
from model.china import dom_kit, first_on
from model.core import PARAM_COLUMNS, apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
# the DTP rows (evidence/provenance/hillclimb/rederive/DTP/harvest_dtp.csv), added where params/ lacks them
DTP = {
    "etch.dom_imp.US": ("0", "0.1", "0.35"),
    "etch.dom_imp.JP": ("0.1", "0.5", "0.9"),
    "hbm_tsv.dom_imp.US": ("0", "0.05", "0.25"),
    "hbm_tsv.dom_imp.JP": ("0.1", "0.5", "0.9"),
    "hbm_depo.dom_imp.US": ("0", "0.05", "0.25"),
    "hbm_depo.dom_imp.JP": ("0.1", "0.5", "0.9"),
    "hbm_bond.dom_imp.US": ("0", "0.05", "0.25"),
    "hbm_bond.dom_imp.JP": ("0", "0.3", "0.8"),
    "hbm_thin.dom_imp.US": ("0", "0.02", "0.15"),
    "hbm_thin.dom_imp.JP": ("0.05", "0.25", "0.6"),
    "hbm_metro.dom_imp.US": ("0", "0.02", "0.15"),
    "hbm_metro.dom_imp.JP": ("0", "0.2", "0.6"),
    "track.dom_imp.US": ("0", "0.02", "0.15"),
    "track.dom_imp.JP": ("0.05", "0.25", "0.6"),
    "litho.dom_imp.US": ("0", "0.02", "0.15"),
    "litho.dom_imp.JP": ("0", "0.5", "1"),
    "dom_imp.stock_q": ("1.0", "2.0", "4.0"),
    "dom_imp.loc_q": ("2", "8", "20"),
}


def with_rows(table, rows=DTP, hold=None):
    new = [
        dict(param=k, block="dom_tool_parts", value_low=v[0], value_central=v[1], value_high=v[2], unit="share", placeholder="y", ledger_id="", note="")
        for k, v in rows.items()
        if k not in table.index
    ]
    t = pd.concat([table, pd.DataFrame(new, columns=PARAM_COLUMNS).set_index("param")]) if new else table
    return apply_overrides(t, hold) if hold else t


def _cfg(**m):
    return {"model": {"dom_tool_parts": "lever", **m}}


def test_first_on():
    assert first_on(np.array([0, 0, 1, 1, 0], bool), 1.0) == 2.0
    assert first_on(np.zeros(4, bool), 1.0) == np.inf
    assert np.array_equal(first_on(np.array([[0, 1, 1], [0, 0, 0], [1, 1, 1]], bool), 0.5), [0.5, np.inf, 0.0])


def test_jp_lever_full_stock_after_its_own_start():
    """bar 3: lag:JP 4 quarters, stock_q 2, loc_q 8, only a JP row of 1, JP's part cut 1 from its own start (first + 4)."""
    q = np.arange(24.0)
    first = 2.0
    p = {"g.dom_imp.JP": 1.0, "dom_imp.stock_q": 2.0, "dom_imp.loc_q": 8.0}
    cut = lambda L: (q >= first + 4).astype(float)
    new = dom_kit(p, _cfg(), "g", cut, q, first, lambda L: first + 4)
    old = dom_kit(p, _cfg(dom_kit_clock="scenario"), "g", cut, q, first, lambda L: first + 4)
    assert (new[q <= first + 4 + 2 - 1] == 1.0).all()  # stocks last 2 quarters after JP's own start
    assert new[q == first + 6][0] == 0.0
    assert np.allclose(new[(q >= first + 6) & (q <= first + 14)], np.arange(9) / 8)  # linear back to 1 over loc_q
    assert (new[q >= first + 14] == 1.0).all()
    # the rule before: the clock ran from the scenario's start, so JP's cut met no stock at all and was already localising
    assert old[q == first + 4][0] == pytest.approx(1 - 0.75) and old[q == first + 2][0] == 1.0  # cut 0 before JP's start
    assert (old[q >= first + 10] == 1.0).all()


def test_never_on_lever_and_missing_start():
    q = np.arange(10.0)
    p = {"g.dom_imp.JP": 1.0, "dom_imp.stock_q": 0.0, "dom_imp.loc_q": 4.0}
    assert np.array_equal(dom_kit(p, _cfg(), "g", lambda L: np.zeros(10), q, 2.0, lambda L: np.inf), np.ones(10))
    # no lever_start given (a caller of the rule before): the scenario clock
    a = dom_kit(p, _cfg(), "g", lambda L: np.ones(10), q, 2.0)
    b = dom_kit(p, _cfg(dom_kit_clock="scenario"), "g", lambda L: np.ones(10), q, 2.0, lambda L: 5.0)
    assert np.array_equal(a, b)
    with pytest.raises(ValueError):
        dom_kit(p, _cfg(dom_kit_clock="sometimes"), "g", lambda L: np.ones(10), q, 2.0)


def _setup():
    cfg = variant_cfg(yaml.safe_load(open(ROOT / "configs" / "toy.yaml")), "default")
    table0 = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table0, make_grid(cfg["horizon"])


def _run(table, cfg, grid, extra, draws=8):
    c = copy.deepcopy(cfg)
    c["model"].update(cfg["variants"]["ndaa_text_measures"], measures=[], **extra)
    pc = dict(c["phase6"])
    pc["report"] = {"gap": [["M", "R0"], ["M-mix", "R0"], ["M-full", "R0"]]}
    c = dict(c, phase2=pc, stochastic=dict(c["stochastic"], draws=draws))
    _, _, stack, _ = phase2.ensemble(table, c, grid)
    return {k: v["delay_china_installed"] for k, v in stack.items()}


@pytest.mark.slow
def test_clock_reads_nothing_when_off_and_us_unchanged():
    cfg, table0, grid = _setup()
    table = with_rows(table0)
    # dom_tool_parts none (the rule before; the variant dom_tool_parts_none since D348): the clock is never read
    a = _run(table, cfg, grid, {"dom_kit_clock": "lever", "dom_tool_parts": "none"})
    b = _run(table, cfg, grid, {"dom_kit_clock": "scenario", "dom_tool_parts": "none"})
    base = _run(table0, cfg, grid, {"dom_tool_parts": "none"})
    for k in a:
        assert np.array_equal(a[k], b[k]) and np.array_equal(a[k], base[k]), k
    us = with_rows(table0, hold={k: 0.0 for k in DTP if k.endswith(".JP")})  # only the US rows: no lag:US on the article basis
    for s in ({}, {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}):
        x = _run(us, cfg, grid, {"dom_tool_parts": "lever", **s})
        y = _run(us, cfg, grid, {"dom_tool_parts": "lever", "dom_kit_clock": "scenario", **s})
        for k in x:
            assert np.array_equal(x[k], y[k]), (k, s)


@pytest.mark.parametrize(
    "extra",
    [
        {},
        {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}},
        {"cert_scenario": {"NL": "C-B-partial", "JP": "C-B-partial", "rest": "as_NL"}},
        {"cert_scenario": {"NL": "C-A", "JP": "C-A", "rest": "as_NL"}, "ca_layer": "own"},
        {"leak_runoff": "exponential"},
        {"dom_kit_clock": "scenario"},
    ],
)
def test_batch_equals_per_draw(extra):
    """bar 4: bchina against china, bit for bit, with dom_tool_parts lever and the DTP rows (test_batch_china's _check)."""
    from tests.test_batch_china import _check

    cfg, table0, grid = _setup()
    table = with_rows(table0)
    c = copy.deepcopy(cfg)
    c["model"].update(cfg["variants"]["ndaa_text_measures"], measures=[], dom_tool_parts="lever", **extra)
    c["phase2"] = c["phase6"]
    names, X = sample(table, 4, 17, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    scen = ["M", "M-mix", "M-execlate"]
    bad = _check(c, grid, P, scen)
    assert not bad, "\n".join(bad[:20])
