"""The headline weighted by both histories, SMIC and YMTC (FIX-063; FIX-068). Secondary: results seen.

Weights the canonical run's headline draws by the likelihood of the two histories that bear on its horizon, as a scored file the
reports read. It is a results-seen reading (D-HC-11 item 3): it never replaces the prior headline, never sets a default and never
enters the gate.

Method:
- the first `--draws` (300) draws of the canonical stream: model.core.sample draws each parameter from its own stream keyed by its
  name, so episode draw i is canonical draw i for every China-side row the replays read (pipeline.validation.episodes). The episode
  configs carry a different copula set on the West, ally and retaliation rows, so those rows differ from the canonical draw's; neither
  replay reads them;
- the SMIC replay (growth of advanced-line output 2023Q4 -> 2025Q4; the stall) and the YMTC replay (year-1 loss, the collapse and the
  dip; held out, D236: output at 2026Q1 (O1) and 2024Q4 (O2) over the start, the domestic share of tools added (O3)), in this one
  process, no pool;
- each two-sided observable's signed residual r = (T(pred) - T(record)) / sqrt(sigma_obs^2 + discrepancy^2), the denominator the
  implausibility uses (episodes.Observable), and the term exp(-r^2 / 2): it reads where the record's central lies, not only its range;
- the likelihood's structure (FIX-068):
  (a) each binary observable (SMIC's stall, YMTC's collapse and dip; "not-observed") multiplies the weight by the indicator that the
      draw does not predict the event, as the episodes score it (a predicted event is ruled out);
  (b) O1 and O2 are one trajectory five quarters apart (their residuals correlate about 0.94 across draws): they enter as one
      bivariate Gaussian term, the records' errors independent (YM-002, YM-003), the model discrepancies correlated RHO_DISC (0.8,
      a stated assumption), so the terms' correlation is RHO_DISC x d1 d2 / (s1 s2) (about 0.53);
  (c) etch.service_loss's high end was cut on the YMTC year-1 record (D056), so the canonical prior already holds that record: the
      rows that use year 1 replay YMTC with etch.service_loss on its range before the cut (calibrated.PRE_YMTC, "the record counted
      once", as the calibrated reading); every other parameter's draw is unchanged (checked here), and the canonical headline under
      the default subsystem fade does not read service_loss, so the alignment holds for what it reads. The years-2-4-only row keeps
      the replay as drawn (it does not use year 1, and its prior holds that record);
- the headline: the run's lead slice (p central, SMIC defect-limited), US holds, no reprioritisation (M, TC), relative delay in
  installed compute at 16 quarters, from runs/<run>/outputs/draws.parquet;
- the weighted median, 5% and 95% (the first sorted draw whose cumulative weight reaches the level), the weighted P(> 3) and the
  effective sample size (sum w)^2 / sum w^2; the median's Monte Carlo error as a 95% bootstrap interval (1,000 resamples of the
  draws with their weights, seed 0).

Limits (stated in the file, column `limits` of the central row): the bootstrap measures Monte Carlo error at n draws only, not the
likelihood's choices; the ESS reads the weights as fixed; the SMIC and YMTC discrepancies, and YMTC's year 1 against years 2-4, are
taken as independent; the discrepancy correlation of O1 and O2 is an assumption (the sensitivity rows give 0 and O2 dropped).

Writes validation/results/history_weighted.csv: one row per weighting (role central: none; SMIC; YMTC years 2-4; both histories; role
sensitivity: both under O1 and O2 independent, O2 dropped, year 1 counted twice, and the rule before FIX-068), with the observables
and terms read, n, ess, median, p05, p95, p_gt3, median_mc_lo / _hi, the shift from the unweighted median of the same draws with its
bootstrap interval (shift_mc_lo / _hi, paired on the same resamples), the draws read, the run, and the label
"secondary (results seen)".

Usage: python -m pipeline.validation.history_weighted --run runs/<id> [--draws 300]
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .episodes import EPISODES, RESULTS

ROOT = Path(__file__).resolve().parents[2]
OUT = RESULTS / "history_weighted.csv"
LEAD_SLICE = "p-central_op-defect"
LABEL = "secondary (results seen)"
SMIC_OBS = ["growth_2325"]
SMIC_BINARY = ["stall"]
YMTC_OBS = ["year1_loss", "out_2026q1", "out_2024q4", "dom_share_added"]
YMTC_BINARY = ["collapse", "dip"]
Y24 = ["out_2026q1", "out_2024q4", "dom_share_added"]
PAIR = ("out_2026q1", "out_2024q4")  # one trajectory at two dates (FIX-068 b)
RHO_DISC = 0.8  # the two dates' model-discrepancy correlation (a stated assumption)
PRE = "pre:"  # columns of the YMTC replay on etch.service_loss's pre-D056 range (FIX-068 c)
BOTH = "both histories (SMIC; YMTC year 1 and years 2-4)"
LIMITS = (
    "the bootstrap measures Monte Carlo error at the draws read, not the likelihood's choices; the ESS reads the weights as fixed; "
    "SMIC's and YMTC's discrepancies, and YMTC's year 1 against years 2-4, are taken as independent; O1 and O2's discrepancy "
    f"correlation {RHO_DISC} is an assumption (sensitivity rows: 0, and O2 dropped); draw alignment holds for the China rows the "
    "replays read"
)


@dataclass(frozen=True)
class Weighting:
    """One history weighting: the observables it reads and its discrepancy settings."""

    label: str
    role: str  # central | sensitivity
    obs: tuple[str, ...] = ()  # two-sided observables
    binary: tuple[str, ...] = ()  # not-observed events
    rho: float | None = RHO_DISC  # O1 / O2 discrepancy correlation where both are read; None: independent terms
    pre_ymtc: bool = True  # the YMTC replay on service_loss's pre-D056 range


_ALL = tuple(SMIC_OBS + YMTC_OBS)
_BIN = tuple(SMIC_BINARY + YMTC_BINARY)
WEIGHTINGS: tuple[Weighting, ...] = (
    Weighting("none (the prior's draws)", "central"),
    Weighting("SMIC growth 2023Q4-25Q4 (and no stall)", "central", tuple(SMIC_OBS), tuple(SMIC_BINARY)),
    Weighting("YMTC years 2-4 (O1-O3; O1 and O2 joint)", "central", tuple(Y24), pre_ymtc=False),
    Weighting(BOTH, "central", _ALL, _BIN),
    Weighting("both, O1 and O2 independent", "sensitivity", _ALL, _BIN, rho=None),
    Weighting("both, O2 dropped", "sensitivity", tuple(k for k in _ALL if k != "out_2024q4"), _BIN),
    Weighting("both, YMTC year 1 counted twice (service_loss as drawn)", "sensitivity", _ALL, _BIN, pre_ymtc=False),
    Weighting("both, the rule before FIX-068 (no binary events, O1 and O2 independent, year 1 counted twice)", "sensitivity", _ALL, rho=None, pre_ymtc=False),
)


def residual(o, pred) -> np.ndarray:
    """The signed residual of each draw's prediction against the record, in units of the record's and the model's error."""
    s = math.sqrt(o.sigma_obs() ** 2 + o.model_discrepancy**2)
    return (o.transform(np.asarray(pred, dtype=float)) - o.transform(o.value)) / s


