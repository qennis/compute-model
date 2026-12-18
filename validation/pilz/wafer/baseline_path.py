"""Scratch (pilz-5 lane wafer): China's DOMESTIC AI-chip output in the model's BASELINE (no new controls), per draw, on an arbitrary
quarter grid t (t = 0 is 2027Q1; 2024Q1 is t = -12), built from the model's own functions (this repository):

  china._groups      per-group tool flows / throughput (n0, n0_D, tau W/D, M arrivals, A_qualified, HBM per-tool gain) for t >= 0
  china._chain_output  the bottleneck (logic groups x lgain vs HBM groups + memory tiers) at each step
  china._grown       chip_gain(t) = (1 + conv.chip_growth_q)^t with growth_phase two's break
  china._alt_value   (via _chain_output) the capacity-tier memory value

What china.simulate does in the baseline and this file reproduces (t >= 0): every tool up (U = N, fade 1, kappa shortfall 0), so
  W_L(t)  = min over logic groups (litho, etch, track) of raw_g(t) / kappa0_g        raw_g = (N_W tau_W + N_D tau_D) gain_g
  chips_logic(t) = W_L-type min x lgain(t), lgain = chip_gain(t)^s, s = conv.chip_growth_tool_share   (model.chip_growth_hbm logic)
  hbm(t)  = min over the 5 HBM groups of raw / kappa0 (h / y_H = 1), the HBM line's drawn path G(t) x its t=0 headroom
  out_l(t) = min(chips_logic, hbm + drawn imported HBM + alt_value x fitted capacity-tier)      (memory_tiers, bottleneck min)
  made(t) = out_l(t) x chip_gain(t)^(1 - s)
  M H100e a quarter = made(t) / rate0 x conv.output_mh100e_q, rate0 = the t=0 chip rate with the memory fill (FIX-102);
  the export's china_added_q_domestic_baseline = that x conv.fu.share_new.T2k (stock_def fu: the FU share of new output).

For t < 0 the model has no state (it starts at 2027Q1). This file extends the SAME structure backwards with stated rules
(options in hist=...): logic fleet from the import-year profile of the t=0 scanner fleet (litho_cn.vintage.<year> under
model.foreign_fix, else litho.vintage.<year>; customs / CTS Table 25 rows, the rows the model uses for tool ages), with the
qualification pipeline lag on the AI share of imports; etch either on that index or on its customs rate etch.rate_q; HBM on
G(t) extended backwards ((1 + hbm.growth_q)^t), or flat, or not gating; chip gain (1 + conv.chip_growth_q)^t; the memory tiers'
rule run forward from the window's first quarter. The level is anchored at t = 0 (conv.output_mh100e_q), so a history quarter
is that anchor x the structure's ratio to t = 0. The TSMC die bank (nonfab.stockpile) is NOT in this path (a separate stream).

Usage (from anywhere; uses the worktree's venv):
  cd <repo> && UV_PROJECT_ENVIRONMENT=.venv-uv uv run --frozen python \
      validation/pilz/wafer/baseline_path.py --validate --seed 1 --n 20
  as a module: import baseline_path as bp; ctx = bp.context(); P = bp.draws(ctx, seed=1, n=20); p = bp.draw(P, 0)
               res = bp.path(ctx, p, q=np.arange(-12, 16))            # dict of arrays by quarter
               res = bp.path(ctx, p, q, gain=(lgain, dgain))           # factor product: lgain on logic chips, dgain on compute/die
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

import os
ROOT = os.environ.get("MATCH_ROOT", str(__import__("pathlib").Path(__file__).resolve().parents[3]))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from model import batch, china  # noqa: E402
from model.core import derived, hbm_cap_on, ramp  # noqa: E402

EXPORT = "~/match_data/qexport/grid-20261210-92e6eb0e/baseline/s{seed}.npz"  # commit 92e6eb0e: params identical to the worktree


def context():
    """(cfg, table, grid) exactly as grid.build sets them up (pr.lead_cfg: toy.yaml + setup_p central, smic_op defect)."""
    from grid import build as gb

    cfg, table, grid, _lib = gb.setup()
    return dict(cfg=cfg, table=table, grid=grid)


def draws(ctx, seed=1, n=20):
    """The grid's own batch parameter set for one seed (draw (seed, i) = row i at any n; core.sample keys streams by row name)."""
    from grid import build as gb
    from model import bseries

    return bseries.derived(gb.batch_P(ctx["table"], ctx["cfg"], seed, n), ctx["cfg"])


