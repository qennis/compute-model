"""Lane FADEDEFAULT (D-RS-FADE-07 item 4): onset per state from fr_run.py's npz, as research/FADEEV2/effect/fr_onset.py computes it
(months from the first step the AI subfleet's litho output multiplier falls below 1 to the first step below each threshold), for
every state in the npz. Usage: fd_onset.py in.npz out.csv"""
import csv
import sys

import numpy as np

z = np.load(sys.argv[1])
dt = float(z["dt_q"][0])
states = [k.split("|")[0] for k in z.files if k.endswith("|fade_ai")]
rows = []
for s in states:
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
