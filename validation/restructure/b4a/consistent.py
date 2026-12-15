"""D-RS-B4A-04: the effect of option C, model.fleet_wear consistent, against anchored (v1, the default), shared and
by_group, on seed 1 x 10,000 of the grid's draw index (the lead slice), the registered pairs x realloc none / mix / full / floor, one
process (to bound memory); per-draw values kept in the scratch npz for any explanation. Per setting and combo: relative / China delay_installed at q16 / q28 (p50; paired p05 / p50 / p95 against v1),
out["rest"] p50 at q16 / q28 (1 - rest_loss), rest_loss p50, realloc_cost 2030 (USD million; direct and paired, p50 and share
negative), fade_loss_rest 2030 (USD million, p50).

    python validation/restructure/b4a/consistent.py [--seed 1] [--n 10000] [--scratch DIR]   # writes .../b4a/CONSISTENT_MEASURE.csv
    python validation/restructure/b4a/consistent.py sizes SCRATCH/consistent_s1_n10000.npz   # writes .../b4a/CONSISTENT_SLICE_SIZES.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.paths import data_dir  # noqa: E402

OUT = ROOT / "validation" / "restructure" / "b4a"
SETTINGS = ("anchored", "consistent", "shared", "by_group")
REALLOC = ("realloc_none", "realloc_mix", "realloc_full", "realloc_floor")
QS = (16, 28)


def sizes(npz, out_csv):
    """Each named slice against the default (consistent, D-RS-B4A-05): relative and China months, paired slice - default (p05 / p50 /
    p95), from the per-draw values the run kept; writes CONSISTENT_SLICE_SIZES.csv."""
    z = np.load(npz)
    rows = []
    for key in sorted({k.split("|")[1] for k in z.files if k.startswith("consistent|")}):
        for st in ("anchored", "shared", "by_group"):
            row = dict(combo=key, slice={"anchored": "fleet_wear_anchored_v1"}.get(st, f"fleet_wear_{st}"), against="consistent (default)")
            for side in ("relative", "china"):
                for q in QS:
                    d = z[f"{st}|{key}|{side}_q{q}"] - z[f"consistent|{key}|{side}_q{q}"]
                    row[f"{side}_q{q}_p05"], row[f"{side}_q{q}_p50"], row[f"{side}_q{q}_p95"] = np.quantile(d, [0.05, 0.5, 0.95])
            rows.append(row)
    pd.DataFrame(rows).to_csv(out_csv, index=False, float_format="%.6g")


def main():
    """Run the consistent-wear measurement (or the 'sizes' sub-command) and write its CSV."""
    if sys.argv[1:2] == ["sizes"]:
        return sizes(sys.argv[2], OUT / "CONSISTENT_SLICE_SIZES.csv")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--scratch", default=str(data_dir() / "restructure_b4a"))
    a = ap.parse_args()
    from econ.china_econ import params as cep
    from econ.china_econ import rest
    from grid import build as gb
    from model import bseries
    from model.core import sampling_args
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    Pl = gb.plan(lib, cfg0)
    cs = [
        dict(c, regime="hold" if (c["policy"], c["retal"]) == gb.HEADLINE else "fold", realloc=c["responses"][0])
        for c in Pl["core"]
        if (c["policy"], c["retal"]) in (gb.HEADLINE, gb.FOLD_PAIR) and len(c["responses"]) == 1 and c["responses"][0] in REALLOC
    ]
    assert len(cs) == 8
    grp = cs
    assert len({json.dumps(c["cfg_model"], sort_keys=True) for c in grp}) == 1
    P = gb.batch_P(table, cfg0, a.seed, a.n)
    E = cep.draws(a.n, a.seed, sampling_args(cfg0)[0])
    value = np.asarray(E["econ.cn.rest_value_usd_bn_yr"], float)
    allied = {gb._scen(c): c["c_A"] for c in grp}
    retal = {"R0": {}}
    for c in grp:
        retal[c["retal"]] = dict(gb._mi(lib, c["retal"]).c_Z)
    pairs = list(dict.fromkeys((gb._scen(c), c["retal"]) for c in grp))
    D = {}
    for st in SETTINGS:
        cfg = dict(
            cfg0,
            model=dict(cfg0["model"], **grp[0]["cfg_model"], fleet_wear=st),
            phase2={"headline": pairs[0][0], "allied": allied, "retaliation": retal, "report": {"grid": [list(p) for p in pairs]}},
        )
        ser, _ = bseries.series(P, cfg, grid, pairs)
        cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
        for c in grp:
            s, k = ser[(gb._scen(c), c["retal"])], c["combo"]
            d = D.setdefault((st, k), {})
            for q in QS:
                d[f"relative_q{q}"], d[f"china_q{q}"] = s["relative_installed"][:, q], s["delay_china_installed"][:, q]
                d[f"rest_q{q}"] = 1 - s["rest_loss"][:, q]
            d["rest_loss"], d["rest_loss_cut"], d["fade_loss_rest"] = s["rest_loss"], s["rest_loss_cut"], s.get("fade_loss_rest")
        D[(st, "_cut")] = cut
        del ser
        print(f"[b4a consistent] {st} done", flush=True)
    rows = []

    def usd2030(share, st):
        yrs, usd, cov = rest.annual_usd(share, value, D[(st, "_cut")], gb.START_YEAR)
        j = [i for i, y in enumerate(yrs) if int(y) == 2030 and cov[i]]
        return usd[:, j[0]] * 1e3 if j else None

    for c in grp:
        k = c["combo"]
        none = next(x["combo"] for x in grp if x["regime"] == c["regime"] and x["realloc"] == "realloc_none")
        for st in SETTINGS:
            d, v1 = D[(st, k)], D[("anchored", k)]
            row = dict(combo=k, regime=c["regime"], realloc=c["realloc"], setting=st, n_draws=a.n)
            for q in QS:
                for side in ("relative", "china"):
                    x, y = d[f"{side}_q{q}"], v1[f"{side}_q{q}"]
                    row[f"{side}_q{q}_p50"] = np.median(x)
                    dd = x - y
                    row[f"{side}_q{q}_minus_v1_p05"], row[f"{side}_q{q}_minus_v1_p50"], row[f"{side}_q{q}_minus_v1_p95"] = np.quantile(dd, [0.05, 0.5, 0.95])
                row[f"rest_out_q{q}_p50"] = np.median(d[f"rest_q{q}"])
                row[f"rest_loss_q{q}_p50"] = 1 - row[f"rest_out_q{q}_p50"]
            for reading, sh in (("direct", d["rest_loss"] - d["rest_loss_cut"]), ("paired", d["rest_loss"] - D[(st, none)]["rest_loss_cut"])):
                u = usd2030(sh, st)
                if u is not None:
                    row[f"realloc_cost_2030_{reading}_p50"], row[f"realloc_cost_2030_{reading}_share_negative"] = np.median(u), float(np.mean(u < -1e-9))
            if d["fade_loss_rest"] is not None:
                u = usd2030(d["fade_loss_rest"], st)
                row["fade_loss_rest_2030_p50"] = np.median(u) if u is not None else np.nan
            rows.append(row)
    out = pd.DataFrame(rows)
    np.savez(
        Path(a.scratch) / f"consistent_s{a.seed}_n{a.n}.npz",
        value=value,
        **{f"{st}|{k}|{name}": v for (st, k), d in D.items() if k != "_cut" for name, v in d.items() if v is not None},
    )
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "CONSISTENT_MEASURE.csv", index=False, float_format="%.6g")
    cols = [
        "combo",
        "setting",
        "relative_q16_p50",
        "relative_q28_p50",
        "relative_q16_minus_v1_p50",
        "relative_q28_minus_v1_p50",
        "rest_out_q16_p50",
        "realloc_cost_2030_direct_p50",
        "realloc_cost_2030_paired_p50",
        "realloc_cost_2030_paired_share_negative",
        "fade_loss_rest_2030_p50",
    ]
    print(out[[c for c in cols if c in out]].round(3).to_string())


if __name__ == "__main__":
    main()
