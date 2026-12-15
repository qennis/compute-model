"""D-RS-FIGSG-03 / -03a (see decisions/D-RS-FIGSG-01.csv): the grid's delay with the envelope lookup (b) and the dip-aware below branch (d)."""

import numpy as np


def delay_03(ref, pkg, cut, G):
    """Delay (months) per draw and quarter: the grid value G, replaced by the envelope lookup (b) or the dip-aware branch (d)."""
    x0, xs = np.log(ref), np.log(pkg)
    n, T = ref.shape
    M = np.maximum.accumulate(x0, axis=1)
    Gz = np.nan_to_num(G)
    out = np.where(np.arange(T)[None, :] >= cut[:, None], Gz, 0.0)
    kind = np.full((n, T), "", dtype=object)
    stats = dict(b=0, c=0, d=0, d_gback_this_cell=0, d_gback_other_cell=0, d_gback_missing=0)
    # g_back per draw from any grid below-branch cell (no earlier x0 <= xs; xs < x0[t])
    gb = np.full(n, np.nan)
    gcell = np.zeros((n, T), bool)
    for t in range(1, T):
        earlier_le = (x0[:, :t] <= xs[:, t : t + 1]).any(1)
        bel = (t >= cut) & np.isfinite(G[:, t]) & (xs[:, t] < x0[:, t] - 1e-12) & ~earlier_le & (np.abs(t - G[:, t] / 3) > 1e-9)
        g = (xs[:, t] - x0[:, 0]) / (t - G[:, t] / 3)
        gcell[bel, t] = True
        gb = np.where(np.isnan(gb) & bel, g, gb)
    fb = np.isnan(gb)
    gb = np.where(fb, np.maximum.reduce([(x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (T - 1), np.full(n, 1e-3)]), gb)  # -03a
    for t in range(T):
        post = (t >= cut) & np.isfinite(G[:, t])
        lagc = post & (xs[:, t] < x0[:, t] - 1e-12)
        mono_t = (np.diff(x0[:, : t + 1], axis=1) >= 0).all(1) if t > 0 else np.ones(n, bool)
        below = lagc & (xs[:, t] < x0[:, 0])
        b = lagc & ~below
        # (b) first time M reaches xs
        u = np.full(n, np.nan)
        for k in range(1, t + 1):
            a, c = M[:, k - 1], M[:, k]
            hit = b & np.isnan(u) & (a < xs[:, t]) & (xs[:, t] <= c)
            u[hit] = (k - 1) + (xs[hit, t] - a[hit]) / (c[hit] - a[hit])
        hit0 = b & np.isnan(u) & (xs[:, t] <= M[:, 0])
        u[hit0] = 0.0
        out[b, t] = 3.0 * (t - u[b])
        kind[b, t] = "b"
        stats["b"] += int(b.sum())
        c_ = below & mono_t
        kind[c_, t] = "c"
        stats["c"] += int(c_.sum())  # grid value kept
        d = below & ~mono_t
        stats["d"] += int(d.sum())
        stats["d_gback_this_cell"] += int((d & gcell[:, t]).sum())
        stats["d_gback_other_cell"] += int((d & ~gcell[:, t] & np.isfinite(gb)).sum())
        stats["d_gback_missing"] += int((d & fb).sum())  # -03a: lower-bound g_back, delay an upper bound
        out[d, t] = 3.0 * (x0[d, t] - xs[d, t]) / gb[d]
        kind[d, t] = "d"
    return out, kind, stats
