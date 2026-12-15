"""D-RS-FIGSG-01: China-alone delay (months) from per-draw level paths. delay[i, t] = 3 (t - u), u the latest time <= t where the
reference path (same draw) equals the package level at t, log-linear between quarter-ends (a crossing on a falling segment counts, as in the grid); searched back to column 0 (end-2026)
only. Where the package is above the reference the delay is negative (a lead): u is the earliest time >= t where the reference reaches
the package level, as the grid's delay_china_installed does. Returns (delay, nocross) where nocross marks draws/columns with no crossing in the window (delay then
= 3 t, the window length, a lower bound)."""

import numpy as np


def delay_from_levels(ref, pkg):
    """Delay (months) and no-crossing mask from per-draw level paths; see the module docstring."""
    lr, lp = np.log(ref), np.log(pkg)
    n, T = ref.shape
    out = np.zeros((n, T))
    nocross = np.zeros((n, T), bool)
    for t in range(T):
        need = lp[:, t] < lr[:, t] - 1e-12
        found = np.zeros(n, bool)
        for k in range(t, 0, -1):
            a, b = lr[:, k - 1], lr[:, k]
            hit = need & ~found & (np.minimum(a, b) <= lp[:, t]) & (lp[:, t] <= np.maximum(a, b)) & (b != a)
            u = (k - 1) + (lp[:, t] - a) / np.where(b != a, b - a, 1.0)
            out[hit, t] = 3.0 * (t - u[hit])
            found |= hit
        up = lp[:, t] > lr[:, t] + 1e-12
        for k in range(t, T - 1):
            a, b = lr[:, k], lr[:, k + 1]
            hit = up & ~found & (np.minimum(a, b) <= lp[:, t]) & (lp[:, t] <= np.maximum(a, b)) & (b != a)
            u = k + (lp[:, t] - a) / np.where(b != a, b - a, 1.0)
            out[hit, t] = 3.0 * (t - u[hit])
            found |= hit
        miss = (need | up) & ~found
        out[miss & need, t] = 3.0 * t
        out[miss & up, t] = -3.0 * (T - 1 - t)
        nocross[miss, t] = True
    return out, nocross
