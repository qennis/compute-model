"""The batch twin of the China block (model/bchina.py) against the per-draw block (model/china.py), draw by draw and bit for bit.

Every configuration the canonical run uses (bchina.canonical: the robustness specs under each bottleneck mode, the slices with and
without the all-chips stock, the phase-6 chain, the sensitivity block), on draws sampled as the run samples them, the baseline and
every allied text; plus constructed draws at the edges (a vendor share at 0, shares summing above 1, an empty vendor split, the fold
and each ally's easing happening and not, the brick possible and not, the licensed state fill and ration, the rented rule drawn and
not, the cut starting early and late). The fast subset runs in `make check`; the full sweep (about 230 configurations x 48 scenarios
x 24 draws of the per-draw code: an hour or more on 3 cores) is marked slow and runs only when asked for:
    MATCH_BATCH_SWEEP=1 python -m pytest -m slow tests/test_batch_china.py -n 3
"""

import functools
import os

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


@functools.cache
def _canonical():
    cfg, _, _ = _setup()
    return {label: (c, scen) for label, c, _, scen in bchina.canonical(cfg)}


def _take(b, i):
    if isinstance(b, dict):
        return {k: _take(v, i) for k, v in b.items()}
    return b[i] if isinstance(b, np.ndarray) else b


def _diff(b, r, path=""):
    """Leaves of the per-draw output r that differ from the batch output b of the same draw (exact; NaN equals NaN). A per-draw key
    the batch output leaves out is skipped; per-part dicts are compared on the draw's own parts (the batch has the union)."""
    if isinstance(r, dict):
        if not isinstance(b, dict):
            return [f"{path}: not a dict"]
        return [x for k in r if k in b for x in _diff(b[k], r[k], f"{path}.{k}")]
    if r is None or callable(r):
        return []
    r, b = np.asarray(r), np.asarray(b)
    if b.shape != r.shape:
        return [f"{path}: shape {b.shape} != {r.shape}"]
    if r.dtype.kind in "biuf":
        a, c = b.astype(float), r.astype(float)
        same = (a == c) | (np.isnan(a) & np.isnan(c))
        return [] if same.all() else [f"{path}: {int((~same).sum())} of {same.size} differ, largest {np.nanmax(np.abs(a - c)[~same]):.3e}"]
    return [] if np.all(b.astype(str) == r.astype(str)) else [f"{path}: differ"]


def _check(cfg, grid, P, scenarios, full=True):
    """Every scenario (None: the baseline) of the batch run against the per-draw runs: a list of failures."""
    N = batch.size(P)
    allied = phase2.specs(cfg)[0] if "allied" in cfg.get("phase2", {}) else {}
    bb = bchina.simulate(P, cfg, grid, full=full)
    base = [china.simulate(batch.draw(P, i), cfg, grid) for i in range(N)]
    bad = [f"base draw {i}: {d}" for i in range(N) for d in _diff(_take(bb, i), base[i])[:3]]
    for a in scenarios:
        if a is None:
            continue
        c_A = allied[a] if isinstance(a, str) else a
        sb = bchina.simulate(P, cfg, grid, c_A, base=bb, full=full)
        bad += [f"{a} draw {i}: {d}" for i in range(N) for d in _diff(_take(sb, i), china.simulate(batch.draw(P, i), cfg, grid, c_A, base=base[i]))[:3]]
    return bad


