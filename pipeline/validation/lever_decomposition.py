"""The headline by lever: the US, Dutch and Japanese levers alone, in pairs and together (FIX-074). Diagnosis, results seen: it
never sets a default and never enters the gate.

Measures how much of the headline is the allied layer and whether the Dutch and Japanese levers bind jointly. It reuses the
construction of pipeline.validation.sb_decomposition.

Method:
- the headline: the run's lead slice (p central, SMIC defect-limited), US holds, no reprioritisation (M, TC), relative delay in
  installed compute at 16 quarters, on the first `--draws` (300) draws of the canonical stream, in this one process (morris workers 1:
  the batch layer runs inline, no pool);
- configs/toy.yaml and params/ as they stand; the default arm must reproduce the run's draws.parquet to 1e-9 (else the step stops),
  which ties the file to the run;
- the levers, each switched with the model's own settings on a deep copy of the config built in memory (no code patch, no parameter
  override; the loaded config is never changed, a test checks it):
    US   the US lever, sec. 3(c)(1) (the US's own controls on US items, servicing included): the allied text M's key `US` (1 on,
         0 off), as the lever texts (USalone, NLalone, S4281-noUS, M-noNL, M-noJP) switch a lever;
    NL   the Dutch layer: model.cert_scenario NL at the default (C-B-slow; D-HC-49) or C-none (nothing filed: the lever off,
         model/cert.py); the Korean and Singaporean levers on the HBM bonders follow NL (cert_scenario rest: as_NL, the default), so
         NL here is the Dutch lever with KR and SG;
    JP   the Japanese layer: model.cert_scenario JP at the default (C-B-slow; D-HC-49) or C-none.
  The arm with US on and both allies C-none is exactly the robustness spec `cert_none` (configs/toy.yaml variants), the "no allied
  layer" of the brief; the arm with all three on is the default.
- per arm: median, 5% and 95% with the order-statistic 95% Monte Carlo interval of each (model.mcerror.quantile_interval), P(> 3) with
  its binomial standard error, and, paired on the same draws, the shift against the default (difference of medians, median of the
  per-draw differences, difference of P(> 3)), each with a paired bootstrap 95% interval (1,000 resamples, seed 0);
- the contrasts, per draw on the same draws (each a sum of arms with signs), with the median of the per-draw contrast and the
  contrast in P(> 3), each with a paired bootstrap 95% interval (the same resamples for every arm):
    allied_layer      default - us_only                   (the allied layer: NL and JP on top of the US lever)
    nl_given_us       us_nl - us_only                     (the Dutch lever added to the US lever)
    jp_given_us       us_jp - us_only                     (the Japanese lever added to the US lever)
    nl_x_jp_given_us  default - us_nl - us_jp + us_only   (the interaction: both minus the sum of each alone, the US lever on)
    us_given_allies   default - nl_jp                     (the US lever added to both allies)
    us_alone          us_only - none                      (each lever alone against no lever at all)
    nl_alone          nl_only - none
    jp_alone          jp_only - none
    nl_x_jp_alone     nl_jp - nl_only - jp_only + none    (the interaction with the US lever off)
  A positive interaction means the levers are complements (together they give more than the sum of each alone); a negative one means
  they overlap (part of what each gives alone the other would give too), as a capacity that is the minimum over tool groups would make
  them where either ally's cut alone can make a group bind.

Writes validation/results/lever_decomposition.csv: one row per arm (kind "arm") and per contrast (kind "contrast"), with the columns
above, `run` (the run's folder name), `n_draws`, `default_max_abs_diff` (default against the run's draws; 0), and the label
"diagnosis (results seen)".

Usage: python -m pipeline.validation.lever_decomposition --run runs/<id> [--draws 300]
"""

from __future__ import annotations

import argparse
import copy
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .history_weighted import headline
from .sb_decomposition import LABEL, ROOT, TOL, base_cfg, paired, summary

OUT = ROOT / "validation" / "results" / "lever_decomposition.csv"
ON, OFF = "C-B-slow", "C-none"  # the default filing (D-HC-49: S. 4281's own timing)
# arm: (US lever on, NL on, JP on); the default is all three, us_only is the robustness spec cert_none
ARMS = {
    "default": (True, True, True),
    "us_only": (True, False, False),
    "nl_only": (False, True, False),
    "jp_only": (False, False, True),
    "us_nl": (True, True, False),
    "us_jp": (True, False, True),
    "nl_jp": (False, True, True),
    "none": (False, False, False),
}
TEXT = {
    "default": "the canonical model: the US lever and both allies' layers (C-B-slow)",
    "us_only": "the US lever alone, no allied layer (cert_none: NL and JP C-none, KR and SG with NL)",
    "nl_only": "the Dutch layer alone (with KR and SG): US lever off, JP C-none",
    "jp_only": "the Japanese layer alone: US lever off, NL (and KR, SG) C-none",
    "us_nl": "the US lever and the Dutch layer (with KR and SG); JP C-none",
    "us_jp": "the US lever and the Japanese layer; NL (and KR, SG) C-none",
    "nl_jp": "both allies' layers, the US lever off",
    "none": "no lever: the US lever off, NL and JP C-none",
}
# contrast: {arm: sign}
CONTRASTS = {
    "allied_layer": ({"default": 1, "us_only": -1}, "default - us_only: the allied layer on top of the US lever"),
    "nl_given_us": ({"us_nl": 1, "us_only": -1}, "us_nl - us_only: the Dutch layer added to the US lever"),
    "jp_given_us": ({"us_jp": 1, "us_only": -1}, "us_jp - us_only: the Japanese layer added to the US lever"),
    "nl_x_jp_given_us": (
        {"default": 1, "us_nl": -1, "us_jp": -1, "us_only": 1},
        "default - us_nl - us_jp + us_only: both allies minus the sum of each alone, the US lever on",
    ),
    "us_given_allies": ({"default": 1, "nl_jp": -1}, "default - nl_jp: the US lever added to both allies"),
    "us_alone": ({"us_only": 1, "none": -1}, "us_only - none: the US lever alone"),
    "nl_alone": ({"nl_only": 1, "none": -1}, "nl_only - none: the Dutch layer alone"),
    "jp_alone": ({"jp_only": 1, "none": -1}, "jp_only - none: the Japanese layer alone"),
    "nl_x_jp_alone": (
        {"nl_jp": 1, "nl_only": -1, "jp_only": -1, "none": 1},
        "nl_jp - nl_only - jp_only + none: both allies minus the sum of each alone, the US lever off",
    ),
}


