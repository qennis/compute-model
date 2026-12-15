"""How much of the headline rests on the OEM service fade and parts depletion (FIX-071). Diagnosis, results seen: it never sets a
default and never enters the gate.

Knocks the two channels that deepen both histories' losses out of the canonical model and reruns the headline on the canonical
run's draws, so the brief's and card's "what history says" (pipeline.reports.history_idle.sb_text; FIX-070) rests on a file that
names the run.

Method:
- the headline: the run's lead slice (p central, SMIC defect-limited), US holds, no reprioritisation (M, TC), relative delay in
  installed compute at 16 quarters, on the first `--draws` (300) draws of the canonical stream, in this one process (morris workers 1,
  so the batch layer runs inline: no pool);
- configs/toy.yaml and params/ as they stand; the default what-if must reproduce the run's draws.parquet (else the step stops), which
  ties the file to the run;
- the knock-outs, each a model-config setting on a copy of the config built in memory (no code patch, no
  parameter override; the loaded config is never changed, a test checks it):
    default          the canonical model
    no_fade          model.service_mode none: no service fade anywhere
    no_parts_hist    scenario M with the parts the two histories exercise switched off (the diagnostic keys off:part:<name><suffix>
                     for light_src_us, light_src_jp, sic_ring, esc, rf_gen, each with no suffix and _us, _jp, _nl, _kr, _sg, _other;
                     the repair loss on those parts reads the same item)
    no_hist_mech     both of these together
- per what-if: median, 5% and 95% with the order-statistic 95% Monte Carlo interval of each (model.mcerror.quantile_interval), P(> 3)
  with its binomial standard error; and, paired on the same draws, the shift against default: the difference of medians, the median of
  the per-draw differences and the difference of P(> 3), each with a paired bootstrap 95% interval (1,000 resamples of the draw
  indices, the same indices for both arms, seed 0).

Writes validation/results/sb_decomposition.csv: one row per what-if, with the columns above, `run` (the run's folder name),
`n_draws`, `default_max_abs_diff` (default against the run's draws; 0), and the label "diagnosis (results seen)".

Usage: python -m pipeline.validation.sb_decomposition --run runs/<id> [--draws 300]
"""

from __future__ import annotations

import argparse
import copy
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from model import mcerror as MC

from .history_weighted import headline

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "results" / "sb_decomposition.csv"
LABEL = "diagnosis (results seen)"
HIST_PARTS = ("light_src_us", "light_src_jp", "sic_ring", "esc", "rf_gen")
SUFFIXES = ("", "_us", "_jp", "_nl", "_kr", "_sg", "_other")
WHATIFS = {
    "default": "the canonical model",
    "no_fade": "model.service_mode none: no OEM service fade anywhere",
    "no_parts_hist": "the parts the histories exercise switched off on scenario M (light sources US and JP, SiC rings, ESCs, RF generators)",
    "no_hist_mech": "no service fade and the history-exercised parts off together",
}
TOL = 1e-9


def base_cfg(cfg: dict, draws: int) -> dict:
    """The lead slice's ensemble config (M, TC only), draws as given, workers 1."""
    from model.p6out import LEAD, slice_cfg

    return slice_cfg(
        dict(
            cfg,
            phase2=dict(cfg[cfg["phase8b"]["block"]], report={"chain": [["M", "TC"]]}),
            stochastic=dict(cfg["stochastic"], draws=draws),
            morris=dict(cfg["morris"], workers=1),
        ),
        *LEAD,
    )


def whatif_cfg(cfg: dict, whatif: str, draws: int) -> dict:
    """A what-if's config, built on a deep copy: the config passed in is never changed."""
    c = base_cfg(copy.deepcopy(cfg), draws)
    if whatif not in WHATIFS:
        raise ValueError(f"unknown what-if {whatif}")
    if whatif in ("no_fade", "no_hist_mech"):
        c = dict(c, model=dict(c["model"], service_mode="none"))
    if whatif in ("no_parts_hist", "no_hist_mech"):
        off = {f"off:part:{n}{x}": True for n in HIST_PARTS for x in SUFFIXES}
        allied = c["phase2"]["allied"]
        c = dict(c, phase2=dict(c["phase2"], allied=dict(allied, M=dict(allied["M"], **off))))
    return c


