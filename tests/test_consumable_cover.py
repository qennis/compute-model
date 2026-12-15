"""Hill-climb block CS (deviations D226, D227): model.consumable_cover. own (default): a part with a row <part>.cover_months reads its
shared pool from that row, in months of its own gross failures (model.core.cover_months; today hbm_thin.wheel_blade, grinding wheels and
dicing blades); every other part keeps stock.cover_months x its cover_scale. scaled (variant consumable_cover_scaled, the rule before):
every part reads the product, and the new row is not read.

(a) the switch, its variant, the robustness set, the row and the chain; (b) cover_months on one draw and on a batch; (c) scaled is
today's rule exactly, and under own the row set to the product reproduces it bit for bit, while the row moves only the part's own
pool; (d) the per-draw (china) and batch (bchina) blocks agree draw for draw under both settings; (e) the stress test's infinite stocks
reach the row."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, cover_months, load_params, make_grid, sample, sampling_args, values
from model.scenarios import _matching, variant_cfg

ROOT = Path(__file__).resolve().parents[1]
PART = "hbm_thin.wheel_blade"
ROW, SCALE, COVER = PART + ".cover_months", PART + ".cover_scale", "stock.cover_months"
RESIST = "litho.resist.cover_months"  # block RST (D-HC-49): the other part with an own row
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


def test_the_switch_its_variant_the_row_and_the_chain():
    cfg, table, _ = _setup()
    assert cfg["model"]["consumable_cover"] == "own"
    assert cfg["variants"]["consumable_cover_scaled"] == {"consumable_cover": "scaled"}
    assert "consumable_cover_scaled" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "consumable_cover_scaled" in plan["robustness_rule"]["specs"]
    got = {k: tuple(float(x) for x in table.loc[k, COLS]) for k in (ROW, SCALE, COVER)}
    # D-HC-26 addendum (block FX3; AR2 E2): the old product's 1st, 50th and 99th percentiles on the canonical sampler (before: its
    # corners end to end, 0.6 | 12 | 72, which the product almost never reaches), inside the product's corners
    assert got[ROW] == (2.0, 9.8, 51.0)
    corners = tuple(a * b for a, b in zip(got[COVER], got[SCALE], strict=True))
    assert corners[0] < got[ROW][0] and got[ROW][2] < corners[2]
    # wheels and blades have an own row, and since block RST (D-HC-49) the Japanese resist (litho.resist.cover_months)
    # B1's west.v2s.<j>.cover_months rows (D-RS-B1-05) are read by pipeline.restructure.b1_run only, never by a model run
    # (core.unread_rows); they are not China consumable covers (D-RS-INT-07). parts.stocked.cover_months (params/fade_reach.csv since
    # fadeswitch, D-RS-FADE-07) is the litho scanner parts' pool under parts_supply stocked, not a consumable cover (D-RS-INT-38)
    assert sorted(k for k in table.index if k.endswith(".cover_months") and k != COVER and not k.startswith("west.v2s.")) == sorted(
        [ROW, RESIST, "parts.stocked.cover_months"]
    )
    # the chain up to block HB's step (hill-climb MT and D-HC-42 added steps after it, each on HB's rule)
    chain = cfg["phase8b"]["chain"][: [s["step"] for s in cfg["phase8b"]["chain"]].index("hbm binding headroom") + 1]
    # block HB (D231) added a later step: CS's step and the value steps run on chain8b_cs (HB's rule before)
    assert chain[-3] == {"step": "D-HC-26 values", "variant": "chain8b_cs", "changes": ["D-HC-26 values"]}
    assert chain[-4] == {"step": "consumable cover", "variant": "chain8b_cs", "changes": ["consumable cover"]}
    assert chain[-5] == {"step": "nd_magnet supply_own", "variant": "chain8b_so", "changes": ["nd_magnet supply_own"]}
    assert cfg["variants"]["chain8b_so"] == {"consumable_cover": "scaled", "hbm_headroom": "common", **cfg["variants"]["chain8b_hb"]}
    assert variant_cfg(cfg, "chain8b_cs")["model"]["consumable_cover"] == "own"
    assert variant_cfg(cfg, "chain8b_fix051")["model"]["consumable_cover"] == "scaled"
    for k in (
        k for k in cfg["variants"] if k.startswith(("chain7_", "chain8_", "chain8b_")) and k not in ("chain8b_cs",) + _after_hb(cfg)
    ):  # every earlier step: the rule before
        assert variant_cfg(cfg, k)["model"]["consumable_cover"] == "scaled", k
    changes = yaml.safe_load(open(ROOT / "configs/phase8b_changes.yaml"))["changes"]
    assert changes["consumable cover"] == [] and ROW in changes["D-HC-26 values"]  # CS's values until the D-HC-26 step
    assert cfg["phase8b"]["old_rows"][ROW] == [0.6, 12, 72]


def test_cover_months_on_a_draw_and_a_batch():
    cfg, table, _ = _setup()
    old = variant_cfg(cfg, "consumable_cover_scaled")
    p = values(table, {ROW: 30.0, COVER: 9.0, SCALE: 2.0})
    assert cover_months(p, cfg, PART, p[SCALE]) == 30.0
    assert cover_months(p, old, PART, p[SCALE]) == 18.0
    assert cover_months(p, {"model": {}}, PART, p[SCALE]) == 18.0  # a config without the key: the rule before
    e = "etch.esc"  # a part without its own row keeps the product
    assert cover_months(p, cfg, e, p[e + ".cover_scale"]) == 9.0 * p[e + ".cover_scale"]
    P = {ROW: np.array([1.0, 50.0]), COVER: np.array([6.0, 24.0])}
    assert np.array_equal(cover_months(P, cfg, PART, np.array([0.5, 3.0])), P[ROW])
    assert np.array_equal(cover_months(P, old, PART, np.array([0.5, 3.0])), np.array([3.0, 72.0]))


def _pool(p, c, grid):
    return china.simulate(p, c, grid)


def test_scaled_is_the_rule_before_and_own_reads_only_its_part():
    """scaled never reads the row; own with the row at the product reproduces scaled bit for bit (baseline and a cut); own with another
    value moves the wheels-and-blades pool and no other part's pool."""
    cfg, table, grid = _setup()
    old = variant_cfg(cfg, "consumable_cover_scaled")
    allied = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    names, X = sample(table, 3, 5, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for i in range(3):
        p = batch.draw(P, i)
        a = _pool(p, old, grid)
        b = _pool(dict(p, **{ROW: p[ROW] * 3 + 1, RESIST: p[RESIST] * 3 + 1}), old, grid)  # the rows are not read under scaled
        assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["S"]["wheel_blade"], b["S"]["wheel_blade"])
        same = dict(p, **{ROW: p[COVER] * p[SCALE], RESIST: p[COVER] * p["litho.resist.cover_scale"]})
        c = _pool(same, cfg, grid)
        assert np.array_equal(a["C"], c["C"]) and all(np.array_equal(a["S"][k], c["S"][k]) for k in a["S"])
        m = allied["M"]
        assert np.array_equal(china.simulate(p, old, grid, m, base=a)["C"], china.simulate(same, cfg, grid, m, base=c)["C"])
        d = _pool(dict(p, **{ROW: 2 * p[COVER] * p[SCALE], RESIST: p[COVER] * p["litho.resist.cover_scale"]}), cfg, grid)
        assert d["S"]["wheel_blade"][0] > 1.5 * a["S"]["wheel_blade"][0]  # twice the stock at t=0, less the first step's use
        assert all(np.array_equal(a["S"][k], d["S"][k]) for k in a["S"] if k != "wheel_blade")


