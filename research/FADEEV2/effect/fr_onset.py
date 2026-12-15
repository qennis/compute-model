"""Lane FADEREACH (note 217): onset per state from fr_run.py's npz (key '<state>|fade_ai', the AI subfleet's litho output multiplier,
uptime x yield, by draw and step): months from the first step the multiplier falls below 1 (the scanner lever's cut in that draw) to
the first step below each threshold. Usage: fr_onset.py in.npz out.csv"""
import csv
import sys

import numpy as np

z = np.load(sys.argv[1])
dt = float(z["dt_q"][0])
keep = ["continuous", "headline", "headline_ai_yield_half", "state5_coupling_O", "F_half", "O_half", "alpha0", "both_none", "both_all",
        "parts_stocked", "parts_dry", "headline_dose_O", "headline_lenient", "headline_grid_O", "parts_leak_all", "lambda_0.8", "headline_lever", "cont_lever"]
rows = []
for s in keep:
    f = z[f"{s}|fade_ai"]
    start = np.argmax(f < 1 - 1e-9, axis=1).astype(float)
    start[~(f < 1 - 1e-9).any(1)] = np.nan
    for thr in (0.98, 0.95, 0.90):
        hit = f < thr
        st = np.argmax(hit, axis=1).astype(float)
        st[~hit.any(1)] = np.nan
        m1 = (st - start) * dt * 3
        ok = bool(np.any(~np.isnan(m1)))
        med = float(np.nanmedian(m1)) if ok else None
        rows.append(dict(state=s, threshold=f"AI-subfleet litho output multiplier < {thr}", share_reaching=round(float(np.mean(~np.isnan(st))), 3),
                         months_from_fade_start_p05=float(np.nanquantile(m1, .05)) if ok else "", months_from_fade_start_p50=med if ok else "",
                         months_from_fade_start_p95=float(np.nanquantile(m1, .95)) if ok else "",
                         vs_brown_6_12_months=("inside" if 6 <= med <= 12 else "below" if med < 6 else "above") if ok else "never",
                         note="uptime x yield combined (bchina out['fade']['ai']); yield alone not separated; quarterly steps (3-month resolution)",
                         draws=f.shape[0]))
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    if r["threshold"].endswith("0.95"):
        print(f"{r['state']:24s} {r['months_from_fade_start_p50']} [{r['months_from_fade_start_p05']}, {r['months_from_fade_start_p95']}] {r['vs_brown_6_12_months']}")
