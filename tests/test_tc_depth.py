"""Hill-climb block TS (D-HC-12's split; deviations D217, D218): model.tc_depth. split (default): a truce-collapse input listed under a
group row in configs/toy.yaml tc_depth_groups reads that row where its text names retal.TC.depth (gallium and germanium
retal.TC.depth.metals; dy_magnet, nd_magnet and faraday retal.TC.depth.ree); tungsten, inp and battery keep retal.TC.depth. shared
(variant tc_depth_shared, the rule before): every input reads retal.TC.depth. The per-draw (west) and batch (bwest) blocks agree
draw for draw under both; under shared the group rows are not read; under split, group rows equal to the shared row reproduce shared.
Hill-climb MT (model.tc_cells own, the default since block MT; SC, FE2-6): battery (finished LFP cells) reads its own group row
retal.TC.depth.cells; tungsten and inp keep retal.TC.depth (tests/test_mt_methods.py has the flag's rule before, tc_cells shared)."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, depthslices, phase2, west
from model.core import apply_overrides, depth_rows, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
ROWS = ("retal.TC.depth", "retal.TC.depth.metals", "retal.TC.depth.ree", "retal.TC.depth.cells")
METALS, REE, CELLS, SHARED = {"gallium", "germanium"}, {"dy_magnet", "nd_magnet", "faraday"}, {"battery"}, {"tungsten", "inp"}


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
    assert cfg["model"]["tc_depth"] == "split"
    assert cfg["variants"]["tc_depth_shared"] == {"tc_depth": "shared"}
    assert "tc_depth_shared" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "tc_depth_shared" in plan["robustness_rule"]["specs"]
    g = cfg["tc_depth_groups"]
    assert g["shared"] == "retal.TC.depth"
    assert set(g["groups"]["retal.TC.depth.metals"]) == METALS and set(g["groups"]["retal.TC.depth.ree"]) == REE
    cols = ["value_low", "value_central", "value_high"]
    got = {r: tuple(float(x) for x in table.loc[r, cols]) for r in ROWS}
    # the corpus re-derivation (D-HC-42, block SC): the shared and metals lows widened, ree's low widened to 0.25 (SC's option A), the
    # metals' central to 0.75; the cells' own row (hill-climb MT/SC)
    assert got == {
        "retal.TC.depth": (0.15, 0.75, 1.0),
        "retal.TC.depth.metals": (0.15, 0.75, 1.0),
        "retal.TC.depth.ree": (0.25, 0.75, 1.0),
        "retal.TC.depth.cells": (0.0, 0.1, 0.5),
    }
    tc = _texts(cfg)["TC"]
    named = {j for j, v in tc.items() if v == "retal.TC.depth"}
    assert named == METALS | REE | CELLS | SHARED  # every group input is one of TC's eight
    up = cfg["stochastic"]["common"]["fold"]["up"]
    assert "retal.TC.depth" in up and "retal.TC.depth.*" in up  # the group rows move with the shared row (fold, up)
    assert not any(v in ROWS[1:] for t in _texts(cfg).values() for v in t.values())  # texts name only the shared row


def test_depth_rows_maps_each_group():
    cfg, _, _ = _setup()
    tc = _texts(cfg)["TC"]
    split = depth_rows(cfg, tc)
    assert {j for j in tc if split[j] == "retal.TC.depth.metals"} == METALS
    assert {j for j in tc if split[j] == "retal.TC.depth.ree"} == REE
    assert {j for j in tc if split[j] == "retal.TC.depth.cells"} == CELLS
    assert {j for j in tc if split[j] == "retal.TC.depth"} == SHARED
    assert {k: v for k, v in split.items() if k not in METALS | REE | CELLS} == {k: v for k, v in tc.items() if k not in METALS | REE | CELLS}
    assert {j for j, v in depth_rows(variant_cfg(cfg, "tc_cells_shared"), tc).items() if v == "retal.TC.depth"} == SHARED | CELLS
    assert depth_rows(variant_cfg(cfg, "tc_depth_shared"), tc) == tc  # the rule before: as written
    assert depth_rows(cfg, {"gallium": 1.0, "dy_magnet": "retal.R2.depth"}) == {"gallium": 1.0, "dy_magnet": "retal.R2.depth"}
    for r in ("R2w", "R4", "R3"):  # no other text names the shared row: unchanged
        assert depth_rows(cfg, _texts(cfg)[r]) == _texts(cfg)[r]


def _draws(n=10, seed=5, **over):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    k = np.arange(n)
    P["retal.TC.depth.metals"] = np.where(k % 2 == 0, 0.0, 1.0)  # distinct rows, so a wrong read shows
    P["retal.TC.depth.ree"] = np.where(k % 3 == 0, 0.2, 0.95)
    P["retal.TC.depth"] = np.where(k % 4 == 0, 0.6, 0.85)
    P["retal.TC.depth.cells"] = np.where(k % 5 == 0, 0.05, 0.4)
    P.update(over)
    return P


def test_split_reads_each_groups_row():
    cfg, _, grid = _setup()
    P = _draws()
    tc = _texts(cfg)["TC"]
    for i in range(3):
        p = batch.draw(P, i)
        cz, _, _, _ = west._retaliation(p, cfg, grid, tc)
        for j in METALS:
            assert cz[j] == p["retal.TC.depth.metals"]
        for j in REE:
            assert cz[j] == p["retal.TC.depth.ree"]
        for j in CELLS:
            assert cz[j] == p["retal.TC.depth.cells"]
        for j in SHARED:
            assert cz[j] == p["retal.TC.depth"]
        cz0, _, _, _ = west._retaliation(p, variant_cfg(cfg, "tc_depth_shared"), grid, tc)
        assert all(cz0[j] == p["retal.TC.depth"] for j in METALS | REE | CELLS | SHARED)
    czb, _, _, _ = bwest._retaliation(P, cfg, grid, tc, batch.size(P))
    assert np.array_equal(czb["gallium"], P["retal.TC.depth.metals"]) and np.array_equal(czb["faraday"], P["retal.TC.depth.ree"])
    assert np.array_equal(czb["battery"], P["retal.TC.depth.cells"]) and np.array_equal(czb["inp"], P["retal.TC.depth"])


def _run(P, cfg, grid, text):
    n = batch.size(P)
    out = []
    for i in range(n):
        p = batch.draw(P, i)
        base = west.simulate(p, cfg, grid)
        out.append(west.simulate(p, cfg, grid, {**text, "sunset": False}, base=base)["C"])
    return np.array(out)


def test_split_with_equal_rows_reproduces_shared_and_shared_ignores_the_group_rows():
    cfg, _, grid = _setup()
    shared = variant_cfg(cfg, "tc_depth_shared")
    tc = _texts(cfg)["TC"]
    P = _draws(6)
    same = dict(P, **{"retal.TC.depth.metals": P["retal.TC.depth"], "retal.TC.depth.ree": P["retal.TC.depth"], "retal.TC.depth.cells": P["retal.TC.depth"]})
    a = _run(P, shared, grid, tc)
    assert np.array_equal(_run(same, cfg, grid, tc), a)  # split, group rows at the shared row: the rule before
    other = dict(
        P,
        **{
            "retal.TC.depth.metals": 1 - P["retal.TC.depth.metals"],
            "retal.TC.depth.ree": 1 - P["retal.TC.depth.ree"],
            "retal.TC.depth.cells": 1 - P["retal.TC.depth.cells"],
        },
    )
    assert np.array_equal(_run(other, shared, grid, tc), a)  # shared reads no group row
    assert not np.array_equal(_run(P, cfg, grid, tc), a)  # split with distinct rows moves the West


@pytest.mark.parametrize("spec", ["default", "tc_depth_shared"])
def test_batch_equals_per_draw(spec):
    """bwest against west under both settings, on the truce-collapse texts, with distinct group rows (bit for bit)."""
    cfg, _, grid = _setup()
    c = variant_cfg(cfg, spec)
    P = _draws(8, seed=9)
    n = batch.size(P)
    bb = bwest.simulate(P, c, grid)
    bases = [west.simulate(batch.draw(P, i), c, grid) for i in range(n)]
    bad = []
    for r in ("TC", "TCf", "TC6"):
        cz = {**_texts(cfg)[r], "sunset": False}
        sb = bwest.simulate(P, c, grid, cz, base=bb)
        ss = [west.simulate(batch.draw(P, i), c, grid, cz, base=bases[i]) for i in range(n)]
        bad += [f"{r}: {x}" for x in batch.compare(sb, ss)]
    assert bad == []


def test_the_depth_slices_hold_the_shared_and_rare_earth_rows_inside_their_ranges():
    cfg, table, _ = _setup()
    dc = cfg["depth_slices"]
    held = depthslices.held(dc)
    assert held == ["retal.TC.depth", "retal.TC.depth.ree"]
    for r in held:
        lo, hi = float(table.loc[r, "value_low"]), float(table.loc[r, "value_high"])
        assert all(lo <= float(d) <= hi for d in list(dc["depths"]) + list(dc["flip_grid"])), r
    names, X = sample(table, 20, 3, *sampling_args(cfg))
    t = apply_overrides(table, {r: 0.75 for r in held})
    names2, X2 = sample(t, 20, 3, *sampling_args(cfg))
    assert "retal.TC.depth.metals" in names2 and not set(held) & set(names2)  # the metals stay drawn
    i, i2 = names.index("retal.TC.depth.metals"), names2.index("retal.TC.depth.metals")
    assert np.array_equal(X[:, i], X2[:, i2])  # on the same draws
