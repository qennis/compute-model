"""Block LU (notes 023/024/027/072/073): model.leak_rows (value | units), model.imposed_leak_floor (off | on), its scope (all | NL) and
cover (tools | all), and the comonotone .leak_units twins.

Bars: (1) the defaults are bit-identical to the code before (no key is set, so no number moves: checked on the cert switch and on a
small ensemble with the settings written out at their defaults; the 40-draw replication snapshot is the repo's own check);
(2) the floor held at 0 is bit-identical to the floor off (max(x, 0) = x); (3) the switch's keys: C-B routes get leak_floor:<L> only
when on, Japan reads its own row, KR and SG copy NL's, JPX gets none; C-A's own row reads <row>.leak_units under units for NL, KR and
SG and not for JP; (4) the batch code equals the per-draw code bit for bit with the floor on (tools and all kinds, units, scope NL,
exponential run-off, C-B-partial)."""
import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, cert, phase2
from model.core import PARAM_COLUMNS, apply_overrides, load_params, make_grid, sample, sampling_args, tied_rows, unread_rows
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
ROWS = {"ally.leakage_ca.NL.leak_units": ("0.75", "0.8", "1.0"), "ally.leak_floor_cb.NL": ("0.85", "0.92", "1.0"),
        "ally.leak_floor_cb.NL.leak_units": ("0.75", "0.8", "1.0"), "ally.leak_floor_cb.JP": ("0.2", "0.9", "1.0")}
MIRROR = {"US": 1, "NL": 1, "JP": 1, "KR": 1, "SG": 1, "JPX": 1, "leak:NL": "ally.leakage.NL", "leak:JP": "ally.leakage.JP",
          "leak:KR": "ally.leakage.KR", "leak:SG": "ally.leakage.KR", "leak:JPX": "ally.leakage.JP"}
FLOORS = lambda out: {k: v for k, v in out.items() if k.startswith("leak_floor")}


def _cfg(**model):
    return {"model": {"cert_scenario": {"NL": "C-B-fast", "JP": "C-B-fast", "rest": "as_NL"}, "resist": "companion", **model}}


def test_defaults_set_no_key():
    for m in ({}, {"leak_rows": "value"}, {"imposed_leak_floor": "off"}, {"imposed_leak_floor": False},
              {"imposed_leak_floor_cover": "all"}):
        assert not FLOORS(cert.apply(dict(MIRROR), _cfg(**m)))
    ca = cert.apply(dict(MIRROR), _cfg(cert_scenario="C-A", ca_layer="own"))
    assert ca["leak:NL"] == "ally.leakage_ca.NL" and ca["leak:JP"] == "ally.leakage_ca.JP"


def test_floor_keys_on_cb_only():
    on = cert.apply(dict(MIRROR), _cfg(imposed_leak_floor="on"))
    assert FLOORS(on) == {"leak_floor:NL": "ally.leak_floor_cb.NL", "leak_floor:JP": "ally.leak_floor_cb.JP",
                          "leak_floor:KR": "ally.leak_floor_cb.NL", "leak_floor:SG": "ally.leak_floor_cb.NL"}     # no JPX
    units = cert.apply(dict(MIRROR), _cfg(imposed_leak_floor=True, leak_rows="units"))
    assert units["leak_floor:NL"] == units["leak_floor:KR"] == "ally.leak_floor_cb.NL.leak_units"
    assert units["leak_floor:JP"] == "ally.leak_floor_cb.JP"
    nl = cert.apply(dict(MIRROR), _cfg(imposed_leak_floor="on", imposed_leak_floor_scope="NL"))
    assert list(FLOORS(nl)) == ["leak_floor:NL"]
    allk = cert.apply(dict(MIRROR), _cfg(imposed_leak_floor="on", imposed_leak_floor_cover="all"))
    assert {k for k in allk if k.startswith("leak_floor_cover:")} == {f"leak_floor_cover:{L}" for L in ("NL", "JP", "KR", "SG")}
    for s in ("C-A", "C-none"):
        assert not FLOORS(cert.apply(dict(MIRROR), _cfg(cert_scenario=s, imposed_leak_floor="on", ca_layer="own"))), s
    for bad in ({"imposed_leak_floor": "sometimes"}, {"imposed_leak_floor": "on", "imposed_leak_floor_cover": "parts"},
                {"imposed_leak_floor": "on", "imposed_leak_floor_scope": "JP"}, {"imposed_leak_floor": "on", "leak_rows": "tonnes"}):
        with pytest.raises(ValueError):
            cert.apply(dict(MIRROR), _cfg(**bad))


def test_units_reads_ca_rows():
    ca = cert.apply(dict(MIRROR), _cfg(cert_scenario="C-A", ca_layer="own", leak_rows="units"))
    assert ca["leak:NL"] == ca["leak:KR"] == ca["leak:SG"] == "ally.leakage_ca.NL.leak_units"
    assert ca["leak:JP"] == "ally.leakage_ca.JP"


