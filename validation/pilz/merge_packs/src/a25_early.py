"""A25 caption literal (captions_final): the H200 release's early effect before the package's cut, from the per-run export.

Per run of ndaa_fy27_final_h200+retal_tc (China side identical to the no-retaliation package on this build): the quarters that end
before the run's cut start (export 'cut' c = quarter index from 2027Q1; installed index j = 1..c), whether China's installed compute
is above its no-new-controls path in any of them (share of runs), the median per-quarter ratio shocked / baseline - 1 over the runs
still before their cut, and the median months ahead (export delay_china_installed, negative = ahead) at those quarters.
Usage: python a25_early.py QEXPORT OUT_CSV"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

QX, OUT = Path(sys.argv[1]), sys.argv[2]
C = "ndaa_fy27_final_h200+retal_tc"
z = [np.load(QX / C / f"s{s}.npz") for s in range(1, 6)]
S = np.concatenate([a["china_installed_total_shocked"] for a in z])
B = np.concatenate([a["china_installed_total_baseline"] for a in z])
cut = np.concatenate([a["cut"] for a in z]).astype(int)
D = np.concatenate([a["delay_china_installed"] for a in z])
r = S / B - 1
ahead = np.array([any(r[i, j] > 1e-9 for j in range(1, c + 1)) for i, c in enumerate(cut)])
rows = [dict(key="a25_share_runs_ahead_before_cut", value=ahead.mean(), n=len(cut), note="share of runs, not a probability")]
for j in range(1, int(cut.max()) + 1):
    m = cut >= j
    rows.append(dict(key=f"a25_ratio_p50_q{j}", value=float(np.median(r[m, j])), n=int(m.sum()), note="installed compute vs no new controls - 1"))
    rows.append(dict(key=f"a25_months_ahead_p50_q{j}", value=float(-np.nanmedian(D[m, j])), n=int(m.sum()), note="median months ahead (export delay, sign flipped)"))
pd.DataFrame(rows).to_csv(OUT, index=False)
print(pd.DataFrame(rows).to_string())
