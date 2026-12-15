"""The calibrated reading of the headline, beside the prior (D-HC-16; D214; analysis_plan.yaml calibration).

The prior headline leads. This module weights the canonical draws by the YMTC episode's likelihood projected on the china_soften
common factor alone and prints the result beside the prior, never in its place:
- likelihood per episode draw: the year-1 loss (Gaussian, 0.10, sd sqrt(0.025^2 + 0.03^2)) times the graded dip (a one-sided
  Gaussian on the shortfall of the lowest quarterly output below its start, sd sqrt(0.02^2 + 0.02^2)); no implausibility cut;
- weights: a fractional logistic fit of that likelihood on sample.china_soften.factor, w(f) = expit(a + b f), read at each
  canonical draw's factor (factor only: no member is selected, no range changes);
- the record counted once: etch.service_loss's high end (0.6) was cut on the YMTC record (D056), so the episode draws it on its range
  before that cut (0.05 | 0.3 | 0.95); the canonical draws keep their ranges, and the specs whose headline reads service_loss (the
  single-multiplier fade) are flagged;
- per spec: every robustness spec under every bottleneck rule replays the episode with the spec applied to configs/ymtc.yaml (its own
  variant of that name where it has one, else configs/toy.yaml's), on the same draws, and gets its own weights.

The promotion test (calibration.promotion): the calibrated reading may lead only if it scores better than the prior on data not seen
on 2026-10-23, the 2027 forecasts and any logic or HBM episode recorded later. calibration_promotion.csv holds the items and the
cumulative verdict; nothing here changes the lead without it, and a change of lead is itself a deviation.

Writes validation/results/headline_calibrated.csv (the prior and calibrated cells side by side, the ESS, the sensitivity),
calibration_weights.csv (each spec's fit), calibration_promotion.csv, and calibration_ymtc_replays.parquet (the replays).

The replays run on the batch engine (one batch of draws per spec and bottleneck rule; China block only, the West runs nothing reads
left out), draw by draw where the batch twin does not run the configuration; the workflow writes them first (rule ymtc_replays,
--replays-only) and the rule calibrated reads them back (--replays).

Usage: python -m pipeline.validation.calibrated [--run runs/<id>] [--workers 8] [--replays <parquet> | --replays-only]
"""

from __future__ import annotations

import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import spearmanr

from pipeline.runs.roles import current

from .calibrate import crps_weighted
from .episodes import EPISODES

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"
PLAN = ROOT / "analysis_plan" / "analysis_plan.yaml"
FACTOR = "sample.china_soften.factor"
REGISTERED = "2026-10-23"  # D214: data recorded after this date are unseen
PRE_YMTC = {"etch.service_loss": "0.95"}  # the high end before D056 cut it on the YMTC record
Q_H1 = (8, 16, 28)
Q_CLAIM = 16
YEAR1 = (0.10, math.sqrt(0.025**2 + 0.03**2))


@dataclass(frozen=True)
class Grading:
    """How the episode's record becomes a per-draw likelihood. The registered reading is CENTRAL; the others are sensitivity."""

    label: str
    dip_edge: float = 1.0
    dip_sd: float = math.sqrt(0.02**2 + 0.02**2)
    dip: bool = True
    nroy: bool = False  # the 3-sigma indicator history matching uses (binary dip at 0.98)
    smoother: str = "logistic"  # logistic | deciles
    pre_ymtc: bool = True  # etch.service_loss on its range before D056 (False: as drawn, the record counted twice)


CENTRAL = Grading("registered")  # graded dip (edge 1, sd 0.028), factor logistic, the record counted once
SENSITIVITY = (
    Grading("dip edge 0.98", dip_edge=0.98),
    Grading("dip sd 0.014", dip_sd=0.014),
    Grading("dip sd 0.056", dip_sd=0.056),
    Grading("no dip (year-1 loss alone)", dip=False),
    Grading("3-sigma NROY indicator", nroy=True),
    Grading("etch.service_loss as drawn (record counted twice)", pre_ymtc=False),
    Grading("smoother: factor deciles", smoother="deciles"),
)