def _sampled(c, N, seed):
    _, table, _ = _setup()
    names, X = sample(table, N, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


FAST = [
    "robustness default min",
    "robustness default ces",
    "robustness default yield",
    "robustness spec_v1 min",
    "robustness phase3 min",
    "robustness retire_lifetime min",
    "robustness mechanisms_all yield",
    "robustness tool_vendors_hbm ces",
    "robustness draws_uniform min",
    "slice p high litho",
    "robustness fu_1k min",  # stock_def fu (the non-default since D-PILZ-MERGE-ALLCOMPUTE-01; the stock_all slice is the default now and dedupes away)
    "chain chain_r2",
    "robustness cert_CBpartial min",
    "cert NL C-A, JP C-B-partial, rest C-B-slow",
    "kr_sg_imposed jp_copy legacy",
    "bis bis_r_component",
    "robustness service_reach_broad min",
    "fix fix046_old",
    "robustness import_qual_all min",
    "robustness cert_CA min",
    "robustness cert_CA_mirror min",
    "robustness growth_per_tool min",
    "robustness import_rate_relative min",
    "robustness leak_runoff_exponential min",
    "robustness consumable_cover_scaled min",
    "robustness hbm_headroom_common min",
    "robustness idle_tools min",
    "robustness idle_tools_gross min",
    "robustness idle_tools_net_ai min",
]


@pytest.mark.parametrize("label", FAST)
def test_batch_china_fast(label):
    """A dozen configurations, every allied text, on draws sampled as the run samples them: equal bit for bit."""
    cfg, _, grid = _setup()
    c, scen = _canonical()[label]
    assert bchina.supports(c)
    bad = _check(c, grid, _sampled(c, 4, 17), scen)
    assert not bad, "\n".join(bad[:20])


@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("MATCH_BATCH_SWEEP"), reason="the full sweep runs only with MATCH_BATCH_SWEEP=1 (an hour or more)")
@pytest.mark.parametrize("label", list(_canonical()))
def test_batch_china_sweep(label):
    """Every configuration the canonical run uses, every allied text, 24 draws."""
    cfg, _, grid = _setup()
    c, scen = _canonical()[label]
    bad = _check(c, grid, _sampled(c, 24, 101), scen)
    assert not bad, "\n".join(bad[:20])


def _edge_draws(c):
    """Draws at the edges, built on sampled ones (values set column by column)."""
    cfg, table, _ = _setup()
    names, X = sample(table, 11, 23, *sampling_args(c))
    col = {k: j for j, k in enumerate(names)}
    X = X.copy()

    def put(i, **kv):
        for k, v in kv.items():
            X[i, col[k.replace("__", ".")]] = v

    happen = dict(
        fold__u=0.0,
        fold__q_fast_u=0.0,
        brick__u=0.0,
        brick__possible=0.6,
        nonfab__licensed__u=0.0,
        nonfab__rented__rule_u=0.0,
        **{f"allyfold__{L}__{k}_u": 0.0 for L in ("NL", "JP") for k in ("follow", "solo")},
        allyfold__reimpose_u=0.0,
    )
    never = {k: 0.999 for k in happen if k.endswith("_u") or k.endswith("__u")}
    put(0, **happen)
    put(1, **never)
    put(2, hbm__bond__share_us=0.0, hbm__thin__share_us=0.0, hbm__tsv__share_jp=0.0, etch__us_vendor_share=1.0, **happen)  # levers at 0
    put(3, hbm__bond__share_us=0.3, hbm__bond__share_jp=0.3, hbm__bond__share_kr=0.85, hbm__bond__share_sgnl=0.5, **never)  # sum above 1
    put(4, hbm__depo__share_us=0.0, hbm__depo__share_jp=0.0, hbm__metro__share_us=0.0, hbm__metro__share_jp=0.0)  # empty split
    put(5, scenario__cut_start_q=5.49, **happen)
    put(6, scenario__cut_start_q=-0.49, **happen)
    put(7, hbm__bond__share_us=0.0, hbm__bond__share_jp=0.0, hbm__bond__share_kr=0.0, hbm__bond__share_sgnl=0.0)  # no bonder lever
    put(8, realloc__rest_floor=0.9, realloc__intensity=0.0, **happen)
    put(9, cert__rule_q__fast=1.7, t__allied_rule=6.3, t__apa_overlay=0.333, cert__modify_q=1.0, cert__modify_relief=1.0, **happen)  # phase 8b: the
    put(10, cert__rule_q__fast=0.0, cert__rule_q__slow=6.3, t__allied_rule=0.0, cert__modify_relief=0.0)  # rule's edges
    return batch.values_batch(table, names, X)


EDGE_SPECS = ["default", "tool_vendors_hbm", "spec_v1", "retire_lifetime", "mechanisms_all", "kr_sg_mirror_only", "cert_CBpartial", "cert_legacy", "cert_CA"]


@pytest.mark.parametrize("spec", EDGE_SPECS)
def test_batch_china_edges(spec):
    """Constructed draws at the edges, every allied text, a brick scenario and the drawn reallocation intensity."""
    cfg, _, grid = _setup()
    c = variant_cfg(dict(cfg, phase2=cfg["phase6"]), spec)
    allied = phase2.specs(c)[0]
    extra = [{**allied["M"], "brick": True}, {**allied["M-full"], "realloc": "drawn"}, {**allied["M-fold"], "off:tool:etch": True, "off:part:esc": True}]
    bad = _check(c, grid, _edge_draws(c), list(allied) + extra)
    assert not bad, "\n".join(bad[:20])


