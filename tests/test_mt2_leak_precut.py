"""Hill-climb block MT2 (docs/hillclimb/readings/MT2.md): a mirror lever's leakage by class (model.ally_leak_scope, review FE7-3) and
the AI subfleet's own pre_cut (model.pre_cut_ai, review FE7-8)."""

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from tests.test_batch_china import _check

DOM_ROWS = {
    "etch.dom_imp.US": (0.5, 0.88, 1.0),
    "etch.dom_imp.JP": (0.3, 0.6, 1.0),
    "hbm_depo.dom_imp.US": (0.5, 0.88, 1.0),
    "hbm_tsv.dom_imp.US": (0.5, 0.88, 1.0),
    "dom_imp.stock_q": (1, 3, 6),
    "dom_imp.loc_q": (4, 12, 24),
}


def _dom_rows(table):
    """The <g>.dom_imp.<L> share rows and the dom_imp.* timing rows (registered by D334, block DTP)."""
    return [r for r in table.index if ".dom_imp." in r or r.startswith("dom_imp.")]


def _setup(ai_row=None, dom=False, no_dom=False):
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    if no_dom or dom:  # "without rows", and the test's own rows: the registered DTP rows (D334) taken out first
        table = table.drop(_dom_rows(table))
    if dom:
        table = table.copy()
        for k, (lo, c, hi) in DOM_ROWS.items():
            table.loc[k] = {
                "block": "test",
                "value_low": str(lo),
                "value_central": str(c),
                "value_high": str(hi),
                "unit": "",
                "placeholder": "y",
                "ledger_id": "",
                "note": "test",
            }
    if ai_row is not None:
        table = table.copy()
        table.loc["logic.pre_cut_ai.US"] = {
            "block": "test",
            "value_low": str(ai_row[0]),
            "value_central": str(ai_row[1]),
            "value_high": str(ai_row[2]),
            "unit": "share",
            "placeholder": "y",
            "ledger_id": "",
            "note": "test",
        }
    return cfg, table, make_grid(cfg["horizon"])


def _specs(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]


def _run(cfg, table, grid, scen="M", **model):
    c = dict(cfg, model={**cfg["model"], **model})
    p = values(table)
    return china.simulate(p, c, grid, _specs(cfg)[scen], base=china.simulate(p, c, grid))


