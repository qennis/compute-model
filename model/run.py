"""Entry point: python -m model.run --config configs/toy.yaml --steps <steps>

Runs the steps named by --steps (STEPS; default central, ensemble, morris) and writes their outputs to <runs_dir>/<run id>/
(--run-id, else the start time).
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.colors

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .core import apply_overrides, load_params, make_grid, values
from .scenarios import (
    claim_drivers,
    ensemble,
    metrics,
    morris,
    range_audit,
    regime_maps,
    robustness,
    run_scenarios,
    single_lever_table,
    sobol,
    stress,
    variant_cfg,
)

# Chart tokens (light surface). Series colours are assigned by entity, in fixed order.
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7"]
NEUTRAL = "#b9b8b2"
WEST_COLOURS = {
    "gate": NEUTRAL,
    "transformer": "#8a8983",
    "battery": "#52514e",
    "goes": "#6f6e69",
    "dy_magnet": "#3a3936",
    "electronics": "#a3a29c",
    "pv": "#bdbcb6",
    "inp": "#2b2a28",
    "gallium": "#5e5d59",
    "germanium": "#7c7b76",
    "faraday": "#96958f",
    "tungsten": "#b0afa9",
}
RETALIATION_STYLE = {"none": "-", "narrow": "--", "sweeping": ":"}

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK2,
        "text.color": INK,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "lines.linewidth": 2,
        "legend.frameon": False,
    }
)


def timeseries(results, grid, cfg):
    """One row per scenario and quarter: China's and the West's compute, Delta and the per-group diagnostics."""
    qs = grid.quarter_steps
    frames = []
    for name, r in results.items():
        z, w = r["china"], r["west"]
        cols = {
            "scenario": name,
            "quarter": [grid.labels[i] for i in qs],
            "q_since_cut": np.arange(len(qs)) - r["cut_quarter"],
            "C_Z": z["C"][qs],
            "C_W": w["C"][qs],
            "delta": r["delta"][qs],
            "d_china": r["d_china"][qs],
            "d_west": r["d_west"][qs],
        }
        for g in z["U"]:
            for v in "WD":
                cols[f"U_{g}_{v}"] = z["U"][g][v][qs]
                cols[f"N_{g}_{v}"] = z["N"][g][v][qs]
            cols[f"util_{g}"] = z["util"][g][qs]
            cols[f"chipcap_{g}"] = z["chips"][g][qs]  # capacity in chips per quarter
        for part, q in z["Q"].items():
            cols[f"Q_{part}"] = q[qs]
            cols[f"a_{part}"] = z["a"][part][qs]
        for j, x in w["X"].items():
            cols[f"X_{j}"] = x[qs]
        for layer, x in w.get("hw", {}).items():  # West hardware in service by layer (west_hardware)
            cols[f"hw_{layer}"] = x[qs]
        cols["N_W"] = w["N_W"][qs]
        cols.update(
            W_L=z["W_L"][qs],
            H=z["H"][qs],
            N_Z=z["N_Z"][qs],
            chip_rate=z["chip_rate"][qs],
            P_W=w["P_W"][qs],
            P_W_compute=w["P_compute"][qs],
            P_W_storage=w["P_storage"][qs],
            B_W=w["B_W"][qs],
            bind_china=[z["bind"][i] for i in qs],
            bind_part=[z["limit"][z["bind"][i]][i] for i in qs],
            bind_west=[w["bind"][i] for i in qs],
        )
        frames.append(pd.DataFrame(cols))
    return pd.concat(frames, ignore_index=True)


def _year_axis(ax, quarters):
    ticks = [i for i, q in enumerate(quarters) if q.endswith("Q1")]
    ax.set_xticks(ticks, [quarters[i][:4] for i in ticks])
    ax.set_xlim(0, len(quarters) - 1)


def plot_delta(ts, cfg, path, since_cut=False):
    """Delta for all scenarios, against calendar time or against quarters since the cut."""
    base = ts[ts.scenario == "0"]
    quarters = base.quarter.tolist()
    cut = int(-base.q_since_cut.iloc[0])
    x = base.q_since_cut.to_numpy() if since_cut else np.arange(len(quarters))
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.axhline(0, color=INK2, lw=0.8)
    ax.axvline(0 if since_cut else cut, color=INK2, lw=0.8, ls=(0, (1, 3)))
    allied = list(cfg["scenarios"]["allied"])
    for name, g in ts[ts.scenario != "0"].groupby("scenario", sort=False):
        a, _, r = name.partition("-")
        ax.plot(x, g.delta, color=SERIES[allied.index(a)], ls=RETALIATION_STYLE[r or "none"])
    for a in allied:  # direct label at the end of the no-retaliation line
        ax.annotate(a, (x[-1], ts[ts.scenario == a].delta.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=INK)
    handles = [
        Line2D([], [], color=SERIES[i], label=f"{a}: " + ", ".join(f"{k} {v:g}" if not isinstance(v, str) else f"{k} = {v}" for k, v in c.items()))
        for i, (a, c) in enumerate(cfg["scenarios"]["allied"].items())
    ]
    handles += [Line2D([], [], color=INK2, ls=s, label=f"retaliation: {r}") for r, s in RETALIATION_STYLE.items()]
    ax.legend(handles=handles, loc="lower left", fontsize=9)
    if since_cut:
        ax.set_xlim(x[0], x[-1])
        ax.set_xlabel(f"quarters since the cut ({quarters[cut]})")
    else:
        _year_axis(ax, quarters)
        ax.annotate(f"cut starts {quarters[cut]}", (cut, ax.get_ylim()[0]), xytext=(4, 4), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_ylabel("Δ (log points)")
    ax.set_title("Δ by scenario. Below zero: China lost more compute than the West, each against its own baseline")
    fig.text(0.01, 0.01, "Toy model, placeholder parameters. Not an estimate.", color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 0.97, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _strip(ax, row, labels, colours):
    """One row of a categorical strip: a coloured run per stretch of equal labels, labelled in place."""
    start = 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            ax.broken_barh([(start - 0.5, i - start)], (row - 0.36, 0.72), color=colours[labels[start]], edgecolor=SURFACE, linewidth=2)
            if i - start >= 0.55 * len(labels[start]):  # label in place only where it fits
                ax.text(
                    (start + i - 1) / 2,
                    row,
                    labels[start],
                    ha="center",
                    va="center",
                    fontsize=8,
                    color=INK if sum(matplotlib.colors.to_rgb(colours[labels[start]])) > 1.2 else SURFACE,
                )
            start = i


def plot_decomposition(ts, cfg, path):
    """Delta split into its China and West sides for the decomposition scenario, with strips of what binds beneath."""
    name = cfg["outputs"]["decomposition_scenario"]
    g = ts[ts.scenario == name].reset_index(drop=True)
    quarters = g.quarter.tolist()
    x = range(len(quarters))
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, height_ratios=[3, 1.1])
    ax.axhline(0, color=INK2, lw=0.8)
    ax.plot(x, g.d_china, color=SERIES[0], label="China side: ln(C_Z / C_Z baseline)")
    ax.plot(x, -g.d_west, color=SERIES[1], label="West side: −ln(C_W / C_W baseline)")
    ax.plot(x, g.delta, color=INK, lw=2.5, label="Δ = sum of the two")
    for y, text in [(g.d_china.iloc[-1], "China"), (-g.d_west.iloc[-1], "West"), (g.delta.iloc[-1], "Δ")]:
        ax.annotate(text, (len(quarters) - 1, y), xytext=(6, 0), textcoords="offset points", va="center")
    ax.legend(loc="lower left", fontsize=9)
    ax.set_ylabel("log points")
    ax.set_title(f"{name}: contribution of each side to Δ, and what binds")

    china = [f"{grp} · {part}" if part else f"{grp} (fleet size)" for grp, part in zip(g.bind_china, g.bind_part.fillna(""))]
    west = g.bind_west.tolist()
    groups = list(cfg["china"]["groups"])
    colours = {lab: SERIES[groups.index(lab.split(" ")[0])] for lab in china}
    colours.update(WEST_COLOURS)
    _strip(bx, 1, china, colours)
    _strip(bx, 0, west, colours)
    bx.set_yticks([1, 0], ["China: binding group · short part", "West: binding gate or input"])
    bx.set_ylim(-0.5, 1.5)
    bx.grid(False)
    seen = list(dict.fromkeys(china + west))
    bx.legend(handles=[Patch(color=colours[s], label=s) for s in seen], loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=4, fontsize=8)
    _year_axis(bx, quarters)
    fig.tight_layout(rect=(0, 0, 0.96, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_binding(ts, cfg, path):
    """China's chip output against baseline, each quarter coloured by the group that binds."""
    names = cfg["outputs"]["binding_scenarios"]
    groups = list(cfg["china"]["groups"])
    base = ts[ts.scenario == "0"].reset_index(drop=True)
    quarters = base.quarter.tolist()
    base_out = base.chip_rate
    fig, axes = plt.subplots(len(names), 1, figsize=(10, 3.1 * len(names) + 0.8), sharex=True, squeeze=False)
    for ax, name in zip(axes[:, 0], names):
        g = ts[ts.scenario == name].reset_index(drop=True)
        rel = g.chip_rate / base_out
        ax.bar(range(len(quarters)), rel, width=0.82, color=[SERIES[groups.index(b)] for b in g.bind_china])
        ax.axhline(1, color=INK2, lw=0.8)
        ax.axvline(-g.q_since_cut.iloc[0] - 0.5, color=INK2, lw=0.8, ls=(0, (1, 3)))
        ax.set_ylim(0, 1.08)
        ax.set_ylabel("chip output / baseline")
        ax.set_title(f"{name}: China chip output per quarter (central run), coloured by the weakest tool group")
        ax.grid(axis="x", visible=False)
    seen = [grp for grp in groups if (ts[ts.scenario.isin(names)].bind_china == grp).any()]
    fig.legend(handles=[Patch(color=SERIES[groups.index(grp)], label=grp) for grp in seen], loc="lower center", ncol=len(seen), fontsize=9)
    _year_axis(axes[-1, 0], quarters)
    axes[-1, 0].set_xlim(-0.6, len(quarters) - 0.4)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_bands(bands, cfg, path, series, ylabel):
    """Median and 5-95% band across parameter draws, one panel per allied cut (no retaliation)."""
    names = [a for a in cfg["scenarios"]["allied"] if a in set(bands.scenario)]
    fig, axes = plt.subplots(1, len(names), figsize=(max(9.5, 4.4 * len(names)), 4.2), sharey=True, squeeze=False)
    for i, (ax, name) in enumerate(zip(axes[0], names)):
        b = bands[(bands.scenario == name) & (bands.series == series)].reset_index(drop=True)
        x = range(len(b))
        ax.fill_between(x, b.p05, b.p95, color=SERIES[i], alpha=0.18, linewidth=0, label="5–95% of draws")
        ax.fill_between(x, b.p25, b.p75, color=SERIES[i], alpha=0.32, linewidth=0, label="25–75%")
        ax.plot(x, b.p50, color=SERIES[i], label="median")
        ax.axhline(1 if series.startswith("output") else 0, color=INK2, lw=0.8)
        ax.set_title(name)
        ticks = [k for k, q in enumerate(b.quarter) if q.endswith("Q1")]
        ax.set_xticks(ticks, [b.quarter[k][:4] for k in ticks])
        ax.set_xlim(0, len(b) - 1)
        ax.legend(loc="lower left", fontsize=8)
    axes[0][0].set_ylabel(ylabel)
    n = cfg["stochastic"]["draws"]
    fig.suptitle(
        f"{ylabel}: {n} draws of all ranged parameters (triangular), same draw for baseline and scenario", x=0.01, ha="left", fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_morris(mo, cfg, metrics_shown, path, title):
    """mu* against sigma, one panel per scenario and metric, top parameters labelled."""
    scenarios = cfg["outputs"]["sensitivity_scenarios"]
    top = cfg["morris"]["top_labels"]
    fig, axes = plt.subplots(len(metrics_shown), len(scenarios), squeeze=False, figsize=(4.6 * len(scenarios), 4.3 * len(metrics_shown) + 0.6))
    for i, metric in enumerate(metrics_shown):
        for j, sc in enumerate(scenarios):
            ax = axes[i][j]
            d = mo[(mo.scenario == sc) & (mo.metric == metric)].sort_values("mu_star", ascending=False)
            hi = max(d.mu_star.max(), d.sigma.max() * 1.9) * 1.08 or 1.0  # headroom for the key
            ax.plot([0, hi], [0, hi], color=GRID, lw=1)  # sigma = mu*: effects as variable as they are large
            ax.scatter(d.mu_star[top:], d.sigma[top:], s=16, color=NEUTRAL, linewidths=0)
            ax.scatter(d.mu_star[:top], d.sigma[:top], s=34, color=SERIES[0], edgecolors=SURFACE, linewidths=1)
            for k, row in enumerate(d.head(top).itertuples()):
                ax.annotate(f"{k + 1}", (row.mu_star, row.sigma), xytext=(4, 3), textcoords="offset points", fontsize=8)
            ax.text(
                0.02,
                0.98,
                "\n".join(f"{k + 1}  {prm}" for k, prm in enumerate(d.param.head(top))),
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=6.5,
                color=INK2,
                linespacing=1.25,
            )
            ax.set_xlim(0, hi)
            ax.set_ylim(0, hi)
            ax.set_title(f"{sc}: {metric}", fontsize=10)
            if i == len(metrics_shown) - 1:
                ax.set_xlabel("μ* (mean |elementary effect|)")
            if j == 0:
                ax.set_ylabel("σ (interaction / nonlinearity)")
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def factors_only(df):
    """A Morris or Sobol frame without the rows it lists as no factors (screened_out: unread or tied rows). A frame without
    the column passes whole."""
    return df[df.screened_out.fillna("") == ""].drop(columns="screened_out") if "screened_out" in df else df


def morris_rank(mo):
    """Parameters ranked by mean mu* across the calendar-date Delta outputs.

    Also the same at fixed quarters since the cut (which takes out the mechanical effect of
    the cut date) and for time-to-50%.
    """
    kind = np.where(
        mo.metric.str.startswith("delta_cut"),
        "since_cut",
        np.where(mo.metric.str.startswith("delta"), "calendar", np.where(mo.metric.str.startswith("west"), "west", "t50")),
    )
    mean = lambda k, col: mo[kind == k].groupby("param")[col].mean()
    out = pd.DataFrame(
        dict(
            mu_star_delta=mean("calendar", "mu_star"),
            sigma_delta=mean("calendar", "sigma"),
            mu_star_conf=mean("calendar", "mu_star_conf"),
            mu_star_delta_since_cut=mean("since_cut", "mu_star"),
            mu_star_west=mean("west", "mu_star"),  # the West term alone, since the cut
            mu_star_t50_quarters=mean("t50", "mu_star"),
        )
    )
    out = out.join(mo.drop_duplicates("param").set_index("param")[["block", "placeholder", "ledger_id"]])
    return out.sort_values("mu_star_delta", ascending=False).reset_index()


def plot_regime_maps(maps, table, cfg, path):
    """One panel per configured map; the current central is marked."""
    specs = cfg["regime_maps"]["maps"]
    cols = 4
    rows = -(-len(specs) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.3 * cols, 3.9 * rows), squeeze=False)
    labels = {
        "west_18": "West term, 18q, sweeping retaliation",
        "A2_18": "China term, A2, 18q",
        "A3_18": "China term, A3, 18q",
        "regime": "weakest chain at baseline",
        "china_power_bound": "China at baseline",
    }
    for ax, m in zip(axes.flat, specs):
        d = maps[(maps.x_param == m["x"]) & (maps.y_param == m["y"]) & (maps.show == m["show"])]
        xs, ys = np.sort(d.x.unique()), np.sort(d.y.unique())
        grid_of = lambda col: d.pivot(index="y", columns="x", values=col).loc[ys, xs].to_numpy()  # noqa: B023
        if m["show"] in ("regime", "china_power_bound"):
            cats = d[m["show"]].map({True: "power-bound", False: "chip-bound"}) if m["show"] == "china_power_bound" else d[m["show"]]
            names = [c for c in ("hbm", "litho", "etch", "chip-bound", "power-bound") if c in set(cats)]
            z = d.assign(c=cats.map(names.index)).pivot(index="y", columns="x", values="c").loc[ys, xs].to_numpy()
            colours = [SERIES[i] for i in range(len(names))]
            ax.pcolormesh(xs, ys, z, cmap=matplotlib.colors.ListedColormap(colours), vmin=-0.5, vmax=len(names) - 0.5, shading="nearest")
            ax.legend(handles=[Patch(color=c, label=n) for c, n in zip(colours, names)], fontsize=7, loc="upper right", frameon=True)
        else:
            z = grid_of(m["show"])
            mesh = ax.pcolormesh(xs, ys, z, cmap="Blues_r", shading="nearest", vmax=0)
            fig.colorbar(mesh, ax=ax, shrink=0.85)
            tol = cfg["robustness"]["retaliation_tolerance"]
            if m["show"] == "west_18" and z.min() < -tol < z.max():
                ax.contour(xs, ys, z, levels=[-tol], colors=[INK], linewidths=1.2)  # where retaliation starts to matter
        ax.scatter(
            [float(table.value_central[m["x"]])], [float(table.value_central[m["y"]])], s=70, facecolors="none", edgecolors=INK, linewidths=1.8, zorder=4
        )
        ax.annotate("central", (float(table.value_central[m["x"]]), float(table.value_central[m["y"]])), xytext=(6, 6), textcoords="offset points", fontsize=8)
        ax.set_xlabel(m["x"], fontsize=8)
        ax.set_ylabel(m["y"], fontsize=8)
        ax.set_title(labels[m["show"]], fontsize=10)
        ax.grid(False)
    for ax in axes.flat[len(specs) :]:
        ax.axis("off")
    fig.suptitle(
        "Regime maps: two parameters over their full ranges, all others at central (black line: |West term| = retaliation tolerance)",
        x=0.01,
        ha="left",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_robustness(shares, cfg, path):
    """Share of draws in which each claim holds: one marker per structural variant."""
    rc = cfg["robustness"]
    claims = list(dict.fromkeys(shares.claim))[::-1]
    fig, ax = plt.subplots(figsize=(11, 0.34 * len(claims) + 1.8))
    ax.axvspan(rc["robust_share"], 1.0, color=SERIES[2], alpha=0.10, linewidth=0)
    ax.axvspan(0.0, rc["fragile_share"], color=NEUTRAL, alpha=0.18, linewidth=0)
    for i, mode in enumerate(rc["bottleneck_modes"]):
        for spec in rc["specs"]:
            d = shares[(shares.bottleneck_mode == mode) & (shares.spec == spec)].set_index("claim").share
            dy = (i - 1) * 0.22
            ax.scatter(
                d.reindex(claims),
                np.arange(len(claims)) + dy,
                s=38,
                color=SERIES[i] if spec == "default" else SURFACE,
                edgecolors=SERIES[i],
                linewidths=1.6,
                zorder=3,
            )
    verdict = shares.drop_duplicates("claim").set_index("claim").verdict
    ax.set_yticks(range(len(claims)), [f"{c}  [{verdict[c]}]" for c in claims], fontsize=8)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.7, len(claims) - 0.3)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(
        f"share of {int(shares.n_draws.iloc[0])} draws in which the claim holds (shaded: robust ≥ {rc['robust_share']}, fragile < {rc['fragile_share']})"
    )
    handles = [Line2D([], [], marker="o", ls="", color=SERIES[i], label=f"bottleneck: {m}") for i, m in enumerate(rc["bottleneck_modes"])]
    handles += [
        Line2D([], [], marker="o", ls="", color=INK2, label="default (signed-off flags)"),
        Line2D([], [], marker="o", ls="", markerfacecolor=SURFACE, color=INK2, label="spec_v1"),
    ]
    fig.legend(handles=handles, loc="lower center", fontsize=8, ncol=5)
    fig.suptitle("Robustness of the headline claims across parameter draws and structural variants", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=(0, 0.035, 1, 0.975))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def summary(results, grid, cfg, stamp):
    """The central run's summary (summary.json): each scenario's series and metrics at the reported quarters."""
    qs = grid.quarter_steps
    r4 = lambda a: [round(float(x), 6) for x in a[qs]]
    cut = results["0"]["cut_quarter"]
    out = {
        "schema_version": 2,
        "run": stamp,
        "model": "MATCH toy (deterministic, placeholder parameters)",
        "quarters": [grid.labels[i] for i in qs],
        "cut_start": grid.labels[qs[cut]],
        "quarters_since_cut": [int(i - cut) for i in range(len(qs))],
        "metric_quarters": cfg["outputs"]["metric_quarters"],
        "metric_quarters_since_cut": cfg["outputs"]["metric_quarters_since_cut"],
        "scenarios": {},
    }
    c0z, c0w = results["0"]["china"]["C"], results["0"]["west"]["C"]
    for name, r in results.items():
        out["scenarios"][name] = {
            "c_A": r["c_A"],
            "c_Z": r["c_Z"],
            "series": {
                "delta": r4(r["delta"]),
                "d_china": r4(r["d_china"]),
                "d_west": r4(r["d_west"]),
                "C_Z_rel": r4(r["china"]["C"] / c0z),
                "C_W_rel": r4(r["west"]["C"] / c0w),
                "bind_china": [r["china"]["bind"][i] for i in qs],
                "bind_west": [r["west"]["bind"][i] for i in qs],
            },
            "metrics": metrics(r, grid, cfg),
        }
    return out


