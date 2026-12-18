"""FIX-051 (docs/reorg/FIX_LOG.md; hill-climb block FX1, AR.md M1): the truce collapse's three depth rows (retal.TC.depth and its group
rows retal.TC.depth.metals and .ree) are drawn comonotonic under model.tc_depth_draw comonotonic (default): one depth quantile, the shared
row's (moved with the fold factor as the single depth was), mapped through each row's own range. fold (variant tc_depth_fold, block TS's
rule): each row its own stream, coupled only through the copula group fold.

(a) the switch, its variant and the chain; (b) comonotonic: the three rows' ranks are identical across draws, each keeps its own marginal,
and no other row's draw moves; (c) the shared row's draws are the same under both rules, so tc_depth_shared reproduces the rule before
exactly; (d) a held shared row leaves the group rows at the quantile its draw would have had (model.depthslices); (e) the per-draw and batch
blocks agree on the comonotonic draws; (f) the Sobol designs' twin; (g) robustness refuses a spec whose draws would differ."""

from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.stats import rankdata

from model import batch, bwest, phase2, west
from model.core import STOCK0_ANCHOR, STOCK0_TIED, apply_overrides, load_params, make_grid, ranged, sample, sampling_args, tie, tied_rows, v4_ties
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
# hill-climb MT (model.tc_cells own, the default since block MT): the cells' own row is a fourth group row, tied the same way
SHARED, GROUPS = "retal.TC.depth", ("retal.TC.depth.metals", "retal.TC.depth.ree", "retal.TC.depth.cells")
ROWS = (SHARED, *GROUPS)
# v3 (D-HC-63, D-HC-64): ties on under every setting, so each pair's draws are paired: the seven .derisk twins with their rows, the
# servicing compliance row with the phase-2 imposed denial row (one of each pair is unread under any setting; core.unread_rows)
TWINS = {
    "split.ai_share.g_near": "fleet.logic.ai_use_growth_q",  # D-PILZ-WAFER-02: factor (i) tied to the AI-use growth row
    # D-PILZ-MERGE-MIRROR-01: every year's US large-cluster share row at the 2026 row's quantile (one uncertainty, comonotone)
    **{f"west_core.us_fu_share.T2k.{y}": "west_core.us_fu_share.T2k.2026" for y in (2024, 2025, 2027, 2028, 2029, 2030)},
    "west.nd_magnet.soften_full_q.derisk": "west.nd_magnet.soften_full_q",
    "west.gallium.soften_full_q.derisk": "west.gallium.soften_full_q",
    **{f"west.{j}.stock_months.derisk": f"west.{j}.stock_months" for j in ("nd_magnet", "dy_magnet", "gallium", "germanium", "tungsten")},
    "scenario.service_compliance.imposed": "scenario.service_denial.imposed",
    # retaliation build S4 change 3: the narrow list's named share at the named list's quantile
    "west.named_share.narrow": "west.named_share",
    # D324 (block LU; core.tied_rows): each .leak_units twin at its value row's quantile (one uniform, comonotone)
    "ally.leakage_ca.NL.leak_units": "ally.leakage_ca.NL",
    "ally.leak_floor_cb.NL.leak_units": "ally.leak_floor_cb.NL",
    # D-RS-P2NDAA-01a: each FY27 NDAA 1758A(e) reach row at nonfab.rented.rule_reach's quantile (a = i + (1 - i) b)
    "nonfab.rented.reach.NDAA10321e": "nonfab.rented.rule_reach",
    "nonfab.rented.reach.NDAA10321e.lower": "nonfab.rented.rule_reach",
    # D-RS-FIX237-05: the FY27 NDAA package's smuggled reach at the Chip Security Act row's quantile
    "nonfab.smuggled.reach.ndaa_fy27_pkg": "nonfab.smuggled.reach.csa10301",
    # D-RS-ADD237-07: the final text's (c)(2)(A) reach cells at the SA 6691 cells' quantile (same ranges: equal draws)
    **{f"reach.cb.{c}.NDAA10323": f"reach.cb.{c}.SA6691" for c in ("us_firm", "ally_home", "ally_china_sub", "third_party")},
}


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _cols(table, c, n=400, seed=3):
    names, X = sample(table, n, seed, *sampling_args(c))
    return names, X, {k: X[:, names.index(k)] for k in names}


def test_the_switch_its_variant_and_the_chain(setup):
    cfg, _, _ = setup
    assert cfg["model"]["tc_depth_draw"] == "comonotonic"
    assert cfg["variants"]["tc_depth_fold"] == {"tc_depth_draw": "fold"}
    # v4 West channels (MOD-W; core.v4_ties): the .v4 / .fcc twins with their rows, and the v4 group row
    # retal.TC.depth.parts with the shared depth, whatever model.west_v4 lists
    v4 = v4_ties(cfg)
    assert v4 and all(t.endswith((".v4", ".fcc")) and v4[t] == t.rsplit(".", 1)[0] for t in v4)
    # D-RS-BF-01 item 4: the default (model.stock0_draw comonotone) also ties the starting-stock rows to conv.N_Z0_quarters
    stock0 = dict.fromkeys(STOCK0_TIED, STOCK0_ANCHOR)
    assert tied_rows(cfg) == {**{g: SHARED for g in GROUPS + ("retal.TC.depth.parts",)}, **TWINS, **v4, **stock0}
    assert tied_rows(variant_cfg(cfg, "tc_depth_fold")) == {**TWINS, **v4, **stock0}
    assert tied_rows({"stochastic": {}, "model": {}}) == TWINS  # a config without the key: the rule before (the twins only)
    assert "tc_depth_fold" not in cfg["phase6"]["specs"]  # a fix's old rule, not a robustness spec
    chain = cfg["phase8b"]["chain"][: [s["step"] for s in cfg["phase8b"]["chain"]].index("hbm binding headroom") + 1]  # MT's, D-HC-42's steps: below
    # blocks SO (D224), CS (D226) and HB (D231) added later steps: FIX-051 runs on chain8b_fix051 (their rules before); FX5 split
    # D-HC-23's values into the step after it
    assert chain[-7] == {"step": "FIX-051", "variant": "chain8b_fix051", "changes": ["FIX-051"]}
    assert variant_cfg(cfg, "chain8b_fix051")["model"]["tc_depth_draw"] == "comonotonic"
    for st in chain[-6:]:
        assert variant_cfg(cfg, st["variant"])["model"]["tc_depth_draw"] == "comonotonic", st["step"]
    for st in chain[:-7]:  # every earlier step at the rule before
        assert variant_cfg(cfg, st["variant"])["model"]["tc_depth_draw"] == "fold", st["step"]
    for st in cfg["phase8b"]["chain"][len(chain) :]:  # the steps after block HB's (MT, D-HC-42): comonotonic
        assert variant_cfg(cfg, st["variant"])["model"]["tc_depth_draw"] == "comonotonic", st["step"]


