"""Compiled kernels (numba) for the hot loops of the batch China block (model/bchina.py).

The step loop of bchina._run is one kernel (run_loop: blocks of draws, each through every step, so a block's state stays in cache),
and a few kernels serve the code around it (the failures before the first step, the power budget by cohort, per-row shifts). They
keep a draw's state in registers instead of building (N,)-, (N, T)- or (N, bins)-sized temporaries, so a batch call streams far less
memory: what limits ten batch processes running at once. bchina calls them where `ON` is true and keeps its numpy code as the
reference path otherwise (MATCH_NUMBA=0, or numba not installed).

Exactness: every kernel does the same IEEE operations in the same order as the numpy code it replaces (which is bit for bit the
per-draw code), so the results are identical, not close:
- numba compiles without fastmath, so LLVM neither reassociates nor contracts a * b + c into a fused multiply-add
  (tests/test_batch_china.py::test_kernels_no_fma checks it on values where an FMA changes the last bit);
- `_pairwise` is numpy's pairwise summation (numpy/_core/src/umath/loops_utils.h.src, DOUBLE_pairwise_sum): a plain loop below 8
  elements, 8 accumulators up to 128, halves (rounded down to a multiple of 8) above. np.sum(x) and np.add.reduceat over a segment
  [zero, x...] both equal 0.0 + _pairwise(x) (reduceat adds the segment's first element to the pairwise sum of the rest);
- `_mn` / `_mx` are np.minimum / np.maximum: NaN propagates, otherwise the first argument on ties;
- exp, log1p and x ** y call the same libm functions numpy calls on this platform (checked bit for bit by the tests).
- an array to the power of a Python float takes numpy's fast paths (square, sqrt, reciprocal: not pow): `_spow` does the same.
"""

from __future__ import annotations

import math
import os

import numpy as np

try:
    if os.environ.get("MATCH_NUMBA", "1") == "0":
        raise ImportError("MATCH_NUMBA=0")
    from numba import njit

    ON = True
except ImportError:  # the numpy code in bchina runs instead
    ON = False

    def njit(*args, **kwargs):
        if args and callable(args[0]):
            return args[0]
        return lambda f: f


@njit(cache=True, error_model="numpy")
def _pw0(a, lo, n):
    """numpy's pairwise sum of a[lo:lo + n] for n <= 128 (contiguous)."""
    if n < 8:
        res = 0.0
        for i in range(n):
            res += a[lo + i]
        return res
    r0 = a[lo]
    r1 = a[lo + 1]
    r2 = a[lo + 2]
    r3 = a[lo + 3]
    r4 = a[lo + 4]
    r5 = a[lo + 5]
    r6 = a[lo + 6]
    r7 = a[lo + 7]
    m = n - (n % 8)
    i = 8
    while i < m:
        r0 += a[lo + i]
        r1 += a[lo + i + 1]
        r2 += a[lo + i + 2]
        r3 += a[lo + i + 3]
        r4 += a[lo + i + 4]
        r5 += a[lo + i + 5]
        r6 += a[lo + i + 6]
        r7 += a[lo + i + 7]
        i += 8
    res = ((r0 + r1) + (r2 + r3)) + ((r4 + r5) + (r6 + r7))
    while i < n:
        res += a[lo + i]
        i += 1
    return res


