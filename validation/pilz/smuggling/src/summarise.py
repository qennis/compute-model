"""Summarise a run_smuggling.py output DIR into validation/pilz/smuggling/: RESULTS.csv (key, quantity, variant old | new | diff,
date, unit, p05, p50, p95, n_draws, run_or_sha, note), FLOWS_BY_YEAR.csv, CSA_TIMING.csv and DRAWS_KEY.csv.gz (per draw, paired).
old = model.smuggled_anchor fab (the reference config), new = world; diff = new - old per draw (paired).

Usage: python validation/pilz/smuggling/src/summarise.py DIR
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]
QS = (5, 50, 95)


def q(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return [float(v) for v in np.percentile(x, QS)], len(x)


def main(d):
    d = Path(d)
    D, F, meta = pd.read_csv(d / "DRAWS.csv"), pd.read_csv(d / "FLOWS.csv"), json.loads((d / "meta.json").read_text())
    run = f"pilz-smuggling seeds {'-'.join(map(str, meta['seeds']))} x {meta['n']} at {meta['git_head']}{' (dirty)' if meta['tree_dirty'] else ''}"
    R = []

    def add(key, quantity, var, date, unit, x, note=""):
        (p05, p50, p95), n = q(x)
        R.append(dict(key=key, quantity=quantity, variant=var, date=date, unit=unit, p05=p05, p50=p50, p95=p95, n_draws=n, run_or_sha=run, note=note))

    def trio(key, quantity, date, unit, col, note=""):
        o, n_ = D[f"{col}_fab"], D[f"{col}_world"]
        add(key, quantity, "old", date, unit, o, note)
        add(key, quantity, "new", date, unit, n_, note)
        add(key, quantity, "diff", date, unit, n_ - o, "paired per draw (new - old). " + note)

    m = "months behind China's no-new-controls path (frontier-usable installed)"
    trio(
        "delay_ndaa_2028",
        "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)",
        "end-2028Q4",
        m,
        "delay_ndaa_2028",
        "A2's key; old reproduces A2_draws exactly",
    )
    trio(
        "delay_ndaa_2030",
        "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)",
        "end-2030Q4",
        m,
        "delay_ndaa_2030",
        "the article headline key; old reproduces A2_draws exactly",
    )
    trio("delay_ndaa_q16", "China installed delay, FY27 NDAA package", "cut + 16 q", m, "delay_q16")
    trio("delay_ndaa_q28", "China installed delay, FY27 NDAA package", "cut + 28 q", m, "delay_q28")
    trio("delay_csa_2028", "China installed delay, Chip Security Act alone (csa_ndaa10301)", "end-2028Q4", m, "delay_csa_2028", "A2's delay_csa10301 key")
    trio("delay_csa_2030", "China installed delay, Chip Security Act alone (csa_ndaa10301)", "end-2030Q4", m, "delay_csa_2030", "A2's delay_csa10301 key")
    for lev, lab in (("baseline", "no-new-controls"), ("shocked", "FY27 NDAA package")):
        for y in ("2026", "2027", "2028", "2030"):
            trio(f"stock_{lev}_{y}", f"China installed stock, {lab} (frontier-usable, all sources)", f"end-{y}", "M H100e", f"stock_{lev}_{y}")
            trio(
                f"stock_smuggled_{lev}_{y}",
                f"China installed stock from smuggled chips, {lab} (frontier-usable)",
                f"end-{y}",
                "M H100e",
                f"stock_smuggled_{lev}_{y}",
            )
    for y in range(2026, 2031):
        w = F[(F.year == y) & (F.anchor == "world")].sort_values(["seed", "draw"])
        o = F[(F.year == y) & (F.anchor == "fab")].sort_values(["seed", "draw"])
        add(
            f"world_volume_{y}",
            "Global AI-chip volume (West core: US-designed + Chinese designers' shipments)",
            "both",
            str(y),
            "M H100e a year",
            w.world_h100e_m,
            "the same draws under old and new",
        )
        lab = "gross smuggled inflow, no-new-controls path, before reach (all chips, not the FU share)"
        if y >= 2027:
            add(f"smuggled_flow_{y}", lab, "old", str(y), "M H100e a year", o.smuggled_h100e_m)
        add(
            f"smuggled_flow_{y}",
            lab,
            "new",
            str(y),
            "M H100e a year",
            w.smuggled_h100e_m,
            "2026: the anchor year (outside the model's horizon)" if y == 2026 else "",
        )
        if y >= 2027:
            add(f"smuggled_flow_{y}", lab, "diff", str(y), "M H100e a year", w.smuggled_h100e_m.values - o.smuggled_h100e_m.values, "paired per draw")
        add(f"smuggled_share_{y}", "smuggled inflow / global AI-chip volume", "new", str(y), "share", w.smuggled_h100e_m.values / w.world_h100e_m.values)
        if y >= 2027:
            add(f"smuggled_share_{y}", "smuggled inflow / global AI-chip volume", "old", str(y), "share", o.smuggled_h100e_m.values / o.world_h100e_m.values)
    pd.DataFrame(R).to_csv(OUT / "RESULTS.csv", index=False)
    g = F.groupby(["anchor", "year"])
    fl = g[["world_h100e_m", "smuggled_h100e_m"]].quantile([0.05, 0.5, 0.95]).unstack()
    fl.columns = [f"{a}_p{int(round(b * 100)):02d}" for a, b in fl.columns]
    fl.reset_index().to_csv(OUT / "FLOWS_BY_YEAR.csv", index=False)
    c = D.groupby(["csa_quarter"]).size().rename("draws").reset_index()
    c["share"] = c.draws / len(D)
    cc = D.groupby(["cut_quarter", "csa_quarter"]).size().rename("draws").reset_index()
    cc["share"] = cc.draws / len(D)
    pd.concat([c.assign(cut_quarter="all"), cc]).to_csv(OUT / "CSA_TIMING.csv", index=False)
    keep = ["seed", "draw", "cut_quarter", "csa_quarter"] + [c_ for c_ in D.columns if c_.startswith(("delay_", "stock_baseline", "stock_shocked"))]
    D[keep].round(6).to_csv(OUT / "DRAWS_KEY.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    print(pd.DataFrame(R)[["key", "variant", "date", "p05", "p50", "p95"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