def test_zero_share_part_changes_nothing():
    """A part the per-draw code leaves out of a draw (its vendor's share is 0) sits in the batch run with a share of exactly 0 when
    other draws have it: every output of that draw is what the batch run gives when no draw has the part."""
    cfg, table, grid = _setup()
    c6 = dict(cfg, phase2=cfg["phase6"])
    P = _edge_draws(c6)
    one = {k: (v[2:3] if isinstance(v, np.ndarray) else v) for k, v in P.items()}
    one["_N"] = 1
    allied = phase2.specs(c6)[0]
    for a in (None, "M", "M-full-fold"):
        b_all = bchina.simulate(P, c6, grid, full=True)
        b_one = bchina.simulate(one, c6, grid, full=True)
        if a:
            b_all = bchina.simulate(P, c6, grid, allied[a], base=b_all, full=True)
            b_one = bchina.simulate(one, c6, grid, allied[a], base=b_one, full=True)
        assert "bond_head_us" in b_all["Q"] and "bond_head_us" not in b_one["Q"]
        assert not _diff(_take(b_all, 2), _take(b_one, 0))


def test_canonical_supported():
    cfg, _, _ = _setup()
    runs = bchina.canonical(cfg)
    assert len(runs) > 100
    assert all(bchina.supports(c, None) for _, c, _, _ in runs)


def test_unsupported():
    cfg, _, grid = _setup()
    assert not bchina.supports(variant_cfg(cfg, "eta_vintage"))
    assert not bchina.supports(variant_cfg(cfg, "old_power_cost"))
    with pytest.raises(ValueError):
        bchina.simulate(_sampled(cfg, 2, 1), variant_cfg(cfg, "eta_vintage"), grid)


def test_shared_results_follow_p_and_config():
    """The results bchina keeps for the calls on one P (the scenario-independent parts) are keyed on P and the config: alternating
    two parameter sets and two configs gives what each gives alone."""
    cfg, _, grid = _setup()
    c6 = dict(cfg, phase2=cfg["phase6"])
    c_b = variant_cfg(c6, "hbm_lever")
    allied = phase2.specs(c6)[0]
    P1, P2 = _sampled(c6, 3, 5), _sampled(c6, 3, 6)
    runs = []
    for P, c in ((P1, c6), (P2, c6), (P1, c_b), (P2, c_b), (P1, c6)):
        b = bchina.simulate(P, c, grid, full=True)
        runs.append((P, c, b, bchina.simulate(P, c, grid, allied["M-full-fold"], base=b, full=True)))
    for P, c, b, s in runs:
        for i in range(3):
            base = china.simulate(batch.draw(P, i), c, grid)
            assert not _diff(_take(b, i), base)
            assert not _diff(_take(s, i), china.simulate(batch.draw(P, i), c, grid, allied["M-full-fold"], base=base))