# ---- likelihood and weights ----------------------------------------------------------------------------------------------------


def likelihood(year1_loss, min_vs_start, g: Grading = CENTRAL) -> np.ndarray:
    """Per-draw likelihood of the YMTC record, at most 1."""
    y, m = np.asarray(year1_loss, dtype=float), np.asarray(min_vs_start, dtype=float)
    z1 = (y - YEAR1[0]) / YEAR1[1]
    if g.nroy:
        return ((np.abs(z1) < 3) & (m >= 0.5) & (m >= 0.98)).astype(float)
    like = np.exp(-0.5 * z1**2)
    if g.dip:
        like = like * np.exp(-0.5 * (np.maximum(0.0, g.dip_edge - m) / g.dip_sd) ** 2)
    return like


def fit_logistic(f: np.ndarray, like: np.ndarray) -> tuple[float, float]:
    """(a, b) of the fractional logistic E[like | f] = expit(a + b f): the quasi-binomial maximum (Papke-Wooldridge)."""
    f, like = np.asarray(f, dtype=float), np.clip(np.asarray(like, dtype=float), 0.0, 1.0)
    X = np.column_stack([np.ones_like(f), f])

    def nll(beta):
        z = X @ beta
        return float(np.sum(np.logaddexp(0, z) - like * z)), X.T @ (expit(z) - like)

    res = minimize(nll, np.zeros(2), jac=True, method="BFGS", options=dict(gtol=1e-10, maxiter=500))
    return float(res.x[0]), float(res.x[1])


def factor_weights(f_episode, like, f_target, smoother: str = "logistic") -> tuple[np.ndarray, dict]:
    """Weights at the target draws' factor values, from the episode's likelihood smoothed over the factor."""
    f_episode, f_target = np.asarray(f_episode, dtype=float), np.asarray(f_target, dtype=float)
    if smoother == "deciles":
        edges = np.quantile(f_episode, np.linspace(0, 1, 11))
        bin_of = lambda x: np.clip(np.searchsorted(edges, x, side="right") - 1, 0, 9)
        means = np.array([np.mean(like[bin_of(f_episode) == k]) for k in range(10)])
        return means[bin_of(f_target)], dict(intercept=np.nan, slope=np.nan)
    a, b = fit_logistic(f_episode, like)
    return expit(a + b * f_target), dict(intercept=a, slope=b)


def ess(w) -> float:
    """Effective sample size of a set of weights."""
    w = np.asarray(w, dtype=float)
    return float(w.sum() ** 2 / np.sum(w**2))


def wquantile(x, w, q) -> float:
    """Weighted quantile that is numpy's linear (type 7) quantile when the weights are equal: positions (S_i - w_i) / (S_n - w_n)."""
    x, w = np.asarray(x, dtype=float), np.asarray(w, dtype=float)
    o = np.argsort(x, kind="stable")
    x, w = x[o], w[o]
    s = np.cumsum(w)
    pos = (s - w) / (s[-1] - w[-1])
    return float(np.interp(q, pos, x))


def wshare(event, w) -> float:
    """The weighted share of draws where the event holds."""
    w = np.asarray(w, dtype=float)
    return float(np.sum(w * np.asarray(event, dtype=float)) / w.sum())


# ---- the episode replayed under each spec ----------------------------------------------------------------------------------------


def spec_cfg(ymtc_cfg: dict, toy_cfg: dict, spec: str, bottleneck: str | None) -> dict:
    """configs/ymtc.yaml under a robustness spec: its own variant of that name where it has one, else configs/toy.yaml's."""
    v = {} if spec == "default" else (ymtc_cfg.get("variants") or {}).get(spec, toy_cfg["variants"][spec])
    model = dict(ymtc_cfg["model"], **v)
    if bottleneck:
        model["bottleneck_mode"] = bottleneck
    return dict(ymtc_cfg, model=model)


