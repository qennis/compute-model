"""Depth slices of the truce-collapse retaliation (D-HC-12, D210): the canonical run's draws re-run with
retal.TC.depth held at fixed depths, beside the drawn result. A reported output: nothing in the drawn model changes.

Step `hcdepth` of model.run (configs/toy.yaml `depth_slices`), at the lead slice (p central, defect-limited), on the canonical run's
draws (common random numbers: every parameter has its own random stream, so holding the depth moves a draw only through the depth).
For each setting (`drawn`: the depth as the run draws it; `depth=<d>`: held at d for every draw) and each pair (TC and TCf):

- depth_slices.csv: the relative delay on installed compute at `quarters` (mean, 5th / 50th / 95th percentiles);
- depth_decisions.csv: the plan's decisions (analysis_plan.yaml `decisions`) at each setting: the policy choice (enact S. 4281 if the
  expected relative delay at q quarters exceeds c months: the expected delay, its margin over c and the choice) and the claim
  assertions (P(relative delay > X months at q), asserted where it reaches the robustness rule's robust_share, with the model's tie
  tolerance, FIX-025); each row's Monte Carlo standard error `se` and its `n_draws` (FIX-054: a policy row's sd / sqrt(n) of
  the per-draw delays; a claim row's binomial error at the robust_share line);
- depth_flip.csv: for each policy decision, the depths on `flip_grid` at which its choice changes, located by linear interpolation of
  the margin between neighbouring grid depths (none where the choice is the same over the whole grid), with each grid depth's
  Monte Carlo standard error (`margins_se`, FIX-054; the reports call a crossing within Monte Carlo error where a margin beside it is
  within 2 of them). The choice is enact where the expected delay is above c (strictly, as pipeline.validation.voi's EVPPI takes max(E[Y] - c, 0)).

The reported depths (`depths`) and the grid are run once each (a depth on both is run once). Settings are slices, never weights: no row
averages them.

Under model.tc_depth split (D217) the truce collapse's inputs read three rows (retal.TC.depth and its group rows
retal.TC.depth.metals and .ree, configs/toy.yaml tc_depth_groups). A setting holds every row of `held` (`param` and `with`) at its
depth. The configuration holds the shared and rare-earth rows (0.15 | 0.75 | 1 and 0.25 | 0.75 | 1) and leaves the minor metals
(retal.TC.depth.metals) drawn on their own record (FIX-051: at the quantile the shared row's draw would have had, so a held setting
moves no other draw); every slice and grid depth lies inside the range of each row it holds. The flip depth is the depth of every TC
input but gallium and germanium at which the choice changes."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import mcerror, phase2, ties
from .core import apply_overrides
from .p8bout import REL, _base, regime_policy

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "analysis_plan" / "analysis_plan.yaml"


def mark(what):
    """Print a timestamped progress line."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {what}", flush=True)


def plan_decisions():
    """The `decisions` block of analysis_plan.yaml."""
    return yaml.safe_load(PLAN.read_text())["decisions"]


def label(d):
    """A setting's label: `drawn` (d None) or `depth=<d>`."""
    return "drawn" if d is None else f"depth={d:g}"


def settings(dc):
    """The settings run: the drawn depth, then every reported and grid depth in increasing order (each once)."""
    depths = sorted({round(float(d), 6) for d in list(dc["depths"]) + list(dc.get("flip_grid") or [])})
    return [None] + depths


def held(dc):
    """The rows a setting holds at its depth: `param`, then `with` (the group rows under tc_depth split), each once."""
    return list(dict.fromkeys([dc["param"]] + list(dc.get("with") or [])))


def pairs_of(dc, plan):
    """The slices' pairs: the configured TC and TCf pairs, then any pair of the plan's decisions that retaliates under TC or TCf."""
    out = [tuple(p) for p in dc["pairs"]]
    for spec in (plan["policy_choice"], plan["claim_assertion"]):
        out += [tuple(p) for p in spec["pairs"] if p[1] in ("TC", "TCf") and tuple(p) not in out]
    return out


def flips(xs, margins):
    """The depths at which the choice (enact where the margin is above 0) changes along increasing depths xs: the margin's zero by
    linear interpolation between the neighbouring grid depths whose choices differ."""
    out = []
    for i in range(len(xs) - 1):
        a, b = margins[i], margins[i + 1]
        if (a > 0) != (b > 0):
            out.append(float(xs[i] + (xs[i + 1] - xs[i]) * a / (a - b)))
    return out


def run_settings(table, cfg, grid):
    """{setting: {pair: draws x quarters of the relative delay on installed compute}}: phase2.ensemble at each setting, or (the batch
    layer) bseries.relative_settings, the same numbers with China run once for every setting (the depth rows are the West's:
    model/sides.py) and the West once per setting."""
    dc = cfg["depth_slices"]
    pairs = pairs_of(dc, plan_decisions())
    c = _base(cfg, pairs, "depth")
    if phase2.bseries.enabled() and phase2.bseries.relative_settings is not None:
        ds = settings(dc)
        mark("hcdepth: " + ", ".join(label(d) for d in ds))
        tables = [table if d is None else apply_overrides(table, {r: d for r in held(dc)}) for d in ds]
        return dict(zip(ds, phase2.bseries.relative_settings([(t, c) for t in tables], grid, pairs))), pairs
    got = {}
    for d in settings(dc):
        mark(f"hcdepth: {label(d)}")
        t = table if d is None else apply_overrides(table, {r: d for r in held(dc)})
        _, _, stack, _ = phase2.ensemble(t, c, grid)
        got[d] = {p: stack[p][REL] for p in pairs}
    return got, pairs


