"""Hill-climb block DY (deviations D221, D222): model.dy_magnet_share. split (default): west.dy_magnet.china_share is computed per draw
as west.dy_magnet.exposure x west.dy_magnet.origin_share (model.core.share_rows, as block MG's nd_magnet split; each input reads its own
setting). joint (variant dy_magnet_joint, the rule before): the row as drawn, and the exposure row is not read. Under split, a drawn
china_share equal to the product under joint reproduces split; the per-draw (west) and batch (bwest) blocks agree draw for draw."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, p7out, phase2, west
from model.core import SPLIT_SHARES, apply_overrides, load_params, make_grid, sample, sampling_args, share_rows, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
J, N = "west.dy_magnet.", "west.nd_magnet."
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


def test_the_config_rows_variant_robustness_set_and_chain():
    cfg, table, _ = _setup()
    assert cfg["model"]["dy_magnet_share"] == "split" and SPLIT_SHARES["dy_magnet"] == "dy_magnet_share"
    assert cfg["variants"]["dy_magnet_joint"] == {"dy_magnet_share": "joint"}
    assert "dy_magnet_joint" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "dy_magnet_joint" in plan["robustness_rule"]["specs"]
    got = {k: tuple(float(x) for x in table.loc[J + k, COLS]) for k in ("china_share", "exposure", "origin_share")}
    assert got == {"china_share": (0.0, 0.1, 0.6), "exposure": (0.0, 0.12, 0.71), "origin_share": (0.6, 0.85, 0.97)}
    # nothing narrows: the product's range under split contains the old row's, and its central is the old central
    assert got["exposure"][0] * got["origin_share"][0] <= 0.0 and got["exposure"][2] * got["origin_share"][2] >= 0.6
    assert got["exposure"][1] * got["origin_share"][1] == pytest.approx(0.1, abs=0.005)
    # origin_share widened at the low end and its central moved to nd_magnet's (the same quantity, China's share of the magnets by maker)
    assert got["origin_share"][1] == float(table.loc[N + "origin_share", "value_central"])
    # blocks FX1 (FIX-051), SO and CS added later steps: dy_magnet split runs on chain8b_dy (FIX-051's rule before)
    chain = cfg["phase8b"]["chain"][
        : [s["step"] for s in cfg["phase8b"]["chain"]].index("hbm binding headroom") + 1
    ]  # up to block HB's step (MT's and D-HC-42's steps follow it)
    assert {"step": "dy_magnet split", "variant": "chain8b_dy", "changes": ["dy_magnet split"]} == chain[-8]
    assert variant_cfg(cfg, "chain8b_dy")["model"]["dy_magnet_share"] == "split"
    assert chain[-9]["variant"] == "chain8b_mg"
    assert cfg["variants"]["chain8b_mg"] == {
        "dy_magnet_share": "joint",
        "tc_depth_draw": "fold",
        "nd_magnet_supply": "common",
        "consumable_cover": "scaled",
        "hbm_headroom": "common",
        **cfg["variants"]["chain8b_hb"],
    }
    for k in (
        k
        for k in cfg["variants"]
        if k.startswith(("chain7_", "chain8_", "chain8b_")) and k not in ("chain8b_dy", "chain8b_fix051", "chain8b_so", "chain8b_cs") + _after_hb(cfg)
    ):  # earlier steps
        assert variant_cfg(cfg, k)["model"]["dy_magnet_share"] == "joint", k


def test_earlier_chain_steps_keep_origin_shares_old_values():
    """origin_share's values moved (D221) and the model reads the row under both settings, so it belongs to the DY step: every earlier
    step reads the reference run's 0.8 | 0.92 | 0.97."""
    cfg, _, _ = _setup()
    table = load_params(ROOT / cfg["params_dir"])
    steps, unattributed = p7out.step_tables(table, cfg, "phase8b")
    assert unattributed == []
    dy = [st["step"] for st, _ in steps].index("dy_magnet split")
    for i, (st, t) in enumerate(steps):  # DY's step and every later one read DY's values
        want = ["0.6", "0.85", "0.97"] if i >= dy else ["0.8", "0.92", "0.97"]
        assert list(t.loc[J + "origin_share", COLS]) == want, st["step"]


