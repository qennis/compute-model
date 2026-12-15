"""The delay layer: scenarios are texts of the bill paired with retaliation texts; outcomes are months of delay over time.

delay(t) = t - t', where baseline compute at t' equals scenario compute at t: how far behind its own no-policy path a side is.
The relative delay is China's delay less the West's. Everything is a time series by quarter since the cut; claims are
P(relative delay > X months) over a grid of X and t, per structural variant, never averaged across variants.
"""

import numpy as np
import pandas as pd

from . import bseries, cert, china, ties, verdicts, west
from .core import derived, ranged, sample, sampling_args, values
from .scenarios import lever_items, pmap, variant_cfg

CAP_Q = 80.0  # a delay is reported up to 20 years; beyond that the scenario path is far below anything the baseline shows
QS = (0.05, 0.25, 0.5, 0.75, 0.95)
# Installed compute is the headline; compute in use is beside it under both readings of China's use share
# (rising to conv.use_share_end, or flat), which are co-headlines and come from the same runs.
MEASURES = ("installed", "used_trend", "used_flat")
HEAD = "installed"


def _level(run, m):
    """The compute path of a run under a measure (a run without compute in use, or the West's one reading, falls back)."""
    for key in {"installed": ("C",), "used_trend": ("C_used_trend", "C_used", "C"), "used_flat": ("C_used_flat", "C_used", "C")}[m]:
        if key in run:
            return run[key]


def specs(cfg):
    """(allied name -> c_A, retaliation name -> c_Z, labels) from the config's phase2 block, with `base` inheritance resolved."""
    out, labels = [], {}
    for kind in ("allied", "retaliation"):
        raw, done = cfg["phase2"][kind], {}

        def resolve(name):
            if name not in done:  # noqa: B023
                d = dict(raw[name])  # noqa: B023
                labels[name] = d.pop("label", name)
                done[name] = {**(resolve(d.pop("base")) if "base" in d else {}), **d}  # noqa: B023
            return done[name]  # noqa: B023

        out.append({name: resolve(name) for name in raw})
    for name, _r, a, s in cert_pairs(cfg):  # the certification report's scenarios (D195)
        if name not in out[0]:
            out[0][name] = {**out[0][a], "cert_scenario": s}
            labels[name] = f"{labels[a]}; certification {s}"
    return out[0], out[1], labels


def cert_default(cfg):
    """The certification scenario every ally has under the config (model.cert_scenario), or None where the allies differ."""
    m = cert.setting(cfg)
    return m["NL"] if m["NL"] == m["JP"] and m["rest"] in ("as_NL", m["NL"]) else None


def cert_label(cfg):
    """The cert column of a row run under the config's own setting: its scenario, or the mapping where the allies differ."""
    m = cert.setting(cfg)
    return cert_default(cfg) or f"NL {m['NL']}, JP {m['JP']}, rest {m['rest']}"


def cert_pairs(cfg):
    """The block's cert_report (D195): each of its pairs under each certification scenario it lists other than
    the config's own (whose rows are the pair itself, run under model.cert_scenario): [(allied~scenario, retaliation, allied,
    scenario)]. The scenario is reported side by side, never drawn: allied~scenario is the pair's allied text with its own key
    cert_scenario (model/cert.py), on the same draws."""
    cr = cfg["phase2"].get("cert_report")
    if not cr:
        return []
    own = cert_default(cfg)
    return [(f"{a}~{s}", r, a, s) for a, r in (tuple(x) for x in cr["pairs"]) for s in cr["scenarios"] if s != own]


# The co-headline in relative compute (D237). The months of delay convert each side's proportional loss at its own baseline
# growth rate, so their sign can differ from the change in China's compute relative to the West's, and the growth rows (conv.chip_growth_q, west.perf_growth_q, ...) scale the months without
# touching the loss. REL_COMPUTE is 100 x (1 - (C_Z^S / C_Z^0) / (C_W^S / C_W^0)) on installed compute: the percent by which the
# bill lowers China's compute relative to the West's (positive: China loses more), from the same draws as the months.
REL_COMPUTE = "relative_compute_pct"


def add_relative_compute(stack):
    """Adds REL_COMPUTE to every pair of a stack that has d_china and d_west (in place; returns the stack)."""
    for ser in stack.values():
        if "d_china" in ser and "d_west" in ser:
            ser[REL_COMPUTE] = 100.0 * (1.0 - np.exp(ser["d_china"] - ser["d_west"]))
    return stack


def sign_disagreement(ser, tol=0.0):
    """By quarter since the cut: the share of draws in which the relative delay on installed compute and REL_COMPUTE point opposite
    ways (one above +tol, the other below -tol). Draws where either is within tol of 0 count as agreeing."""
    rel, rc = ser[f"relative_{HEAD}"], ser[REL_COMPUTE]
    return ((ties.gt(rel, 0, tol) & ties.lt(rc, 0, tol)) | (ties.lt(rel, 0, tol) & ties.gt(rc, 0, tol))).mean(axis=0)


def west_perf(x, perf, cfg):
    """The West's compute path from its level path x (by quarter; a batch is draws x quarters) and compute per watt `perf`
    (1.0 without model.west_perf_growth). west_perf (flag): fleet (variant west_perf_fleet; also an absent key): the whole fleet's
    compute per watt grows, x x perf. embodied (variant west_perf_embodied): each quarter's net additions carry that quarter's compute
    per watt and keep it (the t=0 fleet at perf[0]; a fall in the level takes nothing back), so a delay in building loses the newest
    hardware's gain too; a dip and recovery is booked twice (FE10-1). embodied2 (the config's setting, D309; D356): vintage accounting
    on the running peak of the level. Each quarter's rise ABOVE the running peak enters at that quarter's compute per watt; a fall
    below the peak idles the stack pro rata across vintages (the level is energised power, and a shortfall in it idles sites with no
    regard to the vintage of the chips in them), so compute = x / peak x (the peak stack's embodied compute); a recovery up to the
    prior peak restores the idled vintages at their own perf, and only growth above the peak is new hardware at the current perf.
    Under a non-decreasing level it is embodied exactly; with a constant perf it is fleet; a dip back to the same level ends at the
    compute of no dip. Row by row, so a batch equals its draws one at a time."""
    if cfg["model"].get("west_core", "buildout") == "stockflow":  # D-RS-C2-01: the core's H100e carry each cohort's compute
        return x
    mode = cfg["model"].get("west_perf", "fleet")
    if mode not in ("embodied", "embodied2") or np.ndim(perf) == 0:
        return x * perf
    perf = np.broadcast_to(perf, np.shape(x))
    if mode == "embodied":
        inc = np.concatenate((x[..., :1] * perf[..., :1], np.maximum(np.diff(x, axis=-1), 0.0) * perf[..., 1:]), axis=-1)
        return np.cumsum(inc, axis=-1)
    x = np.asarray(x, dtype=float)
    peak = np.maximum.accumulate(x, axis=-1)
    inc = np.concatenate((peak[..., :1] * perf[..., :1], np.diff(peak, axis=-1) * perf[..., 1:]), axis=-1)
    stock = np.cumsum(inc, axis=-1)  # the embodied compute of every vintage built up to the running peak
    use = np.divide(x, peak, out=np.zeros_like(x), where=peak > 0)  # the share of the peak stack energised (1.0 exactly at the peak)
    return use * stock


