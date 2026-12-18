"""Aggregate memory bandwidth (TB/s) beside H100e: an output-only post-processor (lane PILZ bandwidth, D-PILZ-BANDWIDTH-03).

Konstantin Pilz's point (CTS, 17 Dec 2026): for inference and RL, memory bandwidth binds more than FLOP/s. The headline metric stays
H100e; this module reports installed memory bandwidth as a second metric, for China (the China core's run) and for the US / West (the
West core's installed chips). Nothing here changes a model run: it reads a run's outputs and the draw's parameters.

China. The model keeps one chip stock in counted H100e. As pipeline.levels.china does for the split by source, the stock is rebuilt
from the run's own flows with the run's own retirement (and the response_cap excess removed from the youngest licensed and smuggled
chips), each cohort carrying, beside its counted H100e, its memory bandwidth: what enters at step t times TB/s per H100e of that stream
at t (params_levels/bandwidth.csv, read only here). The streams:
- domestic, split into HBM-class and non-HBM chips. Non-HBM chips (physical H100e) are the larger of the run's HBM-short chips (the
  memory tiers' fitted chips, mem_fitted, at full logic-die compute whatever the run counts them at) and a product floor (the PR line
  built for prefill by choice: bw.dom.nonhbm_share.<y> of domestic chips), the floor bounded under model.nonhbm_count full by the
  run's demand limit (nonhbm.demand_cap_mcards_yr). Under nonhbm_count tier the HBM-short chips are counted in H100e at the capacity
  tier's value (mem_counted) but carry their physical bandwidth;
- licensed, smuggled, compliant (RTX-class), stockpile: their entries x their rows; rented abroad (the leased pool): x bw.rented.
- the end-2026 stock by source (pipeline.levels.china.stock0) x bw.stock0.<source> (compliant and stockpile: their flow rows).
Rows dated 2027 and 2030 are interpolated linearly by the step's year and held outside; the pair rows of one stream (and the West's
four vintage rows) are drawn on one module quantile per draw, so they move together.

West. The West core's installs by calendar quarter from 2022Q4 (model.west_core levels' inflow, H100e), retired as the core retires
them (west.hw_life_q), each cohort at its vintage's TB/s per H100e (bw.west.*: Hopper to 2024, Blackwell 2025-26, Rubin 2027,
Rubin Ultra and later from 2028).

Units: M H100e x TB/s per H100e = M TB/s (= EB/s).
"""

from __future__ import annotations

import numpy as np

from model.core import _from_quantile, judged

from . import china as lv

STREAMS = ("dom_hbm", "dom_nonhbm", "licensed", "smuggled", "compliant", "stockpile")
GROUP = {  # rows drawn on one quantile per draw (comonotone)
    "bw.dom_hbm.2027": "bw.dom_hbm",
    "bw.dom_hbm.2030": "bw.dom_hbm",
    "bw.dom_nonhbm.2027": "bw.dom_nonhbm",
    "bw.dom_nonhbm.2030": "bw.dom_nonhbm",
    "bw.smuggled.2027": "bw.smuggled",
    "bw.smuggled.2030": "bw.smuggled",
    "bw.dom.nonhbm_share.2027": "bw.dom.nonhbm_share",
    "bw.dom.nonhbm_share.2030": "bw.dom.nonhbm_share",
    "bw.west.2022_24": "bw.west",
    "bw.west.2025_26": "bw.west",
    "bw.west.2027": "bw.west",
    "bw.west.2028on": "bw.west",
}


def row(rows, name, draw_ids=None, dist="pert", N=1):
    """A bandwidth row by draw: drawn on its group's module quantile (pipeline.levels.china.module_quantiles), its central without ids."""
    lo, mid, hi = rows[name]
    if draw_ids is None or lo == hi:
        return np.full(N if draw_ids is None else len(np.asarray(draw_ids).reshape(-1, 2)), mid)
    q = lv.module_quantiles(draw_ids, GROUP.get(name, name))
    return _from_quantile(q, lo, mid, hi, judged(dist, name, lo, mid, hi))


