"""The West compute stock-and-flow core (restructure SPEC_v1 section 0, `cores/west`; decisions D-RS-C2-01..05).

Read only under model.west_core: stockflow (absent: the build-out block alone). Under the flag
the West's compute is counted in H100e from chip supply, and power stays the build-out limit:

    shipments S(q)     US-designed AI accelerators, world, B300e a quarter (plus Chinese designers' CN(q), west_core.cn_sales.<y>, in the
                       base of the end-location shares only: CTS's US share is of world installed compute). 2022Q4-2027: CTS's TrendForce-based yearly totals
                       (west_core.sales.<y>) x one drawn scale (west_core.sales_scale, CTS's 25% band at 80%; not on CN under
                       model.west_core_cn_scale own, D-RS-BF-01), spread over each year's
                       quarters on the growth to the next year; 2028 on: west_core.ship_growth_yr a year.
    chain gates        TSMC CoWoS (binding in the baseline: TSMC calls packaging the limit), HBM by vendor (west_core.hbm_share.<v>,
                       with west_core.hbm_spare above the baseline's use) and TSMC AI logic wafers by node (N3 share
                       west_core.n3_share of 2027+ compute; west_core.wafer_spare). A shock's c_Z keys cowos, hbm:<vendor>,
                       wafer:n3, wafer:n4 cut a gate over the cut window; shipments are the smallest gate, never above the baseline.
    installs I(q)      S lagged west_core.install_lag_q quarters (fractional: split over the two quarters around it; 1 quarter
                       gives CTS's 65% of a year's sales installed by its end), x the region's end-location share: US
                       west_core.us_share (CTS, of world installed compute) x west_core.us_flow_ratio.<2027|2028> after 2026 (CTS's US
                       share of ex-China AI MW added falls from 84% in 2026); West (US + allies) us_share + west_core.allies_share.
                       Every chip shipped is installed (the supply path); what runs is set below (D-RS-C2-09).
    installed H(t)     the cohorts still in service: a cohort retires at age west.hw_life_q quarters (the build-out's hardware life:
                       server depreciation 5-6 years; CTS models no retirement, a gap), in H100e (x west_core.h100e_per_b300e).
                       Under a West retaliation the build-out's hardware layer short of its baseline (N_W / N_W baseline) scales the
                       stock, so the existing optics / power-electronics / chip-layer channels still reach it.
    power              facility GW(t) = GW0 x P_W(t + 1) / P_W0: the build-out block's energised power at the end of quarter t
                       (west._sites records P_W[t] at the start of step t; _end_of_quarter), baseline or shocked. Under the core the
                       build-out's sources' pipeline is filled at t = 0 (west_start_fill on: projects under way at end-2026), so
                       2027 energises from its first quarter (D-RS-C2-06).
                       GW0 (end-2026), model.west_core_power: anchored (default): west_core.gw0.us (about 33 GW, 25-45), x
                       (us_share + allies_share) / us_share for the West, with every cohort's kW scaled so the end-2026 stock needs
                       (1 + west.chip_margin) x GW0; margin (variant): GW0 = rated need / (1 + margin); evidence (variant): GW0 from
                       the row at rated kW.
                       What sets the scale (D-RS-AL-01, -01b): under anchored GW and every cohort's kW scale together with
                       GW0, so GW0 and kW per chip (west_core.kw_per_b300e) cancel from compute, months and binding, exact to
                       rounding (<= 3e-14 relative; anchored equals margin there to the same rounding). The power path's
                       end-2026 scale is west.chip_margin (grade C, judgement); GW0 sets only the reported GW lines
                       (installed_power, power_short) and kW only the diagnostics. Under margin kW sets the GW lines and GW0
                       nothing; evidence reads both outside the supply path (the unread-rows rule, D-RS-AL-01b).
                       kW per H100e of a cohort (rated): west_core.kw_per_b300e / h100e_per_b300e at mid-2026 (GB300 NVL72), moved by
                       west.perf_growth_q a quarter (earlier cohorts heavier: Hopper ~1.6x per B300e); 2027's cohorts take the N3
                       step (/ ((1 - n3_share) + n3_share x west_core.n3_eff)); the trend resumes from 2028Q1 (_kw).
    in use (default)   the per-draw, per-quarter MINIMUM of the two paths (model.west_core_paths min, D-RS-C2-09): the supply path
                       (the installed stock above: CTS shipments through the CoWoS / HBM / wafer gates, lagged, shared, retired)
                       and the power path (the H100e GW(t) can run: the stock's cohorts newest first, and any spare power at the
                       newest cohort's kW). In use = min(supply, power capacity) = the stock powered newest first; the binding
                       constraint is power where the stock needs more than GW(t), else supply. No install cap on chip_margin;
                       chip_margin enters only the power path's scale (the end-2026 stock's draw; D-RS-AL-01). Diagnostics, not grid states:
                       west_core_paths power (installs capped by (1 + margin) x GW, D-RS-C2-03's rule) and supply (power follows
                       demand: GW = the stock's need, a shocked run's GW the baseline's x the build-out's power ratio).
                       The months axis (C) is the scope's in-use H100e (model.west_core_scope: west, default, or us); C_used is
                       the build-out's own used-compute rule on it. phase2.west_perf is not applied on top.

Outputs (each region, arrays by step, end of quarter): installed, powered, added_q (gross installs in the quarter), need_gw (GW the
installed stock needs), gw (installed_power), power_short (the GW the build-out lost to the shock: baseline gw - gw, floored at 0;
0 in the baseline), unpowered_gw (need_gw - gw, floored at 0: installed hardware without power), power_capacity (the power path,
H100e), power_bound (need > power: the power path binds; else the supply path), inflow and supply (by calendar quarter from 2022Q4), kw_scale, shipments (world B300e), wafers (implied TSMC logic wafers); and gate scalars at end-2026 (installed_end2026,
gw0, need_gw_end2026_rated).

Units: H100e; GW facility. Everything is elementwise by draw, so a batch of N equals N single draws (tests/test_west_core.py).
"""