def weighted_summary(x, w=None) -> dict:
    """n, effective sample size, weighted median / 5% / 95% and P(> 3) of x."""
    x = np.asarray(x, dtype=float)
    w = np.ones(len(x)) if w is None else np.asarray(w, dtype=float)
    i = np.argsort(x, kind="stable")
    c = np.cumsum(w[i]) / w.sum()
    q = lambda f: float(x[i][min(int(np.searchsorted(c, f)), len(x) - 1)])
    return dict(n=len(x), ess=float(w.sum() ** 2 / (w**2).sum()), median=q(0.5), p05=q(0.05), p95=q(0.95), p_gt3=float(w[x > 3].sum() / w.sum()))


def bootstrap_median(x, w=None, reps: int = 1000, seed: int = 0) -> tuple[float, float]:
    """A 95% bootstrap interval for the (weighted) median: the draws resampled with replacement, each keeping its weight (the Monte
    Carlo error of a figure resting on an effective sample of a few dozen draws)."""
    x = np.asarray(x, dtype=float)
    w = np.ones(len(x)) if w is None else np.asarray(w, dtype=float)
    rng = np.random.default_rng(seed)
    meds = [weighted_summary(x[i], w[i])["median"] for i in (rng.integers(0, len(x), len(x)) for _ in range(reps))]
    return float(np.quantile(meds, 0.025)), float(np.quantile(meds, 0.975))