def path(rows, stem, years, draw_ids, dist, N):
    """(N, T): the stem's 2027 and 2030 rows interpolated linearly by year, held outside."""
    a, b = row(rows, f"{stem}.2027", draw_ids, dist, N), row(rows, f"{stem}.2030", draw_ids, dist, N)
    f = np.clip((np.asarray(years, dtype=float) - 2027.0) / 3.0, 0.0, 1.0)[None, :]
    return a[:, None] + (b - a)[:, None] * f


def _n(x, N):
    return np.broadcast_to(np.asarray(x, dtype=float), (N,)).astype(float)


def china_entries(p, cfg, grid, z, base_z, rows, draw_ids=None, dist="pert"):
    """What enters the counted stock each step by stream (counted H100e, run units) and its bandwidth (TB/s x run units), (N, T)."""
    m = cfg["model"]
    N, T = np.asarray(z["N_Z"]).shape
    w, _, _ = lv._weights(p, cfg, N)
    ent = lv._entries(z, w, N, T)
    made, cr = np.asarray(z["made"], dtype=float), np.asarray(z["chip_rate"], dtype=float)
    gain = np.divide(made, cr, out=np.ones_like(made), where=cr > 0)
    wm = w["made"][:, None]
    fit = wm * np.asarray(z["mem_fitted"], dtype=float) * gain  # HBM-short chips, physical (full compute)
    cnt = wm * np.asarray(z["mem_counted"], dtype=float) * gain  # the same chips as the run counts them
    phys = ent["domestic"] - cnt + fit
    share = path(rows, "bw.dom.nonhbm_share", grid.year, draw_ids, dist, N)
    floor = share * phys
    if m.get("nonhbm_count", "tier") == "full":  # the demand limit bounds the product floor too (china.nonhbm_capc)
        rate0 = _n(z["rate0"] if "rate0" in z else base_z["rate0"], N)
        capc = _n(p["nonhbm.demand_cap_mcards_yr"], N) / 4.0 * _n(p["nonhbm.h100e_per_card0"], N) / _n(p["conv.output_mh100e_q"], N)
        floor = np.minimum(floor, wm * (capc * rate0)[:, None] * gain)
    non = np.minimum(np.maximum(fit, floor), phys)
    hbm = phys - non
    bwH = path(rows, "bw.dom_hbm", grid.year, draw_ids, dist, N)
    bwN = path(rows, "bw.dom_nonhbm", grid.year, draw_ids, dist, N)
    bwS = path(rows, "bw.smuggled", grid.year, draw_ids, dist, N)
    h = {"dom_hbm": ent["domestic"] - cnt, "dom_nonhbm": cnt}  # counted H100e (sum = the run's domestic entries)
    bw = {"dom_hbm": hbm * bwH, "dom_nonhbm": non * bwN}
    for k, b in (("licensed", row(rows, "bw.licensed", draw_ids, dist, N)[:, None]), ("smuggled", bwS),
                 ("compliant", row(rows, "bw.compliant", draw_ids, dist, N)[:, None]), ("stockpile", row(rows, "bw.stockpile", draw_ids, dist, N)[:, None])):
        h[k] = ent[k]
        bw[k] = ent[k] * b
    phys_h = dict(h, dom_hbm=hbm, dom_nonhbm=non)
    return h, bw, phys_h


