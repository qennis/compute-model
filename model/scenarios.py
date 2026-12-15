"""Scenario definitions, runs and metrics; the ensemble; Morris; robustness of claims."""

import re
from multiprocessing import Pool

import numpy as np
import pandas as pd
from SALib.analyze import morris as morris_analyze
from SALib.sample import morris as morris_sample

from . import china, west
from .core import (
    common_groups,
    couple,
    delta,
    quantile_columns,
    ranged,
    sample,
    sampling_args,
    screen_columns,
    screen_design,
    screen_ties,
    screened,
    screened_rows,
    tie,
    values,
)

_CONTEXT: tuple = ()  # the pool's shared inputs (set by _init in each worker)


def scenario_cuts(cfg):
    """name -> (c_A by lever, c_Z by West input). '0' is the baseline."""
    sc = cfg["scenarios"]
    out = {"0": ({}, {})}
    for a, c_a in sc["allied"].items():
        for r, c_z in sc["retaliation"].items():
            out[a if r == "none" else f"{a}-{r}"] = (c_a, c_z)
    return out


def variant_cfg(cfg, spec="default", bottleneck=None):
    """The config under a named variant (cfg['variants']) and, optionally, a bottleneck mode."""
    model = dict(cfg["model"], **(cfg["variants"][spec] if spec != "default" else {}))
    if bottleneck:
        model["bottleneck_mode"] = bottleneck
    return dict(cfg, model=model)


