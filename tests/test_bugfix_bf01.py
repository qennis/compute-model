"""D-RS-BF-01 (post-freeze bug fix): the brick clock at the earliest lever start (item 1, F2), the repair
cut's covered share (item 2, F3), the starting-stock tie (item 4) and the West core's CN sales off the US sales scale (item 5b)."""

import numpy as np
import pytest
import yaml

from model import core, west_core
from model.china import brick_clock, repair_rest
from model.scenarios import variant_cfg


def _cfg():
    return yaml.safe_load(open("configs/toy.yaml"))


# --- item 1, F2 ---------------------------------------------------------------------------------------------------------------------


def _old_clock(comps, exposed, delay_q, dt_q):
    """The rule before: lever 0's clock alone."""
    on = comps[0][0] > 0
    return 1 - exposed * (on & ((np.cumsum(on, axis=-1) - 1) * dt_q >= delay_q))


def test_brick_clock_is_the_earliest_lever_start():
    T = 10
    late, early = np.zeros(T), np.zeros(T)
    late[5:], early[2:] = 0.7, 0.3  # lever 0 starts at step 5, lever 1 at step 2
    comps = [(late, "NL"), (early, "JP")]
    got = brick_clock(comps, 0.4, 2.0, 1.0)
    want = np.where(np.arange(T) >= 4, 0.6, 1.0)  # two quarters after step 2
    np.testing.assert_array_equal(got, want)
    assert not np.array_equal(got, _old_clock(comps, 0.4, 2.0, 1.0))  # the rule before waited for lever 0 (step 7)
    never = [(np.zeros(T), "NL"), (early, "JP")]  # lever 0 never cut: the rule before never bricked
    np.testing.assert_array_equal(brick_clock(never, 0.4, 2.0, 1.0), want)
    assert np.all(_old_clock(never, 0.4, 2.0, 1.0) == 1.0)


def test_brick_clock_one_lever_is_the_rule_before():
    rng = np.random.default_rng(3)
    for shape in ((12,), (5, 12)):
        c = (rng.random(shape) > 0.4) * rng.random(shape)
        for delay in (0.0, 1.0, 3.5):
            np.testing.assert_array_equal(brick_clock([(c, "NL")], 0.5, delay, 1.0), _old_clock([(c, "NL")], 0.5, delay, 1.0))


def test_brick_clock_by_draw():
    T = 8
    a = np.zeros((2, T))
    b = np.zeros((2, T))
    a[0, 1:], b[0, 4:] = 1, 1  # draw 0: lever 0 first (step 1)
    a[1, 6:], b[1, 3:] = 1, 1  # draw 1: lever 1 first (step 3)
    got = brick_clock([(a, "NL"), (b, "JP")], 1.0, 1.0, 1.0)
    np.testing.assert_array_equal(got[0], np.where(np.arange(T) >= 2, 0.0, 1.0))
    np.testing.assert_array_equal(got[1], np.where(np.arange(T) >= 4, 0.0, 1.0))


def test_the_only_brick_group_has_one_service_lever():
    """Why the fix moves no run in the repository: the groups a brick scenario locks have one service lever (no service_levers, no
    vendors), so comps has one entry."""
    for name, gc in _cfg()["china"]["groups"].items():
        if gc.get("brick"):
            assert not any(k in gc for k in ("service_levers", "vendors", "vendors_hbm", "vendors_b21")), name


# --- item 2, F3 ---------------------------------------------------------------------------------------------------------------------


def _gs(covered, pre):
    return {"covered": covered, "chain": "logic", "new": lambda chain, lever, kind: 1.0 - pre}


def test_repair_rest_on_the_fleet_covered_share():
    # covered 0.6, a third of the fleet already without the lever's service: 1 - 0.3 / 0.6
    assert repair_rest(_gs(0.6, 0.3), "NL") == pytest.approx(0.5)
    assert repair_rest(_gs(0.2, 0.3), "NL") == 0.0
    assert repair_rest(_gs(0.0, 0.3), "NL") == 1.0
    cov = np.array([[0.6], [0.0], [0.2]])
    np.testing.assert_allclose(repair_rest(_gs(cov, 0.3), "NL"), [[0.5], [1.0], [0.0]])


def test_repair_rest_equals_the_old_rest_at_fleet_scope():
    """Under service_scope fleet (covered 1 everywhere) the new rule is the old `rest` lambda."""
    for pre in (0.0, 0.25, 1.0):
        old = max(0.0, 1.0 - pre / 1.0)
        assert repair_rest(_gs(1.0, pre), "NL") == old


# --- item 4, the starting-stock tie ------------------------------------------------------------------------------------------------

PAIRS = [
    ("conv.fu.N_Z0_quarters.T1k", "conv.N_Z0_quarters"),
    ("conv.fu.N_Z0_quarters.T2k", "conv.N_Z0_quarters"),
    ("conv.fu.N_Z0_quarters.T10k", "conv.N_Z0_quarters"),
    ("conv.fu.N_Z0_quarters.T2k.in_china", "conv.N_Z0_quarters.in_china"),
]


def _table(cfg):
    return core.apply_overrides(core.load_params(cfg["params_dir"]), cfg.get("overrides"))


