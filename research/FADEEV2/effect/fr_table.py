"""Build FADEREACH_EFFECT.csv from the effect npz files. Columns as validation/restructure/px/px2b_effect.csv (old = the reference
state, new = the state), plus state / reference / fade_total columns. Usage: fr_table.py out.csv git_tag ref_map.json npz..."""
import csv
import json
import sys

import numpy as np

out, git, refs = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
R = {}
for f in sys.argv[4:]:
    z = np.load(f)
    R.update({k: z[k] for k in z.files})
q = lambda x, a: float(np.quantile(x, a))
TH = {8: None, 16: 0.15, 28: 0.3}
rows = []
for key, (ref, pair, note) in refs.items():
    state = key.split("@")[0]       # "<state>@<tag>": the same state against a second reference
    for h in (8, 16, 28):
        k, kr = f"{state}|q{h}", f"{ref}|q{h}"
        if k not in R or kr not in R:
            continue
        a, b = R[kr], R[k]
        d = b - a
        none = R.get(f"svc_none{pair}|q{h}", R.get(f"svc_none|q{h}"))
        ft = b - none if none is not None and len(none) == len(b) else None
        big = TH[h] is not None and abs(np.median(d)) > TH[h]
        rows.append(dict(pair="M x TC", q=h, side="relative", state=key, reference=ref,
                         old_p05=q(a, .05), old_p50=q(a, .5), old_p95=q(a, .95), old_mean=float(a.mean()),
                         new_p05=q(b, .05), new_p50=q(b, .5), new_p95=q(b, .95), new_mean=float(b.mean()),
                         paired_diff_p50=float(np.median(d)), paired_diff_p05=q(d, .05), paired_diff_p95=q(d, .95),
                         fade_total_p50=float(np.median(ft)) if ft is not None else "", fade_total_p05=q(ft, .05) if ft is not None else "",
                         fade_total_p95=q(ft, .95) if ft is not None else "",
                         over_threshold="YES (needs main's OK)" if big else "", region="", unit="months (relative_installed)",
                         paired_unit="months", changed=note, seed=1, draws=len(b), git=git))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
