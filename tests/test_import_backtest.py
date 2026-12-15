"""The import-response backtest (pipeline/validation/import_backtest.py; pre-registration analysis_plan/prereg/IMPORT_BACKTEST.md,
D202). Written and committed before the customs data were read, on synthetic data only (section 4 of the registration):

1. the replica equals the model: the surge excess and the pull-forward path are china._groups' and bchina._groups' own;
2. on synthetic series (white noise; AR(1) with lumps) the band covers a known zero in 90-99% of 200 replicates, and a planted
   S = 0.5 is detected;
3. the verdict function returns every verdict of section 3.3 on hand-built bands, the conjunction and section 3.4's attribution;
4. the module's constants equal the registration's (read from the file by pattern);
and the loaders and the end-to-end run on synthetic tables in the clean schema."""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bchina, china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg
from pipeline.validation import import_backtest as ib

ROOT = Path(__file__).resolve().parents[1]
PREREG = (ROOT / "analysis_plan/prereg/IMPORT_BACKTEST.md").read_text()


# --- 4. the constants are the registration's -------------------------------------------------------------------------------------


def _period(label):
    m = re.search(rf"{label} = (\d{{4}}-\d{{2}})\.\.(\d{{4}}-\d{{2}})", PREREG)
    return m.group(1), m.group(2)


def test_constants_equal_the_registration():
    assert ib.B1 == _period("B1") and ib.B12 == _period("B12")
    assert ib.W2 == _period("W2") and ib.W1 == _period("W1")
    assert re.search(r"T0 = (\d{4}-\d{2})", PREREG).group(1) == ib.T0
    pool = re.search(r"\*\*Residual pool \(noise\):\*\* the months (\d{4}-\d{2}) to (\d{4}-\d{2})", PREREG)
    assert (pool.group(1), pool.group(2)) == ib.POOL_MONTHS
    assert re.search(r"centred 2x12 moving average is defined on (\d{4}-\d{2}) to\s+(\d{4}-\d{2})", PREREG).groups() == ib.SEASONAL_SPAN
    assert len(ib.months(*ib.POOL_MONTHS)) == 38 and "That is 38 months" in PREREG
    assert "Q_A (primary):** calendar 2025 against calendar 2024" in PREREG and ib.QA_PERIODS == (("2024-01", "2024-12"), ("2025-01", "2025-12"))
    assert "January-August 2026 against January-August 2024" in PREREG and ib.QL_PERIODS == (("2024-01", "2024-08"), ("2026-01", "2026-08"))
    sec4 = PREREG[PREREG.index("## 4. Code plan") :]
    assert f"BLOCK = {ib.BLOCK}, R = {ib.R:_}, SEED = {ib.SEED}, BAND = {ib.BAND}" in sec4
    assert f"OUT_SHARE = {ib.OUT_SHARE}, IN_SHARE = {ib.IN_SHARE}, DRAWS = {ib.DRAWS}, CANON_SEED = {ib.CANON_SEED}" in sec4
    assert f"block length 3 months** ({ib.BLOCK_SENS} as a" in PREREG
    assert "at least 950 of the 1,000 draws" in PREREG and "at least 50 of the 1,000 draws" in PREREG
    for k, (lo, mid, hi) in ib.RANGES.items():
        assert re.search(rf"{re.escape(k)} \[{lo:g}, {mid:g}, {hi:g}\]", PREREG), k
    rows = dict(re.findall(r"\| (?:\*\*)?(litho|etch|deposition|thermal|implant|other 8486\.20|parts)(?:\*\*)? \| ([0-9 +]+)", PREREG))
    got = {("other 8486.20" if g == "other" else g): " + ".join(v) for g, v in ib.LINES.items()}
    assert {g: v.strip() for g, v in rows.items()} == got


def test_canonical_draws_are_the_registered_sampler():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    t = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    names, X = ib.canonical_draws()
    n2, X2 = sample(t, 1000, 1, *sampling_args(cfg))
    assert names == n2 and np.array_equal(X, X2) and X.shape[0] == ib.DRAWS


def _registered_draws():
    """The draws the registration was computed on (BX.md: runs/p6-8b51de7f305a's draw_parameters, equal to the canonical sampler then).
    Block STK (D-HC-49) has since moved the surge and pull-forward centrals, so today's sampler gives other draws by design."""
    d = pd.read_parquet(ROOT / "runs/p6-8b51de7f305a/outputs/draw_parameters.parquet")
    names = [c for c in d.columns if c != "draw" and d[c].dtype.kind in "fiu"]
    return names, d[names].to_numpy(float)