from __future__ import annotations

import copy

import numpy as np

FLAG = "west_core"
ON = "stockflow"
CHAIN_KEYS = ("cowos", "hbm:skhynix", "hbm:samsung", "hbm:micron", "wafer:n3", "wafer:n4")
# a text's relief keys, as bwest._retaliation reads them: _window has no relief, so a text may not carry them with chain keys
# (D-RS-PF206-01)
RELIEF_KEYS = ("end_q", "relief", "end2_q", "relief2", "relief_u", "relief_prob")
VENDORS = ("skhynix", "samsung", "micron")
HIST_START = (2022, 4)  # CTS counts chips sold since 2022Q4
SALES_YEARS = (2022, 2023, 2024, 2025, 2026, 2027)
KW_REF = (2026, 3)  # kW per B300e is the GB300 NVL72 of 2026: dated at mid-2026 (the start of 2026Q3)
REGIONS = ("us", "west")


def on(cfg) -> bool:
    """Whether the config runs the stock-and-flow core (model.west_core stockflow)."""
    return (cfg.get("model") or {}).get(FLAG, "buildout") == ON


def config(cfg, power="anchored", scope="west", paths="min"):
    """The config with the core on: the flag, its settings (and west_start_fill on: the build-out's sources' pipeline filled at t = 0,
    D-RS-C2-06) and its params directory beside the config's own."""
    c = copy.deepcopy(cfg)
    c["model"] = {**c["model"], FLAG: ON, "west_core_power": power, "west_core_scope": scope, "west_core_paths": paths, "west_start_fill": "on"}
    return c  # the core's rows are in params/west_core.csv (D-RS-C2-14): no extra directory


def _off(cfg):
    return {**cfg, "model": {k: v for k, v in cfg["model"].items() if k != FLAG}}


def _qindex(label):
    y, q = label.split("Q")
    return (int(y) - HIST_START[0]) * 4 + int(q) - HIST_START[1]


def _vec(x, N):
    return np.broadcast_to(np.asarray(x, dtype=float), (N,)).astype(float)


def _val(P, x, N):
    """A cut's depth: a number, a parameter name, or a product "a*b" of parameter names (as west._retaliation reads them)."""
    if isinstance(x, str):
        out = np.ones(N)
        for k in x.split("*"):
            out = out * _vec(P[k], N)
        return out
    return _vec(x, N)


