"""The West core's gate and its per-draw h100e / gw arrays for the results grid (SPEC_v1 sections 2-3; D-RS-C2-03, -05).

Runs the West block under model.west_core stockflow (model/west_core.py) on the shared draw index's draws: draw_parameters.parquet
when --draws names one (draws.batch_values; the table holds the core's rows in params/west_core.csv),
else core.sample on the combined table seed by seed (5 x 2,000, seed-major), which is the same draws as an index built from that
table (core.sample keys each row's stream by its name). For each draw: the no-shock baseline and every phase-6 retaliation text
(sunset false, the headline texts' setting), then

- the gate (validation/restructure/c2/gate.csv): US and West installed stock at end-2026 in B300e and H100e (p05, p10, p50, p90, p95)
  against CTS (US 16M, 11-21M p10-p90; US + allies 18M, 13-23M); end-2027 installed and powered (default and the installs variant
  `supply`) against CTS (US 42M, 35-50M); the end-2026 facility power, GW0, under both power settings (anchored: the row;
  margin: rated need; under either the power path's scale is west.chip_margin, D-RS-AL-01), against C1's 31 GW (15-49);
  the share of powered in installed at 2027Q4; and the share of draws that are chip-bound at 2027Q4, 2028Q4, 2030Q4;
- the per-draw arrays (build/west_core/levels.npz, not committed): h100e installed, in_use, added_q and gw installed_power,
  power_short, baseline / shocked by text, at the grid horizons q4..q28 after each draw's cut start and at 2027Q4, 2028Q4, 2030Q4;
- the West months under the flag beside the build-out's (validation/restructure/c2/months_compare.csv), same draws;
- with --a0 <grid tree>, the grid part (validation/restructure/c2/grid_part_c2.csv) through GridWriter.add_levels: side west,
  h100e in million H100e (as the China level cells), gw in GW, entry = combo = the library id of the text, grade D, provisional.

Usage: python -m pipeline.restructure.west_core_levels [--draws <draw_parameters.parquet>] [--a0 <tree>] [--n 2000] [--seeds 1 2 3 4 5]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "c2"
BUILD = ROOT / "build" / "west_core"
Q_H = (4, 8, 12, 16, 28)
CAL_H = ("2027Q4", "2028Q4", "2030Q4")
TEXTS = ("TC", "TCf", "R2w", "R2w6", "R3", "R4")
ENTRY = {
    "TC": "retal_tc",
    "TCf": "retal_tcf",
    "R2w": "retal_r2w",
    "R2w6": "retal_r2w6",
    "R3": "retal_r3",
    "R4": "retal_r4",
    "cowos30": "chain_cowos30",
    "cowos60": "chain_cowos60",
}  # chain cuts: no library entry yet (provisional ids)
CTS = {"us_2026": (11e6, 16e6, 21e6), "west_2026": (13e6, 18e6, 23e6), "us_2027": (35e6, 42e6, 50e6)}
C1_GW = (15.3201, 31.3289, 49.42)
RULED_GW = (25.0, 33.0, 45.0)  # the ruling (D-RS-C2-06): end-2026 US AI facility power
GRADE = "D"  # the weakest input on every West h100e / gw cell's path: west_core.ship_growth_yr (D) from 2028; build-out rows C


def _q(x, qs=(5, 10, 50, 90, 95)):
    return dict(zip([f"p{q:02d}" for q in qs], np.percentile(x, qs)))


def _setup():
    from model import core, west_core
    from model.scenarios import variant_cfg

    cfg0 = variant_cfg(yaml.safe_load(open(ROOT / "configs/toy.yaml")), "west_core_buildout")  # the build-out (D-RS-C2-14)
    cfg0["params_dir"] = str(ROOT / cfg0["params_dir"])  # the core's config is west_core.config(cfg0)
    cfg0 = dict(cfg0, phase2=dict(cfg0["phase6"]))
    grid = core.make_grid(cfg0["horizon"])
    return cfg0, grid, core, west_core


def _blocks(args, cfg, table):
    """[(seed, P)] the parameter sets by seed, from the index or core.sample."""
    from model import batch, core

    if args.draws:
        sys.path.insert(0, str(Path(args.a0).resolve())) if args.a0 else None
        import draws

        out = []
        for s in args.seeds:
            try:
                _, P = draws.batch_values(args.draws, table, seeds=[s])
            except KeyError:
                _, P = draws.batch_values(args.draws, table, module="west_core", seeds=[s])
            out.append((s, P))
        return out
    return [(s, batch.values_batch(table, *core.sample(table, args.n, s, *core.sampling_args(cfg)))) for s in args.seeds]


VARIANTS = {
    "anchored/min": {},
    "anchored/power": {"paths": "power"},
    "anchored/supply": {"paths": "supply"},  # diagnostics beside min
    "margin/min": {"power": "margin"},
    "evidence/min": {"power": "evidence"},
}
BIND_TEXTS = ("TC", "R4", "cowos30", "cowos60")
CHAIN = {"cowos30": {"cowos": 0.3}, "cowos60": {"cowos": 0.6}}


def main(argv=None) -> None:
    """Write the West core's gate and per-draw h100e / gw arrays."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws")
    ap.add_argument("--a0")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    a = ap.parse_args(argv)
    cfg0, grid, core, west_core = _setup()
    from model import bseries, bwest, phase2

    cfg = west_core.config(cfg0)
    cfgs = {v: west_core.config(cfg0, **kw) for v, kw in VARIANTS.items()}
    table = core.apply_overrides(core.load_params(cfg["params_dir"]), cfg.get("overrides"))
    _, R, _ = phase2.specs(cfg)
    texts = {t: {**R[t], "sunset": False} for t in TEXTS}
    labels = list(grid.labels)
    cal = [labels.index(h) for h in CAL_H]
    acc: dict = {}
    gate: dict = {}
    var: dict = {}
    cbq: dict = {}
    months: list = []
    push = lambda d, k, v: d.setdefault(k, []).append(np.asarray(v))  # noqa: E731
    for seed, P in _blocks(a, cfg, table):
        Pd = bseries.derived(P, cfg)
        cut = bseries.cut_steps(Pd, grid) // grid.spq
        rows = np.arange(len(cut))[:, None]
        at = lambda x, rows=rows, cut=cut: np.concatenate([x[rows, cut[:, None] + np.array(Q_H)[None, :]], x[:, cal]], axis=1)  # noqa: E731
        base = bwest.simulate(Pd, cfg, grid)
        pw = base["_bo"]["P_W"]
        levs = {vn: (base["west_core"] if vn == "anchored/min" else west_core.levels(Pd, c, grid, pw=pw)) for vn, c in cfgs.items()}
        for r in west_core.REGIONS:
            b = base["west_core"][r]
            push(gate, f"{r}|installed_end2026", b["installed_end2026"])
            push(gate, f"{r}|gw0_anchored", b["gw0"])
            push(gate, f"{r}|gw0_margin", levs["margin/min"][r]["gw0"])
            push(gate, f"{r}|need_gw_end2026_rated", b["need_gw_end2026_rated"])
            push(gate, f"{r}|kw_scale", b["kw_scale"])
            push(gate, f"{r}|gw_added_2027", b["gw"][:, labels.index("2027Q4")] - b["gw0"])
            push(gate, f"{r}|installed_end2027", b["installed"][:, labels.index("2027Q4")])
            push(gate, f"{r}|in_use_end2027", b["powered"][:, labels.index("2027Q4")])
            for tq in range(grid.n):
                push(cbq, f"baseline|{r}|{labels[tq]}", b["power_bound"][:, tq].astype(float))
            for hq in CAL_H:
                jq = labels.index(hq)
                for ln in ("installed", "power_capacity", "powered", "gw", "need_gw"):
                    push(var, f"paths|{r}|{ln}|{hq}", b[ln][:, jq])
            for vn, dd in levs.items():
                for hq in CAL_H:  # diagnostics
                    jq = labels.index(hq)
                    push(var, f"{vn}|{r}|installed|{hq}", dd[r]["installed"][:, jq])
                    push(var, f"{vn}|{r}|powered|{hq}", dd[r]["powered"][:, jq])
                    push(var, f"{vn}|{r}|installed_power|{hq}", dd[r]["gw"][:, jq])
        push(gate, "h100e_per_b300e", np.broadcast_to(Pd["west_core.h100e_per_b300e"], len(cut)))
        b = base["west_core"]["west"]
        lines0 = dict(
            installed=b["installed"],
            in_use=base["C_used"],
            added_q=b["added_q"],
            installed_power=b["gw"],
            power_short=b["power_short"],
            power_capacity=b["power_capacity"],
            power_bound=b["power_bound"].astype(float),
        )
        for k, v in lines0.items():
            push(acc, f"baseline|{k}", at(v))
        for t, cz in (texts | {k: {**v, "sunset": False} for k, v in CHAIN.items()}).items():
            s = bwest.simulate(Pd, cfg, grid, cz, base)
            w = s["west_core"]["west"]
            if t in BIND_TEXTS:
                for rr in west_core.REGIONS:
                    for tq in range(grid.n):
                        push(cbq, f"{t}|{rr}|{labels[tq]}", s["west_core"][rr]["power_bound"][:, tq].astype(float))
            push(acc, f"{t}|power_capacity", at(w["power_capacity"]))
            lines = dict(
                installed=w["installed"],
                in_use=s["C_used"],
                added_q=w["added_q"],
                installed_power=w["gw"],
                power_short=w["power_short"],
                power_bound=w["power_bound"].astype(float),
            )
            for k, v in lines.items():
                push(acc, f"{t}|{k}", at(v))
            del s
        pick = bseries._picker(cut, len(grid.quarter_steps) - 1 - int(round(phase2.ranged_cut_high(cfg))), list(Q_H))
        runs = [
            (cfg0, "buildout", {(t, False): R[t] for t in TEXTS}),
            (cfg, "stockflow:min", {(t, False): R[t] for t in TEXTS} | {(t, False): cz for t, cz in CHAIN.items()}),
            (cfgs["anchored/power"], "diagnostic:power", {(t, False): cz for t, cz in CHAIN.items()}),
            (cfgs["anchored/supply"], "diagnostic:supply", {(t, False): cz for t, cz in CHAIN.items()}),
        ]
        for c, lab, tx in runs:
            d = bseries.west_delays(bseries.derived(P, c), c, grid, tx, ("installed", "used_trend", "used_flat"), pick)
            for (t, _), m in d.items():
                for meas, x in m.items():
                    for j, kq in enumerate(Q_H):
                        # bseries.west_delays returns quarters (series and relative_settings multiply by 3): months (D-RS-C2-16)
                        months.append(dict(model=lab, text=t, measure=meas, q=kq, seed=seed, values=3 * x[:, j]))
        print(f"seed {seed}: done", flush=True)
    G = {k: np.concatenate(v) for k, v in gate.items()}
    A = {k: np.concatenate(v) for k, v in acc.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(BUILD / "levels.npz", horizons=np.array([f"q{k}" for k in Q_H] + list(CAL_H)), **A)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    conv = G["h100e_per_b300e"]
    grows = []
    for r in west_core.REGIONS:
        specs = [
            (f"{r}|installed_end2026", "M B300e", conv * 1e6, CTS.get(f"{r}_2026")),
            (f"{r}|installed_end2026", "M H100e", 1e6, tuple(x * 2.5 for x in CTS[f"{r}_2026"])),
            (f"{r}|gw0_anchored", "GW", 1.0, RULED_GW if r == "us" else None),
            (f"{r}|gw0_anchored", "GW (vs C1)", 1.0, C1_GW if r == "us" else None),
            (f"{r}|gw0_margin", "GW", 1.0, RULED_GW if r == "us" else None),
            (f"{r}|need_gw_end2026_rated", "GW", 1.0, None),
            (f"{r}|kw_scale", "ratio", 1.0, None),
            (f"{r}|gw_added_2027", "GW", 1.0, None),
            (f"{r}|installed_end2027", "M B300e", conv * 1e6, CTS.get(f"{r}_2027")),
            (f"{r}|in_use_end2027", "M B300e", conv * 1e6, CTS.get(f"{r}_2027")),
        ]
        for k, unit, scale, ref in specs:
            x = G[k] / scale
            row = dict(quantity=k, unit=unit, n=len(x), **_q(x), mean=x.mean())
            if ref:
                lo, mid, hi = (v / 1e6 if unit.startswith("M") else v for v in ref)
                row |= dict(
                    ref_low=lo,
                    ref_central=mid,
                    ref_high=hi,
                    median_in_ref=bool(lo <= row["p50"] <= hi),
                    share_draws_in_ref=float(((x >= lo) & (x <= hi)).mean()),
                )
            grows.append(row)
    pd.DataFrame(grows).assign(git=sha).to_csv(OUT / "gate.csv", index=False, float_format="%.6g")
    V = {k: np.concatenate(v) for k, v in var.items()}
    vrows = []
    for key_, xv in V.items():
        vn, rg, ln, hq = key_.split("|")
        vunit = "GW" if ln in ("installed_power", "gw", "need_gw") else "M B300e"
        vdiv = 1.0 if vunit == "GW" else conv * 1e6
        vrows.append(dict(variant=vn, region=rg, line=ln, horizon=hq, unit=vunit, **_q(xv / vdiv), mean=(xv / vdiv).mean()))
    vdf = pd.DataFrame(vrows)
    vdf.assign(git=sha).to_csv(OUT / "levels_variants.csv", index=False, float_format="%.6g")
    rng = (
        vdf.groupby(["region", "line", "horizon", "unit"])
        .agg(p50_min=("p50", "min"), p50_max=("p50", "max"), p05_min=("p05", "min"), p95_max=("p95", "max"))
        .reset_index()
    )
    d0 = vdf[vdf.variant == "anchored/min"].set_index(["region", "line", "horizon"]).p50.rename("p50_default")
    rng[rng.line != "power_capacity"].join(d0, on=["region", "line", "horizon"]).assign(default="anchored/min", git=sha).to_csv(
        OUT / "levels_range.csv", index=False, float_format="%.6g"
    )
    brows = []
    for key_, xs in cbq.items():
        tx, rg, qq = key_.split("|")
        x = np.concatenate(xs)
        brows.append(dict(text=tx, region=rg, quarter=qq, power_bound_share=float(x.mean()), supply_bound_share=float(1 - x.mean()), n=len(x)))
    bdf = pd.DataFrame(brows)
    bdf.assign(setting="anchored/min", git=sha).to_csv(OUT / "binding_by_quarter.csv", index=False, float_format="%.6g")
    M = pd.DataFrame([dict(model=m["model"], text=m["text"], measure=m["measure"], q=m["q"], seed=m["seed"]) for m in months])
    vals = [m["values"] for m in months]
    mrows = []
    for key, g in M.groupby(["model", "text", "measure", "q"], sort=False):
        x = np.concatenate([vals[i] for i in g.index])
        mrows.append(dict(zip(["model", "text", "measure", "q"], key), n=len(x), **_q(x), mean=x.mean(), share_over_1m=float((x > 1 + 1e-9).mean())))
    pd.DataFrame(mrows).assign(git=sha).to_csv(OUT / "months_compare.csv", index=False, float_format="%.6g")
    hz = [f"q{k}" for k in Q_H] + list(CAL_H)
    srows = []
    for t in TEXTS + tuple(CHAIN):
        for line in ("installed", "in_use", "added_q", "installed_power", "power_short", "power_capacity", "power_bound"):
            b, s = A[f"baseline|{line}"], A[f"{t}|{line}"]
            unit = "GW" if line in ("installed_power", "power_short") else "share" if line == "power_bound" else "M H100e"
            div = 1e6 if unit == "M H100e" else 1.0
            for j, h in enumerate(hz):
                for lev, x in (("baseline", b[:, j]), ("shocked", s[:, j]), ("diff", s[:, j] - b[:, j])):
                    srows.append(dict(entry=ENTRY[t], line=line, unit=unit, horizon=h, level=lev, **_q(x / div, (5, 50, 95)), mean=(x / div).mean()))
    pd.DataFrame(srows).assign(git=sha).to_csv(OUT / "levels_summary.csv", index=False, float_format="%.6g")
    if a.a0:
        sys.path.insert(0, str(Path(a.a0).resolve()))
        from grid import GridWriter
        from grid.writer import summarise

        n = len(conv)
        w = GridWriter(run_id=f"c2-west-core-{sha}", module_sha=sha, n_draws=n)
        mv: dict = {}
        for i, m in enumerate(months):
            if m["model"] == "stockflow:min":
                mv.setdefault((m["text"], m["measure"], m["q"]), []).append(vals[i])
        side_rows = []
        for t in TEXTS + tuple(CHAIN):
            e = ENTRY[t]
            for line in ("installed", "in_use", "added_q"):  # million H100e, as the China level cells
                for j, h in enumerate(hz):
                    w.add_levels(
                        e, e, "west", "h100e", line, h, A[f"baseline|{line}"][:, j] / 1e6, A[f"{t}|{line}"][:, j] / 1e6, grade=GRADE, status="provisional"
                    )
            for line in ("installed_power", "power_short"):
                for j, h in enumerate(hz):
                    w.add_levels(e, e, "west", "gw", line, h, A[f"baseline|{line}"][:, j], A[f"{t}|{line}"][:, j], grade=GRADE, status="provisional")
            for meas, line in (("installed", "delay_installed"), ("used_trend", "delay_in_use_trend"), ("used_flat", "delay_in_use_flat")):
                for kq in Q_H:
                    w.add(e, e, "west", "months", line, f"q{kq}", np.concatenate(mv[(t, meas, kq)]), level="diff", grade=GRADE, status="provisional")
            # the two paths and the binding share: lines the grid's LINES do not hold (power_capacity, supply_capacity, binding_power_share)
            for line, key, div in (
                ("power_capacity", "power_capacity", 1e6),
                ("supply_capacity", "installed", 1e6),
                ("binding_power_share", "power_bound", 1.0),
            ):
                for j, h in enumerate(hz):
                    b, sh = A[f"baseline|{key}"][:, j] / div, A[f"{t}|{key}"][:, j] / div
                    for lev, x in (("baseline", b), ("shocked", sh), ("diff", sh - b)):
                        side_rows.append(
                            dict(
                                entry=e,
                                combo=e,
                                side="west",
                                axis="h100e",
                                level=lev,
                                line=line,
                                country="",
                                sector="",
                                firm="",
                                horizon=h,
                                **summarise(x),
                                grade=GRADE,
                                status="provisional",
                                run_id=f"c2-west-core-{sha}",
                                module_sha=sha,
                            )
                        )
        w.write(OUT / "grid_part_c2.csv")
        cols = list(pd.read_csv(OUT / "grid_part_c2.csv", nrows=0).columns)
        pd.DataFrame(side_rows).reindex(columns=cols).to_csv(OUT / "grid_part_c2_paths.csv", index=False)
    print("written:", OUT)


if __name__ == "__main__":
    main()
