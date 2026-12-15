"""Hill-climb block SO (deviations D224, D225): model.nd_magnet_supply. own (default): under west_supply own_gate (own_net, own)
nd_magnet's supply capacity over baseline demand is west.nd_magnet.supply_own (model.core.own_supply), and west.supply_slack x
west.nd_magnet.supply_ratio0 moves nothing; nd_magnet keeps the baseline's order as a floor under west_floor unsourced
(west.sites_p3.own_floor), so the ratio can never slow the baseline. common (variant nd_magnet_supply_common, the rule before): the
common pool, and the supply_own row is not read. The per-draw (west) and batch (bwest) blocks agree draw for draw under both."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, phase2, west
from model.core import OWN_SUPPLY, apply_overrides, load_params, make_grid, own_supply, pert, sample, sampling_args, values
from model.scenarios import variant_cfg
from pipeline.reports.unread import unread_rows

ROOT = Path(__file__).resolve().parents[1]
J = "west.nd_magnet."
COLS = ["value_low", "value_central", "value_high"]


def _after_hb(cfg):
    """The variants of block HB's chain step and every step after it (hill-climb MT's rule steps and D-HC-42's values follow HB's)."""
    chain = cfg["phase8b"]["chain"]
    return tuple(dict.fromkeys(st["variant"] for st in chain[[st["step"] for st in chain].index("hbm binding headroom") :]))


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _texts(cfg):
    _, ret, _ = phase2.specs(dict(cfg, phase2=cfg["phase6"]))
    return ret


def test_the_config_and_the_row():
    cfg, table, _ = _setup()
    m = cfg["model"]
    assert m["nd_magnet_supply"] == "own" and m["west_supply"] == "own_gate" and m["west_floor"] == "unsourced" and m["west_inputs"] == "p3"
    assert cfg["variants"]["nd_magnet_supply_common"] == {"nd_magnet_supply": "common"}
    assert "nd_magnet_supply_common" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "nd_magnet_supply_common" in plan["robustness_rule"]["specs"]
    assert cfg["west"]["sites_p3"]["own_floor"] == ["nd_magnet"] and "nd_magnet" not in cfg["west"]["sites_p3"]["in_gate"]
    own = [float(x) for x in table.loc[J + "supply_own", COLS]]
    slack = [float(x) for x in table.loc["west.supply_slack", COLS]]
    ratio0 = [float(x) for x in table.loc[J + "supply_ratio0", COLS]]
    # D-HC-27: fitted so the row's PERT matches the old product's 5th, 50th and 95th percentiles (before: its 1st/50th/99th, and its
    # corners and centrals, 0.6 | 1.8 | 3.6); the high end passes the old corner (a wider tail, never a narrower band)
    assert own == [0.62, 1.5, 4.2]
    corners = [s * r for s, r in zip(slack, ratio0)]
    assert corners[0] < own[0] and own[2] > corners[2]
    q = pert(np.array([0.05, 0.5, 0.95]), *own)
    assert np.allclose(q, [0.888, 1.730, 2.958], rtol=0.01)
    # the chain: the new step, on chain8b_so (block CS's later step at its rule before); every earlier step reads the common pool
    chain = cfg["phase8b"]["chain"][
        : [s["step"] for s in cfg["phase8b"]["chain"]].index("hbm binding headroom") + 1
    ]  # up to block HB's step (MT's and D-HC-42's steps follow it)
    assert chain[-5] == {"step": "nd_magnet supply_own", "variant": "chain8b_so", "changes": ["nd_magnet supply_own"]}
    assert variant_cfg(cfg, "chain8b_so")["model"]["nd_magnet_supply"] == "own"
    for k in (k for k in cfg["variants"] if k.startswith(("chain7_", "chain8_", "chain8b_")) and k not in ("chain8b_so", "chain8b_cs") + _after_hb(cfg)):
        assert variant_cfg(cfg, k)["model"]["nd_magnet_supply"] == "common", k


def test_own_supply_follows_the_setting():
    cfg, table, _ = _setup()
    p = values(table, {})
    inputs = ["transformer", "battery", "nd_magnet", "gallium"]
    assert OWN_SUPPLY == {"nd_magnet": "nd_magnet_supply"}
    assert own_supply(p, cfg, inputs) == ["transformer", "battery", "nd_magnet"]
    assert own_supply(p, variant_cfg(cfg, "nd_magnet_supply_common"), inputs) == ["transformer", "battery"]
    missing = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "nd_magnet_supply"})
    assert own_supply(p, missing, inputs) == ["transformer", "battery"]  # a config without the setting: the rule before
    P = {J + "supply_own": np.array([1.0, 2.0]), "west.battery.supply_own": np.array([1.0, 1.0])}
    assert own_supply(P, cfg, ["nd_magnet", "battery", "pv"]) == ["nd_magnet", "battery"]  # a batch: the rows' presence


def test_unread_rows_name_the_row_the_setting_leaves():
    cfg, table, _ = _setup()
    params = set(table.index)
    assert J + "supply_ratio0" in unread_rows(cfg, params) and J + "supply_own" not in unread_rows(cfg, params)
    old = variant_cfg(cfg, "nd_magnet_supply_common")
    assert J + "supply_own" in unread_rows(old, params) and J + "supply_ratio0" not in unread_rows(old, params)


def test_west_supply_common_leaves_every_own_row_unread():
    """Hill-climb FX4 (AR3 M11): under west_supply common every input's supply_own and spare_china row is unread (marked), and
    moving them moves nothing; under the default they are read (battery's moves the baseline)."""
    cfg, table, grid = _setup()
    params = set(table.index)
    rows = {k for k in params if k.startswith("west.") and k.endswith((".supply_own", ".spare_china"))}
    assert {"west.battery.supply_own", "west.inp.supply_own", "west.battery.spare_china"} <= rows
    common = variant_cfg(cfg, "west_supply_common")
    u = unread_rows(common, params)
    assert rows <= set(u) and "west.spare_china_share" not in u and "west.supply_slack" not in u
    assert all(u[k].startswith(("model.west_supply: common", "model.nd_magnet_supply: common")) for k in rows)
    channel_only = {k for k, why in unread_rows(cfg, params).items() if why.startswith("model.west_v4:")}  # power2's inputs (off)
    assert not rows - {J + "supply_own"} - channel_only & set(unread_rows(cfg, params))  # the default reads them
    p = values(table)
    moved = p | {k: p[k] * (0.5 if k.endswith("supply_own") else 0.2) for k in rows}
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for c, same in ((common, True), (cfg, False)):  # (own_gate floors the baseline: the rows move the cut's result)
        a, b = west.simulate(p, c, grid), west.simulate(moved, c, grid)
        assert np.array_equal(a["C"], b["C"]) or not same
        assert np.array_equal(west.simulate(p, c, grid, sweeping, base=a)["C"], west.simulate(moved, c, grid, sweeping, base=b)["C"]) == same


def _draws(n=8, seed=7):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _run(P, cfg, grid, text, key="C"):
    out = []
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        base = west.simulate(p, cfg, grid)
        out.append(west.simulate(p, cfg, grid, {**text, "sunset": False}, base=base)[key])
    return np.array(out)


def _bases(P, cfg, grid, key="C"):
    return np.array([west.simulate(batch.draw(P, i), cfg, grid)[key] for i in range(batch.size(P))])


def test_own_reads_supply_own_and_common_reads_the_pool():
    """own: supply_ratio0 moves nothing and supply_own bites; it equals common with slack x ratio0 set to supply_own. common: supply_own
    moves nothing (the rule before exactly)."""
    cfg, _, grid = _setup()
    common = variant_cfg(cfg, "nd_magnet_supply_common")
    tc = _texts(cfg)["TC"]
    assert tc["nd_magnet"] == "retal.TC.depth"
    n = 6
    # a partial cut on magnets with no other softener, so the spare above the baseline's order is what arrives
    P = dict(
        _draws(n),
        **{
            J + "exposure": np.ones(n),
            J + "design_out": np.zeros(n),
            J + "alpha": np.zeros(n),
            J + "outbid": np.zeros(n),
            J + "stock_months": np.full(n, 1.0),
            "retal.TC.depth": np.full(n, 0.5),
            "retal.TC.depth.ree": np.full(n, 0.5),
            "retal.TC.depth.metals": np.full(n, 0.5),
        },
    )
    a = _run(P, cfg, grid, tc)
    assert np.array_equal(_run(dict(P, **{J + "supply_ratio0": 3.0 - P[J + "supply_ratio0"]}), cfg, grid, tc), a)
    lo, hi = dict(P, **{J + "supply_own": np.full(n, 1.0)}), dict(P, **{J + "supply_own": np.full(n, 3.6)})
    assert not np.array_equal(_run(lo, cfg, grid, tc), _run(hi, cfg, grid, tc))  # the row bites under own
    same = dict(P, **{J + "supply_ratio0": P[J + "supply_own"] / P["west.supply_slack"]})  # the slack stays: other inputs read it
    assert np.allclose(_run(same, common, grid, tc), a, rtol=1e-12, atol=1e-12)  # own = common with the pool at the row
    b = _run(P, common, grid, tc)
    assert np.array_equal(_run(dict(P, **{J + "supply_own": 3.6 - P[J + "supply_own"]}), common, grid, tc), b)


def test_the_floor_keeps_the_baseline_whatever_the_ratio():
    """Under west_floor unsourced nd_magnet keeps the baseline's order as a floor (own_floor): its own ratio, however low, never
    slows the baseline. Under west_floor in_gate (the floor's rule before) a ratio well below 1 does."""
    cfg, _, grid = _setup()
    P = _draws(4)
    lo, hi = dict(P, **{J + "supply_own": np.full(4, 0.3)}), dict(P, **{J + "supply_own": np.full(4, 3.6)})
    assert np.array_equal(_bases(lo, cfg, grid), _bases(hi, cfg, grid))
    narrow = variant_cfg(cfg, "west_floor_in_gate")
    assert narrow["model"]["west_floor"] == "in_gate"
    assert (_bases(lo, narrow, grid) < _bases(hi, narrow, grid) - 1e-9).any()


@pytest.mark.parametrize("spec", ["default", "nd_magnet_supply_common"])
def test_batch_equals_per_draw(spec):
    """bwest against west under both settings, on the truce-collapse texts (bit for bit)."""
    cfg, _, grid = _setup()
    c = variant_cfg(cfg, spec)
    P = _draws(8, seed=11)
    n = batch.size(P)
    bb = bwest.simulate(P, c, grid)
    bases = [west.simulate(batch.draw(P, i), c, grid) for i in range(n)]
    bad = batch.compare(bb, bases)
    for r in ("TC", "TCf"):
        cz = {**_texts(cfg)[r], "sunset": False}
        sb = bwest.simulate(P, c, grid, cz, base=bb)
        ss = [west.simulate(batch.draw(P, i), c, grid, cz, base=bases[i]) for i in range(n)]
        bad += [f"{r}: {x}" for x in batch.compare(sb, ss)]
    assert bad == []


def test_a_base_from_the_other_setting_is_not_reused():
    """bwest reuses a baseline only from the same West flags: nd_magnet_supply is one of them."""
    cfg, _, _ = _setup()
    assert bwest.west_flags(cfg) != bwest.west_flags(variant_cfg(cfg, "nd_magnet_supply_common"))