def run_whatif(table, cfg: dict, grid, whatif: str, draws: int) -> np.ndarray:
    """The headline's draws 0..draws-1 under one what-if."""
    from model import phase2

    _, _, stack, _ = phase2.ensemble(table, whatif_cfg(cfg, whatif, draws), grid)
    return np.asarray(stack["M", "TC"]["relative_installed"][:, 16], dtype=float)


def summary(x: np.ndarray) -> dict:
    """Quantiles of x with Monte Carlo intervals, and the share above 3."""
    out = {}
    for name, q in (("median", 0.5), ("p05", 0.05), ("p95", 0.95)):
        lo, hi = MC.quantile_interval(x, q)
        out.update({name: float(np.quantile(x, q)), f"{name}_mc_lo": lo, f"{name}_mc_hi": hi})
    p = float((x > 3).mean())
    out.update(p_gt3=p, p_gt3_se=float(np.sqrt(max(p * (1 - p), 1e-12) / len(x))))
    return out


def paired(x: np.ndarray, d: np.ndarray, reps: int = 1000, seed: int = 0) -> dict:
    """The shift of what-if x against default d on the same draws, with paired bootstrap 95% intervals."""
    stat = lambda a, b: (np.median(a) - np.median(b), np.median(a - b), (a > 3).mean() - (b > 3).mean())
    rng = np.random.default_rng(seed)
    boot = np.array([stat(x[i], d[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(reps))])
    lo, hi = np.quantile(boot, 0.025, axis=0), np.quantile(boot, 0.975, axis=0)
    s = stat(x, d)
    return dict(
        shift_median=float(s[0]),
        shift_median_lo=float(lo[0]),
        shift_median_hi=float(hi[0]),
        paired_median_change=float(s[1]),
        paired_median_change_lo=float(lo[1]),
        paired_median_change_hi=float(hi[1]),
        shift_p_gt3=float(s[2]),
        shift_p_gt3_lo=float(lo[2]),
        shift_p_gt3_hi=float(hi[2]),
    )


def table(values: dict[str, np.ndarray], run: str, diff: float) -> pd.DataFrame:
    """The what-if knockouts' summaries, paired with the default."""
    d = values["default"]
    rows = [
        dict(whatif=w, knockout=WHATIFS[w], **summary(x), **paired(x, d), n_draws=len(x), run=run, default_max_abs_diff=diff, status=LABEL)
        for w, x in values.items()
    ]
    return pd.DataFrame(rows)


def compute(draws: int, run_dir: Path | None = None, whatifs=tuple(WHATIFS)) -> tuple[dict[str, np.ndarray], float]:
    """Each what-if's headline draws, and default's largest difference from the run's draws (NaN without a run)."""
    from model.core import load_params, make_grid

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    tab = load_params(ROOT / cfg["params_dir"])
    grid = make_grid(cfg["horizon"])
    out = {}
    for w in whatifs:
        t0 = time.time()
        out[w] = run_whatif(tab, cfg, grid, w, draws)
        print(f"{w}: median {np.median(out[w]):.3f}, P(> 3) {(out[w] > 3).mean():.3f} ({time.time() - t0:.0f} s)", flush=True)
    diff = float("nan")
    if run_dir is not None:
        diff = float(np.max(np.abs(out["default"] - headline(run_dir, draws))))
        if not diff <= TOL:
            raise SystemExit(
                f"default does not reproduce {run_dir.name}'s draws (max difference {diff:g}): the config, parameters or code differ from the run's"
            )
    return out, diff


def main(argv: list[str] | None = None) -> None:
    """Command line: the what-if decomposition table."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, help="the canonical run's folder, runs/<id>")
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    run_dir = Path(a.run) if Path(a.run).is_absolute() else ROOT / a.run
    values, diff = compute(a.draws, run_dir)
    t = table(values, run_dir.name, diff)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(a.out, index=False, float_format="%.4f")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(
            t[
                [
                    "whatif",
                    "median",
                    "median_mc_lo",
                    "median_mc_hi",
                    "p_gt3",
                    "shift_median",
                    "paired_median_change",
                    "paired_median_change_lo",
                    "paired_median_change_hi",
                    "shift_p_gt3",
                ]
            ].to_string(index=False)
        )


if __name__ == "__main__":
    main()