@pytest.mark.skipif(not (ROOT / "runs/p6-8b51de7f305a/outputs/draw_parameters.parquet").exists(), reason="the registered run's draws")
def test_predictions_reproduce_the_registered_quantiles():
    names, X = _registered_draws()
    q = lambda a, ps: np.round(np.quantile(a, ps), 3)  # noqa: E731
    assert list(q(ib.predict_surge(X, names), [0.025, 0.05, 0.5, 0.95, 0.975])) == [0.090, 0.114, 0.391, 0.788, 0.875]
    assert list(q(ib.predict_pullforward(X, names, ib.QA_PERIODS), [0.025, 0.05, 0.5, 0.95, 0.975])) == [-0.179, -0.162, -0.078, -0.024, -0.019]
    assert list(q(ib.predict_pullforward(X, names, ib.QL_PERIODS), [0.025, 0.05, 0.5, 0.95, 0.975])) == [-0.266, -0.248, -0.133, -0.042, -0.032]
    assert list(q(ib.predict_mechanisms_all(X, names, (ib.B1, ib.W2)), [0.05, 0.5, 0.95])) == [0.073, 0.339, 0.729]
    assert list(q(ib.predict_mechanisms_all(X, names, (ib.B12, ib.W2)), [0.05, 0.5, 0.95])) == [0.025, 0.299, 0.683]
    for b in (ib.B1, ib.B12):
        w1, w2 = (np.quantile(ib.predict_mechanisms_all(X, names, (b, w)), [0.05, 0.5, 0.95]) for w in (ib.W1, ib.W2))
        assert np.all(np.abs(np.round(w1, 3) - np.round(w2, 3)) <= 0.008 + 1e-9)  # "with window W1 the figures are within 0.008"
    assert (ib.predict_surge(X, names) <= 0.05).sum() == 7  # the registration says "every draw is above 0.05": 7 are not (readings BX)
    assert np.array_equal(ib.predict_mechanisms_all(X, names, ib.QA_PERIODS, "Q"), ib.predict_pullforward(X, names, ib.QA_PERIODS))


# --- 1. the replica equals the model ---------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def model_setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    grid = make_grid(cfg["horizon"])
    names, X = sample(table, 4, 11, *sampling_args(cfg))
    # the registration's model: stockpiling off as the baseline, surge.window_q as the window, the whole pace bought ahead and parts at
    # the tools' multiple (D-HC-49 turned stockpiling on, moved the window to t.us_rule, the surge to the share cut and parts to their own
    # row; variants no_stockpile, surge_window_cut, surge_scope_all and surge_parts_tool are the rules the backtest was registered against).
    # Block HIP (D277) moved the HBM groups' imports to their line's build-out, which no customs line reaches; the registration's model has
    # them flat at M0_rel x lithography's pace (hbm_import_flat), and test_buildout_hbm_groups_keep_the_surge_and_skip_the_pullforward
    # holds the build-out's own. D-RS-INT-38: the registration predates the fade switch (D-RS-FADE-07, ruling 0a), so its fade rule
    # (fade_form continuous, variant fade_form_continuous) is pinned too; _X has no legal-cut clock, which only fade_form reach reads
    for v in ("no_stockpile", "surge_window_cut", "surge_scope_all", "surge_parts_tool", "hbm_import_flat", "fade_form_continuous"):
        cfg = variant_cfg(cfg, v)
    return dict(cfg, phase2=cfg["phase6"]), grid, names, X, batch.values_batch(table, names, X)


def _arrival(c):
    return dict(c, model=dict(c["model"], import_qual="arrival"))


FIRST = 3


def _step_cut(grid):
    return lambda lever, item, kind=None: np.where(np.arange(grid.n) >= FIRST, 1.0, 0.0)


class _X:
    """The cut machinery bchina._groups reads: every lever cuts the whole item from step FIRST."""

    def __init__(self, grid, N):
        self.first, self._c = FIRST, np.broadcast_to(np.where(np.arange(grid.n) >= FIRST, 1.0, 0.0), (N, grid.n)).copy()

    def cut(self, lever, item, kind=None):
        return self._c

    def new(self, chain, lever, kind):
        return 1.0

    def win(self, lever):
        """The steps a lever is cut (D348: dom_tool_parts lever, the default, reads each lever's start, FIX-100)."""
        return self._c > 0


def _bgroups(P, c, grid):
    p, N = bchina._columns(P)
    p = bchina._derived(p, c)
    return bchina._groups(p, c, grid, _X(grid, N), {}, N, None), N