def tables(got, pairs, cfg):
    """(depth_slices, depth_decisions, depth_flip) from the settings' draws."""
    dc, plan = cfg["depth_slices"], plan_decisions()
    reported = {None} | {round(float(d), 6) for d in dc["depths"]}
    grid_d = sorted(round(float(d), 6) for d in (dc.get("flip_grid") or []))
    tol, share = ties.tol(cfg), float(yaml.safe_load(PLAN.read_text())["robustness_rule"]["robust_share"])
    S, D, F = [], [], []
    for d, st in got.items():
        if d not in reported:
            continue
        for a, r in pairs:
            x = st[a, r]
            regime, pol = regime_policy(a)
            for k in dc["quarters"]:
                S.append(
                    dict(
                        setting=label(d),
                        depth=d,
                        regime=regime,
                        policy=pol,
                        allied=a,
                        retaliation=r,
                        series=REL,
                        q_since_cut=k,
                        mean=float(x[:, k].mean()),
                        p05=float(np.quantile(x[:, k], 0.05)),
                        p50=float(np.median(x[:, k])),
                        p95=float(np.quantile(x[:, k], 0.95)),
                    )
                )
    pc, ca = plan["policy_choice"], plan["claim_assertion"]
    for d, st in got.items():
        if d not in reported:
            continue
        for a, r in (tuple(p) for p in pc["pairs"]):
            if (a, r) not in st:
                continue
            for q in pc["quarters"]:
                for c in pc["c_months"]:
                    m, se, n = mcerror.mean_se(st[a, r][:, q])
                    D.append(
                        dict(
                            setting=label(d),
                            depth=d,
                            decision="policy",
                            allied=a,
                            retaliation=r,
                            q_since_cut=q,
                            threshold_months=c,
                            expected_delay=m,
                            margin=m - c,
                            probability=np.nan,
                            choice="enact" if m > c else "no bill",
                            se=se,
                            n_draws=n,
                        )
                    )
        for a, r in (tuple(p) for p in ca["pairs"]):
            if (a, r) not in st:
                continue
            for q in ca["quarters"]:
                for months in ca["thresholds_months"]:
                    pr = float(ties.gt(st[a, r][:, q], months, tol).mean())
                    D.append(
                        dict(
                            setting=label(d),
                            depth=d,
                            decision="claim",
                            allied=a,
                            retaliation=r,
                            q_since_cut=q,
                            threshold_months=months,
                            expected_delay=float(st[a, r][:, q].mean()),
                            margin=pr - share,
                            probability=pr,
                            choice="assert" if pr >= share else "withhold",
                            se=mcerror.share_se(share, len(st[a, r])),
                            n_draws=len(st[a, r]),
                        )
                    )
    drawn = got.get(None)
    for a, r in (tuple(p) for p in pc["pairs"]):
        if grid_d and (a, r) not in got[grid_d[0]]:
            continue
        for q in pc["quarters"]:
            for c in pc["c_months"]:
                margins = [float(got[d][a, r][:, q].mean()) - c for d in grid_d]
                ses = [mcerror.mean_se(got[d][a, r][:, q])[1] for d in grid_d]
                fl = flips(grid_d, margins)
                dm = None if drawn is None else float(drawn[a, r][:, q].mean()) - c
                F.append(
                    dict(
                        allied=a,
                        retaliation=r,
                        q_since_cut=q,
                        threshold_months=c,
                        grid=" ".join(f"{g:g}" for g in grid_d),
                        margins=" ".join(f"{m:.4f}" for m in margins),
                        margins_se=" ".join(f"{e:.4f}" for e in ses),
                        flips=len(fl),
                        flip_depth=fl[0] if fl else np.nan,
                        all_flip_depths=" ".join(f"{f:.3f}" for f in fl),
                        choice_at_low=("enact" if margins[0] > 0 else "no bill") if margins else "",
                        choice_at_high=("enact" if margins[-1] > 0 else "no bill") if margins else "",
                        drawn_margin=dm,
                        drawn_choice="" if dm is None else ("enact" if dm > 0 else "no bill"),
                    )
                )
    return pd.DataFrame(S), pd.DataFrame(D), pd.DataFrame(F)


def write(table, cfg, grid, out, drawn=None):
    """depth_slices.csv, depth_decisions.csv and depth_flip.csv in the run folder. `drawn` (a dict) receives the drawn setting's {pair:
    relative delay} with the table and config it was run on (model.heldslices reads it where its own drawn setting is the same)."""
    got, pairs = run_settings(table, cfg, grid)
    if drawn is not None:
        drawn.update(table=table, cfg=_base(cfg, pairs, "depth"), got=got[None])
    S, D, F = tables(got, pairs, cfg)
    S.to_csv(Path(out) / "depth_slices.csv", index=False)
    D.to_csv(Path(out) / "depth_decisions.csv", index=False)
    F.to_csv(Path(out) / "depth_flip.csv", index=False)
    show = D[D.decision == "policy"].pivot_table(index=["allied", "retaliation"], columns="setting", values="expected_delay", sort=False)
    print(show.round(2).to_string())
    if len(F):
        print(F[["allied", "retaliation", "flip_depth", "all_flip_depths", "choice_at_low", "choice_at_high", "drawn_choice"]].to_string(index=False))
    return S, D, F
