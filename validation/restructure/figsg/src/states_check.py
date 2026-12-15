"""G6 state exports: every baseline array (both the 'baseline' combo and the S.4281 combo's *_baseline arrays) against the canonical
export, per seed file, to a relative tolerance of 1e-12 (np.allclose rtol=1e-12, atol=0, NaN equal). Writes out/STATES_BASELINE_CHECK.csv. usage: states_check.py CANON_DIR STATE_DIR [STATE_DIR ...]"""

import csv
import sys
from pathlib import Path
import numpy as np

canon, states = Path(sys.argv[1]).expanduser(), [Path(p).expanduser() for p in sys.argv[2:]]
rows = []
for S in states:
    for combo in ("baseline", "match_s4281+retal_tc"):
        n = diff = 0
        worst = 0.0
        for f in sorted((S / combo).glob("s*.npz")):
            a, b = np.load(canon / combo / f.name), np.load(f)
            for k in b.files:
                if combo != "baseline" and not k.endswith("_baseline"):
                    continue
                if k not in a.files:
                    continue
                n += 1
                x, y = a[k], b[k]
                same = x.shape == y.shape and np.allclose(x, y, rtol=1e-12, atol=0.0, equal_nan=True)
                diff += not same
                if x.shape == y.shape:
                    with np.errstate(all="ignore"):
                        r = np.abs(x - y) / np.abs(x)
                    r = r[np.isfinite(r)]
                    worst = max(worst, float(r.max()) if r.size else 0.0)
        rows.append(
            dict(
                state_run=S.name,
                combo=combo,
                arrays_compared=n,
                arrays_differing_rtol1e12=diff,
                max_rel_diff=f"{worst:.3g}",
                note=(
                    "shares the canonical no-new-controls baseline; the state changes only the package arm"
                    if diff == 0
                    else "baseline differs by design (US-site replacement changes rented compute with or without the package)"
                    if "m064" in S.name
                    else "BASELINE DIFFERS"
                ),
            )
        )
out = Path(__file__).resolve().parents[1] / "out" / "STATES_BASELINE_CHECK.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