def lag_basis(cfg):
    """model.lag_basis (D274): the basis `lag` dates a level on. level (the default when the key is absent; variant
    lag_basis_level): the baseline path itself. falls_out (the config's setting): see falls_out."""
    return cfg["model"].get("lag_basis", "level")


LAG_RULES = ("lagfix06", "lagfix02")


def lag_rule(cfg):
    """model.lag_rule (D-RS-LAGFIX-06c): the delay lookup `lag` uses. lagfix06 (the config's setting, and the code's reading of an
    absent key): D-RS-LAGFIX-06 / -06a / -06b / -06d. lagfix02 (variant lag_rule_lagfix02; pins pre_0a0b and pre_lagfix06): the
    earlier rule, D-RS-LAGFIX-01 + -02 (a below level on a non-decreasing reference read from x0[0]; no pause cap)."""
    rule = cfg["model"].get("lag_rule", "lagfix06")
    assert rule in LAG_RULES, rule
    return rule


def falls_out(x0, first=1e-3):
    """lag_basis falls_out (D274): the offset, by quarter, that takes the falls out of a log baseline path x0 (None
    where it never falls). A quarter in which the baseline falls (a drop in its own level that hits both arms alike: the drawn
    remote-access rule removing part of the leased pool, the licensed cap) is carried at the baseline's last rise before it (1e-3 a
    quarter where none came before), so the offset is the running sum of (that rise - the fall). Both paths are shifted by it, so the
    scenario keeps its ratio to the baseline at every quarter and the levels are dated on a path that never falls: a one-quarter fall
    in the baseline does not read as months of delay. A running maximum would not do it: a scenario just below a baseline that
    has fallen is still dated before the fall. Without falls the paths are unchanged, bit for bit. first: the rise carried for a fall
    before any rise (1e-3 by default; lag passes the slice's g_back, D-RS-LAGFIX-02)."""
    inc = np.diff(x0)
    if not (inc < 0).any():
        return None
    adj, last = np.zeros(len(x0)), first
    for k in range(1, len(x0)):
        d = inc[k - 1]
        if d < 0:
            adj[k] = last - d
        elif d > 0:
            last = d
    return np.cumsum(adj)


