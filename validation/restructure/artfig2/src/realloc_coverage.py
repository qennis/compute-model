"""REALLOC_COVERAGE_A4.csv (D-RS-ARTFIG2-10 / -11): each realloc key under the cov239-free model (old), the cov239-only grid and the
final combined grid, ranges only for named states (cut_share_nonAI_y2: median + 5-95, a static-China quantity).

Usage:
    python realloc_coverage.py PRE_A5_COVERAGE_CSV FINAL_FILL_KEYS_CSV FINAL_A10_DATA_CSV FINAL_QEXPORT_DIR FINAL_RUN_LABEL OUT_CSV
The old and cov239-only columns are copied from the pack's _pre_a5/REALLOC_COVERAGE_A4.csv (its old_value / new_value); the final
column is recomputed from the final fill run, the final A10_data.csv and the final per-draw export.

PILZ-MERGE prep (18 Dec 2026): A10's grey rows may be the paired reading (D-RS-A10PAIR-01: source 'a10pair A10PAIR_keys.csv
fade_loss_rest_fleet_usd_<y>_paired ...'), read under the grid key fade_loss_rest_fleet_usd_<y> and labelled A10PAIR_keys.csv; the
floor reallocation state is withdrawn (release-clean ae4e0a0b): a state whose export dir is absent is skipped, and the old keys with no
final value are written as 'withdrawn (floor state dropped)' when they are floor keys (any other missing key still stops the script).
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artstyle import fmt_bn, fmt_months  # noqa: E402,F401  (printed precision, Quinn 10 Dec)


def fmt(k, r):
    """A key's value as text (a range for the reallocation costs, median + range for the cut share)."""
    if k.startswith("realloc_cost_pp"):
        return f"{r.p05:.1f}-{r.p95:.1f} percentage points"
    if k.startswith("realloc_cost_usd"):
        return f"${fmt_bn(1e3 * r.p05)}-{fmt_bn(1e3 * r.p95)}bn a year"
    return f"{100 * r.p50:.0f}% (5-95%: {100 * r.p05:.0f}-{100 * r.p95:.0f}%)"


def main(pre, fill, a10, qx, label, out):
    """Write REALLOC_COVERAGE_A4.csv with the old, cov239-only and final columns."""
    O = pd.read_csv(pre, dtype=str, keep_default_na=False)
    K = pd.read_csv(fill).set_index("key")
    A = pd.read_csv(a10)
    new = {}
    run_fill = K.run_id.iloc[0]
    for k in K.index:
        new[k] = (fmt(k, K.loc[k]), run_fill)
    for _, r in A.iterrows():
        pk = re.search(r"A10PAIR_keys\.csv (fade_loss_rest_fleet_usd_\d{4})_paired", r.source)
        key, src = (pk.group(1), "A10PAIR_keys.csv (paired)") if pk else (r.source.rsplit("key ", 1)[1], f"{label} GRID.csv")
        new[f"A10 {key} ({r.panel})"] = (f"${fmt_bn(r.p05)}-{fmt_bn(r.p95)}bn", src)
    for s in ("none", "floor", "mix", "full"):
        c = f"ndaa_fy27_final+retal_tc+realloc_{s}"
        if s == "floor" and not Path(f"{qx}/{c}").is_dir():  # withdrawn state, not in exports built after release-clean ae4e0a0b
            continue
        d = np.concatenate([np.load(f"{qx}/{c}/s{i}.npz")["delay_china_installed"] for i in range(1, 6)])
        for yr, j in (("2028", 8), ("2030", 16)):
            x = d[:, j]
            if np.isnan(x).any():
                raise SystemExit(f"{c} column {j} has NaN")
            q = np.quantile(x, [0.05, 0.95])
            new[f"delay_realloc_{s}_{yr}"] = (f"{fmt_months(q[0])}-{fmt_months(q[1])} months", f"{label} export")
    for k in set(O.key) - set(new):
        if "floor" in k:
            new[k] = ("withdrawn (floor state dropped)", "")
    missing = set(O.key) - set(new)
    if missing:
        raise SystemExit(f"keys without a final value: {sorted(missing)}")
    R = pd.DataFrame(
        {
            "key": O.key,
            "old_value": O.old_value,
            "cov239_only_value": O.new_value,
            "final_value": [new[k][0] for k in O.key],
            "old_run": O.old_run,
            "cov239_only_run": O.new_run,
            "final_run": [new[k][1] for k in O.key],
        }
    )
    R.to_csv(out, index=False)
    print(R[["key", "old_value", "cov239_only_value", "final_value"]].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:])
