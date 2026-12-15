"""
Run the Q2 Monte Carlo: per-node yield vs added overlay / focus / CD error, the cliff
table, the bottom-up EPE cross-check, the combined yield-vs-quarters-without-service curve,
the SMIC/CXMT operating-point table, and node_parameters.csv.

    cd research/Q2/model && python3 run_curves.py      (about 5 minutes)
"""
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yield_model as ym

N = 10_000
SEED = 2026
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "curves")
os.makedirs(OUT, exist_ok=True)
NODES = list(ym.NODES)
COLORS = dict(zip(NODES, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]))
INK, MUTED, GRID = "#0b0b0b", "#898781", "#e1e0d9"
PCT = [10, 50, 90]

# ------------------------------------------------------------------ drift per quarter
# Provisional (grade D): Q1 has no consolidated drift_estimates.csv and found no NXT
# tolerance+interval pair.  Rates = magnitude of a known uncontrolled error source divided by
# an assumed time to reach it (high: 4 quarters; central: 12 quarters; low: loops hold).
#   overlay: 3-5 nm (cooling-water pressure 3-4 nm W1-110; grid jump ~5 nm W1-129) -> 4 nm
#   focus:   7-15 nm level-sensor offset errors (W1-132) -> 12 nm
#   CD:      E95 bandwidth variation 30-60 fm (W1-012) x ~3 nm CD per 100 fm (W1-013) -> 1.4 nm
# All are post-correction residuals reaching product.  Replace with Q1's drift_estimates.csv
# (columns: channel in {overlay,focus,cd}, low, central, high in nm per quarter) when it exists.
DRIFT = {"overlay": (0.0, 4 / 12, 4 / 4), "focus": (0.0, 12 / 12, 12 / 4), "cd": (0.0, 1.4 / 12, 1.4 / 4)}
Q1_DRIFT = os.path.join(HERE, "..", "..", "Q1", "drift_estimates.csv")
DRIFT_SOURCE = "provisional (Q2-D-011, grade D)"
if os.path.exists(Q1_DRIFT):
    with open(Q1_DRIFT) as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("channel") in DRIFT and r.get("unit", "nm") .startswith("nm")]
    for r in rows:
        DRIFT[r["channel"]] = tuple(float(r[k]) for k in ("low", "central", "high"))
    if rows:
        DRIFT_SOURCE = "Q1 drift_estimates.csv"
QUARTERS = np.arange(0, 25)


def bands(Y):
    return np.percentile(Y, PCT, axis=1).T      # rows: grid points; cols P10/P50/P90


def run_node(node, rng):
    p = ym.draw_node(node, N, rng)
    Y0 = ym.die_yield(p)
    res = {"p": p, "Y0": Y0}
    for ch, grid in ym.GRID.items():
        modes = ["rss", "linear"] if ch == "overlay" else ["rss"]
        for mode in modes:
            Y = np.empty((len(grid), N))
            for i, d in enumerate(grid):
                kw = {"overlay": dict(dOV=d), "focus": dict(dF=d), "cd": dict(dCD=d)}[ch]
                Y[i] = ym.die_yield(p, overlay_mode=mode, **kw)
            res[(ch, mode)] = Y
    # combined drift vs quarters (comonotone rates: one service loss drives all channels)
    u = rng.random(N)
    r = {ch: ym.sample((*DRIFT[ch], "nm/q", "", "D", "pwl"), N, rng, u=u) for ch in DRIFT}
    Yq = np.empty((len(QUARTERS), N))
    for i, qq in enumerate(QUARTERS):
        Yq[i] = ym.die_yield(p, dOV=r["overlay"] * qq, dF=r["focus"] * qq, dCD=r["cd"] * qq)
    res["quarters"] = Yq
    return res


def write_curve(path, grid, Y, Y0, xname):
    rel = Y / Y0[None, :]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([xname, "rel_P10", "rel_P50", "rel_P90", "abs_P10", "abs_P50", "abs_P90"])
        for x, rb, ab in zip(grid, bands(rel), bands(Y)):
            w.writerow([round(float(x), 3), *np.round(rb, 4), *np.round(ab, 4)])