def reads_service_loss(toy_cfg: dict, spec: str) -> bool:
    """Whether the canonical headline reads the service_loss rows under a spec (the single-multiplier fade under service decay)."""
    m = dict(toy_cfg["model"], **({} if spec == "default" else toy_cfg["variants"][spec]))
    return m.get("service_mode") == "decay" and m.get("service_fade", "single") == "single"


_W: dict = {}


def _table(pre_ymtc: bool):
    if pre_ymtc not in _W:
        from model.core import apply_overrides, load_params

        cfg = yaml.safe_load(open(ROOT / EPISODES["ymtc"].config))
        dirs = cfg["params_dir"] if isinstance(cfg["params_dir"], list) else [cfg["params_dir"]]
        table = apply_overrides(load_params([ROOT / d for d in dirs]), cfg.get("overrides")).copy()
        if pre_ymtc:
            for name, high in PRE_YMTC.items():
                table.loc[name, "value_high"] = high
        _W[pre_ymtc] = table
    return _W[pre_ymtc]


def draws_for(cfg: dict, pre_ymtc: bool, n: int):
    """Parameter draws for a config (cached by its sampling settings)."""
    from model.core import sample, sampling_args

    key = (
        "X",
        pre_ymtc,
        sampling_args(cfg)[0],
        tuple(sorted(sampling_args(cfg)[4].items())),
        sampling_args(cfg)[5],
        sampling_args(cfg)[6],
        n,
    )  # [6]: the cut-start floor (D-RS-CUTSTART-01b (e))
    if key not in _W:
        _W[key] = sample(_table(pre_ymtc), n, cfg["stochastic"]["seed"], *sampling_args(cfg))
    return _W[key]


COLS = ["draw", "factor", "year1_loss", "min_vs_start"]


def _replay_per_draw(spec, bottleneck, pre_ymtc, n) -> pd.DataFrame:
    """The replay draw by draw (EPISODES['ymtc'].simulate on each draw): the path for a configuration the batch engine does not run."""
    from model.core import make_grid, values

    ymtc = yaml.safe_load(open(ROOT / EPISODES["ymtc"].config))
    toy = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    cfg = spec_cfg(ymtc, toy, spec, bottleneck)
    table = _table(pre_ymtc)
    names, X = draws_for(cfg, pre_ymtc, n)
    ctx = (table, cfg, make_grid(cfg["horizon"]))
    fi = names.index(FACTOR)
    rows, status = [], "ok"
    try:
        for i in range(n):
            r = EPISODES["ymtc"].simulate(values(table, dict(zip(names, X[i]))), ctx)
            rows.append(dict(draw=i, factor=float(X[i, fi]), year1_loss=r["year1_loss"], min_vs_start=r["min_vs_start"]))
    except Exception as e:  # the spec cannot be applied to the episode: the default's weights, flagged
        rows, status = [], f"replay failed: {type(e).__name__}: {e}"[:200]
    d = pd.DataFrame(rows, columns=COLS)
    return d.assign(spec=spec, bottleneck_mode=bottleneck, pre_ymtc=pre_ymtc, status=status)