def run_scenarios(p, cfg, grid, names=None, rng=None):
    """Run the baseline and the named scenarios (all by default). Returns name -> result dict.
    `rng` is None or a seed for random part failures, the same for every run."""
    cuts = scenario_cuts(cfg)
    base_z = china.simulate(p, cfg, grid, rng=rng)
    base_w = west.simulate(p, cfg, grid, rng=rng)
    cache_z, cache_w = {}, {}  # scenarios share China runs across retaliation variants, and vice versa
    results = {}
    for name in ["0"] + [n for n in (names or cuts) if n != "0"]:
        c_a, c_z = cuts[name]
        key_a, key_z = tuple(sorted(c_a.items())), tuple(sorted(c_z.items()))
        if key_a not in cache_z:
            cache_z[key_a] = china.simulate(p, cfg, grid, c_a, base=base_z, rng=rng)
        if key_z not in cache_w:
            cache_w[key_z] = west.simulate(p, cfg, grid, c_z, base=base_w, rng=rng)
        results[name] = dict(c_A=c_a, c_Z=c_z, china=cache_z[key_a], west=cache_w[key_z], cut_quarter=grid.cut_step(p) // grid.spq)
    c0z, c0w = results["0"]["china"]["C"], results["0"]["west"]["C"]
    for r in results.values():
        r["delta"], r["d_china"], r["d_west"] = delta(r["china"]["C"], c0z, r["west"]["C"], c0w)
        if cfg["model"].get("used_compute", False):  # the same three series for compute in use
            r["delta_used"], r["d_china_used"], r["d_west_used"] = delta(
                r["china"]["C_used"], results["0"]["china"]["C_used"], r["west"]["C_used"], results["0"]["west"]["C_used"]
            )
    return results


def metrics(r, grid, cfg):
    """Delta at calendar quarters and at quarters since the cut; time for China's compute to halve.

    t50_q_since_cut is censored at the end of the horizon when the half is never reached
    (t50_reached says which).
    """
    qs = grid.quarter_steps
    labels = [grid.labels[i] for i in qs]
    d, dz, dw, cut = r["delta"][qs], r["d_china"][qs], r["d_west"][qs], r["cut_quarter"]
    out = {}
    for q in cfg["outputs"]["metric_quarters"]:
        out[f"delta_{q}"] = float(d[labels.index(q)])
        out[f"d_china_{q}"] = float(dz[labels.index(q)])
    for k in cfg["outputs"]["metric_quarters_since_cut"]:
        out[f"delta_cut+{k}q"] = float(d[min(cut + k, len(d) - 1)])
        out[f"west_cut+{k}q"] = float(dw[min(cut + k, len(d) - 1)])
        for s in ("delta", "d_china", "d_west") if "delta_used" in r else ():
            out[f"{s}_used_cut+{k}q"] = float(r[f"{s}_used"][qs][min(cut + k, len(d) - 1)])
    half = np.flatnonzero(dz <= np.log(0.5))
    out["t50_reached"] = bool(half.size)
    out["t50_quarter"] = labels[half[0]] if half.size else None
    out["t50_q_since_cut"] = float(half[0] - cut) if half.size else float(len(d) - cut)
    out["delta_min"] = float(d.min())
    out["delta_end"] = float(d[-1])
    return out


def baseline_regime(base_z, cfg, step):
    """Which chain is weakest at baseline at `step`: 'hbm', or the logic group's own name."""
    weakest = base_z["bind"][step]
    return "hbm" if cfg["china"]["groups"][weakest]["chain"] == "hbm" else weakest


# --- parallel map over sample points -------------------------------------------------------------


def _init(*context):
    global _CONTEXT
    _CONTEXT = context


def pmap(fn, points, context, workers=None):
    """fn(point) for every point, in parallel. fn is a module-level function that reads _CONTEXT. MATCH_WORKERS sets the pool's size
    before `workers` (bseries.env_workers); the results come back in the points' order whatever the size."""
    from .bseries import env_workers

    with Pool(env_workers() or workers, initializer=_init, initargs=context) as pool:
        return pool.map(fn, list(points), chunksize=8)


# --- Morris ---------------------------------------------------------------------------------------


def _morris_point(x):
    table, cfg, grid, names, keys, params = _CONTEXT
    res = run_scenarios(values(table, dict(zip(params, x))), cfg, grid, names)
    return [metrics(res[name], grid, cfg)[k] for name in names for k in keys]


def morris(table, cfg, grid):
    """Morris elementary effects over every parameter with a range (the design as core.screen_design sets it), except the rows the
    config does not read or draws at an anchor's quantile (core.screened; D229): those are listed with why (screened_out, measures
    empty), and a tied row moves with its anchor in the design (core.screen_columns).

    Returns one row per (scenario, metric, parameter) with mu_star (mean |effect|: overall
    influence) and sigma (spread of effects: interaction or nonlinearity).
    """
    mc, names = cfg["morris"], cfg["outputs"]["sensitivity_scenarios"]
    bounds = ranged(table)
    scr = screened(cfg, bounds)  # unread and tied rows are no factors (listed, with why)
    factors = {k: v for k, v in bounds.items() if k not in scr}
    quantile = screen_design(cfg) == "quantile"  # morris.design (D249): the design in quantiles, each column through its row's family
    problem = dict(num_vars=len(factors), names=list(factors), bounds=[[0.0, 1.0] if quantile else [lo, hi] for lo, _, hi in factors.values()])
    X = morris_sample.sample(problem, N=mc["trajectories"], num_levels=mc["levels"], seed=mc["seed"])
    if quantile:
        col = quantile_columns(table, cfg, bounds, problem["names"], X)
        cols, Xs = list(col), np.column_stack(list(col.values()))
    else:
        cols, Xs = screen_columns(cfg, bounds, problem["names"], X)  # the tied rows move with their anchor
    keys = (
        [f"delta_{q}" for q in cfg["outputs"]["metric_quarters"]]
        + [f"{s}_cut+{k}q" for s in ("delta", "west") for k in cfg["outputs"]["metric_quarters_since_cut"]]
        + ["t50_q_since_cut"]
    )
    Y = np.array(pmap(_morris_point, Xs, (table, cfg, grid, names, keys, cols), mc.get("workers")))
    rows = []
    for j, (name, k) in enumerate((name, k) for name in names for k in keys):
        a = morris_analyze.analyze(problem, X, Y[:, j], num_levels=mc["levels"], seed=mc["seed"])
        rows.append(
            pd.DataFrame(
                dict(
                    scenario=name,
                    metric=k,
                    param=problem["names"],
                    mu_star=a["mu_star"],
                    sigma=a["sigma"],
                    mu=a["mu"],
                    mu_star_conf=a["mu_star_conf"],
                    screened_out="",
                )
            )
        )
    rows += [screened_rows(scr, scenario=name, metric=k) for name in names for k in keys] if scr else []
    out = pd.concat(rows, ignore_index=True)
    return out.join(table[["block", "placeholder", "ledger_id"]], on="param"), len(X)


# --- ensemble: the headline outputs ----------------------------------------------------------------

SERIES = ("delta", "d_china", "d_west", "output_vs_baseline", "output_vs_start")


def _ensemble_point(args):
    table, cfg, grid, params = _CONTEXT
    i, x = args
    qs = grid.quarter_steps
    # With part_failures on, each draw also gets its own failure seed, shared by baseline and scenarios.
    seed = cfg["stochastic"]["seed"] + i if cfg["stochastic"].get("part_failures") else None
    res = run_scenarios(values(table, dict(zip(params, x))), cfg, grid, rng=seed)
    output = lambda z: z["chip_rate"][qs]
    base_out = output(res["0"]["china"])
    step = grid.cut_step(values(table, dict(zip(params, x))))
    regime = baseline_regime(res["0"]["china"], cfg, step)
    power_bound = bool(res["0"]["china"]["power_bound"].any())
    paths, rows = {}, []
    for name, r in res.items():
        if name == "0":
            continue
        out = output(r["china"])
        paths[name] = np.array([r["delta"][qs], r["d_china"][qs], r["d_west"][qs], out / base_out, out / base_out[0]])
        cut = r["cut_quarter"]
        rows.append(
            dict(
                scenario=name,
                regime=regime,
                china_power_bound=power_bound,
                **metrics(r, grid, cfg),
                min_output_vs_start=float(paths[name][4].min()),
                **{f"output_vs_baseline_cut+{k}q": float(paths[name][3][min(cut + k, len(qs) - 1)]) for k in cfg["outputs"]["metric_quarters_since_cut"]},
            )
        )
    return paths, rows


def ensemble(table, cfg, grid):
    """Joint draws of every ranged parameter; the baseline and all scenarios run on each draw
    (common random numbers), so Delta within a draw is like for like. Failures are at their expected
    values unless stochastic.part_failures is on. Returns (bands by scenario, series and quarter;
    one row per draw and scenario).
    """
    ec = cfg["stochastic"]
    params, X = sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))
    results = pmap(_ensemble_point, enumerate(X), (table, cfg, grid, params), cfg["morris"].get("workers"))
    labels = [grid.labels[i] for i in grid.quarter_steps]
    bands, draws = [], []
    for name in results[0][0]:
        stack = np.array([paths[name] for paths, _ in results])  # draws x series x quarters
        q = np.quantile(stack, [0.05, 0.25, 0.5, 0.75, 0.95], axis=0)
        for j, s in enumerate(SERIES):
            bands.append(
                pd.DataFrame(
                    dict(
                        scenario=name,
                        series=s,
                        quarter=labels,
                        p05=q[0, j],
                        p25=q[1, j],
                        p50=q[2, j],
                        p75=q[3, j],
                        p95=q[4, j],
                        share_negative=(stack[:, j] < 0).mean(axis=0) if j < 3 else np.nan,
                    )
                )
            )
    for i, (_, rows) in enumerate(results):
        for row in rows:
            draws.append(dict(draw=i, **row, **dict(zip(params, X[i]))))
    return pd.concat(bands, ignore_index=True), pd.DataFrame(draws)