def test_batch_china_morris_points():
    """Points of the Morris design (p6sens: every parameter on a grid of levels, many at a bound of their range), every allied text."""
    from SALib.sample import morris as morris_sample

    from model.core import ranged

    cfg, table, grid = _setup()
    c6 = dict(cfg, phase2=cfg["phase6"])
    bounds = ranged(table)
    problem = dict(num_vars=len(bounds), names=list(bounds), bounds=[[lo, hi] for lo, _, hi in bounds.values()])
    X = morris_sample.sample(problem, N=1, num_levels=cfg["morris"]["levels"], seed=cfg["morris"]["seed"])
    P = batch.values_batch(table, problem["names"], X[:: len(X) // 5][:5])
    bad = _check(c6, grid, P, list(phase2.specs(c6)[0]))
    assert not bad, "\n".join(bad[:20])


# --- the compiled kernels (model/bchina_jit.py) -----------------------------------------------------------------------------------

from model import bchina_jit  # noqa: E402

needs_numba = pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")


def test_power_budget_binding():
    """Draws whose power budget binds (a negative power margin): the cohort efficiency classes are filled best first (china._best_first,
    np.interp, which bchina_jit.interp1 replicates), on the baseline and the scenarios."""
    cfg, _, grid = _setup()
    # hill-climb MT2 (D251): under ally_leak_scope part the allied spares leak, and none of these six draws binds on power in M-full;
    # the rule before (ally_leak_all) keeps a binding draw, which is what the test needs to exercise
    cfg = dict(cfg, model={**cfg["model"], "ally_leak_scope": "all"})
    # FIX-086 (D301): under near_need logic the full policy's far channel fills more of the logic AI subfleet's gap and no draw here
    # binds on power in M-full; its rule before (near_need_pool) keeps the binding draw the test exercises
    cfg = dict(cfg, model={**cfg["model"], "near_need": "pool"})
    c6 = dict(cfg, phase2=cfg["phase6"])
    P = _sampled(c6, 6, 29)
    P["conv.P_Z_margin"] = np.linspace(-0.4, 0.05, 6)
    allied = phase2.specs(c6)[0]
    b = bchina.simulate(P, c6, grid)
    s = bchina.simulate(P, c6, grid, allied["M-full"], base=b)
    assert b["power_bound"].any() and (s["power_bound"] & (s["C"] < s["P_Z"] * np.reshape(P["conv.eta_Z0"], (-1, 1)))).any()
    bad = _check(c6, grid, P, ["M", "M-full", "M-full-fold"])
    assert not bad, "\n".join(bad[:20])


@needs_numba
@pytest.mark.parametrize(
    "label",
    [
        "robustness default min",
        "robustness default ces",
        "robustness default yield",
        "robustness retire_lifetime min",
        "robustness mechanisms_all yield",
        "robustness phase3 min",
        "robustness spec_v1 ces",
        "robustness retire_constant min",
        "robustness memory_hbm_only min",
        "robustness nonfab_merged min",
        "robustness fu_1k min",  # stock_def fu (the non-default since D-PILZ-MERGE-ALLCOMPUTE-01; the stock_all slice is the default now and dedupes away)
        "integer_tools",
        "robustness idle_tools min",
        "robustness idle_tools_gross min",
        "robustness idle_tools_net_ai min",
    ],
)
def test_kernels_equal_numpy_path(label):
    """The kernel path against bchina's numpy path (bchina_jit.ON off), every output (full=True), the baseline and every allied text,
    on 40 draws: identical. integer_tools: the default block with every group's tools counted whole (the kernels' floor)."""
    cfg, _, grid = _setup()
    if label == "integer_tools":
        c, scen = _canonical()["robustness default min"]
        c = dict(c, model=dict(c["model"], integer_tools=True))
    else:
        c, scen = _canonical()[label]
    P = _sampled(c, 40, 31)
    allied = phase2.specs(c)[0] if "allied" in c.get("phase2", {}) else {}
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in scen if a is not None]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


@needs_numba
def test_kernels_no_fma():
    """numba without fastmath does not contract a * b + c into a fused multiply-add: on values where the FMA rounds differently, a
    compiled a * b + c (with the kernels' options) equals numpy's, and bchina_jit._fma (np.interp's rounding) does not."""
    from numba import njit

    @njit(error_model="numpy")
    def mad(a, b, c, out):
        for i in range(a.shape[0]):
            out[i] = a[i] * b[i] + c[i]

    @njit(error_model="numpy")
    def fused(a, b, c, out):
        for i in range(a.shape[0]):
            out[i] = bchina_jit._fma(a[i], b[i], c[i])

    rng = np.random.default_rng(0)
    a, b, c = rng.random(100_000), rng.random(100_000), -rng.random(100_000)
    m, f = np.empty_like(a), np.empty_like(a)
    mad(a, b, c, m)
    fused(a, b, c, f)
    differ = f != a * b + c
    assert differ.sum() > 1000  # values where an FMA changes the last bit
    assert np.array_equal(m, a * b + c)  # and the kernels' arithmetic does not use one


@needs_numba
def test_pairwise_and_interp_match_numpy():
    """bchina_jit._pairwise is np.sum (numpy's pairwise summation) for every length up to 8,192, and interp1 is np.interp, on sorted
    abscissae with repeats, at the knots, outside the range and on NaN."""
    rng = np.random.default_rng(1)
    for n in list(range(0, 300)) + [511, 1000, 4097, 8192]:
        x = rng.standard_normal(n + 2) * 10.0 ** rng.uniform(-6, 6, n + 2)
        assert bchina_jit._pairwise(x, 2, n) == np.sum(x[2:])
    for _ in range(3000):
        n = int(rng.integers(1, 80))
        xp = np.concatenate(([0.0], np.cumsum(rng.exponential(1.0, n - 1) * (rng.random(n - 1) > 0.3))))
        fp = np.concatenate(([0.0], np.cumsum(rng.exponential(1.0, n - 1))))
        for x in (xp[int(rng.integers(0, n))], rng.uniform(-0.1, 1.1) * xp[-1], np.nan):
            a, b = float(np.interp(x, xp, fp)), bchina_jit.interp1(x, xp, fp)
            assert a == b or (np.isnan(a) and np.isnan(b))


@needs_numba
def test_spow_matches_numpy():
    """bchina_jit._spow(x, y) is x ** y as numpy computes an array to the power of a Python float (its fast paths for 2, 0.5, -1, 0
    and 1 round differently from pow), and the kernels' x ** y with an array exponent is np.power."""
    from numba import njit

    @njit(error_model="numpy")
    def spow(x, y, out):
        for i in range(x.shape[0]):
            out[i] = bchina_jit._spow(x[i], y)

    @njit(error_model="numpy")
    def power(x, y, out):
        for i in range(x.shape[0]):
            out[i] = x[i] ** y[i]

    rng = np.random.default_rng(2)
    x = np.concatenate((1 + rng.uniform(-0.3, 0.6, 100_000), [0.0, np.inf, np.nan, -1.0]))
    out = np.empty_like(x)
    for y in (0.0, 0.5, 1.0, 2.0, -1.0, 3.0, 1.7, 35.0):
        spow(x, y, out)
        assert np.array_equal(out, x**y, equal_nan=True), y
    y = rng.uniform(0, 40, x.size)
    power(x, y, out)
    assert np.array_equal(out, np.power(x, y), equal_nan=True)


@needs_numba
def test_kernel_blocks_change_nothing():
    """The step-loop kernel's block of draws (bchina._BLOCK) changes nothing: one draw at a time, an odd block and every draw at once
    give the same outputs."""
    cfg, _, grid = _setup()
    c, scen = _canonical()["robustness default min"]
    P = _sampled(c, 21, 5)
    allied = phase2.specs(c)[0]
    out = {}
    keep = bchina._BLOCK
    try:
        for B in (1, 8, 1000):
            bchina._BLOCK = B
            b = bchina.simulate(P, c, grid, full=True)
            out[B] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in scen[1:4]]
    finally:
        bchina._BLOCK = keep
    for B in (1, 1000):
        for x, y in zip(out[B], out[8]):
            assert not _diff(x, y)


