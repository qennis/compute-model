"""Held-row slices: the canonical run's draws re-run with one row held at fixed values, beside the drawn result, as model.depthslices
does for retal.TC.depth. A reported output: nothing in the drawn model changes, and the settings are slices, never weights (no row
averages them).

Step `hcheld` of model.run (configs/toy.yaml `held_slices`), at the lead slice (p central, defect-limited), on the canonical run's
draws (common random numbers: every parameter has its own random stream, so holding a row moves a draw only through that row). Each
block of `held_slices.blocks` names a row (`param`), the values it is held at (`values`) and, optionally, model flags set for every
setting of the block (`model`: e.g. fade_floor: row, under which the floor row is read at all). The drawn setting is the run's own
headline (its flags unchanged). A block whose row is not in the run's parameter tables is skipped with a message and no rows.

held_slices.csv: block, param, setting (`drawn` or `<param>=<value>`), value, regime, policy, allied, retaliation, series,
q_since_cut, mean, p05, p50, p95, n_draws, and the median of the per-draw changes against the drawn setting (`paired_median_change`).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from . import phase2
from .core import apply_overrides
from .p8bout import REL, _base, regime_policy


def mark(what):
    """Print a timestamped progress line."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {what}", flush=True)


def label(param: str, v) -> str:
    """A setting's label: `drawn` (v None) or `<param>=<value>`."""
    return "drawn" if v is None else f"{param}={float(v):g}"


def blocks(cfg: dict, table: pd.DataFrame) -> list[dict]:
    """The configured blocks whose row is in the parameter table (the others announced and skipped)."""
    out = []
    for b in (cfg.get("held_slices") or {}).get("blocks") or []:
        if b["param"] not in table.index:
            mark(f"hcheld: {b['name']} skipped: {b['param']} is not in the parameter tables")
            continue
        out.append(b)
    return out


def _same_run(a: dict, b: dict) -> bool:
    """Whether two of these configs run the same draws and model: equal but for the phase2 block's report (which pairs are run)."""
    return (
        set(a) == set(b)
        and all(a[k] == b[k] for k in a if k != "phase2")
        and {k: v for k, v in a["phase2"].items() if k != "report"} == {k: v for k, v in b["phase2"].items() if k != "report"}
    )


def drawn(table: pd.DataFrame, cfg: dict, grid, pairs: list[tuple[str, str]], prior: dict | None = None) -> dict:
    """{pair: draws x quarters of the relative delay on installed compute} as the run draws it (every block's `drawn` setting).
    `prior` (model.depthslices.write's `drawn`): hcdepth's drawn setting, read where it ran the same table, draws and model and has
    every pair (a pair's delay does not depend on the other pairs run beside it)."""
    if prior and prior.get("table") is table and _same_run(prior["cfg"], _base(cfg, pairs, "held")) and all(p in prior["got"] for p in pairs):
        mark("hcheld: drawn (hcdepth's)")
        return {p: prior["got"][p] for p in pairs}
    mark("hcheld: drawn")
    if phase2.bseries.enabled() and phase2.bseries.relative_settings is not None:
        return phase2.bseries.relative_settings([(table, _base(cfg, pairs, "held"))], grid, pairs)[0]
    _, _, stack, _ = phase2.ensemble(table, _base(cfg, pairs, "held"), grid)
    return {p: stack[p][REL] for p in pairs}


def run_block(table: pd.DataFrame, cfg: dict, grid, b: dict, pairs: list[tuple[str, str]], base: dict) -> dict:
    """{value (None: drawn, `base`): {pair: draws x quarters of the relative delay on installed compute}} for one block."""
    got: dict[float | None, dict] = {None: base}
    held_cfg = _base(dict(cfg, model=dict(cfg["model"], **(b.get("model") or {}))), pairs, "held")
    values = [float(x) for x in b["values"]]
    if phase2.bseries.enabled() and phase2.bseries.relative_settings is not None:  # the same numbers; the West run once where the
        mark(f"hcheld: {b['name']} " + ", ".join(label(b["param"], v) for v in values))  # row is China's (model/sides.py)
        res = phase2.bseries.relative_settings([(apply_overrides(table, {b["param"]: v}), held_cfg) for v in values], grid, pairs)
        got.update(zip(values, res))
        return got
    for v in values:
        mark(f"hcheld: {b['name']} {label(b['param'], v)}")
        _, _, stack, _ = phase2.ensemble(apply_overrides(table, {b["param"]: v}), held_cfg, grid)
        got[v] = {p: stack[p][REL] for p in pairs}
    return got


def rows(name: str, param: str, got: dict, pairs: list[tuple[str, str]], quarters: list[int]) -> list[dict]:
    """The held_slices.csv rows of one block: each setting, pair and quarter, with the paired median change against `drawn`."""
    out = []
    drawn = got.get(None)
    for v, st in got.items():
        for a, r in pairs:
            x = st[a, r]
            regime, pol = regime_policy(a)
            for k in quarters:
                ch = float(np.median(x[:, k] - drawn[a, r][:, k])) if drawn is not None else np.nan
                out.append(
                    dict(
                        block=name,
                        param=param,
                        setting=label(param, v),
                        value=v,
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
                        n_draws=len(x),
                        paired_median_change=ch,
                    )
                )
    return out


def write(table: pd.DataFrame, cfg: dict, grid, out, drawn_prior: dict | None = None) -> pd.DataFrame:
    """held_slices.csv in the run folder (no file where no block's row is in the tables). drawn_prior: as in drawn()."""
    hc = cfg.get("held_slices") or {}
    pairs = [tuple(p) for p in hc.get("pairs") or []]
    quarters = list(hc.get("quarters") or [16])
    R, todo = [], blocks(cfg, table)
    base = drawn(table, cfg, grid, pairs, drawn_prior) if todo else None
    for b in todo:
        assert base is not None  # todo is non-empty here
        R += rows(b["name"], b["param"], run_block(table, cfg, grid, b, pairs, base), pairs, quarters)
    S = pd.DataFrame(R)
    if len(S):
        S.to_csv(Path(out) / "held_slices.csv", index=False)
        show = S[S.q_since_cut == (16 if 16 in quarters else quarters[0])]
        print(show.pivot_table(index=["block", "setting"], columns="allied", values="p50", sort=False).round(2).to_string())
    return S