# --- single-lever diagnostics ----------------------------------------------------------------------


def lever_items(p, cfg, lever):
    """Parts and tool groups that sit on a lever: [(key, description)]."""
    items = []
    for name, gc in china.active(cfg)["china"]["groups"].items():
        split = china.vendors(p, cfg, name)
        if split and lever in split:  # tool_vendors (flag): this lever's vendors only
            items.append((f"tool:{name}:{lever}", f"{name} tools ({lever} vendors, share {split[lever]:.2f})"))
        elif not split and gc.get("tool_lever", p[f"{gc.get('params', name)}.tool_lever"]) == lever:
            items.append((f"tool:{name}", f"{name} tools"))
    for pc in china.part_specs(p, cfg):
        if (pc["lever_name"] if "lever_name" in pc else p[pc.get("lever", f"{pc['params']}.lever")]) == lever:
            items.append((f"part:{pc['name']}", f"{pc['group']} part: {pc['name']}"))
    # FIX-104 (D351): under dom_tool_parts lever the domestic makers' imported subsystems (china.dom_kit) are an item of each lever with
    # a <g>.dom_imp.<lever> row (key part:dom_<group>:<lever>), so an off: key can leave them out like any other item
    if cfg["model"].get("dom_tool_parts", "none") == "lever":
        for name, gc in china.active(cfg)["china"]["groups"].items():
            if f"{gc.get('params', name)}.dom_imp.{lever}" in p:
                items.append((f"part:dom_{name}:{lever}", f"{name}: the domestic makers' {lever} subsystems"))  # per lever (an off: key is the lever's)
    return items