def test_share_rows_reads_each_inputs_own_setting():
    cfg, table, _ = _setup()
    p = values(
        table, {J + "exposure": 0.3, J + "origin_share": 0.9, J + "china_share": 0.77, N + "exposure": 0.5, N + "origin_share": 0.8, N + "china_share": 0.11}
    )
    both = share_rows(p, cfg)
    assert both[J + "china_share"] == 0.3 * 0.9 and both[N + "china_share"] == 0.5 * 0.8 and p[J + "china_share"] == 0.77
    dy_only = share_rows(p, variant_cfg(cfg, "nd_magnet_joint"))
    assert dy_only[J + "china_share"] == 0.3 * 0.9 and dy_only[N + "china_share"] == 0.11
    nd_only = share_rows(p, variant_cfg(cfg, "dy_magnet_joint"))
    assert nd_only[J + "china_share"] == 0.77 and nd_only[N + "china_share"] == 0.5 * 0.8
    assert share_rows(p, variant_cfg(variant_cfg(cfg, "dy_magnet_joint"), "nd_magnet_joint")) is p
    assert {k: v for k, v in both.items() if k not in (J + "china_share", N + "china_share")} == {
        k: v for k, v in p.items() if k not in (J + "china_share", N + "china_share")
    }
    P = {J + "exposure": np.array([0.1, 0.5]), J + "origin_share": np.array([0.8, 0.9]), J + "china_share": np.array([0.2, 0.2])}
    assert np.array_equal(share_rows(P, variant_cfg(cfg, "nd_magnet_joint"))[J + "china_share"], P[J + "exposure"] * P[J + "origin_share"])


def _draws(n=8, seed=7):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _run(P, cfg, grid, text):
    out = []
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        base = west.simulate(p, cfg, grid)
        out.append(west.simulate(p, cfg, grid, {**text, "sunset": False}, base=base)["C"])
    return np.array(out)


def test_joint_ignores_exposure_and_split_with_the_product_drawn_is_joint():
    """joint reads the drawn china_share and never the exposure row; split is joint with china_share set to the product; with a
    different exposure split moves the West under the truce collapse."""
    cfg, _, grid = _setup()
    joint = variant_cfg(cfg, "dy_magnet_joint")
    tc = _texts(cfg)["TC"]
    assert tc["dy_magnet"] == "retal.TC.depth"
    P = _draws(6)
    a = _run(P, joint, grid, tc)
    assert np.array_equal(_run(dict(P, **{J + "exposure": 1 - P[J + "exposure"]}), joint, grid, tc), a)
    prod = dict(P, **{J + "china_share": P[J + "exposure"] * P[J + "origin_share"]})
    assert np.array_equal(_run(P, cfg, grid, tc), _run(prod, joint, grid, tc))
    full = dict(
        P,
        **{
            J + "exposure": np.ones(6),
            J + "origin_share": np.ones(6),
            J + "design_out": np.zeros(6),
            J + "pre_cut": np.zeros(6),
            J + "stock_months": np.full(6, 1.0),
            J + "alpha": np.zeros(6),
            J + "outbid": np.zeros(6),
        },
    )
    none = dict(full, **{J + "exposure": np.zeros(6)})
    assert not np.array_equal(_run(full, cfg, grid, tc), _run(none, cfg, grid, tc))  # the exposure row bites under split


@pytest.mark.parametrize("spec", ["default", "dy_magnet_joint"])
def test_batch_equals_per_draw(spec):
    """bwest against west under both settings, on the truce-collapse texts (bit for bit)."""
    cfg, _, grid = _setup()
    c = variant_cfg(cfg, spec)
    P = _draws(8, seed=13)
    n = batch.size(P)
    bb = bwest.simulate(P, c, grid)
    bases = [west.simulate(batch.draw(P, i), c, grid) for i in range(n)]
    bad = []
    for r in ("TC", "TCf"):
        cz = {**_texts(cfg)[r], "sunset": False}
        sb = bwest.simulate(P, c, grid, cz, base=bb)
        ss = [west.simulate(batch.draw(P, i), c, grid, cz, base=bases[i]) for i in range(n)]
        bad += [f"{r}: {x}" for x in batch.compare(sb, ss)]
    assert bad == []


def test_a_base_from_the_other_setting_is_not_reused():
    cfg, _, _ = _setup()
    assert bwest.west_flags(cfg) != bwest.west_flags(variant_cfg(cfg, "dy_magnet_joint"))
