"""Hill-climb block HB (deviations D231, D232; docs/hillclimb/readings/HH.md option (a)): model.hbm_headroom. binding (default): the
HBM chain's capacity at its tightest back-end step at t=0, hbm.backend_headroom (B), is a row of its own; each HBM step's capacity is
B x its multiplier / the smallest multiplier (model.core.headroom_scale). common (variant hbm_headroom_common, the rule before): each
step at hbm.headroom x its multiplier, and the new row is not read.

(a) the switch, its variant, the robustness set, the row and the chain; (b) headroom_scale on one draw and on a batch; (c) common is
today's rule exactly, binding with B set to the old product reproduces it, and B moves only the HBM groups; (d) the per-draw (china)
and batch (bchina) blocks agree draw for draw under both settings; (e) the unread rows."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, headroom_scale, load_params, make_grid, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
ROW, OLD = "hbm.backend_headroom", "hbm.headroom"
STEPS = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")
COLS = ["value_low", "value_central", "value_high"]


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _B(p):
    return p[OLD] * np.minimum.reduce([p[f"{s}.headroom"] for s in STEPS])


def test_the_switch_its_variant_the_row_and_the_chain():
    cfg, table, _ = _setup()
    assert cfg["model"]["hbm_headroom"] == "binding"
    assert cfg["variants"]["hbm_headroom_common"] == {"hbm_headroom": "common"}
    assert "hbm_headroom_common" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "hbm_headroom_common" in plan["robustness_rule"]["specs"]
    assert tuple(float(x) for x in table.loc[ROW, COLS]) == (0.12, 0.44, 1.6)
    assert tuple(float(x) for x in table.loc[OLD, COLS]) == (0.15, 0.6, 1.6)  # unchanged, read under common
    hbm = [n for n, gc in cfg["china"]["groups"].items() if gc.get("headroom_scale") == OLD]
    assert tuple(hbm) == STEPS
    chain = cfg["phase8b"]["chain"]
    # hill-climb MT and D-HC-42 added later steps: HB's step runs on chain8b_hb (MT's rules before), the steps after it keep HB's rule
    hb = [s["step"] for s in chain].index("hbm binding headroom")
    assert chain[hb] == {"step": "hbm binding headroom", "variant": "chain8b_hb", "changes": ["hbm binding headroom"]}
    assert all(variant_cfg(cfg, st["variant"])["model"]["hbm_headroom"] == "binding" for st in chain[hb:]) and chain[-1]["variant"] == "default"
    assert cfg["variants"]["chain8b_cs"] == {"hbm_headroom": "common", **cfg["variants"]["chain8b_hb"]}
    assert "hbm_headroom" not in cfg["variants"]["chain8b_hb"]
    later = {st["variant"] for st in chain[hb:]}
    for k in (k for k in cfg["variants"] if k.startswith(("chain7_", "chain8_", "chain8b_")) and k not in later):  # every earlier step: the rule before
        assert variant_cfg(cfg, k)["model"]["hbm_headroom"] == "common", k
    changes = yaml.safe_load(open(ROOT / "configs/phase8b_changes.yaml"))["changes"]
    assert changes["hbm binding headroom"] == [ROW] and ROW not in cfg["phase8b"]["old_rows"]


def test_headroom_scale_on_a_draw_and_a_batch():
    cfg, table, _ = _setup()
    old = variant_cfg(cfg, "hbm_headroom_common")
    groups = cfg["china"]["groups"]
    p = values(
        table,
        {ROW: 0.5, OLD: 0.9, "hbm_tsv.headroom": 1.2, "hbm_depo.headroom": 0.8, "hbm_bond.headroom": 1.0, "hbm_thin.headroom": 1.5, "hbm_metro.headroom": 1.1},
    )
    for s in STEPS:
        assert headroom_scale(p, old, groups[s]) == 0.9
        assert headroom_scale(p, {"model": {}, "china": cfg["china"]}, groups[s]) == 0.9  # a config without the key: common
        assert headroom_scale(p, cfg, groups[s]) == pytest.approx(0.5 / 0.8)
    assert headroom_scale(p, cfg, groups["hbm_depo"]) * p["hbm_depo.headroom"] == pytest.approx(0.5)  # the tightest step sits at B
    for g in ("litho", "etch", "track"):  # no scale row: 1 under both
        assert headroom_scale(p, cfg, groups[g]) == 1.0 and headroom_scale(p, old, groups[g]) == 1.0
    P = {ROW: np.array([0.3, 1.2]), OLD: np.array([0.6, 0.6])} | {f"{s}.headroom": np.array([1.0, 1.0]) for s in STEPS}
    P["hbm_thin.headroom"] = np.array([0.6, 1.8])
    assert np.allclose(headroom_scale(P, cfg, groups["hbm_tsv"]), [0.5, 1.2])
    assert np.array_equal(headroom_scale(P, old, groups["hbm_tsv"]), P[OLD])


def test_common_is_the_rule_before_and_binding_reads_only_the_hbm_chain():
    """common never reads the row; binding with the row at the old product reproduces common (baseline and a cut, to rounding: B / min
    step is hbm.headroom to the last bit or two); a doubled B doubles every HBM step's scale and leaves the logic groups alone."""
    cfg, table, grid = _setup()
    old = variant_cfg(cfg, "hbm_headroom_common")
    allied = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    names, X = sample(table, 3, 5, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    groups = cfg["china"]["groups"]
    for i in range(3):
        p = batch.draw(P, i)
        a = china.simulate(p, old, grid)
        b = china.simulate(dict(p, **{ROW: p[ROW] * 3 + 1}), old, grid)  # the row is not read under common
        assert np.array_equal(a["C"], b["C"])
        same = dict(p, **{ROW: _B(p)})
        c = china.simulate(same, cfg, grid)
        assert np.allclose(a["C"], c["C"], rtol=1e-12, atol=0)
        m = allied["M-full"]
        assert np.allclose(china.simulate(p, old, grid, m, base=a)["C"], china.simulate(same, cfg, grid, m, base=c)["C"], rtol=1e-12, atol=0)
        two = dict(p, **{ROW: 2 * p[ROW]})
        for n, gc in groups.items():
            ratio = headroom_scale(two, cfg, gc) / headroom_scale(p, cfg, gc)
            assert ratio == pytest.approx(2.0 if n in STEPS else 1.0), n


@pytest.mark.parametrize("spec", ["default", "hbm_headroom_common"])
def test_batch_equals_per_draw(spec):
    """bchina against china under both settings, the baseline and the allied texts M and M-full, on sampled draws with the row spread
    over its range (bit for bit on compute and the working fleets)."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, spec)
    names, X = sample(table, 5, 29, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    P[ROW] = np.array([0.12, 0.3, 0.55, 1.0, 1.6])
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
    assert bad == []


def test_unread_rows_follow_the_setting():
    cfg, _, _ = _setup()
    rows = {ROW, OLD, "hbm_thin.headroom"}
    u = unread_rows(cfg, rows)
    assert set(u) == {OLD} and "binding reads " + ROW in u[OLD]
    for c in (variant_cfg(cfg, "hbm_headroom_common"), {"model": {}}):  # a config without the setting is common
        u = unread_rows(c, rows)
        assert set(u) == {ROW} and "common reads " + OLD in u[ROW]
    assert unread_rows(cfg, {OLD, "hbm_thin.headroom"}) == {}  # binding without the row reads hbm.headroom (headroom_scale)
