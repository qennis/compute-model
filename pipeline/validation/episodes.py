"""Backtests as calibration: one interface for the SMIC, YMTC, gallium and magnet episodes.

An Episode names the config it replays, its observables (the record, with the evidence rows behind it, an observation range and
a stated model-discrepancy term), and how one parameter draw maps to predicted observables. Every episode is simulated on the
same draws: model.core.sample draws each parameter from its own stream keyed by its name, so draw i gives a parameter the same
quantile in every config, and the episodes (and the main model's canonical run) can be weighted draw by draw.

Episodes:
- smic: SMIC's advanced lines under the US, Dutch and Japanese controls of 2022-26 (configs/smic.yaml).
  Observable: growth of advanced-line output 2023Q4 -> 2025Q4 (B20: 1.3 | 2.7 | 5), and no stall.
- ymtc: YMTC under the October 2022 US-only cut on etch and deposition (configs/ymtc.yaml). Observables: first-year output loss
  against the no-cut path about 10% (5-15%), no collapse, no dip below the starting level (the record: degradation, not collapse).
  Held out (D236, analysis_plan/prereg/YMTC_Y24.md; `held_out`, never in I_max or the calibration): output at 2026Q1 and 2024Q4
  over the starting level, and the domestic share of the tools added by 2026Q1 (pipeline.validation.ymtc_y24 scores them).
- magnets: the April 2025 Chinese licensing of medium/heavy rare-earth magnets, replayed on the West block alone (a magnet-only
  cut of the depth and length the customs data show, no control in force before it). Observable: no visible disruption of
  data-centre build-out (the record: a Ford line stopped, data-centre gear showed no disruption).
- gallium: the August 2023 Chinese gallium licensing (exports zero for two months, partial recovery, rerouting through Canada
  and Germany), replayed on the West block alone. Observable: no visible disruption of data-centre build-out.

Usage: python -m pipeline.validation.episodes [--draws 1000] [--workers 6]   (writes validation/results/episode_<name>.parquet)
"""

from __future__ import annotations

import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"


@dataclass
class Observable:
    """One recorded observable of a backtest episode, with its range, scale and model discrepancy."""

    name: str
    kind: str  # two-sided | at-most | not-observed (a binary event the record says did not happen)
    value: float
    low: float | None = None  # observation range, read as a 95% interval
    high: float | None = None
    scale: str = "linear"  # linear | log
    model_discrepancy: float = 0.0  # sd of model discrepancy on the same scale (a stated assumption, not fitted)
    evidence_ids: list[str] = field(default_factory=list)
    note: str = ""

    def transform(self, x):
        return np.log(np.maximum(x, 1e-12)) if self.scale == "log" else np.asarray(x, dtype=float)

    def sigma_obs(self) -> float:
        if self.kind == "two-sided":
            return float((self.transform(self.high) - self.transform(self.low)) / 4)
        if self.kind == "at-most":
            return self.value / 2
        return 0.0

    def implausibility(self, pred) -> np.ndarray:
        """Standardised distance of each draw's prediction from the record (Pukelsheim's 3-sigma rule: above 3 is implausible)."""
        pred = np.asarray(pred, dtype=float)
        if self.kind == "not-observed":  # the draw predicts the event: implausible
            return np.where(pred > 0.5, 4.0, 0.0)
        s = math.sqrt(self.sigma_obs() ** 2 + self.model_discrepancy**2)
        if self.kind == "at-most":
            return np.maximum(pred - self.value, 0.0) / s
        return np.abs(self.transform(pred) - self.transform(self.value)) / s