def central(ctx):
    """Every row at its central value (one dict)."""
    from model.core import values

    return values(ctx["table"])


def draw(P, i):
    return batch.draw(P, i)


def _zero_cut(T):
    z = np.zeros(T)
    return (lambda lever, item, kind=None: z), (lambda lever, item: z)


def model_groups(ctx, p):
    """china._groups for the baseline (no cut; china_pre_cut's `new` as simulate builds it). Returns (p after core.derived, groups)."""
    cfg, grid = ctx["cfg"], ctx["grid"]
    p = derived(dict(p), cfg)
    cut, legal = _zero_cut(grid.n)
    pre_kinds = {"none": (), "service": ("service",), "installed": ("service", "part"), "all": ("service", "part", "tool")}[
        cfg["model"].get("china_pre_cut", "none")
    ]
    new = lambda chain, lever, kind: 1.0 - p.get(f"{chain}.pre_cut.{lever}", 0.0) if kind in pre_kinds else 1.0  # noqa: E731
    groups = china._groups(p, china.active(cfg), grid, cut, new, {}, 0, None, legal)
    return p, groups


def litho_hist_index(p, cfg, groups, q, lag_q=None):
    """Working-fleet index (t=0 = 1) of the scanners for quarters q < 0 from the import-year profile (the model's vintage rows).
    A year's weight arrives evenly over its four quarters (2026: the row is 2026's full-year count under litho_cn; litho.vintage.2026
    is 2026Q2-Q4 by its note, spread over 2026 here too). Pre-2019 rows (litho_cn 2016) count as installed before the window.
    The AI share of imports (ai_import_share, import_qual_scope ai) joins the working fleet fleet.import_qual_lag_q quarters later."""
    vint = "litho_cn" if cfg["model"].get("foreign_fix") and any(k.startswith("litho_cn.vintage.") for k in p) else "litho"
    yrs = sorted(int(k.rsplit(".", 1)[1]) for k in p if k.startswith(f"{vint}.vintage."))
    w = {y: float(p[f"{vint}.vintage.{y}"]) for y in yrs}
    tot = sum(w.values())

    def acquired(t):  # share of the t=0 acquired fleet acquired by the START of quarter t (t=0 -> 1)
        yr = 2027 + np.asarray(t, float) / 4.0
        out = np.zeros_like(yr)
        for y, wy in w.items():
            out += wy * np.clip(yr - y, 0.0, 1.0)
        return out / tot

    qual = 0
    if cfg["model"].get("import_qual", "arrival") == "pipeline":
        qual = int(round(p["fleet.import_qual_lag_q"])) if lag_q is None else lag_q
    qs = china.ai_import_share(p, "litho", "logic", cfg["model"]) if qual else 1.0
    work = lambda t: (1 - qs) * acquired(t) + qs * acquired(np.asarray(t) - qual)  # noqa: E731
    return work(q) / work(0)


