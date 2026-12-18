"""Scratch (pilz-5 wafer): the reference combo ndaa_fy27_final (R0, China only, static China) for N draws of one seed, the
artfig2 code path (validation/restructure/artfig2/src/a2_a4_a7.py: delay = 3 x bseries.lag(installed run, installed baseline,
lag_basis(cfg))[0][:, step], steps 8 = end-2028Q4, 16 = end-2030Q4), plus China's domestic output (all chips and FU) per year and
installed stock. --set-model '{"flag": value}' applies a model override (old vs new flag, paired on the same draws).
Usage: cd <repo> && UV_PROJECT_ENVIRONMENT=.venv-uv NUMBA_NUM_THREADS=1 uv run --frozen python \
   validation/pilz/wafer/ref_run.py --seed 1 --n 200 [--set-model JSON] [--out CSV] [--check]"""
import argparse, json, sys, time, os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
sys.path.insert(0, os.environ.get("MATCH_ROOT", str(__import__("pathlib").Path(__file__).resolve().parents[3])))
import numpy as np, pandas as pd

QEXPORT = "~/match_data/qexport/grid-20261210-92e6eb0e"


def run(seed, n, set_model=None, entry="ndaa_fy27_final"):
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    P = gb.batch_P(table, cfg0, seed, n)
    mi = gb._mi(lib, entry)
    cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **(set_model or {})))
    Pd = bseries.derived(P, cfg)
    base = bseries._china(Pd, cfg, grid, None, None)
    shk = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
    zs, z0 = bseries._level(shk, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
    lagq = bseries.lag(zs, z0, lag_basis(cfg))[0]
    ids = np.column_stack([np.full(n, seed), np.arange(n)])
    L = lv.china_levels(Pd, cfg, grid, base, shk, draw_ids=ids)
    w = np.broadcast_to(np.asarray(Pd["conv.fu.share_new.T2k"], float), (n,))
    out = {"seed": np.full(n, seed), "draw": np.arange(n), "delay_ndaa_2028": 3 * lagq[:, 8], "delay_ndaa_2030": 3 * lagq[:, 16],
           "delay_ndaa_q16": None}
    out.pop("delay_ndaa_q16")
    dom = L["baseline"]["added_q"]["domestic"]
    for y in (2027, 2028, 2029, 2030):
        sl = slice(4 * (y - 2027), 4 * (y - 2026))
        out[f"dom_fu_{y}"] = dom[:, sl].sum(1)
        out[f"dom_all_{y}"] = dom[:, sl].sum(1) / w
        out[f"dom_all_shocked_{y}"] = L["shocked"]["added_q"]["domestic"][:, sl].sum(1) / w
    for lab, j in (("end2026", 0), ("end2027", 4), ("end2028", 8), ("end2030", 16)):
        out[f"installed_base_{lab}"] = L["baseline"]["installed"]["total"][:, j]
        out[f"installed_ndaa_{lab}"] = L["shocked"]["installed"]["total"][:, j]
    return pd.DataFrame(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--set-model", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--check", action="store_true", help="compare delays and baseline domestic output with the 92e6eb0e qexport")
    a = ap.parse_args()
    t0 = time.time()
    df = run(a.seed, a.n, json.loads(a.set_model) if a.set_model else None)
    print(f"{a.n} draws seed {a.seed}: {time.time() - t0:.1f} s")
    for k in ("delay_ndaa_2028", "delay_ndaa_2030", "dom_all_2030", "dom_fu_2030", "installed_base_end2030"):
        print(f"  {k}: p05 {df[k].quantile(.05):.3f} p50 {df[k].median():.3f} p95 {df[k].quantile(.95):.3f}")
    if a.check:
        z = np.load(f"{QEXPORT}/ndaa_fy27_final+retal_tc/s{a.seed}.npz")
        b = np.load(f"{QEXPORT}/baseline/s{a.seed}.npz")
        g1 = max(np.nanmax(np.abs(z["delay_china_installed"][: a.n, s] - df[f"delay_ndaa_{y}"])) for y, s in (("2028", 8), ("2030", 16)))
        g2 = np.max(np.abs(b["china_added_q_domestic_baseline"][: a.n, 12:16].sum(1) - df["dom_fu_2030"]))
        print(f"  check vs {QEXPORT.split('/')[-1]}: max |delay diff| {g1:.2e} months; max |dom_fu_2030 diff| {g2:.2e} M H100e")
    if a.out:
        df.to_csv(a.out, index=False)