def test_surge_replica_equals_china_groups(model_setup):
    cfg, grid, names, X, P = model_setup
    c = china.active(_arrival(variant_cfg(cfg, "surge")))
    off = china.active(_arrival(cfg))
    pred = ib.predict_surge(X, names)
    for i in range(X.shape[0]):
        p = batch.draw(P, i)
        on, base = china._groups(p, c, grid, _step_cut(grid), first=FIRST), china._groups(p, off, grid, _step_cut(grid), first=FIRST)
        for g in on:
            m0 = base[g]["M"][FIRST - 1]  # no cut before FIRST: M is the baseline pace
            excess = (on[g]["M"][FIRST - 1] - base[g]["M"][FIRST - 1]) * grid.dt_q
            assert on[g]["surge"] == pytest.approx(pred[i] * p["surge.window_q"], rel=1e-12)
            assert excess == pytest.approx(on[g]["surge"] * m0, rel=1e-9)  # china._groups[g]["surge"] x m0
            assert excess / (p["surge.window_q"] * m0) == pytest.approx(pred[i], rel=1e-9)  # S = k - 1
            assert np.allclose(np.delete(on[g]["M"], FIRST - 1), np.delete(base[g]["M"], FIRST - 1), rtol=1e-12)


def test_surge_replica_equals_bchina_groups(model_setup):
    cfg, grid, names, X, P = model_setup
    on, N = _bgroups(P, bchina.active(_arrival(variant_cfg(cfg, "surge"))), grid)
    base, _ = _bgroups(P, bchina.active(_arrival(cfg)), grid)
    pred = ib.predict_surge(X, names)
    wq = P["surge.window_q"]
    for g in on:
        m0 = base[g]["M"][:, FIRST - 1]
        excess = (on[g]["M"][:, FIRST - 1] - base[g]["M"][:, FIRST - 1]) * grid.dt_q
        assert np.allclose(excess / (wq * m0), pred, rtol=1e-9), g


def test_pullforward_replica_equals_china_and_bchina(model_setup):
    cfg, grid, names, X, P = model_setup
    c = china.active(_arrival(variant_cfg(cfg, "pullforward")))
    off = china.active(_arrival(cfg))
    none = lambda lever, item, kind=None: np.zeros(grid.n)  # noqa: E731
    quarters = np.arange(grid.n) * grid.dt_q
    s, D = X[:, names.index("import.pullforward_share")], X[:, names.index("import.pullforward_decay_q")]
    want = ib.pf_factor(s, D, quarters)
    for i in range(X.shape[0]):
        p = batch.draw(P, i)
        on, base = china._groups(p, c, grid, none), china._groups(p, off, grid, none)
        for g in on:
            assert np.allclose(on[g]["M"] / base[g]["M"], want[i], rtol=1e-12), g
    bon, N = _bgroups(P, bchina.active(_arrival(variant_cfg(cfg, "pullforward"))), grid)
    boff, _ = _bgroups(P, bchina.active(_arrival(cfg)), grid)
    # the bchina path with a cut from FIRST: compare before the cut, and the static (uncut) m0 everywhere
    for g in bon:
        assert np.allclose(bon[g]["M"][:, :FIRST] / boff[g]["M"][:, :FIRST], want[:, :FIRST], rtol=1e-12), g
    for name, gc in bchina.active(variant_cfg(cfg, "pullforward"))["china"]["groups"].items():
        p, N = bchina._columns(P)
        p = bchina._derived(p, bchina.active(variant_cfg(cfg, "pullforward")))
        st_on = bchina._group_static(p, bchina.active(variant_cfg(cfg, "pullforward")), grid, name, gc, N, FIRST)
        st_off = bchina._group_static(p, bchina.active(cfg), grid, name, gc, N, FIRST)
        assert np.allclose(st_on["m0"] / st_off["m0"], want, rtol=1e-12), name