def path(ctx, p, q=None, gain=None, hist=None):
    """Baseline domestic output by quarter for one draw p (a per-draw dict, before core.derived).

    q     quarters (ints, t=0 = 2027Q1), any range up to the horizon's last step; default the model's 0..T-1.
    gain  None: the model's chip_gain = _grown(conv.chip_growth_q). An array (len q): one total gain, split as the model splits it
          (lgain = g^s on the logic chips, g^(1-s) on compute per chip). A pair (lgain, dgain): the logic-chip factor (AI share of
          advanced wafers x die yield x packaging yield: more good chips per wafer, each needing HBM) and the per-chip factor
          (compute per die), each normalised to 1 at t = 0 by the caller.
    hist  options for q < 0: dict(logic='vintage'|'flat', etch='litho'|'rate', hbm='grown'|'flat'|'off', mem='model'|'none',
          lag_q=None (fleet.import_qual_lag_q) or an int).
    Returns a dict of arrays over q: W_L (logic capacity, cap0 units), logic_chips (x lgain), H (HBM chain), mem_extra, out_l,
    chip_gain, lgain, dgain, made, rate0, mh100e (all chips made, M H100e a quarter), mh100e_fu (x conv.fu.share_new.T2k; the
    export's basis), bind ('logic' or 'hbm')."""
    cfg, grid = ctx["cfg"], ctx["grid"]
    cfgA = china.active(cfg)
    m = cfgA["model"]
    hist = dict(dict(logic="vintage", etch="litho", hbm="grown", mem="model", lag_q=None), **(hist or {}))
    p, groups = model_groups(ctx, p)
    T, dt = grid.n, grid.dt_q
    q = np.arange(T) if q is None else np.asarray(q, dtype=int)
    if q.max() >= T:
        raise ValueError(f"q beyond the model horizon ({T - 1})")
    K = len(q)
    lg = cfgA["china"]["litho_group"]
    mode = m.get("bottleneck_mode", "min")
    hcap = hbm_cap_on(m)

    # --- per-group tool paths on the model's grid (t >= 0), as simulate's loop builds them (N += M dt, A_qualified dt) ----------------
    NW = {g: gs["n0"] + np.concatenate([[0.0], np.cumsum(gs["M"] * dt)[:-1]]) for g, gs in groups.items()}
    ND = {g: gs.get("n0_D", 0.0) + np.concatenate([[0.0], np.cumsum(gs["A_qualified"] * dt)[:-1]]) for g, gs in groups.items()}
    hidx = litho_hist_index(p, cfgA, groups, q, hist["lag_q"]) if hist["logic"] == "vintage" else np.ones(K)
    G = lambda t: china._grown(p, cfgA, grid, p["hbm.growth_q"], np.asarray(t, float) * dt)  # noqa: E731

    # --- the extended groups: arrays over positions k of q ----------------------------------------------------------------------
    ext, Uk = {}, []
    for g, gs in groups.items():
        e = dict(gs)
        e["fade"] = np.ones(K)
        gain_g = np.empty(K)
        nw, nd = np.empty(K), np.empty(K)
        for k, t in enumerate(q):
            if t >= 0:
                nw[k], nd[k], gain_g[k] = NW[g][t], ND[g][t], gs["gain"][t]
            elif gs["chain"] == "logic":
                f = hidx[k] if not (g == "etch" and hist["etch"] == "rate") else (1 + p["etch.rate_q"]) ** t
                nw[k], nd[k], gain_g[k] = NW[g][0] * f, ND[g][0] * f, gs["gain"][0]
            else:  # HBM groups: the line's capacity on its drawn path G(t), extended backwards ('grown') or held ('flat')
                f = G(t) if hist["hbm"] == "grown" else 1.0
                nw[k], nd[k], gain_g[k] = NW[g][0], ND[g][0], gs["gain"][0] * f
        e["gain"] = gain_g
        ext[g] = e
        Uk.append((g, nw, nd))
    U = [{g: {"W": nw[k], "D": nd[k]} for g, nw, nd in Uk} for k in range(K)]

    # --- chip gain ------------------------------------------------------------------------------------------------------------
    s = p["conv.chip_growth_tool_share"]
    hbm_logic = m.get("chip_growth_hbm", "all") == "logic" and mode == "min" and m.get("chip_growth_cut", "none") == "none"
    if gain is None:
        cg = china._grown(p, cfgA, grid, p["conv.chip_growth_q"], q * dt) if m.get("baseline_growth") in (True, "chip") else np.ones(K)
        lgain, dgain = (cg**s, cg ** (1 - s)) if hbm_logic else (np.ones(K), cg)
    elif isinstance(gain, tuple):
        lgain, dgain = np.asarray(gain[0], float), np.asarray(gain[1], float)
        cg = lgain * dgain
        if not hbm_logic:  # chip_growth_hbm all: every factor on compute per chip made
            lgain, dgain = np.ones(K), cg
    else:
        cg = np.asarray(gain, float)
        lgain, dgain = (cg**s, cg ** (1 - s)) if hbm_logic else (np.ones(K), cg)

    # --- memory tiers (china.simulate's mem block, on the extended years) ------------------------------------------------------
    years = 2027 + q * dt / 4.0
    has_hbm = any(gs["chain"] == "hbm" for gs in groups.values())
    N0 = {g: {"W": NW[g][0], "D": ND[g][0]} for g in groups}
    _, chips0, output0, _, _ = china._chain_output(p, groups, N0, N0, lg, 0, mode=mode)

    def mem_for(k0, o_mem):
        if not (m.get("memory_tiers") and has_hbm):
            return None
        inference = ramp(years, grid.year[0], grid.year[-1], p["mem.inference_share"], max(p["mem.inference_share"], p["mem.inference_share_end"]))
        better = np.where(years >= p["mem.alt_b_start_yr"], ramp(years, p["mem.alt_b_start_yr"], p["mem.alt_b_start_yr"] + p["mem.alt_b_ramp_q"] / 4.0, 0.0, 1.0), 0.0)
        in_inf = p["mem.alt_inference_value"] + better * max(0.0, p["mem.alt_b_inference_value"] - p["mem.alt_inference_value"])
        mem = dict(
            stock=p["mem.import_stock_q"] * o_mem,
            flow=p["mem.import_flow"] * o_mem * np.ones(K),
            dt=dt,
            alt=np.full(K, p["mem.alt_share_max"]),
            alt_value=inference * in_inf + (1 - inference) * p["mem.alt_training_value"],
        )
        if m.get("mem_value", "constant") == "share":
            mem.update(pre=p["mem.alt_prefill_share"], dec=p["mem.alt_decode_value"], inf=inference * np.ones(K), better=better,
                       bv=p["mem.alt_b_inference_value"], tv=p["mem.alt_training_value"])
        return mem

    logic0 = min(x for g, x in chips0.items() if groups[g]["chain"] == "logic")
    o_mem0 = logic0 if m.get("mem_basis", "output") == "logic" else output0
    # rate0 (FIX-102, stock0_basis rate): the t=0 chain output with the memory fill, on a copy of the memory state
    mem0 = mem_for(0, o_mem0)
    if m.get("stock0_basis", "output") == "output":
        rate0 = output0
    else:
        k0 = int(np.flatnonzero(q == 0)[0]) if (q == 0).any() else None
        if k0 is None:  # q has no t=0: build the rate on the model grid's own t=0
            mg = mem_for(0, o_mem0)
            mg = {kk: (v[:1] if isinstance(v, np.ndarray) else v) for kk, v in mg.items()} if mg else None
            rate0 = china._chain_output(p, groups, N0, N0, lg, 0, mode=mode, mem=mg)[2]
        else:
            rate0 = china._chain_output(p, ext, U[k0], U[k0], lg, k0, mode=mode, mem=dict(mem0) if mem0 else None)[2]

    out = {k: np.full(K, np.nan) for k in ("W_L", "logic_chips", "H", "mem_extra", "out_l", "made")}
    bind = np.empty(K, dtype=object)
    # two segments: q >= 0 runs from t=0 with the model's memory state; q < 0 from the window's first quarter by the same rule
    segs = [np.flatnonzero(q < 0), np.flatnonzero(q >= 0)]
    for seg in segs:
        if seg.size == 0:
            continue
        k_start = seg[0]
        if q[k_start] >= 0:
            mem = mem_for(k_start, o_mem0)
        else:
            lg0 = min(china._raw(ext[g], U[k_start][g], k_start) / ext[g]["kappa0"] for g in groups if groups[g]["chain"] == "logic")
            mem = mem_for(k_start, lg0) if hist["mem"] == "model" else None
        for k in seg:
            hc = hcap and not (q[k] < 0 and hist["hbm"] == "off")
            lgk = lgain[k] if hbm_logic else None
            cap, chips, chip_rate, util, down = china._chain_output(p, ext, U[k], U[k], lg, k, None, mode, mem, lgk, hc)
            out_l = chip_rate
            if mem is not None:
                mem["stock"] = max(0.0, mem["stock"] + (mem["flow"][k] - mem["drawn"]) * dt)
                out["mem_extra"][k] = mem.get("extra", 0.0)
            out["W_L"][k] = min(c for g, c in cap.items() if groups[g]["chain"] == "logic")
            out["H"][k] = min([c for g, c in cap.items() if groups[g]["chain"] == "hbm"] or [np.nan]) * p["conv.y_H"]
            out["logic_chips"][k] = min(x for g, x in chips.items() if groups[g]["chain"] == "logic")
            out["out_l"][k] = out_l
            out["made"][k] = out_l * dgain[k] if hbm_logic else chip_rate * dgain[k]
            bind[k] = "logic" if out_l >= out["logic_chips"][k] * (1 - 1e-12) else "hbm"
    unit = p["conv.output_mh100e_q"] / rate0
    out.update(q=q, year=years, chip_gain=cg, lgain=lgain, dgain=dgain, rate0=rate0, bind=bind,
               mh100e=out["made"] * unit, mh100e_fu=out["made"] * unit * p[f"conv.fu.share_new.{m.get('fu_threshold', 'T2k')}"])
    return out


