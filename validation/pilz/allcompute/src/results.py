"""RESULTS.csv for PILZ-1234 lane 3 from allcompute.py's RESULTS_raw.csv: the article's keys under the published basis (old: stock_def
fu, T2k), the ruled headline candidate (new: stock_def fu_pen, D-PILZ-ALLCOMPUTE-02) and the all-chips stock (all), with the paired
per-draw moves (diff = variant - old on the same draw).
usage: python validation/pilz/allcompute/src/results.py RAW_DIR OUT_CSV"""

import json
import sys
from pathlib import Path

import pandas as pd

E = {"ndaa_fy27_final": "ndaa", "match_ndaa10323": "match10323"}
VAR = {"fu": "old", "pen": "new", "all": "all", "diff_pen_minus_fu": "diff", "diff_all_minus_fu": "diff_all"}
BASIS = {"fu": "frontier-usable T2k (stock_def fu)", "pen": "penalised all-compute (stock_def fu_pen, d = conv.small_cluster_value 0.2|0.5|0.9)", "all": "all chips (stock_def all)"}


def _sens(key):
    """D-PILZ-ALLCOMPUTE-03: the symmetric sensitivity rows (the US scaled by an assumed large-cluster share)."""
    base, sh = key.rsplit("_us", 1)
    arm = "nnc" if "_nnc_" in base else "ndaa"
    kind = "multiple" if base.startswith("multiple") else "lead_years"
    q = ("US installed / China's" if kind == "multiple" else "years since the US had China's installed level") + (
        f", SENSITIVITY (ASSUMPTION, no evidence row): the US on China's definition, its all-chips count x an assumed {int(sh)}% share in "
        "large frontier-class clusters (under new: + d x the rest, the same per-draw discount)")
    return f"{kind}_{arm}_2030_us{sh}", q, "end-2030", "x" if kind == "multiple" else "years"


def name(entry, key):
    """(article key, quantity, date, unit) for one raw key, or None if the article has no such key."""
    s = E[entry]
    pk = "ndaa" if entry == "ndaa_fy27_final" else s
    if key.startswith("delay_"):
        h = key.split("_")[1]
        date = f"end-{h}" if h.isdigit() else h
        return f"delay_{s}_{h}", f"China's delay, {entry} (static China), months behind its own no-new-controls path", date, "months"
    if key.startswith("china_installed_"):
        _, _, arm, y = key.split("_")
        a = "nnc" if arm == "nnc" else pk
        if arm == "nnc" and entry != "ndaa_fy27_final":
            return None
        return f"china_installed_{a}_{y}", f"China's installed AI compute, {'no new controls' if arm == 'nnc' else entry}", f"end-{y}", "M H100e"
    if entry != "ndaa_fy27_final":
        return None
    if "_us" in key:
        return _sens(key)
    if key.startswith("lead_years_added"):
        return "lead_years_added_ndaa_2030", "years added to the US lead by the package at end-2030 (per run)", "end-2030", "years"
    if key.startswith("lead_years_"):
        _, _, arm, y = key.split("_")
        return f"lead_years_{'nnc' if arm == 'nnc' else 'ndaa'}_{y}", "years since the US alone had China's installed level (US: all chips installed in the US)", f"end-{y}", "years"
    if key.startswith("multiple_"):
        _, arm, y = key.split("_")
        return f"multiple_{'nnc' if arm == 'nnc' else 'ndaa'}_{y}", "US installed AI compute / China's (US: all chips installed in the US)", f"end-{y}", "x"
    return None


def main(raw, out):
    R = pd.read_csv(Path(raw) / "RESULTS_raw.csv")
    meta = json.loads((Path(raw) / "meta.json").read_text())
    rows = []
    for r in R.itertuples():
        if r.variant not in VAR:
            continue
        nm = name(r.entry, r.key)
        if nm is None:
            continue
        k, q, d, u = nm
        v = r.variant.replace("diff_", "").replace("_minus_fu", "")
        note = BASIS.get(v, "") if not r.variant.startswith("diff") else f"paired per draw: {BASIS[v]} minus frontier-usable T2k"
        rows.append(dict(key=k, quantity=q, variant=VAR[r.variant], date=d, unit=u, p05=r.p05, p50=r.p50, p95=r.p95, n_draws=r.n_draws, run_or_sha=r.run_or_sha, note=note))
    df = pd.DataFrame(rows)
    order = {"old": 0, "new": 1, "diff": 2, "all": 3, "diff_all": 4}
    df = df.sort_values(["key", "variant"], key=lambda c: c.map(order) if c.name == "variant" else c, kind="stable")
    df.to_csv(out, index=False, float_format="%.6g")
    print(len(df), "rows; checks", meta["checks"] and max(max(v.values()) for v in meta["checks"].values()))


if __name__ == "__main__":
    main(*sys.argv[1:3])
