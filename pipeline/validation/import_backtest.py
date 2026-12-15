"""The import-response backtest, executing the pre-registration analysis_plan/prereg/IMPORT_BACKTEST.md (D202).

The registration was committed before the customs data were seen. Every threshold, window, baseline, series, noise model and
decision rule below is copied from it and must not be changed after the data have been read; tests/test_import_backtest.py checks
the constants against the file.

What it does (sections of the registration in brackets):
- builds China's monthly imports of the model's tool groups from the Comtrade tariff-line table (China as reporter, all partners,
  2019-01..2024-12), the GACC litho months (2025-01 on) and the annual tariff-line file (2024, 2025) [2.1, 2.2];
- seasonally adjusts by ratio to the centred 2x12 moving average on 2019-01..2023-02 and keeps the 38 residuals of 2019-07..2022-08 as
  the noise pool [2.3];
- the surge observable S (window over baseline, adjusted) and the run-off observable Q (later over earlier totals) [1, 3.1];
- 95% basic bootstrap bands from a circular moving-block bootstrap of the residual pool (block 3, 10,000 replicates, seed 20261023)
  [3.2];
- the specs' predictions, computed analytically from the model's own import formulas (model/china.py `_groups`, model/bchina.py) on
  the canonical 1,000 draws [1];
- the verdicts on surge, pullforward and mechanisms_all and the default's status [3.3, 3.4], and the secondaries [3.5].

Execution conventions fixed before the data were read (the registration leaves them to the loader; none moves a threshold):
- a month is reported when the source has any row for China's imports in it (Comtrade, GACC) or the year (annual file); within a
  reported month a line with no row is a zero (Comtrade and GACC omit zero trade); a month with no row at all is missing;
- a count is missing where a line has a value but no machine count in a month;
- GACC rows are by partner: they are summed over partners (rows repeated across export batches counted once);
- for Q_A, litho's 2024 is the sum of the Comtrade months (section 2.2: 2024 comes from Comtrade; 2025 is the GACC sum);
- SUPPORTED and INCONSISTENT BOTH WAYS are verdicts on the spec `surge` only (section 3.3: "surge only"); mechanisms_all is RULED OUT
  or INCONCLUSIVE; a cell that is not executable fails any conjunction it belongs to;
- the governing band is the corrected noise model of deviation D207 (below: the registered band failed the registration's own
  coverage test on synthetic data); the registered band and the verdicts it gives are reported alongside without power.

Usage: python -m pipeline.validation.import_backtest OUT_DIR --monthly trade_data/clean/comtrade_tl.csv
           --gacc trade_data/clean/gacc.csv --annual trade_data/clean/comtrade_tl.csv [--run-draws runs/<RUN>/outputs/draw_parameters.parquet]
Writes OUT_DIR/import_backtest_{cells,verdicts,secondary,series}.csv.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]

# --- the registered constants (IMPORT_BACKTEST.md sections 1, 2, 3 and 5) --------------------------------------------------------

LINES = {
    "litho": ("84862031", "84862039"),  # always summed (the mid-2023 reclassification)
    "etch": ("84862041", "84862049"),
    "deposition": ("84862021", "84862022", "84862029"),
    "thermal": ("84862010",),
    "implant": ("84862050",),
    "other": ("84862090",),
    "parts": ("84869099",),  # values only
}
PRIMARY_GROUPS = ("litho", "etch", "deposition")  # the pooled primary series
ALL_848620 = ("litho", "etch", "deposition", "thermal", "implant", "other")
VALUES_ONLY = ("parts",)

SERIES_START = "2019-01"
SEASONAL_SPAN = ("2019-01", "2023-02")  # the moving average is computed on this span
POOL_MONTHS = ("2019-07", "2022-08")  # the residual pool: 38 months
B1 = ("2022-11", "2023-02")  # primary baseline
B12 = ("2022-03", "2023-02")
W2 = ("2023-04", "2023-08")  # primary window
W1 = ("2023-04", "2023-07")
T0 = "2024-01"
QA_PERIODS = (("2024-01", "2024-12"), ("2025-01", "2025-12"))
QL_PERIODS = (("2024-01", "2024-08"), ("2026-01", "2026-08"))
GACC_FROM = "2025-01"  # GACC for the litho lines from 2025-01 on; Comtrade before

BLOCK = 3
BLOCK_SENS = 6  # a reported sensitivity, no power over verdicts
R = 10_000
SEED = 20261023
BAND = (0.025, 0.975)

OUT_SHARE = 0.95
IN_SHARE = 0.05
DRAWS = 1000
CANON_SEED = 1

RANGES = {
    "surge.multiple": (1.0, 1.4, 2.4),
    "surge.delivery_cap": (1.0, 1.6, 2.6),
    "import.pullforward_share": (0.0, 0.15, 0.4),
    "import.pullforward_decay_q": (4.0, 8.0, 16.0),
}

MEASURES = ("counts", "values")
BASELINES = {"B1": B1, "B12": B12}
WINDOWS = {"W2": W2, "W1": W1}
PRIMARY_S = ("counts", "B1", "W2")

RULED_OUT, SUPPORTED, BOTH_WAYS, INCONCLUSIVE, NOT_EXEC = ("RULED OUT", "SUPPORTED", "INCONSISTENT BOTH WAYS", "INCONCLUSIVE", "NOT EXECUTABLE")
FAILS, CONSISTENT, CONFIRMED = "FAILS", "CONSISTENT", "CONFIRMED"


# --- months ----------------------------------------------------------------------------------------------------------------------


def _mi(m: str) -> int:
    return int(m[:4]) * 12 + int(m[5:7]) - 1


def _ms(i: int) -> str:
    return f"{i // 12}-{i % 12 + 1:02d}"


def months(a: str, b: str) -> list[str]:
    """The months a..b inclusive, as 'YYYY-MM'."""
    return [_ms(i) for i in range(_mi(a), _mi(b) + 1)]


def norm_period(x) -> str:
    """'202401', '2024-01', '2024/01', 202401 -> '2024-01'."""
    d = "".join(ch for ch in str(x) if ch.isdigit())
    return f"{d[:4]}-{d[4:6]}"


# --- seasonality and noise (section 2.3) -----------------------------------------------------------------------------------------


def centred_ma(x: np.ndarray) -> np.ndarray:
    """The centred 2x12 moving average; NaN where it is not defined (the first and last six months)."""
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    w = np.r_[0.5, np.ones(11), 0.5] / 12.0
    for t in range(6, len(x) - 6):
        out[t] = float(np.dot(w, x[t - 6 : t + 7]))
    return out


def _ratios(series: pd.Series) -> pd.Series:
    span = months(*SEASONAL_SPAN)
    x = series.reindex(span).to_numpy(float)
    if np.isnan(x).any():
        raise ValueError("missing month in the seasonal span")
    r = pd.Series(x / centred_ma(x), index=span)
    return r.loc[months(*POOL_MONTHS)]


def factors_from_ratios(r: pd.Series) -> np.ndarray:
    """f_m (index 0 = January): the mean ratio of calendar month m, rescaled so the twelve sum to 12."""
    cal = np.array([int(m[5:7]) for m in r.index])
    f = np.array([r.to_numpy()[cal == m].mean() for m in range(1, 13)])
    return f * 12.0 / f.sum()


def seasonal_factors(series: pd.Series) -> np.ndarray:
    """Section 2.3: the twelve seasonal factors of a monthly series (index 'YYYY-MM') estimated on 2019-01..2023-02."""
    return factors_from_ratios(_ratios(series))


def residual_pool(series: pd.Series) -> np.ndarray:
    """Section 2.3: e_t = r_t / f_m(t) - 1 over the pool months 2019-07..2022-08 (38 values)."""
    r = _ratios(series)
    f = factors_from_ratios(r)
    cal = np.array([int(m[5:7]) for m in r.index])
    return r.to_numpy() / f[cal - 1] - 1.0


def adjust(series: pd.Series, f: np.ndarray) -> pd.Series:
    """Y_t = x_t / f_m(t)."""
    cal = np.array([int(m[5:7]) for m in series.index])
    return series / f[cal - 1]


# --- bootstrap (section 3.2) -----------------------------------------------------------------------------------------------------


def layout(periods) -> tuple[int, list[np.ndarray]]:
    """The contiguous calendar span covering `periods` (each (first, last) month), and each period's positions in it. The months
    between periods are in the span and are dropped by the statistic."""
    start = min(_mi(a) for a, _ in periods)
    end = max(_mi(b) for _, b in periods)
    return end - start + 1, [np.arange(_mi(a) - start, _mi(b) - start + 1) for a, b in periods]


def block_bootstrap(pool, length: int, rng, reps: int = R, block: int = BLOCK) -> np.ndarray:
    """Circular moving-block bootstrap: `reps` pseudo-sequences of `length` residuals, each built from blocks of `block` consecutive
    pool values (wrapping round the end) at uniform random starts, concatenated in order and cut to `length`."""
    pool = np.asarray(pool, float)
    n = len(pool)
    nb = -(-length // block)
    starts = rng.integers(0, n, size=(reps, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return pool[idx.reshape(reps, nb * block)[:, :length]]


def null_ratio(E: np.ndarray, num: np.ndarray, den: np.ndarray) -> np.ndarray:
    """S* (or Q*) per replicate: mean over `num` of (1 + e) / mean over `den` of (1 + e) - 1."""
    return (1.0 + E[:, num]).mean(axis=1) / (1.0 + E[:, den]).mean(axis=1) - 1.0


def band(point: float, null: np.ndarray) -> tuple[float, float]:
    """The basic bootstrap 95% interval of a ratio: [(1+point)/(1+q97.5) - 1, (1+point)/(1+q2.5) - 1]."""
    lo_q, hi_q = np.quantile(null, BAND)
    return (1.0 + point) / (1.0 + hi_q) - 1.0, (1.0 + point) / (1.0 + lo_q) - 1.0


def null_draws(pool, den_period, num_period, rng, reps: int = R, block: int = BLOCK) -> np.ndarray:
    """The null statistic for a cell comparing num_period with the earlier den_period (each (first, last)), on one bootstrap of the
    pool: one pseudo-sequence per replicate over the calendar span from den_period's first month to num_period's last."""
    if _mi(den_period[1]) >= _mi(num_period[0]):
        raise ValueError("the denominator period must end before the numerator period begins")
    L, (den, num) = layout([den_period, num_period])
    return null_ratio(block_bootstrap(pool, L, rng, reps, block), num, den)


# --- the corrected noise model (D207, decided before the data were read) -------------------------------------------------------
# The registered band failed the registration's own acceptance test (section 4, test 2: coverage of a known zero between 90% and 99%
# on synthetic series). On white noise it covered about 75%: the pool's residuals are deflated by the fit (a 13-month moving average
# and twelve factors estimated on 38 ratios), and the band leaves out the factors' own error, which enters Ŝ through the adjusted
# baseline and window months. The governing band keeps every registered element (pool, block length, replicates, seed, basic 95%
# interval) and corrects the two omissions: (i) the residuals are rescaled by the first-order degrees-of-freedom factor of the
# procedure (sqrt(38 / trace(A A')), A the linearised map from the months' noise to the pool's residuals, a property of the design
# alone) times the t allowance for a scale estimated on the pool's effective degrees of freedom (dof_parts()); (ii) for S, each
# replicate rebuilds a pseudo series f_m (1 + e*) from 2019-01 to the cell's last month and re-runs the whole estimation (moving
# average, factors, adjustment, Ŝ*); for Q, the pseudo totals carry the seasonal weights f_m. The registered band is still computed
# and reported (lo_reg, hi_reg) with the verdicts it would give, without power.

NOISE = "corrected"  # the governing band (D207); "registered" is reported alongside


def _resid_from_noise(eps: np.ndarray) -> np.ndarray:
    span = months(*SEASONAL_SPAN)
    x = 1.0 + eps
    r = pd.Series(x / centred_ma(x), index=span).loc[months(*POOL_MONTHS)]
    f = factors_from_ratios(r)
    cal = np.array([int(m[5:7]) for m in r.index])
    return r.to_numpy() / f[cal - 1] - 1.0


_DOF: dict = {}


def dof_parts() -> dict:
    """The rescaling of the pool's residuals, a property of the procedure (span, moving average, factors), not of any data. A is the
    Jacobian at zero noise of the map from the 50 months' noise of the seasonal span to the 38 pool residuals, M = A A'.
    - dof: sqrt(38 / trace(M)). Under independent noise of variance s^2, E(sum e^2) = s^2 trace(M): the residuals understate s by it.
    - nu: trace(M)^2 / trace(M^2), the effective degrees of freedom of the variance the pool carries;
    - t: t(0.975, nu) / z(0.975), the usual allowance for a scale estimated on nu degrees of freedom.
    - scale: dof x t, the factor applied to the residuals under the corrected noise model."""
    if not _DOF:
        from scipy import stats

        n = len(months(*SEASONAL_SPAN))
        h = 1e-6
        e0 = _resid_from_noise(np.zeros(n))
        A = np.column_stack([(_resid_from_noise(h * np.eye(n)[j]) - e0) / h for j in range(n)])
        M = A @ A.T
        dof = float(np.sqrt(A.shape[0] / np.trace(M)))
        nu = float(np.trace(M) ** 2 / np.trace(M @ M))
        t = float(stats.t.ppf(BAND[1], nu) / stats.norm.ppf(BAND[1]))
        _DOF.update(dof=dof, nu=nu, t=t, scale=dof * t)
    return dict(_DOF)


def dof_scale() -> float:
    """The factor applied to the pool's residuals under the corrected noise model (dof_parts()['scale'])."""
    return dof_parts()["scale"]


