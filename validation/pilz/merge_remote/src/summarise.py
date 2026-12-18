"""Summarise a run_remote.py output DIR into validation/pilz/merge_remote/RESULTS.csv (key, quantity, arm, stock_def, date, unit,
p05, p50, p95, n_draws, run_or_sha, note) and DRAWS_KEY.csv.gz (per draw, paired, the headline keys).

Arms: none (no migration, the default before D-PILZ-MERGE-REMOTE-01), drawn (m drawn per draw, the new default), cts (0.64, CTS's
one-fifth net cut read at our rule_reach central 0.55). Rows per arm, and paired per-draw differences drawn - none and cts - none
(diff_drawn, diff_cts). Percentiles are of the per-draw values (5th, 50th, 95th); differences are paired per draw, never
median-minus-median.

Usage: python validation/pilz/merge_remote/src/summarise.py DIR
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]
QS = (5, 50, 95)
SD_LABEL = {"fu": "frontier-usable (model.stock_def fu, the config's default)", "all": "all chips (model.stock_def all)"}


def q(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return [float(v) for v in np.percentile(x, QS)], len(x)


def main(d):
    d = Path(d)
    D, meta = pd.read_csv(d / "DRAWS.csv"), json.loads((d / "meta.json").read_text())
    run = f"pilz-merge-remote seeds {'-'.join(map(str, meta['seeds']))} x {meta['n']} at {meta['git_head']}{' (dirty)' if meta['tree_dirty'] else ''}"
    R = []

    def add(key, quantity, arm, sd, date, unit, x, note=""):
        (p05, p50, p95), n = q(x)
        R.append(dict(key=key, quantity=quantity, arm=arm, stock_def=sd, date=date, unit=unit, p05=p05, p50=p50, p95=p95, n_draws=n, run_or_sha=run, note=note))

    def block(key, quantity, date, unit, col, note=""):
        for sd in meta["stockdefs"]:
            base = D[f"{col}_none_{sd}"]
            for arm in meta["arms"]:
                add(key, quantity, arm, sd, date, unit, D[f"{col}_{arm}_{sd}"], note)
            for arm in meta["arms"]:
                if arm != "none":
                    add(key, quantity, f"diff_{arm}", sd, date, unit, D[f"{col}_{arm}_{sd}"] - base, f"paired per draw ({arm} - none). " + note)

    add("m_drawn", "US-site migration share m as drawn (nonfab.rented.us_migr.m_drawn)", "drawn", "", "", "share", D["m_drawn"], "the per-draw input")
    add("m_cts", "CTS's one-fifth net cut read at our rule_reach central (nonfab.rented.us_migr.m_cts)", "cts", "", "", "share", np.full(len(D), 0.64), "a point (D-RS-USS-02 item 1)")
    mo = "months behind China's no-new-controls path (installed)"
    pk = "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)"
    block("delay_ndaa_2028", pk, "end-2028Q4", mo, "delay_ndaa_2028", "A2's key")
    block("delay_ndaa_2030", pk, "end-2030Q4", mo, "delay_ndaa_2030", "the article headline key")
    block("delay_ndaa_q16", pk, "cut + 16 q", mo, "delay_q16")
    block("delay_ndaa_q28", pk, "cut + 28 q", mo, "delay_q28")
    for lev, lab in (("baseline", "no-new-controls"), ("shocked", "FY27 NDAA package")):
        for y in ("2026", "2027", "2028", "2030"):
            block(f"stock_{lev}_{y}", f"China installed stock, {lab} (all sources)", f"end-{y}", "M H100e", f"stock_{lev}_{y}")
            block(f"stock_rented_{lev}_{y}", f"China installed stock, compute rented abroad (incl. migrated), {lab}", f"end-{y}", "M H100e", f"stock_rented_{lev}_{y}")
    out = pd.DataFrame(R)
    out["stock_def"] = out["stock_def"].map(lambda s: SD_LABEL.get(s, s))
    out.to_csv(OUT / "RESULTS.csv", index=False)
    keep = ["seed", "draw", "m_drawn", "rule_reach"] + [c for c in D.columns if c.startswith(("delay_ndaa_2030", "delay_ndaa_2028", "stock_baseline_2030", "stock_shocked_2030", "stock_baseline_2027"))]
    D[keep].to_csv(OUT / "DRAWS_KEY.csv.gz", index=False)
    (OUT / "RUN_META.json").write_text(json.dumps(meta, indent=1))
    print(out[out.key.isin(["delay_ndaa_2030", "stock_baseline_2030", "m_drawn"])].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
