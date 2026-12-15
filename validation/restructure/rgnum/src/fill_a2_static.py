"""FILL_A2's count / export rows at the final code (cwd = repo at 57576bbe+, PYTHONPATH = repo).
n_judgement_rows, n_params_retal, n_test_functions, h200_uplift_2027, overwatch_cap_headroom, recomputed by the pack's stated rule.
Usage: python fill_a2_static.py EXPORT_DIR OUT_JSON"""

import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

exp, out = Path(sys.argv[1]), sys.argv[2]
R = {}
from grid import build as gb  # noqa: E402

cfg0, table, grid, lib = gb.setup()
g = pd.read_csv("evidence/tables/parameter_grades.csv")
gm = g[g.context == "main"]
names = set(table["param"] if "param" in table else table.index)
R["setup_rows"] = len(names)
R["n_judgement_rows"] = int(gm[(gm.method == "judgement") & gm.name.isin(names)].name.nunique())
R["n_judgement_all_main"] = int((gm.method == "judgement").sum())
R["n_graded_main"] = len(gm)
from pipeline.retal import params as rp  # noqa: E402

ht = rp.headline_table(rp.load())
R["n_params_retal"] = len(ht)
lo, hi = pd.to_numeric(ht.get("value_low"), errors="coerce"), pd.to_numeric(ht.get("value_high"), errors="coerce")
R["n_params_retal_ranged"] = int((lo < hi).sum())
R["n_test_functions"] = sum(len(re.findall(r"^\s*def test_", Path(f).read_text(), re.M)) for f in glob.glob("tests/**/*.py", recursive=True))
S = (1, 2, 3, 4, 5)
ld = lambda c, k: np.concatenate([np.load(exp / c / f"s{s}.npz")[k] for s in S])  # noqa: E731
b = "baseline"
tot = ld(b, "china_installed_total_baseline")[:, 0]
ren = ld(b, "china_installed_rented_abroad_baseline")[:, 0]
q = lambda x: [float(v) for v in np.quantile(x, [0.05, 0.5, 0.95])]  # noqa: E731
R["h200_uplift_own"] = q(0.6 / (tot - ren))
R["h200_uplift_total"] = q(0.6 / tot)
R["own_end2026"] = q(tot - ren)
c = "ndaa_fy27_final+retal_tc"
us, lic = ld(c, "us_added_q_shocked"), ld(c, "china_added_q_licensed_shocked")
R["added_shape"] = [list(us.shape), list(lic.shape)]
assert us.shape[1] == 16 and lic.shape[1] == 16  # flow index j = label j, 2027Q1..2030Q4
usy = us.reshape(len(us), 4, 4).sum(2)  # annual, 2027..2030
licy = lic.reshape(len(lic), 4, 4).sum(2)
cap = 0.5 * usy
R["overwatch_headroom"] = q((cap - licy).mean(1))
R["licensed_per_yr"] = q(licy.mean(1))
R["cap_per_yr"] = q(cap.mean(1))
R["max_lic_over_cap"] = q((licy / cap).max(1))
R["share_runs_bind"] = float(np.mean((licy > cap).any(1)))
ub, lb = ld(b, "us_added_q_baseline"), ld(b, "china_added_q_licensed_baseline")
R["share_runs_bind_none"] = float(np.mean((lb.reshape(len(lb), 4, 4).sum(2) > 0.5 * ub.reshape(len(ub), 4, 4).sum(2)).any(1)))
json.dump(R, open(out, "w"), indent=1)
print(json.dumps(R, indent=1))