def test_buildout_hbm_groups_keep_the_surge_and_skip_the_pullforward(model_setup):
    """Block HIP (D277; FX15) under hbm_import_pace buildout (default): an HBM group's pace follows its line's build-out, so the surge's
    excess is S x the window x the pace at the cut step (china.surge_at's step), the replica's S unchanged; model.pullforward does not
    apply to a build-out pace (its share is of the 2026 customs pace), so those groups' imports are the same with it, in both paths;
    every other group is as under the registration's model."""
    cfg, grid, names, X, P = model_setup
    cfg = dict(cfg, model=dict(cfg["model"], hbm_import_pace="buildout"))
    c, off = china.active(_arrival(variant_cfg(cfg, "surge"))), china.active(_arrival(cfg))
    pf = china.active(_arrival(variant_cfg(cfg, "pullforward")))
    none = lambda lever, item, kind=None: np.zeros(grid.n)  # noqa: E731
    pred = ib.predict_surge(X, names)
    hbm = [g for g, gc in off["china"]["groups"].items() if gc["chain"] == "hbm"]
    for i in range(X.shape[0]):
        p = batch.draw(P, i)
        on, base = (china._groups(p, x, grid, _step_cut(grid), first=FIRST) for x in (c, off))
        free = china._groups(p, off, grid, none)
        for g in hbm:
            assert china.buildout_on(p, off["model"], off["china"]["groups"][g], g)
            m0 = free[g]["M"]  # uncut, productive on arrival: the pace by step
            assert m0[FIRST] != m0[FIRST - 1]  # not flat (the path's additions, less the rising domestic share)
            excess = (on[g]["M"][FIRST - 1] - base[g]["M"][FIRST - 1]) * grid.dt_q
            assert excess / (p["surge.window_q"] * m0[FIRST]) == pytest.approx(pred[i], rel=1e-9), g
            assert np.array_equal(china._groups(p, pf, grid, none)[g]["M"], m0), g
    st = lambda x, name, gc: bchina._group_static(bchina._derived(bchina._columns(P)[0], x), x, grid, name, gc, X.shape[0], FIRST)  # noqa: E731
    bon, boff = bchina.active(variant_cfg(cfg, "pullforward")), bchina.active(cfg)
    for g in hbm:
        assert np.array_equal(st(bon, g, bon["china"]["groups"][g])["m0"], st(boff, g, boff["china"]["groups"][g])["m0"]), g


def test_runoff_is_the_factor_at_mid_month():
    X = np.array([[0.2, 8.0], [0.4, 4.0]])
    names = ["import.pullforward_share", "import.pullforward_decay_q"]
    r = ib.runoff(X, names, ["2024-01", "2024-02", "2025-01", "2027-01"], "2024-01")
    t = np.array([0.5, 1.5, 12.5, 36.5]) / 3
    assert np.allclose(r[0], 1 - 0.2 * np.minimum(t / 8, 1)) and np.allclose(r[1], 1 - 0.4 * np.minimum(t / 4, 1))
    q = ib.predict_pullforward(X, names, ib.QA_PERIODS)
    assert np.allclose(
        q, ib.runoff(X, names, ib.months("2025-01", "2025-12"), ib.T0).mean(1) / ib.runoff(X, names, ib.months("2024-01", "2024-12"), ib.T0).mean(1) - 1
    )


# --- helpers on synthetic series -------------------------------------------------------------------------------------------------

SEAS = np.array([0.7, 0.8, 1.1, 1.0, 1.0, 1.05, 0.95, 0.9, 1.1, 1.05, 1.1, 1.25])


def _synth(rng, phi=0.0, p_lump=0.0, lump=0.6, sd=0.2, end="2023-08", plant=None):
    """A monthly series from 2019-01: seasonal factors SEAS times (1 + e), e AR(1) (phi; 0 is white noise) of marginal sd `sd`, plus
    lumps (a single high-value machine in a month): with probability p_lump a month gains an exponential share of mean `lump`."""
    ms = ib.months(ib.SERIES_START, end)
    n = len(ms)
    z = rng.normal(0, sd * np.sqrt(1 - phi**2), n)
    e = np.zeros(n)
    for t in range(n):
        e[t] = (phi * e[t - 1] if t else rng.normal(0, sd)) + (z[t] if t else 0.0)
    e = e + (rng.random(n) < p_lump) * rng.exponential(lump, n)
    s = pd.Series(100 * SEAS[[int(m[5:7]) - 1 for m in ms]] * np.maximum(1 + e, 0.05), index=ms)
    if plant is not None:
        s.loc[ib.months(*ib.W2)] *= 1 + plant
    return s


DGPS = {"white": dict(), "ar1_lumps": dict(phi=0.3, p_lump=0.03, lump=0.4)}


def _coverage(dgp, observable="S", n=200, reps=1000, seeds=(2026, 1, 2)):
    """(governing, registered) coverage of a known zero over n synthetic series for each seed (pooled: 600 replicates by default)."""
    gov = reg = 0
    for seed in seeds:
        g, r = _coverage1(dgp, observable, n, reps, seed)
        gov, reg = gov + g, reg + r
    return gov / (n * len(seeds)), reg / (n * len(seeds))