def test_stock0_tie_settings():
    cfg = _cfg()
    assert cfg["model"]["stock0_draw"] == "comonotone"
    assert cfg["variants"]["stock0_apart"] == {"stock0_draw": "apart"}
    tied = core.tied_rows(cfg)
    assert {k: tied[k] for k in core.STOCK0_TIED} == dict.fromkeys(core.STOCK0_TIED, core.STOCK0_ANCHOR)
    apart = core.tied_rows(variant_cfg(cfg, "stock0_apart"))
    assert not set(core.STOCK0_TIED) & set(apart)


def test_each_subset_quantile_function_lies_below_its_whole():
    """The rule's premise: at every quantile the subset's value is below its whole's, each through its own family."""
    cfg = _cfg()
    t = _table(cfg)
    r = core.ranged(t)
    u = np.linspace(1e-9, 1 - 1e-9, 200_001)
    q = lambda k: core._from_quantile(u, *r[k], core.FAMILY_CODE[core.family(t, cfg, k, r)])  # noqa: E731
    for sub, whole in PAIRS:
        assert np.all(q(sub) < q(whole)), (sub, whole)


def test_fu_never_exceeds_all_on_a_draw():
    cfg = _cfg()
    t = _table(cfg)
    names, X = core.sample(t, 2000, 1, *core.sampling_args(cfg))
    col = {k: X[:, j] for j, k in enumerate(names)}
    for sub, whole in PAIRS:
        assert np.all(col[sub] < col[whole]), (sub, whole)
    # the rule before: FU above all in a material share of draws (AN-07: about 14% at T2k)
    names0, X0 = core.sample(t, 2000, 1, *core.sampling_args(variant_cfg(cfg, "stock0_apart")))
    c0 = {k: X0[:, j] for j, k in enumerate(names0)}
    assert 0.05 < np.mean(c0["conv.fu.N_Z0_quarters.T2k"] > c0["conv.N_Z0_quarters"]) < 0.3
    # the anchor's own draws and every untied row are unchanged; the tied rows keep their range
    for k in names:
        if k not in core.STOCK0_TIED:
            np.testing.assert_array_equal(col[k], c0[k])
    lo, _, hi = core.ranged(t)["conv.fu.N_Z0_quarters.T2k"]
    assert lo <= col["conv.fu.N_Z0_quarters.T2k"].min() and col["conv.fu.N_Z0_quarters.T2k"].max() <= hi


# --- item 5b, CN sales off the US sales scale ---------------------------------------------------------------------------------------


def test_cn_sales_not_on_the_us_sales_scale():
    cfg = _cfg()
    assert cfg["model"]["west_core_cn_scale"] == "own"
    t = _table(cfg)
    from model import batch

    names, X = core.sample(t, 2, 1, *core.sampling_args(cfg))
    X[1] = X[0]  # two equal draws but for the scale
    P = batch.values_batch(t, names, X)
    P["west_core.sales_scale"] = np.array([1.0, 1.3])
    grid = core.make_grid(cfg["horizon"])
    S0, _, CN, _, _ = west_core.shipments(P, cfg, grid, {}, 2)
    np.testing.assert_allclose(S0[1], 1.3 * S0[0])
    np.testing.assert_allclose(CN[1], CN[0])
    old = variant_cfg(cfg, "west_core_cn_scale_sales")
    S0o, _, CNo, _, _ = west_core.shipments(P, old, grid, {}, 2)
    np.testing.assert_array_equal(S0o, S0)
    np.testing.assert_allclose(CNo[1], 1.3 * CNo[0])
    np.testing.assert_allclose(CNo[0], CN[0])


# --- item 5c, D-RS-BF-01c: the West core's timing convention -------------------------------------------------------------------------


def test_west_core_reads_build_out_state_at_t_plus_one():
    """D-RS-C2-06 item 1, D-RS-BF-01c: the core's index t is the end of quarter t, the build-out's t + 1 (its P_W[t] and N_W[t] are the
    start of step t). So the core's power at t is P_W[t + 1] and its stock's hardware scale at t is ratio_hw[t + 1]."""
    from model import batch

    cfg = _cfg()
    t = _table(cfg)
    grid = core.make_grid(cfg["horizon"])
    names, X = core.sample(t, 2, 1, *core.sampling_args(cfg))
    P = batch.values_batch(t, names, X)
    T = grid.n
    pw = np.broadcast_to(np.asarray(P["west.P_W0"], dtype=float), (2,))[:, None] * (1.0 + 0.01 * np.arange(T))[None, :]
    k = 6
    rh = np.ones((2, T))
    rh[:, k:] = 0.8  # the build-out's hardware falls at its step k
    base = west_core.levels(P, cfg, grid, None, None, pw)
    shock = west_core.levels(P, cfg, grid, None, rh, pw)
    for reg in west_core.REGIONS:
        np.testing.assert_allclose(base[reg]["pw_end"][:, : T - 1], pw[:, 1:])  # P_W read at t + 1
        ratio = shock[reg]["installed"] / base[reg]["installed"]
        np.testing.assert_allclose(ratio[:, : k - 1], 1.0)  # end of quarter k - 2 and before
        np.testing.assert_allclose(ratio[:, k - 1 :], 0.8)  # end of quarter k - 1 = step k
