"""Outputs of the p2 step (config block phase2): tables and charts written to a run folder (called from model.run)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import phase2, ties

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#8a8983"]
NOTE = "Toy model, mostly unsourced ranges. Shares are fractions of parameter draws, not probabilities."


def _fan(ax, b, colour, label=None):
    k = b.q_since_cut.to_numpy()
    ax.fill_between(k, b.p05, b.p95, color=colour, alpha=0.16, linewidth=0)
    ax.fill_between(k, b.p25, b.p75, color=colour, alpha=0.30, linewidth=0)
    ax.plot(k, b.p50, color=colour, label=label)
    ax.axhline(0, color=INK2, lw=0.8)


MEASURE_NAMES = {"installed": "installed compute (headline)", "used_trend": "compute in use, use share rising", "used_flat": "compute in use, use share flat"}


def plot_headline(bands, labels, pairs, path, title):
    """Relative delay in months against quarters since the cut: median and 5-95 / 25-75 bands. One row per pair, one panel
    per measure (installed compute and the two readings of compute in use, side by side)."""
    ms = list(MEASURE_NAMES)
    fig, axes = plt.subplots(len(pairs), len(ms), figsize=(4.3 * len(ms), 3.6 * len(pairs) + 0.8), sharey=True, sharex=True, squeeze=False)
    for row, (a, r) in zip(axes, pairs):
        b = bands[(bands.allied == a) & (bands.retaliation == r)]
        for ax, m in zip(row, ms):
            _fan(ax, b[b.series == f"relative_{m}"], SERIES[0], "median, 25-75%, 5-95%")
            ax.set_title(f"{a}, {r}: {MEASURE_NAMES[m]}", fontsize=9)
            ax.set_xlim(0, b.q_since_cut.max())
        row[0].set_ylabel("relative delay, months")
    for ax in axes[-1]:
        ax.set_xlabel("quarters since the cut")
    axes[0][0].legend(loc="upper left", fontsize=8)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.text(0.01, 0.005, NOTE + " Relative delay: China's less the West's.", color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_west(west, labels, path):
    """Share of draws in which the West's own delay passes one month, by retaliation level, against quarters since the cut."""
    fig, ax = plt.subplots(figsize=(9.5, 5))
    levels = list(dict.fromkeys(west.retaliation))
    for i, r in enumerate(levels):
        b = west[west.retaliation == r]
        ax.plot(b.q_since_cut, b.share_over_1_month, color=SERIES[i % len(SERIES)], ls="--" if r == "R4" else "-", label=f"{r}: {labels[r]}")
        last = b.share_over_1_month.iloc[-1]
        if last > 0.02:  # the levels near zero share one label below
            ax.annotate(r, (b.q_since_cut.iloc[-1], last), xytext=(5, 0), textcoords="offset points", va="center", fontsize=8)
    near_zero = [r for r in levels if west[west.retaliation == r].share_over_1_month.iloc[-1] <= 0.02]
    if near_zero:
        ax.annotate(", ".join(near_zero), (west.q_since_cut.max(), 0.0), xytext=(5, 0), textcoords="offset points", va="center", fontsize=8)
    ax.set_xlabel("quarters since the cut")
    ax.set_ylabel("share of draws with the West's delay over one month")
    ax.set_ylim(0, None)
    ax.set_xlim(0, west.q_since_cut.max())
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title("The West's own delay under each retaliation level (installed compute; R4 is a stress test)")
    fig.text(0.01, 0.01, NOTE, color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 0.95, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _heat(ax, grid_, months, ks, title):
    mesh = ax.pcolormesh(np.arange(len(ks) + 1), np.arange(len(months) + 1), grid_, cmap="Blues", vmin=0, vmax=1, edgecolors=SURFACE, linewidth=0.5)
    ax.set_yticks(np.arange(len(months)) + 0.5, [f"> {m}" for m in months])
    step = max(1, len(ks) // 8)
    ax.set_xticks(np.arange(0, len(ks), step) + 0.5, [str(k) for k in ks[::step]])
    for i in range(len(months)):
        for j in range(0, len(ks), step):
            ax.text(
                j + 0.5,
                i + 0.5,
                f"{grid_[i, j]:.2f}".lstrip("0") if grid_[i, j] < 1 else "1",
                ha="center",
                va="center",
                fontsize=7,
                color=INK if grid_[i, j] < 0.6 else SURFACE,
            )
    ax.set_title(title, fontsize=9)
    ax.grid(False)
    return mesh


def plot_exceedance(ex, labels, pairs, months, path, title, series="relative_installed"):
    """Heatmaps of the share of draws with the delay above X months, over X (rows) and quarters since the cut (columns)."""
    fig, axes = plt.subplots(1, len(pairs), figsize=(4.6 * len(pairs), 3.6), squeeze=False)
    for ax, (a, r) in zip(axes[0], pairs):
        d = ex[(ex.allied == a) & (ex.retaliation == r) & (ex.series == series)]
        g = d.pivot(index="months", columns="q_since_cut", values="share").loc[months]
        mesh = _heat(ax, g.to_numpy(), months, list(g.columns), f"{a}, {r}: {labels[r]}")
        ax.set_xlabel("quarters since the cut")
    axes[0][0].set_ylabel("relative delay, months")
    fig.colorbar(mesh, ax=axes[0].tolist(), shrink=0.8, label="share of draws")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_japan(band, ex, months, path, reading=""):
    """Japan adopts less Japan imposed: the paired relative delay and its exceedance shares."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.9), squeeze=False)
    ax = axes[0][0]
    _fan(ax, band, SERIES[0], "median, 25-75%, 5-95%")
    ax.set_title("Japan adopts less Japan imposed: relative delay, months", fontsize=9)
    ax.set_xlabel("quarters since the cut")
    ax.legend(loc="upper left", fontsize=8)
    for ax, col, name in (
        (axes[0][1], "share_above", "adopting adds more than X months"),
        (axes[0][2], "share_below", "adopting takes off more than X months"),
    ):
        g = ex.pivot(index="months", columns="q_since_cut", values=col).loc[months]
        mesh = _heat(ax, g.to_numpy(), months, list(g.columns), f"Share of draws in which {name}")
        ax.set_xlabel("quarters since the cut")
    fig.colorbar(mesh, ax=axes[0][1:].tolist(), shrink=0.8, label="share of draws")
    fig.suptitle(
        f"Does Japan adopting the controls, rather than having them imposed, change China's delay? ({reading}; installed compute, no retaliation, same draws)",
        x=0.01,
        ha="left",
        fontsize=11,
        fontweight="bold",
    )
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_lines(bands, pairs, names, path, title, series="relative_installed", ylabel="relative delay on installed compute, months (median)"):
    """Medians of several pairs on one axis, labelled at the line ends."""
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.axhline(0, color=INK2, lw=0.8)
    for i, ((a, r), name) in enumerate(zip(pairs, names)):
        b = bands[(bands.allied == a) & (bands.retaliation == r) & (bands.series == series)]
        ax.plot(b.q_since_cut, b.p50, color=SERIES[i % len(SERIES)], label=name)
        ax.annotate(name, (b.q_since_cut.iloc[-1], b.p50.iloc[-1]), xytext=(5, 0), textcoords="offset points", va="center", fontsize=8)
    ax.set_xlabel("quarters since the cut")
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, b.q_since_cut.max())
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title(title)
    fig.text(0.01, 0.01, NOTE, color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 0.82, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_concession(con, path):
    """The change in the relative delay (installed compute) from a concession, by channel, one panel per retaliation level."""
    con = con[con.measure == "installed"]
    levels = list(dict.fromkeys(con.retaliation))
    names = (
        ("via_implementation", "softer implementation of the Act (China's delay)"),
        ("via_chips", "looser chip licensing (China's delay)"),
        ("via_west", "retaliation eased (the West's delay)"),
        ("total", "total"),
    )
    fig, axes = plt.subplots(1, len(levels), figsize=(4.4 * len(levels), 4.4), sharey=True, squeeze=False)
    for ax, r in zip(axes[0], levels):
        d = con[con.retaliation == r]
        for i, (part, name) in enumerate(names):
            b = d[d.part == part]
            ax.plot(b.q_since_cut, b.p50, color=INK if part == "total" else SERIES[i], lw=2.4 if part == "total" else 2, label=name)
            ax.fill_between(b.q_since_cut, b.p25, b.p75, color=INK if part == "total" else SERIES[i], alpha=0.12, linewidth=0)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(f"{r}", fontsize=10)
        ax.set_xlabel("quarters since the cut")
    axes[0][0].set_ylabel("change in relative delay, months (median, 25-75%)")
    axes[0][0].legend(loc="lower left", fontsize=8)
    fig.suptitle(
        "What a concession does to the relative delay (installed compute), and through which channel", x=0.01, ha="left", fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_japan_dutch(by_q, path):
    """The Dutch lever against the Japanese one: medians and 5th percentiles by quarter, one panel per headline."""
    heads = list(dict.fromkeys(by_q.headline))
    fig, axes = plt.subplots(1, len(heads), figsize=(5.6 * len(heads), 4.4), sharey=True, squeeze=False)
    for ax, h in zip(axes[0], heads):
        b = by_q[by_q.headline == h]
        ax.plot(b.q_since_cut, b.dutch_p50, color=SERIES[0], label="Dutch lever: median")
        ax.plot(b.q_since_cut, b.dutch_p05, color=SERIES[0], ls=":", label="Dutch lever: 5th percentile")
        ax.plot(b.q_since_cut, b.japan_p50, color=SERIES[1], label="Japanese lever: median")
        ax.plot(b.q_since_cut, b.japan_p95, color=SERIES[1], ls=":", label="Japanese lever: 95th percentile")
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(h, fontsize=10)
        ax.set_xlabel("quarters since the cut")
        ax.set_xlim(0, b.q_since_cut.max())
    axes[0][0].set_ylabel("months of China's delay carried")
    axes[0][0].legend(loc="upper left", fontsize=8)
    fig.suptitle("What each lever carries on installed compute: the headline less the headline without it", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.text(0.01, 0.005, NOTE, color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_attribution(att, path):
    """Each item's median effect on the relative delay (installed compute) against quarters since the cut."""
    att = att[att.measure == "installed"]  # compute in use hides most single items behind idle capacity; both are in the table
    fig, ax = plt.subplots(figsize=(9.5, 5))
    items = att.groupby("item").p50.max().sort_values(ascending=False).index.tolist()
    for i, item in enumerate(items):
        b = att[att.item == item]
        ax.plot(b.q_since_cut, b.p50, color=SERIES[i % len(SERIES)], ls="-" if i < len(SERIES) else "--", label=item)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("quarters since the cut")
    ax.set_ylabel("months of China's delay (installed compute) lost if the item is left out (median)")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title("Japanese items under S. 4281: what each carries (one item off; items do not add up)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _q(d):
    q = np.quantile(d, phase2.QS, axis=0)
    return dict(q_since_cut=np.arange(d.shape[1]), p05=q[0], p25=q[1], p50=q[2], p75=q[3], p95=q[4], mean=d.mean(axis=0))


def write(table, cfg, grid, out):
    """The ensemble and everything read from it (installed compute is the headline, compute in use under both
    readings of the use share beside it, both readings of servicing under alignment). Returns the bands table."""
    pc = cfg["phase2"]
    _, _, labels = phase2.specs(cfg)
    months, heads, ks = pc["months"], pc.get("headlines", [pc["headline"]]), pc["claim_quarters"]
    head, H, t = pc["headline"], phase2.HEAD, ties.tol(cfg)
    params, X, stack, info = phase2.ensemble(table, cfg, grid)
    bands = phase2.bands(stack, labels, t)
    bands.to_csv(out / "delay_bands.csv", index=False)
    ex = phase2.exceedance(stack, months, t)
    ex.to_csv(out / "delay_exceedance.csv", index=False)
    phase2.divergence(stack, cfg).to_csv(out / "delay_approx_gap.csv", index=False)
    info.to_csv(out / "p2_draw_info.csv", index=False)
    # one row per draw: the relative delay at the claim quarters for every pair and measure, with the parameters
    wide = {
        f"{a}|{r}|{s}|{k}": stack[a, r][s][:, k]
        for (a, r) in stack
        for s in [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", f"delay_west_{H}"]
        for k in ks
    }
    pd.concat([pd.DataFrame(wide), info, pd.DataFrame(X, columns=params)], axis=1).to_csv(out / "p2_draws.csv", index=False)

    # The headline table: both servicing readings x retaliation levels x the three measures, at the claim quarters
    headline = [tuple(x) for x in pc["report"]["headline"]]
    show = bands[bands.series.isin([f"relative_{m}" for m in phase2.MEASURES]) & bands.q_since_cut.isin(ks)]
    show = show[[(a, r) in headline for a, r in zip(show.allied, show.retaliation)]]
    show[["allied", "retaliation", "series", "q_since_cut", "p05", "p25", "p50", "p75", "p95", "slope_p50", "share_unbounded"]].to_csv(
        out / "headline_table.csv", index=False
    )
    for h in heads:
        plot_headline(bands, labels, [(h, "R0"), (h, "R2w")], out / f"delay_headline_{h}.png", f"{labels[h]} ({len(X)} draws)")
    plot_exceedance(
        ex,
        labels,
        [(h, "R0") for h in heads],
        months,
        out / "delay_exceedance.png",
        "Share of draws with the relative delay (installed compute) above X months",
    )
    plot_headline(bands, labels, [tuple(x) for x in pc["report"]["stress"]][:1], out / "delay_stress_R4.png", "Stress test only: sustained broad cutoff")
    texts = (
        [(h, "R0") for h in heads] + [tuple(x) for x in pc["report"]["texts"] if x[1] == "R0"] + [tuple(x) for x in pc["report"]["companion"] if x[1] == "R0"]
    )
    plot_lines(bands, texts, [a for a, _ in texts], out / "delay_texts.png", "The texts and the chip-lever companion, no retaliation")
    levers = [(head, "R0")] + [tuple(x) for x in pc["report"]["levers"] if "svc" not in x[0]]
    plot_lines(
        bands,
        levers,
        [a for a, _ in levers],
        out / "delay_levers.png",
        "S. 4281 with one lever left out, and single levers",
        series=f"delay_china_{H}",
        ylabel="China's delay on installed compute, months (median)",
    )

    # The West: its own delay under each retaliation level, and the stage that binds
    rows, levels = [], [r for r in ("R1", "R2", "R2w6", "R2w", "R3", "R4") if (head, r) in stack]
    for r in levels:
        d = stack[head, r][f"delay_west_{H}"]
        stage = info[f"west_stage|{r}"].value_counts(normalize=True).to_dict() if f"west_stage|{r}" in info else {}
        rows.append(
            pd.DataFrame(
                dict(
                    retaliation=r,
                    **_q(d),
                    p99=np.quantile(d, 0.99, axis=0),
                    share_over_1_month=ties.gt(d, 1, t).mean(axis=0),
                    share_over_3_months=ties.gt(d, 3, t).mean(axis=0),
                    share_over_6_months=ties.gt(d, 6, t).mean(axis=0),
                    share_over_12_months=ties.gt(d, 12, t).mean(axis=0),
                    **{f"binds_{k}": v for k, v in stage.items()},
                )
            )
        )
    west = pd.concat(rows, ignore_index=True)
    west.to_csv(out / "west_delay.csv", index=False)
    plot_west(west, labels, out / "west_delay.png")

    # Non-fab compute: each stream's share of what China adds, in 2027 and 2030 (baseline)
    cols = [c for c in info.columns if c.startswith("nonfab_")]
    if cols:
        info[cols].quantile([0.05, 0.25, 0.5, 0.75, 0.95]).T.rename_axis("stream_year").to_csv(out / "nonfab_streams.csv")

    # Japan adopts versus imposed, paired, under each reading of servicing
    jb, jx = [], []
    for h in heads:
        b, x, _ = phase2.paired(stack, (h, "R0"), (f"{h}-JPimposed", "R0"), f"relative_{H}", months, f"{h}: Japan adopts less Japan imposed, R0", t)
        plot_japan(b, x, months, out / f"japan_difference_{h}.png", labels[h])
        jb.append(b), jx.append(x)
    pd.concat(jb, ignore_index=True).to_csv(out / "japan_difference_bands.csv", index=False)
    pd.concat(jx, ignore_index=True).to_csv(out / "japan_difference_exceedance.csv", index=False)
    # China targets Japan: R3 against R0, the West's delay and the relative delay
    rows = []
    for a in heads + [f"{h}-JPimposed" for h in heads]:
        for s in (f"relative_{H}", f"delay_west_{H}"):
            b, x, _ = phase2.paired(stack, (a, "R3"), (a, "R0"), s, months, f"{a}: R3 less R0", t)
            rows.append(b)
    pd.concat(rows, ignore_index=True).to_csv(out / "japan_targeted_bands.csv", index=False)
    # Japan alone against the US alone, by stock cover
    jp, us = stack["JPalone", "R0"][f"delay_china_{H}"], stack["USalone", "R0"][f"delay_china_{H}"]
    cover = pd.qcut(X[:, params.index("stock.cover_months")], 3, labels=["low stock cover", "middle", "high stock cover"])
    rows = []
    for name, sel in [("all draws", np.ones(len(X), bool))] + [(str(c), np.asarray(cover == c)) for c in cover.categories]:
        for k in range(jp.shape[1]):
            rows.append(
                dict(
                    condition=name,
                    q_since_cut=k,
                    n=int(sel.sum()),
                    share_japan_beats_us=float(ties.gt(jp[sel, k], us[sel, k] + 0.1, t).mean()),
                    share_us_beats_japan=float(ties.gt(us[sel, k], jp[sel, k] + 0.1, t).mean()),
                    median_japan_alone=float(np.median(jp[sel, k])),
                    median_us_alone=float(np.median(us[sel, k])),
                )
            )
    pd.DataFrame(rows).to_csv(out / "japan_vs_us_alone.csv", index=False)
    # The Japanese lever against the Dutch one, and what would overturn the ranking
    bq, bp = zip(*[phase2.japan_dutch(table, cfg, grid, stack, params, X, h) for h in heads])
    bq, bp = pd.concat(bq, ignore_index=True), pd.concat(bp, ignore_index=True)
    bq.to_csv(out / "japan_dutch.csv", index=False)
    bp.to_csv(out / "japan_dutch_params.csv", index=False)
    plot_japan_dutch(bq, out / "japan_dutch.png")
    phase2.japan_thresholds(table, cfg, grid, bp[bp.headline == head], heads).to_csv(out / "japan_dutch_thresholds.csv", index=False)

    # Concessions: the change in the relative delay, by channel
    rows = []
    for m in phase2.MEASURES:
        zc, zw = f"delay_china_{m}", f"delay_west_{m}"
        base = stack[head, "R0"][zc]
        china = dict(
            via_implementation=stack[f"{head}+conc-impl", "R0"][zc] - base,
            via_chips=stack[f"{head}+conc-chips", "R0"][zc] - base,
            china_both=stack[f"{head}+concession", "R0"][zc] - base,
        )
        for r in ("R1", "R2", "R2w", "R3"):
            parts = dict(
                china,
                via_west=-(stack[head, f"{r}c"][zw] - stack[head, r][zw]),
                total=stack[f"{head}+concession", f"{r}c"][f"relative_{m}"] - stack[head, r][f"relative_{m}"],
            )
            for part, d in parts.items():
                rows.append(
                    pd.DataFrame(
                        dict(
                            measure=m,
                            retaliation=r,
                            part=part,
                            **_q(d),
                            share_positive=ties.gt(d, 0.5, t).mean(axis=0),
                            share_negative=ties.lt(d, -0.5, t).mean(axis=0),
                        )
                    )
                )
    con = pd.concat(rows, ignore_index=True)
    con.to_csv(out / "concession.csv", index=False)
    plot_concession(con, out / "concession.png")

    # Licensed imports are drawn evenly over a range whose high end is the US cap filling, while the record so far is that
    # Beijing rations purchases. The headline and the licensing channel of a concession on the draws near the record:
    Xd = pd.DataFrame(X, columns=params)
    if "nonfab.licensed.share" in Xd:
        rows = []
        for name, sel in (
            ("all draws", np.ones(len(X), bool)),
            ("licensed imports near the record (share under 0.15)", (Xd["nonfab.licensed.share"] < 0.15).to_numpy()),
            ("a licensing concession near the record (step under 0.1)", (Xd["concession.licensed_add"] < 0.1).to_numpy()),
        ):
            for label, d in (
                (f"{head}, R0: relative delay", stack[head, "R0"][f"relative_{H}"]),
                (
                    "concession, looser chip licensing: change in China's delay",
                    stack[f"{head}+conc-chips", "R0"][f"delay_china_{H}"] - stack[head, "R0"][f"delay_china_{H}"],
                ),
            ):
                rows.append(pd.DataFrame(dict(condition=name, n=int(sel.sum()), series=label, **_q(d[sel]))))
        pd.concat(rows, ignore_index=True).to_csv(out / "licensed_conditional.csv", index=False)

    # Japanese items, one off at a time
    att = phase2.attribution(table, cfg, grid, "JP")
    att.to_csv(out / "attribution_japan.csv", index=False)
    plot_attribution(att, out / "attribution_japan.png")

    for m in phase2.MEASURES:
        show = bands[(bands.series == f"relative_{m}") & bands.q_since_cut.isin(ks)]
        print(m)
        print(show.pivot_table(index=["allied", "retaliation"], columns="q_since_cut", values="p50", sort=False).round(1).to_string())
    print(
        "West delay over one month, share of draws at 8 / 16 / 24 quarters:",
        {r: [round(float(west[(west.retaliation == r) & (west.q_since_cut == k)].share_over_1_month.iloc[0]), 3) for k in (8, 16, 24)] for r in levels},
    )
    print(
        "power ever binds for China: baseline",
        round(float(info.china_power_bound.mean()), 3),
        "headline cut",
        round(float(info.china_power_bound_cut.mean()), 3),
        "| weakest chain at the cut:",
        info.regime.value_counts(normalize=True).round(3).to_dict(),
    )
    return bands