def _window(P, cfg, grid, c_Z, N):
    """(N, T) 0/1: the cut window of each draw (core.cut_window by draw: scenario.cut_start_q, and the sunset when it lapses)."""
    chain, relief = sorted(k for k in c_Z if k in CHAIN_KEYS), sorted(k for k in c_Z if k in RELIEF_KEYS)
    if chain and relief:
        raise ValueError(
            f"west_core._window: a text with chain keys {chain} and relief keys {relief}: the chain window has no relief "
            "(it would keep the chain cut at full depth after the relief; D-RS-PF206-01, F4)"
        )
    start = np.array([int(round(v)) * grid.spq for v in _vec(P["scenario.cut_start_q"], N)])
    lapses = cfg["model"].get("sunset") if c_Z.get("sunset") is None else c_Z.get("sunset")
    end = start + np.array([int(round(v * grid.spq)) for v in _vec(P["scenario.sunset_q"], N)]) if lapses else np.full(N, grid.n)
    t = np.arange(grid.n)[None, :]
    return ((t >= start[:, None]) & (t < end[:, None])).astype(float)


def shipments(P, cfg, grid, c_Z, N):
    """(S0, S, CN, years, c0): baseline and shocked shipments of US-designed AI accelerators (world, B300e a quarter), and Chinese
    designers' (CN, never cut: only in the base the end-location shares are read on), (N, Q) on the calendar 2022Q4 .. the grid's last
    quarter; each quarter's calendar year; the grid's first quarter's index."""
    if grid.spq != 1:
        raise NotImplementedError("west_core: quarterly grid only (steps_per_quarter 1)")
    c0 = _qindex(grid.labels[0])
    Q = c0 + grid.n
    years = HIST_START[0] + (np.arange(Q) + HIST_START[1] - 1) // 4
    qin = (np.arange(Q) + HIST_START[1] - 1) % 4
    last = int(years[-1]) + 1
    scale = _vec(P["west_core.sales_scale"], N)
    g = _vec(P["west_core.ship_growth_yr"], N)

    def quarterly(row, k=scale):
        A = {y: _vec(P[f"{row}.{y}"], N) * k for y in SALES_YEARS}
        for y in range(SALES_YEARS[-1] + 1, last + 1):
            A[y] = A[y - 1] * (1 + g)
        out = np.zeros((N, Q))
        for y in sorted(set(years.tolist())):
            r = (A[y + 1] / A[y]) ** 0.25  # quarterly growth within the year, on the growth to the next
            w = r[:, None] ** np.arange(4)[None, :]
            w = w / w.sum(axis=1, keepdims=True)
            sel = np.flatnonzero(years == y)
            out[:, sel] = A[y][:, None] * w[:, qin[sel]]
        return out

    # model.west_core_cn_scale (D-RS-BF-01 item 5b): own (default): Chinese designers' sales on their own rows
    # (west_core.cn_sales.<y> carry their own ranges); west_core.sales_scale is the US-designed series' unit uncertainty (CTS's +-25%
    # at 80% on TrendForce's series, Maia / Gaudi inside its US column; D-RS-EUNDO-01e), not theirs. sales (variant
    # west_core_cn_scale_sales): x sales_scale too.
    cn_k = scale if cfg["model"].get("west_core_cn_scale", "sales") == "sales" else 1.0
    S0, CN = quarterly("west_core.sales"), quarterly("west_core.cn_sales", cn_k)
    S = S0.copy()
    cuts = {k: _val(P, v, N) for k, v in (c_Z or {}).items() if k in CHAIN_KEYS}
    if cuts:
        win = np.zeros((N, Q))
        win[:, c0:] = _window(P, cfg, grid, c_Z, N)
        zero = np.zeros(N)
        d_c = cuts.get("cowos", zero)
        sh = np.stack([_vec(P[f"west_core.hbm_share.{v}"], N) for v in VENDORS])
        d_h = (np.stack([cuts.get(f"hbm:{v}", zero) for v in VENDORS]) * sh).sum(axis=0) / sh.sum(axis=0)
        n3 = _vec(P["west_core.n3_share"], N)
        d_w = cuts.get("wafer:n3", zero) * n3 + cuts.get("wafer:n4", zero) * (1 - n3)
        cap_c = S0 * (1 - d_c[:, None] * win)
        cap_h = S0 * (1 + _vec(P["west_core.hbm_spare"], N))[:, None] * (1 - d_h[:, None] * win)
        cap_w = S0 * (1 + _vec(P["west_core.wafer_spare"], N))[:, None] * (1 - d_w[:, None] * win)
        S = np.minimum(np.minimum(S0, cap_c), np.minimum(cap_h, cap_w))
    return S0, S, CN, years, c0