def _replay_batch(spec, bottleneck, pre_ymtc, n) -> pd.DataFrame | None:
    """The replay on every draw at once: one values_batch, the China batch twin for the baseline, the no-cut scenario and US_only
    (as scenarios.run_scenarios runs them for EPISODES['ymtc'].simulate), and the same expressions elementwise; the West runs are left
    out (nothing here reads them). None where the batch twin does not run the configuration or the batch run raises: the caller then
    replays draw by draw."""
    from model import bseries
    from model.batch import values_batch
    from model.core import make_grid
    from model.scenarios import scenario_cuts

    ymtc = yaml.safe_load(open(ROOT / EPISODES["ymtc"].config))
    toy = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    cfg = spec_cfg(ymtc, toy, spec, bottleneck)
    bchina = bseries._module("bchina")
    cuts = scenario_cuts(cfg)
    c0, cus = cuts["0"][0], cuts["US_only"][0]
    if bchina is None or not all(bchina.supports(cfg, c) for c in (None, c0, cus)):
        return None
    table = _table(pre_ymtc)
    names, X = draws_for(cfg, pre_ymtc, n)
    grid = make_grid(cfg["horizon"])
    try:
        P = values_batch(table, names, X)
        base_z = bseries._china(P, cfg, grid)
        zero, us = bseries._china(P, cfg, grid, c0, base_z), bseries._china(P, cfg, grid, cus, base_z)
        qs = grid.quarter_steps
        base, out = np.asarray(zero["chip_rate"])[:, qs], np.asarray(us["chip_rate"])[:, qs]
        vs_base, vs_start = out / np.maximum(base, 1e-12), out / np.maximum(base[:, :1], 1e-12)
        y1, low = 1 - vs_base[:, 4], vs_start.min(axis=1)
    except Exception:  # the per-draw path decides (and words) a failure
        return None
    d = pd.DataFrame(
        {
            "draw": np.arange(n, dtype=np.int64),
            "factor": X[:, names.index(FACTOR)].astype(float),
            "year1_loss": y1.astype(float),
            "min_vs_start": low.astype(float),
        },
        columns=COLS,
    )
    return d.assign(spec=spec, bottleneck_mode=bottleneck, pre_ymtc=pre_ymtc, status="ok")


def _replay(args) -> pd.DataFrame:
    spec, bottleneck, pre_ymtc, n = args
    d = _replay_batch(spec, bottleneck, pre_ymtc, n)
    return _replay_per_draw(spec, bottleneck, pre_ymtc, n) if d is None else d


def replays(combos: list[tuple[str, str]], n: int, workers: int) -> pd.DataFrame:
    """Replay the YMTC episode for each (spec, block) combination and the default, in parallel."""
    tasks = [(s, b, True, n) for s, b in combos] + [("default", combos[0][1], False, n)]
    with ProcessPoolExecutor(workers) as ex:
        return pd.concat(list(ex.map(_replay, tasks)), ignore_index=True)


def combos_of(pl: dict) -> list[tuple[str, str]]:
    """Every robustness spec under every bottleneck rule (analysis_plan.yaml robustness_rule), bottleneck-major."""
    specs, bottlenecks = pl["robustness_rule"]["specs"], pl["robustness_rule"]["bottleneck_rules"]
    return [(s, b) for b in bottlenecks for s in specs]


# ---- tables ----------------------------------------------------------------------------------------------------------------------


def plan() -> dict:
    """The analysis plan (YAML) as a dict."""
    return yaml.safe_load(PLAN.read_text())


def h1_rows(draws: pd.DataFrame, w_of_draw: np.ndarray, pairs, label: str) -> list[dict]:
    """H1's pairs at 8, 16 and 28 quarters (lead slice): prior and calibrated quantiles side by side."""
    rows = []
    d = draws[(draws.series == "relative_installed") & draws.q_since_cut.isin(Q_H1)]
    for a, r in pairs:
        for k in Q_H1:
            g = d[(d.allied == a) & (d.retaliation == r) & (d.q_since_cut == k)].sort_values("draw")
            if g.empty:
                continue
            x, w = g.value.to_numpy(), w_of_draw[g.draw.to_numpy()]
            for stat, qq in (("p05", 0.05), ("p50", 0.5), ("p95", 0.95)):
                rows.append(
                    dict(
                        section="H1",
                        weighting=label,
                        spec="default",
                        bottleneck_mode="min",
                        allied=a,
                        retaliation=r,
                        q_since_cut=k,
                        statistic=stat,
                        threshold_months=np.nan,
                        prior=float(np.quantile(x, qq)),
                        calibrated=wquantile(x, w, qq),
                        calibrated_se=np.nan,
                        ess=ess(w),
                    )
                )
    return rows


