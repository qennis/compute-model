"""Hill-climb block MG (deviations D219, D220): model.nd_magnet_share. split (default): west.nd_magnet.china_share is computed per draw
as west.nd_magnet.exposure x west.nd_magnet.origin_share (model.core.share_rows, called by west.simulate and bwest.simulate). joint
(variant nd_magnet_joint, the rule before): the row as drawn, and the exposure row is not read. Under joint the model is today's exactly;
under split, a drawn china_share equal to the product reproduces split; the per-draw (west) and batch (bwest) blocks agree draw for draw
under both."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, phase2, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, share_rows, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
J = "west.nd_magnet."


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


def test_the_config_and_its_rows():
    cfg, table, _ = _setup()
    assert cfg["model"]["nd_magnet_share"] == "split" and cfg["model"]["west_inputs"] == "p3"
    assert cfg["variants"]["nd_magnet_joint"] == {"nd_magnet_share": "joint"}
    assert "nd_magnet_joint" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "nd_magnet_joint" in plan["robustness_rule"]["specs"]
    cols = ["value_low", "value_central", "value_high"]
    got = {k: tuple(float(x) for x in table.loc[J + k, cols]) for k in ("china_share", "exposure", "origin_share")}
    assert got == {"china_share": (0.05, 0.35, 0.8), "exposure": (0.05, 0.41, 0.95), "origin_share": (0.6, 0.85, 0.95)}
    # nothing narrows: the product's range under split contains the old row's, and its central is the old central
    assert got["exposure"][0] * got["origin_share"][0] <= 0.05 and got["exposure"][2] * got["origin_share"][2] >= 0.8
    assert got["exposure"][1] * got["origin_share"][1] == pytest.approx(0.35, abs=0.002)
    # block DY (D221) added a later step: nd_magnet split runs on chain8b_mg (DY's split at its rule before), the step before on chain8b_ts
    chain = cfg["phase8b"]["chain"][
        : [s["step"] for s in cfg["phase8b"]["chain"]].index("hbm binding headroom") + 1
    ]  # up to block HB's step (MT's and D-HC-42's steps follow it)
    assert {"step": "nd_magnet split", "variant": "chain8b_mg", "changes": ["nd_magnet split"]} == chain[
        -9
    ]  # DY, FX1, FX5 values, SO, CS, FX3, D-HC-30, HB after
    assert variant_cfg(cfg, "chain8b_mg")["model"]["nd_magnet_share"] == "split"
    assert chain[-10]["variant"] == "chain8b_ts" and variant_cfg(cfg, "chain8b_ts")["model"]["nd_magnet_share"] == "joint"
    for k in (
        k
        for k in cfg["variants"]
        if k.startswith(("chain7_", "chain8_", "chain8b_"))
        and k not in ("chain8b_mg", "chain8b_dy", "chain8b_fix051", "chain8b_so", "chain8b_cs") + _after_hb(cfg)
    ):  # earlier steps
        assert variant_cfg(cfg, k)["model"]["nd_magnet_share"] == "joint", k


def test_share_rows_multiplies_under_split_and_leaves_p_alone_under_joint():
    cfg, table, _ = _setup()
    cfg = variant_cfg(cfg, "dy_magnet_joint")  # nd_magnet's setting alone (block DY's dy_magnet_share is tests/test_dy_magnet_split.py's)
    p = values(table, {J + "exposure": 0.3, J + "origin_share": 0.9, J + "china_share": 0.77})
    q = share_rows(p, cfg)
    assert q is not p and q[J + "china_share"] == 0.3 * 0.9 and p[J + "china_share"] == 0.77
    assert {k: v for k, v in q.items() if k != J + "china_share"} == {k: v for k, v in p.items() if k != J + "china_share"}
    assert share_rows(p, variant_cfg(cfg, "nd_magnet_joint")) is p
    assert share_rows(p, dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "nd_magnet_share"})) is p  # missing: joint
    P = {J + "exposure": np.array([0.1, 0.5]), J + "origin_share": np.array([0.8, 0.9]), J + "china_share": np.array([0.2, 0.2])}
    assert np.array_equal(share_rows(P, cfg)[J + "china_share"], P[J + "exposure"] * P[J + "origin_share"])

    class Recorded(dict):
        pass

    assert type(share_rows(Recorded(p), cfg)) is Recorded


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
    """joint reads the drawn china_share and never the exposure row (today's model exactly); split is joint with china_share set to
    the product; with a different exposure split moves the West under the truce collapse."""
    cfg, _, grid = _setup()
    joint = variant_cfg(cfg, "nd_magnet_joint")
    tc = _texts(cfg)["TC"]
    assert tc["nd_magnet"] == "retal.TC.depth"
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
            J + "stock_months": np.full(6, 1.0),
            J + "alpha": np.zeros(6),
            J + "outbid": np.zeros(6),
        },
    )
    none = dict(full, **{J + "exposure": np.zeros(6)})
    assert not np.array_equal(_run(full, cfg, grid, tc), _run(none, cfg, grid, tc))  # the exposure row bites under split


@pytest.mark.parametrize("spec", ["default", "nd_magnet_joint"])
def test_batch_equals_per_draw(spec):
    """bwest against west under both settings, on the truce-collapse texts (bit for bit)."""
    cfg, _, grid = _setup()
    c = variant_cfg(cfg, spec)
    P = _draws(8, seed=11)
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
    """bwest reuses a baseline only from the same West flags: nd_magnet_share is one of them."""
    cfg, _, _ = _setup()
    assert bwest.west_flags(cfg) != bwest.west_flags(variant_cfg(cfg, "nd_magnet_joint"))