def _lagged(S, L):
    """Installs: S shifted by the fractional lag L (N,) quarters: (1 - f) S(q - k) + f S(q - k - 1), k = floor(L)."""
    N, Q = S.shape
    k = np.floor(L).astype(int)
    f = L - k
    q = np.arange(Q)[None, :]
    a, b = q - k[:, None], q - k[:, None] - 1
    take = lambda i: np.where(i >= 0, np.take_along_axis(S, np.clip(i, 0, Q - 1), axis=1), 0.0)  # noqa: E731
    return (1 - f)[:, None] * take(a) + f[:, None] * take(b)


def _share(P, years, N, region):
    """(N, Q): the region's share of each quarter's world installs."""
    if region == "west":  # D-RS-C2-07: US + allies, so the US never exceeds the West
        return np.broadcast_to((_vec(P["west_core.us_share"], N) + _vec(P["west_core.allies_share"], N))[:, None], (N, len(years))).copy()
    s = _vec(P["west_core.us_share"], N)[:, None] * np.ones((1, len(years)))
    s[:, years == 2027] *= _vec(P["west_core.us_flow_ratio.2027"], N)[:, None]
    s[:, years >= 2028] *= _vec(P["west_core.us_flow_ratio.2028"], N)[:, None]
    return s


def _kw(P, Q, N):
    """(N, Q): facility kW per H100e of each quarter's cohort (dated at the quarter's middle). To 2026Q4: kW per B300e of mid-2026
    (GB300) moved by west.perf_growth_q a quarter (earlier cohorts heavier). 2027: the N3 step, kW per B300e / ((1 - n3_share) +
    n3_share x n3_eff), held through the year; from 2028Q1 west.perf_growth_q a quarter again."""
    ref = (KW_REF[0] - HIST_START[0]) * 4 + KW_REF[1] - HIST_START[1]
    c27, c28 = _qindex("2027Q1"), _qindex("2028Q1")
    kw0 = (_vec(P["west_core.kw_per_b300e"], N) / _vec(P["west_core.h100e_per_b300e"], N))[:, None]
    g = _vec(P["west.perf_growth_q"], N)[:, None]
    n3 = _vec(P["west_core.n3_share"], N)[:, None]
    c = np.arange(Q)[None, :] + 0.5
    trend = kw0 * (1 + g) ** (ref - c)
    step = kw0 / ((1 - n3) + n3 * _vec(P["west_core.n3_eff"], N)[:, None]) * (1 + g) ** -np.maximum(c - c28, 0.0)
    return np.where(c < c27, trend, step)


def _alive(P, Q, N):
    """(N, Q): the share of a cohort still in service at each age a = 0 .. Q-1 quarters: min(1, max(0, life - a))."""
    life = _vec(P["west.hw_life_q"], N)
    return np.clip(life[:, None] - np.arange(Q)[None, :], 0.0, 1.0)


def _stock(inflow, alive, c):
    """(N, V) cohorts in service at the end of quarter c: inflow[:, v] x alive(c - v) for v <= c."""
    v = np.arange(c + 1)
    return inflow[:, : c + 1] * alive[:, c - v]


def _powered(H, kw, avail_kw):
    """Powered H100e of the cohorts H (N, V) given avail_kw (N,): newest cohort first (it needs the least power per H100e)."""
    need = (H * kw)[:, ::-1]
    before = np.cumsum(need, axis=1) - need
    with np.errstate(divide="ignore", invalid="ignore"):
        frac = np.where(need > 0, np.clip((avail_kw[:, None] - before) / need, 0.0, 1.0), 0.0)
    return (H[:, ::-1] * frac).sum(axis=1)