@pytest.mark.parametrize("spec", ["default", "consumable_cover_scaled"])
def test_batch_equals_per_draw(spec):
    """bchina against china under both settings, the baseline and the allied texts M and M-full, on sampled draws with the row spread
    over its range (bit for bit on compute, chips and the binding utilisation)."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, spec)
    names, X = sample(table, 5, 23, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    P[ROW] = np.array([0.6, 5.0, 12.0, 40.0, 72.0])
    allied = phase2.specs(dict(c, phase2=c["phase6"]))[0]
    bb = bchina.simulate(P, c, grid, full=True)
    bases = [china.simulate(batch.draw(P, i), c, grid) for i in range(5)]
    bad = []
    for label in (None, "M", "M-full"):
        sb = bb if label is None else bchina.simulate(P, c, grid, allied[label], base=bb, full=True)
        for i in range(5):
            r = bases[i] if label is None else china.simulate(batch.draw(P, i), c, grid, allied[label], base=bases[i])
            for k in ("C", "N_Z"):
                if not np.array_equal(np.asarray(sb[k])[i], np.asarray(r[k])):
                    bad.append(f"{label} draw {i}: {k}")
            esc = [k for k in r["S"] if k.startswith("esc")]  # esc_us and esc_jp under esc_follow_vendors (hill-climb MT)
            assert esc
            for k in ("wheel_blade", *esc):
                if not np.array_equal(np.asarray(sb["S"][k])[i], np.asarray(r["S"][k])):
                    bad.append(f"{label} draw {i}: S.{k}")
    assert bad == []


def test_stress_infinite_stocks_reach_the_row():
    cfg, table, _ = _setup()
    hit = _matching(table, cfg["stress"]["removals"]["infinite stocks"]["suffixes"])
    assert COVER in hit and ROW in hit and SCALE not in hit