def _ma_rows(X: np.ndarray) -> np.ndarray:
    w = np.r_[0.5, np.ones(11), 0.5] / 12.0
    out = np.full(X.shape, np.nan)
    for t in range(6, X.shape[1] - 6):
        out[:, t] = X[:, t - 6 : t + 7] @ w
    return out


def null_s_full(series: pd.Series, base, win, rng, reps: int = R, block: int = BLOCK) -> np.ndarray:
    """Ŝ* per replicate under the corrected noise model: pseudo series f_m (1 + e*) over 2019-01..the cell's last month, e* a circular
    block bootstrap of the pool rescaled by dof_scale(), and the whole estimation re-run on each."""
    f = seasonal_factors(series)
    e = residual_pool(series) * dof_scale()
    start = _mi(SERIES_START)
    end = max(_mi(win[1]), _mi(base[1]), _mi(SEASONAL_SPAN[1]))
    cal = np.array([(i % 12) + 1 for i in range(start, end + 1)])
    E = block_bootstrap(e, end - start + 1, rng, reps, block)
    Xs = f[cal - 1] * (1.0 + E)
    ns = len(months(*SEASONAL_SPAN))
    r = Xs[:, :ns] / _ma_rows(Xs[:, :ns])
    pool_pos = np.array([_mi(m) - start for m in months(*POOL_MONTHS)])
    rp, pc = r[:, pool_pos], cal[pool_pos]
    F = np.column_stack([rp[:, pc == m].mean(axis=1) for m in range(1, 13)])
    F = F * 12.0 / F.sum(axis=1, keepdims=True)
    Y = Xs / F[:, cal - 1]
    bi = [_mi(m) - start for m in months(*base)]
    wi = [_mi(m) - start for m in months(*win)]
    return Y[:, wi].mean(axis=1) / Y[:, bi].mean(axis=1) - 1.0


