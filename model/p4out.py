"""Outputs of the p4 step: the AI subfleet and reallocation, fade or brick x hold or fold, the rest of the fleet's cost, and the ally
lens with Japan and the Netherlands side by side. The runs are model.phase2's, on the config's phase4 block. Also the mechanism
effects that p4robust, p5robust and p6robust write."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import phase2, ties
from .p2out import _q, plot_west

CASES = [("fade", "hold"), ("fade", "fold"), ("brick", "hold"), ("brick", "fold")]
COLOURS = {"none": "#3b6ea8", "mix": "#7a9c3c", "floor": "#c28a2c", "full": "#b0413e"}


def cfg4(cfg):
    """The config with the phase4 block where model.phase2 reads its scenarios."""
    return dict(cfg, phase2=cfg["phase4"])


def name(mode, regime, pol, extra=""):
    """(allied, retaliation) of a headline case under a reallocation policy."""
    a = ("M" if mode == "fade" else "Mb") + ("" if pol == "none" else f"-{pol}") + extra + ("-fold" if regime == "fold" else "")
    return a, ("TCf" if regime == "fold" else "TC")


def plot_cases(bands, pols, path, series=f"relative_{phase2.HEAD}", ylabel="relative delay on installed compute, months"):
    """The four headline cases, one panel each, a median line per reallocation policy."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True, sharey=True)
    for ax, (mode, regime) in zip(axes.ravel(), CASES):
        for pol in pols:
            a, r = name(mode, regime, pol)
            b = bands[(bands.allied == a) & (bands.retaliation == r) & (bands.series == series)]
            if b.empty:
                continue
            ax.plot(b.q_since_cut, b.p50, color=COLOURS[pol], lw=2, label=pol)
            if pol in ("none", "full"):
                ax.fill_between(b.q_since_cut, b.p05, b.p95, color=COLOURS[pol], alpha=0.12, lw=0)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set_title(f"{mode}, {regime}", fontsize=10)
        ax.grid(alpha=0.3)
    for ax in axes[-1]:
        ax.set_xlabel("quarters since the cut")
    for ax in axes[:, 0]:
        ax.set_ylabel(ylabel)
    axes[0, 0].legend(title="reallocation", fontsize=8)
    fig.suptitle("Median by reallocation policy; bands 5-95% for none and full", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_allies(lev, path):
    """The Dutch and Japanese levers side by side, one panel per reallocation policy."""
    fig, axes = plt.subplots(1, len(lev.policy.unique()), figsize=(12, 3.6), sharey=True)
    for ax, (pol, d) in zip(np.atleast_1d(axes), lev.groupby("policy", sort=False)):
        for country, colour in (("NL", "#e07b00"), ("JP", "#b0413e")):
            x = d[d.country == country]
            ax.plot(x.q_since_cut, x.p50, color=colour, lw=2, label=country)
            ax.fill_between(x.q_since_cut, x.p25, x.p75, color=colour, alpha=0.15, lw=0)
        ax.set_title(f"{pol}", fontsize=10)
        ax.set_xlabel("quarters since the cut")
        ax.grid(alpha=0.3)
    np.atleast_1d(axes)[0].set_ylabel("what the lever carries, months (median, 25-75%)")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.suptitle("Each ally's lever: China's delay on installed compute with it less without it (fade, no retaliation)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write(table, cfg, grid, out):
    """The p4 tables and charts in the run folder."""
    c4 = cfg4(cfg)
    pc = c4["phase2"]
    H, months, ks, pols = phase2.HEAD, pc["months"], pc["claim_quarters"], pc["policies"]
    t = ties.tol(cfg)
    _, _, labels = phase2.specs(c4)
    params, X, stack, info = phase2.ensemble(table, c4, grid)
    Xd = pd.DataFrame(X, columns=params)
    bands = phase2.bands(stack, labels, t)
    bands.to_csv(out / "p4_bands.csv", index=False)
    phase2.exceedance(stack, months, t).to_csv(out / "p4_exceedance.csv", index=False)
    info.to_csv(out / "p4_draw_info.csv", index=False)
    keep = [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", f"delay_west_{H}", "rest_loss"]
    wide = {f"{a}|{r}|{s}|{k}": stack[a, r][s][:, k] for (a, r) in stack for s in keep if s in stack[a, r] for k in ks}
    pd.concat([pd.DataFrame(wide), info, Xd], axis=1).to_csv(out / "p4_draws.csv", index=False)

    # 1. The four headline cases by reallocation policy: installed first, then compute in use under both use-share readings
    rows = []
    for mode, regime in CASES:
        for pol in pols:
            a, r = name(mode, regime, pol)
            for s in [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", f"delay_west_{H}"]:
                x = stack[a, r][s]
                q = np.quantile(x, phase2.QS, axis=0)
                for k in ks:
                    rows.append(
                        dict(
                            service=mode,
                            regime=regime,
                            policy=pol,
                            allied=a,
                            retaliation=r,
                            series=s,
                            q_since_cut=k,
                            p05=q[0, k],
                            p25=q[1, k],
                            p50=q[2, k],
                            p75=q[3, k],
                            p95=q[4, k],
                            **{f"share_over_{m}": float(ties.gt(x[:, k], m, t).mean()) for m in (1, 3, 6, 12)},
                        )
                    )
    head = pd.DataFrame(rows)
    head.to_csv(out / "headline_table4.csv", index=False)
    plot_cases(bands, pols, out / "p4_headline_installed.png")
    plot_cases(bands, pols, out / "p4_headline_used_trend.png", "relative_used_trend", "relative delay on compute in use (share rising), months")
    plot_cases(bands, pols, out / "p4_headline_used_flat.png", "relative_used_flat", "relative delay on compute in use (share flat), months")
    plot_cases(bands, pols, out / "p4_china_delay.png", f"delay_china_{H}", "China's delay on installed compute, months")

    # 2. How much reallocation shrinks China's delay, paired on the same draws, by case and policy
    rows = []
    for mode, regime in CASES:
        ref = stack[name(mode, regime, "none")][f"delay_china_{H}"]
        for pol in pols[1:]:
            d = stack[name(mode, regime, pol)][f"delay_china_{H}"] - ref
            rows.append(
                pd.DataFrame(
                    dict(
                        service=mode,
                        regime=regime,
                        policy=pol,
                        **_q(d),
                        share_shrinks_over_3_months=ties.lt(d, -3, t).mean(axis=0),
                        share_shrinks_by_half=ties.lt(d, -0.5 * np.maximum(ref, 1e-9), t).mean(axis=0),
                    )
                )
            )
    pd.concat(rows, ignore_index=True).to_csv(out / "realloc_effect.csv", index=False)

    # 3. Where the bill still bites under full priority: the share of each group's gap no channel fills, and when the pool runs dry
    rows = []
    for mode, regime in CASES:
        ser = stack[name(mode, regime, "full")]
        for g in [s[6:] for s in ser if s.startswith("short_")]:
            x = ser[f"short_{g}"]
            rows.append(
                pd.DataFrame(
                    dict(
                        service=mode,
                        regime=regime,
                        group=g,
                        q_since_cut=np.arange(x.shape[1]),
                        short_p50=np.median(x, axis=0),
                        short_p95=np.quantile(x, 0.95, axis=0),
                        share_draws_gap_unfilled_over_10pct=(x > 0.1).mean(axis=0),
                    )
                )
            )
        for g in ("litho", "etch"):
            rows.append(
                pd.DataFrame(
                    dict(
                        service=mode,
                        regime=regime,
                        group=f"{g}: share of the rest's running tools moved",
                        q_since_cut=np.arange(ser[f"moved_{g}"].shape[1]),
                        short_p50=np.median(ser[f"moved_{g}"], axis=0),
                        short_p95=np.quantile(ser[f"moved_{g}"], 0.95, axis=0),
                        share_draws_gap_unfilled_over_10pct=np.nan,
                    )
                )
            )
            rows.append(
                pd.DataFrame(
                    dict(
                        service=mode,
                        regime=regime,
                        group=f"{g}: share of the AI fabs' other products used",
                        q_since_cut=np.arange(ser[f"near_used_{g}"].shape[1]),
                        short_p50=np.median(ser[f"near_used_{g}"], axis=0),
                        short_p95=np.quantile(ser[f"near_used_{g}"], 0.95, axis=0),
                        share_draws_gap_unfilled_over_10pct=np.nan,
                    )
                )
            )
        rows.append(
            pd.DataFrame(
                dict(
                    service=mode,
                    regime=regime,
                    group="HBM chain binds the AI subfleet (share of draws)",
                    q_since_cut=np.arange(ser["bind_hbm"].shape[1]),
                    short_p50=ser["bind_hbm"].mean(axis=0),
                    short_p95=np.nan,
                    share_draws_gap_unfilled_over_10pct=np.nan,
                )
            )
        )
    pd.concat(rows, ignore_index=True).to_csv(out / "donor_pool.csv", index=False)

    # 4. Cost to the rest of the fleet: lost mature-node, NAND and commodity DRAM output against its baseline, by policy; in money at
    # the fab-gate value of the rest (B16: 66 bn USD a year, 36-111; 41 without CXMT's commodity DRAM)
    rows = []
    for mode, regime in CASES:
        cut_only = stack[name(mode, regime, "none")]["rest_loss_cut"]
        for pol in pols:
            ser = stack[name(mode, regime, pol)]
            for part, x in (("total", ser["rest_loss"]), ("from reallocation", ser["rest_loss"] - cut_only)):
                q = _q(x)
                rows.append(
                    pd.DataFrame(
                        dict(
                            service=mode,
                            regime=regime,
                            policy=pol,
                            part=part,
                            **q,
                            usd_bn_yr_p50=q["p50"] * 66.0,
                            usd_bn_yr_p50_low_value=q["p50"] * 36.0,
                            usd_bn_yr_p50_high_value=q["p50"] * 111.0,
                        )
                    )
                )
    pd.concat(rows, ignore_index=True).to_csv(out / "rest_cost.csv", index=False)

    # 5. The West: its own delay under each retaliation level, and the stage that binds (R2-wide and truce collapse, with and
    # without cells)
    rows = []
    for a, r in [tuple(x) for x in pc["report"]["west"]] + [("M", "TC")]:
        d = stack[a, r][f"delay_west_{H}"]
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
                    **{f"binds_{k}": v for k, v in stage.items()},
                )
            )
        )
    west = pd.concat(rows, ignore_index=True)
    west.to_csv(out / "west_delay4.csv", index=False)
    plot_west(west, labels, out / "west_delay4.png")

    # 6. Licensed imports by state (drawn: Beijing rations, or the cap fills), and the licensing concession within each
    rows = []
    fill = info.licensed_fill.to_numpy(bool)
    for cond, sel in (("mixed (all draws)", np.ones(len(X), bool)), ("ration (the record)", ~fill), ("cap fills", fill)):
        for label, d in (
            ("M, R0: China's delay", stack["M", "R0"][f"delay_china_{H}"]),
            ("M, TC: relative delay", stack["M", "TC"][f"relative_{H}"]),
            (
                "concession, looser chip licensing: change in China's delay",
                stack["M+conc-chips", "R0"][f"delay_china_{H}"] - stack["M", "R0"][f"delay_china_{H}"],
            ),
        ):
            if sel.any():
                rows.append(pd.DataFrame(dict(state=cond, n=int(sel.sum()), series=label, **_q(d[sel]))))
    pd.concat(rows, ignore_index=True).to_csv(out / "licensed_states.csv", index=False)

    # 7. Concessions through China's channels, and fold against hold
    rows = []
    base = stack["M", "R0"][f"delay_china_{H}"]
    for part, d in (
        ("via implementation", stack["M+conc-impl", "R0"][f"delay_china_{H}"] - base),
        ("via chip licensing", stack["M+conc-chips", "R0"][f"delay_china_{H}"] - base),
        ("both", stack["M+concession", "R0"][f"delay_china_{H}"] - base),
        ("both, full priority", stack["M-full+concession", "R0"][f"delay_china_{H}"] - stack["M-full", "R0"][f"delay_china_{H}"]),
    ):
        rows.append(pd.DataFrame(dict(comparison=part, series="China's delay, installed", **_q(d))))
    for mode in ("fade", "brick"):
        for pol in pols:
            for s in (f"relative_{H}", f"delay_china_{H}", f"delay_west_{H}"):
                d = stack[name(mode, "fold", pol)][s] - stack[name(mode, "hold", pol)][s]
                rows.append(pd.DataFrame(dict(comparison=f"fold less hold, {mode}, {pol}", series=s, **_q(d))))
                folded = info["fold"].to_numpy(bool)
                if folded.any():
                    rows.append(pd.DataFrame(dict(comparison=f"fold less hold, {mode}, {pol}, draws where the executive concedes", series=s, **_q(d[folded]))))
    pd.concat(rows, ignore_index=True).to_csv(out / "concession4.csv", index=False)

    # 8. Brick against fade, paired, by policy (all draws, and the draws where a lock is possible)
    rows = []
    possible = info.brick_possible.to_numpy(bool)
    for regime in ("hold", "fold"):
        for pol in pols:
            d = stack[name("brick", regime, pol)][f"delay_china_{H}"] - stack[name("fade", regime, pol)][f"delay_china_{H}"]
            rows.append(pd.DataFrame(dict(regime=regime, policy=pol, condition="all draws", n=len(d), **_q(d))))
            if possible.any():
                rows.append(pd.DataFrame(dict(regime=regime, policy=pol, condition="a lock is possible", n=int(possible.sum()), **_q(d[possible]))))
    pd.concat(rows, ignore_index=True).to_csv(out / "brick_vs_fade.csv", index=False)

    # 9. The ally lens, Japan and the Netherlands side by side
    rows = []
    for country, other in (("JP", "NL"), ("NL", "JP")):
        for pol in pols:
            a = "M" if pol == "none" else f"M-{pol}"
            mine = stack[a, "R0"][f"delay_china_{H}"] - stack[f"{a}-no{country}", "R0"][f"delay_china_{H}"]
            theirs = stack[a, "R0"][f"delay_china_{H}"] - stack[f"{a}-no{other}", "R0"][f"delay_china_{H}"]
            rows.append(
                pd.DataFrame(
                    dict(
                        country=country,
                        policy=pol,
                        **_q(mine),
                        share_at_least_the_other=(ties.ge(mine, theirs, t) & ties.gt(mine, 1, t)).mean(axis=0),
                        share_over_3_months=ties.gt(mine, 3, t).mean(axis=0),
                    )
                )
            )
        mine = stack["Mb", "R0"][f"delay_china_{H}"] - stack[f"Mb-no{country}", "R0"][f"delay_china_{H}"]
        theirs = stack["Mb", "R0"][f"delay_china_{H}"] - stack[f"Mb-no{other}", "R0"][f"delay_china_{H}"]
        rows.append(
            pd.DataFrame(
                dict(
                    country=country,
                    policy="none, brick",
                    **_q(mine),
                    share_at_least_the_other=(ties.ge(mine, theirs, t) & ties.gt(mine, 1, t)).mean(axis=0),
                    share_over_3_months=ties.gt(mine, 3, t).mean(axis=0),
                )
            )
        )
    lev = pd.concat(rows, ignore_index=True)
    lev.to_csv(out / "ally_levers.csv", index=False)
    plot_allies(lev[lev.policy.isin(pols)], out / "ally_levers.png")
    rows = []
    for country in ("JP", "NL"):
        for pol, a in (("none", "M"), ("full", "M-full")):
            d = stack[a, "R0"][f"relative_{H}"] - stack[f"{a}-{country}imposed", "R0"][f"relative_{H}"]
            rows.append(
                pd.DataFrame(
                    dict(
                        country=country,
                        comparison="adopts less imposed",
                        policy=pol,
                        **_q(d),
                        share_over_3_months_either_way=ties.gt(np.abs(d), 3, t).mean(axis=0),
                    )
                )
            )
        r = "R3" if country == "JP" else "R3NL"
        for s in (f"delay_west_{H}", f"relative_{H}"):
            d = stack["M", r][s] - stack["M", "R0"][s]
            rows.append(
                pd.DataFrame(
                    dict(
                        country=country,
                        comparison=f"China targets it ({r}) less no retaliation: {s}",
                        policy="none",
                        **_q(d),
                        share_over_3_months_either_way=ties.gt(np.abs(d), 3, t).mean(axis=0),
                    )
                )
            )
    pd.concat(rows, ignore_index=True).to_csv(out / "ally_lens.csv", index=False)
    # when is either lever comparable to the other: the ranking against the AI subfleet's etch headroom and the other top parameters
    sk = pc["sobol_quarters"]
    jp = (stack["M", "R0"][f"delay_china_{H}"] - stack["M-noJP", "R0"][f"delay_china_{H}"])[:, sk].mean(axis=1)
    nl = (stack["M", "R0"][f"delay_china_{H}"] - stack["M-noNL", "R0"][f"delay_china_{H}"])[:, sk].mean(axis=1)
    rows = []
    if "etch.headroom" in Xd:
        bins = pd.cut(Xd["etch.headroom"], [0, 0.6, 0.75, 0.9, 1.15, 10], labels=["<0.6", "0.6-0.75", "0.75-0.9", "0.9-1.15 (top of B14's range)", ">1.15"])
        for b in bins.cat.categories:
            sel = (bins == b).to_numpy()
            if sel.any():
                rows.append(
                    dict(
                        etch_headroom_ai=b,
                        n=int(sel.sum()),
                        japan_p50=float(np.median(jp[sel])),
                        dutch_p50=float(np.median(nl[sel])),
                        share_japan_at_least_dutch=float((ties.ge(jp, nl, t) & ties.gt(jp, 1, t))[sel].mean()),
                        share_dutch_at_least_japan=float((ties.ge(nl, jp, t) & ties.gt(nl, 1, t))[sel].mean()),
                    )
                )
    pd.DataFrame(rows).to_csv(out / "ally_by_etch_headroom.csv", index=False)
    rho = Xd.rank().corrwith(pd.Series(jp - nl).rank()).dropna()
    pd.DataFrame(dict(param=rho.index, rank_corr_japan_less_dutch=rho.values)).sort_values("rank_corr_japan_less_dutch", key=abs, ascending=False).head(
        25
    ).to_csv(out / "ally_drivers.csv", index=False)
    bq, bp = phase2.japan_dutch(table, c4, grid, stack, params, X, "M")
    bq.to_csv(out / "japan_dutch4.csv", index=False)
    phase2.japan_thresholds(table, c4, grid, bp, ["M", "M-full"]).to_csv(out / "japan_dutch_thresholds4.csv", index=False)

    # 9b. The subsystem fade: B13b's ranges run from 0 to a high end that is every row at its worst, with centrals near a quarter of
    # the high end, and the draws are uniform, so the typical draw drifts faster than B13b's central. China's delay by the total
    # scanner drift of the draw (sum of svc.scanner.*.drift_q), against B13b's central total of 0.133 a quarter before
    # recalibration (high end 0.575, uniform mean about 0.29).
    drift = Xd[[c for c in Xd if c.startswith("svc.scanner.") and c.endswith(".drift_q")]].sum(axis=1).to_numpy()
    rows = []
    for lo, hi in ((0, 0.133), (0.133, 0.29), (0.29, 0.45), (0.45, 10)):
        sel = (drift >= lo) & (drift < hi)
        if sel.any():
            for a, r in (("M", "R0"), ("M-full", "R0"), ("M", "TC")):
                s_ = f"delay_china_{H}" if r == "R0" else f"relative_{H}"
                rows.append(pd.DataFrame(dict(scanner_drift=f"{lo}-{hi}", n=int(sel.sum()), allied=a, retaliation=r, series=s_, **_q(stack[a, r][s_][sel]))))
    pd.concat(rows, ignore_index=True).to_csv(out / "fade_conditional.csv", index=False)

    # 10. Companions (NOT IN BILL TEXT) and the variant reading of alignment, on China's delay
    rows = []
    for a in ("M+JPresist", "M-full+JPresist", "M+chips", "S4281", "M", "M-full"):
        rows.append(pd.DataFrame(dict(allied=a, label=labels[a], **_q(stack[a, "R0"][f"delay_china_{H}"]))))
    pd.concat(rows, ignore_index=True).to_csv(out / "companions4.csv", index=False)

    show = head[(head.series == f"relative_{H}") & head.q_since_cut.isin([8, 16, 28])]
    print(show.pivot_table(index=["service", "regime", "policy"], columns="q_since_cut", values="p50", sort=False).round(1).to_string())
    show = head[(head.series == f"delay_china_{H}") & head.q_since_cut.isin([8, 16, 28])]
    print(show.pivot_table(index=["service", "regime", "policy"], columns="q_since_cut", values="p50", sort=False).round(1).to_string())
    return bands


MECHANISM_SPECS = (
    "surge",
    "pullforward",
    "idle_tools",
    "service_local",
    "mechanisms_all",
    "fade_single",
    "fleet_whole",
    "phase3",
    "foreign_in_vintages",
    "licensed_uniform",
    "licensed_ration",
    "licensed_fill",
)


def mechanism_cols(pairs, ks):
    """The draws frame's columns the mechanism effects read: the relative delay on installed compute at each pair and claim quarter."""
    return list(dict.fromkeys(f"{a}|{r}|{phase2.HEAD}|{k}" for a, r in pairs for k in ks))


def mechanism_rows(spec, v, ref, pairs, ks, tol=0.0):
    """mechanism_effects' rows for one variant: v and ref map each of mechanism_cols to the variant's (the default's) values on every
    draw, in the draws' order (arrays or Series of one index)."""
    rows = []
    for a, r in pairs:
        for k in ks:
            col = f"{a}|{r}|{phase2.HEAD}|{k}"
            x = np.asarray(v[col] - ref[col])
            rows.append(
                dict(
                    variant=spec,
                    allied=a,
                    retaliation=r,
                    q_since_cut=k,
                    p05=np.quantile(x, 0.05),
                    p50=np.median(x),
                    p95=np.quantile(x, 0.95),
                    mean=x.mean(),
                    share_lower=ties.lt(x, -0.5, tol).mean(),
                    share_higher=ties.gt(x, 0.5, tol).mean(),
                )
            )
    return rows


def mechanism_effects(draws, pairs, ks, specs=None, tol=0.0):
    """What each mechanism variant moves, paired on the same draws: the variant with it switched on less the default,
    relative delay on installed compute, for each pair (hold and fold are separate pairs; never mixed). Under the min bottleneck rule.
    model.run's p6robust makes the same rows from the variants as they stream (mechanism_rows), never the whole frame."""
    rows = []
    cols = mechanism_cols(pairs, ks)  # only the columns read (not a third of the table)
    d = draws.loc[draws.bottleneck_mode == "min", ["draw", "spec"] + cols].set_index(["draw", "spec"])
    ref = d.xs("default", level="spec")
    for spec in specs or MECHANISM_SPECS:
        if spec not in d.index.get_level_values("spec"):
            continue
        rows += mechanism_rows(spec, d.xs(spec, level="spec"), ref, pairs, ks, tol)
    return pd.DataFrame(rows)