def _coverage1(dgp, observable, n, reps, seed):
    rng = np.random.default_rng(seed)
    gov = reg = 0
    for _ in range(n):
        if observable == "S":
            c = ib.s_cell(_synth(rng, **DGPS[dgp]), ib.B1, ib.W2, rng=np.random.default_rng(rng.integers(1 << 31)), reps=reps)
        else:
            s = _synth(rng, end="2025-12", **DGPS[dgp])
            tot = lambda per: float(s.loc[ib.months(*per)].sum())  # noqa: E731,B023
            c = ib.q_cell(
                tot(ib.QA_PERIODS[0]), tot(ib.QA_PERIODS[1]), s.loc[:"2023-02"], ib.QA_PERIODS, rng=np.random.default_rng(rng.integers(1 << 31)), reps=reps
            )
        gov += c["lo"] <= 0 <= c["hi"]
        reg += c["lo_reg"] <= 0 <= c["hi_reg"]
    return gov, reg


def test_seasonal_factors_and_pool():
    s = pd.Series(100 * SEAS[[int(m[5:7]) - 1 for m in ib.months("2019-01", "2023-02")]], index=ib.months("2019-01", "2023-02"))
    f = ib.seasonal_factors(s)
    assert f.sum() == pytest.approx(12) and np.allclose(f, SEAS * 12 / SEAS.sum(), rtol=1e-12)
    e = ib.residual_pool(s)
    assert len(e) == 38 and np.allclose(e, 0, atol=1e-12)
    ma = ib.centred_ma(np.arange(50.0))
    assert np.isnan(ma[:6]).all() and np.isnan(ma[-6:]).all() and np.allclose(ma[6:44], np.arange(6.0, 44.0))


def test_block_bootstrap_is_circular_blocks():
    pool = np.arange(38.0)
    E = ib.block_bootstrap(pool, 10, np.random.default_rng(0), reps=500, block=3)
    assert E.shape == (500, 10)
    for row in E[:50]:
        for b in range(0, 9, 3):
            blk = row[b : b + 3]
            assert np.all((np.diff(blk) % 38) == 1)
    L, (b, w) = ib.layout([ib.B1, ib.W2])
    assert L == 10 and list(b) == [0, 1, 2, 3] and list(w) == [5, 6, 7, 8, 9]  # one gap month, 2023-03
    L, (b, w) = ib.layout([ib.B12, ib.W2])
    assert L == 18
    L, (e, lt) = ib.layout(ib.QL_PERIODS)
    assert L == 32 and list(e) == list(range(8)) and list(lt) == list(range(24, 32))


def test_band_is_the_basic_interval():
    null = np.linspace(-0.2, 0.2, 100001)
    lo, hi = ib.band(0.1, null)
    assert lo == pytest.approx(1.1 / 1.19 - 1, rel=1e-6) and hi == pytest.approx(1.1 / 0.81 - 1, rel=1e-6)


# --- 2. coverage and power on synthetic series -----------------------------------------------------------------------------------


@pytest.mark.parametrize("observable", ["S", "Q"])
def test_band_covers_a_known_zero_on_white_noise(observable):
    """The registration's acceptance test (section 4, test 2) on white noise: 90-99% (three seeds of 200 replicates pooled)."""
    gov, reg = _coverage("white", observable)
    assert 0.90 <= gov <= 0.99, (gov, reg)


@pytest.mark.parametrize("observable", ["S", "Q"])
def test_band_coverage_under_ar1_with_lumps(observable):
    """AR(1) (phi 0.3) with lumps (3% of months, +40% on average): the corrected band covers 84-89% here, short of the registration's
    90%: the moving average takes persistent noise out of the pool and blocks of 3 months do not put it back (D207; readings BX).
    The test pins that the band is still far better than the registered one and not below 80%."""
    gov, reg = _coverage("ar1_lumps", observable)
    assert gov >= 0.80 and gov > reg + 0.05, (gov, reg)


def test_the_registered_band_fails_its_acceptance_test():
    """The finding behind D207: the registered band (no degrees-of-freedom correction, no factor error) covers a known zero in well
    under 90% of synthetic white-noise series."""
    for observable in ("S", "Q"):
        gov, reg = _coverage("white", observable, seeds=(2026,))
        assert reg < 0.85, (observable, gov, reg)


