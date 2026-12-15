"""D335 hand check, run (handcheck_upkeep.md, written before any run of the variant, sha256 0263ae1c...): one deterministic draw at
the centrals with the named overrides, the model's down share of domestic etch tools against the closed form evaluated on the same
run's inputs (N_D, new_D, util). usage (cwd = the worktree with the patch): python -I <this file>"""
import copy, csv, json, math, os, sys
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model import china, phase2
from model.core import apply_overrides, load_params, make_grid, values
from model.scenarios import variant_cfg
from gaprun_t import item_cfg, add_rows

HERE = Path(__file__).resolve().parent
rows = []
for f in ("harvest_dtp.csv", "harvest_upkeep.csv"):
    for r in csv.DictReader(open(HERE / f)):
        a = json.loads(r["args"])
        if "parameter" in a:        # a copy: the anchor's values
            continue
        rows.append(dict(param=r["param_id"], block=r["block"], value_low=a.get("value_low", ""), value_central=a.get("value_central", ""),
                         value_high=a.get("value_high", ""), unit=r["unit"], placeholder=r["placeholder"], ledger_id="", note=""))
cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
table = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
for k in ("k", "mean_yr", "r", "omega_q", "pi", "cover_scale", "dom_share0", "dom_share_end", "dom_start_yr", "dom_end_yr", "alpha", "delta_q", "r_keep"):
    r = table.loc[f"etch.esc.{k}"]
    rows.append(dict(param=f"etch.esc_d.{k}", block="x", value_low=r.value_low, value_central=r.value_central, value_high=r.value_high,
                     unit="", placeholder="y", ledger_id="", note=""))
rows.append(dict(param="etch.esc_d.n", block="x", value_low="", value_central="1", value_high="", unit="", placeholder="y", ledger_id="", note=""))
table = add_rows(table, rows)
OV = {"scenario.cut_start_q": 2, "etch.esc_d.k": 1.0, "etch.esc_d.r": 0.0, "etch.esc_d.alpha": 0.0, "etch.esc_d.dom_share0": 0.0,
      "etch.esc_d.dom_share_end": 0.0, "etch.esc_d.cover_scale": 0.0, "stock.dedicated_months": 0.0, "scenario.cut_effectiveness.part": 1.0,
      "ally.leakage.JP": 0.0, "ally.imposed_extra.JP": 0.0}
it = dict(name="hand", pairs=[["M", "R0"]], variant="ndaa_text_measures",
          variants_also=[{"measures": []}, {"dom_tool_upkeep": True, "surge": False, "pullforward": False}])
cfg = item_cfg(cfg0, it)
grid = make_grid(cfg["horizon"])
p = values(table, OV)
allied, _, _ = phase2.specs(cfg)
base = china.simulate(p, cfg, grid)
out = china.simulate(p, cfg, grid, allied["M"], base=base)
N, U, util = out["N"]["etch"]["D"], out["U"]["etch"]["D"], out["util"]["etch"]
new = np.r_[np.diff(N), 0.0]          # new_D(t) = N_D(t+1) - N_D(t): the domestic etch tools arriving at the end of step t
f, lam, dt = p["etch.esc_d.fleet_share"], p["etch.esc_d.mean_yr"], grid.dt_yr
q, q0 = 1 - math.exp(-dt / lam), 1 - math.exp(-1.5 * dt / lam)
first = 2
jp = int(china.first_on(np.ones(1, bool), 1.0)[()] * 0) + first + grid.steps(p["cert.rule_q.fast.SA6691"] + p["t.apa_overlay.SA6691"])
print(f"f {f} lambda {lam} dt {dt} q {q:.6f} q0 {q0:.6f} s_JP {jp}  (central rule_q.fast.SA6691 {p['cert.rule_q.fast.SA6691']})")
# the closed form exactly as written in handcheck_upkeep.md: I(t) = O(t) + Y(t) at the start of step t; d(t) = f - I(t) / N_D(t)
T = len(N)
I = np.full(T, np.nan); O = np.zeros(T); Y = np.zeros(T)
for t in range(T):
    if t < jp:
        I[t] = f * N[t]
        continue
    if t == jp:
        Y[t] = f * new[t - 1]; O[t] = f * N[t] - Y[t]
    I[t] = O[t] + Y[t]
    if t + 1 < T:
        O[t + 1] = O[t] * (1 - q * util[t]) + Y[t] * (1 - q0 * util[t])
        Y[t + 1] = f * new[t]
d_hand = f - I / N
d_model = 1 - U / N
for lab, t in (("q8", first + 8), ("q16", first + 16)):
    rel = (d_model[t] - d_hand[t]) / d_hand[t]
    print(f"{lab} (step {t}): model {d_model[t]:.5f}  hand {d_hand[t]:.5f}  relative {100 * rel:+.2f}%  {'PASS' if abs(rel) <= 0.05 else 'FAIL'} (bar 5%)")
print("N_D", np.round(N[[first, first + 8, first + 16]], 3), "util", np.round(util[[first, first + 8, first + 16]], 4))