def lag(cs, c0, basis="level", rule="lagfix06"):
    """Quarters by which the path `cs` trails the baseline path `c0`, by quarter: t - t' with c0(t') = cs(t).

    t' is the baseline date nearest to t at that level: walking back from t where the scenario is below the baseline, forward
    where it is above, with the paths log-linear between quarters. So no cut is no delay, whatever the baseline's shape. A level
    the baseline never showed back to its start is dated before the start with the baseline's average growth (the larger of
    its first year's and the whole run's), and one above its end with its last year's. Returns (delay, True where the level
    is below everything the baseline showed up to t: censored). basis (model.lag_basis, lag_basis(cfg)): level, the paths as
    they are; falls_out, both shifted by falls_out(the baseline) first.
    D-RS-LAGFIX-01 (D-RS-FIGSG-03 / -03a): the backward search reads the baseline's running max M, so a dip in the baseline is
    not dated as delay; a level below M's start is dated from the baseline's start at the back growth rate, tp = (x - M[0]) /
    g_back, censored (D-RS-LAGFIX-06 (i) with fix B, D-RS-RCREG-02: continuous where the level crosses x0[0]; for every baseline). D-RS-LAGFIX-06a / -06d: where the level is below the baseline and the four
    quarters up to t hold a pause the baseline recovers from (a quarter in which it grew less than half of both its whole-run
    average g_avg and its growth over the next four quarters, -06b), the delay is at most the level gap / g_avg (a small gap read
    horizontally across a near-flat quarter is not most of a quarter's delay). rule (model.lag_rule, lag_rule(cfg)): lagfix06
    as above; lagfix02 the earlier rule (a below level on a reference non-decreasing on [0, t] read as (x - x0[0]) / g_back; no cap)."""
    assert rule in LAG_RULES, rule
    new = rule == "lagfix06"
    n = len(c0)
    x0, xs = np.log(np.maximum(c0, 1e-300)), np.log(np.maximum(cs, 1e-300))
    moved = np.abs(xs - x0) > 1e-12
    # D-RS-LAGFIX-02: a fall before any rise is carried at the slice's g_back (the expression below, on the unshifted path)
    off = falls_out(x0, max((x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / (n - 1), 1e-3)) if basis == "falls_out" else None
    if off is not None:
        x0, xs = x0 + off, xs + off
    g_back = max((x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / (n - 1), 1e-3)
    g_fwd = max((x0[-1] - x0[-5]) / 4.0, 1e-3)
    g_avg = max((x0[-1] - x0[0]) / (n - 1), 1e-3)  # D-RS-LAGFIX-06a: the whole-run average growth
    k = np.arange(1, n)  # D-RS-LAGFIX-06b: near-flat quarters k, pauses the reference
    m = np.minimum(k + 4, n - 1)  # recovers from (below half of g_avg and of its next <= 4 quarters' growth)
    with np.errstate(all="ignore"):
        g_next = (x0[m] - x0[k]) / (m - k)
        flat = np.r_[False, (x0[1:] - x0[:-1] < 0.5 * np.minimum(g_avg, g_next)) & (k < n - 1)]
    M = np.maximum.accumulate(x0)  # D-RS-LAGFIX-01: the lag search runs on the running max
    out, below = np.zeros(n), np.zeros(n, bool)
    for t in np.flatnonzero(moved):
        x = xs[t]
        if x < x0[t]:
            hit = np.flatnonzero(M[:t] <= x)  # the last earlier quarter whose running max is at or below the level
            if hit.size:
                s = hit[-1]
                tp = s + (x - M[s]) / (M[s + 1] - M[s])
            elif not new and np.all(np.diff(x0[: t + 1]) >= 0):  # lagfix02: extrapolated from x0[0]
                tp, below[t] = (x - x0[0]) / g_back, True
            elif new:  # D-RS-RCREG-02 (LAGFIX-06 (i) fix B): read from the reference's start, continuous at x0[0]
                tp, below[t] = (x - M[0]) / g_back, True
            else:  # lagfix02 on a non-monotone reference: the gap at t read at g_back
                tp, below[t] = t - (x0[t] - x) / g_back, True
        else:
            hit = np.flatnonzero(x0[t + 1 :] >= x)
            if hit.size:
                s = t + 1 + hit[0]
                tp = s - (x0[s] - x) / (x0[s] - x0[s - 1])
            else:
                tp = n - 1 + (x - x0[-1]) / g_fwd
        out[t] = t - tp
        if new and x < x0[t] and flat[max(1, t - 3) : t + 1].any():  # D-RS-LAGFIX-06d: a pause in the four quarters up to t
            out[t] = min(out[t], (x0[t] - x) / g_avg)
    return np.clip(out, -CAP_Q, CAP_Q), below


def lag_approx(cs, c0):
    """The check: -ln(cs / c0) / g, with g the baseline's log growth over the trailing four quarters (the first year's before that)."""
    x0 = np.log(np.maximum(c0, 1e-300))
    g = np.concatenate((np.full(4, (x0[4] - x0[0]) / 4.0), (x0[4:] - x0[:-4]) / 4.0))
    return np.clip(-(np.log(np.maximum(cs, 1e-300)) - x0) / np.maximum(g, 1e-6), -CAP_Q, CAP_Q)


def run_pairs(p, cfg, grid, pairs, extra=None):
    """Baselines and one run per allied text and per retaliation level among `pairs` ([allied, retaliation]).
    `extra` adds allied cuts by name (one-item-off runs). A text's sunset is passed to the retaliation it is paired with."""
    allied, retaliation, _ = specs(cfg)
    allied = {**allied, **(extra or {})}
    base_z, base_w = china.simulate(p, cfg, grid), west.simulate(p, cfg, grid)
    cz, cw = {}, {}
    for a, r in pairs:
        if a not in cz:
            cz[a] = china.simulate(p, cfg, grid, allied[a], base=base_z)
        key = (r, bool(allied[a].get("sunset", cfg["model"].get("sunset"))))
        if key not in cw:
            c_z = retaliation[r]
            cw[key] = west.simulate(p, cfg, grid, {**c_z, "sunset": key[1]}, base=base_w) if any(k not in ("sunset",) for k in c_z) else base_w
    return base_z, base_w, cz, cw


def stock_all_names(cfg, pairs):
    """model.report_stock_all (D172): the allied texts whose all-chips series are reported beside the frontier-usable headline.
    headline (the config's setting): those in the block's report.headline pairs; all: every pair's; none (the default when the key
    is absent): no extra series. Empty where the stock already counts every chip (stock_def all)."""
    mode = cfg["model"].get("report_stock_all", "none")
    if mode == "none" or cfg["model"].get("stock_def", "all") == "all":
        return set()
    if mode == "all":
        return {a for a, _ in pairs}
    head = {a for a, _ in (tuple(x) for x in cfg["phase2"].get("report", {}).get("headline", []))}
    return head | {a for a, _, b, _ in cert_pairs(cfg) if b in head}  # and those texts under each certification scenario


def series(p, cfg, grid, pairs, extra=None, stock_all=False):
    """(allied, retaliation) -> series name -> array by quarter since the cut (0..K). Delays are in months.

    For each measure (installed: the headline; used_trend and used_flat: compute in use under the two readings of China's use
    share): delay_china, delay_west, relative; for the installed measure also the approximation of the relative delay, the log
    ratios (d_china, d_west) and whether China's level is below the baseline's start (censored).
    stock_all (the ensemble passes it): for the texts stock_all_names gives, China's delay and the relative delay on the
    all-chips installed stock as well (delay_china_installed_all, relative_installed_all): the same draw run again with stock_def all
    (the variant stock_all), against its own all-chips baseline and the same West runs. Every other series is the one without them."""
    p = derived(p, cfg)  # the fold's rows as both blocks read them, so the events recorded below are the ones run
    base_z, base_w, cz, cw = run_pairs(p, cfg, grid, pairs, extra)
    names_all = stock_all_names(cfg, pairs) if stock_all else set()
    if names_all:
        allied_all, _, _ = specs(cfg)
        allied_all = {**allied_all, **(extra or {})}
        cfg_all = dict(cfg, model=dict(cfg["model"], stock_def="all"))
        base_all = china.simulate(p, cfg_all, grid)
        z_all = {a: china.simulate(p, cfg_all, grid, allied_all[a], base=base_all) for a in dict.fromkeys(a for a, _ in pairs if a in names_all)}
    allied, _, _ = specs(cfg)
    allied = {**allied, **(extra or {})}
    qs = grid.quarter_steps
    cut = grid.cut_step(p) // grid.spq
    K = len(qs) - 1 - int(round(ranged_cut_high(cfg)))
    sl = slice(cut, cut + K + 1)
    perf = (1 + p["west.perf_growth_q"]) ** np.arange(len(qs)) if cfg["model"].get("west_perf_growth") else 1.0
    basis, rule = lag_basis(cfg), lag_rule(cfg)
    out = {}
    for a, r in pairs:
        z, w = cz[a], cw[(r, bool(allied[a].get("sunset", cfg["model"].get("sunset"))))]
        row = {}
        for m in MEASURES:
            zs, z0, ws, w0 = _level(z, m)[qs], _level(base_z, m)[qs], west_perf(_level(w, m)[qs], perf, cfg), west_perf(_level(base_w, m)[qs], perf, cfg)
            dz, below = lag(zs, z0, basis, rule)
            dw, _ = lag(ws, w0, basis, rule)
            row[f"delay_china_{m}"], row[f"delay_west_{m}"], row[f"relative_{m}"] = 3 * dz[sl], 3 * dw[sl], 3 * (dz - dw)[sl]
            if m == HEAD and a in names_all:  # the all-chips stock beside the frontier-usable one
                dz_all, _ = lag(_level(z_all[a], m)[qs], _level(base_all, m)[qs], basis, rule)
                row[f"delay_china_{m}_all"], row[f"relative_{m}_all"] = 3 * dz_all[sl], 3 * (dz_all - dw)[sl]
            if m == HEAD:
                row["relative_approx"] = 3 * (lag_approx(zs, z0) - lag_approx(ws, w0))[sl]
                row["censored"] = below[sl].astype(float)
                row["d_china"] = np.log(np.maximum(zs, 1e-9 * z0) / z0)[sl]
                row["d_west"] = np.log(np.maximum(ws, 1e-9 * w0) / w0)[sl]
        if "rest" in z:  # model.fleet_split: the rest of China's fleet, and the AI subfleet's gap that no channel filled
            row["rest_loss"], row["rest_loss_cut"] = 1 - z["rest"][qs][sl], 1 - z["rest_even"][qs][sl]
            for g, x in z["realloc"]["short"].items():
                row[f"short_{g}"] = x[qs][sl]
            for g in ("litho", "etch"):
                row[f"moved_{g}"], row[f"near_used_{g}"] = z["realloc"]["moved"][g][qs][sl], z["realloc"]["near_used"][g][qs][sl]
            row["bind_hbm"] = np.array([cfg["china"]["groups"][z["bind"][t]]["chain"] == "hbm" for t in qs])[sl].astype(float)
            if "fade" in z:  # the scanner fade's output loss on the AI subfleet and on the rest
                row["fade_loss_ai"], row["fade_loss_rest"] = 1 - z["fade"]["ai"][qs][sl], 1 - z["fade"]["rest"][qs][sl]
        out[a, r] = row
    info = dict(
        china_power_bound=bool(base_z["power_bound"].any()),
        china_power_bound_cut=bool(cz[cfg["phase2"]["headline"]]["power_bound"].any()) if cfg["phase2"]["headline"] in cz else False,
        regime="hbm" if cfg["china"]["groups"][base_z["bind"][grid.cut_step(p)]]["chain"] == "hbm" else base_z["bind"][grid.cut_step(p)],
        mem_fitted_share=float(np.sum(base_z["mem_fitted"]) / max(np.sum(base_z["chip_rate"]), 1e-12)),
    )
    info["licensed_fill"] = bool(base_z.get("licensed_fill", False))  # the state of licensed imports in this draw
    info["brick_possible"] = bool(p.get("brick.u", 1.0) < p.get("brick.possible", 0.0))
    info["fold"] = bool(p.get("fold.u", 1.0) < p.get("fold.prob", 0.0))
    for L in ("NL", "JP"):  # whether each ally eases following a US fold, or alone
        for k in ("follow", "solo"):
            info[f"{k}_{L}"] = bool(p.get(f"allyfold.{L}.{k}_u", 1.0) < p.get(f"allyfold.{L}.{k}_prob", 0.0))
    info["reimpose"] = bool(p.get("allyfold.reimpose_u", 1.0) < p.get("allyfold.reimpose_prob", 0.0))
    if "allyfold.NL.solo_prob_fold" in p:  # the Dutch solo fold drawn jointly with the US fold (D146)
        info["solo_NL_joint"] = bool(p["allyfold.NL.solo_u"] < (p["allyfold.NL.solo_prob_fold"] if info["fold"] else p["allyfold.NL.solo_prob"]))
    for k, x in base_z.get("nonfab", {}).items():  # each stream of non-fab compute as a share of what China adds in 2027 and 2030
        total = base_z["made"] + base_z["inflow"]
        for year in (2027, 2030):
            sel = np.floor(grid.year) == year
            info[f"nonfab_{k}_{year}"] = float(x[sel].sum() / max(total[sel].sum(), 1e-12))
    for (r, _), w in cw.items():  # which stage of the West binds under each retaliation level
        info.setdefault(f"west_stage|{r}", west_stage(w, base_w, grid.cut_step(p)))
    return out, info


def west_stage(w, base_w, cut):
    """The stage that holds Western compute back under a retaliation: the stage of the input that binds most often after the
    cut in the quarters where compute is more than 0.1% below the baseline. `none`: it never is. `gate`: it is, but no
    input is short in those quarters (the loss is being caught up)."""
    if w is base_w or "stage" not in w:
        return "none"
    low = np.flatnonzero(w["C"][cut:] < base_w["C"][cut:] * 0.999) + cut
    if not low.size:
        return "none"
    names = [w["bind"][t] for t in low if w["bind"][t] != "gate"]
    if not names:
        return "gate"
    stages = [w["stage"].get(j, j) for j in names]
    return max(dict.fromkeys(stages), key=stages.count)  # ties: the stage that binds first (FIX-001)


_CUT_HIGH: dict[str, float] = {}
_TABLE_CUT_HIGH: dict[tuple, float] = {}  # per process: the config's own table's value, by (params dirs, cut_start_q override)


def ranged_cut_high(cfg):
    """The latest quarter in which the cuts can begin (the high end of scenario.cut_start_q), so every draw has the same K: the value
    ensemble() (or another entry point) set in this process, else, in a process where none was (a pool worker), the config's own
    table's (D-RS-PF206-01: so a config that fixes the row reads its own value)."""
    return _CUT_HIGH["v"] if "v" in _CUT_HIGH else table_cut_high(cfg)


def table_cut_high(cfg):
    """The high end of scenario.cut_start_q in the config's table (its params_dir with its override of the row; the central where the
    row has no range), as ensemble() reads it from the table it is given. Cached per process."""
    from pathlib import Path

    from .core import apply_overrides, load_params

    row = "scenario.cut_start_q"
    root = Path(__file__).resolve().parents[1]
    d = cfg.get("params_dir", "params")
    dirs = tuple(str(x if Path(x).is_absolute() or Path(x).is_dir() else root / x) for x in ([d] if isinstance(d, (str, Path)) else d))
    ov = {k: v for k, v in (cfg.get("overrides") or {}).items() if k == row}
    key = (dirs, repr(ov))
    if key not in _TABLE_CUT_HIGH:
        t = apply_overrides(load_params(list(dirs)), ov).loc[[row]]
        _TABLE_CUT_HIGH[key] = ranged(t).get(row, (0, 0, float(t.value_central[row])))[2]
    return _TABLE_CUT_HIGH[key]


def all_pairs(cfg):
    """Every pair the block's report names, each once, plus the certification report's pairs beside the headline."""
    seen = []
    for group in cfg["phase2"]["report"].values():
        seen += [tuple(x) for x in group if tuple(x) not in seen]
    if "headline" in cfg["phase2"]["report"]:  # the certification report beside the headline (a chain's or a test's own report has none)
        seen += [(a, r) for a, r, _, _ in cert_pairs(cfg) if (a, r) not in seen]
    return seen


# --- ensemble --------------------------------------------------------------------------------------


def _point(args):
    from .scenarios import _CONTEXT

    table, cfg, grid, params, pairs = _CONTEXT
    return series(values(table, dict(zip(params, args))), cfg, grid, pairs, stock_all=True)


def ensemble(table, cfg, grid, keep=None):
    """Every reported pair on joint draws of every ranged parameter (common random numbers).
    Returns (names, X, stack: pair -> series -> draws x quarters, info rows). keep (series names, bseries.kept): only those series
    in the stack (a caller that reads a few of them: the stack of every series grows with the draws, docs/perf/PERF_LOG.md)."""
    ec = cfg["stochastic"]
    _CUT_HIGH["v"] = ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    params, X = sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))
    pairs = all_pairs(cfg)
    if bseries.enabled():  # the batch layer: blocks of draws at once (the same numbers; MATCH_BATCH=0 runs the loop below)
        stack, info = bseries.ensemble_stack(table, cfg, grid, params, X, pairs, keep)
        return params, X, stack, info
    res = pmap(_point, X, (table, cfg, grid, params, pairs), cfg["morris"].get("workers"))
    stack = {pair: {s: np.array([r[0][pair][s] for r in res]) for s in res[0][0][pair] if bseries.kept(s, keep)} for pair in pairs}
    return params, X, stack, pd.DataFrame([r[1] for r in res])