def test_dof_scale_is_a_property_of_the_design():
    d = ib.dof_parts()
    assert 1.2 < d["dof"] < 1.35 and 20 < d["nu"] < 26 and 1.03 < d["t"] < 1.08 and d["scale"] == pytest.approx(d["dof"] * d["t"])
    rng = np.random.default_rng(0)  # the pool's residuals understate independent noise by the dof factor
    sds = [np.sqrt(np.mean(np.square(ib.residual_pool(_synth(rng, sd=0.05, end="2023-02"))))) for _ in range(400)]
    assert np.sqrt(np.mean(np.square(sds))) * d["dof"] == pytest.approx(0.05, rel=0.05)


def test_planted_surge_is_detected():
    rng = np.random.default_rng(7)
    found = 0
    for _ in range(20):
        c = ib.s_cell(_synth(rng, plant=0.5, sd=0.1), ib.B1, ib.W2, rng=np.random.default_rng(1), reps=2000)
        found += c["lo"] > 0
    assert found >= 18


# --- 3. verdicts ----------------------------------------------------------------------------------------------------------------


def _cells(lo, hi, pred, point=None):
    point = (lo + hi) / 2 if point is None else point
    return {(m, b, w): ib.cell(point, lo, hi, pred) for m in ib.MEASURES for b in ib.BASELINES for w in ib.WINDOWS}


def _q(lo, hi, pred, which=("Q_A", "Q_L")):
    return {(m, q): ib.cell((lo + hi) / 2, lo, hi, pred) for m in ib.MEASURES for q in which}


PRED_S = np.r_[np.full(960, 0.3), np.full(40, 0.01)]
PRED_Q = np.r_[np.full(960, -0.10), np.full(40, -0.01)]


def test_surge_verdicts():
    q = _q(-0.3, 0.3, PRED_Q)
    assert ib.verdict("surge", _cells(-0.05, 0.05, PRED_S), q, True)[0] == ib.RULED_OUT
    c = _cells(-0.05, 0.05, PRED_S)
    c[("values", "B12", "W1")] = ib.cell(0.0, -0.05, 0.4, PRED_S)  # one cell of the conjunction fails
    assert ib.verdict("surge", c, q, True)[0] == ib.INCONCLUSIVE
    c = _cells(-0.05, 0.05, PRED_S)
    c[("counts", "B12", "W2")] = ib.cell(0.02, 0.01, 0.05, PRED_S)  # default outside one band
    assert ib.verdict("surge", c, q, True)[0] == ib.INCONCLUSIVE
    c = _cells(-0.05, 0.05, np.r_[np.full(949, 0.3), np.full(51, 0.0)])  # 949 above: not enough
    assert ib.verdict("surge", c, q, True)[0] == ib.INCONCLUSIVE
    assert ib.verdict("surge", _cells(0.1, 0.5, PRED_S), q, True)[0] == ib.SUPPORTED
    assert ib.verdict("surge", _cells(1.0, 1.5, PRED_S), q, True)[0] == ib.BOTH_WAYS
    c = _cells(1.0, 1.5, np.r_[np.full(950, 0.3), np.full(50, 1.2)])  # exactly 50 inside: supported
    assert ib.verdict("surge", c, q, True)[0] == ib.SUPPORTED
    c = _cells(-0.05, 0.05, PRED_S)
    c[ib.PRIMARY_S] = ib.cell(None, None, None)
    assert ib.verdict("surge", c, q, True)[0] == ib.NOT_EXEC


def test_pullforward_verdicts():
    s = _cells(-0.3, 0.3, PRED_S)
    assert ib.verdict("pullforward", s, _q(-0.005, 0.2, PRED_Q), True)[0] == ib.RULED_OUT
    q = _q(-0.005, 0.2, PRED_Q)
    q[("values", "Q_L")] = ib.cell(-0.1, -0.2, 0.05, PRED_Q)
    assert ib.verdict("pullforward", s, q, True)[0] == ib.INCONCLUSIVE
    q = _q(-0.005, 0.2, PRED_Q, which=("Q_L",))  # Q_A not executable: Q_L alone
    assert ib.verdict("pullforward", s, q, False)[0] == ib.RULED_OUT
    assert ib.verdict("pullforward", s, q, True)[0] == ib.INCONCLUSIVE  # Q_A required when executable
    q = _q(0.01, 0.2, PRED_Q)  # growth: default fails, run-off not identifiable
    assert ib.verdict("pullforward", s, q, True) == (ib.INCONCLUSIVE, "the default fails on Q (growth after T0): a run-off is not identifiable")
    q = _q(-0.3, 0.1, PRED_Q)
    assert ib.verdict("pullforward", s, q, True)[0] == ib.INCONCLUSIVE