class Episode:
    """A backtest episode: its config, observables, held-out observables and record date."""

    name = ""
    config = ""
    observables: list[Observable] = []
    # Held-out observables (D236): scored on their own, never part of I_max, history matching, the calibration's weights or the
    # calibrated reading (which read `observables` only). Registered before the model was run on them.
    held_out: list[Observable] = []
    description = ""
    # The chain the episode measures (logic | hbm | memory | west) and the date its record was ingested: an episode on logic or HBM
    # recorded after 2026-10-23 is a promotion datum for the calibrated reading (analysis_plan.yaml calibration.promotion; D214).
    chain = ""
    recorded = ""

    def setup(self):
        """(table, cfg, grid) the replay reads."""
        from model.core import apply_overrides, load_params, make_grid

        cfg = yaml.safe_load(open(ROOT / self.config))
        dirs = cfg["params_dir"] if isinstance(cfg["params_dir"], list) else [cfg["params_dir"]]
        table = apply_overrides(load_params([ROOT / d for d in dirs]), cfg.get("overrides"))
        return table, cfg, make_grid(cfg["horizon"])

    def draws(self, n: int):
        from model.core import sample, sampling_args

        table, cfg, _ = self.setup()
        st = cfg["stochastic"]
        return sample(table, n, st["seed"], *sampling_args(cfg))

    def simulate(self, p: dict, ctx) -> dict:
        raise NotImplementedError


class SMIC(Episode):
    """SMIC's advanced lines under the 2022-26 controls."""

    name, config, chain, recorded = "smic", "configs/smic.yaml", "logic", "2026-10-16"
    description = "SMIC's advanced lines under the 2022-26 controls (phase-6 backtest with scanner slack)"
    observables = [
        Observable(
            "growth_2325",
            "two-sided",
            2.7,
            1.3,
            5.0,
            scale="log",
            model_discrepancy=0.1,
            evidence_ids=["B20-007", "B20-005", "B20-006"],
            note="Growth of SMIC's advanced-line output 2023Q4 -> 2025Q4. B20's range from its 2023Q4 (8|14|22 k wpm) and 2025Q4 (20|38|50 k wpm) rows.",
        ),
        Observable(
            "stall",
            "not-observed",
            0.0,
            evidence_ids=["B18_smic_backtest-007.1", "B18_smic_backtest-008.1"],
            note="Output at 2025Q4 at or below 2022Q4: the record shows rising advanced output (B18).",
        ),
    ]

    def simulate(self, p, ctx):
        from model import china

        table, cfg, grid = ctx
        base = china.simulate(p, cfg, grid)
        y = china.simulate(p, cfg, grid, c_A=cfg["scenarios"]["allied"]["replay"], base=base)["made"]
        return dict(growth_2325=float(y[12] / max(y[4], 1e-12)), stall=float(y[12] <= y[0]))