def _covering():
    """Configurations of the canonical run that between them take every value of every model key the China block's configs set."""
    from model.china import active

    cfg, _, _ = _setup()
    seen, out = set(), []
    for label, c, _, _ in bchina.canonical(cfg):
        new = {(k, repr(v)) for k, v in active(c)["model"].items() if not k.startswith("west")} - seen
        if new:
            out.append(label)
            seen |= new
    return out


@needs_numba
@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("MATCH_BATCH_SWEEP"), reason="runs with the full sweep (MATCH_BATCH_SWEEP=1)")
@pytest.mark.parametrize("label", _covering())
def test_kernels_equal_numpy_path_covering(label):
    """The kernel path against the numpy path on configurations that take every value of every model key (about 60), every allied
    text, full outputs and the run's, 12 draws: identical."""
    cfg, _, grid = _setup()
    c, scen = _canonical()[label]
    P = _sampled(c, 12, 31)
    allied = phase2.specs(c)[0]
    try:
        for full in (True, False):
            out = {}
            for on in (True, False):
                bchina_jit.ON = on
                b = bchina.simulate(P, c, grid, full=full)
                out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=full) for a in scen if a is not None]
            bchina_jit.ON = True
            for x, y in zip(out[True], out[False]):
                assert not _diff(x, y)
    finally:
        bchina_jit.ON = True


# --- item 6, J-01 (D-RS-BF-01a): bchina's teardown by draw ----------------------------------------------------------------------------


def test_teardown_denial_by_draw_in_a_mixed_batch():
    """Under model.teardown denial with a brick text, a batch holding bricked and unbricked draws equals china.simulate draw by draw:
    an unbricked draw keeps its denial teardown whatever its batch-mates are (J-01)."""
    cfg, _, grid = _setup()
    c = variant_cfg(dict(cfg, phase2=cfg["phase6"]), "teardown_denial")
    assert c["model"]["teardown"] == "denial"
    P = _edge_draws(c)
    bricked = np.asarray(P["brick.u"]) < np.asarray(P["brick.possible"])
    assert bricked.any() and not bricked.all()  # a mixed batch
    allied = phase2.specs(c)[0]
    bad = _check(c, grid, P, [{**allied["M"], "brick": True}, {**allied["M-fold"], "brick": True}])
    assert not bad, "\n".join(bad[:20])
