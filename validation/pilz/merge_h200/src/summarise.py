"""PILZ-MERGE item 8 (h200): RESULTS.csv from run_h200.py's DRAWS.csv. For each metric: off (the rule before), land
(model.licensed_hk_stock land) and land - off paired per draw; median and 5th-95th percentiles over draws (never median minus median).
Usage: python validation/pilz/merge_h200/src/summarise.py RUN_DIR"""

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

OUT = Path(__file__).parents[1]


def main(run):
    run = Path(run)
    d = pd.read_csv(run / "DRAWS.csv")
    meta = json.loads((run / "meta.json").read_text())
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    sdef = cfg["model"].get("stock_def", "all")
    metrics = []
    for lev in ("baseline", "shocked"):
        for y in ("2026", "2027", "2028", "2030"):
            metrics.append((f"stock_{lev}_{y}", f"China installed stock end-{y}, {'no new controls' if lev == 'baseline' else 'ndaa_fy27_final'}", "M H100e"))
            if f"stock_licensed_{lev}_{y}_off" in d:
                metrics.append((f"stock_licensed_{lev}_{y}", f"of which licensed imports, end-{y}, {'no new controls' if lev == 'baseline' else 'ndaa_fy27_final'}", "M H100e"))
    for y in ("2028", "2030"):
        metrics.append((f"delay_ndaa_{y}", f"ndaa_fy27_final delay at end-{y} (calendar)", "months"))
    for k in (16, 28):
        metrics.append((f"delay_q{k}", f"ndaa_fy27_final delay at cut + {k} quarters", "months"))
    rows = []
    q = lambda s: (s.median(), s.quantile(0.05), s.quantile(0.95))  # noqa: E731
    for key, label, unit in metrics:
        a, b = d[f"{key}_off"], d[f"{key}_land"]
        r = dict(metric=key, label=label, unit=unit, stock_def=sdef, n_draws=len(d))
        for name, s in (("off", a), ("land", b), ("diff", b - a)):
            r[f"{name}_p50"], r[f"{name}_p5"], r[f"{name}_p95"] = (round(x, 4) for x in q(s))
        r["diff_share_nonzero"] = round(float(((b - a).abs() > 1e-12).mean()), 4)
        rows.append(r)
    admitted = d["h200.hk_stock_m"] * d["h200.hk_admit_2027"]
    rows.append(dict(metric="h200_admitted_2027_m", label="H200 admitted from the HK stock in 2027 (drawn, before netting and the cap)", unit="M H200",
                     stock_def=sdef, n_draws=len(d), land_p50=round(admitted.median(), 4), land_p5=round(admitted.quantile(0.05), 4), land_p95=round(admitted.quantile(0.95), 4)))
    out = pd.DataFrame(rows)
    out["git_head"], out["tree_dirty"], out["seeds"] = meta["git_head"], meta["tree_dirty"], " ".join(map(str, meta["seeds"]))
    out.to_csv(OUT / "RESULTS.csv", index=False)
    (OUT / "RUN_META.json").write_text(json.dumps(meta, indent=1))
    print(out[["metric", "off_p50", "land_p50", "diff_p50", "diff_p5", "diff_p95"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