def single_lever_table(p, cfg, grid, base_cut, lever):
    """Change in Delta when one item on `lever` is cut on top of `base_cut` (no retaliation)."""
    c_a = scenario_cuts(cfg)[base_cut][0]
    base = china.simulate(p, cfg, grid)
    qs, cut = grid.quarter_steps, grid.cut_step(p) // grid.spq
    ks = cfg["outputs"]["metric_quarters_since_cut"]
    d = lambda extra: np.log(china.simulate(p, cfg, grid, {**c_a, **extra}, base=base)["C"] / base["C"])[qs]
    ref = d({})
    rows = []
    for key, label in lever_items(p, cfg, lever) + [(lever, f"all of {lever}")]:
        x = d({key: 1.0})
        rows.append(
            dict(item=label, **{f"change_cut+{k}q": float(x[cut + k] - ref[cut + k]) for k in ks}, **{f"delta_cut+{k}q": float(x[cut + k]) for k in ks})
        )
    return pd.DataFrame(rows)


# --- robustness of the headline claims -------------------------------------------------------------

ALLIED = ("A1", "A2", "A3")
NOISE = 1e-3  # differences smaller than this are numerical (integer floor), not a sign


def claim_inputs(p, cfg, grid, allied=ALLIED, singles=("JP", "US")):
    """Everything the headline claims need from one draw under one structural variant."""
    cuts = cfg["scenarios"]["allied"]
    qs, cut = grid.quarter_steps, grid.cut_step(p) // grid.spq
    k6, k18 = (min(cut + k, len(qs) - 1) for k in cfg["outputs"]["metric_quarters_since_cut"])
    base = china.simulate(p, cfg, grid)
    runs = {}  # one China run per cut, read for installed compute and (used_compute) again for compute in use

    def run(c_a):
        key = tuple(sorted(c_a.items()))
        if key not in runs:
            runs[key] = china.simulate(p, cfg, grid, c_a, base=base)
        return runs[key]

    term = lambda c_a, C="C": np.log(np.maximum(run(c_a)[C], 1e-9 * base[C]) / base[C])[qs]
    base_w = west.simulate(p, cfg, grid)
    swept = west.simulate(p, cfg, grid, cfg["scenarios"]["retaliation"]["sweeping"], base=base_w)
    d_west = np.log(swept["C"] / base_w["C"])[qs]
    out = dict(
        regime=baseline_regime(base, cfg, grid.cut_step(p)),
        china_power_bound=bool(base["power_bound"].any()),
        west_chip_bound=bool((base_w["B_W"] <= 0).all()),
        west_6=float(d_west[k6]),
        west_18=float(d_west[k18]),
    )
    for a in allied:
        d = term(cuts[a])
        out.update({f"{a}_6": float(d[k6]), f"{a}_18": float(d[k18]), f"{a}_half": bool((d <= np.log(0.5)).any())})
    for lever in singles:
        out[f"{lever}_alone_6"] = float(term({lever: 1.0})[k6])
    if cfg["model"].get("used_compute", False):  # the same outcomes for compute in use, as extra columns
        term_u = lambda c_a: term(c_a, "C_used")
        d_west = np.log(swept["C_used"] / base_w["C_used"])[qs]
        out.update(west_6_used=float(d_west[k6]), west_18_used=float(d_west[k18]))
        for a in allied:
            d = term_u(cuts[a])
            out.update({f"{a}_6_used": float(d[k6]), f"{a}_18_used": float(d[k18]), f"{a}_half_used": bool((d <= np.log(0.5)).any())})
        for lever in singles:
            out[f"{lever}_alone_6_used"] = float(term_u({lever: 1.0})[k6])
    return out