def bands(stack, labels, tol=0.0):
    """Quantile bands of every delay series by pair and quarter since the cut, with the slope over the trailing year
    (months of delay added per year) and the shares of draws censored or with a flat scenario path."""
    rows = []
    for (a, r), ser in stack.items():
        k = np.arange(next(iter(ser.values())).shape[1])
        for name, x in ser.items():
            if name in ("censored",):
                continue
            q = np.quantile(x, QS, axis=0)
            row = dict(allied=a, retaliation=r, series=name, q_since_cut=k, p05=q[0], p25=q[1], p50=q[2], p75=q[3], p95=q[4], mean=x.mean(axis=0))
            if name.startswith(("delay", "relative_u", "relative_i")):  # every delay series but the approximation
                slope = np.full_like(x, np.nan)
                slope[:, 4:] = x[:, 4:] - x[:, :-4]  # months added over the trailing year
                row.update(
                    slope_p05=np.nanquantile(slope, 0.05, axis=0),
                    slope_p50=np.nanquantile(slope, 0.5, axis=0),
                    slope_p95=np.nanquantile(slope, 0.95, axis=0),
                    share_unbounded=ties.ge(slope, 11.0, tol).mean(axis=0),
                )  # a year of delay added per year: the path is flat or falling
            if name == f"delay_china_{HEAD}":
                row["share_censored"] = ser["censored"].mean(axis=0)
            rows.append(pd.DataFrame(row))
    return pd.concat(rows, ignore_index=True)


def exceedance(stack, months, tol=0.0):
    """P(delay > X months) by pair, measure, series, X and quarter since the cut."""
    rows = []
    for (a, r), ser in stack.items():
        for name in [f"{s}_{m}" for m in MEASURES for s in ("relative", "delay_china", "delay_west")]:
            x = ser[name]
            for m in months:
                rows.append(
                    pd.DataFrame(dict(allied=a, retaliation=r, series=name, months=m, q_since_cut=np.arange(x.shape[1]), share=ties.gt(x, m, tol).mean(axis=0)))
                )
    return pd.concat(rows, ignore_index=True)