def _end_of_quarter(pw):
    """(N, T): the build-out's power at the END of each quarter. west._sites records P_W[t] at the start of step t, before that
    step's building (P_W[0] = P_W0), so the end of quarter t is P_W[t + 1]; the last quarter's end carries the last step's growth."""
    pw = np.asarray(pw, dtype=float)
    last = pw[:, -1:] * np.divide(pw[:, -1:], pw[:, -2:-1], out=np.ones_like(pw[:, -1:]), where=pw[:, -2:-1] > 0)
    return np.concatenate([pw[:, 1:], last], axis=1)


def levels(P, cfg, grid, c_Z=None, ratio_hw=None, pw=None, pw0=None, base=None):
    """The core on a batch parameter set P (or one draw, N = 1): {region: {line: (N, T), (N, Q) or (N,)}}.

    ratio_hw (N, T): the build-out's hardware layer over its baseline as it records it (start of each step; read at t + 1;
    None: 1). pw (N, T): the build-out's energised power P_W as it
    records it (start of each step; None: P_W0 throughout), pw0 the baseline's P_W0. base: the baseline's core output, None for a
    baseline: a shocked run reads its baseline's GW0, kW scale, GW path, supply and installs.

    Power (model.west_core_power; D-RS-C2-06): anchored (default): GW0 = west_core.gw0.us (x (us + allies) / us for the West) and
    every cohort's kW scaled so that the end-2026 stock needs (1 + west.chip_margin) x GW0; margin (variant, D-RS-C2-03's default):
    GW0 = rated need / (1 + margin); evidence (variant): GW0 from the row, rated kW. Under anchored GW0 and kW per chip cancel,
    exact to rounding (<= 3e-14 relative), from every output but the GW lines (GW0) and the diagnostics (kW): the scale is
    west.chip_margin (D-RS-AL-01, -01b). GW at the end of quarter t reads P_W[t + 1].
    Timing (D-RS-C2-06 item 1; D-RS-BF-01c): state at t is built from inputs dated t, and a rate over [t, t + 1) counts at t + 1.
    The build-out's P_W[t] and N_W[t] are its state at the start of quarter t (west._sites records them before the step builds); the
    core's index t is the END of quarter t (its stock holds quarter t's installs), the build-out's t + 1. So both build-out inputs are
    read at t + 1 through _end_of_quarter: GW(t) from P_W[t + 1] and the hardware scale ratio_hw[t + 1].

    Paths (model.west_core_paths): min (default): every chip shipped is installed, in use = min(supply path, power path) by draw
    and quarter (the merit order); a chain cut lowers the supply path, a West retaliation the power path (P_W) and the build-out's
    hardware layer (ratio_hw). power (diagnostic): installs capped by (1 + margin) x GW; supply (diagnostic): power follows demand.
    History (to 2026Q4) is CTS's."""
    from .batch import size

    N = size(P)
    S0, S, CN, years, c0 = shipments(P, cfg, grid, c_Z or {}, N)
    Q, T = S.shape[1], grid.n
    L = _vec(P["west_core.install_lag_q"], N)
    world = _lagged(S + CN, L) * _vec(P["west_core.h100e_per_b300e"], N)[:, None]  # the world's installs, H100e
    kw_rated, alive = _kw(P, Q, N), _alive(P, Q, N)
    # D-RS-BF-01c: the build-out's hardware ratio at the end of quarter t (its t + 1), as P_W below
    rh = np.ones((N, T)) if ratio_hw is None else _end_of_quarter(np.asarray(ratio_hw, dtype=float).reshape(N, T))
    pw0 = _vec(P["west.P_W0"] if pw0 is None else pw0, N)
    pwt = np.broadcast_to(pw0[:, None], (N, T)) if pw is None else _end_of_quarter(np.asarray(pw, dtype=float).reshape(N, T))
    mode = cfg["model"].get("west_core_power", "anchored")
    paths = cfg["model"].get("west_core_paths", "min")
    if mode not in ("anchored", "margin", "evidence") or paths not in ("min", "power", "supply"):
        raise ValueError(f"model.west_core_power {mode!r} (anchored | margin | evidence), west_core_paths {paths!r} (min | power | supply)")
    margin = 1 + _vec(P["west.chip_margin"], N)
    n3 = _vec(P["west_core.n3_share"], N)
    per_wafer = np.where(
        years[None, :] >= 2027,
        n3[:, None] / _vec(P["west_core.b300e_per_wafer.n3"], N)[:, None] + (1 - n3[:, None]) / _vec(P["west_core.b300e_per_wafer.n4"], N)[:, None],
        1 / _vec(P["west_core.b300e_per_wafer.n4"], N)[:, None],
    )
    out = {}
    for region in REGIONS:
        supply = world * _share(P, years, N, region)  # what the chips would allow, by quarter
        H_end = _stock(supply, alive, c0 - 1)
        need_rated = (H_end * kw_rated[:, :c0]).sum(axis=1) / 1e6  # GW the end-2026 stock needs at rated kW
        evid = _vec(P["west_core.gw0.us"], N) * (1.0 if region == "us" else 1 + _vec(P["west_core.allies_share"], N) / _vec(P["west_core.us_share"], N))
        if base is not None:
            g0, k = _vec(base[region]["gw0"], N), _vec(base[region]["kw_scale"], N)
        elif mode == "anchored":
            g0 = evid
            k = margin * g0 / need_rated
        elif mode == "margin":
            g0, k = need_rated / margin, np.ones(N)
        else:
            g0, k = evid, np.ones(N)
        kw = kw_rated * k[:, None]
        gw = g0[:, None] * pwt / pw0[:, None]
        base_pw = None if base is None else base[region]["pw_end"]
        if paths == "power" and base is None:  # diagnostic: installs capped by power (D-RS-C2-03)
            inflow = supply.copy()
            for t in range(T):
                c = c0 + t
                v = np.arange(c)
                prev = (inflow[:, :c] * alive[:, c - v] * kw[:, :c]).sum(axis=1)  # kW the cohorts still in service need
                cap = np.maximum(margin * gw[:, t] * 1e6 - prev, 0.0) / kw[:, c]
                inflow[:, c] = np.minimum(supply[:, c], cap)
        elif paths == "power":
            inflow = np.minimum(base[region]["inflow"], supply)  # a cut bites only below what power carries
        else:  # min, supply: every chip shipped is installed
            inflow = supply
        inst, powd, need, pcap = np.zeros((N, T)), np.zeros((N, T)), np.zeros((N, T)), np.zeros((N, T))
        for t in range(T):
            H = _stock(inflow, alive, c0 + t) * rh[:, t : t + 1]
            inst[:, t] = H.sum(axis=1)
            need[:, t] = (H * kw[:, : c0 + t + 1]).sum(axis=1) / 1e6
            if paths == "supply":  # diagnostic: power follows demand
                gw[:, t] = need[:, t] if base is None else base[region]["gw"][:, t] * pwt[:, t] / base_pw[:, t]
            powd[:, t] = _powered(H, kw[:, : c0 + t + 1], gw[:, t] * 1e6)
            spare = np.maximum(gw[:, t] - need[:, t], 0.0) * 1e6 / kw[:, c0 + t]  # power not used, at the newest cohort's kW
            pcap[:, t] = powd[:, t] + spare  # the power path: H100e its GW can run
        gw_base = gw if base is None else base[region]["gw"]
        out[region] = dict(
            installed=inst,
            powered=powd,
            power_capacity=pcap,
            added_q=inflow[:, c0:] * rh,
            need_gw=need,
            gw=gw,
            power_short=np.maximum(gw_base - gw, 0.0),
            unpowered_gw=np.maximum(need - gw, 0.0),
            power_bound=need > gw * (1 + 1e-12),
            inflow=inflow,
            supply=supply,
            kw_scale=k,
            pw_end=pwt.copy(),
            installed_end2026=H_end.sum(axis=1),
            gw0=g0,
            need_gw_end2026_rated=need_rated,
            shipments=S[:, c0:],
            shipments_baseline=S0[:, c0:],
            wafers=(S * per_wafer)[:, c0:],
        )
    return out


