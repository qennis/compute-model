"""The rule's own months, from the derived rows (D-HC-69): China's delay on installed compute with Commerce's remote-access rule in
force (the default, model.rented_rule drawn, rule_prob 0.8|1|1) against the same draws with no rule (registered variant
rented_rule_none), on the default slice (central, defect) as gaprun_t's items. No overrides: every row is params/ as derived.

The delay is the model's own: bseries.lag on the installed level paths at the quarter steps, x 3 for months (as bseries.series
computes delay_china_installed). The clock is calendar, quarters from 2027Q1 (the rule takes effect in Nov 2026, before the bill's
cuts); year t after 16 Nov 2026 is read at quarter 4t - 0.5 (linear between quarters), as table_v2.py reads the IFR column.

usage (cwd repo root): .venv-uv/bin/python -I docs/writeup/v3/tonight/v2/AN-TRADE/rule_effect.py [draws] [--reach-line]
Writes docs/writeup/v3/tonight/v2/AN-TRADE/gaps3/rule_effect_draws.npy (N x quarters, months), cut_start_q.npy and rule_effect.csv.
--reach-line: also the held-slice sensitivity on nonfab.rented.rule_reach (held at 0.1 ... 1.0, every other row as derived; the
held row's own stream is unused, so no other draw moves) -> reach_line_v3.csv."""
import sys
import numpy as np
import pandas as pd
import yaml
sys.path.insert(0, ".")
sys.path.insert(0, "docs/writeup/v3/tonight/rt")
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg
from model.batch import values_batch
from model import bseries, phase2
from gaprun_t import item_cfg

OUT = "docs/writeup/v3/tonight/v2/AN-TRADE/"
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
N = int(ARGS[0]) if ARGS else 1000
REACH_LINE = "--reach-line" in sys.argv

cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
cfg0["stochastic"]["draws"] = N
table = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
grid = make_grid(cfg0["horizon"])
it = {"name": "rule_effect", "variant": "default", "pairs": [["R0", "R0"]]}
cfg = item_cfg(cfg0, it)
cfg_none = item_cfg(cfg0, dict(it, variants_also=["rented_rule_none"]))
assert cfg["model"]["rented_rule"] == "drawn" and cfg_none["model"]["rented_rule"] == "none"

qs = grid.quarter_steps


def effect(tab):
    params, X = sample(tab, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
    P = bseries.derived(values_batch(tab, params, X), cfg)
    z1 = bseries._china(P, cfg, grid)
    z0 = bseries._china(P, cfg_none, grid)
    lz1, lz0 = bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs]
    return 3 * bseries.lag(lz1, lz0, phase2.lag_basis(cfg))[0], P     # months the path with the rule trails the path without it


d, P = effect(table)
np.save(OUT + "gaps3/rule_effect_draws.npy", d)
np.save(OUT + "gaps3/cut_start_q.npy", np.asarray(bseries.cut_steps(P, grid)))


def at(qpos):
    lo = int(np.floor(qpos)); fr = qpos - lo
    return (1 - fr) * d[:, lo] + fr * d[:, lo + 1]


rows = []
for yr in (1, 2, 4, 6, 8):
    x = at(4 * yr - 0.5)
    rows.append(dict(year_after_16nov2026=yr, median=np.median(x), p25=np.quantile(x, 0.25), p75=np.quantile(x, 0.75),
                     p05=np.quantile(x, 0.05), p95=np.quantile(x, 0.95), mean=x.mean(), share_rule_off=float((d.max(axis=1) == 0).mean())))
pd.DataFrame(rows).round(3).to_csv(OUT + "rule_effect.csv", index=False)
print(pd.DataFrame(rows).round(2).to_string(index=False))


if REACH_LINE:
    out = []
    for r in [x / 10 for x in range(1, 11)]:
        tab = apply_overrides(table, {"nonfab.rented.rule_reach": r})
        dr, _ = effect(tab)
        lo = lambda q: (1 - (q % 1)) * dr[:, int(q)] + (q % 1) * dr[:, int(q) + 1]
        out.append(dict(rule_reach=r, **{f"y{y}_median": float(np.median(lo(4 * y - 0.5))) for y in (1, 2, 4)}))
    R = pd.DataFrame(out)
    slope = {f"y{y}": float(np.polyfit(R.rule_reach, R[f"y{y}_median"], 1)[0] / 10) for y in (1, 2, 4)}
    R.round(3).to_csv(OUT + "reach_line_v3.csv", index=False)
    print(R.round(2).to_string(index=False)); print("months per tenth of reach (OLS slope / 10):", {k: round(v, 2) for k, v in slope.items()})
