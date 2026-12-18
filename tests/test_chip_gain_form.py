"""Lane wafer (pilz-5): model.chip_gain_form. lumped (default) is compute per chip made as before (conv.chip_growth_q, split by
conv.chip_growth_tool_share), bit for bit. factors (variant chip_gain_factors) builds a logic path lgain (the AI share of the logic
fleet's wafers x die yield) and a design path dgain (package yield x compute per die area) from the factor rows (china.split_gain),
each 1 at t=0 and each index at most its optional split.<factor>.max_index; lgain takes the place of gain^s on the logic chips and
dgain that of gain^(1 - s). D-PILZ-WAFER-02: split.ai_share.g_near is tied to fleet.logic.ai_use_growth_q, and the copula group
chip_split couples the yield and packaging rows (up) with compute per area (down). The rows are not in the parameter tables yet, so
every test injects them (into the sampled draws, or into the table through apply_overrides)."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, tied_rows, unread_rows
from tests.test_batch_china import _check, _diff

needs_numba = pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")

GROWTH = [r for pair in china.SPLIT_LOGIC_ROWS + china.SPLIT_DESIGN_ROWS for r in pair]


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(cfg, n, seed, caps=True):
    """Sampled draws with the factor rows injected at non-trivial values that differ by draw (TEST values, not evidence). caps: the
    ceilings split.<f>.max_index of three factors (per_area none: an absent row is no cap), low enough to bind in most draws."""
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    rng = np.random.default_rng([seed, 7])
    u = lambda lo, hi: np.ascontiguousarray(rng.uniform(lo, hi, n))  # noqa: E731
    for r in GROWTH:
        P[r] = u(0.0, 0.03) if r.endswith("g_late") else u(0.005, 0.06)
    if caps:
        for r in china.SPLIT_CAP_ROWS[:3]:
            P[r] = u(1.05, 1.8)
    return P


def _configs():
    cfg, _, _ = _setup()
    p2 = dict(cfg, phase2=cfg["phase6"])
    f = cfg["variants"]["chip_gain_factors"]
    return {
        "lumped": p2,
        "factors": _with(p2, **f),
        "factors_all": _with(p2, chip_growth_hbm="all", **f),
        "factors_memory_hbm_only": _with(p2, memory_tiers=False, **f),
        "factors_break_2029": _with(p2, chip_gain_break=2029.25, **f),
    }


def test_lumped_is_the_default_and_factors_a_variant():
    cfg, table, _ = _setup()
    assert cfg["model"]["chip_gain_form"] == "lumped" and cfg["model"]["chip_gain_break"] == 2030.0
    assert cfg["variants"]["chip_gain_factors"] == {"chip_gain_form": "factors"}
    assert bchina.supports(_configs()["factors"])
    assert GROWTH == [f"split.{f}.{k}" for f in china.SPLIT_FACTORS for k in ("g_near", "g_late")]
    new = GROWTH + list(china.SPLIT_CAP_ROWS)
    names = list(table.index) + new
    un, uf = unread_rows(cfg, names), unread_rows(_configs()["factors"], names)
    for r in new:
        assert r in un and r not in uf, r
    assert "fleet.logic.ai_use_growth_q" not in un and "fleet.logic.ai_use_growth_q" not in uf  # the AI subfleet's, read either way
    for r in ("conv.chip_growth_q", "conv.chip_growth_tool_share"):
        assert r not in un and r in uf, r


@pytest.mark.parametrize("extra", [{}, {"bottleneck_mode": "ces"}, {"chip_growth_hbm": "all"}, {"memory_tiers": False}])
def test_lumped_unchanged_bit_for_bit(extra):
    """lumped: no key, the key at lumped, and the factor rows present (unread) give the same outputs; made is the lumped formula."""
    cfg, _, grid = _setup()
    c = _with(cfg, **extra)
    no_key = dict(c, model={k: v for k, v in c["model"].items() if k not in ("chip_gain_form", "chip_gain_break")})
    P0 = _P(c, 20, 3)
    names, X = sample(_setup()[1], 20, 3, *sampling_args(c))
    Pplain = batch.values_batch(_setup()[1], names, X)  # without the factor rows
    for i in range(20):
        p, q = batch.draw(P0, i), batch.draw(Pplain, i)
        a, b = china.simulate(q, no_key, grid), china.simulate(p, c, grid)
        assert not _diff(a, b), i
        if "bottleneck_mode" in extra or extra.get("chip_growth_hbm") == "all":
            gain = china._grown(q, c, grid, q["conv.chip_growth_q"], np.arange(grid.n) * grid.dt_q)
            assert np.array_equal(a["made"], a["chip_rate"] * gain)
    assert not _diff(bchina.simulate(Pplain, no_key, grid), bchina.simulate(P0, c, grid))


def test_split_gain_paths():
    cfg, _, grid = _setup()
    c = _configs()["factors"]
    P = _P(c, 6, 5)
    # a draw whose ai-share and die-yield indices both pass their ceilings by the end
    idx = lambda q, a, b: (1 + q[a]) ** min(grid.n - 1, 12) * (1 + q[b]) ** max(grid.n - 13, 0)  # noqa: E731
    i = next(i for i in range(6) if all(idx(batch.draw(P, i), *china.SPLIT_LOGIC_ROWS[k]) > P[china.SPLIT_CAP_ROWS[k]][i] for k in (0, 1)))
    p = batch.draw(P, i)
    lg, dg = china.split_gain(p, c, grid, grid.n)
    assert lg.shape == dg.shape == (grid.n,) and lg[0] == 1.0 and dg[0] == 1.0
    x = np.arange(grid.n) * grid.dt_q
    xb = (2030.0 - grid.year[0]) * 4
    assert xb == 12.0
    I0 = lambda a, b: (1 + p[a]) ** np.minimum(x, xb) * (1 + p[b]) ** np.maximum(x - xb, 0)  # noqa: E731
    cap = lambda k: p.get(china.SPLIT_CAP_ROWS[k], np.inf)  # noqa: E731
    I = lambda k, a, b: np.minimum(I0(a, b), cap(k))  # noqa: E731
    assert np.allclose(lg, I(0, *china.SPLIT_LOGIC_ROWS[0]) * I(1, *china.SPLIT_LOGIC_ROWS[1]), rtol=1e-14, atol=0)
    # the caps bind in this draw (the ai share's and die yield's indices pass their ceilings) and per_area has none
    assert I0(*china.SPLIT_LOGIC_ROWS[0])[-1] > cap(0) and I0(*china.SPLIT_LOGIC_ROWS[1])[-1] > cap(1)
    assert china.SPLIT_CAP_ROWS[3] not in p
    assert np.allclose(lg[-1], cap(0) * cap(1), rtol=1e-14)
    assert np.allclose(dg, I(2, *china.SPLIT_DESIGN_ROWS[0]) * I(3, *china.SPLIT_DESIGN_ROWS[1]), rtol=1e-14, atol=0)
    # the AI-share factor reads its own near row, not fleet.logic.ai_use_growth_q
    assert np.array_equal(china.split_gain(dict(p, **{"fleet.logic.ai_use_growth_q": 0.5}), c, grid, grid.n)[0], lg)
    # without the caps the indices run on
    r = {k: v for k, v in p.items() if not k.endswith(".max_index")}
    assert np.allclose(china.split_gain(r, c, grid, grid.n)[0], I0(*china.SPLIT_LOGIC_ROWS[0]) * I0(*china.SPLIT_LOGIC_ROWS[1]), rtol=1e-14, atol=0)
    # the batch form (per-draw numbers (N, 1)) gives each draw's path exactly
    pb = {k: (v.reshape(-1, 1) if isinstance(v, np.ndarray) else v) for k, v in P.items() if k != "_N"}
    LG, DG = china.split_gain(pb, c, grid, grid.n)
    for i in range(6):
        li, di = china.split_gain(batch.draw(P, i), c, grid, grid.n)
        assert np.array_equal(LG[i], li) and np.array_equal(DG[i], di)
    # a missing growth row is an error under factors
    with pytest.raises(KeyError, match="split.die_yield.g_late"):
        china.split_gain({k: v for k, v in p.items() if k != "split.die_yield.g_late"}, c, grid, grid.n)


@pytest.mark.parametrize("caps", [True, False])
@pytest.mark.parametrize("name", ["factors", "factors_all", "factors_memory_hbm_only", "factors_break_2029"])
def test_batch_equals_per_draw(name, caps):
    """factors: the baseline and every allied text, batch against per-draw, bit for bit (with binding caps and without)."""
    c = _configs()[name]
    _, _, grid = _setup()
    scen = [None] + list(phase2.specs(c)[0])
    bad = _check(c, grid, _P(c, 4, 71, caps=caps), scen, full=True)
    assert not bad, "\n".join(bad[:20])


@needs_numba
@pytest.mark.parametrize("name", ["factors", "factors_all", "factors_memory_hbm_only"])
def test_kernel_equals_numpy_path(name):
    c = _configs()[name]
    _, _, grid = _setup()
    P = _P(c, 40, 73)
    allied = phase2.specs(c)[0]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in ("M", "M-mix", "M-full") if a in allied]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


@pytest.mark.parametrize("hbm", ["logic", "all"])
def test_factors_reproduce_lumped_when_the_factors_are_its_split(hbm):
    """ai share (1 + g)^s - 1, die yield 0, package yield (1 + g)^(1 - s) - 1, per area 0, late = near, no caps:
    lgain = gain^s and dgain = gain^(1 - s) for gain = (1 + g)^t, so factors gives the lumped outputs to float tolerance (growth_phase
    constant: the lumped rate has no break)."""
    cfg, _, grid = _setup()
    c = _with(cfg, growth_phase="constant", chip_growth_hbm=hbm)
    P = _P(c, 8, 11, caps=False)
    for r in china.SPLIT_CAP_ROWS:  # the table's own ceilings (params/china_split.csv) would bind: this check is uncapped
        P.pop(r, None)
    g, s = P["conv.chip_growth_q"], P["conv.chip_growth_tool_share"]
    ai, pk = (1 + g) ** s - 1, (1 + g) ** (1 - s) - 1
    P.update({"split.ai_share.g_near": ai, "split.ai_share.g_late": ai.copy(), "split.pkg_yield.g_near": pk, "split.pkg_yield.g_late": pk.copy()})
    for r in ("split.die_yield.g_near", "split.die_yield.g_late", "split.per_area.g_near", "split.per_area.g_late"):
        P[r] = np.zeros(8)
    f = _with(c, chip_gain_form="factors")
    allied = phase2.specs(dict(c, phase2=c["phase6"]))[0]
    for i in range(8):
        p = batch.draw(P, i)
        a, b = china.simulate(p, c, grid), china.simulate(p, f, grid)
        for k in ("made", "chip_rate", "C", "W_L", "mem_fitted"):
            assert np.allclose(a[k], b[k], rtol=1e-9, atol=1e-12), (i, k)
        ca = china.simulate(p, c, grid, allied["M"], base=a)
        cb = china.simulate(p, f, grid, allied["M"], base=b)
        assert np.allclose(ca["C"], cb["C"], rtol=1e-9, atol=1e-12), i
    ba, bf = bchina.simulate(P, c, grid), bchina.simulate(P, f, grid)
    assert np.allclose(ba["made"], bf["made"], rtol=1e-9, atol=1e-12)


def test_factors_refuse_chip_growth_cut():
    cfg, _, grid = _setup()
    P = _P(cfg, 2, 13)
    for cut in ("shortfall", "tools"):
        c = _with(cfg, chip_gain_form="factors", chip_growth_cut=cut)
        with pytest.raises(ValueError, match="chip_growth_cut"):
            china.simulate(batch.draw(P, 0), c, grid)
        with pytest.raises(ValueError, match="chip_growth_cut"):
            bchina.simulate(P, c, grid)
    with pytest.raises(ValueError, match="lumped or factors"):
        china.simulate(batch.draw(P, 0), _with(cfg, chip_gain_form="lumpy"), grid)


def _table_with_rows(copula=True):
    """The parameter table with the factor rows (and the copula group's rows) as ranged rows: TEST ranges, not evidence."""
    _, table, _ = _setup()
    table = table.drop([r for r in table.index if r.startswith("split.") or r.startswith("sample.chip_split.")])  # then add TEST rows
    rows = {r: [0.0, 0.01, 0.03] if r.endswith("g_late") else [0.0, 0.02, 0.06] for r in GROWTH}
    if copula:
        rows |= {"sample.chip_split.factor": [0.0, 0.5, 1.0], "sample.chip_split.corr": [0.0, 0.5, 1.0]}
    return apply_overrides(table, rows)


def test_sampling_the_new_rows_moves_no_existing_draw():
    """The group chip_split and the tie (D-PILZ-WAFER-02): the default table (no factor rows) samples as it did without them (the
    group has no members, and a group whose copula rows are absent couples nothing); with the rows every existing row's draw is
    unchanged, the ai-share near row is comonotone with fleet.logic.ai_use_growth_q, and the group couples its members."""
    cfg, table, _ = _setup()
    args = sampling_args(cfg)
    assert cfg["stochastic"]["common"]["chip_split"] == {
        "factor": "sample.chip_split.factor",
        "corr": "sample.chip_split.corr",
        "up": ["split.die_yield.g_*", "split.pkg_yield.g_*"],
        "down": ["split.per_area.g_*"],
    }
    assert tied_rows(cfg)["split.ai_share.g_near"] == "fleet.logic.ai_use_growth_q"
    # the table as it was before the factor rows (params/china_split.csv and sample.chip_split.* now carry them)
    table = table.drop([r for r in table.index if r.startswith("split.") or r.startswith("sample.chip_split.")])
    st = dict(cfg["stochastic"], common={k: v for k, v in cfg["stochastic"]["common"].items() if k != "chip_split"})
    n0, X0 = sample(table, 300, 9, *sampling_args(dict(cfg, stochastic=st)))
    n1, X1 = sample(table, 300, 9, *args)
    assert n0 == n1 and np.array_equal(X0, X1)
    rank = lambda x: np.argsort(np.argsort(x))  # noqa: E731
    for copula in (False, True):  # the members present, with and without the group's copula rows
        n2, X2 = sample(_table_with_rows(copula), 300, 9, *args)
        col = {k: X2[:, n2.index(k)] for k in n2}
        assert all(np.array_equal(X0[:, j], col[k]) for j, k in enumerate(n0)), copula
        assert np.array_equal(rank(col["split.ai_share.g_near"]), rank(col["fleet.logic.ai_use_growth_q"]))
        c = np.corrcoef(rank(col["split.die_yield.g_near"]), rank(col["split.per_area.g_near"]))[0, 1]
        cy = np.corrcoef(rank(col["split.die_yield.g_near"]), rank(col["split.pkg_yield.g_late"]))[0, 1]
        if copula:
            assert c < -0.05 and cy > 0.05, (c, cy)
        else:
            assert abs(c) < 0.15 and abs(cy) < 0.15, (c, cy)
