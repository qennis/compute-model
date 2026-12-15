"""Integration A3 (D-RS-INT-A3-04): the responses gate (pipeline.validation.a3_responses) on ALL six p x operating-point slices, and today's names against the
canonical run p6-3a18d479370d on every slice.

1. The gate (pipeline.validation.a3_responses.run_gate): the realloc set and every flag response (FLAG_GATE, incl. takeover_no_unlock
   and resp_teardown_denial) at all six slices, library combos against today's names on the same draws (seed 1, 1,000), bit for bit.
   -> validation/restructure/int_a3/A3_RESPONSES_REPRO_all_slices.csv (+ _months.csv)
2. Canonical comparison, read off the gate's own today's-names stack of the realloc set (the eight headline pairs: M, M-mix, M-floor,
   M-full x TC and their -fold x TCf), series delay_china_installed, delay_west_installed, relative_installed, q 4..28:
     * every slice: the five quantiles (p05, p25, p50, p75, p95, as model.p5out computes them) against the slice's headline_table5.csv
       (the run keeps per-draw values for the lead slice only);
     * the lead slice also per draw against p5_draws.csv.
   -> CANON_A3_all_slices_vs_p6-3a18d479370d.csv
3. Attribution of the West / relative differences (as D-RS-INT-06): the same eight pairs today's names with the West inputs as the
   canonical run had them: model.west_reroute instant (the code's default before D360's clock), the D359 / D361 rows at their values
   before (tests/test_west_retal.py W2R_BEFORE) and west.gate0 at its pre-D-RS-C2-G0 range (0.08 | 0.13 | 0.2).
   -> CANON_A3_all_slices_pinned_vs_p6-3a18d479370d.csv

Usage: python -m pipeline.validation.int_a3_gate [--index build/draws/draw_parameters.parquet] [--workers 1] [--skip-gate]
"""

from __future__ import annotations

import argparse
import copy
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "int_a3"
CANON = ROOT / "runs" / "p6-3a18d479370d"
SERIES = ("delay_china_installed", "delay_west_installed", "relative_installed")
KS = (4, 8, 12, 16, 20, 24, 28)
PAIRS = [
    ("M", "TC"),
    ("M-mix", "TC"),
    ("M-floor", "TC"),
    ("M-full", "TC"),
    ("M-fold", "TCf"),
    ("M-mix-fold", "TCf"),
    ("M-floor-fold", "TCf"),
    ("M-full-fold", "TCf"),
]
QN = ("p05", "p25", "p50", "p75", "p95")


def compare(slice_tag, stack, how: str) -> list[dict]:
    """Compare the stacked series with the canonical run's slice headline (and per-draw values when present)."""
    from model import phase2

    sl = f"slice_p-{slice_tag[0]}_op-{slice_tag[1]}"
    head = pd.read_csv(CANON / sl / "headline_table5.csv", float_precision="round_trip")
    head = head[head.cert == head.cert.iloc[0]]  # the config's own certification scenario (plain names)
    per = None
    if (CANON / sl / "p5_draws.csv").exists():
        per = pd.read_csv(CANON / sl / "p5_draws.csv", float_precision="round_trip")
    rows = []
    for a, r in PAIRS:
        if (a, r) not in stack:
            continue
        for s in SERIES:
            x = np.asarray(stack[a, r][s])
            q = np.quantile(x, phase2.QS, axis=0)
            h = head[(head.allied == a) & (head.retaliation == r) & (head.series == s)].set_index("q_since_cut")
            if h.empty:
                rows.append(dict(how=how, slice=sl, pair=f"{a} / {r}", series=s, note="not in the canonical table"))
                continue
            mine = np.array([[q[i, k] for i in range(5)] for k in KS])
            can = h.loc[list(KS), list(QN)].to_numpy()
            d = np.abs(mine - can)
            row = dict(
                how=how,
                slice=sl,
                pair=f"{a} / {r}",
                series=s,
                draws=len(x),
                quantiles_bit_for_bit=bool(np.array_equal(mine, can)),
                quantile_cells_differing=int((d > 0).sum()),
                quantile_max_abs_diff=float(d.max()),
                p50_q16_here=float(np.median(x[:, 16])),
                p50_q16_canon=float(h.loc[16, "p50"]),
            )
            if per is not None:
                cols = [f"{a}|{r}|{s}|{k}" for k in KS]
                if all(c in per for c in cols):
                    y = per[cols].to_numpy()
                    xx = x[:, list(KS)]
                    dd = np.abs(xx - y)
                    row.update(
                        per_draw_bit_for_bit=bool(np.array_equal(xx, y)), draws_differing=int((dd > 0).any(axis=1).sum()), per_draw_max_abs_diff=float(dd.max())
                    )
            rows.append(row)
    return rows