def claim_rows(rd: pd.DataFrame, weights: dict, pairs, thresholds, tol: float, label: str, section: str = "claim") -> list[dict]:
    """The claim_assertion shares at 16 quarters per spec and bottleneck rule, prior and calibrated."""
    from model import ties

    rows = []
    for (b, s), g in rd.groupby(["bottleneck_mode", "spec"], sort=False):
        g = g.sort_values("draw")
        w = weights[(s, b)][g.draw.to_numpy()]
        e = ess(w)
        for a, r in pairs:
            x = g[f"{a}|{r}|installed|{Q_CLAIM}"].to_numpy()
            for m in thresholds:
                hold = ties.gt(x, m, tol)
                p0, p1 = float(np.mean(hold)), wshare(hold, w)
                rows.append(
                    dict(
                        section=section,
                        weighting=label,
                        spec=s,
                        bottleneck_mode=b,
                        allied=a,
                        retaliation=r,
                        q_since_cut=Q_CLAIM,
                        statistic="share",
                        threshold_months=m,
                        prior=p0,
                        calibrated=p1,
                        calibrated_se=math.sqrt(p1 * (1 - p1) / e),
                        ess=e,
                    )
                )
    return rows


def claim_min_rows(claims: pd.DataFrame, robust: float) -> list[dict]:
    """The smallest share over every spec and bottleneck rule (the robustness rule's reading) and which spec gives it."""
    rows = []
    for (a, r, m), g in claims.groupby(["allied", "retaliation", "threshold_months"], sort=False):
        i0, i1 = g.prior.idxmin(), g.calibrated.idxmin()
        rows.append(
            dict(
                section="claim_min",
                weighting=g.weighting.iloc[0],
                spec=f"{g.spec[i0]} | {g.spec[i1]}",
                bottleneck_mode=f"{g.bottleneck_mode[i0]} | {g.bottleneck_mode[i1]}",
                allied=a,
                retaliation=r,
                q_since_cut=Q_CLAIM,
                statistic=f"min share (>= {robust} robust)",
                threshold_months=m,
                prior=float(g.prior.min()),
                calibrated=float(g.calibrated.min()),
                calibrated_se=float(g.calibrated_se[i1]),
                ess=float(g.ess[i1]),
            )
        )
    return rows


# ---- promotion (analysis_plan.yaml calibration.promotion) ------------------------------------------------------------------------

TIE = 0.01
INFORMATIVE = 0.1


def item(name: str, rule: str, s_prior: float | None, s_cal: float | None, rho: float, source: str) -> dict:
    """One promotion item: its scores, whether it is informative, and its outcome (win, loss, tie; pending when unscored)."""
    informative = bool(abs(rho) >= INFORMATIVE)
    if s_prior is None or s_cal is None:
        outcome, skill = "pending", np.nan
    else:
        skill = 1 - s_cal / s_prior if s_prior > 0 else (0.0 if s_cal == 0 else -np.inf)
        outcome = "tie" if not informative or abs(skill) <= TIE else ("win" if skill > 0 else "loss")
    return dict(
        item=name,
        source=source,
        rule=rule,
        spearman_with_factor=rho,
        informative=informative,
        score_prior=np.nan if s_prior is None else s_prior,
        score_calibrated=np.nan if s_cal is None else s_cal,
        relative_skill=skill,
        outcome=outcome,
    )