# The steps before p2 are the A1/A2/A3 family (the toy scenarios, kept for the code path). p2, p4, p5 and p6 each read the scenarios
# of their config block (phase2, phase4, phase5, phase6); the canonical run's steps are listed in docs/methods/MATH.md section 1.
# The audit and robustness steps write RANGE_AUDIT.csv and ROBUSTNESS.csv to the run folder only (the canonical run is the database
# view canonical_run).
STEPS = (
    "central",
    "ensemble",
    "morris",
    "sobol",
    "stress",
    "robustness",
    "audit",
    "maps",
    "p2",
    "p2robust",
    "p2sens",
    "p4",
    "p4robust",
    "p4sens",
    "p5",
    "p5robust",
    "p5sens",
    "p6",
    "p6robust",
    "p6sens",
    "p7chain",
    "p8chain",
    "p8bchain",
    "p8bheadline",
    "p8bcounsel",
    "hcdepth",
    "hcheld",
)


def mark(section):
    """A time stamp in the log at the start of a section (pipeline.perf.timing reads them: docs/perf)."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {section}", flush=True)


def main():
    """Run the steps named by --steps and write their outputs to a run folder."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/toy.yaml")
    ap.add_argument("--steps", default="central,ensemble,morris", help=f"comma-separated, from: {', '.join(STEPS)} (default: central,ensemble,morris)")
    ap.add_argument("--variant", default="default", help="a named variant from the config, e.g. spec_v1")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a config value, e.g. --set model.bottleneck_mode=ces")
    ap.add_argument(
        "--continue",
        dest="continue_run",
        action="store_true",
        help="add these steps to a run folder an earlier call of the same run started (the pipeline runs the canonical steps "
        "as two jobs: docs/perf); its config and parameter table must be this call's, byte for byte",
    )
    ap.add_argument(
        "--run-id", default=None, help="name of the run folder under runs_dir (default: the start time); the pipeline names its runs by content hash"
    )
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))

    def apply_sets(only_model=False):
        for item in args.set:
            key, value = item.split("=", 1)
            if only_model and not key.startswith("model."):
                continue
            node = cfg
            *path, last = key.split(".")
            for k in path:
                node = node[k]
            node[last] = yaml.safe_load(value)

    apply_sets()
    cfg = variant_cfg(cfg, args.variant)
    apply_sets(only_model=True)  # an explicit --set model.<flag> wins over the same flag in --variant
    steps = args.steps.split(",")
    assert set(steps) <= set(STEPS), f"unknown step in {steps}"
    assert "morris" in steps or not {"sobol", "stress"} & set(steps), "sobol and stress need morris in the same run"
    from . import depthslices, heldslices, p2out, p4out, p5out, p6out, p7out, p8bout, phase2, ties, verdicts

    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    grid = make_grid(cfg["horizon"])
    stamp = args.run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    out = Path(cfg["runs_dir"]) / stamp
    out.mkdir(parents=True, exist_ok=args.run_id is not None)  # a named folder may exist (the pipeline creates it), but empty
    config_text = yaml.safe_dump(dict(cfg, variant=args.variant), sort_keys=False)
    if args.continue_run:  # the same run's later steps: the folder must hold this run's config and parameters, nothing else of ours
        assert args.run_id and (out / "config.yaml").read_text() == config_text, f"{out} holds another run's config"
        assert (out / "params_used.csv").read_text() == table.to_csv(), f"{out} holds another run's parameter table"
    else:
        assert not [f for f in out.iterdir() if not f.name.startswith(".")], f"{out} is not empty"
        (out / "config.yaml").write_text(config_text)
        table.to_csv(out / "params_used.csv")
    print(f"writing {out}/ (variant {args.variant}, bottleneck {cfg['model']['bottleneck_mode']})")
    if "p6robust" in steps:
        robust_table_draws(cfg)  # a draws table too large to hold stops the run here, not hours in (docs/perf/PERF_LOG.md)

    if "central" in steps:  # deterministic run at central values: a diagnostic, not the headline
        results = run_scenarios(values(table), cfg, grid)
        ts = timeseries(results, grid, cfg)
        ts.to_csv(out / "timeseries.csv", index=False)
        plot_delta(ts, cfg, out / "delta_central.png")
        plot_delta(ts, cfg, out / "delta_central_since_cut.png", since_cut=True)
        if cfg["outputs"].get("decomposition_scenario"):
            plot_decomposition(ts, cfg, out / "decomposition.png")
        plot_binding(ts, cfg, out / "binding_china.png")
        (out / "summary.json").write_text(json.dumps(summary(results, grid, cfg, stamp), indent=1))
        for d in cfg["outputs"].get("single_lever_tables", []):  # diagnostic, e.g. each JP item on top of A2
            single_lever_table(values(table), cfg, grid, d["base"], d["lever"]).to_csv(out / f"levers_{d['lever']}_on_{d['base']}.csv", index=False)

    if "ensemble" in steps:  # the headline outputs
        bands, draws = ensemble(table, cfg, grid)
        bands.to_csv(out / "ensemble_bands.csv", index=False)
        draws.to_csv(out / "ensemble_draws.csv", index=False)
        plot_bands(bands, cfg, out / "delta.png", "delta", "Δ (log points)")
        plot_bands(bands, cfg, out / "output_bands.png", "output_vs_start", "Chip output / its level at the start")
        head = draws.groupby("scenario", sort=False).agg(
            **{f"{c}_{q}": (c, lambda s, q=q: s.quantile(q)) for c in draws.columns if c.startswith("delta_cut+") for q in (0.05, 0.5, 0.95)},
            share_half=("t50_reached", "mean"),
        )
        print(head.to_string(float_format="{:.3f}".format))
        print("baseline regime, share of draws:", draws[draws.scenario == draws.scenario.iloc[0]].regime.value_counts(normalize=True).round(3).to_dict())

    if "morris" in steps:
        mo, runs = morris(table, cfg, grid)
        mo.to_csv(out / "morris.csv", index=False)
        mo = factors_only(mo)  # the rows it lists as no factors (screened_out) are not ranked
        rank = morris_rank(mo)
        rank.to_csv(out / "morris_rank.csv", index=False)
        n = f"{cfg['morris']['trajectories']} trajectories, {cfg['morris']['levels']} levels, {runs} model runs"
        plot_morris(
            mo,
            cfg,
            [f"delta_{q}" for q in cfg["outputs"]["metric_quarters"]],
            out / "morris.png",
            f"Morris screening of Δ ({n}); top {cfg['morris']['top_labels']} numbered",
        )
        plot_morris(
            mo,
            cfg,
            ["t50_q_since_cut"],
            out / "morris_t50.png",
            "Morris screening of quarters from the cut until China's compute is half of baseline (censored at the horizon)",
        )
        since = rank.sort_values("mu_star_delta_since_cut", ascending=False).head(10)
        print("top Morris, since cut:", ", ".join(f"{r.param} ({r.mu_star_delta_since_cut:.3f})" for r in since.itertuples()))

    if "sobol" in steps:  # variance shares for the parameters Morris ranks highest
        top = rank.sort_values("mu_star_delta_since_cut", ascending=False).param.head(cfg["sobol"]["top_params"]).tolist()
        top += [k for k in rank.sort_values("mu_star_west", ascending=False).param.head(cfg["sobol"].get("top_west", 0)) if k not in top]
        so, runs = sobol(table, cfg, grid, top)
        so.to_csv(out / "sobol.csv", index=False)
        so = factors_only(so)
        known = db_grades(cfg)
        grades = pd.Series({k: known.get(k, "none") for k in so.param.unique()}, name="evidence_grade")
        west_only = so.scenario == "West, sweeping"
        narrow = so[~west_only].groupby("param").agg(ST=("ST", "mean"), ST_max=("ST", "max"), S1=("S1", "mean"), ST_conf=("ST_conf", "mean"))
        narrow = narrow.join(so[west_only].set_index("param").ST.rename("ST_west")).join(grades).sort_values("ST", ascending=False).reset_index()
        narrow.to_csv(out / "narrow_next.csv", index=False)
        print(f"Sobol ({runs} runs), mean total-order index over {', '.join(so.scenario[~west_only].unique())}; ST_west is the West term alone:")
        print(narrow.head(15).to_string(float_format="{:.3f}".format))
        print(narrow.sort_values("ST_west", ascending=False).head(15)[["param", "ST_west", "evidence_grade"]].to_string(float_format="{:.3f}".format))

    if "stress" in steps:  # removal tests on the ensemble; corners of the parameter box
        sweep = mo[(mo.scenario == "A3-sweeping") & (mo.metric == f"delta_cut+{cfg['outputs']['metric_quarters_since_cut'][-1]}q")]
        removal, corners = stress(table, cfg, grid, dict(zip(sweep.param, sweep.mu)))
        removal.to_csv(out / "stress_removal_draws.csv", index=False)
        corners.to_csv(out / "stress_corners.csv", index=False)
        ref = removal[removal.case == "as drawn"].set_index("draw")
        cols = [c for c in ref.columns if c.endswith("_18")]
        rows = []
        for case, g in removal[removal.case != "as drawn"].groupby("case", sort=False):
            diff = g.set_index("draw")[cols] - ref[cols]
            rows.append(
                pd.DataFrame(
                    dict(
                        case=case,
                        term=cols,
                        median_change=diff.median().values,
                        share_lower=(diff < -1e-3).mean().values,
                        share_higher=(diff > 1e-3).mean().values,
                        median_level=g[cols].median().values,
                    )
                )
            )
        summary_ = pd.concat(rows, ignore_index=True)
        summary_.to_csv(out / "stress_removal.csv", index=False)
        print(summary_.to_string(float_format="{:.3f}".format))
        print(corners[["case"] + cols].to_string(float_format="{:.3f}".format))
        print("ensemble extremes:", ref[cols].agg(["min", "max"]).round(3).to_dict())

    if "audit" in steps:  # every range, its evidence grade, and the regimes it spans
        mark("audit")
        audit = range_audit(table, cfg, grid, db_grades(cfg))
        audit.to_csv(out / "RANGE_AUDIT.csv", index=False)
        v = audit[audit.varied]
        print(
            f"{len(audit)} numeric parameters, {len(v)} varied; grades {v.evidence_grade.value_counts().to_dict()};",
            f"{int((v.wide_enough == False).sum())} too narrow; {int((v.spans_regime_change == True).sum())} span a regime change",  # noqa: E712 (elementwise, on columns that may hold NaN)
        )

    if "maps" in steps:
        maps = regime_maps(table, cfg, grid)
        maps.to_csv(out / "regime_maps.csv", index=False)
        plot_regime_maps(maps, table, cfg, out / "regime_maps.png")

    if "p2" in steps:  # texts of the bill, graded retaliation, delay in months over time
        p2out.write(table, cfg, grid, out)

    if "p2robust" in steps:  # the size claims under every structural variant, on the same draws
        shares, draws = phase2.robustness(table, cfg, grid)
        shares.to_csv(out / "ROBUSTNESS.csv", index=False)
        draws.to_csv(out / "p2_robustness_draws.csv", index=False)
        v = shares.drop_duplicates("claim")
        print("phase-2 claims:", v.verdict.value_counts().to_dict())
        print(v[v.verdict == "robust"][["claim", "min_share", "max_share"]].to_string(index=False))

    if "p2sens" in steps:  # Morris screening, then Sobol on the top parameters
        mo, runs = phase2.morris(table, cfg, grid)
        mo.to_csv(out / "p2_morris.csv", index=False)
        mo = factors_only(mo)
        top = []
        for name in phase2.OUTPUTS:  # the top parameters of every outcome, so both sides are in
            top += [k for k in mo[mo.output == name].sort_values("mu_star", ascending=False).param.head(cfg["sobol"]["top_west"]) if k not in top]
        so, runs = phase2.sobol(table, cfg, grid, top)
        so.to_csv(out / "p2_sobol.csv", index=False)
        so = factors_only(so)
        known = db_grades(cfg)
        wide = so.pivot(index="param", columns="output", values="ST")[list(phase2.OUTPUTS)]
        wide["evidence_grade"] = [known.get(k, "none") for k in wide.index]
        wide.sort_values(phase2.OUTPUTS[0], ascending=False).to_csv(out / "narrow_next.csv")
        for name in phase2.OUTPUTS:
            print(f"Sobol total order ({runs} runs), {name}:")
            print(wide.sort_values(name, ascending=False).head(10)[[name, "evidence_grade"]].to_string(float_format="{:.3f}".format))

    if "p4" in steps:  # the AI subfleet and reallocation, fade or brick x hold or fold, the ally lens
        p4out.write(table, cfg, grid, out)

    if "p4robust" in steps:  # the size claims under every structural variant, and what each expert-review mechanism moves
        c4 = p4out.cfg4(cfg)
        shares, draws = phase2.robustness(table, c4, grid)
        shares.to_csv(out / "ROBUSTNESS.csv", index=False)
        draws.to_csv(out / "p4_robustness_draws.csv", index=False)
        p4out.mechanism_effects(draws, [tuple(x) for x in c4["phase2"]["robust_pairs"]], c4["phase2"]["claim_quarters"], tol=ties.tol(cfg)).to_csv(
            out / "mechanism_effects.csv", index=False
        )
        v = shares.drop_duplicates("claim")
        print("phase-4 claims:", v.verdict.value_counts().to_dict())
        print(v[v.verdict == "robust"][["claim", "min_share", "max_share"]].to_string(index=False))

    if "p4sens" in steps:  # Morris screening, then Sobol on the top parameters (p4out.cfg4 scenarios)
        c4 = p4out.cfg4(cfg)
        mo, runs = phase2.morris(table, c4, grid)
        mo.to_csv(out / "p4_morris.csv", index=False)
        mo = factors_only(mo)
        top = []
        for name in phase2.OUTPUTS4:
            top += [k for k in mo[mo.output == name].sort_values("mu_star", ascending=False).param.head(cfg["sobol"]["top_west"]) if k not in top]
        so, runs = phase2.sobol(table, c4, grid, top)
        so.to_csv(out / "p4_sobol.csv", index=False)
        so = factors_only(so)
        known = db_grades(cfg)
        wide = so.pivot(index="param", columns="output", values="ST")[list(phase2.OUTPUTS4)]
        wide["evidence_grade"] = [known.get(k, "none") for k in wide.index]
        wide.sort_values(phase2.OUTPUTS4[0], ascending=False).to_csv(out / "narrow_next.csv")
        for name in phase2.OUTPUTS4:
            print(f"Sobol total order ({runs} runs), {name}:")
            print(wide.sort_values(name, ascending=False).head(10)[[name, "evidence_grade"]].to_string(float_format="{:.3f}".format))

    if "p5" in steps:  # fade + hold and fade + fold by policy, fold by country, the rest's cost, the ally lens
        p5out.write(table, cfg, grid, out)

    if "p5robust" in steps:  # the size claims under every structural variant, and what each new default and mechanism moves
        c5 = p5out.cfg5(cfg)
        shares, draws = phase2.robustness(table, c5, grid)
        shares.to_csv(out / "ROBUSTNESS.csv", index=False)
        draws.to_csv(out / "p5_robustness_draws.csv", index=False)
        specs5 = [s for s in c5["phase2"]["specs"] if s != "default"]
        p4out.mechanism_effects(draws, [tuple(x) for x in c5["phase2"]["robust_pairs"]], c5["phase2"]["claim_quarters"], specs5, ties.tol(cfg)).to_csv(
            out / "mechanism_effects5.csv", index=False
        )
        v = shares.drop_duplicates("claim")
        print("phase-5 claims:", v.verdict.value_counts().to_dict())
        print(v[v.verdict == "robust"][["claim", "min_share", "max_share"]].to_string(index=False))

    if "p5sens" in steps:  # Morris screening, then Sobol on the top parameters (p5out.cfg5 scenarios)
        c5 = p5out.cfg5(cfg)
        mo, runs = phase2.morris(table, c5, grid)
        mo.to_csv(out / "p5_morris.csv", index=False)
        mo = factors_only(mo)
        names = phase2.outputs(c5)
        top = []
        for name in names:
            top += [k for k in mo[mo.output == name].sort_values("mu_star", ascending=False).param.head(cfg["sobol"]["top_west"]) if k not in top]
        so, runs = phase2.sobol(table, c5, grid, top)
        so.to_csv(out / "p5_sobol.csv", index=False)
        so = factors_only(so)
        known = db_grades(cfg)
        wide = so.pivot(index="param", columns="output", values="ST")[list(names)]
        wide["evidence_grade"] = [known.get(k, "none") for k in wide.index]
        wide.sort_values(names[0], ascending=False).to_csv(out / "narrow_next.csv")
        for name in names:
            print(f"Sobol total order ({runs} runs), {name}:")
            print(wide.sort_values(name, ascending=False).head(10)[[name, "evidence_grade"]].to_string(float_format="{:.3f}".format))

    if "p6" in steps:  # the p5 tables at every p x operating-point slice, the headline grid, the chain of changes
        mark("p6")
        p6out.write(table, cfg, grid, out)

    if "p6robust" in steps:  # the size claims under every spec, the slices among them (a robust claim holds at every slice)
        mark("p6robust")
        shares = p6robust(table, cfg, grid, out)
        # the two-sided verdicts beside the plan's, from the same table (ROBUSTNESS_VERDICTS.csv, ROBUSTNESS_FLOORS.csv; D-HC-11)
        rv, _ = verdicts.write(shares, cfg, out)
        v = shares.drop_duplicates("claim")
        print("phase-6 claims:", v.verdict.value_counts().to_dict(), "read two-sided:", rv.reading.value_counts().to_dict())
        print(v[v.verdict == "robust"][["claim", "min_share", "max_share"]].to_string(index=False))

    if "p6sens" in steps:  # Morris screening, then Sobol on the top parameters (lead slice: p central, defect-limited)
        mark("p6sens")
        c6 = dict(cfg, phase2=cfg["phase6"])
        mo, runs = phase2.morris(table, c6, grid)
        mo.to_csv(out / "p6_morris.csv", index=False)
        mo = factors_only(mo)
        names = phase2.outputs(c6)
        top = []
        for name in names:
            top += [k for k in mo[mo.output == name].sort_values("mu_star", ascending=False).param.head(cfg["sobol"]["top_west"]) if k not in top]
        mark("p6sens sobol")
        so, runs = phase2.sobol(table, c6, grid, top)
        so.to_csv(out / "p6_sobol.csv", index=False)
        so = factors_only(so)
        known = db_grades(cfg)
        wide = so.pivot(index="param", columns="output", values="ST")[list(names)]
        wide["evidence_grade"] = [known.get(k, "none") for k in wide.index]
        wide.sort_values(names[0], ascending=False).to_csv(out / "narrow_next.csv")
        for name in names:
            print(f"Sobol total order ({runs} runs), {name}:")
            print(wide.sort_values(name, ascending=False).head(10)[[name, "evidence_grade"]].to_string(float_format="{:.3f}".format))

    if "p7chain" in steps:  # the paired chain of effects (config phase7) from its reference run, one step per block, decision and fix
        mark("p7chain")
        p7out.chain(table, cfg, grid, out)

    if "p8chain" in steps:  # the same chain for config phase8 (its own reference run and changes)
        mark("p8chain")
        p7out.chain(table, cfg, grid, out, key="phase8", tag="chain8")

    if "p8bchain" in steps:  # the same chain for config phase8b
        mark("p8bchain")
        p7out.chain(table, cfg, grid, out, key="phase8b", tag="chain8b")

    if "p8bheadline" in steps:  # the S. 4281 pair across the certification scenarios and the BIS responses
        mark("p8bheadline")
        p8bout.headline(table, cfg, grid, out)

    if "p8bcounsel" in steps:  # the headline between each counsel question's readings
        mark("p8bcounsel")
        p8bout.counsel(table, cfg, grid, out)

    drawn: dict = {}  # hcdepth's drawn setting, which hcheld reads where it is the same run (model.heldslices.drawn)
    if "hcdepth" in steps:  # the headline and the S. 4281 decision at fixed retal.TC.depth, and its flip depth (D-HC-12)
        mark("hcdepth")
        depthslices.write(table, cfg, grid, out, drawn)

    if "hcheld" in steps:  # the headline with one row held (config held_slices), beside the drawn headline
        mark("hcheld")
        heldslices.write(table, cfg, grid, out, drawn)

    if "robustness" in steps:  # every structural variant on the same draws (the A1/A2/A3 family)
        shares, draws = robustness(table, cfg, grid)
        shares.to_csv(out / "ROBUSTNESS.csv", index=False)
        draws.to_csv(out / "robustness_draws.csv", index=False)
        claim_drivers(draws, cfg).to_csv(out / "claim_drivers.csv", index=False)
        plot_robustness(shares[shares.condition == "all draws"], cfg, out / "robustness.png")
        wide = shares[shares.condition == "all draws"].pivot_table(index=["claim", "verdict"], columns=["bottleneck_mode", "spec"], values="share", sort=False)
        print(wide.to_string(float_format="{:.2f}".format))