def china_stock(p, cfg, grid, z, base_z, rows, policy: bool, split=None, draw_ids=None, dist="pert"):
    """China's installed stock in M H100e (counted) and M TB/s, by stream and total (owned + rented abroad), (N, T) each; and the
    largest relative gap between the rebuilt counted stock and the run's N_Z."""
    m = cfg["model"]
    N, T = np.asarray(z["N_Z"]).shape
    dt = grid.dt_q
    retire = m.get("retire_mode", "constant")
    if retire not in ("split", "constant"):
        raise NotImplementedError(f"bandwidth: retire_mode {retire}")
    s0, _ = lv.stock0(p, cfg, rows, N, split)
    rate0 = _n(z["rate0"] if "rate0" in z else base_z["rate0"], N)
    eh, eb, _ = china_entries(p, cfg, grid, z, base_z, rows, draw_ids, dist)
    b0 = {
        "dom_hbm": row(rows, "bw.stock0.domestic", draw_ids, dist, N),
        "licensed": row(rows, "bw.stock0.licensed", draw_ids, dist, N),
        "smuggled": row(rows, "bw.stock0.smuggled", draw_ids, dist, N),
        "compliant": row(rows, "bw.compliant", draw_ids, dist, N),
        "stockpile": row(rows, "bw.stockpile", draw_ids, dist, N),
    }
    s0s = {"dom_hbm": s0["domestic"], "dom_nonhbm": np.zeros(N), **{k: s0[k] for k in ("licensed", "smuggled", "compliant", "stockpile")}}
    NZ, rented = np.asarray(z["N_Z"], dtype=float), np.asarray(z["rented"], dtype=float)
    NZb = np.asarray(base_z["N_Z"], dtype=float) if base_z is not None else NZ
    oh = {k: np.zeros((N, T)) for k in STREAMS}
    ob = {k: np.zeros((N, T)) for k in STREAMS}
    lam_on = m.get("scarce_life", "none") != "none"
    P1 = lambda k, i: float(np.asarray(p[k]).reshape(-1)[i]) if np.ndim(p[k]) else float(p[k])  # noqa: E731
    ls = [STREAMS.index("licensed"), STREAMS.index("smuggled")]
    for i in range(N):
        if retire == "split":
            life = max(1, int(round(P1("conv.life_max_q", i) / dt)))
            built = min(life, max(1, int(round(P1("conv.N_Z0_quarters", i) / dt))))
            life = min(life, built + T)
            prof = np.zeros(life)
            if m.get("stock_age", "even") == "young":
                y = (1 + P1("conv.stock_growth_q", i) * dt) ** -np.arange(built, dtype=float)
                prof[:built] = y / y.sum()
            else:
                prof[:built] = 1.0 / built
            ages = np.arange(life) * dt
            k_keep = P1("conv.keep_share", i)
            lam = (k_keep / (1 - k_keep) if k_keep < 1 else np.inf) if lam_on else 0.0
            rp, lm, le = P1("conv.rho_phys", i), P1("conv.life_max_q", i), P1("conv.life_econ_q", i)
            surv0 = lv._survival(le, ages, dt, rp, lm)
            Bh = np.stack([s0s[k][i] * rate0[i] * prof for k in STREAMS])
            Bb = np.stack([s0s[k][i] * rate0[i] * prof * (b0[k][i] if k in b0 else 0.0) for k in STREAMS])
        else:
            keep = (1 - P1("conv.rho", i)) ** dt
            Bh = np.array([[s0s[k][i] * rate0[i]] for k in STREAMS])
            Bb = np.array([[s0s[k][i] * rate0[i] * (b0[k][i] if k in b0 else 0.0)] for k in STREAMS])
        Eh = np.stack([eh[k][i] for k in STREAMS])
        Eb = np.stack([eb[k][i] for k in STREAMS])
        for t in range(T):
            excess = Bh.sum() + rented[i, t] - NZ[i, t]
            if not policy and excess > 1e-12 * max(1.0, abs(NZ[i, t])):
                rem = excess
                for c in range(Bh.shape[1]):  # youngest first, from the licensed and smuggled chips (pipeline.levels.china)
                    if rem <= 0:
                        break
                    have = Bh[ls, c].sum()
                    take = min(have, rem)
                    if have > 0:
                        f = take / have
                        Bh[ls, c] -= f * Bh[ls, c]
                        Bb[ls, c] -= f * Bb[ls, c]
                    rem -= take
            for j, k in enumerate(STREAMS):
                oh[k][i, t] = Bh[j].sum()
                ob[k][i, t] = Bb[j].sum()
            if retire == "split":
                s_t = 0.0 if policy or not lam or NZb[i, t] <= 0 else max(0.0, 1.0 - NZ[i, t] / NZb[i, t])
                f = lv._survival(le * (1 + lam * s_t), ages, dt, rp, lm) if s_t > 0 else surv0
                Bh = np.concatenate((Eh[:, t : t + 1] * dt, (Bh * f)[:, :-1]), axis=1)
                Bb = np.concatenate((Eb[:, t : t + 1] * dt, (Bb * f)[:, :-1]), axis=1)
            else:
                Bh = keep * Bh + Eh[:, t : t + 1] * dt
                Bb = keep * Bb + Eb[:, t : t + 1] * dt
    to_mh = lambda x: np.asarray(x, dtype=float) / rate0[:, None] * _n(p["conv.output_mh100e_q"], N)[:, None]  # noqa: E731
    bwR = row(rows, "bw.rented", draw_ids, dist, N)[:, None]
    H = {k: to_mh(v) for k, v in oh.items()}
    B = {k: to_mh(v) for k, v in ob.items()}
    H["rented_abroad"], B["rented_abroad"] = to_mh(rented), to_mh(rented) * bwR
    H["total"] = sum(H[k] for k in (*STREAMS, "rented_abroad"))
    B["total"] = sum(B[k] for k in (*STREAMS, "rented_abroad"))
    gap = float(np.max(np.abs(H["total"] - to_mh(NZ)) / np.maximum(to_mh(NZ), 1e-300)))
    return H, B, gap


