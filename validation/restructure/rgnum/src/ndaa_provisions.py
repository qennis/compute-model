"""NDAA_PROVISIONS.csv delay columns from the final grid grid-20261209-bb59b233 (end-<year>: export
delay_china_installed step 8 / 16 where the entry alone was exported; q8 / q16: GRID.csv china months delay_installed, entry alone).
Rows with no model value cite model code bb59b233 (checkout 57576bbe). Usage: python ndaa_provisions.py PACK_CSV QEXPORT GRID_CSV
build / run_id columns from artfig/src/packenv.py (MATCH_BUILD, MATCH_GRID_RUN, MATCH_GRID_COMMIT; defaults = the 9 Dec pack)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rgids import packenv  # noqa: E402

f, qx, g = sys.argv[1:4]
T = pd.read_csv(f, dtype=str)
G = pd.read_csv(g, low_memory=False)
EXP = {"match_ndaa10323": "match_ndaa10323+retal_tc", "ndaa_fy27_final": "ndaa_fy27_final+retal_tc"}
fm = lambda q: "/".join(f"{v:.2f}" for v in q)  # noqa: E731
for i, r in T.iterrows():
    e = r.library_entry
    model = False
    if e in EXP:
        x = np.concatenate([np.load(f"{qx}/{EXP[e]}/s{s}.npz")["delay_china_installed"] for s in range(1, 6)])
        for c, st in (("delay_end2028_p05_p50_p95", 8), ("delay_end2030_p05_p50_p95", 16)):
            T.at[i, c] = fm(np.quantile(np.nan_to_num(x[:, st]), [0.05, 0.5, 0.95]))
        model = True
    for c, h in (("delay_q8_p05_p50_p95", "q8"), ("delay_q16_p05_p50_p95", "q16")):
        s = G[(G.entry == e) & (G.combo == e) & (G.side == "china") & (G.axis == "months") & (G.line == "delay_installed") & (G.horizon == h)]
        if len(s) and np.isfinite(s.iloc[0][["p05", "p50", "p95"]].astype(float)).all():
            T.at[i, c] = fm(s.iloc[0][["p05", "p50", "p95"]].astype(float))
            model = True
    T.at[i, "build"] = packenv.build_words()  # 'model code bb59b233 (grid outputs committed at 57576bbe)'
    T.at[i, "run_id"] = packenv.GRID_RUN if model else "none (no model value)"
Q16 = (
    "q16 falls in 2031Q3-2032Q2, beyond the 2030 horizon; for cuts starting 2027Q4 or later it is at or after Sec. 10323's five-year sunset "
    "(Dec 2031 - Jan 2032), where the model keeps the controls on (savings-clause reading). Not for quotation: use the end-2030 columns."
)
T["delay_basis"] = [b if Q16 in str(b) else f"{b}; {Q16}" for b in T.delay_basis]  # q16 is past the 2030 horizon: not for quotation
CH = {
    "Sec. 10322": "civil penalty (Sec. 10322(a)): counted only inside the package, on smuggled chips (central share removed 20% -> 25%); "
    "officers, limitation periods, licensing: not modelled",
    "package": "all modelled channels together, plus the Sec. 10322(a) penalty on smuggled chips",
}
T["provision"] = T.provision.str.replace("(all of the above)", "(all modelled provisions)", regex=False)
for k, v in CH.items():
    T.loc[T.section == k, "channel"] = v
T.to_csv(f, index=False)
print(T[["library_entry", "delay_end2028_p05_p50_p95", "delay_end2030_p05_p50_p95", "delay_q8_p05_p50_p95", "delay_q16_p05_p50_p95", "run_id"]].to_string())
