"""Batch twin of the West block (model/west.py): every draw of a batch parameter set at once (docs/prompts/PERF_HILLCLIMB.md).

`simulate(P, cfg, grid, c_Z=None, base=None)` runs west.simulate on every draw of P (model.batch: a values() dict whose drawn rows are
arrays of shape (N,)): west_mode sites (west._sites with west._gate_path) and west_mode segments, with west._retaliation, west._used and
core.derived (here `derived`, its batch form). Draw i of the result equals west.simulate(batch.draw(P, i), cfg, grid, c_Z, base_i) leaf
by leaf, bit for bit: every formula is the per-draw one with the same order of operations, applied elementwise.
- Layout (sites): the draw is the last axis of every working array, so each operation runs once over contiguous draws. The per-draw
  loop over inputs is one operation over the rows of a (J, N) matrix (elementwise, so no result changes); paths by step are (T, N),
  the hardware fleet by age (L, N), the pipeline (W, N). Outputs are returned as (N, T) (transposed views).
- Sums: Python sums over dict values keep their left-to-right order. numpy sums over a slice whose length differs by draw (the fleet
  by age, the pipeline, the gate ahead) are reproduced by _Pairwise / _head8, which compute numpy's own pairwise summation for each
  draw at its own length (tests/test_batch_west.py checks them against np.sum), so they are bit for bit too. No tolerance is needed
  anywhere: the tests compare with rtol 0, atol 0.
- Branches on drawn values (the relief drawn or not, the ceiling's bisection, `if wanted > 0`, ...) are np.where on the same
  comparisons; the bisection runs its 60 halvings, with the same comparisons, on every draw whose path passes the ceiling, so every
  draw lands on the same rate. min/max(dict, key=...) are np.argmin/np.argmax over the same order of keys (first wins in both).
  Integer steps (grid.steps, the cut's first step) are np.rint of the same products (half to even, as Python's round).
- Powers are np.power with an array exponent (no scalar fast path), the same libm pow the per-draw code calls.
`supports(cfg, c_Z)` says whether a configuration is covered; `coverage(cfg)` lists every configuration and retaliation text the canonical
run uses (all supported: tests/test_batch_west.py runs them all).

Output keys: all of west.simulate's, with arrays by step as (N, T), numbers by draw as (N,), `bind` as an (N, T) array of str and
`stage` as the per-draw dict (the same in every draw). Read downstream: C, C_used, bind, stage (phase2.series, west_stage); N_W, need,
ordered, X, exog (what a scenario run reads from its baseline). The diagnostics (P_W, P_site/P_compute, P_src/P_storage, dP, dark,
src, hw, short, node_loss, gate, B_W) are kept too: about 23 MB a run at N = 1,000 (peak about 45 MB during a call). Three private keys
let a scenario run reuse its baseline's gate path (the same in every run of a draw): `_growth`, `_P` (the batch it was made from) and
`_flags`; batch.compare ignores them.
Not supported (supports() is False; the caller falls back to west.simulate): `rng` (simulate takes none), scarce_life both with
west_hardware (old hardware kept in service; in no configuration of the canonical run), an input listed twice in one use, and a
grid with steps_per_quarter other than 1 (BUG-03, D-RS-AUD-01: _Pairwise sums at most 128 terms; every canonical and grid run is quarterly).
The retaliation channels run here as in west._sites: the case texts and channel tai_chips through core.v4_text and core.v4_cfg (scoped by the
text), the tool gate (model.west_tool_gate; each draw's tool_short by west._tool_short) and buyer targeting (model.west_buyer_target).
"""

from __future__ import annotations

import copy

import numpy as np

from . import west
from .batch import size
from .core import (
    case_texts_on,
    depth_rows,
    derisk_rows,
    fold_text_rows,
    margin_path,
    named_scope,
    own_supply,
    retal_rows,
    share_rows,
    stacked,
    subtier_rows,
    v4_cfg,
    v4_rows,
    v4_text,
)

_GATE_KEYS = ("west_gate_shape",)


# --- helpers ---------------------------------------------------------------------------------------------------------------------