def west_stock(P, cfg, grid, rows, draw_ids=None, dist="pert"):
    """The West core's baseline installed chips by region (us, west): M H100e and M TB/s at the end of each quarter (N, T), and at
    end-2026 (N,); every cohort at its vintage's TB/s per H100e (bw.west.*). The core's own installed is the H100e check."""
    from model import west_core as wc
    from model.batch import size

    N = size(P)
    out = wc.levels(P, cfg, grid)
    c0 = wc._qindex(grid.labels[0])
    alive = wc._alive(P, out["us"]["inflow"].shape[1], N)
    Q = out["us"]["inflow"].shape[1]
    years = wc.HIST_START[0] + (np.arange(Q) + wc.HIST_START[1] - 1) // 4
    v = {k: row(rows, f"bw.west.{k}", draw_ids, dist, N) for k in ("2022_24", "2025_26", "2027", "2028on")}
    bw = np.where(years[None, :] <= 2024, v["2022_24"][:, None], np.where(years[None, :] <= 2026, v["2025_26"][:, None],
                  np.where(years[None, :] == 2027, v["2027"][:, None], v["2028on"][:, None])))
    res = {}
    for region in wc.REGIONS:
        inflow = out[region]["inflow"]
        T = out[region]["installed"].shape[1]
        h, b = np.zeros((N, T)), np.zeros((N, T))
        for t in range(T):
            Hc = wc._stock(inflow, alive, c0 + t)
            h[:, t] = Hc.sum(axis=1) / 1e6
            b[:, t] = (Hc * bw[:, : c0 + t + 1]).sum(axis=1) / 1e6
        H0 = wc._stock(inflow, alive, c0 - 1)
        res[region] = dict(h100e=h, tbs=b, h100e_end2026=H0.sum(axis=1) / 1e6, tbs_end2026=(H0 * bw[:, :c0]).sum(axis=1) / 1e6,
                           check=float(np.max(np.abs(h * 1e6 - out[region]["installed"]) / np.maximum(out[region]["installed"], 1e-300))))
    return res