def claims(df, cfg):
    """Boolean columns, one per headline claim, from the rows of claim_inputs. China terms are Delta
    without retaliation; with sweeping retaliation Delta = China term - West term."""
    tol = cfg["robustness"]["retaliation_tolerance"]
    if cfg["robustness"].get("measure", "installed") == "used":  # claims on compute in use, where a variant reports it
        df = df.assign(**{k[:-5]: df[k].where(df[k].notna(), df[k[:-5]]).astype(df[k[:-5]].dtype) for k in df.columns if k.endswith("_used")})
    c = {}
    for a in ALLIED:
        for k in (6, 18):
            c[f"a: Δ<0, {a}, {k}q, no retaliation"] = df[f"{a}_{k}"] < -NOISE
            c[f"a: Δ<0, {a}, {k}q, sweeping retaliation"] = df[f"{a}_{k}"] - df[f"west_{k}"] < -NOISE
    for k in (6, 18):
        c[f"b: A3 more negative than A2, {k}q"] = df[f"A3_{k}"] < df[f"A2_{k}"] - NOISE
        c[f"b': A3 at least as negative as A2 (ties count), {k}q"] = df[f"A3_{k}"] <= df[f"A2_{k}"] + NOISE
        c[f"c: A2 more negative than A1, {k}q"] = df[f"A2_{k}"] < df[f"A1_{k}"] - NOISE
    c[f"d: sweeping retaliation moves Δ by < {tol}, 18q (same for A1-A3)"] = df.west_18.abs() < tol
    for a in ("A2", "A3"):
        c[f"e: China below 50% of baseline within horizon, {a}"] = df[f"{a}_half"]
    for a in ALLIED:
        c[f"h: Δ below -{cfg['robustness']['material_delta']}, {a}, 18q, no retaliation"] = df[f"{a}_18"] < -cfg["robustness"]["material_delta"]
    c["f: Japan alone beats US alone, 6q"] = df.JP_alone_6 < df.US_alone_6 - NOISE
    c["g: HBM (not litho or etch) is weakest at baseline"] = df.regime == "hbm"
    return pd.DataFrame(c)


def _robust_point(x):
    table, cfg, grid, params, variants = _CONTEXT
    p = values(table, dict(zip(params, x)))
    return [dict(bottleneck_mode=b, spec=s, **claim_inputs(p, variant_cfg(cfg, s, b), grid)) for b, s in variants]