def test_comonotonic_ranks_and_marginals(setup):
    cfg, table, _ = setup
    _, _, x = _cols(table, cfg)
    names_f, _, f = _cols(table, variant_cfg(cfg, "tc_depth_fold"))
    r = ranged(table)
    ranks = [rankdata(x[k], method="ordinal") for k in ROWS]
    assert all(np.array_equal(ranks[0], k) for k in ranks[1:])  # one depth quantile: the same order in every draw
    assert not np.array_equal(rankdata(f[GROUPS[0]]), rankdata(f[SHARED]))  # the rule before drew them apart
    for k in ROWS:
        lo, _, hi = r[k]
        assert lo <= x[k].min() and x[k].max() <= hi  # each in its own range
    assert np.array_equal(x[SHARED], f[SHARED])  # the shared row's draws do not move
    # each group row keeps its own marginal: the comonotonic draws are the fold rule's draws of the same row, reordered, up to sampling
    # (both are its own family at a uniform quantile); check the marginal through its quantiles against a large fold draw
    _, _, big = _cols(table, variant_cfg(cfg, "tc_depth_fold"), n=20000, seed=11)
    _, _, bigc = _cols(table, cfg, n=20000, seed=11)
    for k in GROUPS:
        assert np.allclose(np.quantile(bigc[k], [0.05, 0.5, 0.95]), np.quantile(big[k], [0.05, 0.5, 0.95]), atol=0.01), k
    for k in names_f:  # no other row's draw moves
        if k not in GROUPS:
            assert np.array_equal(x[k], f[k]), k


def test_a_held_shared_row_leaves_the_group_rows_where_they_were(setup):
    cfg, table, _ = setup
    _, _, x = _cols(table, cfg, n=50)
    _, _, h = _cols(apply_overrides(table, {SHARED: 0.75}), cfg, n=50)
    assert SHARED not in h
    for k in GROUPS:
        assert np.array_equal(x[k], h[k]), k
    _, _, hh = _cols(apply_overrides(table, {SHARED: 0.75, GROUPS[1]: 0.75}), cfg, n=50)  # model.depthslices holds shared and ree
    assert np.array_equal(x[GROUPS[0]], hh[GROUPS[0]])


def _texts(cfg):
    _, ret, _ = phase2.specs(cfg)
    return ret


def _run(P, c, grid, text):
    out = []
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        base = west.simulate(p, c, grid)
        out.append(west.simulate(p, c, grid, {**text, "sunset": False}, base=base)["C"])
    return np.array(out)


def test_tc_depth_shared_is_the_rule_before_under_either_draw(setup):
    cfg, table, grid = setup
    tc = _texts(cfg)["TC"]
    shared = variant_cfg(cfg, "tc_depth_shared")
    old = dict(shared, model=dict(shared["model"], tc_depth_draw="fold"))
    P = [batch.values_batch(table, *sample(table, 4, 21, *sampling_args(c))) for c in (shared, old)]
    assert np.array_equal(_run(P[0], shared, grid, tc), _run(P[1], old, grid, tc))


@pytest.mark.parametrize("spec", ["default", "tc_depth_fold"])
def test_batch_equals_per_draw(setup, spec):
    """bwest against west on each rule's own draws, on the truce-collapse texts (bit for bit)."""
    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    P = batch.values_batch(table, *sample(table, 6, 13, *sampling_args(c)))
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


def test_the_sobol_twin(setup):
    cfg, table, _ = setup
    r = ranged(table)
    q = np.array([0.0, 0.25, 1.0])
    lo, _, hi = r[SHARED]
    col = {SHARED: lo + (hi - lo) * q, GROUPS[0]: np.full(3, -1.0)}
    tie(col, r, tied_rows(cfg))
    for k in GROUPS:
        glo, _, ghi = r[k]
        assert np.allclose(col[k], glo + (ghi - glo) * q), k  # the shared row's quantile in each row's own range
    col = {GROUPS[0]: np.full(3, 0.7)}
    tie(col, r, tied_rows(cfg))  # no anchor column: left alone
    assert list(col) == [GROUPS[0]]


def test_robustness_refuses_a_spec_with_other_draws(setup):
    cfg, table, grid = setup
    c = dict(cfg, phase2=dict(cfg["phase2"], specs=["default", "tc_depth_fold"]), stochastic=dict(cfg["stochastic"], draws=2))
    with pytest.raises(AssertionError, match="tc_depth_draw"):
        phase2.robustness(table, c, grid)