def arm_cfg(cfg: dict, arm: str, draws: int) -> dict:
    """An arm's config, built on a deep copy: the config passed in is never changed. Only model.cert_scenario's NL and JP (rest stays
    as_NL) and the allied text M's key US are set."""
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm}")
    us, nl, jp = ARMS[arm]
    c = base_cfg(copy.deepcopy(cfg), draws)
    if arm != "default":
        c = dict(c, model=dict(c["model"], cert_scenario={"NL": ON if nl else OFF, "JP": ON if jp else OFF, "rest": "as_NL"}))
    if not us:
        allied = c["phase2"]["allied"]
        c = dict(c, phase2=dict(c["phase2"], allied=dict(allied, M=dict(allied["M"], US=0))))
    return c


def run_arm(tab, cfg: dict, grid, arm: str, draws: int) -> np.ndarray:
    """The headline's draws 0..draws-1 under one arm."""
    from model import phase2

    _, _, stack, _ = phase2.ensemble(tab, arm_cfg(cfg, arm, draws), grid)
    return np.asarray(stack["M", "TC"]["relative_installed"][:, 16], dtype=float)


def contrast(values: dict[str, np.ndarray], signs: dict[str, int], reps: int = 1000, seed: int = 0) -> dict:
    """A signed sum of arms per draw: the median of the per-draw contrast and the contrast in P(> 3), with paired bootstrap 95%
    intervals (the same draw indices for every arm)."""
    x = np.sum([s * np.asarray(values[a], dtype=float) for a, s in signs.items()], axis=0)
    p = np.sum([s * (np.asarray(values[a]) > 3).astype(float) for a, s in signs.items()], axis=0)
    rng = np.random.default_rng(seed)
    boot = np.array([(np.median(x[i]), p[i].mean()) for i in (rng.integers(0, len(x), len(x)) for _ in range(reps))])
    lo, hi = np.quantile(boot, 0.025, axis=0), np.quantile(boot, 0.975, axis=0)
    return dict(
        contrast_median=float(np.median(x)),
        contrast_median_lo=float(lo[0]),
        contrast_median_hi=float(hi[0]),
        contrast_p_gt3=float(p.mean()),
        contrast_p_gt3_lo=float(lo[1]),
        contrast_p_gt3_hi=float(hi[1]),
    )


def table(values: dict[str, np.ndarray], run: str, diff: float) -> pd.DataFrame:
    """The lever arms' summaries and contrasts."""
    d = values["default"]
    common = dict(n_draws=len(d), run=run, default_max_abs_diff=diff, status=LABEL)
    rows = [
        dict(kind="arm", name=a, us=ARMS[a][0], nl=ARMS[a][1], jp=ARMS[a][2], definition=TEXT[a], **summary(x), **paired(x, d), **common)
        for a, x in values.items()
    ]
    rows += [dict(kind="contrast", name=k, definition=t, **contrast(values, s), **common) for k, (s, t) in CONTRASTS.items() if set(s) <= set(values)]
    return pd.DataFrame(rows)


def compute(draws: int, run_dir: Path | None = None, arms=tuple(ARMS)) -> tuple[dict[str, np.ndarray], float]:
    """Each arm's headline draws, and the default's largest difference from the run's draws (NaN without a run)."""
    from model.core import load_params, make_grid

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    tab = load_params(ROOT / cfg["params_dir"])
    grid = make_grid(cfg["horizon"])
    out = {}
    for a in arms:
        t0 = time.time()
        out[a] = run_arm(tab, cfg, grid, a, draws)
        print(f"{a}: median {np.median(out[a]):.3f}, P(> 3) {(out[a] > 3).mean():.3f} ({time.time() - t0:.0f} s)", flush=True)
    diff = float("nan")
    if run_dir is not None:
        diff = float(np.max(np.abs(out["default"] - headline(run_dir, draws))))
        if not diff <= TOL:
            raise SystemExit(
                f"default does not reproduce {run_dir.name}'s draws (max difference {diff:g}): the config, parameters or code differ from the run's"
            )
    return out, diff


def main(argv: list[str] | None = None) -> None:
    """Command line: the lever decomposition table."""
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
            t[t.kind == "arm"][
                ["name", "median", "median_mc_lo", "median_mc_hi", "p_gt3", "paired_median_change", "paired_median_change_lo", "paired_median_change_hi"]
            ].to_string(index=False)
        )
        print(
            t[t.kind == "contrast"][
                ["name", "contrast_median", "contrast_median_lo", "contrast_median_hi", "contrast_p_gt3", "contrast_p_gt3_lo", "contrast_p_gt3_hi"]
            ].to_string(index=False)
        )


if __name__ == "__main__":
    main()