class YMTC(Episode):
    """YMTC under the October 2022 cut on etch and deposition."""

    name, config, chain, recorded = "ymtc", "configs/ymtc.yaml", "memory", "2026-10-16"
    description = "YMTC under the October 2022 US-only cut on etch and deposition"
    observables = [
        Observable(
            "year1_loss",
            "two-sided",
            0.10,
            0.05,
            0.15,
            model_discrepancy=0.03,
            evidence_ids=["P1S-039", "P1S-049"],
            note="Output a year after the cut against the no-cut path: the early ~10% shock (P1 memo).",
        ),
        Observable(
            "collapse", "not-observed", 0.0, evidence_ids=["P1S-039", "P1S-049"], note="Output below half its starting level at any quarter: did not happen."
        ),
        Observable("dip", "not-observed", 0.0, evidence_ids=["P1S-039"], note="Output below 98% of its starting level: YMTC kept running about 200k wpm."),
    ]
    # Years 2-4, held out (analysis_plan/prereg/YMTC_Y24.md, D236): registered before any model run on them.
    held_out = [
        Observable(
            "out_2026q1",
            "two-sided",
            1.90,
            1.57,
            2.42,
            scale="log",
            model_discrepancy=0.15,
            evidence_ids=["YM-002"],
            note="Output at 2026Q1 under the cut over the starting level (capacity 180|200|230k wpm over 95|105|115k in 2022).",
        ),
        Observable(
            "out_2024q4",
            "two-sided",
            1.24,
            1.00,
            1.53,
            scale="log",
            model_discrepancy=0.15,
            evidence_ids=["YM-003"],
            note="Output at 2024Q4 under the cut over the starting level: the stall (about 130k wpm at end-2024).",
        ),
        Observable(
            "dom_share_added",
            "two-sided",
            0.80,
            0.50,
            1.00,
            model_discrepancy=0.10,
            evidence_ids=["YM-004"],
            note="Domestic share of the etch-and-deposition tools added 2022Q4-2026Q1 (fleet-wide about 45% in April 2026 from a Western-built fleet; Phase 3 over 50%).",
        ),
    ]

    def simulate(self, p, ctx):
        res = self.china_runs(p, ctx)
        table, cfg, grid = ctx
        qs = grid.quarter_steps
        base = res["0"]["china"]["chip_rate"][qs]
        out = res["US_only"]["china"]["chip_rate"][qs]
        vs_base, vs_start = out / np.maximum(base, 1e-12), out / max(base[0], 1e-12)
        # min_vs_start: the lowest quarterly output over the starting level, the graded dip of the calibrated reading (D214)
        out_ = dict(
            year1_loss=float(1 - vs_base[4]), collapse=float(vs_start.min() < 0.5), dip=float(vs_start.min() < 0.98), min_vs_start=float(vs_start.min())
        )
        return out_ | self.held_out_quantities(res, qs, base, vs_start, vs_base)

    @staticmethod
    def china_runs(p, ctx) -> dict:
        """The China runs of scenarios.run_scenarios(p, cfg, grid) the observables read, as it makes them (the baseline, then the
        no-cut scenario and US_only on it, no rng), as {name: {"china": run}}. The West runs it also makes are left out: nothing here
        reads them, and neither block changes p."""
        from model import china
        from model.scenarios import scenario_cuts

        table, cfg, grid = ctx
        cuts = scenario_cuts(cfg)
        base_z = china.simulate(p, cfg, grid)
        return {name: {"china": china.simulate(p, cfg, grid, cuts[name][0], base=base_z)} for name in ("0", "US_only")}

    @staticmethod
    def held_out_quantities(res, qs, base, vs_start, vs_base) -> dict:
        """Held out (D236): quarter steps 8 = 2024Q4 and 13 = 2026Q1; the etch group's Western (W) and domestic (D) working fleets.
        NaN where a replay (a robustness spec's config in calibrated.py) has no such step or group: it never makes a replay fail."""
        nan = float("nan")
        keys = ("out_2026q1", "out_2024q4", "dom_share_added", "base_2026q1", "base_2024q4", "cut_ratio_2026q1")
        n = res["US_only"]["china"].get("N", {}).get("etch")
        if len(qs) < 14 or n is None:
            return dict.fromkeys(keys, nan)
        d_w, d_d = n["W"][qs][13] - n["W"][qs][0], n["D"][qs][13] - n["D"][qs][0]
        b0 = max(base[0], 1e-12)
        return dict(
            out_2026q1=float(vs_start[13]),
            out_2024q4=float(vs_start[8]),
            dom_share_added=float(d_d / max(d_w + d_d, 1e-12)) if d_w + d_d > 0 else nan,
            base_2026q1=float(base[13] / b0),
            base_2024q4=float(base[8] / b0),
            cut_ratio_2026q1=float(vs_base[13]),
        )


class WestEpisode(Episode):
    """A cut on one West input, replayed on the West block alone (the main config), with no control in force before it."""

    config, chain, recorded = "configs/toy.yaml", "west", "2026-10-16"
    input_name = ""
    depth = 0.0
    quarters = 1

    def simulate(self, p, ctx):
        from model import west

        table, cfg, grid = ctx
        p = dict(p)
        p[f"west.{self.input_name}.pre_cut"] = 0.0  # the episode is the start of the control
        q = p | {"scenario.sunset_q": float(self.quarters)}
        base = west.simulate(q, cfg, grid)
        run = west.simulate(q, cfg, grid, {self.input_name: self.depth}, base=base)
        cut = grid.cut_step(p)
        k = np.arange(cut + 1, min(cut + 5, grid.n))
        delayed = float(np.max((base["P_W"][k] - run["P_W"][k]) / np.maximum(base["P_W"][k] - base["P_W"][cut], 1e-12)))
        lost = float(np.max(1 - run["C"][k] / np.maximum(base["C"][k], 1e-12)))  # hardware inputs (gallium) act on compute, not on power
        return dict(capacity_delayed_4q=max(delayed, 0.0), compute_lost_4q=max(lost, 0.0), disruption_4q=max(delayed, lost, 0.0))