def paired(stack, a, b, series_name, months, label, tol=0.0):
    """Paired difference a - b of one series (same draws): bands and P(difference > X), P(difference < -X) by quarter."""
    d = stack[a][series_name] - stack[b][series_name]
    q = np.quantile(d, QS, axis=0)
    k = np.arange(d.shape[1])
    band = pd.DataFrame(dict(comparison=label, series=series_name, q_since_cut=k, p05=q[0], p25=q[1], p50=q[2], p75=q[3], p95=q[4], mean=d.mean(axis=0)))
    ex = pd.concat(
        [
            pd.DataFrame(
                dict(
                    comparison=label,
                    series=series_name,
                    months=m,
                    q_since_cut=k,
                    share_above=ties.gt(d, m, tol).mean(axis=0),
                    share_below=ties.lt(d, -m, tol).mean(axis=0),
                )
            )
            for m in months
        ],
        ignore_index=True,
    )
    return band, ex, d


def divergence(stack, cfg):
    """Where the exact relative delay and its approximation part: by pair and quarter, the median and 95th percentile of
    |exact - approximation| in months and the share of draws in which they differ by more than three months."""
    rows = []
    for (a, r), ser in stack.items():
        gap = np.abs(ser[f"relative_{HEAD}"] - ser["relative_approx"])
        rows.append(
            pd.DataFrame(
                dict(
                    allied=a,
                    retaliation=r,
                    q_since_cut=np.arange(gap.shape[1]),
                    median_gap=np.median(gap, axis=0),
                    p95_gap=np.quantile(gap, 0.95, axis=0),
                    share_over_3_months=ties.gt(gap, 3, ties.tol(cfg)).mean(axis=0),
                )
            )
        )
    return pd.concat(rows, ignore_index=True)


# --- Japanese inputs: one item off -------------------------------------------------------------------


def _attribution_point(args):
    from .scenarios import _CONTEXT

    table, cfg, grid, params, items = _CONTEXT
    p = values(table, dict(zip(params, args)))
    head = cfg["phase2"]["headline"]
    allied, _, _ = specs(cfg)
    extra = {f"off {key}": {**allied[head], f"off:{key}": True} for key in items}
    out, _ = series(p, cfg, grid, [(head, "R0")] + [(name, "R0") for name in extra], extra)
    return {(key, m): out[head, "R0"][f"delay_china_{m}"] - out[f"off {key}", "R0"][f"delay_china_{m}"] for key in items for m in MEASURES}


def attribution(table, cfg, grid, lever="JP"):
    """What each item on a lever carries: China's delay under the headline less the same with that one item left out of the cut,
    by quarter since the cut (months; median and band over draws). Items do not add up: they share stocks and bottlenecks."""
    ec = cfg["stochastic"]
    items = dict(lever_items(values(table), cfg, lever))
    params, X = sample(table, cfg["phase2"]["attribution_draws"], ec["seed"], *sampling_args(cfg))
    if bseries.enabled():
        arrays = bseries.attribution_points(table, cfg, grid, params, X, items)
    else:
        res = pmap(_attribution_point, X, (table, cfg, grid, params, list(items)), cfg["morris"].get("workers"))
        arrays = {(key, m): np.array([r[key, m] for r in res]) for key in items for m in MEASURES}
    rows = []
    for key, label in items.items():
        for m in MEASURES:
            x = arrays[key, m]
            q = np.quantile(x, QS, axis=0)
            rows.append(
                pd.DataFrame(
                    dict(
                        lever=lever,
                        item=label,
                        measure=m,
                        q_since_cut=np.arange(x.shape[1]),
                        p05=q[0],
                        p25=q[1],
                        p50=q[2],
                        p75=q[3],
                        p95=q[4],
                        mean=x.mean(axis=0),
                        share_over_1_month=ties.gt(x, 1, ties.tol(cfg)).mean(axis=0),
                    )
                )
            )
    return pd.concat(rows, ignore_index=True)


# --- robustness: size claims per structural variant -----------------------------------------------------


def _robust_point(x):
    from .scenarios import _CONTEXT

    table, cfg, grid, params, variants, pairs, ks = _CONTEXT
    x, x_uniform = x if isinstance(x, tuple) else (x, x)  # a spec under model.draws uniform (draws_uniform) reads the uniform draw
    p, p_uniform = values(table, dict(zip(params, x))), values(table, dict(zip(params, x_uniform)))
    rows = []
    for b, s in variants:
        c = variant_cfg(cfg, s, b)
        out, info = series(p_uniform if c["model"].get("draws") == "uniform" else p, c, grid, pairs)
        row = dict(bottleneck_mode=b, spec=s, china_power_bound=info["china_power_bound"], regime=info["regime"])
        for (a, r), ser in out.items():
            for m in MEASURES:
                for k in ks:
                    row[f"{a}|{r}|{m}|{k}"] = float(ser[f"relative_{m}"][k])
        rows.append(row)
    return rows


CLAIM_BLOCK = 256  # claims whose shares robustness computes at a time


def robustness(table, cfg, grid, joined=True):
    """Share of draws in which each size claim holds, per structural variant, on the same draws.

    Claims: the relative delay (each measure) exceeds X months at k quarters after the cut, for each pair in
    phase2.robust_pairs; the Japan question: the headline (Japan adopts) less Japan imposed differs by more than X months
    either way; and the Dutch lever against the Japanese one (what each carries: the headline less the headline without it).
    Verdict (model.verdicts.rule): robust if the share is >= robust_share under every variant.

    Returns (shares, the draws joined to their parameters); joined=False returns (shares, draws, X, params) instead, the table before
    the join (model.run.write_robust_draws writes the joined table from it without holding it twice)."""
    rc, ec, pc = cfg["robustness"], cfg["stochastic"], cfg["phase2"]
    _CUT_HIGH["v"] = ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    variants = [(b, s) for b in rc["bottleneck_modes"] for s in pc["specs"]]
    pairs, ks = [tuple(x) for x in pc["robust_pairs"]], pc["claim_quarters"]
    params, X = sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))
    # every spec reads the base's draws, so a spec that ties or draws rows another way (model.tc_depth_draw) would read the wrong
    # ones (FIX-051)
    odd = [
        s
        for _, s in variants
        if sampling_args(variant_cfg(cfg, s))[4:] != sampling_args(cfg)[4:] or sampling_args(variant_cfg(cfg, s))[0] not in (sampling_args(cfg)[0], "uniform")
    ]  # another family rule (draws_uniform is allowed)
    assert not odd, f"robustness specs whose draws differ from the base's (model.tc_depth_draw, model.cut_start_draw): {sorted(set(odd))}"
    points, X_u = list(X), None
    if any(variant_cfg(cfg, s)["model"].get("draws") == "uniform" for _, s in variants):  # the same draws, read uniform
        uni = variant_cfg(cfg, next(s for _, s in variants if variant_cfg(cfg, s)["model"].get("draws") == "uniform"))
        _, X_u = sample(table, ec["draws"], ec["seed"], *sampling_args(uni))
        points = list(zip(X, X_u))
    if bseries.enabled():  # blocks of draws, every variant in each block; the same frame as the loop below
        draws = bseries.robust_draws(table, cfg, grid, params, X, X_u, variants, pairs, ks)
    else:
        res = pmap(_robust_point, points, (table, cfg, grid, params, variants, pairs, ks), cfg["morris"].get("workers"))
        draws = pd.DataFrame([dict(draw=i, **row) for i, rows in enumerate(res) for row in rows])
    # The share of each claim per variant: groupby's mean, a column at a time, so in blocks of claims (the mean casts its block to
    # floats: ~8 GB at once for the canonical run's 2,205 claims x 441,000 rows)
    held = dict(claims(lambda col: draws[col], pairs, ks, pc, ties.tol(cfg)))
    names, parts = list(held), []
    for i in range(0, max(len(names), 1), CLAIM_BLOCK):
        part = pd.DataFrame({k: held[k] for k in names[i : i + CLAIM_BLOCK]}, index=draws.index)
        part.insert(0, "spec", draws["spec"])
        part.insert(0, "bottleneck_mode", draws["bottleneck_mode"])
        parts.append(part.groupby(["bottleneck_mode", "spec"], sort=False).mean())
        del part
    del held
    long = _shares_long(pd.concat(parts, axis=1).T.rename_axis("claim"), rc, len(X))
    if not joined:
        return long, draws, X, params
    return long, draws.join(pd.DataFrame(X, columns=params), on="draw")


