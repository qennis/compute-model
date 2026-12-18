"""PILZ-MERGE item 10 (D-PILZ-MERGE-ALLCOMPUTE-01a): validation/pilz/merge_allc/STOCK_DEFINITIONS.csv, one labelled headline definition of
China's AI-chip stock and every other definition as a named sensitivity, from stock_definitions.py's STOCK_LEVELS_raw.csv and meta.json.

Usage (worktree root): python validation/pilz/merge_allc/src/build_stock_definitions.py RUN_DIR
Writes validation/pilz/merge_allc/STOCK_DEFINITIONS.csv and copies RUN_DIR's STOCK_LEVELS_raw.csv and meta.json beside it.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[1]

# definition id in the run -> (role, name, label for captions / axes, config, lanes' numbers it corresponds to, note)
DEFS = {
    "headline": (
        "HEADLINE",
        "All chips (model.stock_def all)",
        "China AI-chip stock, all chips, H100-equivalents, installed",
        "configs/toy.yaml default (model.stock_def all; stock_scope with_offshore)",
        "",
        "Every AI accelerator China holds or rents abroad, at full value, no cluster-size or owner filter: like for like with the US "
        "side (every US chip installed in the US) and with CTS. An upper bound on frontier-relevant compute; idleness and placement "
        "are in compute in use, not here. Ruling D-PILZ-MERGE-ALLCOMPUTE-01. The lane's 6.1 (allcompute 'all') is this definition "
        "before the merge.",
    ),
    "stock_fu_t2k": (
        "SENSITIVITY",
        "Frontier-usable stock, clusters of 2,000+ accelerators (old published basis)",
        "China AI-chip stock in clusters of 2,000+ accelerators at frontier-class owners, H100-equivalents, installed",
        "variant stock_fu_t2k (stock_def fu, fu_threshold T2k)",
        "3.3M (smuggling lane and the published export china_installed_total; also chipgain's checker in M H100e); "
        "3.4M (allcompute lane's 'old' column: the same quantity, median 3.346 on 10,000 draws, printed 3.4 in its reply and "
        "D-PILZ-ALLCOMPUTE-02a, a rounding slip)",
        "The default before the merge. The US mirror must use the US share in clusters of 2,000+ (pilz/m-mirror).",
    ),
    "fu_1k": ("SENSITIVITY", "Frontier-usable stock, clusters of 1,000+", "China AI-chip stock in clusters of 1,000+ accelerators, H100e, installed",
              "variant fu_1k (stock_def fu, fu_threshold T1k)", "", "Threshold sensitivity (Q4-P01)."),
    "fu_10k": ("SENSITIVITY", "Frontier-usable stock, clusters of 10,000+", "China AI-chip stock in clusters of 10,000+ accelerators, H100e, installed",
               "variant fu_10k (stock_def fu, fu_threshold T10k)", "", "Threshold sensitivity (Q4-P01)."),
    "stock_pen_s1": (
        "SENSITIVITY (conditional)",
        "Penalised stock, scenario S1: inference-only offload, no island pretraining",
        "China AI-chip stock, small-cluster chips discounted (S1: inference offload only), H100e, installed",
        "variant stock_pen_s1 (stock_def fu_pen, small_cluster_d s1)", "",
        "d per draw from the judge's formula; conditional on its assumption (q = 0, v_rem = 0); not central.",
    ),
    "stock_pen_s2": (
        "SENSITIVITY (conditional)",
        "Penalised stock, scenario S2: plus island pretraining at the DiLoCo penalty",
        "China AI-chip stock, small-cluster chips discounted (S2: inference offload and island pretraining), H100e, installed",
        "variant stock_pen_s2 (stock_def fu_pen, small_cluster_d s2)", "",
        "Conditional on q = 0 and on island pretraining at frontier scale (no documented case); not central, not a lower bound.",
    ),
    "stock_pen_s3": (
        "SENSITIVITY (conditional)",
        "Penalised stock, scenario S3: experiments offloadable too",
        "China AI-chip stock, small-cluster chips discounted (S3: experiments offloadable), H100e, installed",
        "variant stock_pen_s3 (stock_def fu_pen, small_cluster_d s3)", "",
        "Conditional on q = conv.scv.q_other 0|0.5|1, which no source gives; not central.",
    ),
    "stock_in_china": (
        "SENSITIVITY",
        "All chips physically in China (no compute rented abroad)",
        "China AI-chip stock in China, all chips, H100e, installed (excl. compute rented abroad)",
        "variant stock_in_china (stock_scope in_china on the default)", "", "Scope sensitivity (Q18).",
    ),
    "pen_lane_retired": (
        "RETIRED (not reported)",
        "Lane's penalised stock, d = conv.small_cluster_value 0.02|0.5|1.0",
        "",
        "stock_def fu_pen, fu_threshold T2k, small_cluster_d row",
        "4.7M (allcompute lane's 'new' headline candidate, D-PILZ-ALLCOMPUTE-02a)",
        "Retired by D-PILZ-MERGE-ALLCOMPUTE-01 (the 0.5 is a judgement, not a derivation). Listed only to map the lane's number.",
    ),
}
NOT_A_DEFINITION = dict(
    definition_id="chipgain_model_units",
    role="NOT A DEFINITION (unit error)",
    name="Chipgain lane's 'stock' rows: run['C'] in model units",
    label="",
    config="validation/pilz/chipgain/RESULTS.csv stock_* rows (pilz/chipgain)",
    lane_numbers="6.7M (chipgain lane, end-2026)",
    note="The frontier-usable T2k stock (package arm) in the model's internal unit (quarters of t=0 chip output x rate0), never "
    "converted to M H100e and mislabelled 'M H100e'; about 2.0x the M H100e value (seed 1: 6.73 model units = 3.33M H100e; "
    "checker CHECK.csv item 5b, working notes not shipped). Its per-draw ratios are unaffected. Not to be "
    "published as a level; it is not the all-chips stock either, although it is close to it.",
)


def fmt(r):
    return f"{r.p50:.2f} ({r.p05:.2f}-{r.p95:.2f})"


def main(run_dir):
    run = Path(run_dir)
    R = pd.read_csv(run / "STOCK_LEVELS_raw.csv", dtype={"year": str, "arm": str})
    meta = json.loads((run / "meta.json").read_text())
    n = int(R.n_draws.max())
    rows = []
    for d, (role, name, label, cfg, lanes, note) in DEFS.items():
        for arm, arm_name in (("nnc", "no new controls"), ("pkg", "FY27 NDAA package (ndaa_fy27_final, static China)")):
            row = dict(definition_id=d, role=role, name=name, label=label, config=cfg, arm=arm_name)
            for y in ("2026", "2027", "2030"):
                lv = R[(R.definition == d) & (R.arm == arm) & (R.year.astype(str) == y) & (R.stat == "level_mh100e")].iloc[0]
                rt = R[(R.definition == d) & (R.arm == arm) & (R.year.astype(str) == y) & (R.stat == "ratio_to_headline_per_draw")].iloc[0]
                row[f"end{y}_p50"], row[f"end{y}_p05"], row[f"end{y}_p95"] = round(lv.p50, 3), round(lv.p05, 3), round(lv.p95, 3)
                row[f"end{y}_text"] = fmt(lv)
                row[f"end{y}_ratio_to_headline_per_draw"] = "" if d == "headline" else fmt(rt)
            dd = R[(R.definition == d) & (R.stat == "small_cluster_value_d")]
            row["small_cluster_value_d"] = fmt(dd.iloc[0]) if len(dd) else ""
            row["lane_numbers"] = lanes if arm == "nnc" else ""
            row["note"] = note
            row["unit"] = "M H100e"
            row["n_draws"] = n
            row["run"] = f"seeds {','.join(map(str, meta['seeds']))} x {meta['n']} draws at commit {meta['head']}"
            rows.append(row)
    rows.append(dict(NOT_A_DEFINITION, arm="", unit="model units, not M H100e", n_draws="", run=""))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "STOCK_DEFINITIONS.csv", index=False)
    shutil.copy(run / "STOCK_LEVELS_raw.csv", OUT / "STOCK_LEVELS_raw.csv")
    shutil.copy(run / "meta.json", OUT / "meta.json")
    print(out[["definition_id", "arm", "end2026_text", "end2027_text", "end2030_text"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