class _Pairwise:
    """np.sum(A[:n[i], i]) for every column i of A (W, N), bit for bit, for lengths n fixed in advance (the plan is reused):
    numpy's pairwise summation up to 128 terms (sequential below 8 terms; else eight interleaved partial sums, combined
    ((0+1)+(2+3))+((4+5)+(6+7)), then the remainder in order). tests/test_batch_west.py checks it against np.sum."""

    def __init__(self, n, N):
        n = np.array(np.broadcast_to(np.asarray(n, dtype=np.int64), (N,)))
        assert n.max(initial=0) <= 128
        self.N, self.cols = N, np.arange(N)
        self.small = n < 8
        self.any_small, self.any_big = bool(self.small.any()), bool((~self.small).any())
        self.sidx, self.empty = np.clip(n - 1, 0, 6), n <= 0
        m = n - n % 8
        self.K = int(m.max()) // 8 if self.any_big else 0
        self.block = [None if (k < m // 8).all() else k < m // 8 for k in range(self.K)]  # None: every draw has the block
        self.ridx, self.rmask = m[None, :] + np.arange(7)[:, None], np.arange(7)[:, None] < (n % 8)[None, :]

    def __call__(self, A):
        out = None
        if self.any_small:
            k = min(A.shape[0], 7)
            C = np.cumsum(A[:k], axis=0) if k else np.zeros((1, self.N))
            out = np.where(self.empty, 0.0, C[np.minimum(self.sidx, max(k - 1, 0)), self.cols] + 0.0)  # the sum starts at +0.0
        if self.any_big:
            r = A[0:8]
            for k in range(1, self.K):  # each partial sum in order, over the whole blocks of 8
                r = r + A[8 * k : 8 * k + 8] if self.block[k] is None else np.where(self.block[k], r + A[8 * k : 8 * k + 8], r)
            r = r[0::2] + r[1::2]
            r = r[0::2] + r[1::2]
            R = np.where(self.rmask, A[np.minimum(self.ridx, A.shape[0] - 1), self.cols], 0.0)
            R[0] = (r[0] + r[1]) + R[0]
            res = np.cumsum(R, axis=0)[-1]  # the remainder in order (adding +0.0 is exact)
            out = res if out is None else np.where(self.small, out, res)
        return out


def _psum(A, n):
    """np.sum(A[:n[i], i]) for every column i of A (W, N) (see _Pairwise)."""
    A = np.asarray(A, dtype=float)
    return _Pairwise(n, A.shape[1])(A)


def _head8(A, n):
    """np.sum(A[:n[i], i]) by column where every element of A (W, N) past its first 8 rows is exactly 0: the pairwise sum is then the
    tree of the first 8 rows for n >= 8 (the zeros add exactly), and below 8 the sequential sum of the first n."""
    w = A[:8]
    if w.shape[0] < 8:
        w = np.concatenate([w, np.zeros((8 - w.shape[0], A.shape[1]))], axis=0)
    r = w[0::2] + w[1::2]
    r = r[0::2] + r[1::2]
    seq = np.cumsum(w, axis=0)[np.clip(n - 1, 0, 7), np.arange(A.shape[1])] + 0.0
    return np.where(n >= 8, r[0] + r[1], np.where(n > 0, seq, 0.0))


def _steps(grid, quarters):
    """grid.steps for every draw: int(round(quarters x steps per quarter)), half to even."""
    return np.rint(np.asarray(quarters, dtype=float) * grid.spq).astype(np.int64)


def _cut_step(grid, P, N):
    return np.broadcast_to(np.rint(np.asarray(P["scenario.cut_start_q"], dtype=float)).astype(np.int64) * grid.spq, (N,))


def _vec(x, N):
    return np.broadcast_to(np.asarray(x, dtype=float), (N,))


def _ramp(x, x0, x1, v0, v1):
    """core.ramp with x0, x1 per draw (arrays): the step where x1 <= x0, else the line."""
    x0, x1 = np.asarray(x0, dtype=float), np.asarray(x1, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        line = v0 + (v1 - v0) * np.clip((np.asarray(x) - x0) / (x1 - x0), 0.0, 1.0)
    return np.where(x1 <= x0, np.where(np.asarray(x) >= x0, v1, v0) * 1.0, line)


def derived(P, cfg):
    """core.derived for a batch parameter set (the fold's rows as the bill's text gives them), with the mixture's draw as np.where."""
    m = cfg["model"]
    text = m.get("bill_text", "S4281")
    new = {}
    if m.get("fold_timing", "single") == "mixture":
        new["fold.q"] = np.where(np.asarray(P["fold.q_fast_u"]) < np.asarray(P[f"fold.q_fast_share.{text}"]), P["fold.q_fast"], P["fold.q_slow"])
        if new["fold.q"].ndim == 0:
            new["fold.q"] = float(new["fold.q"])
    if m.get("fold_ceiling", "none") == "text":
        for row, name in fold_text_rows(text, lambda k: k in P):  # D-RS-ADD237-07: core.fold_text_rows
            new[row] = P[name]
    if m.get("nl_joint", "as_drawn") == "sensitivity":
        new["allyfold.NL.solo_prob_fold"] = P["allyfold.NL.solo_prob_fold.sens"]
    if not new:
        return P
    out = copy.copy(P)
    out.update(new)
    return out


def _used(out, P, cfg, base, N):
    """west._used (core.used) by draw: a draw whose use share is 1 keeps installed compute."""
    if cfg["model"].get("used_compute", False):
        c, c0 = out["C"], (out["C"] if base is None else base["C"])
        use, usable = _vec(P["west.use_share"], N)[:, None], _vec(P["west.idle_usable"], N)[:, None]
        out["C_used"] = np.where(use >= 1, c, np.minimum(use * c0, (use + usable * (1 - use)) * c))
    return out


def _retaliation(P, cfg, grid, c_Z, N):
    """west._retaliation by draw: (cuts by key: numbers or (N,) arrays, shape (N, T), first step (N,), end step (N,)), with its depth
    rows under model.tc_depth (core.depth_rows) and the v4 channels' keys (core.v4_text)."""
    c_Z = named_scope(cfg, depth_rows(cfg, v4_text(cfg, c_Z)))  # D317: a named case's out-of-scope inputs not cut (core.named_scope)

    def one(x):
        if not isinstance(x, str):
            return float(x)
        keys = x.split("*")
        r = P[keys[0]]
        for k in keys[1:]:
            r = r * P[k]
        return r if isinstance(r, np.ndarray) else float(r)

    def val(x):
        return stacked(one, x)  # D333: a list stacks its layers (core.stacked), as west._retaliation

    case_texts_on(cfg, c_Z)
    first = _cut_step(grid, P, N)
    lapses = cfg["model"].get("sunset") if c_Z.get("sunset") is None else c_Z.get("sunset")
    end = first + _steps(grid, P["scenario.sunset_q"]) if lapses else np.full(N, grid.n)
    end = np.broadcast_to(end, (N,))
    steps_ = np.arange(grid.n)
    shape = ((steps_ >= first[:, None]) & (steps_ < end[:, None])).astype(float)
    for k in ("", "2"):
        if f"end{k}_q" in c_Z:
            on = np.ones(N, bool) if "relief_u" not in c_Z else np.broadcast_to(np.asarray(P[c_Z["relief_u"]]) < np.asarray(val(c_Z["relief_prob"])), (N,))
            at = (steps_ >= (first + _steps(grid, val(c_Z[f"end{k}_q"])))[:, None]) & on[:, None]
            rel = np.asarray(val(c_Z.get(f"relief{k}", 1.0)), dtype=float)
            shape = np.where(at, shape * (1 - (rel[:, None] if rel.ndim else rel)), shape)
    assert "target" not in c_Z or west.flag_on(cfg, "west_buyer_target"), "a text with `target` (TAI-n) needs model.west_buyer_target: on"
    special = ("sunset", "end_q", "relief", "end2_q", "relief2", "relief_u", "relief_prob", "case", "target")  # as west._retaliation
    return {j: val(v) for j, v in c_Z.items() if j not in special}, shape, first, end


def _draw_p(P, i):
    """Draw i of a batch parameter set (batch.draw), for the per-draw helpers the batch block calls (west._tool_short)."""
    return {k: (v[i] if isinstance(v, np.ndarray) else v) for k, v in P.items() if k != "_N"}


def _nonzero(cz):
    """any(c_Z.values()) in some draw."""
    return any(np.any(np.asarray(v) != 0) for v in cz.values())


# --- coverage --------------------------------------------------------------------------------------------------------------------


def supports(cfg, c_Z=None):
    """Whether simulate covers this configuration (else the caller runs west.simulate draw by draw)."""
    if int(cfg.get("horizon", {}).get("steps_per_quarter", 1)) != 1:
        return False  # BUG-03: _Pairwise sums at most 128 terms (a fleet's life in steps); sub-stepped grids run west.simulate
    cfg = v4_cfg(cfg)  # the lists the block will read (v4 channels)
    m = cfg["model"]
    if m.get("west_mode", "segments") != "sites":
        return True
    if m.get("west_hardware") and m.get("scarce_life", "none") == "both":
        return False
    spec = cfg["west"].get("sites_p3") if m.get("west_inputs", "p2") == "p3" else None
    spec = spec or cfg["west"]["sites"]
    uses = [list(spec["site"])] + [list(v) for v in spec["sources"].values()] + [list(v) for v in spec.get("hardware", {}).values()]
    extra = {k: list(v) for k, v in spec.get("source_inputs", {}).items() if m.get(f"west_{k}_inputs")}
    uses += [list(spec["sources"][k]) + v for k, v in extra.items()]
    return all(len(set(u)) == len(u) for u in uses)


def coverage(cfg):
    """Every configuration of the West block the canonical run uses (configs/toy.yaml): (labels, cfgs) and the retaliation texts
    (with the `sunset` key run_pairs adds, True and False). Configurations: the default; every phase6.specs and robustness.specs entry
    under every bottleneck mode (scenarios.variant_cfg); the six slices (p6out.slice_cfg) with the phase-6 block; the phase-6 chain at
    the lead slice. Returns ([(label, cfg)], [(label, c_Z)])."""
    from . import phase2
    from .p6out import LEAD, slice_cfg
    from .scenarios import variant_cfg

    pc = cfg["phase6"]
    out = [("default", cfg)]
    for s in list(dict.fromkeys(list(pc["specs"]) + list(cfg["robustness"]["specs"]))):
        for b in cfg["robustness"]["bottleneck_modes"]:
            out.append((f"spec {s} ({b})", variant_cfg(cfg, s, b)))
    for p in pc["slices"]["p"]:
        for op in pc["slices"]["smic_op"]:
            out.append((f"slice {p}/{op}", slice_cfg(dict(cfg, phase2=pc), p, op)))
    lead = slice_cfg(dict(cfg, phase2=pc), *LEAD)
    for s in pc["chain"]:
        out.append((f"chain {s}", variant_cfg(lead, s)))
    _, ret, _ = phase2.specs(dict(cfg, phase2=pc))
    texts = [(f"{r} sunset {s}", {**c, "sunset": s}) for r, c in ret.items() for s in (False, True)]
    return out, texts


def west_flags(cfg):
    """The settings the West block reads (two configurations with the same flags run the same West model)."""
    m = cfg["model"]
    keys = sorted(
        k
        for k in m
        if k.startswith("west")
        or k
        in (
            "used_compute",
            "storage_mode",
            "scarce_life",
            "sunset",
            "fold_timing",
            "fold_ceiling",
            "nl_joint",
            "bill_text",
            "tc_depth",
            "nd_magnet_share",
            "dy_magnet_share",
            "nd_magnet_supply",
            # BUG-02 (D-RS-AUD-01): the six the West block
            # also reads (core.subtier_rows, retal_rows, share_rows' gallium,
            # depth_rows' _tc_groups; the cut's retal_depth and node_depth)
            "subtier_shares",
            "retal_rows",
            "gallium_share",
            "tc_cells",
            "retal_depth",
            "node_depth",
        )
    )
    return tuple((k, repr(m[k])) for k in keys)


# --- the block -------------------------------------------------------------------------------------------------------------------

# What is read downstream of a run (phase2.series and west_stage; the private keys reuse the gate path), and what a scenario run
# reads from its baseline. lean=True keeps only these.
READ = ("C", "C_used", "bind", "stage", "N_W", "B_W")
READ_BASE = READ + ("X", "need", "ordered", "starts", "exog", "_growth", "_cap", "_china", "_P", "_flags")


def simulate(P, cfg, grid, c_Z=None, base=None, lean=False):
    """west.simulate on every draw of P. `c_Z` maps input name -> retaliation cut (a number or a parameter name), as per draw.
    lean: keep only the keys read downstream (READ; a baseline, base None, also READ_BASE), to hold many runs at N = 1,000."""
    if cfg["model"].get("west_core", "buildout") == "stockflow":  # D-RS-C2-01: as west.simulate
        from .west_core import simulate_batch

        return simulate_batch(P, cfg, grid, c_Z, base, lean)
    N, P0 = size(P), P
    cfg = v4_cfg(cfg, c_Z)  # v4 West channels (model.west_v4; core.v4_cfg; a scoped channel by text), as west.simulate
    P = retal_rows(
        v4_rows(derisk_rows(subtier_rows(share_rows(derived(P, cfg), cfg), cfg), cfg), cfg), cfg
    )  # D323: core.retal_rows; core.v4_rows; core.derisk_rows (D-HC-63); core.subtier_rows (FE8-5); core.share_rows (D219, D221): as west.simulate
    if cfg["model"].get("west_mode", "segments") == "sites":
        out = _sites(P, cfg, grid, c_Z or {}, base, N, P0)
    else:
        out = _segments(P, cfg, grid, c_Z or {}, base, N)
    if lean:
        out = {k: v for k, v in out.items() if k in (READ_BASE if base is None else READ)}
    return out


def _segments(P, cfg, grid, c_Z, base, N):
    """west.simulate's segments block (compute and storage/UPS), by draw."""
    c_Z, shape, cut_step, cut_end = _retaliation(P, cfg, grid, c_Z, N)
    policy = base is None
    T, dt = grid.n, grid.dt_q
    inputs, segments = list(cfg["west"]["inputs"]), {k: list(v) for k, v in cfg["west"]["segments"].items()}
    if cfg["model"].get("west_subtier"):
        for j, segs in cfg["west"]["subtier"].items():
            inputs.append(j)
            for k in segs:
                segments[k].append(j)
            if c_Z:
                every = np.ones(N, bool)
                for i in cfg["west"]["inputs"]:
                    every = every & (np.asarray(c_Z.get(i, 0.0)) >= 1.0)
                c_Z = {**c_Z, j: np.where(every, 1.0, c_Z.get(j, 0.0))}  # all cut: the sub-tier is cut too; else as the text says
    g = lambda j, key: _vec(P[f"west.{j}.{key}"], N) if not isinstance(P[f"west.{j}.{key}"], str) else P[f"west.{j}.{key}"]
    share = _vec(P["west.storage_share"], N)
    per_compute = share / (1 - share)
    split = cfg["model"].get("storage_mode", "complementary") == "ups_bess"
    ups = _vec(P["west.ups_share"], N) if split else 1.0
    delay = np.broadcast_to(_steps(grid, P["west.bess_delay_q"]), (N,))
    gate = (_vec(P["west.gate0"], N) * _vec(P["west.P_W0"], N))[:, None] * np.power((1 + _vec(P["west.gate_growth"], N))[:, None], (np.arange(T) * dt)[None, :])
    exog = {k: {j: np.zeros((N, T)) for j in inputs} for k in ("o", "s", "m0")} if policy else base["exog"]
    seg_share = {"compute": 1 - share, "storage": share}
    use_share = {j: sum(seg_share[k] for k in segments if j in segments[k]) for j in inputs}
    z = lambda: np.zeros((N, T))
    out = dict(P_W=z(), P_compute=z(), P_storage=z(), dP=z(), gate=gate, exog=exog, X={j: z() for j in inputs})
    bind = np.zeros((N, T), dtype=np.int64)
    P_W0 = _vec(P["west.P_W0"], N)
    power = {"compute": (1 - share) * P_W0, "storage": share * P_W0}
    X = {j: g(j, "stock_months") / 3.0 * g(j, "q") * use_share[j] * gate[:, 0] for j in inputs}
    rows = np.arange(N)
    names = np.array(inputs + ["gate"])
    for t in range(T):
        compute_gate = (1 - share) * gate[:, t] * dt
        ask = {"compute": compute_gate, "storage": np.maximum(0.0, (power["compute"] + compute_gate) * share / (1 - share) - power["storage"])}
        wanted = {j: g(j, "q") * sum(ask[k] for k in segments if j in segments[k]) for j in inputs}
        avail = {}
        for j in inputs:
            if policy:
                target = g(j, "stock_months") / 3.0 * g(j, "q") * use_share[j] * gate[:, t]
                capacity = g(j, "supply_ratio0") * g(j, "q") * use_share[j] * gate[:, 0] * np.power(1 + g(j, "supply_growth"), np.full(N, t * dt)) * dt
                inflow = np.minimum(capacity, np.maximum(0.0, wanted[j] + target - X[j]))
                china = g(j, "china_share")
                s = inflow * china * g(j, "sub_cover") * _ramp(grid.year[t], g(j, "sub_start_yr"), g(j, "sub_end_yr"), 0.0, 1.0)
                exog["o"][j][:, t], exog["s"][j][:, t], exog["m0"][j][:, t] = inflow * (1 - china), s, inflow * china - s
            c = np.asarray(c_Z.get(j, 0.0)) * shape[:, t] if g(j, "lever") == "Z" else 0.0
            avail[j] = np.maximum(0.0, X[j] + exog["o"][j][:, t] + exog["s"][j][:, t] + exog["m0"][j][:, t] * (1 - c) - g(j, "e") * dt)
        with np.errstate(divide="ignore", invalid="ignore"):
            cover = np.column_stack([np.where(wanted[j] > 0, np.minimum(1.0, avail[j] / wanted[j]), 1.0) for j in inputs])
        built = {}
        for k in segments:
            least = np.ones(N)
            for j in segments[k]:
                least = np.minimum(least, cover[:, inputs.index(j)])
            built[k] = ask[k] * least
        w = np.argmin(cover, axis=1)
        bind[:, t] = np.where(cover[rows, w] < 1.0 - 1e-12, w, len(inputs))
        out["P_compute"][:, t], out["P_storage"][:, t] = power["compute"], power["storage"]
        waited = np.where(t >= delay, out["P_compute"][rows, np.clip(t - delay, 0, T - 1)], out["P_compute"][:, 0])
        ups_only = np.minimum(np.minimum(power["compute"], waited), power["storage"] / (ups * per_compute))
        left = power["storage"] - ups * per_compute * ups_only
        both = np.minimum(power["compute"] - ups_only, left / per_compute)
        out["P_W"][:, t] = (ups_only + both) / (1 - share)
        out["dP"][:, t] = sum(built.values())
        for j in inputs:
            out["X"][j][:, t] = X[j]
            X[j] = avail[j] - g(j, "q") * sum(built[k] for k in segments if j in segments[k])
        for k in segments:
            power[k] = power[k] + built[k]
    out["bind"] = names[bind]
    eta, pW = _vec(P["west.eta_W"], N)[:, None], _vec(P["west.p_W"], N)[:, None]
    mpath = margin_path(_vec(P["west.chip_margin"], N), lambda: _vec(P["west.chip_margin_drift"], N), cfg, grid)  # west._segments
    n_w = ((1 + _vec(P["west.chip_margin"], N)[:, None]) if mpath is None else mpath.T) * out["P_W"] * eta / pW if policy else base["N_W"]
    out["N_W"] = n_w
    out["C"] = np.minimum(n_w * pW, out["P_W"] * eta)
    out["B_W"] = n_w - out["C"] / pW
    return _used(out, P, cfg, base, N)


def _gate_path(P, cfg, grid, reach, N):
    """west._gate_path by draw (N, T): the bisection under the ceiling runs on the draws whose constant rate passes it."""
    quarters = np.arange(grid.n) * grid.dt_q
    rate, shape = _vec(P["west.gate_growth"], N).copy(), cfg["model"].get("west_gate_shape", "constant")
    total = lambda r: np.power((1 + r)[:, None], quarters[None, :]).sum(axis=1)  # each row's own pairwise sum, as per draw
    if shape == "ceiling":
        room = (_vec(P["west.gate_ceiling"], N) - 1) / (reach * _vec(P["west.gate0"], N) * grid.dt_q)
        over = np.flatnonzero(total(rate) > room)
        if over.size:
            low, high, rm = np.full(over.size, -1.0), rate[over], room[over]
            for _ in range(60):
                mid = (low + high) / 2
                fits = total(mid) <= rm
                low, high = np.where(fits, mid, low), np.where(fits, high, mid)
            rate[over] = low
    growth = np.power((1 + rate)[:, None], quarters[None, :])
    if shape == "two":
        late = np.maximum(0.0, quarters[None, :] - (np.maximum(0.0, _vec(P["west.gate_break_yr"], N) - grid.year[0]) * grid.dt_q / grid.dt_yr)[:, None])
        growth = growth * np.power(((1 + rate * _vec(P["west.gate_late_share"], N)) / (1 + rate))[:, None], late)
    return growth


def _sites(P, cfg, grid, c_Z, base, N, P0=None, own_base=False):
    """west._sites by draw. The draw is the last axis of every array (a (J, N) matrix holds one row per input, a (T, N) path one row
    per step, the (L, N) fleet one row per age), so each operation of the per-draw code runs once over contiguous draws; the per-input
    loop of the per-draw code is one operation over the rows of a (J, N) matrix, which is elementwise and changes no result."""
    assert supports(cfg), "bwest: configuration not supported (see bwest.supports)"
    model = cfg["model"]
    target = c_Z.get("target") if west.flag_on(cfg, "west_buyer_target") else None  # read before _retaliation drops it
    c_Z, shape, cut_step, cut_end = _retaliation(P, cfg, grid, c_Z, N)
    shapeT = np.ascontiguousarray(shape.T)
    T, dt = grid.n, grid.dt_q
    rows = np.arange(N)
    V = lambda x: _vec(x, N)
    spec = cfg["west"].get("sites_p3") if model.get("west_inputs", "p2") == "p3" else None
    spec = spec or cfg["west"]["sites"]
    uses = {"site": list(spec["site"])} | {k: list(v) for k, v in spec["sources"].items()}
    sources = list(spec["sources"])
    free = [k for k in sources if not uses[k]] or sources
    extra = {k: list(v) for k, v in spec.get("source_inputs", {}).items() if model.get(f"west_{k}_inputs")}
    for k, v in extra.items():
        uses[k] = uses[k] + v
    dep = {k: V(P[f"west.src.{k}.input_dep"]) for k in extra}
    hardware = bool(model.get("west_hardware"))
    layers = {f"hw:{k}": list(v) for k, v in spec["hardware"].items()} if hardware else {}
    uses |= layers
    margin = 1 + V(P["west.chip_margin"])
    mpath = margin_path(V(P["west.chip_margin"]), lambda: V(P["west.chip_margin_drift"]), cfg, grid)  # (T, N) under drift; as west._sites
    if mpath is not None:
        margin = mpath[0]
    inputs = list(dict.fromkeys(j for v in uses.values() for j in v))
    if base is not None and any(j not in base["X"] for j in inputs):  # a scoped channel's text: its own baseline (as west._sites)
        own_b = _sites(P, cfg, grid, {}, None, N, P0, own_base=True)
        base = {**base, **{k: own_b[k] for k in ("need", "ordered", "X", "starts") if k in own_b}}
    J = len(inputs)
    col = {j: i for i, j in enumerate(inputs)}
    cols = {u: np.array([col[j] for j in uses[u]], dtype=np.int64) for u in uses}
    g = lambda j, key: P[f"west.{j}.{key}"]
    M = lambda f: np.stack([V(f(j)) for j in inputs])  # (J, N): a per-input value by draw
    P_W0 = V(P["west.P_W0"])
    Q = {}  # q[j, u] by use: (J, N), zero where u does not take j
    for u in uses:
        q_ = np.zeros((J, N))
        for j in uses[u]:
            q_[col[j]] = V(P.get(f"west.{j}.q_{u}", g(j, "q"))) * (dep[u] if u in dep else 1.0)
        Q[u] = q_
    raw = {k: V(P[f"west.src.{k}.share"]) for k in sources}
    reuse = base is not None and base.get("_P") is P0 and base.get("_flags") == west_flags(cfg)
    growth = base["_growth"] if reuse else _gate_path(P, cfg, grid, np.minimum(1.0, V(P["west.site_gate_ratio"])), N)
    GT = np.ascontiguousarray(growth.T)  # (T, N)
    gate0p = V(P["west.gate0"])
    gate0 = {k: gate0p * P_W0 * raw[k] / sum(raw.values()) for k in sources}
    gate0["site"] = gate0p * P_W0 * V(P["west.site_gate_ratio"])
    for u in layers:
        gate0[u] = gate0p * P_W0 * margin
    upkeep = {j: Q["site"][col[j]] * V(P.get(f"west.{j}.upkeep", 0.0)) for j in uses["site"]}
    life = np.array(np.broadcast_to(np.maximum(1, _steps(grid, P["west.hw_life_q"])), (N,))) if layers else np.ones(N, np.int64)
    retire0 = margin * P_W0 / (life * dt)
    fail = {u: V(P.get(f"west.{u.replace(':', '.')}.fail", 0.0)) for u in layers}
    need0 = dict(gate0)
    if model.get("west_demand_base", "gate") == "binding":
        if model.get("west_binding_total", "parts") == "power":  # as west._sites (D-RS-FIX2-01a)
            need0["site"] = gate0p * P_W0 * np.minimum(V(P["west.site_gate_ratio"]), 1.0)
        else:
            need0["site"] = np.minimum(gate0["site"], sum(gate0[k] for k in sources))
        need0 |= {u: margin * need0["site"] for u in layers}
    demand0 = np.stack(
        [
            sum(Q[u][col[j]] * (need0[u] + (retire0 + fail[u] * margin * P_W0 if u in layers else 0.0)) for u in uses if j in uses[u])
            + (upkeep[j] if j in upkeep else 0.0) * P_W0
            for j in inputs
        ]
    )
    catchup = V(P["west.catchup"])
    flex, flex_lag = V(P["west.src_flex"]), np.array(np.broadcast_to(_steps(grid, P["west.src_flex_lag_q"]), (N,)))
    ratio = {j: V(P["west.supply_slack"]) * V(g(j, "supply_ratio0")) for j in inputs}
    spare_china = {j: V(P["west.spare_china_share"]) for j in inputs}
    supply = model.get("west_supply", "common")
    own = own_supply(P, cfg, inputs)  # model.nd_magnet_supply (D224): as west._sites
    if supply != "common":
        ratio |= {j: V(P[f"west.{j}.supply_own"]) for j in own}
        spare_china |= {j: V(P[f"west.{j}.spare_china"]) for j in inputs if f"west.{j}.spare_china" in P}
    short0 = {j: (ratio[j] < 1) if j in spec["in_gate"] else np.zeros(N, bool) for j in inputs}
    spare_only = model.get("west_outbid", "always") == "spare_only"
    outbid = M(lambda j: np.where(short0[j], 0.0, V(g(j, "outbid"))) if spare_only else g(j, "outbid"))
    nmask = None
    if target is not None:  # west_buyer_target on, as west._sites: the named share of each input the text cuts
        assert target in ("named", "named_narrow", "dc"), f"target: {target!r} is not named or named_narrow (nor dc)"
        row = "named_share" if target == "named" else "named_share.narrow"
        nmask = (M(lambda j: c_Z.get(j, 0.0)) != 0) & np.array([g(j, "lever") == "Z" for j in inputs])[:, None]
        nval = M(lambda j: 1.0 if target == "dc" else P.get(f"west.{j}.{row}", P[f"west.{row}"]))  # D333: dc, n = 1
        outbid = np.where(nmask, 0.0, outbid)
    form = model.get("west_outbid_form", "market")
    of_cut = np.stack([short0[j] if form == "cut_if_short" else np.full(N, form == "cut") for j in inputs])
    outbid_step = cut_step + (_steps(grid, P["west.outbid_lag_q"]) if model.get("west_outbid_lag") else 0)
    if supply == "own_net" or (supply == "own_gate" and model.get("west_gate_spare", "relative") != "own"):
        least = {}
        for u in uses:  # min([1.0] + the in-gate ratios of the use), in order
            s_ = np.ones(N)
            for j in uses[u]:
                if j in spec["in_gate"]:
                    s_ = np.minimum(s_, ratio[j])
            least[u] = s_
        new = {}
        for j in inputs:
            if j in spec["in_gate"]:
                us = [u for u in uses if j in uses[u]]
                d = least[us[0]]
                for u in us[1:]:
                    d = np.minimum(d, least[u])
                new[j] = ratio[j] / d
        ratio |= new
    wide = model.get("west_floor", "in_gate") == "unsourced"
    tracked = [j for j in inputs if j in spec["in_gate"] or (wide and (j not in own or j in spec.get("own_floor", [])))] if supply == "own_gate" else []
    trk = np.array([col[j] for j in tracked], dtype=np.int64)
    floor = None
    if tracked and (base is not None or _nonzero(c_Z)):
        floor = (base or {}).get("need") or _sites(P, cfg, grid, {}, None, N, P0)["need"]

    z = lambda: np.zeros((T, N))
    gT = sum(gate0[k] for k in sources)[None, :] * GT  # the gate path (T, N)
    PW, Psite, Psrc, dP, darkT, hwT = z(), z(), z(), z(), z(), z()
    srcT = {k: z() for k in sources}
    hwl = {u: z() for u in layers}
    need3 = np.zeros((T, J, N))  # by step, input, draw (the tracked rows are read)
    if floor is not None:
        for j in tracked:
            need3[:, col[j]] = floor[j].T
    built = {u: (P_W0.copy() if u == "site" else P_W0 * gate0[u] / sum(gate0[k] for k in sources)) for u in uses}
    Lmax = int(life.max())
    alive = np.arange(Lmax)[:, None] < life[None, :]  # the fleet by age (L, N), zero past each draw's life
    young = np.where(alive, np.power((1 + gate0p * dt)[None, :], -np.arange(Lmax, dtype=float)[:, None]), 0.0)
    by_life, by_life1 = _Pairwise(life, N), _Pairwise(life - 1, N)
    ysum = by_life(young)
    by_age = {u: margin * P_W0 * young / ysum for u in layers}
    for u in layers:
        built[u] = by_life(by_age[u])
    plan = {u: v.copy() for u, v in built.items()}
    if model.get("west_start_fill", "off") == "on":  # D-RS-C2-06: as west._sites
        for k in sources:
            built[k] = built[k] + gate0[k] * GT[0] * dt
            plan[k] = plan[k] + gate0[k] * GT[0] * dt
    own_stock = model.get("west_stock", "common") == "own"
    months = {j: V(P[f"west.{j}.stock_own"]) if own_stock and f"west.{j}.stock_own" in P else V(g(j, "stock_months")) for j in inputs}
    if model.get("west_stock_dep"):
        months |= {j: months[j] * np.minimum(1.0, V(g(j, "china_share")) / V(P[f"west.{j}.origin_share"])) for j in inputs if f"west.{j}.origin_share" in P}
    months = np.stack([months[j] for j in inputs])
    X = months / 3.0 * demand0
    stocked = months / 3.0 * demand0  # the target stock per unit of the gate path
    due = np.zeros((T + int(flex_lag.max()) + 1, N))
    retired = {u: np.zeros(N) for u in layers}
    lead = {u: np.array(np.broadcast_to(_steps(grid, P.get(f"west.{u.replace(':', '.')}.lead_q", 0.0)), (N,))) for u in layers}
    pipe = {}
    for u in layers:
        W = T + int(lead[u].max()) + 1
        start = np.zeros((W, N))
        k = min(T, W)
        start[:k] = (gate0[u] * GT[:k] + retire0 + fail[u] * margin * P_W0) * dt
        pipe[u] = np.where(np.arange(W)[:, None] < lead[u][None, :], start, 0.0)
        by_age[u] = by_age[u] * (1 - pipe[u][0] / by_life(by_age[u]))
    coming = {u: np.zeros(N) for u in layers}
    dead = np.flatnonzero(life < Lmax)  # draws whose fleet is shorter than the widest
    leave, gate_ahead = {}, {}
    for u in layers:
        st = life - lead[u]
        st = np.where(st < 0, np.maximum(0, life + st), st)  # Python's slice start for a negative index
        ln = np.maximum(0, life - st)
        leave[u] = (np.minimum(st[None, :] + np.arange(max(1, int(ln.max())))[:, None], Lmax - 1), _Pairwise(ln, N))
        gate_ahead[u] = np.maximum(1, lead[u])
        gate_ahead[u] = (gate_ahead[u], int(gate_ahead[u].max()), _Pairwise(gate_ahead[u], N))
    S = [col[j] for j in upkeep]  # owed: the site inputs, in order
    S_ = np.array(S, dtype=np.int64)
    owed = np.zeros((J + 1, N))  # the last row is "gate": owed.get(short, 0.0) is 0 there
    upk = np.stack([upkeep[j] for j in upkeep]) if upkeep else np.zeros((0, N))
    defer_on = model.get("west_upkeep", "darken") == "defer"
    D = [j for j in upkeep if j in spec.get("refresh", [])] if defer_on else []
    Dpos = np.array([list(upkeep).index(j) for j in D], dtype=np.int64)
    Dcol = np.array([col[j] for j in D], dtype=np.int64)
    defer = V(P["west.hw_keep_share"]) if D else None
    later = np.zeros((len(D), N))
    risen = [j for j in inputs if f"west.{j}.q_growth" in P]  # 1 + q_growth is 1.0 elsewhere, and x * 1.0 ** k is x
    rise = {j: 1 + V(P[f"west.{j}.q_growth"]) for j in risen}
    idle = model.get("west_idle_stock", "banked") if base is not None else "banked"
    Xb3 = np.stack([base["X"][j].T for j in inputs], axis=1) if idle != "banked" else None
    alt = {j: V(P[f"west.{j}.site_alt"]) for j in uses["site"] if f"west.{j}.site_alt" in P} if model.get("west_site_alt") else {}
    A_ = np.array([col[j] for j in alt], dtype=np.int64)
    altv = np.stack([alt[j] for j in alt]) if alt else np.zeros((0, N))
    unread = set() if model.get("west_even_rows") else set(spec.get("even_rows", []))
    opt = lambda key: M(lambda j: 0.0 if f"{j}.{key}" in unread else P.get(f"west.{j}.{key}", 0.0))
    capped = model.get("west_soften_cap", "none")
    typed = capped != "none" and model.get("west_soften_path", "line") == "typed"
    full_q = M(lambda j: P.get(f"west.{j}.soften_full_q", P["west.soften_full_q"]) if typed else P["west.soften_full_q"]) if capped != "none" else None
    wait = M(lambda j: np.minimum(V(P["west.soften_delay"]), 1 - 1e-9) if typed and j in spec.get("soften_delayed", []) else 0.0)
    waits = bool((wait > 0).any())
    usual = None
    if capped == "supply" and _nonzero(c_Z):
        u_ = (base or {}).get("ordered") or _sites(P, cfg, grid, {}, None, N, P0)["ordered"]
        usual = np.stack([u_[j].T for j in inputs], axis=1)  # (T, J, N)
    ordered3, short3, nl3, X3 = np.zeros((T, J, N)), np.zeros((T, J, N)), np.zeros((T, J, N)), np.zeros((T, J, N))
    one = typed and model.get("west_sub_budget", "sum") == "limit"
    strict = np.array([one and j in spec.get("soften_delayed", []) for j in inputs])[:, None]
    china0 = np.full((J, N), np.nan)
    design_in = model.get("west_design", "inside") == "inside"
    ob_out = capped != "none" and model.get("west_outbid_cap", "inside") == "outside"  # west._sites; absent = inside
    ob_on = np.array([j not in spec.get("outbid_upstream", []) for j in inputs])[:, None]  # FX14 (AR14 F2): not the hardware layer's materials
    nodes = list(cfg["west"].get("nodes", [])) if model.get("west_nodes") else []
    node_buffer = np.ones((T, N))
    if nodes:
        since = (np.arange(T)[:, None] - cut_step[None, :]) * dt - V(P["node.stock_q"])
        node_buffer = np.where(since < 0, 0.0, 1 - V(P["node.soften_ceiling"]) * np.clip(since / np.maximum(V(P["node.soften_full_q"]), 1e-9), 0.0, 1.0))
    # west_tool_gate on, as west._sites: tool_short by draw (west._tool_short on each draw's rows), the factor on the
    # baseline's own chip starts, and the baseline's starts (replayed from the baseline run)
    gate_on = west.flag_on(cfg, "west_tool_gate")
    tool_cap = starts0 = None
    fab = c_Z.get("fabtool", 0.0)
    fab_on = gate_on and bool(np.any(np.asarray(fab) != 0))
    record = gate_on and (own_base or fab_on)  # as west._sites
    if fab_on:
        shortT = np.stack(
            [west._tool_short(_draw_p(P, i), grid, float(np.broadcast_to(fab, (N,))[i]), shape[i], int(cut_step[i])) for i in range(N)], axis=1
        )  # (T, N)
        lagT = np.broadcast_to(_steps(grid, P["west.fabtool.lag_q"]), (N,))
        lagged = np.stack([np.concatenate((np.zeros(lagT[i]), shortT[:, i]))[:T] for i in range(N)], axis=1)
        tool_cap = 1 - V(P["west.fabtool.cap_share"])[None, :] * lagged
        if (tool_cap < 1).any():
            s0 = (base or {}).get("starts")
            starts0 = (s0 if s0 is not None else _sites(P, cfg, grid, {}, None, N, P0, own_base=True)["starts"]).T
    if record:
        startsT = np.zeros((T, N))
    slack_on = bool(model.get("west_slack"))
    slack = V(P["west.slack.priority"]) if slack_on else np.zeros(N)
    slack_step = cut_step + np.where(slack != 0, _steps(grid, P["west.slack.lag_q"]), 0) if slack_on else cut_step

    # per-input constants (J, N)
    lever = np.array([g(j, "lever") == "Z" for j in inputs])[:, None]
    cz = np.where(lever, M(lambda j: c_Z.get(j, 0.0)), 0.0)  # the cut on the input (lever Z), before its time shape
    pre, reroute, dout = opt("pre_cut"), opt("reroute"), opt("design_out")
    # west_reroute clock (D360, W2-10; west.reroute_clock): R by step and input, (T, J, N); 1 for an input the clock does not gate
    clock = west.reroute_clock(cfg, inputs, lambda k: V(P[k]) if k in P else None, grid, cut_step, T)
    clockT = None if clock is None else np.stack([np.broadcast_to(clock[j], (T, N)) if j in clock else np.ones((T, N)) for j in inputs], axis=1)
    cz_node = cz  # node_depth stated (FIX-080): the allied nodes' cascade reads the stated depth
    if model.get("retal_depth", "increment") == "total":  # west._sites: the depth's increment over pre_cut
        with np.errstate(divide="ignore", invalid="ignore"):
            cz = np.where(cz != 0, np.where(pre < 1, np.maximum(0.0, cz - pre) / (1 - pre), 0.0), cz)
    if model.get("node_depth", "stated") == "net":  # FIX-080 (west._sites `direct`): the nodes' cascade reads the netted depth
        cz_node = cz
    live = 1 - pre
    alpha = M(lambda j: g(j, "alpha"))
    RESP = cut_step[None, :] + np.stack([np.broadcast_to(_steps(grid, g(j, "resp_lag_q")), (N,)) for j in inputs])
    DES = cut_step[None, :] + np.stack([np.broadcast_to(_steps(grid, P.get(f"west.{j}.design_lag_q", 0.0)), (N,)) for j in inputs])
    ALT = cut_step[None, :] + np.stack([np.broadcast_to(_steps(grid, g(j, "site_alt_lag_q")), (N,)) for j in alt]) if alt else None
    china_share, sub_cover = M(lambda j: g(j, "china_share")), M(lambda j: g(j, "sub_cover"))
    sub_start, sub_end = M(lambda j: g(j, "sub_start_yr")), M(lambda j: g(j, "sub_end_yr"))
    origin = {j: P.get(f"west.{j}.origin_share") for j in inputs}
    with np.errstate(divide="ignore", invalid="ignore"):
        nonchina = np.maximum(
            0.0,
            M(
                lambda j: (
                    np.where(V(origin[j]) != 0, V(g(j, "china_share")) * (1 / V(origin[j]) - 1), 1 - V(g(j, "china_share")))
                    if origin[j] is not None
                    else 1 - V(g(j, "china_share"))
                )
            ),
        )
    dc = M(lambda j: g(j, "dc_share"))
    others = (1 - dc) / dc
    spare = np.stack([spare_china[j] for j in inputs])
    e_dt = M(lambda j: g(j, "e")) * dt
    sgrow = 1 + M(lambda j: g(j, "supply_growth"))
    ratio_d = np.stack([ratio[j] for j in inputs]) * demand0
    # Paths that depend on the draw alone (the same in every run of it): capacity growth and the Chinese share by step, (T, J, N);
    # a scenario run reads them from its baseline.
    if reuse:
        capT, chinaT = base["_cap"], base["_china"]
    else:
        own = np.power(sgrow[None], np.broadcast_to((np.arange(T) * dt)[:, None, None], (T, J, N)))
        if cfg["model"].get("west_supply_growth", "absolute") == "demand":  # west._sites
            own = np.maximum(own, GT[:, None, :])
        capT = ratio_d[None] * own * dt
        chinaT = china_share * (1 - sub_cover * _ramp(grid.year[:, None, None], sub_start, sub_end, 0.0, 1.0))
        chinaT = chinaT * (1 - pre)
    nodesum = None
    if nodes:  # sum over nodes of dep x max(node cut, cascade x direct cut)
        cascade = np.asarray(c_Z.get("cascade", 0.0), dtype=float)
        nodesum = np.zeros((J, N))
        for n in nodes:
            dep_n = M(lambda j, n=n: P.get(f"node.{n}.{j}.share", 0.0) * P.get(f"node.{n}.{j}.upstream", P.get(f"node.{n}.upstream", 0.0)))
            cut_n = np.asarray(c_Z.get(f"node:{n}", 0.0), dtype=float)
            if any(f"node:{n}:{j}" in c_Z for j in inputs):  # D-RS-B1-02: node:<n>:<j>, the cut on node n's upstream of j alone
                cut_n = M(lambda j, n=n, c=cut_n: c_Z.get(f"node:{n}:{j}", c))
            nodesum = nodesum + dep_n * np.maximum(cut_n, cascade * cz_node)
    ess = {u: V(P[f"west.{u.replace(':', '.')}.essential"]) for u in layers}
    GATE = J
    bindT = np.zeros((T, N), dtype=np.int64)
    floor_given = floor is not None
    built_src = sum(built[k] for k in sources)

    for t in range(T):
        tdt = np.full(N, t * dt)
        gt = GT[t]
        qt = Q
        if risen:
            qt = dict(Q)
            for u in uses:
                hit = [j for j in risen if j in uses[u]]
                if hit:
                    qt[u] = Q[u].copy()
                    for j in hit:
                        qt[u][col[j]] = Q[u][col[j]] * np.power(rise[j], tdt)
        built_src = sum(built[k] for k in sources)
        Psite[t], Psrc[t] = built["site"], built_src
        if S:
            with np.errstate(divide="ignore", invalid="ignore"):
                dark = np.minimum(built["site"], np.maximum(0.0, (owed[S_] / qt["site"][S_]).max(axis=0)))
        else:
            dark = np.minimum(built["site"], 0.0)
        darkT[t] = dark
        PW[t] = np.minimum(Psite[t] - dark, Psrc[t])
        for k in sources:
            srcT[k][t] = built[k]
        for u in layers:  # the oldest cohort retires
            old = by_age[u]
            retired[u] = old[life - 1, rows] + fail[u] * dt * by_life1(old)
            new = np.empty_like(old)
            new[0] = pipe[u][t]
            new[1:] = old[:-1] * (1 - fail[u] * dt)
            new[life[dead], dead] = 0.0
            by_age[u] = new
            built[u] = by_life(new)
        for u in layers:
            hwl[u][t] = built[u]
        if layers:
            ls = list(layers)
            ahead = built[ls[0]]
            for u in ls[1:]:
                ahead = np.maximum(ahead, built[u])
            h = None
            for u in ls:
                v = (1 - ess[u]) * ahead + ess[u] * built[u]
                h = v if h is None else np.minimum(h, v)
            hwT[t] = h
        ask = {}
        for u in uses:
            plan[u] = plan[u] + gate0[u] * gt * dt
            ask[u] = np.maximum(0.0, np.minimum(plan[u] - built[u], gate0[u] * gt * dt * (1 + catchup)))
        for u in layers:
            # started and not finished: nothing past step t + lead - 1 has been started, so at most lead - 1 terms are not 0
            n_pipe = T + lead[u] - t
            coming[u] = _head8(pipe[u][t + 1 :], n_pipe) if int(lead[u].max()) <= 9 else _psum(pipe[u][t + 1 :], n_pipe)
            n_g, n_max, plan_g = gate_ahead[u]
            m_t = margin if mpath is None else mpath[t]
            reach = m_t * (PW[t] + (plan_g(gT[t:]) if T - t >= n_max else _psum(gT[t:], np.minimum(n_g, T - t))) * dt)
            idx, plan_l = leave[u]
            leaving = plan_l(by_age[u][idx, rows]) + fail[u] * dt * lead[u] * built[u]
            back = by_age[u][np.maximum(0, life - lead[u] - 1), rows]
            ask[u] = np.maximum(
                0.0,
                np.minimum(
                    reach + leaving - built[u] - coming[u],
                    (gate0[u] if mpath is None else gate0[u] * m_t / margin) * gt * dt * (1 + catchup) + np.maximum(retired[u], back + fail[u] * dt * built[u]),
                ),
            )
            if starts0 is not None and u == "hw:chips":  # west_tool_gate on, tools short: the fabs' capacity
                ask[u] = np.where(tool_cap[t] < 1, np.minimum(ask[u], starts0[t] * tool_cap[t]), ask[u])
        ask["site"] = np.minimum(ask["site"], np.maximum(0.0, built_src + due[t] - built["site"]))

        # --- the inputs: the per-input loop of west._sites, one operation over the rows of (J, N) matrices ---
        if S:
            worn = upk * (built["site"] - dark) * dt  # dark sites wear nothing out
            add = worn
            if D:
                add = worn.copy()
                add[Dpos] = worn[Dpos] * (1 - defer)
                later = later + worn[Dpos] * defer
            owed[S_] = owed[S_] + add
        wanted = np.zeros((J, N))
        for u in uses:
            cu = cols[u]
            if cu.size:
                wanted[cu] = wanted[cu] + qt[u][cu] * ask[u]
        wanted = wanted + owed[:J]
        if D:
            wanted[Dcol] = wanted[Dcol] + later
        capacity = capT[t].copy()
        order = np.maximum(0.0, wanted + stocked * gt - X)
        if tracked:
            if not floor_given:
                need3[t, trk] = order[trk]
            capacity[trk] = np.maximum(capacity[trk], need3[t, trk])
        order = np.minimum(capacity, order)
        ordered3[t] = order
        china = chinaT[t]  # china_share x (1 - sub_cover x ramp), x (1 - pre_cut)
        c = cz * shapeT[t]
        depth = c * live  # the cut before rerouting
        c = c * (1 - reroute) if clockT is None else c * (1 - reroute * clockT[t])  # west_reroute clock (D360): west._sites
        routed = c
        c = np.where(t >= RESP, c * (1 - alpha), c)
        held = routed
        des = t >= DES
        c = np.where(des, c * (1 - dout), c)
        if not design_in:
            held = np.where(des, routed * (1 - dout), held)
        if nodes:
            sh = shapeT[t]
            nfrac = np.where(sh > 0, np.minimum(1.0, nodesum * sh * node_buffer[t]), 0.0)
            nfrac = np.where(des & (sh > 0), nfrac * (1 - dout), nfrac)
        else:
            nfrac = np.zeros((J, N))
        if slack_on:
            on = (slack != 0) & (t >= slack_step)
            if nmask is not None:  # west_buyer_target: no priority over other buyers for a named input
                on = on & ~nmask
            loss = np.minimum(1.0, c * china + nfrac * nonchina)
            with np.errstate(divide="ignore", invalid="ignore"):
                give = np.where(loss > 0, np.minimum(slack, others * (1 - loss) / loss), 0.0)
            c, held, nfrac = np.where(on, c * (1 - give), c), np.where(on, held * (1 - give), held), np.where(on, nfrac * (1 - give), nfrac)
        nl = nfrac * nonchina
        nl3[t] = nl
        keep = np.maximum(0.0, 1 - c * china - nl)
        X3[t] = X
        normal = np.minimum(capacity, demand0 * gt * dt)
        if tracked:
            normal[trk] = need3[t, trk]
        ob = np.where(t >= outbid_step, outbid, 0.0)
        met = np.where(of_cut, normal * (keep + ob * np.minimum(1 - keep, others * keep)), normal * keep * (1 + ob * others))
        nls = nfrac * (1 - spare)
        deliverable = met + (capacity - normal) * np.maximum(0.0, 1 - c * live * spare - nls)
        room = np.where(routed > 0, (t - cut_step) * dt / full_q, 1.0) if capped != "none" else np.ones((J, N))
        if waits:
            with np.errstate(divide="ignore", invalid="ignore"):
                room = np.where((wait > 0) & (room < 1), np.maximum(0.0, (room - wait) / (1 - wait)), room)
        china0 = np.where(t == cut_step, china, china0)
        late_ = room < 1
        if late_.any():
            lost = np.minimum(1.0, held * np.where(strict, china0, china) * (1 - room) + nl)
            top = np.maximum(normal, np.minimum(capacity, usual[t])) if usual is not None else normal
            in_use = np.where(top == normal, normal * (1 - lost), top - normal * lost - (top - normal) * np.minimum(1.0, routed * live * spare + nls))
            cut_ = depth if capped == "supply" else routed * live * spare
            spare_held = (capacity - top) * np.maximum(0.0, 1 - cut_ - nls)
            if ob_out:  # west_outbid_cap outside: outbidding on what the limit leaves, as in `met`
                gain = west.outbid_gain(
                    normal * ob * np.where(of_cut, np.minimum(lost, others * (1 - lost)), (1 - lost) * others), ob, normal, in_use, spare_held
                )  # FX14 (AR14 F1): ob x what the limit leaves short
                in_use = np.where((ob > 0) & ob_on, in_use + gain, in_use)
            deliverable = np.where(late_, np.minimum(deliverable, in_use + spare_held), deliverable)
        if nmask is not None:  # west_buyer_target: n x D_c + (1 - n) x min(D_0, max(normal, D_c))
            d0 = normal * np.maximum(0.0, 1 - nl) + (capacity - normal) * np.maximum(0.0, 1 - nls)
            deliverable = np.where(nmask, nval * deliverable + (1 - nval) * np.minimum(d0, np.maximum(normal, deliverable)), deliverable)
        with np.errstate(divide="ignore", invalid="ignore"):
            short3[t] = np.where(normal > 0, np.maximum(0.0, 1 - deliverable / normal), 0.0)
        avail = np.maximum(0.0, X + np.minimum(order, deliverable) - e_dt)
        if alt:  # the alternative fills what the cut took, up to its share
            on_alt = ((routed[A_] > 0) | (nfrac[A_] > 0)) & (t >= ALT)
            side = np.where(on_alt, np.minimum(altv * (qt["site"][A_] * ask["site"] + owed[A_]), np.maximum(0.0, order[A_] - deliverable[A_])), 0.0)
            avail[A_] = np.where(on_alt, avail[A_] + side, avail[A_])
        if S:  # replacements for running sites come first
            used = np.minimum(owed[S_], avail[S_])
            owed[S_], avail[S_] = owed[S_] - used, avail[S_] - used
            with np.errstate(divide="ignore", invalid="ignore"):
                wo = S_[np.argmax(owed[S_] / qt["site"][S_], axis=0)]
            short = np.where(owed[wo, rows] > 1e-12, wo, GATE)
        else:
            short = np.full(N, GATE)
        for u in uses:  # the site first, then each source in turn
            if u in layers:
                continue
            cu = cols[u]
            if cu.size:
                with np.errstate(divide="ignore", invalid="ignore"):
                    cover = np.where(ask[u] > 0, np.minimum(1.0, avail[cu] / (qt[u][cu] * ask[u])), 1.0)
                w = np.argmin(cover, axis=0)
                cmin = cover[w, rows]
                done = ask[u] * cmin
                if u in dep:
                    done = ask[u] * (1 - dep[u] * (1 - cmin))
                avail[cu] = avail[cu] - qt[u][cu] * ((ask[u] * cmin) if u in dep else done)
                bites = cmin < 1 - 1e-12
                limits_now = (u == "site") == (built["site"] <= sum(built[k] for k in sources))
                short = np.where(bites & ((short == GATE) | (limits_now & (owed[short, rows] <= 1e-12))), cu[w], short)
                if u in sources:  # part of a source's shortfall goes to other sources, later
                    moved = flex * np.maximum(0.0, gate0[u] * gt * dt - done)
                    plan[u] = np.where(bites, plan[u] - moved, plan[u])
                    at = t + flex_lag
                    due[at, rows] = np.where(bites, due[at, rows] + moved, due[at, rows])
            else:
                done = ask[u] * 1.0
            built[u] = built[u] + done
            dP[t] = dP[t] + done
            if u == "site" and alt:
                avail[A_] = avail[A_] - np.minimum(side, avail[A_])
        if D:  # postponed replacements, from what building left
            used = np.minimum(later, avail[Dcol])
            later, avail[Dcol] = later - used, avail[Dcol] - used
        gfree = sum(gate0[f] for f in free)
        for k in free:
            plan[k] = plan[k] + due[t] * gate0[k] / gfree
            built[k] = built[k] + due[t] * gate0[k] / gfree
        m_t = margin if mpath is None else mpath[t]
        powered = m_t * np.minimum(built["site"] - dark, sum(built[k] for k in sources))
        for u in layers:  # hardware last, for the power that now exists
            cu = cols[u]
            now = lead[u] == 0
            want = np.where(now, np.minimum(ask[u], np.maximum(0.0, powered - built[u] - coming[u])), ask[u])
            cover = np.ones(N)
            with np.errstate(divide="ignore", invalid="ignore"):
                for k in cu:
                    cover = np.where(want > 0, np.minimum(cover, avail[k] / (qt[u][k] * want)), cover)
            avail[cu] = avail[cu] - qt[u][cu] * want * cover
            got = want * cover
            if record and u == "hw:chips":
                startsT[t] = got
            by_age[u][0] = np.where(now, by_age[u][0] + got, by_age[u][0])
            built[u] = np.where(now, built[u] + got, built[u])
            at = t + lead[u]
            pipe[u][at, rows] = np.where(now, pipe[u][at, rows], pipe[u][at, rows] + got)
            short = np.where((cover < 1 - 1e-12) & (built[u] < powered / m_t), cu[np.argmin(avail[cu], axis=0)], short)
        if idle != "banked" and t + 1 < T:
            avail = np.minimum(avail, np.maximum(Xb3[t + 1], X) if idle == "deferred" else Xb3[t + 1])
        X = avail
        bindT[t] = short

    out = dict(
        P_W=PW.T,
        P_site=Psite.T,
        P_src=Psrc.T,
        dP=dP.T,
        gate=gT.T,
        src={k: v.T for k, v in srcT.items()},
        dark=darkT.T,
        hw={u.split(":")[1]: v.T for u, v in hwl.items()},
    )
    out["X"] = {j: X3[:, col[j]].T for j in inputs}
    out["bind"] = np.array(inputs + ["gate"])[bindT.T]
    out["need"] = {j: floor[j] for j in tracked} if floor_given else {j: need3[:, col[j]].T for j in tracked}  # as west._sites
    out["ordered"] = {j: ordered3[:, col[j]].T for j in inputs}
    if record:
        out["starts"] = startsT.T
    if fab_on:
        out["tool_short"] = shortT.T
    out["short"] = {j: short3[:, col[j]].T for j in inputs}
    out["node_loss"] = {j: nl3[:, col[j]].T for j in inputs}
    out["P_compute"], out["P_storage"] = out["P_site"], out["P_src"]
    out["stage"] = {j: next("site" if u == "site" else u.split(":")[1] if u in layers else "power" for u in uses if j in uses[u]) for j in inputs}
    eta, pW = V(P["west.eta_W"])[:, None], V(P["west.p_W"])[:, None]
    if hardware:
        n_w = hwT.T * eta / pW
    else:
        n_w = ((1 + V(P["west.chip_margin"]))[:, None] if mpath is None else mpath.T) * out["P_W"] * eta / pW if base is None else base["N_W"]
    out["N_W"] = n_w
    out["C"] = np.minimum(n_w * pW, out["P_W"] * eta)
    out["B_W"] = n_w - out["C"] / pW
    out["_growth"], out["_cap"], out["_china"], out["_P"], out["_flags"] = growth, capT, chinaT, P0, west_flags(cfg)
    return _used(out, P, cfg, base, N)