def claims(col, pairs, ks, pc, t):
    """The size claims robustness reads, in its order: (claim, whether it holds on each row) from col(name), a claim column of the
    draws frame (a Series of the frame, or one variant's array: robustness_streamed). The same operations either way."""
    head = pc["headline"]
    for a, r in pairs:
        for ms in MEASURES:
            for k in ks:
                for m in pc["months"]:
                    yield f"relative delay ({ms}) > {m} months at {k}q, {a}, {r}", ties.gt(col(f"{a}|{r}|{ms}|{k}"), m, t)
    for h in pc.get("headlines", [head]):  # the Japan question under each reading of servicing, on installed compute
        if (f"{h}-JPimposed", "R0") in pairs:
            for k in ks:
                diff = col(f"{h}|R0|{HEAD}|{k}") - col(f"{h}-JPimposed|R0|{HEAD}|{k}")
                for m in pc["months"]:
                    yield f"Japan adopting rather than imposed adds > {m} months at {k}q ({h})", ties.gt(diff, m, t)
                    yield f"Japan adopting rather than imposed takes off > {m} months at {k}q ({h})", ties.lt(diff, -m, t)
                    yield f"Japan adopting or imposed differ by < {m} months at {k}q ({h})", ties.lt(abs(diff), m, t)
    for h in pc.get("headlines", [head]):  # the Dutch lever against the Japanese one
        if (f"{h}-noJP", "R0") in pairs and (f"{h}-noNL", "R0") in pairs:
            for k in ks:
                jp = col(f"{h}|R0|{HEAD}|{k}") - col(f"{h}-noJP|R0|{HEAD}|{k}")
                nl = col(f"{h}|R0|{HEAD}|{k}") - col(f"{h}-noNL|R0|{HEAD}|{k}")
                yield f"the Dutch lever carries more than the Japanese one at {k}q ({h})", ties.gt(nl, jp + 0.1, t)
                yield f"the Japanese lever carries under 3 months at {k}q ({h})", ties.lt(jp, 3, t)


def _shares_long(shares, rc, n):
    """robustness's long table from the shares (claims x (bottleneck_mode, spec)): the plan's verdict beside each claim's range."""
    lo, hi = shares.min(axis=1), shares.max(axis=1)
    verdict = verdicts.rule(lo, hi, rc["robust_share"], rc["fragile_share"])
    long = shares.stack(["bottleneck_mode", "spec"], future_stack=True).rename("share").reset_index()
    long.insert(1, "condition", "all draws")
    long["n_draws"] = n
    # The plan's verdict (model.verdicts.rule). The two-sided readings (robust false, conditions, floors, binding specs, live set;
    # D-HC-11) are model.verdicts' own tables, so this one keeps its columns.
    return long.join(pd.DataFrame(dict(min_share=lo, max_share=hi, verdict=verdict)), on="claim")


def robustness_streamed(table, cfg, grid, on_variant=None):
    """robustness's shares (the same table, the same numbers) from the batch layer's variants one at a time
    (bseries.robust_variants), never the draws x variants frame (model.run.p6robust runs it; at 100,000 draws the frame would not
    fit in memory). A claim's share under a variant is the count of draws where it holds over the draws, as groupby's mean of the
    frame's boolean column computes it (a sum of ones and zeros, exact, over the same count). on_variant(v, variant, cols, bound,
    regime) sees each variant's columns (robust_columns' order; columns x draws) as it is done, in the order variants finish: the
    mechanism effects and the draws table are made there. Returns (shares, X, params). Needs the batch layer."""
    rc, ec, pc = cfg["robustness"], cfg["stochastic"], cfg["phase2"]
    assert bseries.enabled(), "robustness_streamed: the batch layer (MATCH_BATCH=0 runs robustness)"
    _CUT_HIGH["v"] = ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    variants = [(b, s) for b in rc["bottleneck_modes"] for s in pc["specs"]]
    pairs, ks = [tuple(x) for x in pc["robust_pairs"]], pc["claim_quarters"]
    params, X = sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))
    odd = [
        s
        for _, s in variants
        if sampling_args(variant_cfg(cfg, s))[4:] != sampling_args(cfg)[4:] or sampling_args(variant_cfg(cfg, s))[0] not in (sampling_args(cfg)[0], "uniform")
    ]  # as in robustness (FIX-051)
    assert not odd, f"robustness specs whose draws differ from the base's (model.tc_depth_draw, model.cut_start_draw): {sorted(set(odd))}"
    X_u = None
    if any(variant_cfg(cfg, s)["model"].get("draws") == "uniform" for _, s in variants):  # the same draws, read uniform
        uni = variant_cfg(cfg, next(s for _, s in variants if variant_cfg(cfg, s)["model"].get("draws") == "uniform"))
        _, X_u = sample(table, ec["draws"], ec["seed"], *sampling_args(uni))
    index = {c: j for j, c in enumerate(bseries.robust_columns(pairs, ks))}
    t, names, counts = ties.tol(cfg), None, None
    for v, cols, bound, regime in bseries.robust_variants(table, cfg, grid, params, X, X_u, variants, pairs, ks):
        got = {name: np.count_nonzero(h) for name, h in claims(lambda col, cols=cols: cols[index[col]], pairs, ks, pc, t)}  # a dict, as robustness's
        if counts is None:
            names, counts = list(got), np.zeros((len(got), len(variants)), dtype=np.int64)
        counts[:, v] = list(got.values())
        if on_variant is not None:
            on_variant(v, variants[v], cols, bound, regime)
    shares = pd.DataFrame(counts / len(X), index=pd.Index(names, name="claim"), columns=pd.MultiIndex.from_tuples(variants, names=["bottleneck_mode", "spec"]))
    return _shares_long(shares, rc, len(X)), X, params


# --- sensitivity: Morris screening, then Sobol on the top parameters ------------------------------------------

OUTPUTS = ("relative delay, R0", "relative delay, R2-wide", "West delay, R2-wide", "West delay, R3", "Japanese lever less Dutch lever, R0")


