"""D-RS-FIGSG-02: delay from the running-max envelope of the no-new-controls path, searched from end-2026 onward (grid basis).
delay[i, t] = 3 (t - u), u = first time v >= 0 with M(v) = max_{w<=v} ref(w) reaching pkg(t) (log-linear between quarter-ends);
0 before the draw's cut. Returns (delay, low_bound, high_bound) masks for package below M(0) / never reached."""

import numpy as np


def delay_envelope(ref, pkg, cut):
    """Delay from the running-max envelope of ref reaching pkg; see the module docstring."""
    lm = np.maximum.accumulate(np.log(ref), axis=1)
    lp = np.log(pkg)
    n, T = ref.shape
    out = np.zeros((n, T))
    below = np.zeros((n, T), bool)
    never = np.zeros((n, T), bool)
    for t in range(T):
        y = lp[:, t]
        post = t >= cut
        u = np.full(n, np.nan)
        b0 = y <= lm[:, 0]
        u[b0] = 0.0
        below[:, t] = post & (y < lm[:, 0])
        for k in range(1, T):
            a, b = lm[:, k - 1], lm[:, k]
            hit = np.isnan(u) & (a < y) & (y <= b)
            u[hit] = (k - 1) + (y[hit] - a[hit]) / (b[hit] - a[hit])
        nv = np.isnan(u)
        u[nv] = T - 1
        never[:, t] = post & nv
        out[:, t] = np.where(post, 3.0 * (t - u), 0.0)
    return out, below, never
