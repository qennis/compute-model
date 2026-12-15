"""A STUB of the QX export (grid.build --export-series, D-RS-QX-01), in the layout of ~/match_wt/qexport/grid/build.py's
export_arrays / export_manifest: <combo>/s<seed>.npz + manifest.json. Synthetic numbers only, for
building and laying out the figures before the real export lands. Every figure rendered from it is watermarked STUB.
Run: python src/stub_export.py [OUTDIR]   (default work/figsg/stub_export)"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "stub_export"
HB = 2.52653
SRC = ("domestic", "licensed", "smuggled", "compliant", "stockpile", "rented_abroad")
LABELS = [f"{y}Q{q}" for y in range(2027, 2036) for q in range(1, 5)]
JL = LABELS.index("2030Q4")
NS, NQ = JL + 2, JL + 1  # china steps 0..16 (end-2026Q4 .. end-2030Q4); west / flows 0..15
COMBOS = ("baseline", "match_s4281+retal_tc", "match_ndaa6040+retal_tc", "match_measures_all+retal_tc")
DELAYS = ("delay_china_installed", "delay_west_installed", "relative_installed", "d_china", "d_west")
STRENGTH = {"match_s4281+retal_tc": 0.18, "match_ndaa6040+retal_tc": 0.10, "match_measures_all+retal_tc": 0.35}
SEEDS, N = (1, 2), 300


def one(combo, seed):
    """Synthetic arrays for one combo and seed."""
    rng = np.random.default_rng(1000 * seed + 7)  # same draws in every combo (paired), as the grid's shared draw index
    t_cn = np.arange(NS) / 4.0  # years after end-2026
    t_w = (np.arange(NQ) + 1) / 4.0
    g_cn = rng.lognormal(np.log(0.75), 0.25, N)[:, None]  # China log-growth a year
    g_us = rng.lognormal(np.log(0.70), 0.15, N)[:, None]
    cn0 = rng.lognormal(np.log(4.2), 0.3, N)[:, None]  # M H100e end-2026 (all sources)
    us0 = rng.lognormal(np.log(38.3), 0.2, N)[:, None]
    rent_sh = rng.uniform(0.15, 0.30, N)[:, None]
    base_cn = cn0 * np.exp(g_cn * t_cn[None, :])
    if combo.endswith("us_site_migration_cts"):
        base_cn = base_cn * (1 + 0.25 * rent_sh * np.minimum(t_cn, 1.0))
    cut = rng.integers(1, 4, N)
    k = STRENGTH.get(combo.replace("+us_site_migration_cts", ""), 0.0)
    stepidx = np.arange(NS)[None, :]
    eff = np.clip((stepidx - cut[:, None]) / 8.0, 0, None) * k * rng.uniform(0.5, 1.5, N)[:, None]
    shk_cn = base_cn * np.exp(-eff)
    base_us = us0 * np.exp(g_us * t_w[None, :])
    shk_us = base_us * np.exp(-0.01 * k * np.arange(NQ)[None, :] / 4)
    out = {"draw_ids": np.stack([np.full(N, seed), np.arange(N)], 1).astype(np.int64), "cut": cut.astype(np.int64)}
    for lev, cn in (("baseline", base_cn), ("shocked", shk_cn if k else base_cn)):
        out[f"china_installed_total_{lev}"] = cn
        out[f"china_in_use_total_{lev}"] = 0.8 * cn
        out[f"china_gw_installed_power_total_{lev}"] = cn * 0.0012
        shares = np.array([0.35, 0.15, 0.20, 0.03, 0.05])
        rest = cn * (1 - rent_sh)
        for s_, sh in zip(SRC[:-1], shares / shares.sum()):
            out[f"china_installed_{s_}_{lev}"] = rest * sh
        out[f"china_installed_rented_abroad_{lev}"] = cn * rent_sh
        out[f"china_added_q_total_{lev}"] = np.diff(cn, axis=1)[:, :NQ]
        for s_ in SRC[:-1]:
            out[f"china_added_q_{s_}_{lev}"] = np.clip(np.diff(out[f"china_installed_{s_}_{lev}"], axis=1)[:, :NQ], 0, None)
    for lev, us in (("baseline", base_us), ("shocked", shk_us)):
        if lev == "shocked" and not k:
            continue
        out[f"west_installed_{lev}"] = us * 1.13
        out[f"us_installed_{lev}"] = us
    out["us_installed_end2026_baseline"] = us0[:, 0]
    out["west_installed_end2026_baseline"] = us0[:, 0] * 1.13
    out["h100e_per_b300e"] = np.full(N, HB)
    d_cn = np.log(out["china_installed_total_shocked"] / out["china_installed_total_baseline"])
    months = np.where(stepidx >= cut[:, None], -d_cn / (g_cn) * 12, np.nan)
    out["delay_china_installed"] = months
    out["delay_west_installed"] = np.where(stepidx >= cut[:, None], 0.02 * k * 12 * stepidx / 4, np.nan)
    out["relative_installed"] = out["delay_china_installed"] - out["delay_west_installed"]
    out["d_china"], out["d_west"] = d_cn, np.zeros_like(d_cn)
    if combo == "baseline":
        out["cts_china_scope_all_baseline"] = base_cn * (1 - rent_sh) * 0.95
        out["cts_china_added_all_baseline"] = np.diff(base_cn, axis=1)[:, :NQ]
    return out


def main(OUT=OUT, mig=False):
    """Write the stub export (npz per combo and seed, plus manifest.json) under OUT."""
    arrays = {}
    for c in COMBOS:  # m064 is a full grid run (all combos and delays)
        d = OUT / c
        d.mkdir(parents=True, exist_ok=True)
        for s in SEEDS:
            xs = one(c + "+us_site_migration_cts" if mig else c, s)
            if c == "baseline":
                xs = {k: v for k, v in xs.items() if not k.endswith("_shocked") and k not in DELAYS}
            np.savez_compressed(d / f"s{s}.npz", **xs)
        arrays[c] = {a: {"shape_per_seed": list(v.shape)} for a, v in xs.items()}
    prev = ["2026Q4"] + LABELS
    m = {
        "decision": "STUB (FIGS-G); not D-RS-QX-01's output",
        "run_id": "STUB",
        "canonical": False,
        "seeds": list(SEEDS),
        "n": N,
        "files": "<combo>/s<seed>.npz",
        "quarter_labels": LABELS[: JL + 1],
        "regions": {"west_*": "US + allies", "us_*": "US alone"},
        "combos": {c: "stub" for c in COMBOS},
        "units": {"china_*/west_*/us_*/cts_* except gw lines": "M H100e (million H100-equivalents)", "delay_*, relative_installed": "months"},
        "columns": {
            "china_level": {"labels": [f"end-{prev[s]}" for s in range(NS)]},
            "china_flow": {"labels": [f"during-{LABELS[j]}" for j in range(NQ)]},
            "west_level": {"labels": [f"end-{LABELS[j]}" for j in range(NQ)]},
            "west_t0": {"labels": ["end-2026Q4"]},
            "delay": {
                "labels": [f"step{s}" for s in range(NS)],
                "china_instant": [f"end-{prev[s]}" for s in range(NS)],
                "west_instant": [f"end-{LABELS[s]}" for s in range(NS)],
            },
        },
        "arrays": arrays,
    }
    (OUT / "manifest.json").write_text(json.dumps(m, indent=1))
    print("stub written to", OUT)


if __name__ == "__main__":
    main()
    main(Path(str(OUT) + "_m064"), mig=True)