def bootstrap_shift(x, w, reps: int = 1000, seed: int = 0) -> tuple[float, float]:
    """A 95% bootstrap interval for the paired shift, weighted median less unweighted median, on the same resamples."""
    x, w = np.asarray(x, dtype=float), np.asarray(w, dtype=float)
    rng = np.random.default_rng(seed)
    d = [weighted_summary(x[i], w[i])["median"] - weighted_summary(x[i])["median"] for i in (rng.integers(0, len(x), len(x)) for _ in range(reps))]
    return float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))


def simulate(n: int) -> pd.DataFrame:
    """The SMIC and YMTC replays' observables on the first n draws of the canonical stream, one process: YMTC twice, as drawn and with
    etch.service_loss on its pre-D056 range (columns prefixed PRE), the other parameters' draws identical (checked)."""
    from model.core import values

    from .calibrated import PRE_YMTC, _table, draws_for

    cols = {}
    for name, keep in (("smic", SMIC_OBS + SMIC_BINARY), ("ymtc", YMTC_OBS + YMTC_BINARY)):
        ep = EPISODES[name]
        ctx = ep.setup()
        names, X = ep.draws(n)
        rows = [ep.simulate(values(ctx[0], dict(zip(names, X[i]))), ctx) for i in range(n)]
        for k in keep:
            cols[k] = [r[k] for r in rows]
        if name == "ymtc":
            table, cfg, grid = ctx
            pre = _table(True)
            names2, X2 = draws_for(cfg, True, n)
            same = [j for j, c in enumerate(names2) if c not in PRE_YMTC]
            if list(names2) != list(names) or not np.array_equal(X2[:, same], X[:, same]):
                raise SystemExit("the pre-D056 YMTC draws differ from the replay's beyond etch.service_loss")
            rows = [ep.simulate(values(pre, dict(zip(names2, X2[i]))), (pre, cfg, grid)) for i in range(n)]
            for k in keep:
                cols[PRE + k] = [r[k] for r in rows]
    return pd.DataFrame(cols).rename_axis("draw")


def headline(run_dir: Path, n: int) -> np.ndarray:
    """The run's lead-slice headline per draw (M, TC, relative_installed, 16 q), draws 0 to n-1."""
    d = pd.read_parquet(
        run_dir / "outputs" / "draws.parquet",
        columns=["slice", "draw", "allied", "retaliation", "series", "q_since_cut", "value"],
        filters=[("series", "==", "relative_installed"), ("q_since_cut", "==", 16), ("allied", "==", "M"), ("retaliation", "==", "TC")],
    )
    d = d[d.slice == LEAD_SLICE].set_index("draw").sort_index().value
    if len(d) < n or not (d.index[:n] == np.arange(n)).all():
        raise SystemExit(f"{run_dir}: the lead slice lacks draws 0..{n - 1}")
    return d.iloc[:n].to_numpy(dtype=float)


