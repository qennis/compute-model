"""PILZ-5 part A (lane wafer, D-PILZ-WAFER-01): backtest of the model's domestic-output growth logic over 2024Q1-2026Q4 against
China's OWN fabs (Huawei + Cambricon observed output minus chips on TSMC-made dies), per draw.

Structure (the forward model's, extended backwards by baseline_path.py): the scanner fleet from the model's import-vintage rows
(litho_cn.vintage.*) with the qualification lag, etch following litho, compute per wafer start ((1 + conv.chip_growth_q)^t under the
lumped row, or the split factor paths under chip_gain_form factors), then the HBM gate (before 2027: off by default, the Ascends of
2024-26 ran on the foreign HBM stockpile; the model's gate extended backwards is a sensitivity).

Designs (per draw k: model draw k of seeds 1-5 x 2,000 paired with observation draw k of history_series.py):
  fwd24  anchor the model's 2024 annual output on observed 2024 China-fab output; ratio model/observed in 2025 and 2026
  fwd25  anchor on 2025; ratios in 2024 and 2026
  back   the model as it is (level anchored at 2027Q1 on conv.output_mh100e_q, all Chinese designers), x a Huawei + Cambricon share
         of domestic-fab output U(0.7, 0.9) (IFP 2026: about 0.8, ROUT-001 table), against observed China-fab output
Gain modes: lumped (the model today), split (the four factor rows; history rates split.<f>.g_hist before 2027Q1).

Run: cd <worktree> && UV_PROJECT_ENVIRONMENT=.venv-uv NUMBA_NUM_THREADS=1 uv run --frozen python validation/pilz/wafer/backtest.py
     [--n 2000] [--seeds 1,2,3,4,5] [--modes lumped,split] [--hbm off,grown] [--out validation/pilz/wafer]
Writes BACKTEST.csv (per year, design, mode, hbm: p05/p50/p95 of the per-draw ratio and of the levels) and BACKTEST_DECOMP.csv.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import baseline_path as bp  # noqa: E402

Q = np.arange(-12, 16)  # 2024Q1 .. 2030Q4
YEARS = (2024, 2025, 2026, 2027, 2028, 2029, 2030)
FACTORS = ("ai_share", "die_yield", "pkg_yield", "per_area")
BREAK_Q = 12  # 2030Q1 (model.chip_gain_break 2030.0)
HC_SHARE = (0.7, 0.9)


def near_row(f):
    return f"split.{f}.g_near"  # (i): its own row, comonotone with fleet.logic.ai_use_growth_q (core.tied_rows)


def factor_index(p, f, q):
    """Index of factor f (1 at 2027Q1) on quarters q: history rate before 2027Q1, near rate to 2030Q1, late after; capped."""
    gh, gn, gl = p[f"split.{f}.g_hist"], p[near_row(f)], p[f"split.{f}.g_late"]
    q = np.asarray(q, float)
    idx = np.where(q < 0, (1 + gh) ** q, (1 + gn) ** np.minimum(q, BREAK_Q) * (1 + gl) ** np.maximum(q - BREAK_Q, 0))
    cap = p.get(f"split.{f}.max_index")
    return np.minimum(idx, cap) if cap is not None and np.isfinite(cap) else idx


def split_gain(p, q):
    """(lgain, dgain): (i) AI share x (ii) die yield on the logic chips; (iii) packaging yield x (iv) compute per mm2 on compute per
    chip made (and the lane-4 four-die penalty if its rows are present)."""
    lg = factor_index(p, "ai_share", q) * factor_index(p, "die_yield", q)
    dg = factor_index(p, "pkg_yield", q) * factor_index(p, "per_area", q)
    if "split.pkg4.penalty" in p:
        yr = 2027 + np.asarray(q, float) / 4.0
        ramp = np.clip((yr - p["split.pkg4.start_yr"]) * 4.0 / max(p["split.pkg4.ramp_q"], 1e-9), 0.0, 1.0)
        dg = dg * (1 - p["split.pkg4.penalty"] * p["split.pkg4.mix_share"] * ramp)
    return lg, dg


def annual(x, q=Q):
    """Sum of a quarterly flow by calendar year."""
    yr = (2027 + np.floor(np.asarray(q) / 4.0)).astype(int)
    return {y: float(x[yr == y].sum()) for y in YEARS}


def annual_mean(x, q=Q):
    yr = (2027 + np.floor(np.asarray(q) / 4.0)).astype(int)
    return {y: float(x[yr == y].mean()) for y in YEARS}


def run_model(seeds, n, mode, hbm):
    """Per-draw annual output (M H100e) and the annual-mean capacity index and compute-per-wafer index."""
    ctx = bp.context()
    out, cap, gain = [], [], []
    for s in seeds:
        P = bp.draws(ctx, s, n)
        for i in range(n):
            p = bp.draw(P, i)
            g = split_gain(p, Q) if mode == "split" else None
            r = bp.path(ctx, p, Q, gain=g, hist=dict(hbm=hbm))
            out.append(annual(r["mh100e"]))
            cap.append(annual_mean(r["W_L"]))
            gain.append(annual_mean(r["chip_gain"]))
    arr = lambda L: {y: np.array([d[y] for d in L]) for y in YEARS}  # noqa: E731
    return arr(out), arr(cap), arr(gain)


BANK_LEFT = (0.23e6, 1.16e6)  # dies left at 1 Jan 2026: union of CTS 0.58-1.16M (PW5H-004) and RASC-036 0.23-0.83M


def observed(n_total):
    """Observation series per draw (M H100e): China-fab Huawei + Cambricon, Cambricon alone (all SMIC, filings, no die-bank
    subtraction), Huawei + Cambricon on all fabs (TSMC dies included); and the bank-consistency mask (dies left at 1 Jan 2026)."""
    os.environ.setdefault("PW5_HISTORY_OUT", os.path.join(HERE, "history"))
    import history_series as hs

    k = slice(0, n_total)
    yrs = (2024, 2025, 2026)
    series = {
        "china_fab_hc": {y: hs.fab_hc[y][k] / 1e6 for y in yrs},
        "cambricon": {y: v[k] / 1e6 for y, v in zip(yrs, (hs.cb24, hs.cb25, hs.cb26))},
        "all_fabs_hc": {y: hs.obs_hc[y][k] / 1e6 for y in yrs},
    }
    bank_ok = (hs.rem26[k] >= BANK_LEFT[0]) & (hs.rem26[k] <= BANK_LEFT[1])
    return series, bank_ok


def pct(x):
    x = np.asarray(x)
    x = x[np.isfinite(x)]
    return [float(np.percentile(x, v)) for v in (5, 50, 95)] if x.size else [np.nan] * 3


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--modes", default="lumped,split")
    ap.add_argument("--hbm", default="off,grown")
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args(argv)
    seeds = [int(s) for s in a.seeds.split(",")]
    N = len(seeds) * a.n
    series, bank_ok = observed(N)
    rng = np.random.default_rng(zlib.crc32(b"pilz5-hc-share"))
    hc = rng.uniform(*HC_SHARE, N)
    rows, drows = [], []
    sha = os.popen(f"git -C {HERE} rev-parse --short HEAD").read().strip()
    for mode in a.modes.split(","):
        for hbm in a.hbm.split(","):
            m, cap, gain = run_model(seeds, a.n, mode, hbm)
            for sname, fab in series.items():
                masks = {"all": np.ones(N, bool)}
                if sname == "china_fab_hc":
                    masks["bank_ok"] = bank_ok
                designs = {
                    "fwd25": {y: m[y] / m[2025] * fab[2025] for y in (2024, 2025, 2026)},
                    "fwd24": {y: m[y] / m[2024] * fab[2024] for y in (2024, 2025, 2026)},
                }
                if sname != "cambricon":
                    designs["back"] = {y: m[y] * hc for y in (2024, 2025, 2026)}
                for mk, mask in masks.items():
                    for d, pred in designs.items():
                        for y in (2024, 2025, 2026):
                            r = (pred[y] / fab[y])[mask]
                            rows.append([sname, mk, d, mode, hbm, y, "ratio_model_over_observed", *pct(r), int(mask.sum()), sha])
                            rows.append([sname, mk, d, mode, hbm, y, "share_draws_ratio_below_1", float(np.mean(r < 1)), "", "", int(mask.sum()), sha])
                            rows.append([sname, mk, d, mode, hbm, y, "model_MH100e", *pct(pred[y][mask]), int(mask.sum()), sha])
                            rows.append([sname, mk, d, mode, hbm, y, "observed_MH100e", *pct(fab[y][mask]), int(mask.sum()), sha])
                    # growth decomposition (annual totals): model = capacity x compute per wafer (HBM gate off before 2027 here)
                    for (y0, y1) in ((2024, 2025), (2025, 2026), (2024, 2026)):
                        gm, gc, gg = m[y1] / m[y0], cap[y1] / cap[y0], gain[y1] / gain[y0]
                        go = fab[y1] / fab[y0]
                        nq = 4 * (y1 - y0)
                        for kq, v in (("model_output_growth", gm), ("model_capacity_growth", gc), ("model_per_wafer_growth", gg),
                                      ("observed_growth", go), ("observed_over_model_growth", go / gm),
                                      ("implied_per_wafer_growth_needed", go / gc),
                                      ("implied_q_rate_per_wafer_needed", np.where(go / gc > 0, np.abs(go / gc) ** (1 / nq) - 1, np.nan)),
                                      ("model_q_rate_per_wafer", gg ** (1 / nq) - 1)):
                            drows.append([sname, mk, f"{y0}-{y1}", mode, hbm, kq, *pct(np.asarray(v)[mask]), int(mask.sum()), sha])
            for y in (2027, 2028, 2029, 2030):
                rows.append(["model", "all", "forward", mode, hbm, y, "model_MH100e_all_chips", *pct(m[y]), N, sha])
            print(mode, hbm, "done", flush=True)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "BACKTEST.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["series", "draws", "design", "gain_mode", "hbm_pre2027", "year", "quantity", "p05", "p50", "p95", "n_draws", "code_sha"])
        w.writerows([[*r[:7], *[round(v, 4) if isinstance(v, float) else v for v in r[7:10]], *r[10:]] for r in rows])
    with open(os.path.join(a.out, "BACKTEST_DECOMP.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["series", "draws", "years", "gain_mode", "hbm_pre2027", "quantity", "p05", "p50", "p95", "n_draws", "code_sha"])
        w.writerows([[*r[:6], *[round(v, 4) for v in r[6:9]], *r[9:]] for r in drows])


if __name__ == "__main__":
    main()