# The draws table of p6robust (p6_robustness_draws.parquet: a row per draw and variant) is held whole before it is written, columns x
# draws x variants of floats: 1.25 GB at the canonical run's 1,000 draws, 125 GB at 100,000 (and ~51 GB of Parquet). Above this size
# the run stops at its start unless robustness.table_draws says how many of the first draws the table keeps (docs/perf/PERF_LOG.md).
ROBUST_TABLE_MAX_GB = 4.0


def robust_table_draws(cfg):
    """How many of the first draws p6robust's draws table keeps: robustness.table_draws, else every draw where
    the table fits ROBUST_TABLE_MAX_GB; raises otherwise (at the run's start: model.run's main). The shares, verdicts and mechanism
    effects read every draw whatever this says; the first draws of a larger sample are the smaller sample's (core.sample: one stream
    per parameter), so robustness.table_draws: 1000 keeps the canonical run's table, value for value."""
    from . import bseries

    n = cfg["stochastic"]["draws"]
    k = cfg["robustness"].get("table_draws")
    if k is not None:
        return min(int(k), n)
    pc = cfg["phase6"]
    gb = (
        len(bseries.robust_columns([tuple(x) for x in pc["robust_pairs"]], pc["claim_quarters"]))
        * n
        * len(cfg["robustness"]["bottleneck_modes"])
        * len(pc["specs"])
        * 8
        / 1e9
    )
    if gb > ROBUST_TABLE_MAX_GB:
        raise ValueError(
            f"p6robust: the draws table at {n} draws would hold {gb:.0f} GB (limit {ROBUST_TABLE_MAX_GB:g}): set "
            f"robustness.table_draws (e.g. --set robustness.table_draws=1000) to keep the first draws only"
        )
    return n