def null_q_full(series: pd.Series, periods, rng, reps: int = R, block: int = BLOCK) -> np.ndarray:
    """Q* per replicate under the corrected noise model: the registered layout, the pool rescaled by dof_scale(), and the pseudo
    totals weighted by the seasonal factors (Q compares unadjusted totals)."""
    f = seasonal_factors(series)
    e = residual_pool(series) * dof_scale()
    (e0, e1), (l0, l1) = periods
    L, (den, num) = layout([(e0, e1), (l0, l1)])
    start = _mi(e0)
    cal = np.array([(i % 12) + 1 for i in range(start, start + L)])
    Xs = f[cal - 1] * (1.0 + block_bootstrap(e, L, rng, reps, block))
    return Xs[:, num].sum(axis=1) / Xs[:, den].sum(axis=1) - 1.0


# --- predictions (section 1) -----------------------------------------------------------------------------------------------------


def canonical_draws(params_dir=None, cfg_path=None):
    """(names, X): the canonical run's 1,000 draws, model.core.sample(load_params(params), 1000, seed 1, *sampling_args(toy.yaml))."""
    from model.core import apply_overrides, load_params, sample, sampling_args

    cfg = yaml.safe_load(open(cfg_path or ROOT / "configs" / "toy.yaml"))
    table = apply_overrides(load_params(params_dir or ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return sample(table, DRAWS, CANON_SEED, *sampling_args(cfg))


def _col(X, names, key):
    return np.asarray(X)[:, list(names).index(key)].astype(float)


def surge_k(X, names) -> np.ndarray:
    """k = min(surge.multiple, surge.delivery_cap), as china._groups and bchina._groups take it."""
    return np.minimum(_col(X, names, "surge.multiple"), _col(X, names, "surge.delivery_cap"))


def pf_factor(s, D, t) -> np.ndarray:
    """The pull-forward factor of china._groups and bchina._group_static: 1 - s min(t/D, 1), t in quarters from the reference date
    (s, D per draw; t a vector; draws x len(t))."""
    s, D, t = np.atleast_1d(np.asarray(s, float)), np.atleast_1d(np.asarray(D, float)), np.asarray(t, float)
    return 1.0 - s[:, None] * np.clip(t[None, :] / D[:, None], 0.0, 1.0)


def runoff(X, names, ms, t0: str) -> np.ndarray:
    """(draws x months) the pull-forward factor at the middle of each month of `ms`, t in quarters from the start of month t0."""
    t = (np.array([_mi(m) - _mi(t0) for m in ms]) + 0.5) / 3.0
    return pf_factor(_col(X, names, "import.pullforward_share"), _col(X, names, "import.pullforward_decay_q"), t)


def predict_surge(X, names, periods=None) -> np.ndarray:
    """S = k - 1 per draw: the surge's excess (k - 1) x window x m0 over window x m0, whatever the window (section 1.1)."""
    return surge_k(X, names) - 1.0


def predict_pullforward(X, names, periods) -> np.ndarray:
    """Q per draw for periods ((earlier first, last), (later first, last)), the run-off measured from T0 (section 1.2)."""
    (e0, e1), (l0, l1) = periods
    return runoff(X, names, months(l0, l1), T0).mean(axis=1) / runoff(X, names, months(e0, e1), T0).mean(axis=1) - 1.0


def predict_mechanisms_all(X, names, periods, observable="S") -> np.ndarray:
    """Section 1.3. S: k x pf(window) / pf(baseline) - 1 with the run-off from the start of the baseline; periods = (baseline,
    window). Q: what pullforward predicts."""
    if observable == "Q":
        return predict_pullforward(X, names, periods)
    (b0, b1), (w0, w1) = periods
    pfb = runoff(X, names, months(b0, b1), b0).mean(axis=1)
    pfw = runoff(X, names, months(w0, w1), b0).mean(axis=1)
    return surge_k(X, names) * pfw / pfb - 1.0


# --- cells, verdicts and the default's status (section 3.3, 3.4) -----------------------------------------------------------------

REG_KEYS = ("lo_reg", "hi_reg", "default_in_reg", "above_reg", "inside_reg", "below_reg")


def cell(point, lo, hi, pred=None, n_months=None, reason="", reg=None) -> dict:
    """One cell: the point estimate and band (the governing one), the default inside or not, and the spec's draws above, inside and
    below the band. reg: the registered band (lo, hi), reported without power, with the same counts."""
    if point is None or not np.isfinite(point):
        return dict(
            executable=False,
            point=np.nan,
            lo=np.nan,
            hi=np.nan,
            default_in=None,
            above=None,
            inside=None,
            below=None,
            n_months=n_months,
            reason=reason or "not executable",
            **dict.fromkeys(REG_KEYS),
        )
    c = dict(
        executable=True,
        point=float(point),
        lo=float(lo),
        hi=float(hi),
        default_in=bool(lo <= 0.0 <= hi),
        above=None,
        inside=None,
        below=None,
        n_months=n_months,
        reason=reason,
        **dict.fromkeys(REG_KEYS),
    )
    if pred is not None:
        pred = np.asarray(pred)
        c.update(above=int((pred > hi).sum()), inside=int(((pred >= lo) & (pred <= hi)).sum()), below=int((pred < lo).sum()))
    if reg is not None:
        r = cell(point, reg[0], reg[1], pred)
        c.update(lo_reg=r["lo"], hi_reg=r["hi"], default_in_reg=r["default_in"], above_reg=r["above"], inside_reg=r["inside"], below_reg=r["below"])
    return c


def with_pred(c: dict, pred) -> dict:
    """The same cell scored against another spec's predictions."""
    if not c["executable"]:
        return dict(c)
    return cell(c["point"], c["lo"], c["hi"], pred, c["n_months"], c["reason"], reg=None if c.get("lo_reg") is None else (c["lo_reg"], c["hi_reg"]))


def registered(c: dict) -> dict:
    """The cell as the registered band scores it (for the verdicts reported without power)."""
    if not c["executable"] or c.get("lo_reg") is None:
        return dict(c)
    return dict(c, lo=c["lo_reg"], hi=c["hi_reg"], default_in=c["default_in_reg"], above=c["above_reg"], inside=c["inside_reg"], below=c["below_reg"])


def _need(n=DRAWS, share=OUT_SHARE):
    return int(round(share * n))


def surge_ruled_out(cells: dict, n=DRAWS) -> bool:
    """Every one of the 8 surge cells executable, the default inside the band, and at least 950 of 1,000 draws above it."""
    keys = [(m, b, w) for m in MEASURES for b in BASELINES for w in WINDOWS]
    return all(k in cells and cells[k]["executable"] and cells[k]["default_in"] and cells[k]["above"] >= _need(n) for k in keys)


def q_cells_in_play(qa_executable: bool) -> list:
    """The (measure, quantity) cells the backtest scores."""
    return [(m, q) for m in MEASURES for q in (("Q_A", "Q_L") if qa_executable else ("Q_L",))]


def pullforward_ruled_out(cells: dict, qa_executable: bool, n=DRAWS) -> bool:
    """Every Q cell in play executable, the default consistent (band_lower <= 0), and at least 950 draws below band_lower."""
    keys = q_cells_in_play(qa_executable)
    return all(k in cells and cells[k]["executable"] and cells[k]["lo"] <= 0.0 and cells[k]["below"] >= _need(n) for k in keys)


def default_q_fails(q_cells: dict, qa_executable: bool) -> bool:
    """Whether the default quantity's counts cell is executable and excludes zero from below."""
    k = ("counts", "Q_A" if qa_executable else "Q_L")
    c = q_cells.get(k)
    return bool(c and c["executable"] and c["lo"] > 0.0)


def verdict(spec: str, s_cells: dict, q_cells: dict, qa_executable: bool, n=DRAWS) -> tuple[str, str]:
    """Section 3.3: (verdict, the cells that decide it). s_cells: {(measure, baseline, window): cell} scored on the spec's own
    S predictions; q_cells: {(measure, 'Q_A'|'Q_L'): cell} on its Q predictions. spec: surge, pullforward or mechanisms_all."""
    if spec == "surge":
        if surge_ruled_out(s_cells, n):
            return RULED_OUT, "all 8 S cells: default inside, >= 950 draws above"
        c = s_cells.get(PRIMARY_S)
        if not c or not c["executable"]:
            return NOT_EXEC, "primary S cell not executable"
        if c["lo"] > 0.0:
            if c["inside"] >= _need(n, IN_SHARE):
                return SUPPORTED, f"primary S cell: band_lower {c['lo']:.3f} > 0, {c['inside']} draws inside"
            return BOTH_WAYS, f"primary S cell: band_lower {c['lo']:.3f} > 0, {c['inside']} draws inside (< 50)"
        return INCONCLUSIVE, "primary S cell neither excludes the default nor the spec"
    if spec == "pullforward":
        if default_q_fails(q_cells, qa_executable):
            return INCONCLUSIVE, "the default fails on Q (growth after T0): a run-off is not identifiable"
        if pullforward_ruled_out(q_cells, qa_executable, n):
            return RULED_OUT, "every Q cell in play: default consistent, >= 950 draws below band_lower"
        if not any(q_cells.get(k, {}).get("executable") for k in q_cells_in_play(qa_executable)):
            return NOT_EXEC, "no Q cell executable"
        return INCONCLUSIVE, "the Q conjunction is not met"
    if spec == "mechanisms_all":
        if surge_ruled_out(s_cells, n):
            return RULED_OUT, "surge part: all 8 S cells on its own predictions"
        if not default_q_fails(q_cells, qa_executable) and pullforward_ruled_out(q_cells, qa_executable, n):
            return RULED_OUT, "pull-forward part: every Q cell in play"
        return INCONCLUSIVE, "neither conjunction is met"
    raise ValueError(spec)


def default_status(s_primary: dict, q_primary: dict, ruled_out_on_s: bool, ruled_out_on_q: bool) -> dict:
    """Section 3.4: the default's status per observable on the primary cells. FAILS (with the reason), else CONFIRMED where a spec
    is ruled out on the observable, else CONSISTENT; NOT EXECUTABLE where the primary cell is not."""
    out = {}
    if not s_primary.get("executable"):
        out["S"] = (NOT_EXEC, s_primary.get("reason", ""))
    elif s_primary["lo"] > 0.0:
        out["S"] = (FAILS, "band_lower > 0: imports rose between the allied announcements and their effect; the default has no surge")
    elif s_primary["hi"] < 0.0:
        out["S"] = (FAILS, "band_upper < 0: imports fell before the rules took effect (a chill); no spec predicts it")
    else:
        out["S"] = (CONFIRMED if ruled_out_on_s else CONSISTENT, "band holds 0")
    if not q_primary.get("executable"):
        out["Q"] = (NOT_EXEC, q_primary.get("reason", ""))
    elif q_primary["lo"] > 0.0:
        out["Q"] = (FAILS, "band_lower > 0: imports grew after T0; the constant baseline pace cannot produce growth")
    else:
        out["Q"] = (CONFIRMED if ruled_out_on_q else CONSISTENT, "band_lower <= 0")
    return out


# --- data (section 2) ------------------------------------------------------------------------------------------------------------


def sha256(path) -> str:
    """SHA-256 hex digest of a file, read in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read(path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path, dtype={"hs_code": str, "period": str, "reporter": str, "partner": str, "flow": str, "freq": str})


def _all_lines():
    return sorted({ln for lines in LINES.values() for ln in lines})


def _lines_frame(rows: pd.DataFrame, reported: list, lines) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, counts) by period x line, zero for a line with no row in a reported period, NaN in an unreported one; a count is NaN
    where a line has a value but no machine count."""
    v = rows.pivot_table(index="period", columns="hs_code", values="value_usd", aggfunc="sum").reindex(index=reported, columns=lines)
    q = (
        rows.assign(qty=rows.qty.where(rows.qty_unit.eq("u")))
        .pivot_table(index="period", columns="hs_code", values="qty", aggfunc=lambda s: s.sum(min_count=1))
        .reindex(index=reported, columns=lines)
    )
    has_row = rows.pivot_table(index="period", columns="hs_code", values="value_usd", aggfunc="size").reindex(index=reported, columns=lines)
    v = v.fillna(0.0)
    q = q.where(has_row.notna(), 0.0)  # no row in a reported period: a zero
    return v, q


def _all_partners(d: pd.DataFrame) -> pd.DataFrame:
    """China's imports from all partners: the world rows (WLD) where the table has them, else every partner row (the clean
    tariff-line table carries partner rows only: the query asked for no partner, and Comtrade returned each one)."""
    return d[d.partner == "WLD"] if (d.partner == "WLD").any() else d


def load_comtrade_monthly(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, counts) by month x line: China as reporter, all partners, imports, monthly; unreported months absent."""
    d = _read(path)
    d = _all_partners(d[(d.reporter == "CHN") & (d.flow == "M") & (d.freq == "M")]).copy()
    d["period"] = d.period.map(norm_period)
    reported = sorted(d.period.unique())
    return _lines_frame(d[d.hs_code.astype(str).isin(_all_lines())].assign(hs_code=lambda x: x.hs_code.astype(str)), reported, _all_lines())


def load_comtrade_annual(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, counts) by year ('2024') x line: China as reporter, all partners, imports, annual."""
    d = _read(path)
    d = _all_partners(d[(d.reporter == "CHN") & (d.flow == "M") & (d.freq == "A")]).copy()
    d["period"] = d.period.astype(str).str[:4]
    reported = sorted(d.period.unique())
    return _lines_frame(d[d.hs_code.astype(str).isin(_all_lines())].assign(hs_code=lambda x: x.hs_code.astype(str)), reported, _all_lines())


def load_gacc(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, counts) by month x line from the GACC portal table (rows by partner, summed; a row repeated across export batches
    counted once). Raises if one month x line x partner carries two different figures (the loader cannot choose)."""
    d = _read(path)
    d = d[(d.flow == "M")].copy()
    d["period"] = d.period.map(norm_period)
    d["hs_code"] = d.hs_code.astype(str)
    d = d[~d.partner.astype(str).isin(["WLD", "World", "总值"])]
    key = ["period", "hs_code", "partner"]
    d = d.drop(columns=[c for c in ("batch",) if c in d]).drop_duplicates(subset=key + ["value_usd", "qty", "qty_unit"])
    clash = d[d.duplicated(subset=key, keep=False) & d.hs_code.isin(_all_lines())]
    if len(clash):
        raise ValueError(f"GACC: {len(clash)} rows give two figures for one month x line x partner")
    reported = sorted(d.period.unique())
    return _lines_frame(d[d.hs_code.isin(_all_lines())], reported, _all_lines())


def group_sum(frame: pd.DataFrame, groups) -> pd.Series:
    """The sum of the trade lines in the given groups (NaN where any is missing)."""
    cols = [ln for g in groups for ln in LINES[g]]
    return frame[cols].sum(axis=1, min_count=len(cols)) if len(frame) else pd.Series(dtype=float)


def monthly_series(cm: tuple, gacc: tuple | None, groups, measure: str) -> pd.Series:
    """The monthly series of `groups` (summed) for a measure on SERIES_START..the last month available: Comtrade, with the litho
    lines from GACC from GACC_FROM on. A missing month is NaN."""
    i = 0 if measure == "values" else 1
    out = {}
    cmf = cm[i]
    last = max(list(cmf.index) + (list(gacc[i].index) if gacc is not None else []))
    gf = gacc[i] if gacc is not None else None
    for m in months(SERIES_START, last):
        tot = 0.0
        for g in groups:
            src = gf if (g == "litho" and m >= GACC_FROM and gf is not None) else cmf
            x = src.loc[m, list(LINES[g])].sum(min_count=len(LINES[g])) if m in src.index else np.nan
            tot = tot + x
        out[m] = tot
    return pd.Series(out, dtype=float)


# --- the statistics on data ------------------------------------------------------------------------------------------------------


def _complete(series: pd.Series, ms) -> bool:
    return all(m in series.index and np.isfinite(series[m]) for m in ms)


def _rng(rng):
    """A fresh generator: the seed's, or one with `rng`'s state (so the registered and corrected bands start alike)."""
    if rng is None:
        return np.random.default_rng(SEED)
    g = np.random.default_rng()
    g.bit_generator.state = rng.bit_generator.state
    return g


def s_cell(series: pd.Series, base, win, preds=None, rng=None, reps=R, block=BLOCK) -> dict:
    """The S cell of a series for a baseline and a window: Ŝ on the seasonally adjusted series, its governing band (NOISE) and the
    registered band. Each band's bootstrap starts from the seed (or from `rng`'s state)."""
    span = months(*SEASONAL_SPAN)
    need = span + months(*base) + months(*win)
    n_months = len(months(*base)) + len(months(*win))
    if not _complete(series, need):
        return cell(None, None, None, n_months=n_months, reason="missing month (no imputation)")
    f = seasonal_factors(series)
    Y = adjust(series, f)
    bm, wm = Y.loc[months(*base)].mean(), Y.loc[months(*win)].mean()
    if not bm > 0:
        return cell(None, None, None, n_months=n_months, reason="baseline mean is zero")
    point = wm / bm - 1.0
    reg = band(point, null_draws(residual_pool(series), base, win, _rng(rng), reps, block))
    gov = band(point, null_s_full(series, base, win, _rng(rng), reps, block)) if NOISE == "corrected" else reg
    return cell(point, gov[0], gov[1], preds, n_months, reg=reg)


def q_cell(earlier_total, later_total, series, periods, preds=None, rng=None, reps=R, block=BLOCK, n_months=None, reason="") -> dict:
    """The Q cell: Q̂ = later / earlier - 1 on unadjusted totals, its governing band and the registered band. `series` is the monthly
    series whose residual pool (and seasonal factors) give the noise."""
    if earlier_total is None or later_total is None or not np.isfinite(earlier_total) or not np.isfinite(later_total):
        return cell(None, None, None, n_months=n_months, reason=reason or "missing month or year (no imputation)")
    if series is None or not _complete(series, months(*SEASONAL_SPAN)):
        return cell(None, None, None, n_months=n_months, reason="missing month in the noise series (no imputation)")
    if not earlier_total > 0:
        return cell(None, None, None, n_months=n_months, reason="earlier total is zero")
    point = later_total / earlier_total - 1.0
    reg = band(point, null_draws(residual_pool(series), periods[0], periods[1], _rng(rng), reps, block))
    gov = band(point, null_q_full(series, periods, _rng(rng), reps, block)) if NOISE == "corrected" else reg
    return cell(point, gov[0], gov[1], preds, n_months, reason, reg=reg)


def _period_total(series: pd.Series, period):
    ms = months(*period)
    return float(series.loc[ms].sum()) if _complete(series, ms) else None


def qa_totals(cm, gacc, annual, groups, measure: str) -> tuple:
    """(2024 total, 2025 total, note) for Q_A over `groups` (section 2.2): non-litho groups from the annual file for both years
    where both exist, else 2024 the Comtrade months and 2025 the annual file; litho 2024 the Comtrade months, 2025 the GACC
    months. None where a needed year or month is missing."""
    i = 0 if measure == "values" else 1
    a = annual[i] if annual is not None else pd.DataFrame()
    notes, e, lt = [], 0.0, 0.0
    cms = lambda gs: monthly_series(cm, gacc, gs, measure)  # noqa: E731
    for g in groups:
        if g == "litho":
            s = cms(["litho"])
            e1, l1 = _period_total(s, QA_PERIODS[0]), _period_total(s, QA_PERIODS[1])
            notes.append("litho: 2024 Comtrade months, 2025 GACC months")
        else:
            cols = list(LINES[g])
            has = lambda y: y in a.index and np.isfinite(a.loc[y, cols].sum(min_count=len(cols)))  # noqa: E731,B023
            if has("2025") and has("2024"):
                e1, l1 = float(a.loc["2024", cols].sum()), float(a.loc["2025", cols].sum())
                notes.append(f"{g}: annual file 2024 and 2025")
            elif has("2025"):
                e1, l1 = _period_total(cms([g]), QA_PERIODS[0]), float(a.loc["2025", cols].sum())
                notes.append(f"{g}: 2024 Comtrade months, 2025 annual file")
            else:
                return None, None, f"{g}: no annual 2025"
        if e1 is None or l1 is None:
            return None, None, f"{g}: missing month or year"
        e, lt = e + e1, lt + l1
    return e, lt, "; ".join(notes)


def qa_executable(annual) -> bool:
    """Q_A is executable when the annual file has 2025 for the non-litho primary groups (section 2.2)."""
    if annual is None:
        return False
    a = annual[0]
    return "2025" in a.index and all(np.isfinite(a.loc["2025", list(LINES[g])].sum(min_count=len(LINES[g]))) for g in PRIMARY_GROUPS if g != "litho")


# --- the run ---------------------------------------------------------------------------------------------------------------------


def _row(**kw):
    c = kw.pop("c")
    keys = ("executable", "point", "lo", "hi", "default_in", "above", "inside", "below", "n_months", "reason") + REG_KEYS
    return {**kw, **{k: c.get(k) for k in keys}}


def _complete_span(s: pd.Series):
    return s if _complete(s, months(*SEASONAL_SPAN)) else None


def verdicts(s_cells: dict, q_cells: dict, qa_ok: bool) -> tuple[dict, dict]:
    """(verdicts per spec, the default's status per observable) on the cells as given (section 3.3, 3.4)."""
    v = {spec: verdict(spec, s_cells.get(spec, {}), q_cells, qa_ok) for spec in ("surge", "pullforward", "mechanisms_all")}
    q_primary = q_cells[("counts", "Q_A" if qa_ok else "Q_L")]
    status = default_status(
        s_cells["surge"][PRIMARY_S],
        q_primary,
        ruled_out_on_s=v["surge"][0] == RULED_OUT or (v["mechanisms_all"][0] == RULED_OUT and v["mechanisms_all"][1].startswith("surge")),
        ruled_out_on_q=v["pullforward"][0] == RULED_OUT,
    )
    return v, status


def check_run_draws(names, X, path) -> str:
    """The canonical run's own parameter draws (outputs/draw_parameters.parquet) must equal the sampler's on the four mechanism rows:
    the predictions are on the run's 1,000 draws. Returns the file's SHA-256."""
    d = pd.read_parquet(path)
    for k in RANGES:
        if len(d) != len(X) or not np.allclose(d[k].to_numpy(float), _col(X, names, k), rtol=0, atol=1e-12):
            raise ValueError(f"{path}: {k} differs from the canonical sampler's draws")
    return sha256(path)


def run(monthly_path, gacc_path, annual_path, out_dir, draws=None, reps=R, run_draws=None) -> dict:
    """Run the import backtest on the trade files and write its results."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hashes = {"monthly": sha256(monthly_path), "gacc": sha256(gacc_path), "annual": sha256(annual_path)}
    hash_s = ";".join(f"{k}={v}" for k, v in hashes.items())
    cm, gacc, annual = load_comtrade_monthly(monthly_path), load_gacc(gacc_path), load_comtrade_annual(annual_path)
    names, X = draws if draws is not None else canonical_draws()
    if run_draws is not None:
        hashes["run_draws"] = check_run_draws(names, X, run_draws)
        hash_s = ";".join(f"{k}={v}" for k, v in hashes.items())
    qa_ok = qa_executable(annual)

    series = {m: monthly_series(cm, gacc, PRIMARY_GROUPS, m) for m in MEASURES}
    litho = {m: monthly_series(cm, gacc, ["litho"], m) for m in MEASURES}

    pred_s: dict[str, dict] = {"surge": {}, "mechanisms_all": {}}
    for b, bp in BASELINES.items():
        for w, wp in WINDOWS.items():
            pred_s["surge"][(b, w)] = predict_surge(X, names, (bp, wp))
            pred_s["mechanisms_all"][(b, w)] = predict_mechanisms_all(X, names, (bp, wp))
    pred_q = {"Q_A": predict_pullforward(X, names, QA_PERIODS), "Q_L": predict_pullforward(X, names, QL_PERIODS)}

    rows: list[dict] = []
    s_cells: dict[str, dict] = {"surge": {}, "mechanisms_all": {}}
    q_cells: dict = {}
    for m in MEASURES:
        for b, bp in BASELINES.items():
            for w, wp in WINDOWS.items():
                c = s_cell(series[m], bp, wp, pred_s["surge"][(b, w)], None, reps)
                s_cells["surge"][(m, b, w)] = c
                s_cells["mechanisms_all"][(m, b, w)] = with_pred(c, pred_s["mechanisms_all"][(b, w)])
                for spec in ("surge", "mechanisms_all"):
                    rows.append(_row(observable="S", measure=m, baseline=b, window=w, spec=spec, c=s_cells[spec][(m, b, w)], inputs=hash_s))
        e, lt, note = qa_totals(cm, gacc, annual, PRIMARY_GROUPS, m) if qa_ok else (None, None, "Q_A not executable: no annual 2025")
        q_cells[(m, "Q_A")] = q_cell(e, lt, _complete_span(series[m]), QA_PERIODS, pred_q["Q_A"], None, reps, n_months=24, reason=note)
        q_cells[(m, "Q_L")] = q_cell(
            _period_total(litho[m], QL_PERIODS[0]),
            _period_total(litho[m], QL_PERIODS[1]),
            _complete_span(litho[m]),
            QL_PERIODS,
            pred_q["Q_L"],
            None,
            reps,
            n_months=16,
            reason="litho: 2024 Comtrade months, 2026 GACC months",
        )
        for q in ("Q_A", "Q_L"):
            for spec in ("pullforward", "mechanisms_all"):
                rows.append(
                    _row(
                        observable=q,
                        measure=m,
                        baseline="2024" if q == "Q_A" else "2024-01..08",
                        window="2025" if q == "Q_A" else "2026-01..08",
                        spec=spec,
                        c=q_cells[(m, q)],
                        inputs=hash_s,
                    )
                )
    cells_df = pd.DataFrame(rows)
    cells_df.to_csv(out_dir / "import_backtest_cells.csv", index=False)

    v, status = verdicts(s_cells, q_cells, qa_ok)
    reg_s = {spec: {k: registered(c) for k, c in cs.items()} for spec, cs in s_cells.items()}
    q_mall = {k: registered(with_pred(c, pred_q[k[1]])) for k, c in q_cells.items()}
    v_reg, status_reg = verdicts(reg_s, q_mall, qa_ok)
    vrows = [dict(subject=spec, band="governing (D207)", verdict=a, decided_by=b, inputs=hash_s) for spec, (a, b) in v.items()]
    vrows += [dict(subject=f"default:{obs}", band="governing (D207)", verdict=a, decided_by=b, inputs=hash_s) for obs, (a, b) in status.items()]
    vrows += [dict(subject=spec, band="registered (no power)", verdict=a, decided_by=b, inputs=hash_s) for spec, (a, b) in v_reg.items()]
    vrows += [dict(subject=f"default:{obs}", band="registered (no power)", verdict=a, decided_by=b, inputs=hash_s) for obs, (a, b) in status_reg.items()]
    vrows.append(
        dict(subject="Q_A", band="", verdict="executable" if qa_ok else NOT_EXEC, decided_by="annual 2025 file for etch and deposition", inputs=hash_s)
    )
    d = dof_parts()
    vrows.append(
        dict(
            subject="noise scale",
            band="",
            verdict=f"{d['scale']:.6f}",
            inputs=hash_s,
            decided_by=f"design only (D207): dof {d['dof']:.6f} x t {d['t']:.6f} (nu {d['nu']:.3f})",
        )
    )
    pd.DataFrame(vrows).to_csv(out_dir / "import_backtest_verdicts.csv", index=False)

    sec = secondary(cm, gacc, annual, qa_ok, reps)
    sec.to_csv(out_dir / "import_backtest_secondary.csv", index=False)

    ser = []
    for m in MEASURES:
        s = series[m]
        f = seasonal_factors(s) if _complete(s, months(*SEASONAL_SPAN)) else np.full(12, np.nan)
        for mo, x in s.items():
            ser.append(dict(measure=m, month=mo, pooled=x, factor=f[int(mo[5:7]) - 1], adjusted=x / f[int(mo[5:7]) - 1], litho=litho[m].get(mo, np.nan)))
    pd.DataFrame(ser).to_csv(out_dir / "import_backtest_series.csv", index=False)
    return dict(
        cells=cells_df,
        verdicts=v,
        status=status,
        verdicts_registered=v_reg,
        status_registered=status_reg,
        qa_executable=qa_ok,
        secondary=sec,
        hashes=hashes,
        s_cells=s_cells,
        q_cells=q_cells,
    )


def factor_error(series: pd.Series, base, win, n=1000, seed=SEED) -> tuple[float, float]:
    """The seasonal factors' own error (section 3.5): the ratios of each calendar month resampled with replacement, the factors and
    Ŝ recomputed; the 2.5% and 97.5% points of Ŝ."""
    r = _ratios(series)
    cal = np.array([int(m[5:7]) for m in r.index])
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        rr = r.copy()
        for mth in range(1, 13):
            pos = np.flatnonzero(cal == mth)
            rr.iloc[pos] = r.iloc[rng.choice(pos, len(pos))].to_numpy()
        Y = adjust(series, factors_from_ratios(rr))
        out.append(Y.loc[months(*win)].mean() / Y.loc[months(*base)].mean() - 1.0)
    return tuple(np.quantile(out, BAND))


def secondary(cm, gacc, annual, qa_ok, reps=R) -> pd.DataFrame:
    """Section 3.5: reported, no power over any verdict."""
    rows = []

    def add(analysis, group, measure, c, **kw):
        rows.append(_row(analysis=analysis, group=group, measure=measure, c=c, **kw))

    sets = {g: [g] for g in LINES} | {"all_8486.20": list(ALL_848620), "pooled": list(PRIMARY_GROUPS)}
    for name, gs in sets.items():
        for m in MEASURES:
            if m == "counts" and any(g in VALUES_ONLY for g in gs):
                continue
            s = monthly_series(cm, gacc, gs, m)
            if name != "pooled":
                add("group, S primary (B1/W2)", name, m, s_cell(s, B1, W2, None, None, reps))
                e, lt, note = qa_totals(cm, gacc, annual, gs, m) if qa_ok else (None, None, "no annual 2025")
                add("group, Q_A", name, m, q_cell(e, lt, _complete_span(s), QA_PERIODS, None, None, reps, n_months=24, reason=note))
            if name in ("pooled", "litho"):
                add("US 2023 window 2023-10..11 vs B1", name, m, s_cell(s, B1, ("2023-10", "2023-11"), None, None, reps))
                add("US 2023 window 2023-10..11 vs 2023-09", name, m, s_cell(s, ("2023-09", "2023-09"), ("2023-10", "2023-11"), None, None, reps))
                add("pace after the effect 2023-12..2024-11 vs B1", name, m, s_cell(s, B1, ("2023-12", "2024-11"), None, None, reps))
                add("US 2022 aftermath 2022-11..2023-02 vs 2022-03..09", name, m, s_cell(s, ("2022-03", "2022-09"), B1, None, None, reps))
            if name == "litho":
                add("Dutch 2025 window 2025-02..03 vs 2024-10..2025-01", name, m, s_cell(s, ("2024-10", "2025-01"), ("2025-02", "2025-03"), None, None, reps))
            if name == "pooled":
                for b, bp in BASELINES.items():
                    for w, wp in WINDOWS.items():
                        add(f"block length 6, S {b}/{w}", name, m, s_cell(s, bp, wp, None, None, reps, BLOCK_SENS))
                e, lt, note = qa_totals(cm, gacc, annual, PRIMARY_GROUPS, m) if qa_ok else (None, None, "no annual 2025")
                add("block length 6, Q_A", name, m, q_cell(e, lt, _complete_span(s), QA_PERIODS, None, None, reps, BLOCK_SENS, 24, note))
                if _complete(s, months(*SEASONAL_SPAN) + months(*B1) + months(*W2)):
                    lo, hi = factor_error(s, B1, W2)
                    rows.append(
                        dict(
                            analysis="seasonal factors' error alone, S B1/W2 (2.5%, 97.5% of Ŝ)",
                            group=name,
                            measure=m,
                            executable=True,
                            point=np.nan,
                            lo=lo,
                            hi=hi,
                        )
                    )
            if name == "litho":
                add(
                    "block length 6, Q_L",
                    name,
                    m,
                    q_cell(_period_total(s, QL_PERIODS[0]), _period_total(s, QL_PERIODS[1]), _complete_span(s), QL_PERIODS, None, None, reps, BLOCK_SENS, 16),
                )
    return pd.DataFrame(rows)


def main(argv=None):
    """Command line: run the import backtest."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out_dir")
    ap.add_argument("--monthly", required=True)
    ap.add_argument("--gacc", required=True)
    ap.add_argument("--annual", required=True)
    ap.add_argument("--run-draws", help="the canonical run's outputs/draw_parameters.parquet, checked against the sampler")
    a = ap.parse_args(argv)
    res = run(a.monthly, a.gacc, a.annual, a.out_dir, run_draws=a.run_draws)
    for spec, (v, why) in res["verdicts"].items():
        print(f"{spec}: {v} ({why})")
    for obs, (v, why) in res["status"].items():
        print(f"default on {obs}: {v} ({why})")
    for spec, (v, why) in res["verdicts_registered"].items():
        print(f"[registered band, no power] {spec}: {v} ({why})")


if __name__ == "__main__":
    main()