def verdict(items: list[dict]) -> dict:
    """The cumulative verdict: promote only on at least one scored informative item, more wins than losses and a mean skill above 0."""
    scored = [i for i in items if i["outcome"] != "pending" and i["informative"]]
    wins = sum(i["outcome"] == "win" for i in scored)
    losses = sum(i["outcome"] == "loss" for i in scored)
    mean_skill = float(np.mean([i["relative_skill"] for i in scored])) if scored else np.nan
    promote = bool(scored) and wins > losses and mean_skill > 0
    why = (
        "no informative item scored yet"
        if not scored
        else "more wins than losses and a positive mean skill"
        if promote
        else "as many wins as losses"
        if wins == losses
        else "the count and the mean skill disagree"
        if (wins > losses) != (mean_skill > 0)
        else "the prior scores better"
    )
    return dict(lead="calibrated" if promote else "prior", informative_scored=len(scored), wins=wins, losses=losses, mean_skill=mean_skill, reason=why)


def forecast_items(w_of_draw: np.ndarray, factor: np.ndarray) -> list[dict]:
    """The 2027 forecasts: the registered ensemble against the same ensemble weighted draw by draw."""
    from .score_forecasts import crps_ensemble, log_score

    doc = yaml.safe_load((ROOT / "validation" / "forecasts.yaml").read_text())
    ens = pd.read_csv(ROOT / "validation" / "forecast_ensembles.csv")
    if len(ens) != len(w_of_draw):
        raise SystemExit(f"forecast ensemble has {len(ens)} draws, the weights {len(w_of_draw)}")
    out = []
    for f in doc["forecasts"]:
        if f["id"] not in ens:
            continue  # a fixed probability (F6): not an ensemble, not scored here
        x = ens[f["id"]].to_numpy(dtype=float)
        rho = float(spearmanr(x, factor).statistic) if np.ptp(x) > 0 else 0.0
        r = (doc.get("resolutions") or {}).get(f["id"]) or {}
        s0 = s1 = None
        rule = "CRPS" if f["kind"] == "continuous" else "log score"
        if r.get("observed") is not None and r.get("condition_held") is not False:
            if f["kind"] == "continuous":
                y = float(r["observed"])
                s0, s1 = crps_ensemble(x, y), crps_weighted(x, w_of_draw, y)
            else:
                o = bool(r["observed"])
                s0, s1 = log_score(float(np.mean(x)), o), log_score(wshare(x, w_of_draw), o)
        out.append(item(f["id"], rule, s0, s1, rho, f"validation/forecasts.yaml ({f['resolution_date']})"))
    return out


def episode_items(w_of) -> list[dict]:
    """Episodes on logic or HBM recorded after the registration, scored on the same draws by their observables."""
    from .calibrate import load, score

    out = []
    data = load()
    for name, ep in EPISODES.items():
        if ep.chain not in ("logic", "hbm") or not ep.recorded or ep.recorded <= REGISTERED or name not in data:
            continue
        pred, drw = data[name]
        f = drw[FACTOR].to_numpy()
        w = w_of(f)
        prior, cal = score(name, pred, np.ones(len(pred))), score(name, pred, w)
        for p0, p1, o in zip(prior, cal, ep.observables):
            rho = float(spearmanr(pred[o.name], f).statistic) if np.ptp(pred[o.name]) > 0 else 0.0
            out.append(item(f"{name}: {o.name}", p0["rule"], p0["value"], p1["value"], rho, f"episode {name} (recorded {ep.recorded})"))
    return out


# ---- main ------------------------------------------------------------------------------------------------------------------------