# numpy recurses on halves (rounded down to a multiple of 8) above 128 elements; a cached numba function must not recurse, so each
# level is its own function: _pwk sums up to 128, 248, 488, 968, 1928, 3848, 7688, 15368, 30728 elements for k = 0..8
@njit(cache=True, error_model="numpy")
def _pw1(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw0(a, lo, n2) + _pw0(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw2(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw1(a, lo, n2) + _pw1(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw3(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw2(a, lo, n2) + _pw2(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw4(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw3(a, lo, n2) + _pw3(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw5(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw4(a, lo, n2) + _pw4(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw6(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw5(a, lo, n2) + _pw5(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw7(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw6(a, lo, n2) + _pw6(a, lo + n2, n - n2)


@njit(cache=True, error_model="numpy")
def _pw8(a, lo, n):
    if n <= 128:
        return _pw0(a, lo, n)
    n2 = n // 2
    n2 -= n2 % 8
    return _pw7(a, lo, n2) + _pw7(a, lo + n2, n - n2)


PAIRWISE_MAX = 8192  # numpy's reductions go through buffers of 8,192 elements: longer sums are pairwise per buffer


@njit(cache=True, error_model="numpy")
def _pairwise(a, lo, n):
    """numpy's pairwise sum of a[lo:lo + n] (contiguous; n <= PAIRWISE_MAX, where it equals np.sum)."""
    if n > 8192:
        raise ValueError("bchina_jit._pairwise: more than 8,192 elements")
    return _pw8(a, lo, n)


@njit(cache=True, error_model="numpy", inline="always")
def _mn(a, b):
    """np.minimum(a, b)."""
    if a != a or a <= b:
        return a
    return b


@njit(cache=True, error_model="numpy", inline="always")
def _mx(a, b):
    """np.maximum(a, b)."""
    if a != a or a >= b:
        return a
    return b


# --- the chip stock by age (retire_mode lifetime and split): bchina._Padded rows ------------------------------------------------

_SQ3, _PI = math.sqrt(3), math.pi


@njit(cache=True, error_model="numpy")
def _survival_row(Lv, life_max, rho, life, ages_ext, dt, shifted, out):
    """One row of bchina._run's survival(L) (china.simulate's survival): out[0] = 0, out[1 + k] the share of age bin k that stays
    over the step, 0 from the life's last bin on."""
    Lv = _mn(Lv, life_max)
    s = Lv / 4 * _SQ3 / _PI
    Lmax = ages_ext.shape[0] - 1
    out[0] = 0.0
    K = min(Lmax, life - 1)  # the bins from the life's last on are 0 (their values are not computed: they are not used)
    if shifted and K > 0:
        g0 = -np.logaddexp(0.0, (ages_ext[0] - Lv) / s)
    for k in range(K):
        if shifted:
            g1 = -np.logaddexp(0.0, (ages_ext[k + 1] - Lv) / s)
            out[1 + k] = rho * np.exp(g1 - g0)
            g0 = g1
        else:
            out[1 + k] = rho * np.exp(-np.logaddexp(0.0, (ages_ext[k] + dt - Lv) / s) - -np.logaddexp(0.0, (ages_ext[k] - Lv) / s))
    for k in range(1 + max(K, 0), out.shape[0]):
        out[k] = 0.0


@njit(cache=True, error_model="numpy", inline="always")
def _pb_shift_sum(a, f, mul, first, n):
    """One row of _Padded.shift(a * f (or a), first), in place, and its _Padded.sum (0.0 + numpy's pairwise sum of the n values)."""
    W = a.shape[0]
    for c in range(W - 1, 1, -1):
        a[c] = a[c - 1] * f[c - 1] if mul else a[c - 1]
    a[1] = first
    a[0] = 0.0
    a[min(n + 1, W - 1)] = 0.0
    if n == 0:
        a[1] = 0.0
    return a[0] + _pairwise(a, 1, n)


@njit(cache=True, error_model="numpy")
def _stretch_step(st, by, rs, use_rs, f, f0, n):
    """china.simulate's scarce_life_held cohort step (D-RS-FIX2-03a), one row in place, before the stock's own shift:
    shift(st * f + (by - st [- rs]) * (f - f0), 0.0) in the padded layout."""
    W = st.shape[0]
    for c in range(W - 1, 1, -1):
        a = st[c - 1]
        o = by[c - 1] - a
        if use_rs:
            o = o - rs[c - 1]
        st[c] = a * f[c - 1] + o * (f[c - 1] - f0[c - 1])
    st[1] = 0.0
    st[0] = 0.0
    st[min(n + 1, W - 1)] = 0.0


# --- the chip efficiency by cohort (eta_mode cohort): china._best_first ------------------------------------------------------------

if ON:
    from llvmlite import ir
    from numba.core import cgutils, types
    from numba.extending import intrinsic

    @intrinsic
    def _fma(typingctx, a, b, c):
        """a * b + c rounded once (llvm.fma): what numpy's compiled np.interp does on this platform (the C compiler contracts it)."""
        sig = types.float64(types.float64, types.float64, types.float64)

        def codegen(context, builder, signature, args):
            d = ir.DoubleType()
            fn = cgutils.get_or_insert_function(builder.module, ir.FunctionType(d, [d, d, d]), "llvm.fma.f64")
            return builder.call(fn, args)

        return sig, codegen
else:

    def _fma(a, b, c):
        raise NotImplementedError


@njit(cache=True, error_model="numpy")
def _search(key, arr, n, guess):
    """numpy's binary_search_with_guess (numpy/_core/src/multiarray/compiled_base.c)."""
    imin = 0
    imax = n
    if key > arr[n - 1]:
        return n
    elif key < arr[0]:
        return -1
    if n <= 4:
        i = 1
        while i < n and key >= arr[i]:
            i += 1
        return i - 1
    if guess > n - 3:
        guess = n - 3
    if guess < 1:
        guess = 1
    if key < arr[guess]:
        if key < arr[guess - 1]:
            imax = guess - 1
            if guess > 8 and key >= arr[guess - 8]:
                imin = guess - 8
        else:
            return guess - 1
    else:
        if key < arr[guess + 1]:
            return guess
        elif key < arr[guess + 2]:
            return guess + 1
        else:
            imin = guess + 2
            if guess < n - 8 - 1 and key < arr[guess + 8]:
                imax = guess + 8
    while imin < imax:
        imid = imin + ((imax - imin) >> 1)
        if key >= arr[imid]:
            imin = imid + 1
        else:
            imax = imid
    return imin - 1


@njit(cache=True, error_model="numpy")
def interp1(x, xp, fp):
    """float(np.interp(x, xp, fp)) for one x (numpy's arr_interp: left fp[0], right fp[-1])."""
    n = xp.shape[0]
    if n == 1:
        return fp[0]
    if x != x:
        return x
    j = _search(x, xp, n, 0)
    if j == -1:
        return fp[0]
    if j == n:
        return fp[n - 1]
    if j == n - 1:
        return fp[j]
    if xp[j] == x:
        return fp[j]
    slope = (fp[j + 1] - fp[j]) / (xp[j + 1] - xp[j])
    r = _fma(slope, x - xp[j], fp[j])
    if r != r:
        r = _fma(slope, x - xp[j + 1], fp[j + 1])
        if r != r and fp[j] == fp[j + 1]:
            r = fp[j]
    return r


@njit(cache=True, error_model="numpy")
def _split_own_w(surv_hist, W, i, life, worse, ow, F):
    """bchina._run's own_w under retire_mode split for draw i (china._cohort_share times the chips made less efficient at each step):
    ow[t, c] the chips made at step c still there at step t (c + 1 + d = t), times worse[i, c]. surv_hist (T, N, >= min(W, T)): each
    step's survival by age bin; W the bins' full width."""
    T = ow.shape[0]
    for t in range(T):
        for c in range(T):
            ow[t, c] = 0.0 * worse[i, c]
    for c in range(T - 1):
        F[c] = 1.0
    for d in range(T - 1):
        for c in range(T - 1 - d):
            ow[c + 1 + d, c] = F[c] * worse[i, c]
        if d < T - 2:
            for c in range(T - 2 - d):
                nxt = surv_hist[c + 1 + d, i, d + 1] if d < W - 1 else 0.0
                v = F[c] * nxt
                F[c] = v if d < life[i] else 0.0


@njit(cache=True, error_model="numpy")
def eta_need(own_w, NZ, pZ, e0, effm, order, eff_o, PZ, full_c, need, tail):
    """bchina._run's power budget under eta_mode cohort (china._best_first), every draw and step: full_c, need and tail (N, T). The
    efficiency classes are 2T + 1: eta0 (the kept chips, zero here), the T cohorts, T more at zero (x = 1, old_power par)."""
    K = effm.shape[1]
    r, q, xp, fp = np.empty(K), np.empty(K), np.empty(K + 1), np.empty(K + 1)
    for i in range(NZ.shape[0]):
        _eta_draw(i, own_w[i], NZ, pZ, e0, effm, order, eff_o, PZ, full_c, need, tail, r, q, xp, fp)


@njit(cache=True, error_model="numpy")
def eta_need_split(surv_hist, W, life, worse, NZ, pZ, e0, effm, order, eff_o, PZ, full_c, need, tail):
    """eta_need with own_w made draw by draw (retire_mode split), never as a whole (N, T, T) array."""
    T = NZ.shape[1]
    K = effm.shape[1]
    r, q, xp, fp = np.empty(K), np.empty(K), np.empty(K + 1), np.empty(K + 1)
    ow, F = np.empty((T, T)), np.empty(T)
    for i in range(NZ.shape[0]):
        _split_own_w(surv_hist, W, i, life, worse, ow, F)
        _eta_draw(i, ow, NZ, pZ, e0, effm, order, eff_o, PZ, full_c, need, tail, r, q, xp, fp)


@njit(cache=True, error_model="numpy")
def _eta_draw(i, ow, NZ, pZ, e0, effm, order, eff_o, PZ, full_c, need, tail, r, q, xp, fp):
    """eta_need for draw i, own_w[i] = ow (T, T)."""
    T = NZ.shape[1]
    K = effm.shape[1]
    pz = pZ[i]
    for t in range(T):
        S = 0.0 + _pairwise(ow[t], 0, T)
        full_c[i, t] = _mx(0.0, NZ[i, t] - 0.0 - S - 0.0) * pz
    for t in range(T):
        r[0] = 0.0 * pz
        for c in range(T):
            r[1 + c] = ow[t, c] * pz
        for c in range(1 + T, K):
            r[c] = 0.0 * pz
        for k in range(K):
            q[k] = r[k] / effm[i, k]
        nd_ = full_c[i, t] / e0[i] + (0.0 + _pairwise(q, 0, K))
        need[i, t] = nd_
        tail[i, t] = 0.0
        if PZ[i, t] < nd_ and PZ[i, t] * e0[i] > full_c[i, t]:
            xp[0] = 0.0
            fp[0] = 0.0
            for k in range(K):
                cc = r[order[i, k]]
                nd = cc / eff_o[i, k]
                xp[k + 1] = nd if k == 0 else xp[k] + nd
                fp[k + 1] = cc if k == 0 else fp[k] + cc
            tail[i, t] = interp1(PZ[i, t] - full_c[i, t] / e0[i], xp, fp)


# --- small helpers of the step loop ---------------------------------------------------------------------------------------------


@njit(cache=True, error_model="numpy", inline="always")
def _nt(NW, ND, gv, i):
    """nt[gv, i]: the group's Western (gv even) or domestic tools."""
    return NW[gv // 2, i] if gv % 2 == 0 else ND[gv // 2, i]


@njit(cache=True, error_model="numpy", inline="always")
def _clip01(x):
    """np.clip(x, 0.0, 1.0)."""
    if x != x:
        return x
    m = x if x > 0.0 else 0.0
    return m if m < 1.0 else 1.0


@njit(cache=True, error_model="numpy", inline="always")
def _reached(lag, ramp, k, dt):
    """china._reached for one group and draw."""
    return _clip01((k + dt - lag) / _mx(ramp, dt)) if k >= 0 else 0.0


@njit(cache=True, error_model="numpy", inline="always")
def _take(pool, effect, price, ceiling, sel, need, st):
    """allocate's take for one group and draw: st = [got, cost, budget], updated where sel; returns x where sel, else 0."""
    got, cost, budget = st[0], st[1], st[2]
    lim = budget / price if price > 0 else np.inf
    x = _mx(0.0, _mn(_mn(_mn(pool, (need - got) / _mx(effect, 1e-9)), ceiling * need / _mx(effect, 1e-9)), lim))
    if sel:
        st[0] = got + x * effect
        st[1] = cost + x * price
        st[2] = budget - x * price
        return x
    return 0.0


@njit(cache=True, error_model="numpy")
def _ces(xs, n, sigma):
    """bchina._run's ces over xs[:n] for one draw."""
    low = xs[0]
    for k in range(1, n):
        low = _mn(low, xs[k])
    rho = (sigma - 1.0) / sigma
    tot = (xs[0] / low) ** rho
    for k in range(1, n):
        tot = tot + (xs[k] / low) ** rho
    val = low * (tot / n) ** (1.0 / rho)
    return 0.0 if low <= 0 else val


@njit(cache=True, error_model="numpy")
def cohort_f0(inst, qu, qstart, starts, seg, expo, f0):
    """The cohort parts' failures before the first step: np.add.reduceat(inst * q, starts) * expo (a segment's first product plus
    the pairwise sum of the rest)."""
    Pc, N = expo.shape
    tmp = np.empty(seg.max() if seg.shape[0] else 0)
    for c in range(Pc):
        for i in range(N):
            s = c * N + i
            st, qs, sg = starts[s], qstart[s], seg[s]
            for j in range(sg):
                tmp[j] = inst[st + j] * qu[qs + j]
            f0[c, i] = (tmp[0] + _pairwise(tmp, 1, sg - 1)) * expo[c, i]


# --- the whole step loop, block by block of draws ---------------------------------------------------------------------------------
# bchina._run's step loop as one kernel (run_loop). The draws are independent, so each block of B draws runs every step before the
# next block starts: a block's state (the cohort parts' bins, pools, stocks) stays in cache across the steps, and the Python loop's
# per-step calls and (N,)-sized temporaries are gone. Within a step each phase (cohort parts, slots, reallocation, chain, wear, then
# the chip stock and non-fab compute draw by draw) runs over the block's draws in turn, in one call per phase and step: one call per
# draw and step costs more than the work (the helpers take some forty arrays), and independent draws side by side overlap better in
# the processor. Each draw does the same operations in the same order as the numpy step loop does for it.

# rows of OUT (K, N, T): the series the loop writes
O_NZ, O_SLIP, O_WL, O_H, O_ETA, O_LRAW, O_LNEED, O_CRATE, O_INFLOW, O_MADE, O_RENTED, O_MDRAWN, O_MFITTED = range(13)
O_NF = 13  # 13..17: the non-fab streams (china.nonfab_keys order: NONFAB, then the compliant cards under model.compliant stream)
O_KSHARE, O_ENTERED, O_SCAT = 18, 19, 20
O_MCOUNT = 21  # D-PILZ-BANDWIDTH-01: the non-HBM chips' counted compute (china.simulate's mem_counted)
O_KEYS = ("N_Z", "slip", "W_L", "H", "eta", "litho_raw", "litho_need", "chip_rate", "inflow", "made", "rented", "mem_drawn", "mem_fitted")
O_LEN = 22
# rows of R (6, G, N, T): the reallocation's series
R_KEYS = ("raw_ai", "raw_rest", "raw_rest_even", "moved", "short", "near_used")
# rows of OP (6, T, Pn, N): the parts' series (full=True)
OP_KEYS = ("Q", "S", "a", "m", "installed", "slots")


@njit(cache=True, error_model="numpy")
def _cohort_block(
    t,
    i0,
    i1,
    policy,
    inst,
    qu,
    qstart,
    starts,
    seg,
    expo,
    NW,
    ND,
    pgv_c,
    nshare_c,
    share_c,
    n_c,
    pi_c,
    dps_c,
    pps_c,
    whole_c,
    om_c,
    f0c,
    fh_c,
    rPc,
    domPc,
    aPc,
    mPc,
    b_np,
    b_p,
    Dc,
    Sc,
    a_c,
    m_c,
    can_c,
    isum,
    tmp,
    kept,
    first,
):
    """The cohort parts of draws i0..i1-1 at step t (bchina._run's cohort block, china._step_cohort): failures, the pools, the new
    first bin, the bins' sum and what each part can keep running. A part's draws go through three passes (the bins; the pools, a
    chain of dependent scalar operations per draw, independent across draws; the new first bin and the bins' sum): the same
    operations as one pass per draw, in an order the processor overlaps better. `first` is scratch of at least i1 - i0."""
    Pc, N = b_np.shape
    for c in range(Pc):
        g2 = pgv_c[c]
        gr = g2 // 2
        west = g2 % 2 == 0
        for i in range(i0, i1):  # the bins: failures f, and bin j + 1 <- bin j less its failures (the last bin keeps what ages past it)
            s = c * N + i
            st = starts[s]
            sg = seg[s]
            b = inst[st : st + sg]
            q = qu[qstart[s] : qstart[s] + sg]
            e = expo[c, i]
            for j in range(sg):
                x = b[j]
                fj = x * q[j] * e
                tmp[j] = fj
                kept[j] = x - fj
            fh_c[t, c, i] = tmp[0] + _pairwise(tmp, 1, sg - 1)
            after_last = kept[sg - 2] + kept[sg - 1]
            for j in range(1, sg - 2):
                b[j + 1] = kept[j]
            b[0] = 0.0
            b[sg - 1] = after_last
        for i in range(i0, i1):  # the pools
            f = fh_c[t, c, i]
            ntc = NW[gr, i] if west else ND[gr, i]
            slots = nshare_c[c, i] * ntc
            lt = t - om_c[c, i]
            rep = rPc[c, i, t] * (fh_c[lt, c, i] if lt >= 0 else f0c[c, i])
            bnp = b_np[c, i] + (1 - pi_c[c, i]) * f
            bp = b_p[c, i] + pi_c[c, i] * f
            d = Dc[c, i]
            use_d = _mn(d, bnp)
            d = d - use_d
            bnp = bnp - use_d
            want_d = _mx(0.0, dps_c[c, i] * slots - d)
            sc = Sc[c, i]
            if policy:
                a = domPc[c, i, t] * _mx(0.0, f - rep)
                local = rep + a
                mm = _mx(0.0, bnp - local) + _mx(0.0, want_d + bp + pps_c[c, i] * slots - sc - _mx(0.0, local - bnp))
            else:
                a = aPc[c, i, t]
                mm = mPc[c, i, t]
            arrivals = rep + a + mm
            use_np = _mn(arrivals, bnp)
            from_pool = _mn(sc, bp)
            from_arr = _mn(arrivals - use_np, bp - from_pool)
            use_p = from_pool + from_arr
            left = arrivals - use_np - from_arr
            top_d = _mn(left, want_d)
            Dc[c, i] = d + top_d
            Sc[c, i] = sc + (left - top_d - from_pool)
            b_np[c, i] = bnp - use_np
            b_p[c, i] = bp - use_p
            a_c[c, i] = a
            m_c[c, i] = mm
            first[i - i0] = use_d + use_np + use_p
        for i in range(i0, i1):  # the new parts go in the first bin (unless it is also the last: then the last's value stays)
            s = c * N + i
            st = starts[s]
            sg = seg[s]
            b = inst[st : st + sg]
            if sg > 2:
                b[1] = first[i - i0]
            x = b[0] + _pairwise(b, 1, sg - 1)
            isum[c, i] = x
            y = x / n_c[c, i]
            if whole_c[c]:
                y = np.floor(y + 1e-9)
            ntc = NW[gr, i] if west else ND[gr, i]
            can_c[c, i] = _mn(share_c[c, i] * ntc, y)


@njit(cache=True, error_model="numpy")
def _slots_block(
    t,
    i0,
    i1,
    policy,
    NW,
    ND,
    coef,
    sl_gv,
    can_c,
    psl_c,
    gv_coh,
    coh_sl_by,
    seg_coh,
    gv_all,
    seg_all,
    pgv_f,
    pg_f,
    psl_f,
    share_f,
    n_f,
    rate_f,
    pps_f,
    whole_f,
    om_f,
    f0f,
    fh_f,
    rPf,
    domPf,
    aPf,
    mPf,
    util,
    Sf,
    a_f,
    m_f,
    can_f,
    up,
    U,
):
    """The slots of draws i0..i1-1 at step t (bchina._run's slots block): up, the flow parts' arrivals, pool and can, and U."""
    SL = up.shape[0]
    Pc = can_c.shape[0]
    Fn = Sf.shape[0]
    G2 = U.shape[0]
    for i in range(i0, i1):
        for s in range(SL):
            up[s, i] = coef[s, i] * _nt(NW, ND, sl_gv[s], i)
        for c in range(Pc):
            up[psl_c[c], i] = up[psl_c[c], i] + can_c[c, i]
        for gv in range(G2):
            U[gv, i] = _nt(NW, ND, gv, i)
        for k in range(gv_coh.shape[0]):  # u_pre
            e = seg_coh[k + 1] if k + 1 < seg_coh.shape[0] else coh_sl_by.shape[0]
            m = up[coh_sl_by[seg_coh[k]], i]
            for x in range(seg_coh[k] + 1, e):
                m = _mn(m, up[coh_sl_by[x], i])
            U[gv_coh[k], i] = _mn(_nt(NW, ND, gv_coh[k], i), m)
        for f in range(Fn):
            ntf = _nt(NW, ND, pgv_f[f], i)
            wanted = share_f[f, i] * U[pgv_f[f], i]
            lt = t - om_f[f, i]
            rep = rPf[f, i, t] * (fh_f[lt, f, i] if lt >= 0 else f0f[f, i])
            if policy:
                full_use = n_f[f, i] * wanted * rate_f[f, i]
                a = domPf[f, i, t] * _mx(0.0, full_use * util[pg_f[f], i] - rep)
                mm = _mx(0.0, full_use + pps_f[f, i] * n_f[f, i] * share_f[f, i] * ntf - Sf[f, i] - rep - a)
            else:
                a = aPf[f, i, t]
                mm = mPf[f, i, t]
            sf = Sf[f, i] + (rep + a + mm)
            Sf[f, i] = sf
            y = sf / (n_f[f, i] * rate_f[f, i])
            if whole_f[f]:
                y = np.floor(y + 1e-9)
            a_f[f, i] = a
            m_f[f, i] = mm
            can_f[f, i] = _mn(wanted, y)
        for f in range(Fn):
            up[psl_f[f], i] = up[psl_f[f], i] + can_f[f, i]
        for k in range(gv_all.shape[0]):  # U
            e = seg_all[k + 1] if k + 1 < seg_all.shape[0] else SL
            m = up[seg_all[k], i]
            for x in range(seg_all[k] + 1, e):
                m = _mn(m, up[x, i])
            U[gv_all[k], i] = _mn(U[gv_all[k], i], m)


@njit(cache=True, error_model="numpy")
def _alloc_block(
    t,
    i0,
    i1,
    policy,
    dt,
    fi,
    U,
    NW,
    up,
    s_,
    sai,
    near,
    fab_,
    far_,
    tw,
    td,
    b,
    gain,
    sa,
    sr,
    baseA,
    baseR_,
    idle_on,
    idle,
    idle_mode,
    idle_own,
    idle_far,
    any_lam,
    lam_v,
    lam_on,
    mix_yield,
    reach_mix,
    reach_tools,
    lag_mix,
    ramp_mix,
    lag_tools,
    ramp_tools,
    ceil_mix,
    far,
    wsl,
    wsl_g,
    seg_w,
    gw_of,
    has_up,
    reach_w,
    lag_w,
    ramp_w,
    factor_w,
    ceil_pc,
    ppy,
    derate,
    ceil_tools,
    room_on,
    floor_on,
    floor_n,
    R,
    UAD,
    st,
    un_on,
    unR,
    derate_row,
):
    """china.simulate's allocate (bchina._run's allocate) for draws i0..i1-1 at step t, every group: R[:, t] and UAD, the AI subfleet's
    domestic tools after reallocation. U holds (W, D) by group interleaved; gw_of[g] is g's index into seg_w or -1. The series
    s_ .. sr, baseA, baseR_ are (G, N, T). sai is the AI side's share (near_need logic, FIX-086: s x (1 - h) on the logic chain under
    near_split split; else s_); 1 - s_ stays the rest's."""
    G = tw.shape[0]
    nW = wsl.shape[0]
    for i in range(i0, i1):
        for g in range(G):
            uw, ud = U[2 * g, i], U[2 * g + 1, i]
            tw_, td_, b_, gn, sa_, sr_ = tw[g, i], td[g, i], b[g, i, t], gain[g, i, t], sa[g, i, t], sr[g, i, t]
            even = (uw * tw_ * b_ * sa_ + ud * td_) * gn
            rest_even = (uw * tw_ * b_ * sr_ + ud * td_) * gn
            R[0, g, i, t] = even
            R[1, g, i, t] = rest_even
            R[2, g, i, t] = rest_even
            UAD[g, i] = ud
            if policy:
                continue
            k = (t - fi[i]) * dt
            y = tw_ * sa_ * gn
            gap = baseA[g, i, t] - even
            if not (k >= 0 and y > 0 and not (gap <= 1e-9 * _mx(even, 1.0))):
                continue
            sg_ = s_[g, i, t]
            sga = sai[g, i, t]
            need = gap * sga / y
            work = uw * b_ + ud * td_ / tw_
            budget = np.inf
            if floor_on[i]:
                budget = _mx(0.0, rest_even - floor_n[i] * baseR_[g, i, t]) * (1 - sg_) / _mx(tw_ * sr_ * gn, 1e-9)
            st[0] = 0.0
            st[1] = 0.0
            st[2] = budget
            from_near = 0.0
            if idle_on:  # idle_pool (FIX-060): 0 gross (every idle tool at the AI fabs), 1 net (each part net of its slack), 2 net_ai
                if idle_mode == 0:
                    _take(idle[g, i] * fab_[g, i, t] * (sga / sg_) * work, 1.0, 0.0, 1.0, True, need, st)
                elif idle_mode == 1:
                    _take((idle_own[g, i] * sga + idle_far[g, i] * near[g, i, t]) * work, 1.0, 0.0, 1.0, True, need, st)
                else:
                    _take(idle_own[g, i] * sga * work, 1.0, 0.0, 1.0, True, need, st)
            if any_lam:
                lo = lam_on[i]
                rch = _reached(lag_mix[g, i], ramp_mix[g, i], k, dt)
                if idle_mode == 2:  # net_ai: the near lines' net idle tools, as the mix channel moves those lines, at no cost
                    _take(lam_v[i] * reach_mix[g, i] * rch * idle_far[g, i] * near[g, i, t] * work, mix_yield[g, i], 0.0, 1.0, lo, need, st)
                from_near = _take(lam_v[i] * reach_mix[g, i] * rch * near[g, i, t] * work, mix_yield[g, i], 1.0, ceil_mix[g, i], lo, need, st)
                if far:
                    best = NW[g, i] * sga
                    j = gw_of[g]
                    if nW > 0 and j >= 0:
                        e = seg_w[j + 1] if j + 1 < seg_w.shape[0] else nW
                        m = 0.0
                        for x in range(seg_w[j], e):
                            sw = s_[wsl_g[x], i, t]
                            n_up = up[wsl[x], i]
                            term = (
                                sai[wsl_g[x], i, t] * n_up
                                + lam_v[i] * reach_w[x, i] * _reached(lag_w[x, i], ramp_w[x, i], k, dt) * (1 - sw) * n_up * factor_w[x, i]
                            )
                            m = term if x == seg_w[j] else _mn(m, term)
                        best = _mn(best, m)
                    cond = has_up[g] and uw < NW[g, i] - 1e-9
                    room = _mx(0.0, (1 - sg_) * work - st[1]) / ppy[i] if room_on else np.inf  # FIX-084 (china.simulate)
                    _take(_mn(_mx(0.0, best - sga * uw), room), b_, ppy[i], ceil_pc[g, i], lo and cond, need, st)
                    rt = _reached(lag_tools[g, i], ramp_tools[g, i], k, dt)
                    # china.simulate (D-RS-COV239-01 (2)): a moved tool's effect x min(1, u / s_ai) under realloc_coverage lost
                    dr = derate[g, i]
                    if un_on:  # D-RS-COV239-01b (3): the pool's Western share w alone loses coverage
                        w_ = uw * b_ / work if work > 0 else 1.0
                        dr = w_ * derate[g, i] * unR[g, i, t] + (1 - w_) * derate_row[g, i]
                    if idle_on:
                        _take(
                            lam_v[i] * (idle_far[g, i] if idle_mode > 0 else idle[g, i]) * reach_tools[g, i] * rt * far_[g, i, t] * work,
                            dr,
                            0.0,
                            1.0,
                            lo,
                            need,
                            st,
                        )
                    _take(lam_v[i] * reach_tools[g, i] * rt * _mx(0.0, far_[g, i, t] * work - st[1]), dr, 1.0, ceil_tools[g, i], lo, need, st)
            got, cost = st[0], st[1]
            R[0, g, i, t] = even + got * y / sga
            R[1, g, i, t] = rest_even - cost * tw_ * sr_ * gn / (1 - sg_)
            R[3, g, i, t] = cost / _mx((1 - sg_) * work, 1e-9)
            R[4, g, i, t] = _mx(0.0, 1.0 - got / need)
            R[5, g, i, t] = from_near / _mx(near[g, i, t] * work, 1e-9)
            UAD[g, i] = ud + got * y / (sga * td_ * gn)


@njit(cache=True, error_model="numpy")
def _chain_block(
    t,
    i0,
    i1,
    policy,
    U,
    UAD,
    NW,
    ND,
    tauW,
    tauD,
    fade,
    gain,
    kappa0,
    beta,
    per_chip,
    lgi,
    logic_i,
    hbm_i,
    nonhbm_i,
    yield_i,
    mode,
    hcap,
    sigma,
    yfloor,
    by_need,
    b_need,
    mem_on,
    mstock,
    mflow,
    malt,
    maltv,
    mshare,
    mshr,
    mvt,
    mcap_on,
    mcap,
    mdt,
    y_H,
    eta0,
    gamma,
    cap,
    chips,
    util,
    OUT,
    bind,
    xs,
    hs,
    crb,
    hbm_logic,
    chip_gain,
    s_y,
    gain_split,
    lg_arr,
    tsv_on,
    btsv,
    keep_hbm,
    ohch,
):
    """bchina._run's litho throughput, chain_output (the bottleneck: mode 0 min, 1 ces, 2 yield; the memory tiers when mem_on) and
    the series read from it, for draws i0..i1-1 at step t (fade and gain are (G, N, T)); each draw's chip rate into crb[i - i0],
    mstock[i] updated. hcap False (model.hbm_cap off, D-RS-HBM-01): the HBM groups leave the bottleneck (nb = 0 there only)."""
    G = tauW.shape[0]
    nh = hbm_i.shape[0]
    nb = nh if hcap else 0
    for i in range(i0, i1):
        lr = (U[2 * lgi, i] * tauW[lgi, i] * fade[lgi, i, t] + UAD[lgi, i] * tauD[lgi, i]) * gain[lgi, i, t]
        OUT[O_LRAW, i, t] = lr
        if by_need:
            need = lr if policy else b_need[i, t]
            down = _mx(0.0, 1.0 - (U[2 * lgi, i] * tauW[lgi, i] * fade[lgi, i, t] + UAD[lgi, i] * tauD[lgi, i]) * gain[lgi, i, t] / need)
        else:
            down = _mx(0.0, 1.0 - (U[2 * lgi, i] + UAD[lgi, i]) / (NW[lgi, i] + ND[lgi, i]))
        for g in range(G):
            raw = (U[2 * g, i] * tauW[g, i] * fade[g, i, t] + UAD[g, i] * tauD[g, i]) * gain[g, i, t]
            c = raw / (kappa0[g, i] * (1 + beta[g, i] * down))
            cap[g, i] = c
            chips[g, i] = c / per_chip[g, i]
        lgn = 1.0
        if hbm_logic:  # chip_growth_hbm logic (block CGH): the logic chain's chips in grown units (x gain^s)
            if gain_split:  # chip_gain_form factors: the logic path
                lgn = lg_arr[i, t]
            else:
                lgn = chip_gain[i, t] ** s_y[i]
            for k in range(logic_i.shape[0]):
                chips[logic_i[k], i] = chips[logic_i[k], i] * lgn
        if keep_hbm:  # alt_tier_tsv on (QV): the baseline keeps its chips by HBM group
            for k in range(hbm_i.shape[0]):
                ohch[k, i, t] = chips[hbm_i[k], i]
        extra = 0.0
        hmin = 0.0
        if nh:
            hmin = chips[hbm_i[0], i]
            for k in range(1, nh):
                hmin = _mn(hmin, chips[hbm_i[k], i])
        if mem_on:
            logic = chips[logic_i[0], i]
            for k in range(1, logic_i.shape[0]):
                logic = _mn(logic, chips[logic_i[k], i])
            sh = _mx(0.0, logic - hmin)
            drawn = _mn(sh, mstock[i] / mdt + mflow[i, t])
            alt = malt[i, t]
            if tsv_on:  # alt_tier_tsv on (china._chain_output; QV): the binding HBM group's share of the baseline's chips
                r = 1.0
                for k in range(nh):
                    b = btsv[k, i, t]
                    if b > 0:
                        r = _mn(r, chips[hbm_i[k], i] / b)
                alt = alt * r
            fitted = _mn(sh - drawn, alt * logic)
            if mcap_on:  # nonhbm_count full (china._chain_output; D-PILZ-BANDWIDTH-01): full compute, the demand limit (capc x rate0)
                fitted = _mn(fitted, mcap[i, t] * lgn)
                counted = fitted
            elif mshare:  # mem_value share (block MEMT; china._alt_value): mshr[i] = (pre, dec, bv, tv), mvt = (inference, better)
                tot = _mn(hmin, logic) + drawn + fitted
                f = fitted / tot if tot > 0 else 0.0
                q = mshr[i, 0] / f if f > mshr[i, 0] else 1.0
                vin = q + (1 - q) * mshr[i, 1]
                vin = vin + mvt[1, i, t] * _mx(0.0, mshr[i, 2] - vin)
                counted = (mvt[0, i, t] * vin + (1 - mvt[0, i, t]) * mshr[i, 3]) * fitted
            else:
                counted = maltv[i, t] * fitted
            extra = drawn + counted
            OUT[O_MDRAWN, i, t] = drawn
            OUT[O_MFITTED, i, t] = fitted
            OUT[O_MCOUNT, i, t] = counted
            if hbm_logic:  # china.simulate (FX13, AR13 F5): the fitted memory in chip_rate's units
                OUT[O_MFITTED, i, t] = fitted / lgn
                OUT[O_MCOUNT, i, t] = counted / lgn
            mstock[i] = _mx(0.0, mstock[i] + (mflow[i, t] - drawn) * mdt)
        if mode == 1:
            for k in range(logic_i.shape[0]):
                xs[k] = chips[logic_i[k], i]
            xs[0] = _ces(xs, logic_i.shape[0], sigma[i])
            n = 1
            if nb:
                for k in range(nb):
                    hs[k] = chips[hbm_i[k], i]
                xs[1] = _ces(hs, nb, sigma[i]) + extra
                n = 2
            out = _ces(xs, n, sigma[i])
        elif mode == 2:
            litho = chips[lgi, i]
            covered = 1.0
            for k in range(yield_i.shape[0]):
                covered = _mn(covered, chips[yield_i[k], i] / litho)
            if nb:
                covered = _mn(covered, (hmin + extra) / litho)
            fl = yfloor[i]
            v = litho * (fl + (1 - fl) * covered)
            out = 0.0 if litho <= 0 else v
        else:
            out = chips[nonhbm_i[0], i] if nonhbm_i.shape[0] else hmin + extra
            for k in range(1, nonhbm_i.shape[0]):
                out = _mn(out, chips[nonhbm_i[k], i])
            if nb and nonhbm_i.shape[0]:
                out = _mn(out, hmin + extra)
        for g in range(G):
            c = chips[g, i]
            util[g, i] = _mn(1.0, out / c) if c > 0 else 1.0
        wl = cap[logic_i[0], i]
        for k in range(1, logic_i.shape[0]):
            wl = _mn(wl, cap[logic_i[k], i])
        OUT[O_WL, i, t] = wl
        if nh:
            hm = cap[hbm_i[0], i]
            for k in range(1, nh):
                hm = _mn(hm, cap[hbm_i[k], i])
            OUT[O_H, i, t] = hm * y_H[i]
        else:
            OUT[O_H, i, t] = np.nan * y_H[i]
        OUT[O_ETA, i, t] = eta0[i] * (1 - gamma[i] * down)
        OUT[O_LNEED, i, t] = lr * util[lgi, i]
        b = 0
        m = chips[0, i]
        if m == m:
            for g in range(1, G):
                c = chips[g, i]
                if c != c:
                    b = g
                    break
                if c < m:
                    m = c
                    b = g
        bind[i, t] = b
        crb[i - i0] = out


@njit(cache=True, error_model="numpy")
def _wear_block(t, i0, i1, up, U, util, can_c, psl_c, pgv_c, pg_c, can_f, psl_f, pgv_f, pg_f, n_f, rate_f, Sf, fh_f, expo):
    """bchina._run's wear block for draws i0..i1-1 at step t: the cohort parts' exposure for the next step, the flow parts' wear."""
    for i in range(i0, i1):
        for c in range(can_c.shape[0]):
            u = up[psl_c[c], i]
            expo[c, i] = util[pg_c[c], i] * (_mn(1.0, U[pgv_c[c], i] / u) if u > 0 else 0.0)
        for f in range(can_f.shape[0]):
            u = up[psl_f[f], i]
            running = can_f[f, i] * U[pgv_f[f], i] / u if u > 0 else 0.0
            ff = _mn(Sf[f, i], n_f[f, i] * running * rate_f[f, i] * util[pg_f[f], i])
            Sf[f, i] = Sf[f, i] - ff
            fh_f[t, f, i] = ff


@njit(cache=True, error_model="numpy")
def _wear_util_block(t, i0, i1, util, bU, R, baseR_, spS_s, chain_g, uw):
    """bchina._wear_util for draws i0..i1-1 at step t (model.fleet_wear by_group, D-RS-B4W-01), operation for operation: the AI side
    (s + moved x (1 - s)) at the AI chain's util, the rest at the baseline's util times its own bottleneck (out["rest"]'s rule)."""
    G = util.shape[0]
    r = np.empty(G)
    lo = np.empty(3)
    for i in range(i0, i1):
        for g in range(G):
            b = baseR_[g, i, t]
            r[g] = R[1, g, i, t] / _mx(b, 1e-9) if b > 1e-9 else 1.0
        for c in range(3):
            lo[c] = np.nan
        for g in range(G):
            c = chain_g[g]
            lo[c] = r[g] if lo[c] != lo[c] else _mn(lo[c], r[g])
        for g in range(G):
            ratio = lo[chain_g[g]] / r[g] if r[g] > 1e-9 else 1.0
            u_rest = _mn(1.0, bU[t, g, i] * ratio)
            s_ = spS_s[g, i, t]
            a = _mn(1.0, _mx(0.0, s_ + R[3, g, i, t] * (1.0 - s_)))
            uw[g, i] = a * util[g, i] + (1.0 - a) * u_rest


@njit(cache=True, error_model="numpy")
def _wear_anch_block(t, i0, i1, util, bU, R, baseR_, spS_s, chain_g, uw):
    """bchina._wear_anchored for draws i0..i1-1 at step t (model.fleet_wear anchored, D-RS-B4A-01), operation for operation: the AI
    side at the AI chain's util; the rest anchored on its baseline balance, each group at F x bu / r (F the chain's min of r / bu over
    its min of 1 / bu), at most 1."""
    G = util.shape[0]
    r = np.empty(G)
    q = np.empty(G)
    q0 = np.empty(G)
    lo = np.empty(3)
    lo0 = np.empty(3)
    for i in range(i0, i1):
        for g in range(G):
            b = baseR_[g, i, t]
            r[g] = R[1, g, i, t] / _mx(b, 1e-9) if b > 1e-9 else 1.0
            bf = _mx(bU[t, g, i], 1e-9)
            q[g] = r[g] / bf
            q0[g] = 1.0 / bf
        for c in range(3):
            lo[c] = np.nan
            lo0[c] = np.nan
        for g in range(G):
            c = chain_g[g]
            lo[c] = q[g] if lo[c] != lo[c] else _mn(lo[c], q[g])
            lo0[c] = q0[g] if lo0[c] != lo0[c] else _mn(lo0[c], q0[g])
        for g in range(G):
            c = chain_g[g]
            bu = bU[t, g, i]
            u_rest = _mn(1.0, lo[c] / lo0[c] * bu / r[g] if r[g] > 1e-9 else bu)
            s_ = spS_s[g, i, t]
            a = _mn(1.0, _mx(0.0, s_ + R[3, g, i, t] * (1.0 - s_)))
            uw[g, i] = u_rest + a * (util[g, i] - u_rest)  # one operation order: exactly u_rest where util equals it


@njit(cache=True, error_model="numpy", inline="always")
def _wear_cons_block(t, i0, i1, util, bU, R, baseR_, spS_s, chain_g, room, cap, uw):
    """bchina._wear_consistent for draws i0..i1-1 at step t (model.fleet_wear consistent, D-RS-B4A-04), operation for operation: the
    AI side at the AI chain's util; each rest group at R_c x bu / r, R_c = min(1, room x min over the chain of r) (no cap without
    model.rest_headroom), at most 1."""
    G = util.shape[0]
    r = np.empty(G)
    lo = np.empty(3)
    Rc = np.empty(3)
    for i in range(i0, i1):
        for g in range(G):
            b = baseR_[g, i, t]
            r[g] = R[1, g, i, t] / _mx(b, 1e-9) if b > 1e-9 else 1.0
        for c in range(3):
            lo[c] = np.nan
        for g in range(G):
            c = chain_g[g]
            lo[c] = r[g] if lo[c] != lo[c] else _mn(lo[c], r[g])
        for c in range(3):
            Rc[c] = _mn(1.0, room[i] * lo[c]) if cap else lo[c]
        for g in range(G):
            c = chain_g[g]
            bu = bU[t, g, i]
            u_rest = _mn(1.0, Rc[c] * bu / r[g] if r[g] > 1e-9 else bu)
            s_ = spS_s[g, i, t]
            a = _mn(1.0, _mx(0.0, s_ + R[3, g, i, t] * (1.0 - s_)))
            uw[g, i] = u_rest + a * (util[g, i] - u_rest)


@njit(cache=True, error_model="numpy", inline="always")
def _bu_cal_block(t, i0, i1, policy, util, kG, chain_g, ustar, uo):
    """model.bu_calib reported / reported_group (D-RS-BU-01, 01a) for draws i0..i1-1 at step t: uo = min(1, k x util), k = u* / the max
    util over the group's calibration class chain_g (its chain, or itself under reported_group; 1 where that max is <= 1e-9): from
    util itself in the baseline, the baseline's (kG) in a scenario. bchina._bu_k and china._bu_k are the same, operation for operation."""
    G = util.shape[0]
    K = max(G, 3)
    mx = np.empty(K)
    for i in range(i0, i1):
        if policy:
            for c in range(K):
                mx[c] = np.nan
            for g in range(G):
                c = chain_g[g]
                mx[c] = util[g, i] if mx[c] != mx[c] else _mx(mx[c], util[g, i])
            for g in range(G):
                m_ = mx[chain_g[g]]
                k = ustar[i] / m_ if m_ > 1e-9 else 1.0
                uo[g, i] = _mn(1.0, k * util[g, i])
        else:
            for g in range(G):
                uo[g, i] = _mn(1.0, kG[t, g, i] * util[g, i])


@njit(cache=True, error_model="numpy", inline="always")
def _spow(x, y):
    """x ** y as numpy computes an array to the power of a Python float (ndarray.__pow__'s fast paths: square, sqrt, reciprocal,
    ones and positive for the exponents 2, 0.5, -1, 0 and 1; pow otherwise)."""
    if y == 2.0:
        return x * x
    if y == 0.5:
        return np.sqrt(x)
    if y == -1.0:
        return 1.0 / x
    if y == 0.0:
        return 1.0
    if y == 1.0:
        return x
    return x**y


@njit(cache=True, error_model="numpy")
def _psum(a, n):
    """bchina._Padded.sum of one row: the zero cell plus numpy's pairwise sum of the n values."""
    return a[0] + _pairwise(a, 1, n)


@njit(cache=True, error_model="numpy", inline="always")
def _ro_acc(t, s, en, e, age, age_on, n, K, A, i):
    """china.runoff_access for one cohort of draw i (en < 0: no end)."""
    if t < s or (en >= 0 and t >= en):
        return 1.0
    if e >= s:
        return 0.0
    if age_on:
        return 1.0 - n if age < K else 0.0
    k = t - s
    if k < 0:
        k = 0
    if k > A.shape[1] - 1:
        k = A.shape[1] - 1
    return A[i, k]


@njit(cache=True, error_model="numpy", inline="always")
def _ro_w(t, e, age, i, rs, rb, age_on, n, K, A, scen, s, en, ra, nested):
    """china.runoff_weights for one cohort of draw i: (Hb, Hs) (Hs = Hb without the scenario's lever)."""
    Ab = _ro_acc(t, rs, -1, e, age, age_on, n, K, A, i)
    Hb = 1.0 if e >= rs else 1.0 - rb * (1.0 - Ab)
    if not scen:
        return Hb, Hb
    Aa = _ro_acc(t, s, en, e, age, age_on, n, K, A, i)
    if nested:
        x = _mn(ra, rb)
        G = 1.0 - x * (1.0 - _mn(Aa, Ab)) - (ra - x) * (1.0 - Aa) - (rb - x) * (1.0 - Ab)
        sb = 1.0 - rb
        if e >= rs:
            Hs = G / sb if sb > 0 else 0.0
        else:
            Hs = G
    else:
        Hs = Hb * (1.0 - ra * (1.0 - Aa))
    return Hb, Hs


@njit(cache=True, error_model="numpy")
def _ro_read(t, i, policy, rent_pad, rent1, rent2, PBn, pb, pa, rs, rb, age_on, n, K, A, ms_on, s, en, ra, nested, t1, t2):
    """china._runoff_read for draw i: (value, ok). The policy path: its leased compute in reach. A scenario: the ratio num / den (the
    caller multiplies its baseline's leased compute by it); ok False where den is not above 0 (the caller falls back to the lever's
    cut)."""
    scen = (not policy) and ms_on
    if rent_pad:
        for c in range(rent2.shape[1]):
            Hb, Hs = _ro_w(t, t - c, c, i, rs, rb, age_on, n, K, A, scen, s, en, ra, nested)
            t1[c] = rent2[i, c] * Hs
            t2[c] = rent2[i, c] * Hb
        if policy:
            return _psum(t2, PBn[i]), True
        num = _psum(t1, PBn[i])
        den = _psum(t2, PBn[i])
    else:
        if policy:
            if t < rs:
                return rent1[i], True
            Hb, _ = _ro_w(t, -1, 0, i, rs, rb, age_on, n, K, A, False, s, en, ra, nested)
            return (rent1[i] - pb[i]) + pb[i] * Hb, True
        s_a = s if scen else 9223372036854775807
        lo_b = rs <= s_a
        p_lo = pb[i] if lo_b else pa[i]
        p_hi = pa[i] if lo_b else pb[i]
        e_lo = rs if rs < s_a else s_a
        e_hi = s_a if rs < s_a else rs
        num = 0.0
        den = 0.0
        for k in range(3):
            amt = p_lo if k == 0 else (p_hi - p_lo if k == 1 else rent1[i] - p_hi)
            e = -1 if k == 0 else (e_lo if k == 1 else e_hi)
            Hb, Hs = _ro_w(t, e, 0, i, rs, rb, age_on, n, K, A, scen, s, en, ra, nested)
            num = num + amt * Hs
            den = den + amt * Hb
    if den > 0:
        return num / den, True
    return 0.0, False


@njit(cache=True, error_model="numpy")
def run_loop(
    B,
    T,
    policy,
    full,
    dt,
    split_on,
    imports,
    absolute,
    components,
    fu,
    rental,
    rent_pad,
    retire,
    old_on,
    drain_on,
    slip_mode,
    slip_two,
    import_cut,
    nf_rented,
    # the cohort parts
    inst,
    qu,
    qstart,
    starts,
    seg,
    expo,
    pgv_c,
    pg_c,
    psl_c,
    nshare_c,
    share_c,
    n_c,
    pi_c,
    dps_c,
    pps_c,
    whole_c,
    om_c,
    f0c,
    fh_c,
    rPc,
    domPc,
    aPc,
    mPc,
    b_np,
    b_p,
    Dc,
    Sc,
    a_c,
    m_c,
    can_c,
    isum,
    tmp,
    kept,
    C_,
    # the slots and the flow parts
    coef,
    sl_gv,
    gv_coh,
    coh_sl_by,
    seg_coh,
    gv_all,
    seg_all,
    pgv_f,
    pg_f,
    psl_f,
    share_f,
    n_f,
    rate_f,
    pps_f,
    whole_f,
    om_f,
    f0f,
    fh_f,
    rPf,
    domPf,
    aPf,
    mPf,
    Sf,
    a_f,
    m_f,
    can_f,
    F_,
    up,
    U,
    # new tools
    NW,
    ND,
    MT,
    AqT,
    # the reallocation
    fi,
    spS_s,
    spS_sai,
    spS_near,
    spS_fab,
    spS_far,
    brickT,
    svcA,
    svcR,
    baseA,
    baseR_,
    idle_on,
    idle,
    idle_mode,
    idle_own,
    idle_far,
    any_lam,
    lam_v,
    lam_on,
    mix_yield,
    reach_mix,
    reach_tools,
    lag_mix,
    ramp_mix,
    lag_tools,
    ramp_tools,
    ceil_mix,
    far,
    wsl,
    wsl_g,
    seg_w,
    gw_of,
    has_up,
    reach_w,
    lag_w,
    ramp_w,
    factor_w,
    ceil_pc,
    ppy,
    derate,
    ceil_tools,
    room_on,
    floor_on,
    floor_n,
    R,
    UAD,
    un_on,
    unR,
    derate_row,
    # the chain
    tauW,
    tauD,
    fadeT,
    gainT,
    kappa0,
    beta,
    per_chip,
    lgi,
    logic_i,
    hbm_i,
    nonhbm_i,
    yield_i,
    mode,
    hcap,
    sigma,
    yfloor,
    by_need,
    b_need,
    mem_on,
    mstock,
    mflow,
    malt,
    maltv,
    mshare,
    mshr,
    mvt,
    mcap_on,
    mcap,
    y_H,
    eta0,
    gamma,
    cap,
    chips,
    util,
    bind,
    # the chip stock and non-fab compute
    nz,
    rent1,
    rent2,
    PBn,
    byage,
    surv0,
    surv_hist,
    econ,
    lam_s,
    life_max,
    rho_phys,
    life,
    ages_ext,
    shifted,
    old,
    POn,
    keep_share,
    rule_on,
    rule_step,
    rule_reach,
    b_rented,
    rent_cut,
    bNZ,
    bCR,
    import_share,
    growth_imp,
    rent_share,
    chips_cut,
    streams,
    reach_nf,
    dr_on,
    nf_lic,
    nf_smug,
    dr_lag,
    dr_sw,
    dr_u,
    dr_fp,
    dr_kappa,
    dr_es,
    dr_alt,
    dr_cap,
    dr_cum,
    dr_rcap,
    dr_latch,
    dr_lifted,
    bMADE,
    dr_repl,
    dr_held,
    resp1,
    resp2,
    st_on,
    st2,
    wn,
    w_made,
    chip_gain,
    pkg_m,
    hbm_logic,
    s_y,
    gain_split,
    lg_arr,
    dg_arr,
    slip,
    slip_rate,
    slip_brk,
    slip_fac,
    slip_cut,
    started,
    tool_share,
    drain_n,
    rho_dt,
    # QV: litho_uptime_floor record (ufl_v, ufl_end; uparts the unfloored count) and alt_tier_tsv on (btsv, ohch)
    ufl_on,
    ufl_v,
    ufl_end,
    uparts,
    tsv_on,
    btsv,
    keep_hbm,
    ohch,
    # rented_runoff (china.runoff_table, runoff_weights): the run-off's terms, the drawn rule's reach, the scenario's own lever, the
    # pre-rule parts of the pool under retire_mode constant, two work rows
    ro_on,
    ro_age,
    ro_n,
    ro_K,
    ro_A,
    ro_rb,
    ms_on,
    ms_s,
    ms_e,
    ms_r,
    ms_nested,
    ro_pb,
    ro_pa,
    ro_t1,
    ro_t2,
    # model.fleet_wear by_group / anchored (D-RS-B4W-01, D-RS-B4A-01): wear_bg (a scenario), wear_anch (anchored), keep_ut (its baseline keeps util by step), bU, chain_g, uw
    wear_bg,
    wear_anch,
    keep_ut,
    bU,
    chain_g,
    uw,
    # model.fleet_wear consistent (D-RS-B4A-04): wear_cons, wear_cap (model.rest_headroom), wear_room (1 + h by draw)
    wear_cons,
    wear_cap,
    wear_room,
    # model.bu_calib reported (D-RS-BU-01): bu_cal, ustar (u* = 1 / (1 + h) by draw), kG (a scenario: the baseline's k by step,
    # (T, G, N)), utilw (the calibrated util the wear reads, (G, N))
    bu_cal,
    ustar,
    kG,
    utilw,
    cal_g,
    # outputs
    OUT,
    exog_a,
    exog_m0,
    oU,
    oN,
    o_util,
    o_chips,
    OP,
    nshare_p,
    pgv,
    lim_idx,
    lim_gv,
    lim_seg,
    lim_end,
    o_wear,
):
    """bchina._run's step loop (the kernel path), every draw: blocks of B draws, each running all T steps. The state arrays (the
    bins, pools, stocks, NW, ND, util, expo, mstock, nz, rent1/rent2, byage, old, slip) are updated in place; the series go to OUT,
    R, bind, exog_a/exog_m0 (policy), oU .. OP and lim_idx (full), surv_hist (retire split). retire: 0 constant, 1 split, 2 lifetime;
    slip_mode: 0 none, 1 tools, 2 shortfall. Series by step are laid out by draw: inputs (K, N, T) (or (N, T)), OUT (K, N, T),
    R (6, G, N, T), bind (N, T), exog_a/exog_m0 (P, N, T); the full outputs and the internal histories by step (T, ...)."""
    N = expo.shape[1]
    G = tauW.shape[0]
    Pc = can_c.shape[0]
    Fn = can_f.shape[0]
    Wh = surv_hist.shape[2]
    st = np.empty(3)
    xs = np.empty(G + 1)
    hs = np.empty(G + 1)
    f = np.empty(byage.shape[1])
    firstb = np.empty(B)
    rr_kept = np.empty(N)  # D-RS-FLT-03 fix (1): the floored rest throughput of the litho group, kept over the wear step
    crb = np.empty(B)
    nnf = streams.shape[0]
    for i0 in range(0, N, B):
        i1 = min(i0 + B, N)
        for t in range(T):
            if Pc:
                _cohort_block(
                    t,
                    i0,
                    i1,
                    policy,
                    inst,
                    qu,
                    qstart,
                    starts,
                    seg,
                    expo,
                    NW,
                    ND,
                    pgv_c,
                    nshare_c,
                    share_c,
                    n_c,
                    pi_c,
                    dps_c,
                    pps_c,
                    whole_c,
                    om_c,
                    f0c,
                    fh_c,
                    rPc,
                    domPc,
                    aPc,
                    mPc,
                    b_np,
                    b_p,
                    Dc,
                    Sc,
                    a_c,
                    m_c,
                    can_c,
                    isum,
                    tmp,
                    kept,
                    firstb,
                )
            _slots_block(
                t,
                i0,
                i1,
                policy,
                NW,
                ND,
                coef,
                sl_gv,
                can_c,
                psl_c,
                gv_coh,
                coh_sl_by,
                seg_coh,
                gv_all,
                seg_all,
                pgv_f,
                pg_f,
                psl_f,
                share_f,
                n_f,
                rate_f,
                pps_f,
                whole_f,
                om_f,
                f0f,
                fh_f,
                rPf,
                domPf,
                aPf,
                mPf,
                util,
                Sf,
                a_f,
                m_f,
                can_f,
                up,
                U,
            )
            if ufl_on:  # litho_uptime_floor record (china.simulate; QV): the record's floor on the litho group's Western uptime
                for i in range(i0, i1):
                    uparts[i] = U[2 * lgi, i]
                    if t < ufl_end[i]:
                        U[2 * lgi, i] = _mx(U[2 * lgi, i], ufl_v[i] * NW[lgi, i])
            for i in range(i0, i1 if full else i0):
                for g in range(G):
                    oU[t, 0, g, i] = U[2 * g, i]
                    oU[t, 1, g, i] = U[2 * g + 1, i]
                    oN[t, 0, g, i] = NW[g, i]
                    oN[t, 1, g, i] = ND[g, i]
                for k in range(lim_gv.shape[0]):  # each group's Western slots: the slot that binds (np.argmin), where short
                    gv = lim_gv[k]
                    if _nt(NW, ND, gv, i) - U[gv, i] > 1.0 + 1e-9:
                        a0 = lim_seg[k]
                        best = a0
                        for x in range(a0, lim_end[k]):
                            v = up[x, i]
                            if v != v:
                                best = x
                                break
                            if v < up[best, i]:
                                best = x
                        lim_idx[t, k, i] = best - a0
                    else:
                        lim_idx[t, k, i] = -1
            if split_on:
                _alloc_block(
                    t,
                    i0,
                    i1,
                    policy,
                    dt,
                    fi,
                    U,
                    NW,
                    up,
                    spS_s,
                    spS_sai,
                    spS_near,
                    spS_fab,
                    spS_far,
                    tauW,
                    tauD,
                    brickT,
                    gainT,
                    svcA,
                    svcR,
                    baseA,
                    baseR_,
                    idle_on,
                    idle,
                    idle_mode,
                    idle_own,
                    idle_far,
                    any_lam,
                    lam_v,
                    lam_on,
                    mix_yield,
                    reach_mix,
                    reach_tools,
                    lag_mix,
                    ramp_mix,
                    lag_tools,
                    ramp_tools,
                    ceil_mix,
                    far,
                    wsl,
                    wsl_g,
                    seg_w,
                    gw_of,
                    has_up,
                    reach_w,
                    lag_w,
                    ramp_w,
                    factor_w,
                    ceil_pc,
                    ppy,
                    derate,
                    ceil_tools,
                    room_on,
                    floor_on,
                    floor_n,
                    R,
                    UAD,
                    st,
                    un_on,
                    unR,
                    derate_row,
                )
            else:
                for i in range(i0, i1):
                    for g in range(G):
                        UAD[g, i] = U[2 * g + 1, i]
            _chain_block(
                t,
                i0,
                i1,
                policy,
                U,
                UAD,
                NW,
                ND,
                tauW,
                tauD,
                fadeT,
                gainT,
                kappa0,
                beta,
                per_chip,
                lgi,
                logic_i,
                hbm_i,
                nonhbm_i,
                yield_i,
                mode,
                hcap,
                sigma,
                yfloor,
                by_need,
                b_need,
                mem_on,
                mstock,
                mflow,
                malt,
                maltv,
                mshare,
                mshr,
                mvt,
                mcap_on,
                mcap,
                dt,
                y_H,
                eta0,
                gamma,
                cap,
                chips,
                util,
                OUT,
                bind,
                xs,
                hs,
                crb,
                hbm_logic,
                chip_gain,
                s_y,
                gain_split,
                lg_arr,
                tsv_on,
                btsv,
                keep_hbm,
                ohch,
            )
            if ufl_on:  # the parts' wear reads the unfloored count
                for i in range(i0, i1):
                    if split_on and wear_bg and not policy and t < ufl_end[i]:
                        # D-RS-FLT-03 fix (1) (china.simulate's wear step): the rest's wear reads the litho group's rest throughput
                        # from the unfloored count; R[1] is put back after the wear blocks (out["rest"] keeps the floored count)
                        rr_kept[i] = R[1, lgi, i, t]
                        R[1, lgi, i, t] = rr_kept[i] - (U[2 * lgi, i] - uparts[i]) * tauW[lgi, i] * brickT[lgi, i, t] * svcR[lgi, i, t] * gainT[lgi, i, t]
                    U[2 * lgi, i] = uparts[i]
            if bu_cal:  # model.bu_calib reported (D-RS-BU-01): the wear reads min(1, k x util)
                _bu_cal_block(t, i0, i1, policy, util, kG, cal_g, ustar, utilw)
                uin = utilw
            else:
                uin = util
            if wear_bg:
                if wear_cons:
                    _wear_cons_block(t, i0, i1, uin, bU, R, baseR_, spS_s, chain_g, wear_room, wear_cap, uw)
                elif wear_anch:
                    _wear_anch_block(t, i0, i1, uin, bU, R, baseR_, spS_s, chain_g, uw)
                else:
                    _wear_util_block(t, i0, i1, uin, bU, R, baseR_, spS_s, chain_g, uw)
                _wear_block(t, i0, i1, up, U, uw, can_c, psl_c, pgv_c, pg_c, can_f, psl_f, pgv_f, pg_f, n_f, rate_f, Sf, fh_f, expo)
                if ufl_on and split_on and not policy:  # D-RS-FLT-03 fix (1): the floored rest throughput back for out["rest"]
                    for i in range(i0, i1):
                        if t < ufl_end[i]:
                            R[1, lgi, i, t] = rr_kept[i]
            else:
                _wear_block(t, i0, i1, up, U, uin, can_c, psl_c, pgv_c, pg_c, can_f, psl_f, pgv_f, pg_f, n_f, rate_f, Sf, fh_f, expo)
            if full:  # the wear utilisation (D-RS-B4A-05)
                for i in range(i0, i1):
                    for g in range(G):
                        o_wear[t, g, i] = uw[g, i] if wear_bg else uin[g, i]
            for i in range(i0, i1):
                chip_rate = crb[i - i0]
                out_l = chip_rate  # chip_growth_hbm logic: the output in grown logic units; chip_rate = made / gain
                if hbm_logic:
                    if gain_split:  # chip_gain_form factors: the logic path
                        chip_rate = out_l / lg_arr[i, t]
                    else:
                        chip_rate = out_l / chip_gain[i, t] ** s_y[i]
                # the chip stock: rented compute, the kept old chips, N_Z
                rented = 0.0
                if rental and ro_on:  # china._runoff_read
                    rented, ok = _ro_read(
                        t,
                        i,
                        policy,
                        rent_pad,
                        rent1,
                        rent2,
                        PBn,
                        ro_pb,
                        ro_pa,
                        rule_step[i],
                        ro_rb[i],
                        ro_age[i],
                        ro_n[i],
                        ro_K[i],
                        ro_A,
                        ms_on,
                        ms_s[i],
                        ms_e[i],
                        ms_r[i],
                        ms_nested,
                        ro_t1,
                        ro_t2,
                    )
                    if not policy:
                        rented = b_rented[i, t] * rented if ok else b_rented[i, t] * (1 - rent_cut[i, t])
                    OUT[O_RENTED, i, t] = rented
                    nz[i] = nz[i] + rented
                elif rental:
                    if policy:
                        if rule_on[i] and rule_step[i] == t:
                            fac = 1 - rule_reach[i]
                            if rent_pad:
                                for c in range(rent2.shape[1]):
                                    rent2[i, c] = rent2[i, c] * fac
                            else:
                                rent1[i] = rent1[i] * fac
                        rented = _psum(rent2[i], PBn[i]) if rent_pad else rent1[i]
                    else:
                        rented = b_rented[i, t] * (1 - rent_cut[i, t])
                    OUT[O_RENTED, i, t] = rented
                    nz[i] = nz[i] + rented
                if st_on and nz[i] > bNZ[i, t]:  # china.simulate: scarce_life_held (D-RS-FIX2-03a), the stretch's chips first
                    rem = nz[i] - bNZ[i, t]
                    removed = 0.0
                    for c in range(1, PBn[i] + 1):  # youngest first (column 0 is the padding's zero)
                        if rem <= 0:
                            break
                        take = _mn(st2[i, c], rem)
                        st2[i, c] = st2[i, c] - take
                        byage[i, c] = byage[i, c] - take
                        rem = rem - take
                        removed = removed + take
                    nz[i] = nz[i] - removed
                if dr_held and nz[i] > bNZ[i, t]:  # china.simulate: response_cap held (FX16), the excess leaves the response's chips
                    rem = nz[i] - bNZ[i, t]
                    removed = 0.0
                    if retire == 0:
                        take = _mn(resp1[i], rem)
                        resp1[i] = resp1[i] - take
                        removed = removed + take
                    else:
                        for c in range(1, PBn[i] + 1):  # youngest first (column 0 is the padding's zero)
                            if rem <= 0:
                                break
                            take = _mn(resp2[i, c], rem)
                            resp2[i, c] = resp2[i, c] - take
                            byage[i, c] = byage[i, c] - take
                            rem = rem - take
                            removed = removed + take
                    nz[i] = nz[i] - removed
                osum = 0.0
                if old_on and not policy:
                    osum = _psum(old[i], POn[i])
                    kept_ = _mn(keep_share[i] * _mx(0.0, bNZ[i, t] - nz[i]), osum)
                else:
                    kept_ = 0.0
                OUT[O_NZ, i, t] = nz[i] + kept_
                OUT[O_CRATE, i, t] = chip_rate
                if rental:
                    nz[i] = nz[i] - rented
                if old_on:
                    OUT[O_KSHARE, i, t] = kept_ / (_psum(old[i], POn[i]) if policy else osum) if kept_ > 0 else 0.0
                if full:
                    for g in range(G):
                        o_util[t, g, i] = util[g, i]
                        o_chips[t, g, i] = chips[g, i]
                elif keep_ut or t == 0:
                    for g in range(G):
                        o_util[t, g, i] = util[g, i]
                if policy:
                    for c in range(Pc):
                        exog_a[C_[c], i, t] = a_c[c, i]
                        exog_m0[C_[c], i, t] = m_c[c, i]
                    for k in range(Fn):
                        exog_a[F_[k], i, t] = a_f[k, i]
                        exog_m0[F_[k], i, t] = m_f[k, i]
                if full:
                    for k in range(Fn):
                        j = F_[k]
                        ins = n_f[k, i] * can_f[k, i]
                        OP[4, t, j, i] = ins
                        OP[1, t, j, i] = Sf[k, i] + 0.0
                        OP[0, t, j, i] = ins + Sf[k, i] + 0.0
                        OP[2, t, j, i] = a_f[k, i]
                        OP[3, t, j, i] = m_f[k, i]
                    for c in range(Pc):
                        j = C_[c]
                        OP[4, t, j, i] = isum[c, i]
                        OP[1, t, j, i] = Sc[c, i] + Dc[c, i]
                        OP[0, t, j, i] = isum[c, i] + Sc[c, i] + Dc[c, i]
                        OP[2, t, j, i] = a_c[c, i]
                        OP[3, t, j, i] = m_c[c, i]
                    for j in range(OP.shape[2]):
                        OP[5, t, j, i] = nshare_p[j, i] * _nt(NW, ND, pgv[j], i)
                # non-fab compute
                if imports:
                    inflow = import_share[i] * (chip_rate if policy else bCR[i, t])
                    if absolute:
                        start = OUT[O_CRATE, i, 0] if policy else bCR[i, 0]
                        inflow = import_share[i] * start * _spow(1 + growth_imp[i], t * dt)
                else:
                    inflow = 0.0
                leased = rent_share[i] * inflow
                inflow = inflow - leased
                if import_cut:
                    inflow = inflow * (1 - chips_cut[i, t])
                inflow_in, leased_in = inflow, leased
                added = 0.0  # response_cap held (FX16): the response's chips this step
                if components:
                    start = OUT[O_CRATE, i, 0] if policy else bCR[i, 0]
                    if dr_on:  # china.simulate: demand_response on (block DR), the streams answer the lagged shortfall
                        tl = t - dr_lag[i]
                        s_ = 0.0
                        if tl >= 0:
                            s_ = _mx(0.0, 1.0 - OUT[O_MADE, i, tl] / _mx(bMADE[i, tl], 1e-9))
                        # the response never over-restores the stock (FX11; china.demand_setup): licensed first, then smuggled
                        gap = _mx(0.0, bNZ[i, t] - OUT[O_NZ, i, t])
                        if dr_sw[i]:
                            x_l = streams[nf_lic, i, t]
                            if dr_rcap:  # licensed_cap all (FX11): the ration flow within what the cap leaves
                                x_l = _mn(x_l, _mx(dr_cap[i, t] - dr_cum[i], 0.0) / dt)
                            lic = x_l
                            on = dr_u[i] < dr_fp[i] + dr_kappa[i] * s_
                            if dr_latch:  # licensed_lift latch (FX13, AR13 F4): once lifted, lifted for the rest of the run
                                on = on or dr_lifted[i]
                                dr_lifted[i] = on
                            if on:
                                lic = _mx(x_l, _mn(dr_alt[i, t], _mx(dr_cap[i, t] - dr_cum[i], 0.0) / dt))
                            d_l = wn[nf_lic, i] * start * (1 - reach_nf[nf_lic, i, t]) * dt
                            lim = np.inf
                            if d_l > 0:
                                lim = gap / d_l
                            if lic - x_l > lim:
                                lic = x_l + lim
                            gap = _mx(0.0, gap - d_l * (lic - x_l))
                            added = d_l * (lic - x_l)
                            streams[nf_lic, i, t] = lic
                            dr_cum[i] = dr_cum[i] + lic * dt
                        x_s = streams[nf_smug, i, t]
                        d_s = wn[nf_smug, i] * start * (1 - reach_nf[nf_smug, i, t]) * dt
                        lim = np.inf
                        if d_s > 0:
                            lim = gap / d_s
                        if dr_repl and d_s > 0:  # smuggled_response replace (D-PILZ-MERGE-SMUGGLING-03): at most the lagged lost output
                            room = 0.0
                            if tl >= 0:
                                room = _mx(0.0, w_made[i] * (bMADE[i, tl] - OUT[O_MADE, i, tl]) * dt - added)
                            lim = _mn(lim, room / d_s)
                        if x_s * dr_es[i] * s_ > lim:
                            streams[nf_smug, i, t] = x_s + lim
                        else:
                            streams[nf_smug, i, t] = x_s * (1 + dr_es[i] * s_)
                        added = added + d_s * (streams[nf_smug, i, t] - x_s)
                    for k in range(nnf):
                        OUT[O_NF + k, i, t] = streams[k, i, t] * start * (1 - reach_nf[k, i, t])
                    leased = streams[nf_rented, i, t] * start
                    inflow = 0.0
                    inflow_in = 0.0
                    for k in range(nnf):
                        if k != nf_rented:
                            inflow = inflow + OUT[O_NF + k, i, t]
                    for k in range(nnf):
                        if k != nf_rented:
                            inflow_in = inflow_in + wn[k, i] * OUT[O_NF + k, i, t]
                    leased_in = wn[nf_rented, i] * leased
                OUT[O_INFLOW, i, t] = inflow + leased * (1 - rent_cut[i, t])
                made = chip_rate * chip_gain[i, t]
                if hbm_logic:  # chip_growth_hbm logic (block CGH): the output in grown logic units x gain^(1 - s)
                    if gain_split:  # chip_gain_form factors: the design path
                        made = out_l * dg_arr[i, t]
                    else:
                        made = out_l * chip_gain[i, t] ** (1 - s_y[i])
                if slip_mode != 0:
                    q_ = t * dt - slip[i]
                    gn_ = (1 + slip_rate[i]) ** q_
                    if slip_two:
                        late = _mx(0.0, q_ - slip_brk[i])
                        gn_ = gn_ * slip_fac[i] ** late
                    made = chip_rate * gn_
                    if slip_mode == 1:
                        loss = slip_cut[i, t]
                    else:
                        loss = (1.0 if started[i, t] else 0.0) * _mx(0.0, 1.0 - OUT[O_LRAW, i, t] / _mx(b_need[i, t], 1e-9))
                    slip[i] = slip[i] + tool_share[i] * _mn(1.0, loss) * dt
                    OUT[O_SLIP, i, t] = slip[i]
                made = made * pkg_m[i, t]  # pkg_penalty (china.simulate): x 1 under none
                OUT[O_MADE, i, t] = made
                made_in = w_made[i] * made
                OUT[O_ENTERED, i, t] = made_in
                if fu:
                    extra_s = 0.0
                    if components:
                        for k in range(nnf):
                            if k != nf_rented:
                                extra_s = extra_s + (1 - wn[k, i]) * OUT[O_NF + k, i, t]
                        extra_s = extra_s + (1 - wn[nf_rented, i]) * leased
                    OUT[O_SCAT, i, t] = (1 - w_made[i]) * made + extra_s
                if drain_on:
                    if rent_pad:
                        for c in range(rent2.shape[1]):
                            rent2[i, c] = rent2[i, c] * drain_n[i]
                    else:
                        rent1[i] = rent1[i] * drain_n[i]
                        if ro_on:
                            ro_pb[i] = ro_pb[i] * drain_n[i]
                            ro_pa[i] = ro_pa[i] * drain_n[i]
                first = (made_in + inflow_in) * dt
                add_in = _mn(added, first) if dr_held else 0.0
                if retire == 0:
                    if dr_held:
                        resp1[i] = rho_dt[i] * resp1[i] + add_in
                    nz[i] = rho_dt[i] * nz[i] + first
                    if ro_on:  # china.simulate (rented_runoff): what enters after a rule's step joins no pre-rule part
                        ro_pb[i] = rho_dt[i] * ro_pb[i] + leased_in * dt if t < rule_step[i] else rho_dt[i] * ro_pb[i]
                        ro_pa[i] = rho_dt[i] * ro_pa[i] + leased_in * dt if (not ms_on or t < ms_s[i]) else rho_dt[i] * ro_pa[i]
                    rent1[i] = rho_dt[i] * rent1[i] + leased_in * dt
                elif retire == 1:
                    s_t = 0.0
                    if not policy:
                        s_t = 0.0 if (lam_s[i] == 0 or bNZ[i, t] <= 0) else _mx(0.0, 1.0 - OUT[O_NZ, i, t] / bNZ[i, t])
                    if s_t > 0:
                        _survival_row(econ[i] * (1 + lam_s[i] * s_t), life_max[i], rho_phys[i], life[i], ages_ext, dt, shifted, f)
                        surv_hist[t, i, :] = f[:Wh]
                        if st_on:
                            _stretch_step(st2[i], byage[i], resp2[i], dr_held, f, surv0[i], PBn[i])
                        nz[i] = _pb_shift_sum(byage[i], f, True, first, PBn[i])
                        if dr_held:
                            _pb_shift_sum(resp2[i], f, True, add_in, PBn[i])
                    else:
                        surv_hist[t, i, :] = surv0[i, :Wh]
                        if st_on:
                            _stretch_step(st2[i], byage[i], resp2[i], dr_held, surv0[i], surv0[i], PBn[i])
                        nz[i] = _pb_shift_sum(byage[i], surv0[i], True, first, PBn[i])
                        if dr_held:
                            _pb_shift_sum(resp2[i], surv0[i], True, add_in, PBn[i])
                    if rental:
                        _pb_shift_sum(rent2[i], surv0[i], True, leased_in * dt, PBn[i])
                else:
                    if old_on and POn[i] > 0:
                        _pb_shift_sum(old[i], old[i], False, byage[i, life[i]], POn[i])
                    nz[i] = _pb_shift_sum(byage[i], byage[i], False, first, PBn[i])
                    if dr_held:
                        _pb_shift_sum(resp2[i], resp2[i], False, add_in, PBn[i])
                    if rental:
                        _pb_shift_sum(rent2[i], rent2[i], False, leased_in * dt, PBn[i])
                # new tools arrive with their parts installed
                for g in range(G):
                    NW[g, i] = NW[g, i] + MT[g, i, t] * dt
                    ND[g, i] = ND[g, i] + AqT[g, i, t] * dt
                for c in range(Pc):
                    g2 = pgv_c[c]
                    nv = MT[g2 // 2, i, t] * dt if g2 % 2 == 0 else AqT[g2 // 2, i, t] * dt
                    inst[starts[c * N + i] + 1] += nshare_c[c, i] * nv


@njit(cache=True, error_model="numpy")
def shift_rows(x, k, fill, out):
    """bchina._shift with a lag per row: out[i, t] = x[i, t - k[i]] (the index clipped to T - 1 above), fill[i] where t - k[i] < 0."""
    N, T = x.shape
    for i in range(N):
        for t in range(T):
            j = t - k[i]
            out[i, t] = fill[i] if j < 0 else x[i, min(j, T - 1)]