def pinned(cfg, table, grid, slices, workers) -> list[dict]:
    """The pinned attribution runs at the given slices."""
    from model import phase2
    from model.p6out import slice_cfg

    t = table.copy()
    src = (ROOT / "tests/test_west_retal.py").read_text()
    i = src.index("W2R_BEFORE = {")
    j = src.index("}", src.index('"west.wf6.reroute"', i)) + 1
    w2r = eval(src[i + len("W2R_BEFORE = ") : j])
    for r, v in w2r.items():
        t.loc[r, ["value_low", "value_central", "value_high"]] = list(v)
    t.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    rows = []
    for sl in slices:
        c = slice_cfg(
            dict(
                cfg,
                model=dict(cfg["model"], west_reroute="instant"),
                phase2=dict(cfg["phase6"], report={"x": [list(p) for p in PAIRS]}),
                morris=dict(cfg["morris"], workers=workers),
            ),
            *sl,
        )
        _, _, st, _ = phase2.ensemble(t, c, grid, keep=list(SERIES))
        rows += compare(sl, st, "pinned: west_reroute instant + W2R_BEFORE rows + gate0 0.08|0.13|0.2")
        print(f"pinned {sl}: done", flush=True)
    return rows


def main(argv=None):
    """Command line: the responses gate on all six slices and the pinned attribution runs."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--index", default=str(ROOT / "build/draws"))
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--skip-gate", action="store_true", help="only the pinned attribution runs")
    a = ap.parse_args(argv)
    os.environ.setdefault("MATCH_WORKERS", str(a.workers))
    from model.core import apply_overrides, load_params, make_grid
    from pipeline.validation import a3_responses as a3

    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    sl = cfg["phase6"]["slices"]
    slices = [(p, op) for p in sl["p"] for op in sl["smic_op"]]
    OUT.mkdir(parents=True, exist_ok=True)
    canon_rows = []

    def on_old(tag, slice_tag, variant, st):
        if tag == "realloc":
            canon_rows.extend(compare(slice_tag, st, "today's names (= the library combos, gate)"))
            pd.DataFrame(canon_rows).to_csv(OUT / "CANON_A3_all_slices_vs_p6-3a18d479370d.csv", index=False)

    if not a.skip_gate:
        repro, months = a3.run_gate(slices, a.index, a.workers, flag_slices=slices, on_old=on_old)
        repro.to_csv(OUT / "A3_RESPONSES_REPRO_all_slices.csv", index=False)
        months.to_csv(OUT / "A3_RESPONSES_REPRO_all_slices_months.csv", index=False, float_format="%.6g")
        bad = repro[~repro.bit_identical]
        print(f"gate: {len(repro)} series, {repro.combo.nunique()} combos, {repro.slice.nunique()} slices; not bit-identical: {len(bad)}")
        print(repro.groupby(["set", "slice"]).bit_identical.agg(["sum", "count"]).to_string())
        c = pd.DataFrame(canon_rows)
        print(c.groupby(["slice", "series"]).quantiles_bit_for_bit.agg(["sum", "count"]).to_string())
    dirs = [ROOT / cfg["params_dir"]] + [ROOT / d for d in a3.RESP_DIRS if (ROOT / d).is_dir()]
    table = apply_overrides(load_params(dirs), cfg.get("overrides"))
    cfg_w = copy.deepcopy(cfg)
    cfg_w["stochastic"] = dict(cfg["stochastic"])
    p = pd.DataFrame(pinned(cfg_w, table, make_grid(cfg["horizon"]), slices, a.workers))
    p.to_csv(OUT / "CANON_A3_all_slices_pinned_vs_p6-3a18d479370d.csv", index=False)
    print(p.groupby(["slice", "series"]).quantiles_bit_for_bit.agg(["sum", "count"]).to_string())


if __name__ == "__main__":
    main()