def _scope(cfg):
    s = cfg["model"].get("west_core_scope", "west")
    if s not in REGIONS:
        raise ValueError(f"model.west_core_scope: {s!r} (us | west)")
    return s


def _chain_free(c_Z):
    return {k: v for k, v in (c_Z or {}).items() if k not in CHAIN_KEYS}


def _merge(bo, core, cfg):
    """The West run's output under the flag: the build-out's keys (kept under _bo for its own replay), C the scope's powered H100e,
    N_W its installed H100e, B_W the installed without power, C_buildout the build-out's own C."""
    s = core[_scope(cfg)]
    out = dict(bo)
    out["_bo"] = bo
    out["C_buildout"] = bo["C"]
    out["west_core"] = core
    out["C"] = s["powered"]
    out["N_W"] = s["installed"]
    out["B_W"] = s["installed"] - s["powered"]
    out.pop("C_used", None)
    return out


def simulate_one(p, cfg, grid, c_Z=None, base=None, rng=None):
    """west.simulate under the flag, one draw: the build-out block (flag off, chain keys removed), then the core on its power."""
    from . import west

    off = _off(cfg)
    bo = west.simulate(p, off, grid, _chain_free(c_Z), None if base is None else base["_bo"], rng)
    P = dict(p)
    P["_N"] = 1
    rh = None if base is None else _ratio(bo["N_W"], base["_bo"]["N_W"])
    core = levels(P, cfg, grid, c_Z, rh, bo["P_W"], p["west.P_W0"], None if base is None else _batch1(base["west_core"]))
    core = {r: {k: v[0] for k, v in d.items()} for r, d in core.items()}  # one draw: (T,) paths and scalars, as west.simulate's
    return west._used(_merge(bo, core, cfg), p, cfg, base)