def robustness(table, cfg, grid):
    """Share of draws in which each claim holds, per structural variant, on the same draws.

    Returns (shares: claim x variant, for all draws and within each regime, with the claim's
    overall verdict; draws: one row per draw and variant).
    Verdict: robust if >= robust_share under every variant; fragile if < fragile_share under
    any variant or if it holds in most draws under one variant and in a minority under another.
    """
    rc, ec = cfg["robustness"], cfg["stochastic"]
    variants = [(b, s) for b in rc["bottleneck_modes"] for s in rc["specs"]]
    params, X = sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))
    results = pmap(_robust_point, X, (table, cfg, grid, params, variants), cfg["morris"].get("workers"))
    draws = pd.DataFrame([dict(draw=i, **row) for i, rows in enumerate(results) for row in rows])
    held = pd.concat([draws[["bottleneck_mode", "spec"]], claims(draws, cfg)], axis=1)
    shares = held.groupby(["bottleneck_mode", "spec"], sort=False).mean().T.rename_axis("claim")
    lo, hi = shares.min(axis=1), shares.max(axis=1)
    verdict = np.where(lo >= rc["robust_share"], "robust", np.where((lo < rc["fragile_share"]) | ((lo < 0.5) & (hi > 0.5)), "fragile", "in between"))
    long = shares.stack(["bottleneck_mode", "spec"], future_stack=True).rename("share").reset_index()
    long["n_draws"] = len(X)
    long.insert(1, "condition", "all draws")
    # The same shares within each regime a draw falls in: the form in which a fragile claim can be read.
    tol = rc["retaliation_tolerance"]
    conditions = {
        "weakest chain at baseline": draws.regime,
        "China at baseline": np.where(draws.china_power_bound, "power-bound", "chip-bound"),
        "West at baseline": np.where(draws.west_chip_bound, "chip-bound", "power-bound"),
        "sweeping retaliation": np.where(draws.west_18.abs() >= tol, f"moves Δ by >= {tol}", f"moves Δ by < {tol}"),
    }
    parts = [long]
    for label, values_ in conditions.items():
        g = held.assign(condition=[f"{label}: {v}" for v in values_]).groupby(["bottleneck_mode", "spec", "condition"], sort=False)
        part = g.mean().stack().rename("share").reset_index().rename(columns={"level_3": "claim"})
        parts.append(part.merge(g.size().rename("n_draws").reset_index()))
    long = pd.concat(parts, ignore_index=True)[["claim", "condition", "bottleneck_mode", "spec", "share", "n_draws"]]
    long = long.join(pd.DataFrame(dict(min_share=lo, max_share=hi, verdict=verdict)), on="claim")
    return long, draws.join(pd.DataFrame(X, columns=params), on="draw")


# --- range audit -----------------------------------------------------------------------------------


def _audit_point(args):
    table, cfg, grid = _CONTEXT
    name, value = args
    x = claim_inputs(values(table, {name: value}), cfg, grid)
    tol = cfg["robustness"]["retaliation_tolerance"]
    return dict(
        baseline_weakest=x["regime"],
        china_power_bound=x["china_power_bound"],
        retaliation_matters=abs(x["west_18"]) >= tol,
        A2_halves=x["A2_half"],
        A3_halves=x["A3_half"],
    )


def range_audit(table, cfg, grid, grades):
    """One row per numeric parameter: range, evidence grade, whether the range is wide enough for
    its grade, and which regimes flip between its low and high value (others at central).

    `grades`: parameter name -> the evidence database's grade (run.db_grades). Width rule for a
    grade below B (C, D or none): high/low >= 3, or for shares and zero-based ranges a width of at least the central value
    (i.e. +-50%), or the full feasible 0-1; for years, a span of 4+.
    """
    r = ranged(table)
    points = [(name, v) for name, (lo, _, hi) in r.items() for v in (lo, hi)]
    from . import bseries

    if bseries.enabled():  # the batch layer: blocks of points at once (the same values; MATCH_BATCH=0 runs the per-point loop)
        regimes = bseries.audit_points(table, cfg, grid, points)
    else:
        regimes = pmap(_audit_point, points, (table, cfg, grid), cfg["morris"].get("workers"))
    rows = []
    for name, row in table.iterrows():
        try:
            mid = float(row.value_central)
        except ValueError:
            continue
        lo, _, hi = r.get(name, (mid, mid, mid))
        grade = grades.get(name, "none")
        ratio = hi / lo if lo > 0 else np.inf if hi > lo else 1.0
        wide = ratio >= 3 or (hi - lo) >= abs(mid) > 0 or (lo <= 0 and hi >= 1) or (lo < 0 < hi) or (row.unit == "year" and hi - lo >= 4)
        flips = ""
        if name in r:
            a, b = regimes[points.index((name, lo))], regimes[points.index((name, hi))]
            flips = "; ".join(f"{k}: {a[k]} -> {b[k]}" for k in a if a[k] != b[k])
        changes = re.findall(r"\[([^\[\]:]*?): range was ([^;\]]*);", row.note)  # the row's own record of each change: (tag, range before)
        rows.append(
            dict(
                param=name,
                block=row.block,
                low=lo,
                central=mid,
                high=hi,
                high_over_low=ratio,
                range_before_last_change=changes[-1][1].strip() if changes else "",
                last_change=changes[-1][0].strip() if changes else "",
                n_changes=len(changes),
                varied=name in r,
                placeholder=row.placeholder,
                evidence_grade=grade,
                ledger_id=row.ledger_id,
                wide_enough=bool(wide) if name in r and grade not in ("A", "B") else "",
                spans_regime_change=bool(flips) if name in r else "",
                regime_flips=flips,
            )
        )
    return pd.DataFrame(rows)