OUTPUTS4 = (
    "relative delay, fade, hold, no reallocation",
    "relative delay, fade, hold, full priority",
    "relative delay, brick, hold, no reallocation",
    "China's delay, fade, no reallocation",
    "Japanese lever less Dutch lever, fade, no reallocation",
)


def scalars4(p, cfg, grid):
    """The outcomes the sensitivity runs rank parameters on for a block with policies (config phase4): months, mean over
    sobol_quarters."""
    ks = cfg["phase2"]["sobol_quarters"]
    out, _ = series(p, cfg, grid, [("M", "TC"), ("M-full", "TC"), ("Mb", "TC"), ("M", "R0"), ("M-noJP", "R0"), ("M-noNL", "R0")])
    mean = lambda x: float(np.mean(x[ks]))
    rel, china = f"relative_{HEAD}", f"delay_china_{HEAD}"
    return [
        mean(out["M", "TC"][rel]),
        mean(out["M-full", "TC"][rel]),
        mean(out["Mb", "TC"][rel]),
        mean(out["M", "R0"][china]),
        mean(out["M-noNL", "R0"][china] - out["M-noJP", "R0"][china]),
    ]


OUTPUTS5 = (
    "relative delay, fade, hold, no reallocation",
    "relative delay, fade, hold, full priority",
    "relative delay, fade, US fold, no reallocation",
    "China's delay, fade, no reallocation",
    "Dutch solo fold less hold, no reallocation",
    "Japanese lever less Dutch lever, fade, no reallocation",
)


def scalars5(p, cfg, grid):
    """The outcomes the sensitivity runs rank parameters on for a block whose report has fold (config phase5, phase6): months,
    mean over sobol_quarters. Brick is not run."""
    ks = cfg["phase2"]["sobol_quarters"]
    out, _ = series(p, cfg, grid, [("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf"), ("M-NLsolo", "TC"), ("M", "R0"), ("M-noJP", "R0"), ("M-noNL", "R0")])
    mean = lambda x: float(np.mean(x[ks]))
    rel, china = f"relative_{HEAD}", f"delay_china_{HEAD}"
    return [
        mean(out["M", "TC"][rel]),
        mean(out["M-full", "TC"][rel]),
        mean(out["M-fold", "TCf"][rel]),
        mean(out["M", "R0"][china]),
        mean(out["M-NLsolo", "TC"][rel] - out["M", "TC"][rel]),
        mean(out["M-noNL", "R0"][china] - out["M-noJP", "R0"][china]),
    ]


def outputs(cfg):
    """The names of the sensitivity outcomes for the block in cfg['phase2']: OUTPUTS5 where its report has fold, OUTPUTS4 where
    the block has policies, else OUTPUTS."""
    return OUTPUTS5 if "fold" in cfg["phase2"]["report"] else OUTPUTS4 if "policies" in cfg["phase2"] else OUTPUTS


def scalars(p, cfg, grid):
    """The outcomes the sensitivity runs rank parameters on: months, averaged over phase2.sobol_quarters since the cut."""
    if "fold" in cfg["phase2"]["report"]:
        return scalars5(p, cfg, grid)
    if "policies" in cfg["phase2"]:
        return scalars4(p, cfg, grid)
    head, ks = cfg["phase2"]["headline"], cfg["phase2"]["sobol_quarters"]
    out, _ = series(p, cfg, grid, [(head, "R0"), (head, "R2w"), (head, "R3"), (f"{head}-noJP", "R0"), (f"{head}-noNL", "R0")])
    mean = lambda x: float(np.mean(x[ks]))
    rel, china = f"relative_{HEAD}", f"delay_china_{HEAD}"
    return [
        mean(out[head, "R0"][rel]),
        mean(out[head, "R2w"][rel]),
        mean(out[head, "R2w"][f"delay_west_{HEAD}"]),
        mean(out[head, "R3"][f"delay_west_{HEAD}"]),
        mean(out[f"{head}-noNL", "R0"][china] - out[f"{head}-noJP", "R0"][china]),
    ]  # what Japan carries less what the Dutch lever carries


def _scalar_point(x):
    from .scenarios import _CONTEXT

    table, cfg, grid, params = _CONTEXT
    return scalars(values(table, dict(zip(params, x))), cfg, grid)


def morris(table, cfg, grid):
    """Morris elementary effects of the outcomes over every ranged parameter the config reads as a factor of its own (core.screened,
    D229: an unread or tied row is listed with why in screened_out, its measures empty; a tied row moves with its anchor)."""
    from SALib.analyze import morris as morris_analyze
    from SALib.sample import morris as morris_sample

    from .core import quantile_columns, screen_columns, screen_design, screened, screened_rows

    mc = cfg["morris"]
    bounds = ranged(table)
    _CUT_HIGH["v"] = bounds.get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]  # as ensemble (D-RS-PF206-02)
    # a row the config does not read, or one drawn at an anchor's quantile, is no factor (listed, with why)
    scr = screened(cfg, bounds)
    factors = {k: v for k, v in bounds.items() if k not in scr}
    quantile = screen_design(cfg) == "quantile"  # morris.design (D249): the design in quantiles, each column through its row's family
    problem = dict(num_vars=len(factors), names=list(factors), bounds=[[0.0, 1.0] if quantile else [lo, hi] for lo, _, hi in factors.values()])
    X = morris_sample.sample(problem, N=mc["trajectories"], num_levels=mc["levels"], seed=mc["seed"])
    if quantile:
        col = quantile_columns(table, cfg, bounds, problem["names"], X)
        cols, Xs = list(col), np.column_stack(list(col.values()))
    else:
        cols, Xs = screen_columns(cfg, bounds, problem["names"], X)  # the tied rows move with their anchor
    Y = (
        bseries.scalar_points(table, cfg, grid, cols, Xs)
        if bseries.enabled()
        else np.array(pmap(_scalar_point, Xs, (table, cfg, grid, cols), mc.get("workers")))
    )
    rows = []
    names = outputs(cfg)
    for j, name in enumerate(names):
        a = morris_analyze.analyze(problem, X, Y[:, j], num_levels=mc["levels"], seed=mc["seed"])
        rows.append(pd.DataFrame(dict(output=name, param=problem["names"], mu_star=a["mu_star"], sigma=a["sigma"], mu=a["mu"], screened_out="")))
    rows += [screened_rows(scr, output=name) for name in names] if scr else []
    return pd.concat(rows, ignore_index=True), len(X)