@pytest.mark.parametrize(
    "model",
    [
        {"ally_leak_scope": "class"},
        {"ally_leak_scope": "all"},
        {"ally_leak_scope": "service"},
        {"ally_leak_scope": "part"},
        {"pre_cut_ai": "row"},
        {"dom_tool_parts": "lever"},
    ],
)
def test_batch_equals_per_draw(model):
    cfg, table, grid = _setup(ai_row=(0.7, 0.95, 1.0), dom=True)
    c = dict(cfg, model={**cfg["model"], **model}, phase2=cfg["phase6"])
    names, X = sample(table, 6, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert bchina.supports(c, _specs(cfg)["M"])
    assert _check(c, grid, P, [None, "M", "M-full"]) == []


def test_ally_leak_scope_equal_rules_where_they_must_agree():
    cfg, table, grid = _setup()
    # with every mirror leak row and the imposed extra at 0, and the class rows at 1, the three settings agree
    t0 = table.copy()
    for r in ("ally.leakage.NL", "ally.leakage.JP", "ally.leakage.KR", "ally.imposed_extra.NL", "ally.imposed_extra.JP"):
        if r in t0.index:
            t0.loc[r, ["value_low", "value_central", "value_high"]] = ["", "0", ""]
    for r in ("scenario.cut_effectiveness.part", "scenario.cut_effectiveness.service"):
        t0.loc[r, ["value_low", "value_central", "value_high"]] = ["", "1", ""]
    x = _run(cfg, t0, grid, ally_leak_scope="all")
    for mode in ("service", "class", "part"):
        y = _run(cfg, t0, grid, ally_leak_scope=mode)
        for k in x:
            if isinstance(x[k], np.ndarray) and x[k].dtype.kind == "f":
                assert np.allclose(x[k], y[k]), (mode, k)


def test_ally_leak_class_function():
    cfg, _, _ = _setup()
    m = lambda mode: dict(cfg, model={**cfg["model"], "ally_leak_scope": mode})
    assert china.ally_leak_class(m("class"), {"leak:NL": "x"}, "tool", "NL") is None
    assert china.ally_leak_class(m("class"), {"leak:NL": "x"}, "part", "NL") == "class"
    assert china.ally_leak_class(m("service"), {"leak:NL": "x"}, "part", "NL") is None
    assert china.ally_leak_class(m("service"), {"leak:NL": "x"}, "service", "NL") == "none"
    assert china.ally_leak_class(m("service"), {"leak:NL": "x", "leak_window_q:NL": None}, "service", "NL") is None  # C-A
    assert china.ally_leak_class(m("all"), {"leak:NL": "x"}, "service", "NL") is None
    # part (default from MT2, PL's customs reading): tools in the window, parts at the class row, servicing in full
    assert cfg["model"]["ally_leak_scope"] == "part"
    assert china.ally_leak_class(m("part"), {"leak:NL": "x"}, "tool", "NL") is None
    assert china.ally_leak_class(m("part"), {"leak:NL": "x"}, "part", "NL") == "class"
    assert china.ally_leak_class(m("part"), {"leak:NL": "x"}, "service", "NL") == "none"
    assert china.ally_leak_class(m("part"), {"leak:NL": "x", "leak_window_q:NL": None}, "part", "NL") is None  # C-A


def test_pre_cut_ai_row_is_the_rule_before_without_a_row_and_reads_the_row_with_one():
    cfg, table, grid = _setup()
    a, b = _run(cfg, table, grid, pre_cut_ai="conc"), _run(cfg, table, grid, pre_cut_ai="row")
    for k in a:
        if isinstance(a[k], np.ndarray) and a[k].dtype.kind == "f":
            assert np.array_equal(a[k], b[k]), k
    cfg, table, grid = _setup(ai_row=(1.0, 1.0, 1.0))
    assert china.pre_cut_ai(values(table), dict(cfg, model={**cfg["model"], "pre_cut_ai": "row"}), "logic", "US", 0.3) == 1.0
    assert china.pre_cut_ai(values(table), dict(cfg, model={**cfg["model"], "pre_cut_ai": "row"}), "hbm", "US", 0.3) == 0.3


def test_dom_tool_parts_off_or_without_rows_is_the_rule_before_and_cuts_deliveries_with_them():
    # without rows: the switch on changes nothing
    cfg, table, grid = _setup(no_dom=True)
    a, b = _run(cfg, table, grid, dom_tool_parts="none"), _run(cfg, table, grid, dom_tool_parts="lever")
    for k in a:
        if isinstance(a[k], np.ndarray) and a[k].dtype.kind == "f":
            assert np.array_equal(a[k], b[k]), k
    # off (the default) with the registered rows (D334) present: the rule before, the same as without rows
    cfg, table_reg, grid = _setup()
    assert _dom_rows(table_reg)
    c = _run(cfg, table_reg, grid, dom_tool_parts="none")
    for k in a:
        if isinstance(a[k], np.ndarray) and a[k].dtype.kind == "f":
            assert np.array_equal(a[k], c[k]), k
    cfg, table, grid = _setup(dom=True)
    p = values(table)
    c = dict(cfg, model={**cfg["model"], "dom_tool_parts": "lever"})
    q = np.arange(grid.n) * grid.dt_q
    h = china.dom_kit(p, c, "etch", lambda L: np.ones(grid.n), q, 2.0)
    full = (1 - 0.88) * (1 - 0.6)
    assert np.all(h[q < 2.0 + 3] == 1.0) and np.isclose(h[q == 5.0][0], full) and np.all(h[q >= 5.0 + 12] == 1.0) and np.all(h >= full - 1e-12)
    assert np.allclose(china.dom_kit(p, c, "etch", lambda L: np.ones(grid.n) * (L == "US"), q, 2.0)[q == 5.0], 1 - 0.88)
    assert china.dom_kit(p, c, "litho", lambda L: np.ones(grid.n), q, 2.0) == 1.0