# --- regime maps -----------------------------------------------------------------------------------


def _map_point(args):
    table, cfg, grid = _CONTEXT
    x = claim_inputs(values(table, args), cfg, grid, allied=("A2", "A3"), singles=())
    return {k: x[k] for k in ("regime", "china_power_bound", "west_18", "A2_18", "A3_18", "A2_half")}


def regime_maps(table, cfg, grid):
    """For each configured pair of parameters, the outcome over their whole ranges with every
    other parameter at central. One row per (map, x, y)."""
    r, n = ranged(table), cfg["regime_maps"]["resolution"]
    points, index = [], []
    for m in cfg["regime_maps"]["maps"]:
        for x in np.linspace(r[m["x"]][0], r[m["x"]][2], n):
            for y in np.linspace(r[m["y"]][0], r[m["y"]][2], n):
                points.append({m["x"]: float(x), m["y"]: float(y)})
                index.append(dict(x_param=m["x"], y_param=m["y"], show=m["show"], x=float(x), y=float(y)))
    out = pmap(_map_point, points, (table, cfg, grid), cfg["morris"].get("workers"))
    return pd.concat([pd.DataFrame(index), pd.DataFrame(out)], axis=1)


# --- Sobol on the most influential parameters -------------------------------------------------------


def _sobol_point(x):
    table, cfg, grid, params = _CONTEXT
    c = claim_inputs(values(table, dict(zip(params, x))), cfg, grid, allied=("A2", "A3"), singles=())
    return [c["A2_18"], c["A3_18"], c["A2_18"] - c["west_18"], c["A3_18"] - c["west_18"], c["west_18"]]


SOBOL_OUTPUTS = ("A2", "A3", "A2-sweeping", "A3-sweeping", "West, sweeping")  # the last is the West term alone


def sobol(table, cfg, grid, params):
    """First- and total-order Sobol indices of Delta at the later since-cut date, for the given
    parameters (the design as core.screen_design sets it; every other parameter at central). Saltelli sampling.

    The inputs are independent, as Sobol needs: the common factors and correlations of stochastic.common
    are added as inputs, and every softening parameter is moved with its factor as in the ensemble. A
    softener's own index is then its idiosyncratic part; what the softeners do together sits on the factor."""
    from SALib.analyze import sobol as sobol_analyze
    from SALib.sample import sobol as sobol_sample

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
    Y = np.array(pmap(_sobol_point, np.column_stack(list(col.values())), (table, cfg, grid, list(col)), cfg["morris"].get("workers")))
    rows = []
    for j, name in enumerate(SOBOL_OUTPUTS):
        a = sobol_analyze.analyze(problem, Y[:, j], calc_second_order=False, seed=cfg["sobol"]["seed"])
        rows.append(
            pd.DataFrame(
                dict(
                    scenario=name,
                    param=list(params),
                    S1=a["S1"],
                    S1_conf=a["S1_conf"],
                    ST=a["ST"],
                    ST_conf=a["ST_conf"],
                    output_variance=float(np.var(Y[:, j])),
                    screened_out="",
                )
            )
        )
    rows += [screened_rows(scr, scenario=name) for name in SOBOL_OUTPUTS] if scr else []
    return pd.concat(rows, ignore_index=True), len(X)