def sobol(table, cfg, grid, params):
    """Total- and first-order Sobol indices of the outcomes (outputs(cfg)) for `params` plus the common factors and correlations
    (the softeners move with their factor, as in the ensemble); every other parameter at central."""
    from SALib.analyze import sobol as sobol_analyze
    from SALib.sample import sobol as sobol_sample

    from .core import common_groups, couple, quantile_columns, screen_design, screen_ties, screened, screened_rows, tie

    r, common = ranged(table), cfg["stochastic"].get("common") or {}
    members = common_groups(table, common)
    scr = screened(cfg, r)  # unread and tied rows are no factors (a tied row moves with its anchor)
    params = [k for k in params if k not in scr]
    params += [k for g in common.values() for k in (g["factor"], g["corr"]) if k in r and k not in params and k not in scr]
    quantile = screen_design(cfg) == "quantile"  # morris.design (D249): the design in quantiles, each column through its row's family
    problem = dict(num_vars=len(params), names=params, bounds=[[0.0, 1.0] if quantile else [r[k][0], r[k][2]] for k in params])
    X = sobol_sample.sample(problem, cfg["sobol"]["base_samples"], calc_second_order=False, seed=cfg["sobol"]["seed"])
    if quantile:
        col = quantile_columns(table, cfg, r, params, X, coupled=True)
    else:
        col = {k: X[:, j] for j, k in enumerate(params)}
        at = lambda k: col[k] if k in col else np.full(len(X), float(table.value_central[k]))
        for k, (group, sign) in members.items():
            lo, _, hi = r[k]
            col[k] = lo + (hi - lo) * couple((at(k) - lo) / (hi - lo), sign, at(common[group]["factor"]), at(common[group]["corr"]))
        tie(col, r, screen_ties(cfg, r))  # a tied row at its anchor's quantile (FIX-051)
    Xs = np.column_stack(list(col.values()))
    Y = (
        bseries.scalar_points(table, cfg, grid, list(col), Xs)
        if bseries.enabled()
        else np.array(pmap(_scalar_point, Xs, (table, cfg, grid, list(col)), cfg["morris"].get("workers")))
    )
    rows = []
    names = outputs(cfg)
    for j, name in enumerate(names):
        a = sobol_analyze.analyze(problem, Y[:, j], calc_second_order=False, seed=cfg["sobol"]["seed"])
        rows.append(
            pd.DataFrame(
                dict(output=name, param=list(params), S1=a["S1"], ST=a["ST"], ST_conf=a["ST_conf"], output_variance=float(np.var(Y[:, j])), screened_out="")
            )
        )
    rows += [screened_rows(scr, output=name) for name in names] if scr else []
    return pd.concat(rows, ignore_index=True), len(X)


# --- Japan against the Dutch lever: what would overturn "small Japanese leverage" ---------------------------------


def japan_dutch(table, cfg, grid, stack, params, X, head):
    """What each lever carries (China's delay on installed compute under `head` less the same without the lever), and
    which parameters decide whether Japan's lever is as large as the Dutch one.

    Returns (by quarter: medians and the share of draws with Japan's lever at least as large; by parameter at
    phase2.sobol_quarters: the rank correlation with Japan less Dutch and the parameter's median in the draws where Japan
    is at least as large against the rest)."""
    china, t = f"delay_china_{HEAD}", ties.tol(cfg)
    jp = stack[head, "R0"][china] - stack[f"{head}-noJP", "R0"][china]
    nl = stack[head, "R0"][china] - stack[f"{head}-noNL", "R0"][china]
    k = np.arange(jp.shape[1])
    by_q = pd.DataFrame(
        dict(
            headline=head,
            q_since_cut=k,
            japan_p50=np.median(jp, axis=0),
            japan_p95=np.quantile(jp, 0.95, axis=0),
            dutch_p50=np.median(nl, axis=0),
            dutch_p05=np.quantile(nl, 0.05, axis=0),
            share_japan_at_least_dutch=(ties.ge(jp, nl, t) & ties.gt(jp, 1, t)).mean(axis=0),
            share_japan_over_3_months=ties.gt(jp, 3, t).mean(axis=0),
            share_japan_over_half_dutch=(ties.ge(jp, 0.5 * nl, t) & ties.gt(jp, 1, t)).mean(axis=0),
        )
    )
    if (f"{head}+JPresist", "R0") in stack:  # the companion: Japan also controls ArF photoresist (in no text of the bill)
        jr = stack[f"{head}+JPresist", "R0"][china] - stack[f"{head}-noJP", "R0"][china]
        by_q["japan_with_resist_p50"], by_q["share_japan_with_resist_at_least_dutch"] = (
            np.median(jr, axis=0),
            (ties.ge(jr, nl, t) & ties.gt(jr, 1, t)).mean(axis=0),
        )
    ks = cfg["phase2"]["sobol_quarters"]
    diff = (jp - nl)[:, ks].mean(axis=1)
    wins = ties.ge(jp[:, ks].mean(axis=1), nl[:, ks].mean(axis=1), t) & ties.gt(jp[:, ks].mean(axis=1), 1, t)
    Xd = pd.DataFrame(X, columns=params)
    rho = Xd.rank().corrwith(pd.Series(diff).rank())
    r = ranged(table)
    rows = [
        dict(
            headline=head,
            param=name,
            rank_corr=rho[name],
            low=r[name][0],
            high=r[name][2],
            median_all=Xd[name].median(),
            median_where_japan_at_least_dutch=Xd[name][wins].median() if wins.any() else np.nan,
            n_japan_at_least_dutch=int(wins.sum()),
        )
        for name in rho.abs().sort_values(ascending=False).head(25).index
    ]
    return by_q, pd.DataFrame(rows)


def _corner_point(args):
    from .scenarios import _CONTEXT

    table, cfg, grid, heads = _CONTEXT
    (over,) = args
    p = values(table, over)
    out = {}
    for h in heads:
        ser, _ = series(p, cfg, grid, [(h, "R0"), (f"{h}-noJP", "R0"), (f"{h}-noNL", "R0")])
        china = f"delay_china_{HEAD}"
        ks = cfg["phase2"]["sobol_quarters"]
        out[h] = (
            float(np.mean((ser[h, "R0"][china] - ser[f"{h}-noJP", "R0"][china])[ks])),
            float(np.mean((ser[h, "R0"][china] - ser[f"{h}-noNL", "R0"][china])[ks])),
        )
    return out


def japan_thresholds(table, cfg, grid, by_param, heads, n=9, top=12):
    """One parameter at a time over its whole range (the others at central), then all of the `top` parameters together moved
    the share s of the way from central to their Japan-favourable end: what Japan's lever and the Dutch one carry (months,
    installed, mean over phase2.sobol_quarters). The crossover, if there is one inside the ranges, is where japan >= dutch."""
    r = ranged(table)
    names = list(dict.fromkeys(by_param.sort_values("rank_corr", key=abs, ascending=False).param))[:top]
    sign = {k: float(np.sign(by_param[by_param.param == k].rank_corr.iloc[0])) for k in names}
    cases = [("central", "", 0.0, {})]
    for k in names:
        for x in np.linspace(r[k][0], r[k][2], n):
            cases.append(("one parameter", k, float(x), {k: float(x)}))
    for s_ in np.linspace(0, 1, 11):
        over = {k: float(r[k][1] + s_ * ((r[k][2] if sign[k] > 0 else r[k][0]) - r[k][1])) for k in names}
        cases.append(("all together, share of the way to the Japan-favourable end", "+".join(names), float(s_), over))
    res = (
        bseries.corner_points(table, cfg, grid, heads, [c[3] for c in cases])
        if bseries.enabled()
        else pmap(_corner_point, [(c[3],) for c in cases], (table, cfg, grid, heads), cfg["morris"].get("workers"))
    )
    rows = [
        dict(headline=h, case=c[0], param=c[1], value=c[2], japan_months=o[h][0], dutch_months=o[h][1], japan_at_least_dutch=o[h][0] >= o[h][1] and o[h][0] > 1)
        for c, o in zip(cases, res)
        for h in heads
    ]
    return pd.DataFrame(rows)