def stockpile_path(ctx, p, q, rate0_mh=None):
    """The TSMC die bank (nonfab.stockpile) as the model runs it for t >= 0: share x t=0 output a quarter (nonfab_unit output: x
    nonfab.x_unit_mh100e / conv.output_mh100e_q, so in M H100e it is share x x_unit), growing at nonfab.stockpile.growth_q if a row,
    zero from nonfab.stockpile.end_yr. For q < 0 the same rule (the model has no pre-2027 state). M H100e a quarter, all chips."""
    cfg = ctx["cfg"]
    p = derived(dict(p), cfg)
    years = 2027 + np.asarray(q, float) / 4.0
    scale, _cap = china.nonfab_unit(p, china.active(cfg))
    g = p.get("nonfab.stockpile.growth_q", 0.0)
    mh = p["nonfab.stockpile.share"] * scale * (1 + g) ** (np.asarray(q, float)) * p["conv.output_mh100e_q"]
    return mh * (years < p["nonfab.stockpile.end_yr"])


def validate(seed=1, n=20, verbose=True):
    """Against (1) bchina's own baseline run on the same draws (W_L, H, chip_rate x gain, made) and (2) the exported
    china_added_q_domestic_baseline of grid-20261210-92e6eb0e (seed's file, rows 0..n-1)."""
    from model import bseries
    from pipeline.levels import china as lv

    t0 = time.time()
    ctx = context()
    P = draws(ctx, seed, n)
    base = bseries._china(P, ctx["cfg"], ctx["grid"])
    L = lv.china_levels(P, ctx["cfg"], ctx["grid"], base, draw_ids=np.column_stack([np.full(n, seed), np.arange(n)]))["baseline"]
    z = np.load(EXPORT.format(seed=seed))
    ex = z["china_added_q_domestic_baseline"][:n]
    nq = ex.shape[1]
    rows = []
    for i in range(n):
        r = path(ctx, draw(P, i))
        rows.append(r)
    mine = np.array([r["mh100e_fu"] for r in rows])
    gap = lambda a, b: float(np.nanmax(np.abs(a - b) / np.maximum(np.abs(b), 1e-12)))  # noqa: E731
    res = {
        "W_L vs bchina": gap(np.array([r["W_L"] for r in rows]), np.asarray(base["W_L"])),
        "H vs bchina": gap(np.array([r["H"] for r in rows]), np.asarray(base["H"])),
        "made vs bchina": gap(np.array([r["made"] for r in rows]), np.asarray(base["made"])),
        "rate0 vs bchina": gap(np.array([r["rate0"] for r in rows]), np.asarray(base["rate0"])),
        "mh100e_fu vs levels added_q domestic (36 q)": gap(mine, L["added_q"]["domestic"]),
        f"mh100e_fu vs export {EXPORT.format(seed=seed).split('/')[-3]} (2027Q1-2030Q4)": gap(mine[:, :nq], ex),
    }
    if verbose:
        for k, v in res.items():
            print(f"  max rel gap {k}: {v:.3e}")
        print(f"  ({n} draws, seed {seed}, {time.time() - t0:.1f} s)")
    return res, rows, ex


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--demo", action="store_true", help="central draw, 2024Q1-2030Q4")
    a = ap.parse_args(argv)
    if a.validate:
        validate(a.seed, a.n)
    if a.demo:
        ctx = context()
        p = central(ctx)
        r = path(ctx, p, np.arange(-12, 16))
        sp = stockpile_path(ctx, p, r["q"])
        print("q year W_L logic_chips H mem_extra out_l chip_gain made mh100e mh100e_fu stockpile bind")
        for k in range(len(r["q"])):
            print(f"{r['q'][k]:4d} {r['year'][k]:.2f} {r['W_L'][k]:.4f} {r['logic_chips'][k]:.4f} {r['H'][k]:.4f} {r['mem_extra'][k]:.4f} "
                  f"{r['out_l'][k]:.4f} {r['chip_gain'][k]:.4f} {r['made'][k]:.4f} {r['mh100e'][k]:.4f} {r['mh100e_fu'][k]:.4f} {sp[k]:.4f} {r['bind'][k]}")


if __name__ == "__main__":
    main()