# --- stress tests ----------------------------------------------------------------------------------


def _matching(table, suffixes):
    return [k for k in table.index if any(k.endswith(x) for x in suffixes) and not k.startswith("default.")]


def _stress_point(x):
    table, cfg, grid, params, cases = _CONTEXT
    draw = dict(zip(params, x))
    out = []
    for name, over in cases.items():
        c = claim_inputs(values(table, {**draw, **over}), cfg, grid, singles=())
        out.append(dict(case=name, **{k: v for k, v in c.items() if k[:2] in ("A1", "A2", "A3") or k.startswith("west")}))
    return out


def stress(table, cfg, grid, mu):
    """Removal tests on the ensemble, and the two corners of the parameter box.

    Removal: each configured case fixes a set of parameters (by name suffix) at a value on top of
    every draw; the result is compared with the same draw untouched. Corners: every ranged parameter
    at the end of its range that raises (or lowers) Delta, by the sign of its Morris mean effect `mu`
    (param -> signed effect on Delta for A3 with sweeping retaliation). Corners bound the outcome only
    if effects are monotone, so the ensemble extremes are reported alongside.
    """
    sc_, ec = cfg["stress"], cfg["stochastic"]
    cases = {"as drawn": {}}
    for name, spec in sc_["removals"].items():
        cases[name] = {k: float(spec["value"]) for k in _matching(table, spec["suffixes"])}
    params, X = sample(table, sc_["draws"], ec["seed"], *sampling_args(cfg))
    res = pmap(_stress_point, X, (table, cfg, grid, params, cases), cfg["morris"].get("workers"))
    removal = pd.DataFrame([dict(draw=i, **row) for i, rows in enumerate(res) for row in rows])
    r = ranged(table)
    corner_rows = []
    for label, pick in (("most favourable to China (Δ highest)", lambda m: m > 0), ("least favourable to China (Δ lowest)", lambda m: m <= 0)):
        p = values(table, {k: (hi if pick(mu.get(k, 0.0)) else lo) for k, (lo, _, hi) in r.items()})
        corner_rows.append(dict(case=label, **claim_inputs(p, cfg, grid, singles=())))
    return removal, pd.DataFrame(corner_rows)


def claim_drivers(draws, cfg, top=5, bins=5):
    """For each claim and variant: the parameters whose value most changes how often the claim holds.

    `spread` is the gap between the highest and lowest share of draws in which the claim holds across
    equal-count bins of the parameter; `share_low` and `share_high` are the shares in its lowest and
    highest bin. A large spread means narrowing that parameter would settle the claim. Spreads within
    sampling noise are dropped."""
    params = [c for c in draws.columns if "." in c and draws[c].nunique() > bins]
    rows = []
    for (mode, spec), d in draws.groupby(["bottleneck_mode", "spec"], sort=False):
        held = claims(d, cfg)
        binned = {k: pd.qcut(d[k], bins, labels=False, duplicates="drop") for k in params}
        for claim in held:
            y = held[claim].astype(float)
            if y.nunique() < 2:
                continue
            by = {k: y.groupby(b).mean() for k, b in binned.items()}
            # With hundreds of parameters the largest spreads are partly chance: keep only those above
            # three standard errors of a bin's share.
            noise = 3 * np.sqrt(y.mean() * (1 - y.mean()) * bins / len(y))
            best = sorted(by, key=lambda k: by[k].max() - by[k].min(), reverse=True)[:top]
            rows += [
                dict(
                    claim=claim,
                    bottleneck_mode=mode,
                    spec=spec,
                    share=y.mean(),
                    rank=i + 1,
                    param=k,
                    spread=by[k].max() - by[k].min(),
                    share_low=by[k].iloc[0],
                    share_high=by[k].iloc[-1],
                    noise_floor=noise,
                )
                for i, k in enumerate(best)
                if by[k].max() - by[k].min() > noise
            ]
    return pd.DataFrame(rows)