def main():
    rng = np.random.default_rng(SEED)
    results = {nd: run_node(nd, rng) for nd in NODES}
    slug = lambda s: s.replace("/", "-").replace(" ", "_").replace("+", "p")

    # ---------------- CSV curves
    for nd, R in results.items():
        for (ch, mode), grid in [(("overlay", "rss"), ym.GRID["overlay"]), (("overlay", "linear"), ym.GRID["overlay"]),
                                 (("focus", "rss"), ym.GRID["focus"]), (("cd", "rss"), ym.GRID["cd"])]:
            name = f"{slug(nd)}_{ch}" + ("_linear" if mode == "linear" else "") + ".csv"
            write_curve(os.path.join(OUT, name), grid, R[(ch, mode)], R["Y0"], f"added_{ch}_nm_3sigma")
        write_curve(os.path.join(OUT, f"{slug(nd)}_quarters.csv"), QUARTERS, R["quarters"], R["Y0"], "quarters_without_service")

    # ---------------- cliff table
    cliff_rows = []
    for nd, R in results.items():
        p = R["p"]
        W = ym.window_W(p)
        row = {"node": nd,
               "Y_today_P50": np.median(R["Y0"]),
               "Y_overlay_today_P10": np.percentile(ym.yield_components(p)[1], 10),
               "Y_overlay_today_P50": np.median(ym.yield_components(p)[1]),
               "W_over_O_P10": np.percentile(W / p["O"], 10), "W_over_O_P50": np.median(W / p["O"]),
               "W_over_O_P90": np.percentile(W / p["O"], 90),
               "focus_budget_3s_P50": np.median(3 * p["sig_f0"]),
               "half_DOF_P50": np.median(p["DOF"] / 2)}
        for key, grid, lab in [(("overlay", "rss"), ym.GRID["overlay"], "dOV50_rss"),
                               (("overlay", "linear"), ym.GRID["overlay"], "dOV50_linear"),
                               (("focus", "rss"), ym.GRID["focus"], "dF50"),
                               (("cd", "rss"), ym.GRID["cd"], "dCD50")]:
            rel = R[key] / R["Y0"][None, :]
            x50 = ym.crossing(grid, rel, 0.5)
            x90 = ym.crossing(grid, rel, 0.9)
            # Weibull shape for Y_rel = exp(-ln2 (d/d50)^beta), from the 10%-loss and 50%-loss points
            with np.errstate(all="ignore"):
                beta = np.log(np.log(1 / 0.9) / np.log(2)) / np.log(x90 / x50)
            R.setdefault("fit", {})[lab] = (x50, beta)
            for k, v in zip(PCT, ym.pct(np.where(np.isfinite(beta), beta, np.nan)[np.isfinite(beta)] if np.isfinite(beta).any() else np.array([np.nan]))):
                row[f"{lab}_beta_P{k}"] = v
            for tag, x in [("", x50), ("_10pctloss", x90)]:
                q = ym.pct(x)
                for k, v in zip(PCT, q):
                    row[f"{lab}{tag}_P{k}"] = v
        qrel = R["quarters"] / R["Y0"][None, :]
        xq = ym.crossing(QUARTERS.astype(float), qrel, 0.5)
        for k, v in zip(PCT, ym.pct(xq)):
            row[f"quarters_to_half_P{k}"] = v
        Wbu = ym.bottom_up_window(p)
        for k, v in zip(PCT, np.percentile(Wbu, PCT)):
            row[f"W_bottomup_P{k}"] = v
        for k, v in zip(PCT, np.percentile(W, PCT)):
            row[f"W_spec_P{k}"] = v
        # consistency check: implied non-overlay patterning loss today vs CTS 1-3%
        row["Y_window_today_P10"], row["Y_window_today_P50"], row["Y_window_today_P90"] = ym.pct(ym.yield_components(p)[2])
        # tight-window variant: all of CTS's residual loss is the focus-dose window
        pt = ym.calibrate_focus(dict(p))
        Yt0 = ym.die_yield(pt)
        Yt = np.array([ym.die_yield(pt, dF=d) for d in ym.GRID["focus"]]) / Yt0[None, :]
        for k, v in zip(PCT, ym.pct(ym.crossing(ym.GRID["focus"], Yt, 0.5))):
            row[f"dF50_tightwindow_P{k}"] = v
        row["focus_budget_tight_3s_P50"] = float(np.median(3 * pt["sig_f0"]))
        cliff_rows.append(row)
    keys = list(cliff_rows[0])
    with open(os.path.join(OUT, "cliff.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in cliff_rows:
            w.writerow({k: (round(v, 3) if isinstance(v, float) and np.isfinite(v) else v) for k, v in r.items()})

    # ---------------- node factor: how much faster yield falls on the AI fleet than on the rest,
    # at the AI node's own halving point: factor = (d50_rest / d50_AI) ** beta_rest (per channel)
    nf_rows = []
    for ai in ["7nm generic", "SMIC N+2", "SMIC N+3", "CXMT G4"]:
        for rest in ["28nm", "16/14nm"]:
            for lab in ["dOV50_rss", "dOV50_linear", "dF50", "dCD50"]:
                a50, _ = results[ai]["fit"][lab]
                r50, rbeta = results[rest]["fit"][lab]
                k = min(len(a50), len(r50))
                with np.errstate(all="ignore"):
                    fac = (r50[:k] / a50[:k]) ** rbeta[:k]
                fac = np.where(np.isnan(fac), np.inf, fac)
                nf_rows.append([ai, rest, lab, *np.round(ym.pct(fac), 2)])
    with open(os.path.join(OUT, "node_factor.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ai_node", "rest_node", "channel", "factor_P10", "factor_P50", "factor_P90"])
        w.writerows(nf_rows)
    for rr in nf_rows:
        print("NF", rr)

    # ---------------- operating point: SMIC N+2 at Ascend die size, OPO sweep
    op_rows = []
    for nd, A in [("SMIC N+2", 650.0), ("SMIC N+3", 500.0), ("CXMT G4", 100.0)]:
        rng2 = np.random.default_rng(SEED + 1)
        p = ym.draw_node(nd, N, rng2)
        if nd != "CXMT G4":   # rescale CTS's 500 mm2 random-defect yield to this die (NB, alpha=2, 90% critical)
            D0 = 2 * (p["Y_random"] ** -0.5 - 1) / 4.5
            p["Y_random"] = (1 + 0.9 * A / 100 * D0 / 2) ** -2
        p["A"] = np.full(N, A)
        for O in [1.75, 2.0, 2.5, 2.75, 3.0, 3.25, 3.5, 3.75, 4.0, 4.25, 4.5]:
            p["O"] = np.full(N, O)
            b, o, wv = ym.yield_components(p)
            x50 = {}
            for mode in ("rss", "linear"):
                rel = np.array([ym.yield_components(p, dOV=d, overlay_mode=mode)[1] / o for d in ym.GRID["overlay"]])
                x50[mode] = ym.crossing(ym.GRID["overlay"], rel, 0.5)
            op_rows.append([nd, A, O, *np.round(ym.pct(o), 3), *np.round(ym.pct(b * o * wv), 3),
                            *np.round(ym.pct(x50["rss"]), 2), *np.round(ym.pct(x50["linear"]), 2)])
    with open(os.path.join(OUT, "operating_point_sweep.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["node", "die_area_mm2", "OPO_nm", "Yov_P10", "Yov_P50", "Yov_P90",
                    "Ydie_leadingfab_nonlitho_P10", "Ydie_P50", "Ydie_P90",
                    "dOV50_rss_P10", "dOV50_rss_P50", "dOV50_rss_P90",
                    "dOV50_linear_P10", "dOV50_linear_P50", "dOV50_linear_P90"])
        w.writerows(op_rows)

    # ---------------- node_parameters.csv
    with open(os.path.join(HERE, "..", "node_parameters.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["node", "parameter", "low_P10", "central_P50", "high_P90", "unit", "claim_ids", "grade", "distribution"])
        for k, v in ym.COMMON.items():
            w.writerow(["all", k, *v])
        for k, v in ym.BOTTOM_UP.items():
            w.writerow(["all (bottom-up check)", k, *v])
        for ch, v in DRIFT.items():
            w.writerow(["all (quarters curve)", f"drift_{ch}_per_quarter", *v, "nm (3 sigma) per quarter",
                        "Q2-D-011;W1-110;W1-129;W1-132;W1-012;W1-013", "D", "pwl"])
        for nd, d in ym.NODES.items():
            for k, v in d.items():
                if k != "label":
                    w.writerow([nd, k, *v])

    # ---------------- figures
    def style(ax, xl, yl):
        ax.set_xlabel(xl, color=INK); ax.set_ylabel(yl, color=INK)
        ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#c3c2b7")
        ax.tick_params(colors=MUTED)
        ax.set_ylim(0, 1.02)

    panels = [(("overlay", "rss"), ym.GRID["overlay"], "Added on-product overlay, 3σ (nm, RSS)"),
              (("focus", "rss"), ym.GRID["focus"], "Added focus error, 3σ (nm)"),
              (("cd", "rss"), ym.GRID["cd"], "Added die-level CD error, 3σ (nm)")]
    for nd, R in results.items():
        fig, axs = plt.subplots(1, 3, figsize=(13, 3.8), dpi=150)
        for ax, (key, grid, xl) in zip(axs, panels):
            rel = bands(R[key] / R["Y0"][None, :])
            ax.fill_between(grid, rel[:, 0], rel[:, 2], color=COLORS[nd], alpha=0.18, lw=0)
            ax.plot(grid, rel[:, 1], color=COLORS[nd], lw=2)
            ax.axhline(0.5, color=MUTED, lw=0.8, ls=":")
            gone = np.nonzero(rel[:, 2] < 0.02)[0]
            ax.set_xlim(0, grid[min(len(grid) - 1, int(gone[0] * 1.15))] if len(gone) else grid[-1])
            style(ax, xl, "Yield relative to today" if ax is axs[0] else "")
        fig.suptitle(f"{ym.NODES[nd]['label']}: yield vs added error (P50 line, P10–P90 band)", color=INK, x=0.01, ha="left")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, f"{slug(nd)}.png")); plt.close(fig)

    for key, grid, xl in panels + [(("overlay", "linear"), ym.GRID["overlay"], "Added overlay, 3σ (nm, linear add)")]:
        fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=150)
        for nd, R in results.items():
            rel = bands(R[key] / R["Y0"][None, :])
            ax.fill_between(grid, rel[:, 0], rel[:, 2], color=COLORS[nd], alpha=0.10, lw=0)
            ax.plot(grid, rel[:, 1], color=COLORS[nd], lw=2, label=nd)
        ax.axhline(0.5, color=MUTED, lw=0.8, ls=":")
        style(ax, xl, "Yield relative to today")
        ax.legend(frameon=False, fontsize=8, loc="lower left")
        ax.set_title(f"All nodes: yield vs {key[0]}" + (" (linear)" if key[1] == "linear" else ""), color=INK, loc="left")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, f"all_nodes_{key[0]}" + ("_linear" if key[1] == "linear" else "") + ".png"))
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=150)
    for nd, R in results.items():
        rel = bands(R["quarters"] / R["Y0"][None, :])
        ax.fill_between(QUARTERS, rel[:, 0], rel[:, 2], color=COLORS[nd], alpha=0.10, lw=0)
        ax.plot(QUARTERS, rel[:, 1], color=COLORS[nd], lw=2, label=nd)
    ax.axhline(0.5, color=MUTED, lw=0.8, ls=":")
    style(ax, "Quarters without OEM service", "Yield relative to today")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    ax.set_title(f"Combined drift, {DRIFT_SOURCE}", color=INK, loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "all_nodes_quarters.png")); plt.close(fig)

    print("drift source:", DRIFT_SOURCE)
    for r in cliff_rows:
        print(f"{r['node']:12s} Y0={r['Y_today_P50']:.2f} Yov={r['Y_overlay_today_P50']:.3f} W/O={r['W_over_O_P50']:.2f} "
              f"dOV50 rss={r['dOV50_rss_P10']:.2f}/{r['dOV50_rss_P50']:.2f}/{r['dOV50_rss_P90']:.2f} "
              f"lin={r['dOV50_linear_P10']:.2f}/{r['dOV50_linear_P50']:.2f}/{r['dOV50_linear_P90']:.2f} "
              f"dF50={r['dF50_P10']:.0f}/{r['dF50_P50']:.0f}/{r['dF50_P90']:.0f} "
              f"dCD50={r['dCD50_P10']:.2f}/{r['dCD50_P50']:.2f}/{r['dCD50_P90']:.2f} "
              f"q50={r['quarters_to_half_P10']:.1f}/{r['quarters_to_half_P50']:.1f}/{r['quarters_to_half_P90']:.1f} "
              f"Wspec={r['W_spec_P50']:.2f} Wbu={r['W_bottomup_P10']:.1f}/{r['W_bottomup_P50']:.1f}/{r['W_bottomup_P90']:.1f} "
              f"fbud={r['focus_budget_3s_P50']:.0f}/{r['half_DOF_P50']:.0f} Ywin={r['Y_window_today_P50']:.3f} "
              f"dF50tight={r['dF50_tightwindow_P50']:.0f} fbudtight={r['focus_budget_tight_3s_P50']:.0f} "
              f"beta_ov={r.get('dOV50_rss_beta_P50',float('nan')):.2f} beta_lin={r.get('dOV50_linear_beta_P50',float('nan')):.2f} "
              f"beta_f={r.get('dF50_beta_P50',float('nan')):.2f} beta_cd={r.get('dCD50_beta_P50',float('nan')):.2f}")


if __name__ == "__main__":
    main()