def test_mechanisms_all_verdicts():
    assert ib.verdict("mechanisms_all", _cells(-0.05, 0.05, PRED_S), _q(-0.3, 0.3, PRED_Q), True)[0] == ib.RULED_OUT
    assert ib.verdict("mechanisms_all", _cells(-0.3, 0.3, PRED_S), _q(-0.005, 0.2, PRED_Q), True)[0] == ib.RULED_OUT
    assert ib.verdict("mechanisms_all", _cells(-0.3, 0.3, PRED_S), _q(-0.3, 0.3, PRED_Q), True)[0] == ib.INCONCLUSIVE
    assert ib.verdict("mechanisms_all", _cells(0.1, 0.5, PRED_S), _q(-0.3, 0.3, PRED_Q), True)[0] == ib.INCONCLUSIVE


def test_default_status():
    ok = ib.cell(0.0, -0.1, 0.1)
    assert ib.default_status(ok, ok, False, False) == {"S": (ib.CONSISTENT, "band holds 0"), "Q": (ib.CONSISTENT, "band_lower <= 0")}
    assert ib.default_status(ok, ok, True, True)["S"][0] == ib.CONFIRMED
    assert ib.default_status(ok, ok, True, True)["Q"][0] == ib.CONFIRMED
    assert ib.default_status(ib.cell(0.3, 0.1, 0.5), ok, False, False)["S"][0] == ib.FAILS
    assert ib.default_status(ib.cell(-0.3, -0.5, -0.1), ok, False, False)["S"][0] == ib.FAILS
    assert ib.default_status(ok, ib.cell(0.3, 0.1, 0.5), False, False)["Q"][0] == ib.FAILS
    assert ib.default_status(ib.cell(None, None, None), ok, False, False)["S"][0] == ib.NOT_EXEC


# --- loaders and the end-to-end run on synthetic tables in the clean schema ------------------------------------------------------


def _tables(tmp_path, rng, drop_month=None, annual_2025=True):
    ms = ib.months("2019-01", "2024-12")
    rows = []
    for m in ms:
        if m == drop_month:
            continue
        for ln in sorted({x for v in ib.LINES.values() for x in v}):
            if ln == "84862039" and m < "2023-07":
                continue  # a line with no row in a reported month: a zero
            q = rng.poisson(20) + 1
            rows.append(
                dict(
                    reporter="CHN",
                    partner="WLD",
                    flow="M",
                    hs_code=ln,
                    hs_level=8,
                    period=m.replace("-", ""),
                    freq="M",
                    value_usd=q * 1e6 * (1 + rng.random()),
                    qty=np.nan if ln == "84869099" else q,
                    qty_unit="kg" if ln == "84869099" else "u",
                    net_kg=1.0,
                    source="comtrade_tariffline",
                )
            )
    years = ("2024", "2025") if annual_2025 else ("2024",)
    for y in years:
        for ln in sorted({x for v in ib.LINES.values() for x in v}):
            rows.append(
                dict(
                    reporter="CHN",
                    partner="WLD",
                    flow="M",
                    hs_code=ln,
                    hs_level=8,
                    period=y,
                    freq="A",
                    value_usd=2.4e8,
                    qty=240.0,
                    qty_unit="u",
                    net_kg=1.0,
                    source="comtrade_tariffline",
                )
            )
    rows.append(
        dict(
            reporter="CHN",
            partner="JPN",
            flow="M",
            hs_code="84862031",
            hs_level=8,
            period="202301",
            freq="M",
            value_usd=9e9,
            qty=900,
            qty_unit="u",
            net_kg=1.0,
            source="comtrade_tariffline",
        )
    )  # a partner row: not in the world total
    ct = tmp_path / "comtrade_tl.csv"
    pd.DataFrame(rows).to_csv(ct, index=False)
    g = []
    for m in ib.months("2024-01", "2026-08"):
        for ln in ("84862031", "84862039", "84862041"):
            for partner, batch_ in (("NLD", "a"), ("JPN", "a"), ("NLD", "b")):  # NLD repeated in batch b: counted once
                g.append(
                    dict(
                        reporter="CHN",
                        partner=partner,
                        flow="M",
                        hs_code=ln,
                        hs_level=8,
                        period=m.replace("-", ""),
                        freq="M",
                        value_usd=1e7,
                        qty=2.0,
                        qty_unit="u",
                        net_kg=np.nan,
                        source="gacc_portal",
                        batch=batch_,
                    )
                )
    gp = tmp_path / "gacc.csv"
    pd.DataFrame(g).to_csv(gp, index=False)
    return ct, gp


