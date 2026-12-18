"""PILZ-5 part B (lane wafer, D-PILZ-WAFER-02a): GAP_WHY-style decomposition of 2030 domestic AI-chip output, ours (old lumped row vs
the new split rows) against CTS, on the rows of cts_pack_2026-12-09/supporting/GAP_WHY.csv:
  1 level: output during 2027;  2 growth 2027 -> 2028;  3 logic capacity growth 2028 -> 2030 (W_L, annual means);
  4 compute per wafer start growth 2028 -> 2030 (chip gain, annual means), with 4a-4d the split's factors;  5 the rest (HBM gate and
  memory tiers: row-5 = output growth 2028 -> 2030 / (row 3 x row 4)).
Per draw (seeds 1-5 x n), the model's baseline built by baseline_path.py (exact for t >= 0), all chips, M H100e. Medians per row as
GAP_WHY did; log shares of the gap ln(CTS / ours) per row, CTS values as published in GAP_WHY.

Run: cd <worktree> && UV_PROJECT_ENVIRONMENT=.venv-uv NUMBA_NUM_THREADS=1 uv run --frozen python validation/pilz/wafer/gap_why.py [--n 2000]
Writes GAP_WHY_PILZ5.csv.

--pack-out DIR [--stock-def all|fu] (PILZ-MERGE prep, 18 Dec 2026): instead, write DIR/GAP_WHY.csv and DIR/GAP_WHY_PATH.csv in the CTS
pack's format (the rows and columns of cts_pack_2026-12-09/supporting/, plus a last column stock_def), our side computed from the
model as configured (gb.setup(): configs/toy.yaml defaults, every flag as set there), on the grid's own draws and its China-levels
post-processor, the same setup as d1_eval.py (validation/pilz/merge_cts/scripts): the domestic output is the levels'
added_q domestic, i.e. the export's china_added_q_domestic_baseline, on the stock definition --stock-def, else $MATCH_STOCK_DEF, else
the config's model.stock_def (the headline definition: stockdef.py). The HBM rows run the same draws again with model.hbm_cap off
(the old pack's "PROVISIONAL: export pending" probes, now computed). Rows 3 and 4 follow the config's chip-gain flags (chip_gain_form
lumped / factors, chip_growth_basis): compute per wafer start is made / chip_rate of the model's own run; under factors rows 4a-4d
carry our four factor indices. The CTS side is the CTS dict below (Pilz & Khan, CTS net assessment, pages as cited), as the 9 Dec
pack read it. --set-model KEY=VALUE (repeatable) sets a model flag as grid.build --set-model does. Not the export itself: numbers equal an export of the same code and flags on the same draws (seeds 1-5 x n).
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import baseline_path as bp  # noqa: E402
from backtest import factor_index  # noqa: E402

Q = np.arange(0, 16)  # 2027Q1 .. 2030Q4
YR = 2027 + Q // 4
CTS = {"1": 2.779, "2": 1.455, "3": 1.595, "4": 7.18, "4a": 1.583, "4b": 1.444, "4c": 1.157, "4d": 2.714, "5": 1.0, "total": 48.004}
LABEL = {
    "1": "Level: output during 2027 (M H100e)",
    "2": "Growth 2027 to 2028 (x)",
    "3": "Advanced-logic wafer capacity (W_L), growth 2028 to 2030 (x)",
    "4": "Compute per wafer start for AI, growth 2028 to 2030 (x)",
    "4a": "  of which (i) AI share of wafers (x)",
    "4b": "  of which (ii) die yield (x)",
    "4c": "  of which (iii) packaging yield (x)",
    "4d": "  of which (iv) compute per mm2 / per chip (x)",
    "5": "HBM / memory gate and the rest, change 2028 to 2030 (x)",
    "total": "TOTAL: domestic AI-chip output during 2030 (M H100e)",
}


# what a model run reads (pipeline/derivations writes params offline; pipeline/runs is the run registry, not read by a draw)
MODEL_PATHS = ("pipeline", ":(exclude)pipeline/derivations", ":(exclude)pipeline/runs", "grid/build.py", "grid/cts_dep.py", "configs", "params", "library")

def mean_y(x, y):
    return float(np.mean(x[YR == y]))


def per_draw(ctx, p, mode):
    if mode == "split":
        fi = {f: factor_index(p, f, Q) for f in ("ai_share", "die_yield", "pkg_yield", "per_area")}
        r = bp.path(ctx, p, Q, gain=(fi["ai_share"] * fi["die_yield"], fi["pkg_yield"] * fi["per_area"]))
    else:
        r = bp.path(ctx, p, Q)
        fi = None
    out = {y: float(r["mh100e"][YR == y].sum()) for y in (2027, 2028, 2030)}
    d = {
        "1": out[2027],
        "2": out[2028] / out[2027],
        "3": mean_y(r["W_L"], 2030) / mean_y(r["W_L"], 2028),
        "4": mean_y(r["chip_gain"], 2030) / mean_y(r["chip_gain"], 2028),
        "total": out[2030],
    }
    d["5"] = (out[2030] / out[2028]) / (d["3"] * d["4"])
    for k, f in (("4a", "ai_share"), ("4b", "die_yield"), ("4c", "pkg_yield"), ("4d", "per_area")):
        d[k] = mean_y(fi[f], 2030) / mean_y(fi[f], 2028) if fi else np.nan
    return d


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--out", default=HERE)
    ap.add_argument("--pack-out", default=None, help="write GAP_WHY.csv and GAP_WHY_PATH.csv in the CTS pack format to this folder instead")
    ap.add_argument("--stock-def", default=None, choices=("all", "fu"), help="--pack-out only (default $MATCH_STOCK_DEF, else the config's)")
    ap.add_argument("--set-model", action="append", default=[], metavar="KEY=VALUE",
                    help="--pack-out only: a model flag as grid.build --set-model sets it (repeatable), to match an export built so")
    a = ap.parse_args(argv)
    if a.pack_out:
        return pack_main(a)
    ctx = bp.context()
    res = {"lumped": [], "split": []}
    for s in [int(x) for x in a.seeds.split(",")]:
        P = bp.draws(ctx, s, a.n)
        for i in range(a.n):
            p = bp.draw(P, i)
            for mode in res:
                res[mode].append(per_draw(ctx, p, mode))
    N = len(res["lumped"])
    sha = os.popen(f"git -C {HERE} rev-parse --short HEAD").read().strip()
    rows = []
    gap = {m: np.log(CTS["total"] / np.median([d["total"] for d in res[m]])) for m in res}
    for k in ("total", "1", "2", "3", "4", "4a", "4b", "4c", "4d", "5"):
        line = [k, LABEL[k]]
        for m in ("lumped", "split"):
            v = np.array([d[k] for d in res[m]])
            q = [float(np.nanpercentile(v, x)) if np.isfinite(v).any() else np.nan for x in (5, 50, 95)]
            ratio = CTS[k] / q[1] if np.isfinite(q[1]) else np.nan
            share = np.log(ratio) / gap[m] if (k != "total" and np.isfinite(ratio)) else np.nan
            line += [*[round(x, 4) for x in q], round(ratio, 4), round(share, 3) if np.isfinite(share) else ""]
        line += [CTS[k], N, sha]
        rows.append(line)
    with open(os.path.join(a.out, "GAP_WHY_PILZ5.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["row", "factor", "old_p05", "old_p50", "old_p95", "old_ratio_cts_over_ours", "old_log_share_of_gap",
                    "new_p05", "new_p50", "new_p95", "new_ratio_cts_over_ours", "new_log_share_of_gap", "cts_value", "n_draws", "code_sha"])
        w.writerows(rows)
        w.writerow(["note", "old = conv.chip_growth_q lumped (the model today); new = model.chip_gain_form factors (D-PILZ-WAFER-02); "
                    "rows 1-5 multiply to the total up to the median-of-products residual; CTS values from cts_pack_2026-12-09 GAP_WHY.csv "
                    "(B300e x 2.52653 H100e); 4a-4d are CTS-side only for the old row (ours not separate)", "", "", "", "", "", "", "", "",
                    "", "", "", N, sha])


# ================================================================ --pack-out: GAP_WHY.csv / GAP_WHY_PATH.csv in the CTS pack's format ===
HB = 2.52653  # H100e per B300e (west_core.h100e_per_b300e; CTS_POINTS.csv)
YEARS4 = (2027, 2028, 2029, 2030)
PACK_COLS = ["factor", "ours_p50", "ours_basis", "cts_value", "cts_page", "cts_basis", "ratio_cts_over_ours", "log_share_of_gap", "note", "stock_def"]
PATH_COLS = ["factor", "unit", "side", "y2027", "y2028", "y2029", "y2030", "source", "note", "stock_def"]
CTS_PACK = {  # key: (factor label, cts_value, cts_page, cts_basis), verbatim from cts_pack_2026-12-09/supporting/GAP_WHY.csv
    'total': ('TOTAL: domestic AI-chip output during 2030 (M H100e)', '48.004', 'p117 (formula and medians); Table G4 2030', 'CTS model median 19M B300e x 2.52653 H100e per B300e'),
    '1': ('1. Level: output during 2027 (M H100e)', '2.779', 'p116; Table A28 p149; multiplier p61', 'SECONDARY, paid: TrendForce Oct 2026 forecast for Huawei + Cambricon (820k B300e, range 480k-1.08M) x 1.35 for other designers (IDC via Reuters, Enflame prospectus, MetaX annual report). JUDGEMENT: all of it is made in China in 2027. No primary source for the forecast itself'),
    '2': ('2. Growth 2027 to 2028 (x)', '1.455', 'p116-117', 'NOT FACTORABLE: CTS switches method here, from the TrendForce forecast (2027) to its own wafer formula (2028). 1.6M / 1.1M B300e at the medians'),
    '3': ('3. Advanced-logic wafer capacity, growth 2028 to 2030 (x)', '1.595', 'p117 fn124', 'SECONDARY: mean of three estimates of capacity at 7nm and below: a private talk with an industry analyst (not checkable; assumes +20% a year), UBS, Goldman Sachs (both cover SMIC, read as all China; UBS interpolated on a straight line). 111k wafers a month mid-2028, 177k mid-2030. No primary (SMIC does not publish advanced-node capacity)'),
    '4': ('4. Compute per wafer start for AI, growth 2028 to 2030 (x)', '7.18', 'p117 fn125-126', 'product of 4a-4d'),
    '4a': ('4a.   of which share of advanced wafers used for AI chips', '1.583', 'p117 fn126', 'SECONDARY to this report: CTS own DUVi report, 10% (2026) to 38% (2030); 24% in 2028. An assumed path, not an observation'),
    '4b': ('4b.   of which die yield', '1.444', 'p117 fn126', 'SECONDARY to this report: DUVi report; SMIC die yield rises smoothly from 32% (2026) to a mature 69% by 2031 (45% 2028, 65% 2030). The 2025 level (about 40%) is SemiAnalysis [29]; the ramp is assumed'),
    '4c': ('4c.   of which packaging yield', '1.157', 'p117 fn126', 'SECONDARY to this report: DUVi report; 75% (2026) to 98% by 2031 (83% 2028, 96% 2030). Assumed ramp'),
    '4d': ('4d.   of which B300e per chip', '2.714', 'p117 fn125', 'PRIMARY for the roadmap: Huawei keynote 17 Sep 2026 [482] (Ascend 960 2,000, 970 3,600, 980 7,200 TFLOP/s FP8), a company target, not a measured chip. JUDGEMENT for the mix and haircut: mean of full roadmap and 76% of it (the 950 shipped at 756 vs 1,000). 0.35 (2028), 0.95 (2030)'),
    '5': ('5. HBM / memory gate, change 2028 to 2030 (x)', '1.0', 'p118; fn128; Table G6 p126', 'JUDGEMENT (structural): CTS does not let HBM limit output; chips without HBM count as full compute, rising from 25% of output in 2027 (TrendForce forecast split, p116 fn121) to 80% in 2030 (p118)'),
    '6': ('6. Residual (medians of products are not products of medians)', '0.964', 'p117', 'CTS: rows 1-5 multiply to 46.3 against 48.0 (closure 0.964); CTS own central inputs multiply to 19.1M vs the 19M median, and 1.7M vs 1.6M in 2028'),
    'hbm_ours': ('HBM, our side: 2030 output with our HBM cap switched off / on (x)', '', '', ''),
    'hbm_cts': ('HBM, CTS side: CTS 2030 output if HBM did limit it (Table G6 variant) / CTS central (x)', '0.386', 'Table G6 p126', 'CTS own sensitivity: chips without HBM held at 250k, 400k, 550k B300e a year in 2028-30; US production advantage goes from 17x to 44x, installed from 6.8x to 11x. Made-in-China 2030 inferred from the 17x / 44x ratio: about 7.3M B300e (18.6 M H100e), assuming the non-China numerator is unchanged'),
    'unit': ('Unit: H100e per B300e', '1.0', 'p160 Table G1 (8-bit B300e)', 'CTS counts in 8-bit B300e'),
}
CTS_PATH = [  # (factor, unit, y2027, y2028, y2029, y2030, source, note): the CTS rows of GAP_WHY_PATH.csv, verbatim, in order
    (1, 'domestic output during the year', 'M H100e', '2.779', '4.042', '13.643', '48.004', 'CTS p116-117 (1.1, 1.6, 5.4, 19M B300e) x 2.52653', '2027 is the TrendForce forecast x 1.35; 2028-30 the wafer formula'),
    (5, 'advanced-logic capacity, 7nm and below', 'thousand wafers a month, mid-year', '', '111', '143', '177', 'CTS p117 fn124', 'mean of analyst, UBS, Goldman Sachs; 2027 not published as a mid-year figure (end-2027: 97k)'),
    (7, 'share of advanced wafers used for AI chips', 'share', '', '0.24', '0.34', '0.38', 'CTS p117 fn126 (DUVi report)', '10% in 2026'),
    (8, 'chips per wafer', 'chips', '', '40', '40', '40', 'CTS p117 fn126', '80 dies, two per chip'),
    (9, 'die yield', 'share', '', '0.45', '0.56', '0.65', 'CTS p117 fn126', '32% in 2026, 69% by 2031'),
    (10, 'packaging yield', 'share', '', '0.83', '0.9', '0.96', 'CTS p117 fn126', '75% in 2026, 98% by 2031'),
    (11, 'B300e per chip', 'B300e', '', '0.35', '0.49', '0.95', 'CTS p117 fn125', 'Huawei roadmap, mean of full and 76%'),
    (12, 'product of CTS central inputs', 'M B300e', '', '1.672', '5.763', '19.138', 'computed from the rows above', 'CTS states 1.7M, 5.8M, 19M (p117-118)'),
    (18, 'share of output shipped without HBM', 'share', '0.25', '', '', '0.8', 'CTS p116 fn121 (2027), p118 (2030)', 'counted as full compute; 2028-29 not published'),
    (20, 'Chinese-made HBM reaching chips', 'M 12-high stacks', '2.5', '9', '19', '30', 'CTS p118 fn130', 'Epoch method to 2028; 2029-30 assumed'),
    (21, 'imported HBM', 'M stacks', '15', '14', '14', '14', 'CTS p117 fn123, p118 fn129', 'held at the 2027 volume; no source forecasts it'),
    (22, 'output if HBM limited it (Table G6 variant), 2030 inferred', 'M H100e', '', '', '', '18.55', 'CTS Table G6 p126; 19M x 17/44', 'inference from the published advantage ratios, not a published figure'),
]


def _pack_setup(stock_def=None, set_model=()):
    """(cfg, table, grid, stock_def): the grid's own lead setup for the headline pair's baseline, as d1_eval.py builds it
    (gb.setup, policy_run.set_cut_high, the headline combo's cfg_model and phase2), with model.stock_def set."""
    from grid import build as gb
    from model import core
    from pipeline.restructure import policy_run as pr

    cfg0, table, _grid, lib = gb.setup()
    pr.set_cut_high(table)
    by = {x["combo"]: x for x in gb.plan(lib, cfg0)["core"]}
    hc = by["+".join(gb.HEADLINE)]
    pair = (gb._scen(hc), hc["retal"])
    c = dict(cfg0, model=dict(cfg0["model"], **hc["cfg_model"]),
             phase2={"headline": pair[0], "allied": {pair[0]: hc["c_A"]}, "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
                     "report": {"grid": [list(pair)]}})
    import yaml

    over = {}
    for kv in set_model:
        k, v = kv.split("=", 1)
        over[k] = yaml.safe_load(v)
    if over:
        c = dict(c, model=dict(c["model"], **over))
    sd = stock_def or os.environ.get("MATCH_STOCK_DEF") or c["model"].get("stock_def", "fu")
    if sd not in ("all", "fu"):
        raise SystemExit(f"stock definition {sd!r}: expected all or fu")
    c = dict(c, model=dict(c["model"], stock_def=sd))
    return c, table, core.make_grid(cfg0["horizon"]), sd


def _factor_idx(Pd, cfg, grid, T, n):
    """chip_gain_form factors: each factor's index (N, T), 1 at t=0, as china.split_gain builds the products (break, caps)."""
    from model import china

    qy = grid.dt_q / grid.dt_yr
    x = np.arange(T) * grid.dt_q
    xb = max(0.0, float(cfg["model"].get("chip_gain_break", 2030.0)) - grid.year[0]) * qy
    near, late = np.minimum(x, xb), np.maximum(x - xb, 0.0)
    rows = dict(zip(china.SPLIT_FACTORS, china.SPLIT_LOGIC_ROWS + china.SPLIT_DESIGN_ROWS))
    out = {}
    for k, f in enumerate(china.SPLIT_FACTORS):
        a, b = (np.broadcast_to(np.asarray(Pd[r], float).reshape(-1, 1), (n, 1)) for r in rows[f])
        i = (1 + a) ** near * (1 + b) ** late
        cap = Pd.get(china.SPLIT_CAP_ROWS[k])
        out[f] = i if cap is None else np.minimum(i, np.broadcast_to(np.asarray(cap, float).reshape(-1, 1), (n, 1)))
    return out


def _pack_draws(c, table, grid, seeds, n):
    """Per-draw arrays over seeds x n: domestic output by quarter 2027Q1-2030Q4 (levels added_q domestic, the export's
    china_added_q_domestic_baseline), HBM cap on and off; and the chain's own paths by step (W_L, H, made, chip_rate, mem_*)."""
    from grid import build as gb
    from model import bseries, china
    from pipeline.levels import china as lv

    labels = [grid.labels[s] for s in grid.quarter_steps]
    qi = [labels.index(f"{y}Q{k}") for y in YEARS4 for k in (1, 2, 3, 4)]
    c_off = dict(c, model=dict(c["model"], hbm_cap="off"))
    factors = china.chip_gain_form(c) == "factors"
    rows = lv.load_rows()
    acc = {}
    put = lambda k, v: acc.setdefault(k, []).append(np.asarray(v, float))  # noqa: E731
    for seed in seeds:
        P = gb.batch_P(table, c, seed, n)
        Pd = bseries.derived(P, c)
        ids = np.column_stack([np.full(n, seed), np.arange(n)])
        for tag, cc in (("on", c), ("off", c_off)):
            base = bseries._china(Pd, cc, grid, None, None)
            L = lv.china_levels(Pd, cc, grid, base, None, draw_ids=ids, rows=rows)
            put(f"dom_{tag}", np.asarray(L["baseline"]["added_q"]["domestic"], float)[:, qi])
            for k in ("W_L", "H", "made", "chip_rate", "mem_fitted", "mem_drawn"):
                put(f"{k}_{tag}", base[k])
            del base, L
        put("ocq", np.broadcast_to(np.asarray(Pd["conv.output_mh100e_q"], float), (n,)))
        if factors:
            for f, v in _factor_idx(Pd, c, grid, grid.n, n).items():
                put(f"idx_{f}", v)
        del P, Pd
    return {k: np.concatenate(v) for k, v in acc.items()}, factors


def pack_main(a):
    import subprocess

    from model import china

    os.makedirs(a.pack_out, exist_ok=True)
    seeds = [int(x) for x in a.seeds.split(",")]
    c, table, grid, sd = _pack_setup(a.stock_def, a.set_model)
    D, factors = _pack_draws(c, table, grid, seeds, a.n)
    N = len(D["dom_on"])
    sha = subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    mb = os.environ.get("MATCH_BUILD")  # cite the model code the grid was built from when this tree's model files equal it
    if mb and subprocess.run(["git", "-C", HERE, "diff", "--quiet", mb, "HEAD", "--", *MODEL_PATHS]).returncode == 0:
        sha = mb
    m = c["model"]
    flags = (f"stock_def {sd}, chip_gain_form {china.chip_gain_form(c)}, chip_growth_basis {m.get('chip_growth_basis', 'flat')}, "
             f"growth_phase {m.get('growth_phase', 'constant')}, chip_growth_hbm {m.get('chip_growth_hbm', 'all')}, "
             f"memory_tiers {m.get('memory_tiers', False)}, pkg_penalty {m.get('pkg_penalty', 'none')}")
    setm = f"; --set-model {' '.join(a.set_model)}" if a.set_model else ""
    run = f"model code {sha}, configs/toy.yaml defaults{setm} ({flags}); {N:,} draws (seeds {a.seeds} x {a.n}), the grid's own draws"
    yrs = np.asarray(grid.year)
    st = {y: np.flatnonzero((yrs >= y - 1e-9) & (yrs < y + 1 - 1e-9)) for y in YEARS4}
    s0 = int(st[2027][0])
    med = lambda v: float(np.nanmedian(v))  # noqa: E731
    ysum = lambda k, y: D[k][:, 4 * (y - 2027): 4 * (y - 2027) + 4].sum(axis=1)  # noqa: E731
    ymean = lambda arr, y: arr[:, st[y]].mean(axis=1)  # noqa: E731
    with np.errstate(divide="ignore", invalid="ignore"):
        gain = D["made_on"] / D["chip_rate_on"]  # compute per chip made (chip gain): made = chip_rate x gain
        cr_off = D["chip_rate_off"]
        on = {y: ysum("dom_on", y) for y in YEARS4}
        off = {y: ysum("dom_off", y) for y in YEARS4}
        hb = {y: on[y] / off[y] for y in YEARS4}  # capped over uncapped output during the year, per draw
        ours = {
            "total": med(on[2030]),
            "1": med(on[2027]),
            "2": med(on[2028] / on[2027]),
            "3": med(ymean(D["W_L_on"], 2030) / ymean(D["W_L_on"], 2028)),
            "4": med(ymean(gain, 2030) / ymean(gain, 2028)),
            "5": med(hb[2030] / hb[2028]),
        }
        split2 = (med(ymean(D["W_L_on"], 2028) / ymean(D["W_L_on"], 2027)), med(ymean(gain, 2028) / ymean(gain, 2027)), med(hb[2028] / hb[2027]))
        if factors:
            for k, f in (("4a", "ai_share"), ("4b", "die_yield"), ("4c", "pkg_yield"), ("4d", "per_area")):
                ours[k] = med(ymean(D[f"idx_{f}"], 2030) / ymean(D[f"idx_{f}"], 2028))
        hbm_rom = med(off[2030]) / med(on[2030])
        hbm_pd = off[2030] / on[2030]
        share_low = float(np.mean(on[2030] < off[2030] * (1 - 1e-9)))
        wl_idx = {y: med(ymean(D["W_L_on"], y) / D["W_L_on"][:, s0]) for y in YEARS4}
        cap_idx = {y: med(ymean(cr_off, y) / D["chip_rate_on"][:, s0]) for y in YEARS4}
        g_idx = {y: med(ymean(gain, y) / gain[:, s0]) for y in YEARS4}
        h_idx = {y: med(ymean(D["H_on"], y) / D["H_on"][:, s0]) for y in YEARS4}
        ysh = lambda k, y: D[k][:, st[y]].sum(axis=1) / D["chip_rate_on"][:, st[y]].sum(axis=1)  # noqa: E731
        fit = {y: ysh("mem_fitted_on", y) for y in YEARS4}
        drawn = {y: ysh("mem_drawn_on", y) for y in YEARS4}
    cts = {k: float(v[1]) if v[1] else None for k, v in CTS_PACK.items()}
    ratio = {k: cts[k] / ours[k] for k in ("total", "1", "2", "3", "4", "5")}
    Lg = math.log(ratio["total"])
    sh = lambda r: round(math.log(r) / Lg, 3)  # noqa: E731
    prod_o = ours["1"] * ours["2"] * ours["3"] * ours["4"] * ours["5"]
    prod_c = cts["1"] * cts["2"] * cts["3"] * cts["4"] * cts["5"]
    r6 = ratio["total"] / (ratio["1"] * ratio["2"] * ratio["3"] * ratio["4"] * ratio["5"])
    hb_lim = 19.0 * 17.0 / 44.0 * HB  # CTS Table G6 p126: 19M B300e x (17x / 44x), the non-China numerator held
    R = lambda x, d=3: "" if x is None or not np.isfinite(x) else round(float(x), d)  # noqa: E731
    dom = f"domestic output = the levels' added_q domestic (the export's china_added_q_domestic_baseline), stock_def {sd}"
    gw = []

    def row(k, o, basis, r, share, note, sdef=sd):
        v = CTS_PACK[k]
        gw.append(dict(factor=v[0], ours_p50=R(o), ours_basis=basis, cts_value=v[1], cts_page=v[2], cts_basis=v[3], ratio_cts_over_ours=R(r),
                       log_share_of_gap=share, note=note, stock_def=sdef))

    row("total", ours["total"], f"model output: median, {dom}, sum 2030Q1-Q4; {run}", ratio["total"], "",
        f"the gap to explain: ln({cts['total']:.1f}/{ours['total']:.2f}) = {Lg:.3f}. Rows 1-5 multiply to it; row 6 is what they leave.")
    row("1", ours["1"], f"median sum 2027Q1-Q4 of the same; the 2027Q1 rate is conv.output_mh100e_q (drawn p50 {med(D['ocq']):.3f} M H100e a quarter; "
        "EVIDENCE, anchored on Epoch chip-sales data and IFP for 2026: D1E-P-002, ROUT-001, ROUT-010); growth within 2027 is the model",
        ratio["1"], sh(ratio["1"]), "CTS 1.1M B300e. Not a product of factors on CTS side: a forecast taken whole. CTS 2027 is 2.4x its own 2026 (450k B300e).")
    row("2", ours["2"], f"model: median per-draw 2028 / 2027 output; split of this step (medians of annual means): capacity (W_L) x{split2[0]:.2f}, "
        f"compute per unit of capacity (chip gain) x{split2[1]:.2f}, HBM cap on/off x{split2[2]:.2f}", ratio["2"], sh(ratio["2"]),
        "CTS's step is kept whole (its formula's factors are not published for 2027).")
    row("3", ours["3"], "model: logic capacity W_L (min over the logic groups' tool throughput, before chip gain), annual mean 2030 / 2028, "
        f"median per draw; W_L index 2027Q1=1 is {wl_idx[2028]:.2f} (2028), {wl_idx[2030]:.2f} (2030). Driven by the scanner fleet and its imports "
        "(litho.N_W0, litho.M0) and the AI fabs' share (fleet.logic.ai_inflow_share)", ratio["3"], sh(ratio["3"]),
        "Ours grows from the installed tool base; CTS from sell-side capacity forecasts.")
    if factors:
        b4 = ("model: compute per chip made (made / chip_rate), annual mean 2030 / 2028, median per draw; chip_gain_form factors: the product "
              "of four factor rows split.<ai_share|die_yield|pkg_yield|per_area>.g_near / g_late (D-PILZ-WAFER-02), rows 4a-4d")
    else:
        b4 = ("model: compute per chip made (made / chip_rate), annual mean 2030 / 2028, median per draw; chip_gain_form lumped: one rate, "
              f"{'conv.chipser.near_q / late_q (chip_growth_basis series)' if m.get('chip_growth_basis') == 'series' else 'conv.chip_growth_q'}, "
              "for yield, node, design and the AI share of the fleet together")
    row("4", ours["4"], b4, ratio["4"], sh(ratio["4"]),
        "Ours " + ("compounds four factor rows" if factors else "is one unsplit growth rate") + "; CTS compounds four separately rising inputs.")
    for k, f in (("4a", "ai_share"), ("4b", "die_yield"), ("4c", "pkg_yield"), ("4d", "per_area")):
        if factors:
            row(k, ours[k], f"model: factor index split.{f} (china.split_gain's index), annual mean 2030 / 2028, median per draw",
                cts[k] / ours[k], "", f"log share of the gap: {math.log(cts[k] / ours[k]) / Lg:.3f}; not additive with row 4 (medians)")
        else:
            row(k, None, "not separate in ours (chip_gain_form lumped: inside row 4's one rate)", None, "",
                f"CTS-side only: log share of the gap if ours were 1.0: {math.log(cts[k]) / Lg:.3f}; not additive with row 4", sdef="")
    row("5", ours["5"], "model: output during the year with the HBM cap on / off (model.hbm_cap off on the same draws: the HBM chain leaves the "
        "bottleneck, the t=0 calibration unchanged), per draw, 2030 over 2028, median. hbm.backend_headroom, hbm.growth_q (c7-hbmgrowth-001) and "
        "the mem.* tiers set it", ratio["5"], sh(ratio["5"]), "See the two HBM rows below for the level effect on each side.")
    row("6", prod_o / ours["total"], f"ours: rows 1-5 multiply to {prod_o:.2f} against {ours['total']:.2f} (closure {prod_o / ours['total']:.3f})",
        r6, sh(r6), "values in the ours / cts columns are each side's closure ratio; the ratio column is the unexplained part of the gap")
    gw[-1]["cts_value"] = R(prod_c / cts["total"])
    gw[-1]["cts_basis"] = (f"CTS: rows 1-5 multiply to {prod_c:.1f} against {cts['total']:.1f} (closure {prod_c / cts['total']:.3f}); CTS own central "
                           "inputs multiply to 19.1M vs the 19M median, and 1.7M vs 1.6M in 2028")
    row("hbm_ours", hbm_rom, f"model: 2030 output, HBM cap off / on, same draws: ratio of medians {hbm_rom:.3f}; median of the per-draw ratio "
        f"{med(hbm_pd):.3f}; mean {float(np.nanmean(hbm_pd)):.3f}; max {float(np.nanmax(hbm_pd)):.2f}; the cap lowers 2030 output in {share_low:.2f} "
        "of draws. The 2027Q1 level is anchored on observed output either way", hbm_rom, sh(hbm_rom), "How much of the gap our HBM cap explains, on our chain.")
    row("hbm_cts", None, "", cts["total"] / hb_lim, sh(cts["total"] / hb_lim),
        f"On the CTS chain the same switch is worth x{cts['total'] / hb_lim:.2f}, {math.log(cts['total'] / hb_lim) / Lg:.3f} of the log gap; with it "
        f"CTS 2030 would be about {hb_lim:.1f} M H100e against our {ours['total']:.1f} (x{hb_lim / ours['total']:.2f}). Not additive with rows 1-5.",
        sdef="")
    gw[-1]["cts_value"] = R(hb_lim / cts["total"])
    row("unit", HB, "CTS_POINTS.csv conversion (as GAP_DRIVER.csv)", None, "", "applied to every CTS figure above; not a driver", sdef="")
    gw[-1]["ours_p50"] = HB

    yv = lambda d, nd=3: {f"y{y}": R(d[y], nd) if y in d else "" for y in YEARS4}  # noqa: E731
    ours_rows = {
        0: ("domestic output during the year", "M H100e", yv({y: med(on[y]) for y in YEARS4}), f"model, {dom}, median ({N:,} draws)", ""),
        2: ("domestic output during the year, HBM cap off", "M H100e", yv({y: med(off[y]) for y in YEARS4}),
            "model, model.hbm_cap off, same draws (was the 9 Dec probe of 100 draws)", "for comparison with the row above"),
        3: ("advanced-logic capacity", "index, 2027Q1 capped output = 1", yv({y: cap_idx[y] for y in YEARS4}),
            "model: chip_rate with the HBM cap off (the logic chain's output before chip gain), annual mean / capped chip_rate at 2027Q1, median", ""),
        4: ("advanced-logic capacity (tools only, W_L)", "index, 2027Q1 = 1", yv({y: wl_idx[y] for y in YEARS4}), "model: W_L annual mean / W_L at 2027Q1, median", ""),
        6: ("compute per unit of capacity", "index, 2027Q1 = 1", yv({y: g_idx[y] for y in YEARS4}), "model: made / chip_rate (chip gain), annual mean, median",
            "four factor rows (chip_gain_form factors)" if factors else "one parameter for AI share, yields and chip performance"),
        13: ("HBM cap on / off (capped over uncapped output), median of per-draw ratio", "ratio", yv({y: med(hb[y]) for y in YEARS4}), "model, same draws", ""),
        14: ("HBM cap on / off, ratio of medians", "ratio", yv({y: med(on[y]) / med(off[y]) for y in YEARS4}), "model, same draws", ""),
        15: ("share of draws where the HBM cap lowers the year output", "share", yv({y: float(np.mean(on[y] < off[y] * (1 - 1e-9))) for y in YEARS4}),
             "model, same draws", ""),
        16: ("share of output built with non-HBM (capacity-tier) memory, mean over draws", "share", yv({y: float(np.nanmean(fit[y])) for y in YEARS4}),
             "model: mem_fitted / chip_rate, year sums", f"median is {med(fit[2027]):.2f} in 2027 and {med(fit[2030]):.2f} in 2030; counted at part value"),
        17: ("share of output on imported / stockpiled HBM, mean over draws", "share", yv({y: float(np.nanmean(drawn[y])) for y in YEARS4}),
             "model: mem_drawn / chip_rate, year sums", ""),
        19: ("domestic HBM chain capacity", "index, 2027Q1 = 1", yv({y: h_idx[y] for y in YEARS4}), "model: H annual mean / H at 2027Q1, median", "hbm.growth_q"),
    }
    cts_rows = {r[0]: r[1:] for r in CTS_PATH}
    path_rows = []
    for i in range(len(ours_rows) + len(cts_rows)):
        if i in ours_rows:
            f, u, y, src, note = ours_rows[i]
            path_rows.append(dict(factor=f, unit=u, side="ours", **y, source=src, note=note, stock_def=sd if u == "M H100e" else ""))
        else:
            f, u, a27, a28, a29, a30, src, note = cts_rows[i]
            path_rows.append(dict(factor=f, unit=u, side="cts", y2027=a27, y2028=a28, y2029=a29, y2030=a30, source=src, note=note, stock_def=""))
    for name, cols, rows_ in (("GAP_WHY.csv", PACK_COLS, gw), ("GAP_WHY_PATH.csv", PATH_COLS, path_rows)):
        with open(os.path.join(a.pack_out, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows_)
    print(f"GAP_WHY.csv ({len(gw)} rows), GAP_WHY_PATH.csv ({len(path_rows)} rows) -> {a.pack_out}; {run}")
    print(f"ours 2030 {ours['total']:.3f} M H100e; CTS / ours {ratio['total']:.3f}")
    return 0


if __name__ == "__main__":
    main()