def pair_rho(rho_disc: float = RHO_DISC) -> float:
    """The O1 / O2 terms' correlation implied by a discrepancy correlation (the records' errors independent)."""
    o = {x.name: x for x in EPISODES["ymtc"].held_out}
    a, b = (o[k] for k in PAIR)
    sd = lambda x: math.sqrt(x.sigma_obs() ** 2 + x.model_discrepancy**2)
    return rho_disc * a.model_discrepancy * b.model_discrepancy / (sd(a) * sd(b))


def weights(obs: pd.DataFrame, w: Weighting) -> np.ndarray | None:
    """A weighting's per-draw likelihood (at most 1); None for the prior's draws."""
    if not w.obs and not w.binary:
        return None
    o = {x.name: x for x in EPISODES["smic"].observables + EPISODES["ymtc"].observables + EPISODES["ymtc"].held_out}
    col = lambda k: PRE + k if w.pre_ymtc and k not in SMIC_OBS + SMIC_BINARY and PRE + k in obs.columns else k
    r = {k: residual(o[k], obs[col(k)]) for k in w.obs}
    q = np.zeros(len(obs))
    keys = list(w.obs)
    if w.rho is not None and set(PAIR) <= set(keys):
        rho = pair_rho(w.rho)
        x, y = r[PAIR[0]], r[PAIR[1]]
        q = q + (x**2 - 2 * rho * x * y + y**2) / (1 - rho**2)
        keys = [k for k in keys if k not in PAIR]
    for k in keys:
        q = q + r[k] ** 2
    like = np.exp(-0.5 * q)
    for k in w.binary:
        like = like * (np.asarray(obs[col(k)], dtype=float) <= 0.5)
    return np.asarray(like, dtype=float)


def terms(wt: Weighting) -> str:
    """What a weighting reads, in words, for the file."""
    rho = wt.rho
    out = " ".join(wt.obs) + (" | not observed: " + " ".join(wt.binary) if wt.binary else "")
    if rho is not None and set(PAIR) <= set(wt.obs):
        out += f"; O1 and O2 joint (discrepancy correlation {rho:g}, terms {pair_rho(rho):.2f})"
    if "year1_loss" in wt.obs:
        out += "; YMTC on service_loss's pre-D056 range" if wt.pre_ymtc else "; YMTC as drawn (year 1 counted twice)"
    return out


def table(obs: pd.DataFrame, h: np.ndarray, run: str) -> pd.DataFrame:
    """The headline's weighted median and shift under each weighting, with bootstrap intervals."""
    rows = []
    for wt in WEIGHTINGS:
        w = weights(obs, wt)
        if w is not None and w.sum() <= 0:
            raise SystemExit(f"{wt.label}: every draw has zero weight")
        lo, hi = bootstrap_median(h, w)
        s = weighted_summary(h, w)
        slo, shi = bootstrap_shift(h, w) if w is not None else (0.0, 0.0)
        rows.append(
            dict(
                weighting=wt.label,
                role=wt.role,
                observables=terms(wt),
                **s,
                median_mc_lo=lo,
                median_mc_hi=hi,
                shift=s["median"] - weighted_summary(h)["median"],
                shift_mc_lo=slo,
                shift_mc_hi=shi,
                draws=len(h),
                run=run,
                status=LABEL,
                limits=LIMITS if wt.label == BOTH else "",
            )
        )
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    """Command line: the history-weighted headline table."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, help="the canonical run's folder, runs/<id>")
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    run_dir = Path(a.run) if Path(a.run).is_absolute() else ROOT / a.run
    h = headline(run_dir, a.draws)
    t = table(simulate(a.draws), h, run_dir.name)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(a.out, index=False, float_format="%.4f")
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 60):
        print(t.drop(columns=["limits", "status", "run"]).to_string(index=False))


if __name__ == "__main__":
    main()