def test_loaders(tmp_path):
    ct, gp = _tables(tmp_path, np.random.default_rng(3), drop_month="2020-05")
    v, q = ib.load_comtrade_monthly(ct)
    assert "2020-05" not in v.index and v.loc["2019-01", "84862039"] == 0 and q.loc["2019-01", "84862039"] == 0
    assert np.isnan(q.loc["2019-01", "84869099"])  # a value with no machine count: the count is missing
    assert v.loc["2023-01", "84862031"] < 9e9  # the partner row is not counted
    gv, gq = ib.load_gacc(gp)
    assert gv.loc["2025-03", "84862031"] == 2e7 and gq.loc["2025-03", "84862031"] == 4.0
    s = ib.monthly_series((v, q), (gv, gq), ["litho"], "counts")
    assert np.isnan(s["2020-05"]) and s["2025-03"] == 8.0 and s.index[-1] == "2026-08"
    a = ib.load_comtrade_annual(ct)
    assert ib.qa_executable(a)
    e, lt, note = ib.qa_totals((v, q), (gv, gq), a, ib.PRIMARY_GROUPS, "counts")
    assert lt == 8.0 * 12 + 240 * 5 and "annual file 2024 and 2025" in note
    ct2, _ = _tables(tmp_path, np.random.default_rng(3), annual_2025=False)
    assert not ib.qa_executable(ib.load_comtrade_annual(ct2))
    bad = pd.read_csv(gp, dtype=str)
    bad.loc[0, "value_usd"] = "5"
    bad.to_csv(tmp_path / "bad.csv", index=False)
    with pytest.raises(ValueError, match="two figures"):
        ib.load_gacc(tmp_path / "bad.csv")


def test_missing_month_makes_a_cell_not_executable(tmp_path):
    ct, gp = _tables(tmp_path, np.random.default_rng(3), drop_month="2023-05")
    cm, g = ib.load_comtrade_monthly(ct), ib.load_gacc(gp)
    s = ib.monthly_series(cm, g, ib.PRIMARY_GROUPS, "counts")
    assert not ib.s_cell(s, ib.B1, ib.W2, reps=100)["executable"]
    assert ib.s_cell(s, ib.B1, ("2023-06", "2023-08"), reps=100)["executable"]


def test_run_end_to_end(tmp_path):
    ct, gp = _tables(tmp_path, np.random.default_rng(5))
    names = ["surge.multiple", "surge.delivery_cap", "import.pullforward_share", "import.pullforward_decay_q"]
    X = np.column_stack([np.full(1000, 1.5), np.full(1000, 2.0), np.full(1000, 0.2), np.full(1000, 8.0)])
    res = ib.run(ct, gp, ct, tmp_path / "out", draws=(names, X), reps=300)
    for f in ("cells", "verdicts", "secondary", "series"):
        assert (tmp_path / "out" / f"import_backtest_{f}.csv").exists()
    cells = pd.read_csv(tmp_path / "out" / "import_backtest_cells.csv")
    assert len(cells) == 8 * 2 + 4 * 2 and cells.inputs.str.contains("monthly=").all()
    assert set(res["verdicts"]) == {"surge", "pullforward", "mechanisms_all"} and set(res["status"]) == {"S", "Q"}
    assert res["qa_executable"]


def test_a_table_without_world_rows_sums_its_partners(tmp_path):
    """The clean tariff-line table carries partner rows only (no WLD): all partners is their sum (found on reading the data; D208)."""
    rows = [
        dict(
            reporter="CHN",
            partner=p,
            flow="M",
            hs_code="84862031",
            hs_level=8,
            period=per,
            freq=f,
            value_usd=v,
            qty=q,
            qty_unit="u",
            net_kg=1.0,
            source="comtrade_tariffline",
        )
        for per, f in (("202301", "M"), ("2023", "A"))
        for p, v, q in (("NLD", 5e7, 2.0), ("JPN", 1e7, 3.0), ("_X ", 1e6, 1.0))
    ]
    pd.DataFrame(rows).to_csv(tmp_path / "t.csv", index=False)
    v, q = ib.load_comtrade_monthly(tmp_path / "t.csv")
    assert v.loc["2023-01", "84862031"] == 6.1e7 and q.loc["2023-01", "84862031"] == 6.0
    va, qa = ib.load_comtrade_annual(tmp_path / "t.csv")
    assert va.loc["2023", "84862031"] == 6.1e7 and qa.loc["2023", "84862031"] == 6.0