class Magnets(WestEpisode):
    """The April 2025 magnet licensing episode."""

    name, input_name, depth, quarters = "magnets", "dy_magnet", 0.5, 1
    description = (
        "The April 2025 magnet licensing: a magnet-only cut of half the supply for one quarter (US direct imports -50% at the May low; back by July-August)"
    )
    observables = [
        Observable(
            "disruption_4q",
            "at-most",
            0.01,
            model_discrepancy=0.005,
            evidence_ids=["B3_episodes-001.1", "B3_episodes-001.3"],
            note="Within four quarters of the cut, the larger of the share of new capacity delayed and the share of compute lost. Record: no data-centre disruption.",
        )
    ]


class Gallium(WestEpisode):
    """The August 2023 gallium licensing episode."""

    name, input_name, depth, quarters = "gallium", "gallium", 1.0, 8
    description = (
        "The August 2023 gallium licensing: Chinese gallium exports went to zero and never recovered (2024-26), while US imports "
        "were rerouted through Canada and Germany: a full, lasting cut on direct Chinese supply"
    )
    observables = [
        Observable(
            "disruption_4q",
            "at-most",
            0.01,
            model_discrepancy=0.005,
            evidence_ids=["B3_episodes-004.1", "B3_episodes-004.3", "B3_episodes-004.4"],
            note="As for magnets. Record: no reported disruption of US data-centre or GaN power-supply build-out; US gallium imports ended about 3x higher (rerouting).",
        )
    ]


EPISODES = {e.name: e for e in (SMIC(), YMTC(), Magnets(), Gallium())}
_CTX: dict = {}


def _point(args):
    name, i, names, x = args
    if _CTX.get("name") != name:
        _CTX.update(name=name, ep=EPISODES[name], ctx=EPISODES[name].setup())
    from model.core import values

    p = values(_CTX["ctx"][0], dict(zip(names, x)))
    return dict(draw=i, **_CTX["ep"].simulate(p, _CTX["ctx"]))


def run(name: str, n: int, workers: int) -> pd.DataFrame:
    """Replay one episode over n draws and add each observable's implausibility."""
    ep = EPISODES[name]
    names, X = ep.draws(n)
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_point, [(name, i, names, X[i]) for i in range(n)], chunksize=10))
    d = pd.DataFrame(rows).sort_values("draw").reset_index(drop=True)
    for o in ep.observables:
        d[f"I_{o.name}"] = o.implausibility(d[o.name])
    d["I_max"] = d[[f"I_{o.name}" for o in ep.observables]].max(axis=1)
    for o in ep.held_out:  # scored, but outside I_max (D236)
        d[f"I_{o.name}"] = o.implausibility(d[o.name])
    if ep.held_out:
        d["I_max_held_out"] = d[[f"I_{o.name}" for o in ep.held_out]].max(axis=1)
    RESULTS.mkdir(parents=True, exist_ok=True)
    d.to_parquet(RESULTS / f"episode_{name}.parquet", index=False)
    pd.DataFrame(X, columns=names).assign(draw=range(n)).to_parquet(RESULTS / f"episode_{name}_draws.parquet", index=False)
    return d


def main() -> None:
    """Command line: replay the episodes."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    for name in args.only.split(",") if args.only else EPISODES:
        d = run(name, args.draws, args.workers)
        print(name, {c: round(float(d[c].mean()), 3) for c in d.columns if c not in ("draw",)})


if __name__ == "__main__":
    main()