def test_unread_rows_and_ties():
    names = list(ROWS) + ["ally.leakage_ca.NL"]
    assert set(unread_rows({"model": {}}, names)) == {"ally.leakage_ca.NL.leak_units", "ally.leak_floor_cb.NL",
                                                      "ally.leak_floor_cb.NL.leak_units", "ally.leak_floor_cb.JP"}
    assert set(unread_rows({"model": {"imposed_leak_floor": "on", "leak_rows": "units"}}, names)) == {"ally.leakage_ca.NL", "ally.leak_floor_cb.NL"}
    assert set(unread_rows({"model": {"imposed_leak_floor": "on", "imposed_leak_floor_scope": "NL"}}, names)) == \
        {"ally.leakage_ca.NL.leak_units", "ally.leak_floor_cb.NL.leak_units", "ally.leak_floor_cb.JP"}
    t = tied_rows({"model": {}})
    assert t["ally.leakage_ca.NL.leak_units"] == "ally.leakage_ca.NL" and t["ally.leak_floor_cb.NL.leak_units"] == "ally.leak_floor_cb.NL"


def _setup():
    cfg = variant_cfg(yaml.safe_load(open(ROOT / "configs" / "toy.yaml")), "default")
    cfg["stochastic"]["common"]["ally"]["up"] = list(cfg["stochastic"]["common"]["ally"]["up"]) + ["ally.leak_floor_cb.*"]
    table0 = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table0, make_grid(cfg["horizon"])


def _table(table, floor=None):
    new = [dict(param=k, block="leak_units", value_low=v[0], value_central=v[1], value_high=v[2], unit="share", placeholder="y",
                ledger_id="", note="") for k, v in ROWS.items() if k not in table.index]
    t = pd.concat([table, pd.DataFrame(new, columns=PARAM_COLUMNS).set_index("param")]) if new else table
    return t if floor is None else apply_overrides(t, {r: floor for r in ("ally.leak_floor_cb.NL", "ally.leak_floor_cb.JP")})


def _article(cfg, **extra):
    c = copy.deepcopy(cfg)
    c["model"].update(cfg["variants"]["ndaa_text_measures"], measures=[], **extra)
    return c


def _run(table, cfg, grid, extra):
    c = _article(cfg, **extra)
    pc = dict(c["phase6"]); pc["report"] = {"gap": [["M", "R0"], ["M-mix", "R0"]]}
    c = dict(c, phase2=pc, stochastic=dict(c["stochastic"], draws=8))
    _, _, stack, _ = phase2.ensemble(table, c, grid)
    return {k: v["delay_china_installed"] for k, v in stack.items()}


def test_units_twin_never_above_value():
    cfg, table0, _ = _setup()
    table = _table(table0)
    names, X = sample(table, 400, 1, *sampling_args(cfg))
    col = {k: j for j, k in enumerate(names)}
    P = batch.values_batch(table, names, X)
    for twin, row in (("ally.leakage_ca.NL.leak_units", "ally.leakage_ca.NL"), ("ally.leak_floor_cb.NL.leak_units", "ally.leak_floor_cb.NL")):
        a, b = X[:, col[twin]], X[:, col[row]]
        assert np.array_equal(np.argsort(a, kind="stable"), np.argsort(b, kind="stable")), twin     # one quantile: comonotone
        assert (np.asarray(P[twin]) <= np.asarray(P[row]) + 1e-12).all(), twin


@pytest.mark.slow
def test_bars_small_ensemble():
    cfg, table0, grid = _setup()
    table = _table(table0)
    base = _run(table0, cfg, grid, {})
    same = _run(table, cfg, grid, {"leak_rows": "value", "imposed_leak_floor": "off"})      # bar 1 (new rows on their own streams)
    zero = _run(_table(table0, 0), cfg, grid, {"imposed_leak_floor": "on", "imposed_leak_floor_cover": "all"})     # bar 2
    on = _run(table, cfg, grid, {"imposed_leak_floor": "on"})
    for k in base:
        assert np.array_equal(base[k], same[k]) and np.array_equal(base[k], zero[k]), k
    assert any(not np.array_equal(base[k], on[k]) for k in base)      # the floor is read


@pytest.mark.parametrize("extra", [{"imposed_leak_floor": "on"},
                                   {"imposed_leak_floor": "on", "imposed_leak_floor_cover": "all"},
                                   {"imposed_leak_floor": "on", "leak_rows": "units", "imposed_leak_floor_scope": "NL"},
                                   {"imposed_leak_floor": "on", "leak_runoff": "exponential", "imposed_leak_floor_cover": "all"},
                                   {"imposed_leak_floor": "on", "cert_scenario": {"NL": "C-B-partial", "JP": "C-B-slow", "rest": "as_NL"}}])
def test_batch_equals_per_draw(extra):
    """bar 4: bchina (batch) against china (per draw), bit for bit, with the floor on (test_batch_china's _check)."""
    from tests.test_batch_china import _check
    cfg, table0, grid = _setup()
    table = _table(table0)
    c = dict(_article(cfg, **extra))
    c["phase2"] = c["phase6"]
    names, X = sample(table, 4, 17, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    bad = _check(c, grid, P, ["M", "M-mix", "M-full"])
    assert not bad, "\n".join(bad[:20])
