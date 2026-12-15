"""Outputs of the p5 step (and of each p6 slice): fade + hold and fade + fold by reallocation policy (brick is not run), fold by
country (US fold, allies following, an ally folding alone), the rest of the fleet's cost, and the ally lens with imposed as a
leakage. The runs are model.phase2's, on the config's phase5 block (or the block write is given)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from econ.china_econ.rest import rest_cost_rows

from . import cert, phase2, ties
from .p2out import _q, plot_west
from .p4out import COLOURS, plot_allies

CASES = ["hold", "fold"]
POL = lambda pol: "" if pol == "none" else f"-{pol}"
# fold by country: name -> (allied suffix after the policy, retaliation, the info column that says whether the event happened)
FOLDS = {
    "hold": ("", "TC", None),
    "US fold only": ("-fold", "TCf", "fold"),
    "US fold, allies following": ("-fold-allies", "TCf", "fold"),
    "the Netherlands folds alone": ("-NLsolo", "TC", "solo_NL"),
    "Japan folds alone": ("-JPsolo", "TC", "solo_JP"),
}
# the Dutch solo fold drawn jointly with the US fold (D146; read where the block has it)
JOINT = {"the Netherlands folds alone, drawn jointly with the US fold": ("-fold-NLsolo", "TCf", "solo_NL_joint")}


def cfg5(cfg):
    """The config with the phase5 block where model.phase2 reads its scenarios."""
    return dict(cfg, phase2=cfg["phase5"])


def name(regime, pol):
    """(allied, retaliation) of a headline case (hold or fold) under a reallocation policy."""
    return f"M{POL(pol)}" + ("-fold" if regime == "fold" else ""), ("TCf" if regime == "fold" else "TC")


def plot_cases(bands, pols, path, series, ylabel):
    """The two headline cases (hold, fold), one panel each, a median line per reallocation policy."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, regime in zip(axes, CASES):
        for pol in pols:
            a, r = name(regime, pol)
            b = bands[(bands.allied == a) & (bands.retaliation == r) & (bands.series == series)]
            ax.plot(b.q_since_cut, b.p50, color=COLOURS[pol], lw=2, label=pol)
            if pol in ("none", "full"):
                ax.fill_between(b.q_since_cut, b.p05, b.p95, color=COLOURS[pol], alpha=0.12, lw=0)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set_title(f"fade, {regime}", fontsize=10)
        ax.set_xlabel("quarters since the cut")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel(ylabel)
    axes[0].legend(title="reallocation", fontsize=8)
    fig.suptitle("Median by reallocation policy; bands 5-95% for none and full", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_folds(bands, path, series=f"relative_{phase2.HEAD}", folds=FOLDS):
    """The fold-by-country medians, one panel per reallocation policy (none, full)."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    colours = dict(zip(folds, ("#333333", "#3b6ea8", "#7a9c3c", "#e07b00", "#b0413e", "#8a5fbf")))
    for ax, pol in zip(axes, ("none", "full")):
        for label, (suffix, r, _) in folds.items():
            b = bands[(bands.allied == f"M{POL(pol)}{suffix}") & (bands.retaliation == r) & (bands.series == series)]
            ax.plot(b.q_since_cut, b.p50, color=colours[label], lw=2.6 if "Netherlands" in label else 1.6, label=label)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set_title(f"reallocation: {pol}", fontsize=10)
        ax.set_xlabel("quarters since the cut")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("relative delay on installed compute, months (median)")
    axes[0].legend(fontsize=8)
    fig.suptitle("Fold by country (fade; truce collapse throughout)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write(table, cfg, grid, out, block="phase5", full=True):
    """The p5 tables on the config's `block` (p6out runs it once per p x operating-point slice, into a folder of its own;
    `full` False leaves out the large per-draw, band and exceedance files). Returns the tables and the stack."""
    c5 = dict(cfg, phase2=cfg[block])
    pc = c5["phase2"]
    H, months, ks, pols = phase2.HEAD, pc["months"], pc["claim_quarters"], pc["policies"]
    t = ties.tol(cfg)
    _, _, labels = phase2.specs(c5)
    params, X, stack, info = phase2.ensemble(table, c5, grid)
    phase2.add_relative_compute(stack)  # the co-headline in relative compute, beside the months (D237)
    Xd = pd.DataFrame(X, columns=params)
    bands = phase2.bands(stack, labels, t)
    info.to_csv(out / "p5_draw_info.csv", index=False)
    if full:
        bands.to_csv(out / "p5_bands.csv", index=False)
        phase2.exceedance(stack, months, t).to_csv(out / "p5_exceedance.csv", index=False)
        keep = [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", f"delay_west_{H}", "rest_loss", "fade_loss_ai", "fade_loss_rest"]
        keep += [f"relative_{H}_all", f"delay_china_{H}_all"]  # the all-chips stock, where the run reports it (D172)
        keep += ["d_china"]  # ln(China's installed compute / its no-cut baseline): the share the bill removes (FIX-057)
        keep += ["d_west", phase2.REL_COMPUTE]  # the West's log ratio and the co-headline in relative compute
        wide = {f"{a}|{r}|{s}|{k}": stack[a, r][s][:, k] for (a, r) in stack for s in keep if s in stack[a, r] for k in ks}
        pd.concat([pd.DataFrame(wide), info, Xd], axis=1).to_csv(out / "p5_draws.csv", index=False)
    folds = {**FOLDS, **{k: v for k, v in JOINT.items() if ("M" + v[0], v[1]) in stack}}
    rel, china = f"relative_{H}", f"delay_china_{H}"

    # 1. The two headline cases by reallocation policy: installed compute first, compute in use beside it (both use-share readings).
    # Every certification scenario side by side (the block's cert_report, on the same draws; D195), in the column cert: the rows
    # run under the config's own model.cert_scenario first, then each other scenario's; cert_bounding marks cert.BOUNDING
    # (C-B-fast and C-A). The scenario is never drawn and no row averages over scenarios.
    rows = []
    own = phase2.cert_label(c5)
    certs = [(own, "")] + list(dict.fromkeys((s, f"~{s}") for _, _, _, s in phase2.cert_pairs(c5)))
    for c_label, suffix in certs:
        for regime in CASES:
            for pol in pols:
                a, r = name(regime, pol)
                a += suffix
                if (a, r) not in stack:
                    continue
                # the all-chips stock (stock_all) beside the frontier-usable headline, where the run reports it; the relative change
                # in compute (percent; phase2.REL_COMPUTE), a co-headline beside the months; each relative-delay row on installed
                # compute carries the share of draws whose sign disagrees with it
                extra = [x for x in (f"relative_{H}_all", f"{china}_all", phase2.REL_COMPUTE) if x in stack[a, r]]
                for s in [f"relative_{m}" for m in phase2.MEASURES] + [china, f"delay_west_{H}"] + extra:
                    x = stack[a, r][s]
                    q = np.quantile(x, phase2.QS, axis=0)
                    dis = phase2.sign_disagreement(stack[a, r], t) if s == rel and phase2.REL_COMPUTE in stack[a, r] else None
                    for k in ks:
                        rows.append(
                            dict(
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
                                share_sign_disagree=float(dis[k]) if dis is not None else np.nan,
                                cert=c_label,
                                cert_bounding=c_label in cert.BOUNDING,
                            )
                        )
    head = pd.DataFrame(rows)
    head.to_csv(out / "headline_table5.csv", index=False)
    plot_cases(bands, pols, out / "p5_headline_installed.png", rel, "relative delay on installed compute, months")
    plot_cases(bands, pols, out / "p5_headline_used_trend.png", "relative_used_trend", "relative delay on compute in use (share rising), months")
    plot_cases(bands, pols, out / "p5_headline_used_flat.png", "relative_used_flat", "relative delay on compute in use (share flat), months")
    plot_cases(bands, pols, out / "p5_china_delay.png", china, "China's delay on installed compute, months")

    # 2. Reallocation against none, paired on the same draws
    rows = []
    for regime in CASES:
        ref = stack[name(regime, "none")][china]
        for pol in pols[1:]:
            d = stack[name(regime, pol)][china] - ref
            rows.append(pd.DataFrame(dict(regime=regime, policy=pol, **_q(d), share_shrinks_over_3_months=ties.lt(d, -3, t).mean(axis=0))))
    pd.concat(rows, ignore_index=True).to_csv(out / "realloc_effect5.csv", index=False)

    # 3. Fold by country: the four combinations by policy, the relative delay and China's delay; paired against hold, over all
    # draws and over the draws where the event happens. The Dutch solo fold also under retaliation aimed at the Netherlands.
    rows = []
    for pol in pols:
        hold = stack[f"M{POL(pol)}", "TC"]
        for label, (suffix, r, event) in folds.items():
            ser = stack[f"M{POL(pol)}{suffix}", r]
            happened = info[event].to_numpy(bool) if event else np.ones(len(X), bool)
            if label == "US fold, allies following":
                happened = info["fold"].to_numpy(bool) & (info["follow_NL"].to_numpy(bool) | info["follow_JP"].to_numpy(bool))
            for s in (rel, china, "relative_used_trend", "relative_used_flat"):
                rows.append(pd.DataFrame(dict(combination=label, policy=pol, series=s, condition="all draws", n=len(X), **_q(ser[s]))))
                if event:
                    d = ser[s] - hold[s]
                    rows.append(pd.DataFrame(dict(combination=label, policy=pol, series=s, condition="less hold, all draws", n=len(X), **_q(d))))
                    if happened.any():
                        rows.append(
                            pd.DataFrame(
                                dict(
                                    combination=label,
                                    policy=pol,
                                    series=s,
                                    condition="less hold, draws where it happens",
                                    n=int(happened.sum()),
                                    **_q(d[happened]),
                                )
                            )
                        )
                    if label in JOINT:  # the Dutch part alone: less the US fold only, on the same draws
                        d2 = ser[s] - stack[f"M{POL(pol)}-fold", "TCf"][s]
                        both = happened & info["fold"].to_numpy(bool)
                        alone = happened & ~info["fold"].to_numpy(bool)
                        for cond, x in (
                            ("less US fold only, draws where both happen", d2[both]),
                            ("less hold, draws where it happens and the US holds", d[alone]),
                        ):
                            if len(x):
                                rows.append(pd.DataFrame(dict(combination=label, policy=pol, series=s, condition=cond, n=len(x), **_q(x))))
    for c, r in (("NL", "R3NL"), ("JP", "R3")):
        for pol in ("none", "full"):
            ser, base = stack[f"M{POL(pol)}-{c}solo", r], stack[f"M{POL(pol)}", r]
            happened = info[f"solo_{c}"].to_numpy(bool)
            rows.append(
                pd.DataFrame(
                    dict(
                        combination=f"{c} folds alone under retaliation aimed at it ({r})",
                        policy=pol,
                        series=china,
                        condition="all draws",
                        n=len(X),
                        **_q(ser[china]),
                    )
                )
            )
            rows.append(
                pd.DataFrame(
                    dict(
                        combination=f"{c} folds alone under retaliation aimed at it ({r})",
                        policy=pol,
                        series=china,
                        condition="less no fold, draws where it happens",
                        n=int(happened.sum()),
                        **_q((ser[china] - base[china])[happened]),
                    )
                )
            )
        for pol in ("none", "full"):
            ser = stack[f"M{POL(pol)}-{c}solo-reimp", "TC"]
            hold = stack[f"M{POL(pol)}", "TC"]
            sel = info[f"solo_{c}"].to_numpy(bool) & info["reimpose"].to_numpy(bool)
            rows.append(
                pd.DataFrame(
                    dict(
                        combination=f"{c} folds alone, then the United States imposes on its items",
                        policy=pol,
                        series=rel,
                        condition="less hold, draws where both happen",
                        n=int(sel.sum()),
                        **_q((ser[rel] - hold[rel])[sel]),
                    )
                )
            )
    d = stack["M-fold-p4", "TCf"][rel] - stack["M", "TC"][rel]
    rows.append(
        pd.DataFrame(
            dict(combination="phase 4's fold (every lever eased together)", policy="none", series=rel, condition="less hold, all draws", n=len(X), **_q(d))
        )
    )
    fold = pd.concat(rows, ignore_index=True)
    fold.to_csv(out / "fold_by_country.csv", index=False)
    plot_folds(bands, out / "p5_fold_by_country.png", folds=folds)

    # 4. Where the bill still bites under full priority
    rows = []
    for regime in CASES:
        ser = stack[name(regime, "full")]
        for g in [s[6:] for s in ser if s.startswith("short_")]:
            x = ser[f"short_{g}"]
            rows.append(
                pd.DataFrame(
                    dict(
                        regime=regime,
                        group=g,
                        q_since_cut=np.arange(x.shape[1]),
                        short_p50=np.median(x, axis=0),
                        short_p95=np.quantile(x, 0.95, axis=0),
                        share_draws_gap_unfilled_over_10pct=(x > 0.1).mean(axis=0),
                    )
                )
            )
        rows.append(
            pd.DataFrame(
                dict(
                    regime=regime,
                    group="HBM chain binds the AI subfleet (share of draws)",
                    q_since_cut=np.arange(ser["bind_hbm"].shape[1]),
                    short_p50=ser["bind_hbm"].mean(axis=0),
                    short_p95=np.nan,
                    share_draws_gap_unfilled_over_10pct=np.nan,
                )
            )
        )
    pd.concat(rows, ignore_index=True).to_csv(out / "donor_pool5.csv", index=False)

    # 5. Cost to the rest of the fleet (countrywide servicing scope), at the fab-gate value of the rest (B16: 66 bn
    # USD a year, 36-111); the rows and the per-draw usd line realloc_cost are built by econ.china_econ.rest
    rows = rest_cost_rows(stack, pols, CASES)
    rows_rest = rows
    pd.concat(rows, ignore_index=True).to_csv(out / "rest_cost5.csv", index=False)

    # 6. The West under each retaliation level
    rows = []
    for a, r in [tuple(x) for x in pc["report"]["west"]] + [("M", "TC"), ("M", "R3"), ("M", "R3NL")]:
        d = stack[a, r][f"delay_west_{H}"]
        rows.append(
            pd.DataFrame(
                dict(
                    retaliation=r,
                    **_q(d),
                    p99=np.quantile(d, 0.99, axis=0),
                    share_over_1_month=ties.gt(d, 1, t).mean(axis=0),
                    share_over_3_months=ties.gt(d, 3, t).mean(axis=0),
                )
            )
        )
    west = pd.concat(rows, ignore_index=True)
    west.to_csv(out / "west_delay5.csv", index=False)
    plot_west(west, labels, out / "west_delay5.png")

    # 7. The ally lens: what each lever carries by policy; adopts against imposed (imposed as a leakage, and phase 4's definition)
    rows = []
    for country, other in (("JP", "NL"), ("NL", "JP")):
        for pol in pols:
            a = f"M{POL(pol)}"
            mine = stack[a, "R0"][china] - stack[f"{a}-no{country}", "R0"][china]
            theirs = stack[a, "R0"][china] - stack[f"{a}-no{other}", "R0"][china]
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
    lev = pd.concat(rows, ignore_index=True)
    lev.to_csv(out / "ally_levers5.csv", index=False)
    plot_allies(lev, out / "ally_levers5.png")
    rows = []
    for country in ("JP", "NL"):
        for pol, a in (("none", "M"), ("full", "M-full")):
            d = stack[a, "R0"][rel] - stack[f"{a}-{country}imposed", "R0"][rel]
            rows.append(
                pd.DataFrame(
                    dict(
                        country=country,
                        comparison="adopts less imposed (imposed as a leakage)",
                        policy=pol,
                        **_q(d),
                        share_over_3_months_either_way=ties.gt(np.abs(d), 3, t).mean(axis=0),
                    )
                )
            )
    d = stack["M", "R0"][rel] - stack["M-NLimposed-p2", "R0"][rel]
    rows.append(
        pd.DataFrame(
            dict(
                country="NL",
                comparison="adopts less imposed (phase 4's definition: phase-2 rows)",
                policy="none",
                **_q(d),
                share_over_3_months_either_way=ties.gt(np.abs(d), 3, t).mean(axis=0),
            )
        )
    )
    pd.concat(rows, ignore_index=True).to_csv(out / "ally_lens5.csv", index=False)

    # 8. The fade by the drawn severity of the scanner fade (A2): China's delay by bin of svc.severity.scanner
    rows = []
    if "svc.severity.scanner" in Xd:
        sev = Xd["svc.severity.scanner"].to_numpy()
        for lo, hi in ((0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.25), (2.25, 10)):
            sel = (sev >= lo) & (sev < hi)
            if sel.any():
                for a, r in (("M", "R0"), ("M-full", "R0"), ("M", "TC")):
                    s_ = china if r == "R0" else rel
                    rows.append(
                        pd.DataFrame(dict(scanner_severity=f"{lo}-{hi}", n=int(sel.sum()), allied=a, retaliation=r, series=s_, **_q(stack[a, r][s_][sel])))
                    )
    pd.DataFrame() if not rows else pd.concat(rows, ignore_index=True).to_csv(out / "fade_conditional5.csv", index=False)

    # 8b. The headline by the strength of China's domestic response, the common factor of the
    # china_soften copula group (about a hundred response rows move with it): its bottom, middle and top third of draws, side by side,
    # no probability put on the thirds. Read from the same draws; the factor is a quantile, so the thirds are fixed cut points.
    fac = (c5.get("stochastic", {}).get("common", {}).get("china_soften") or {}).get("factor")
    if fac in Xd:
        u = Xd[fac].to_numpy()
        rows = []
        for label, lo, hi in (("weak (factor in its bottom third)", 0.0, 1 / 3), ("middle third", 1 / 3, 2 / 3), ("strong (top third)", 2 / 3, 1.0 + 1e-12)):
            sel = (u >= lo) & (u < hi)
            for regime in CASES:
                for pol in pols:
                    a, r = name(regime, pol)
                    if (a, r) in stack and sel.any():
                        x = stack[a, r][rel][sel]
                        rows.append(
                            pd.DataFrame(
                                dict(
                                    china_response=label,
                                    n=int(sel.sum()),
                                    regime=regime,
                                    policy=pol,
                                    series=rel,
                                    **_q(x),
                                    share_over_3=ties.gt(x, 3, t).mean(axis=0),
                                )
                            )
                        )
        if rows:
            pd.concat(rows, ignore_index=True).to_csv(out / "response_strength5.csv", index=False)

    # 9. Concessions on the mirror (no retaliation), the companions (NOT IN BILL TEXT) and the variant reading of alignment
    rows = []
    base = stack["M", "R0"][china]
    for part, a in (
        ("via implementation", "M+conc-impl"),
        ("via chip licensing", "M+conc-chips"),
        ("photoresist companion", "M+JPresist"),
        ("chip and cloud companion", "M+chips"),
        ("no servicing test (S4281 reading)", "S4281"),
    ):
        rows.append(pd.DataFrame(dict(comparison=part, series="China's delay, installed, less the mirror", **_q(stack[a, "R0"][china] - base))))
    pd.concat(rows, ignore_index=True).to_csv(out / "concession5.csv", index=False)

    rest_cost = pd.concat(rows_rest, ignore_index=True)
    show = head[(head.series.isin([rel, "relative_used_trend", "relative_used_flat", china])) & head.q_since_cut.isin([8, 16, 28]) & (head.cert == own)]
    print(show.pivot_table(index=["series", "regime", "policy"], columns="q_since_cut", values="p50", sort=False).round(1).to_string())
    f = fold[(fold.series == rel) & fold.condition.isin(["all draws"]) & fold.policy.isin(["none", "full"])][["combination", "policy", "p50"]]
    print(f.assign(p50=f.p50.map(lambda v: np.round(v[[8, 16, 28]], 1) if hasattr(v, "__len__") else v)).to_string())
    return dict(bands=bands, stack=stack, info=info, X=Xd, head=head, fold=fold, rest_cost=rest_cost)