def _batch1(core):
    """A one-draw core output as a batch of one (what levels reads from a baseline)."""
    return {r: {k: np.asarray(v)[None, ...] for k, v in d.items()} for r, d in core.items()}


def _ratio(n, n0):
    n, n0 = np.asarray(n, dtype=float), np.asarray(n0, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(n0 > 0, n / n0, 1.0)


def simulate_batch(P, cfg, grid, c_Z=None, base=None, lean=False):
    """bwest.simulate under the flag, every draw of P."""
    from . import bwest
    from .batch import size

    N = size(P)
    off = _off(cfg)
    bo = bwest.simulate(P, off, grid, _chain_free(c_Z), None if base is None else base["_bo"])  # never lean: the core reads P_W
    rh = None if base is None else _ratio(bo["N_W"], base["_bo"]["N_W"])
    core = levels(P, cfg, grid, c_Z, rh, bo["P_W"], P["west.P_W0"], None if base is None else base["west_core"])
    if lean:  # bwest's lean sets, and what the core's own scenario runs read from their baseline (_bo: P_W and N_W too)
        bo = {k: v for k, v in bo.items() if k in (bwest.READ_BASE + ("P_W",) if base is None else bwest.READ)}
        core = {
            r: {k: v for k, v in d.items() if k in ("gw0", "kw_scale", "gw", "pw_end", "inflow", "supply", "installed", "powered")} for r, d in core.items()
        }
    return bwest._used(_merge(bo, core, cfg), P, cfg, base, N)


# D-PILZ-MERGE-MIRROR-01 (Quinn, 18 Dec 2026: "it should mirror"): model.us_stock_mirror. The core above counts every chip the US
# (and the West) installs: shipments x end-location share, lagged and retired (levels: supply = world x _share; inflow = supply), with
# no cluster-size data, so China's frontier-usable threshold was never applied to it. Under us_stock_mirror on, every China-vs-US
# comparison reads the US (West) stock on China's stock definition, per draw: the all-chips stock x mirror_factor, where
#   stock_def all     1 (every chip on both sides)
#   stock_def fu      s, the US share of installed H100e in clusters of >= model.fu_threshold accelerators (west_core.us_fu_share.T2k.<y>,
#                     year-end y, linear between year-ends; one quantile for every year, tied in the core module's tied_rows)
#   stock_def fu_pen  s + d (1 - s), d = mirror_d: under small_cluster_d row the draw's conv.small_cluster_value (the SAME draw China's
#                     penalised stock reads); under s1 | s2 | s3 the scenario's formula with the US's own R = s / (1 - s)
#                     (D-PILZ-MERGE-INTEG-01)
# off (the rule before): 1 in every variant. The core's own lines (installed, powered, the months axis) are not changed: only the
# comparison series (grid.build export us_/west_installed_mirror_*, the article's multiples and years behind) read the factor.
MIRROR_FLAG = "us_stock_mirror"
MIRROR_YEARS = (2024, 2025, 2026, 2027, 2028, 2029, 2030)
MIRROR_ANCHOR = "west_core.us_fu_share.T2k.2026"


def mirror_rows(threshold: str = "T2k") -> tuple:
    return tuple(f"west_core.us_fu_share.{threshold}.{y}" for y in MIRROR_YEARS)


def mirror_on(cfg) -> bool:
    v = (cfg.get("model") or {}).get(MIRROR_FLAG, "off")
    v = {True: "on", False: "off"}.get(v, v) if isinstance(v, bool) else v  # YAML 1.1 reads a bare on / off as a boolean
    if v not in ("on", "off"):
        raise ValueError(f"model.{MIRROR_FLAG}: {v!r} (on | off)")
    return v == "on"


def mirror_share(P, N, t_end):
    """(N, len(t_end)): the US large-cluster share s at times t_end (years; the end of year y is y + 1, the end of quarter q of y is
    y + q / 4), linear between year-ends, held flat outside 2024-2030."""
    xs = np.array([y + 1.0 for y in MIRROR_YEARS])
    S = np.column_stack([_vec(P[r], N) for r in mirror_rows()])
    t = np.clip(np.asarray(t_end, dtype=float), xs[0], xs[-1])
    out = np.empty((N, len(t)))
    for j, tj in enumerate(t):
        i = min(int(np.searchsorted(xs, tj, side="right")) - 1, len(xs) - 2)
        w = (tj - xs[i]) / (xs[i + 1] - xs[i])
        out[:, j] = (1 - w) * S[:, i] + w * S[:, i + 1]
    return out


def mirror_factor(P, cfg, N, t_end):
    """(N, len(t_end)): what multiplies the US (West) all-chips stock so it is counted on China's stock definition (see above); ones
    under us_stock_mirror off or stock_def all. Raises for a threshold with no US rows (T1k, T10k): no evidence at those sizes."""
    m = cfg.get("model") or {}
    one = np.ones((N, len(np.atleast_1d(t_end))))
    sd = m.get("stock_def", "all")
    if not mirror_on(cfg) or sd == "all":
        return one
    if sd not in ("fu", "fu_pen"):
        raise ValueError(f"model.stock_def {sd!r}: us_stock_mirror knows all | fu | fu_pen")
    if m.get("fu_threshold", "T2k") != "T2k":
        raise ValueError(f"model.us_stock_mirror on: no US large-cluster rows at fu_threshold {m.get('fu_threshold')!r} (T2k only)")
    s = mirror_share(P, N, np.atleast_1d(t_end))
    if sd == "fu":
        return s
    return s + mirror_d(P, m, N)[:, None] * (1 - s)


def mirror_d(P, m, N):
    """(N,): the value d of a US chip outside the large clusters under stock_def fu_pen (D-PILZ-MERGE-INTEG-01). Under
    model.small_cluster_d row: the draw's conv.small_cluster_value (the SAME draw China reads; the mirror lane's rule). Under a
    conditional scenario s1 | s2 | s3: the scenario's formula (china.small_cluster_d) on the SAME draws of its conv.scv rows as China,
    with the US's own R = s / (1 - s), s the US large-cluster share at end-2026 (the starting stock, as China's R is its starting
    stock's FU / (all - FU)), held over the horizon; R = inf (A = 1) where s = 1."""
    sc = m.get("small_cluster_d", "row")
    if sc == "row":
        return _vec(P["conv.small_cluster_value"], N)
    from .china import SCV_ROWS, small_cluster_d

    if sc not in SCV_ROWS:
        raise ValueError(f"model.small_cluster_d: {sc!r} is not row, s1, s2 or s3")
    s0 = mirror_share(P, N, [2027.0])[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        R = np.where(s0 < 1.0, s0 / np.where(s0 < 1.0, 1.0 - s0, 1.0), np.inf)
    return np.broadcast_to(np.asarray(small_cluster_d({r: _vec(P[r], N) for r in SCV_ROWS[sc]}, sc, R), dtype=float), (N,)).astype(float)


def quarter_end_years(labels) -> np.ndarray:
    """Times (years) of the ends of quarters labelled 'YYYYQn': y + n / 4."""
    return np.array([int(lab[:4]) + int(lab[-1]) / 4.0 for lab in labels])