def main() -> None:
    """Command line: the calibrated reading of the canonical run."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="", help="the canonical run (default: the registry's current canonical run)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--replays", default="", help="reuse a replay parquet (calibration_ymtc_replays.parquet) instead of replaying")
    ap.add_argument(
        "--replays-only",
        action="store_true",
        help="replay every spec and write calibration_ymtc_replays.parquet, nothing else "
        "(workflow rule ymtc_replays; the rule calibrated then reads it with --replays)",
    )
    a = ap.parse_args()
    pl, toy = plan(), yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    n = int(pl["definitions"]["draws"])
    bottlenecks = pl["robustness_rule"]["bottleneck_rules"]
    combos = combos_of(pl)
    out_rp = RESULTS / "calibration_ymtc_replays.parquet"
    if a.replays_only:
        RESULTS.mkdir(parents=True, exist_ok=True)
        replays(combos, n, a.workers).to_parquet(out_rp, index=False)
        return
    run = Path(a.run or ROOT / "runs" / current("canonical"))
    dec = pl["decisions"]["claim_assertion"]
    pairs_claim, thresholds = [tuple(p) for p in dec["pairs"]], dec["thresholds_months"]
    pairs_h1 = [tuple(p) for p in next(c for c in pl["claims"] if c["id"] == "H1")["pairs"]]
    robust = float(pl["robustness_rule"]["robust_share"])

    rp = pd.read_parquet(a.replays) if a.replays else replays(combos, n, a.workers)
    RESULTS.mkdir(parents=True, exist_ok=True)
    if not a.replays or Path(a.replays).resolve() != out_rp.resolve():  # the file read is not written over (the rule's input)
        rp.to_parquet(out_rp, index=False)
    canon_f = pd.read_parquet(run / "outputs" / "draw_parameters.parquet", columns=["draw", FACTOR]).sort_values("draw")[FACTOR].to_numpy()
    base = rp[(rp.spec == "default") & (rp.bottleneck_mode == bottlenecks[0]) & rp.pre_ymtc].sort_values("draw")
    gap = float(np.max(np.abs(base.factor.to_numpy() - canon_f)))
    if gap > 1e-12:
        raise SystemExit(f"the episode's factor draws differ from the canonical run's (largest gap {gap:.3g}): not the same draws")

    def weights_for(d: pd.DataFrame, g: Grading) -> tuple[np.ndarray, dict]:
        d = d.sort_values("draw")
        return factor_weights(d.factor.to_numpy(), likelihood(d.year1_loss, d.min_vs_start, g), canon_f, g.smoother)

    # each spec's weights (registered grading); a failed replay takes the default's
    weights, fits = {}, []
    w_def, fit_def = weights_for(base, CENTRAL)
    for s, b in combos:
        d = rp[(rp.spec == s) & (rp.bottleneck_mode == b) & rp.pre_ymtc]
        status = d.status.iloc[0] if len(d) else "missing"
        if status == "ok":
            w, fit = weights_for(d, CENTRAL)
            same = d.sort_values("draw")[["year1_loss", "min_vs_start"]].to_numpy()
            changed = not np.allclose(same, base[["year1_loss", "min_vs_start"]].to_numpy(), rtol=0, atol=1e-12)
        else:
            w, fit, changed = w_def, fit_def, False
        weights[(s, b)] = w
        fits.append(
            dict(
                spec=s,
                bottleneck_mode=b,
                replay=status,
                episode_changed=changed,
                reads_service_loss=reads_service_loss(toy, s),
                **fit,
                ess=ess(w),
                factor_mean_prior=float(np.mean(canon_f)),
                factor_mean_weighted=wshare(canon_f, w),
            )
        )
    fits = pd.DataFrame(fits)
    fits.to_csv(RESULTS / "calibration_weights.csv", index=False, float_format="%.6g")

    draws = pd.read_parquet(run / "outputs" / "draws.parquet", filters=[("series", "==", "relative_installed"), ("q_since_cut", "in", list(Q_H1))])
    cols = ["draw", "spec", "bottleneck_mode"] + [f"{p}|{r}|installed|{Q_CLAIM}" for p, r in pairs_claim]
    rd = pd.read_parquet(run / "outputs" / "robustness_draws.parquet", columns=cols)
    tol = float(toy["model"].get("share_tie_tol", 0.0))

    rows = h1_rows(draws, w_def, pairs_h1, CENTRAL.label)
    claims = pd.DataFrame(claim_rows(rd, weights, pairs_claim, thresholds, tol, CENTRAL.label))
    rows += claims.to_dict("records") + claim_min_rows(claims, robust)
    for s, b, e in fits[["spec", "bottleneck_mode", "ess"]].itertuples(index=False):
        rows.append(
            dict(section="ess", weighting=CENTRAL.label, spec=s, bottleneck_mode=b, statistic="effective sample size", prior=float(n), calibrated=e, ess=e)
        )
    # sensitivity: the default spec (min) under each other grading
    lead_rd = rd[(rd.spec == "default") & (rd.bottleneck_mode == bottlenecks[0])]
    for g in (CENTRAL, *SENSITIVITY):
        d = rp[(rp.spec == "default") & (rp.bottleneck_mode == bottlenecks[0]) & (rp.pre_ymtc == g.pre_ymtc)]
        w, _ = weights_for(d, g)
        sub = [r for r in h1_rows(draws, w, [("M", "TC"), ("M-fold", "TCf"), ("M-full", "TC")], g.label) if r["q_since_cut"] == 16 and r["statistic"] == "p50"]
        sub += claim_rows(lead_rd, {("default", bottlenecks[0]): w}, pairs_claim, thresholds, tol, g.label)
        for r in sub:
            r["section"] = "sensitivity"
        rows += sub + [
            dict(
                section="sensitivity",
                weighting=g.label,
                spec="default",
                bottleneck_mode=bottlenecks[0],
                statistic="effective sample size",
                prior=float(n),
                calibrated=ess(w),
                ess=ess(w),
            ),
            dict(
                section="sensitivity",
                weighting=g.label,
                spec="default",
                bottleneck_mode=bottlenecks[0],
                statistic="factor mean",
                prior=float(np.mean(canon_f)),
                calibrated=wshare(canon_f, w),
                ess=ess(w),
            ),
        ]

    # promotion: the registered weights only
    a0, b0 = fit_def["intercept"], fit_def["slope"]
    items = forecast_items(w_def, canon_f) + episode_items(lambda f: expit(a0 + b0 * np.asarray(f, dtype=float)))
    v = verdict(items)
    pd.DataFrame(
        items
        + [
            dict(
                item="verdict",
                source=f"cumulative, registered {REGISTERED} (D214)",
                rule=v["reason"],
                outcome=v["lead"],
                relative_skill=v["mean_skill"],
                score_prior=v["wins"],
                score_calibrated=v["losses"],
            )
        ]
    ).to_csv(RESULTS / "calibration_promotion.csv", index=False)

    out = pd.DataFrame(rows)
    out.insert(0, "lead", v["lead"])
    out["difference"] = out.calibrated - out.prior
    keep = [
        "lead",
        "section",
        "weighting",
        "spec",
        "bottleneck_mode",
        "allied",
        "retaliation",
        "q_since_cut",
        "statistic",
        "threshold_months",
        "prior",
        "calibrated",
        "difference",
        "calibrated_se",
        "ess",
    ]
    out = out.reindex(columns=keep)
    out = out.merge(fits[["spec", "bottleneck_mode", "episode_changed", "reads_service_loss", "replay"]], on=["spec", "bottleneck_mode"], how="left")
    out.to_csv(RESULTS / "headline_calibrated.csv", index=False, float_format="%.6g")
    print(
        f"lead: {v['lead']} ({v['reason']}); default-spec ESS {ess(w_def):.0f}; specs whose replay changes the episode: "
        f"{int(fits.episode_changed.sum())} of {len(fits)}; failed replays: {int((fits.replay != 'ok').sum())}"
    )
    print(out[(out.section == "H1") & (out.statistic == "p50")][["allied", "retaliation", "q_since_cut", "prior", "calibrated"]].to_string(index=False))


if __name__ == "__main__":
    main()