def p6robust(table, cfg, grid, out):
    """The p6robust step: ROBUSTNESS.csv, mechanism_effects6.csv and p6_robustness_draws.parquet, from the variants as they
    stream (phase2.robustness_streamed: never the draws x variants frame, which is 4.6 GB at 1,000 draws once joined and grows with
    the draws). The same files as phase2.robustness(joined=False) and p4out.mechanism_effects on its frame, byte for byte at the
    canonical run (docs/perf/PERF_LOG.md): the shares are the counts over the draws, each mechanism row reads the same two columns
    (the variant's and the default's, under the min rule, every draw in order), and the draws table, the first robust_table_draws
    of the draws (every draw unless robustness.table_draws says otherwise), is the frame robust_draws makes, written by
    write_robust_draws. Returns the shares."""
    from . import bseries, p4out, phase2, ties

    c6 = dict(cfg, phase2=cfg["phase6"])
    pc = c6["phase2"]
    pairs, ks = [tuple(x) for x in pc["robust_pairs"]], pc["claim_quarters"]
    variants = [(b, s) for b in c6["robustness"]["bottleneck_modes"] for s in pc["specs"]]
    specs6 = [s for s in pc["specs"] if s != "default"]
    mcols = p4out.mechanism_cols(pairs, ks)
    index = {c: j for j, c in enumerate(bseries.robust_columns(pairs, ks))}
    n_tab, tol = robust_table_draws(cfg), ties.tol(cfg)
    held: dict = {}  # spec -> its min-rule columns (mechanism_cols), kept only until the default's have come
    rows: dict = {}  # spec -> its mechanism rows
    tab: dict = {}  # the draws table: valsT (columns, draws, variants), bound and regime (variants, draws)

    def on_variant(v, variant, cols, bound, regime):
        bm, spec = variant
        if not tab:
            tab.update(
                valsT=np.empty((cols.shape[0], n_tab, len(variants))),
                bound=np.zeros((len(variants), n_tab), bool),
                regime=np.empty((len(variants), n_tab), dtype=object),
            )
        tab["valsT"][:, :, v], tab["bound"][v], tab["regime"][v] = cols[:, :n_tab], bound[:n_tab], regime[:n_tab]
        if bm == "min" and (spec == "default" or spec in specs6):
            held[spec] = {c: cols[index[c]].copy() for c in mcols}
            if "default" in held:
                ref = held["default"]
                for s in [s for s in held if s != "default"]:
                    rows[s] = p4out.mechanism_rows(s, held.pop(s), ref, pairs, ks, tol)

    shares, X, params = phase2.robustness_streamed(table, c6, grid, on_variant)
    shares.to_csv(out / "ROBUSTNESS.csv", index=False)
    pd.DataFrame([r for s in specs6 if s in rows for r in rows[s]]).to_csv(out / "mechanism_effects6.csv", index=False)
    # Parquet, not CSV (docs/perf/PERF_LOG.md): the draws joined to their parameters (495,000 rows at 1,000 draws), 6.7 GB as text and
    # read only by pipeline.runs.outputs; written without the joined pandas table (the same bytes: write_robust_draws)
    draws = bseries.robust_frame(tab["valsT"], tab["bound"], tab["regime"], variants, pairs, ks, n_tab)
    write_robust_draws(draws, X[:n_tab], params, out / "p6_robustness_draws.parquet")
    return shares


def write_robust_draws(draws, X, params, path):
    """draws.join(pd.DataFrame(X, columns=params), on="draw").to_parquet(path, index=False), the same bytes, without the joined pandas
    table: the Arrow table is built column by column, with the schema and pandas metadata pandas gives
    the joined table, and written as pandas writes it (pyarrow, snappy). A float column is the array pandas would convert (NaN as
    null, from_pandas, only where the column has a NaN: otherwise the same array, and the draws' own columns are not copied); every
    other column of the draws is converted by pandas itself; each parameter's column is its values gathered by draw."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    def floats(x):
        return pa.array(x, type=pa.float64(), from_pandas=bool(np.isnan(x).any()))

    X = np.asarray(X)
    schema = pa.Schema.from_pandas(draws.iloc[:1].join(pd.DataFrame(X[:1] if len(X) else X, columns=params), on="draw"), preserve_index=False)
    cols = [
        floats(np.ascontiguousarray(draws[c].to_numpy())) if draws[c].dtype == np.float64 else pa.Table.from_pandas(draws[[c]], preserve_index=False).column(0)
        for c in draws.columns
    ]
    at = draws["draw"].to_numpy()
    cols += [floats(X[at, j]) for j in range(len(params))]
    pq.write_table(pa.Table.from_arrays(cols, schema=schema), str(path), compression="snappy")


def db_grades(cfg):
    """Parameter name -> evidence grade (A-D or none), as the evidence database grades it: written for every parameter by
    pipeline.derivations.generate to the config's grades_file (context `main` rows only)."""
    g = pd.read_csv(cfg.get("grades_file", "evidence/tables/parameter_grades.csv"), dtype=str, keep_default_na=False)
    return dict(zip(g.name[g.context == "main"], g.grade[g.context == "main"]))


if __name__ == "__main__":
    main()
    mark("done")
