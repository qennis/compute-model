"""G5: why our China numbers differ from CTS's (the factors underneath), and how much CTS leaving out HBM changes the gap.
Left: a log-scale bridge from our 2030 made-in-China output to CTS's, one step per factor of gapwhy/GAP_WHY.csv; the compute-per-
AI-wafer step is split into CTS's four ramps (gapwhy/GAP_WHY_PATH.csv) less our one growth rate. Right: the HBM effect.
Reads no export (the old G5 rows are carried over from the pack's G5_data.csv as plotted=False).
usage: g5_why.py OUT_DIR [--hbmoff=<ratio> --hbmoff-src=<text>] [--gapwhy=DIR]   (default: the probe ratio 1.054, marked provisional)

Inputs (PILZ-MERGE prep, 18 Dec 2026; env overrides, defaults = the 8 Dec run): GAP_WHY.csv / GAP_WHY_PATH.csv from --gapwhy=DIR or
$MATCH_GAPWHY_DIR, else build_cfg.GAPWHY (<MATCH_FIGSG_WORK>/gapwhy); the old G5 data $MATCH_G5_OLD_DATA (p10 / p90 of the 2030
endpoints); params/china_conversion.csv of the 8 Dec freeze $MATCH_G5_CONV; with --hbmoff the exports $MATCH_G5_QALL / $MATCH_G5_QOFF
(grid-20261208-f247787f-qx-all / -hbmoff). Those 8 Dec inputs were deleted in Dec 2026: when any input is missing the script prints
what is missing and exits 0 without drawing (G5 in the 9 Dec pack is the 8 Dec file; the 18 Dec pack carries GAP_WHY only)."""

import sys
import csv
import math
import os
from pathlib import Path
import numpy as np
import matplotlib.patches as mpatches

sys.path.insert(0, str(Path(__file__).parent))
import figs as F
from figs import C, frame, finish, log_y, SRC_CTS
import build_cfg
from pipeline.paths import comms_dir, data_dir, release_dir, worktrees_dir


def _p(env, default):
    return Path(os.environ.get(env) or default).expanduser()


GWD = _p("MATCH_GAPWHY_DIR", build_cfg.GAPWHY)
GW = GWD / "GAP_WHY.csv"
GP = GWD / "GAP_WHY_PATH.csv"
OLD = _p("MATCH_G5_OLD_DATA", release_dir() / "cts_pack/figures/_withdrawn_2026-12-08/G5_v236_data.csv")
HB = 2.52653
CTSTXT = _p("MATCH_CTS_TEXT", comms_dir() / "to_mini/ct_style/cts_netassessment_text.txt")
CONV = _p("MATCH_G5_CONV", worktrees_dir() / "freeze_f247787f_b/params/china_conversion.csv")
FOOT = ""


def rows_by_prefix(path):
    """All rows of a CSV."""
    return list(csv.DictReader(open(path, encoding="utf-8")))


QALL = _p("MATCH_G5_QALL", data_dir() / "qexport/grid-20261208-f247787f-qx-all")
QOFF = _p("MATCH_G5_QOFF", data_dir() / "qexport/grid-20261208-f247787f-qx-hbmoff")


def yearly(root):
    """china_added_q_domestic_baseline summed per calendar year (manifest china_flow labels), per draw; plus draw_ids."""
    import json

    m = json.load(open(root / "manifest.json"))
    a, ids = [], []
    for s_ in m["seeds"]:
        with np.load(root / "baseline" / f"s{s_}.npz") as z:
            a.append(z["china_added_q_domestic_baseline"])
            ids.append(z["draw_ids"])
    a, ids = np.concatenate(a), np.concatenate(ids)
    labs = m["columns"]["china_flow"]["labels"][: a.shape[1]]
    return {y: a[:, [k for k, l in enumerate(labs) if l.startswith(f"during-{y}Q")]].sum(axis=1) for y in (2027, 2028, 2029, 2030)}, ids


def main(out, hbm_off=None, hbm_src=None):
    """Draw G5 (bridge and HBM panel) and write its data files into out."""
    out = Path(out)
    need = [GW, GP, OLD, CONV, CTSTXT] + ([QALL / "manifest.json", QOFF / "manifest.json"] if hbm_off is not None else [])
    gone = [str(x) for x in need if not x.exists()]
    if gone:
        print("G5 (g5_why.py) SKIPPED, nothing drawn: inputs missing (the 8 Dec run's files were deleted; see the docstring):")
        for x in gone:
            print("  missing", x)
        return None
    out.mkdir(parents=True, exist_ok=True)
    W = rows_by_prefix(GW)
    P = rows_by_prefix(GP)
    w = lambda pre: next(r for r in W if r["factor"].startswith(pre))
    p = lambda pre, side: next(r for r in P if r["factor"].startswith(pre) and r["side"] == side)
    ours, cts30 = float(w("TOTAL")["ours_p50"]), float(w("TOTAL")["cts_value"])
    tot = cts30 / ours
    L = math.log(tot)
    # CTS's four ramps 2028 -> 2030, from its central inputs (GAP_WHY_PATH), and our one growth rate (GAP_WHY row 4)
    ramp = {
        k: float(p(k, "cts")["y2030"]) / float(p(k, "cts")["y2028"])
        for k in ("share of advanced wafers used for AI chips", "die yield", "packaging yield", "B300e per chip")
    }
    our_cpw = float(w("4. Compute per wafer")["ours_p50"])
    steps = [
        ("2027\nlevel", float(w("1. Level")["ratio_cts_over_ours"]), "src", "1. Level"),
        ("2027→28\ngrowth", float(w("2. Growth")["ratio_cts_over_ours"]), "arith", "2. Growth"),
        ("Wafer\ncapacity", float(w("3. Advanced-logic")["ratio_cts_over_ours"]), "src", "3. Advanced-logic"),
        ("AI share\nof wafers", ramp["share of advanced wafers used for AI chips"], "assumed", "4a"),
        ("Die\nyield", ramp["die yield"], "assumed", "4b"),
        ("Pack.\nyield", ramp["packaging yield"], "assumed", "4c"),
        ("Perf.\nper chip", ramp["B300e per chip"], "src", "4d"),
        ("Ours per\nwafer", 1.0 / our_cpw, "ours", "4. ours"),
        ("HBM\ngate", float(w("5. HBM")["ratio_cts_over_ours"]), "judg", "5. HBM"),
    ]
    resid = tot / np.prod([s[1] for s in steps])
    steps.append(("Resid-\nual", resid, "arith", "6. Residual"))
    shares = [math.log(s[1]) / L for s in steps]
    assert abs(sum(shares) - 1) < 1e-12
    cpw = np.prod([s[1] for s in steps[3:8]])
    cpw_share = sum(shares[3:8])
    # HBM panel
    hb_lim = 19.0 * 17.0 / 44.0 * HB  # CTS Table G6 p126: 19M B300e x (17x / 44x), the non-China numerator held
    hbm_ratio = float(w("HBM, our side")["ratio_cts_over_ours"]) if hbm_off is None else hbm_off
    prov = hbm_off is None
    off_lo = off_hi = None
    if not prov:  # the hbm_cap=off export: re-derive the ratio and the range, same draws as qx-all
        Yon, ion = yearly(QALL)
        Yoff, ioff = yearly(QOFF)
        assert np.array_equal(ion, ioff), "draw_ids differ"
        rm = {y: float(np.median(Yoff[y]) / np.median(Yon[y])) for y in Yon}
        assert abs(rm[2030] - hbm_off) < 5e-4, (rm[2030], hbm_off)
        hbm_ratio = rm[2030]
        off_lo, off_hi = (float(v) for v in np.percentile(Yoff[2030], (10, 90)))
        ours_off_exp = float(np.median(Yoff[2030]))
        assert abs(float(np.median(Yon[2030])) - ours) < 5e-4
        hbm_step = rm[2028] / rm[2030]  # ours' on/off change 2028 -> 2030 (GAP_WHY row 5 ours_p50) -> CTS / ours = 1 / that
        steps[8] = (steps[8][0], 1.0 / hbm_step, steps[8][2], steps[8][3])
        resid = tot / np.prod([s_[1] for s_ in steps[:9]])
        steps[9] = (steps[9][0], resid, steps[9][2], steps[9][3])
        shares = [math.log(s_[1]) / L for s_ in steps]
        assert abs(sum(shares) - 1) < 1e-12
        R0 = dict(rm=rm, share_raised=float(np.mean(Yoff[2030] > Yon[2030] * (1 + 1e-9))))
    ours_off = ours * hbm_ratio if prov else ours_off_exp  # the export's own median, not GAP_WHY's rounded 8.337 x ratio
    old = list(csv.DictReader(open(OLD, encoding="utf-8")))
    o30 = next(r for r in old if r["panel"] == "Made-in-China output" and r["series"].startswith("ours") and r["date"] == "end-2030")
    c30 = next(r for r in old if r["panel"] == "Made-in-China output" and r["series"] == "CTS" and r["date"] == "end-2030")
    if not (abs(float(o30["p50"]) - ours) < 1e-3 and abs(float(c30["p50"]) - cts30) < 1e-3):
        print(f"G5 (g5_why.py) SKIPPED, nothing drawn: {OLD.name}'s 2030 medians (ours {float(o30['p50']):.3f}, CTS {float(c30['p50']):.3f}) "
              f"are not {GW}'s (ours {ours:.3f}, CTS {cts30:.3f}); the HBM panel's p10 / p90 must come from the same run: set "
              "MATCH_G5_OLD_DATA to a G5 data file of that run")
        return None

    R = F.Rows("G5")
    R.add_pt("Bridge", "ours: made-in-China output during 2030 (start)", "No new controls", 2031.0, "M H100e", ours, source=w("TOTAL")["ours_basis"])
    cum = ours
    for (lab, m, kind, key), s in zip(steps, shares):
        R.add_pt(
            "Bridge",
            f"step {key}: {lab.replace(chr(10), ' ')}",
            "No new controls",
            2031.0,
            "x (CTS / ours)",
            m,
            source=(
                "GAP_WHY_PATH.csv CTS 2030 / 2028 central input"
                if key in ("4a", "4b", "4c", "4d")
                else "1 / GAP_WHY.csv row 4 ours_p50"
                if key == "4. ours"
                else "total / product of the other steps"
                if key.startswith("6")
                else "hbm_cap off export: ratio of medians off/on 2030 over 2028 (CTS 1.0)"
                if (key.startswith("5") and not prov)
                else f"GAP_WHY.csv row '{key}' ratio_cts_over_ours"
            ),
            extra=f"kind {kind}; share of log gap {s:.4f}; from {cum:.4f} to {cum * m:.4f} M H100e",
        )
        cum *= m
    R.add_pt(
        "Bridge",
        "CTS: made-in-China output during 2030 (end)",
        "No new controls",
        2031.0,
        "M H100e",
        cts30,
        source=w("TOTAL")["cts_basis"] + " (" + w("TOTAL")["cts_page"] + ")",
    )
    R.add_pt("HBM effect", "CTS as published", "No new controls", 2031.0, "M H100e", cts30, c30["p10"], c30["p90"], source=c30["source"])
    R.add_pt(
        "HBM effect",
        "CTS if HBM limited output (inferred)",
        "Table G6 variant",
        2031.0,
        "M H100e",
        hb_lim,
        source="CTS Table G6 p126: 19M B300e x 17 / 44 x 2.52653 (inference, not a published figure)",
        extra="no range published",
    )
    R.add_pt("HBM effect", "ours, HBM cap on (model default)", "No new controls", 2031.0, "M H100e", ours, o30["p10"], o30["p90"], source=o30["source"])
    R.add_pt(
        "HBM effect",
        "ours, HBM cap off",
        "No new controls",
        2031.0,
        "M H100e",
        ours_off,
        source=(hbm_src or "GAP_WHY.csv 'HBM, our side' ratio of medians 1.054 x ours"),
        p10=off_lo if off_lo is not None else "",
        p90=off_hi if off_hi is not None else "",
        extra="PROVISIONAL: probe, 100 draws; export pending"
        if prov
        else f"ratio of medians by year {R0['rm']}; share of draws raised in 2030 {R0['share_raised']:.3f}",
    )
    for r in old:
        r = dict(r)
        r["extra"] = "plotted=False (old G5 v236 panel, withdrawn 8 Dec)" + ("; " + r["extra"] if r["extra"] else "")
        R.rows.append(r)
    R.d("CTS / ours, made-in-China output during 2030", tot, "GAP_WHY.csv TOTAL cts_value / ours_p50")
    R.d("log gap ln(CTS / ours)", L, "")
    R.d("compute per AI wafer step (CTS ramps / ours)", cpw, "product of steps 4a-4d and 1 / ours")
    R.d("compute per AI wafer share of log gap", cpw_share, "sum of step shares 4a-4d, ours")
    R.d("residual multiplier", resid, "total / product of the other steps")
    R.d("CTS if HBM limited, M H100e", hb_lim, "19 x 17 / 44 x 2.52653")
    R.d("CTS published / CTS HBM-limited", cts30 / hb_lim, "")
    R.d("CTS HBM-limited / ours (cap on)", hb_lim / ours, "")
    R.d("ours cap off, M H100e", ours_off, "ours x hbm ratio")

    # ---- value lines, every number from GAP_WHY(_PATH).csv, the CTS text or params/china_conversion.csv
    import re

    T = re.sub(r"\s+", " ", CTSTXT.read_text(encoding="utf-8"))
    tf = re.search(r"TrendForce's forecast for Huawei and Cambricon \((\d+)k B300e; with a range of [^)]*\) and multiply it by ([\d.]+)", T)
    rm_ = re.search(r"Ascend 960 \(2027\) at ([\d,]+) TFLOP/s.*?the 980 \(2029\) at ([\d,]+).*?assume (\d+)% of reported values", T)
    oq = float(re.search(r"p50 ([\d.]+) M H100e a quarter", w("1. Level")["ours_basis"]).group(1))
    cg = next(r for r in csv.DictReader(open(CONV, encoding="utf-8")) if r["param"] == "conv.chip_growth_q")
    wc = p("advanced-logic capacity, 7nm", "cts")
    pp = lambda k: (float(p(k, "cts")["y2028"]), float(p(k, "cts")["y2030"]))
    a4, b4, c4, d4 = (pp(k) for k in ("share of advanced", "die yield", "packaging yield", "B300e per chip"))
    tfk, tfm = int(tf.group(1)), float(tf.group(2))
    vals_lines = {
        "start": "median of 10,000 draws",
        "1. Level": f"CTS {tfk * tfm / 1000:.1f}M B300e = TrendForce {tfk}k ×{tfm:.2f} · ours {oq:.2f}M H100e/qtr (Epoch, IFP)",
        "2. Growth": "CTS switches method (forecast → wafer formula); not split",
        "3. Advanced-logic": f"CTS {float(wc['y2028']):.0f}k → {float(wc['y2030']):.0f}k wafers/month (3-analyst mean) · ours ×{float(w('3. Advanced-logic')['ours_p50']):.2f} (tool fleet)",
        "4a": f"CTS {a4[0]:.0%} → {a4[1]:.0%} (CTS's DUVi report)",
        "4b": f"CTS {b4[0]:.0%} → {b4[1]:.0%}",
        "4c": f"CTS {c4[0]:.0%} → {c4[1]:.0%}",
        "4d": f"CTS {d4[0]:.2f} → {d4[1]:.2f} B300e: Huawei {rm_.group(1)} → {rm_.group(2)} TFLOP/s, mean of full and ×{int(rm_.group(3)) / 100:.2f}",
        "4. ours": f"ours: compute per chip +{float(cg['value_central']):.0%}/qtr (conv.chip_growth_q, range {float(cg['value_low']) * 100:.0f}-{float(cg['value_high']):.0%}), placeholder",
        "5. HBM": (
            f"ours: lifting the cap adds {R0['rm'][2028] - 1:.1%} (2028), {R0['rm'][2030] - 1:.1%} (2030) · CTS: no HBM limit"
            if not prov
            else "ours: cap effect flat 2028-30 (probe) · CTS: no HBM limit"
        ),
        "6. Residual": "medians of products ≠ products of medians",
        "end": "CTS 19M B300e × 2.52653",
    }
    global FOOT
    FOOT = (
        f"Placeholder = conv.chip_growth_q, one constant growth rate ({float(cg['value_central']):.0%} a quarter, range {float(cg['value_low']) * 100:.0f}-{float(cg['value_high']):.0%}) for compute per chip made,\n"
        "covering yield, node, design and the AI share of the logic fleet; no evidence row; marked 'Placeholder, wide' "
        "in params/china_conversion.csv."
    )
    assert cg["placeholder"] == "y" and cg["ledger_id"] == "" and "Placeholder, wide" in cg["note"]
    for r_ in R.rows:
        mk = re.match(r"step (.+?): ", r_["series"]) if r_["panel"] == "Bridge" else None
        if mk:
            r_["extra"] += f"; value line: {vals_lines[mk.group(1)]}"
    big = ["", "", "two", "three", "four", "five", "six", "seven"]
    title = (
        f"CTS's China makes about {big[round(tot)]} times our AI chips in 2030, mostly from assumed gains per AI wafer;\n"
        f"under CTS's own HBM-limited variant, its 2030 falls from {cts30:.0f}M to about {hb_lim:.1f}M H100e"
    )
    sub = (
        "AI chips made in China during 2030, no new controls, M H100e on a log scale; medians, whiskers 80% intervals.\n"
        "Left: each input with its values (ours vs CTS), multiplier and share of the gap. Right: how each side counts HBM."
    )
    fig, axes = frame(title, sub, SRC_CTS + ", pp. 116-118, Table G6 p. 126", 1, 2, sharey=False, stub=False, right=0.975, wspace=0.10, left=0.075)
    a, b = axes
    pa = a.get_position()
    ytop, ybot = pa.y1, 0.205
    a.set_position([0.43, ybot, 0.305, ytop - ybot])
    b.set_position([0.79, ybot, 0.185, ytop - ybot])
    YL = (4.0, 300.0)
    XL = (4.0, 1000.0)
    STY = {
        "src": dict(color=C.INK, alpha=0.85, hatch=None, ec=C.INK),
        "assumed": dict(color="none", alpha=1.0, hatch="////", ec=C.INK),
        "judg": dict(color="none", alpha=1.0, hatch="////", ec=C.INK),
        "arith": dict(color="none", alpha=1.0, hatch=None, ec=C.GRAPHITE),
        "ours": dict(color="none", alpha=1.0, hatch="////", ec=C.RED),
    }
    n = len(steps)
    VAL = vals_lines
    names = ["Ours, 2030"] + [s_[0].replace("\n", " ").replace("Resid- ual", "Residual") for s_ in steps] + ["CTS, 2030"]
    lines = [VAL["start"]] + [VAL[s_[3]] for s_ in steps] + [VAL["end"]]
    H_ = 0.62
    a.barh(0, ours - YL[0], left=YL[0], color=C.RED, height=H_)
    a.text(ours * 1.08, 0, f"{ours:.1f}", ha="left", va="center", fontsize=11.5, fontweight="bold", color=C.RED)
    cum = ours
    for i, ((lab, m, kind, key), s_) in enumerate(zip(steps, shares), start=1):
        lo, hi = sorted((cum, cum * m))
        st = STY[kind]
        if abs(m - 1) < 0.01:
            a.vlines(cum, i - H_ / 2, i + H_ / 2, color=C.INK, lw=2.4)
        else:
            a.barh(i, hi - lo, left=lo, height=H_, color=st["color"], alpha=st["alpha"], hatch=st["hatch"], edgecolor=st["ec"], lw=1.3)
        a.vlines(cum * m, i + H_ / 2, i + 1 - H_ / 2, color=C.GRAPHITE, lw=0.8, ls=":")
        col = C.RED if kind == "ours" else C.INK
        a.text(hi * 1.08, i, f"×{m:.2f}   {(0.0 if abs(s_) < 0.005 else s_):.0%}", ha="left", va="center", fontsize=10.5, color=col, fontweight="bold")
        cum *= m
    assert abs(cum - cts30) < 1e-9
    a.barh(n + 1, cts30 - YL[0], left=YL[0], color=C.INK, height=H_)
    a.text(cts30 * 1.08, n + 1, f"{cts30:.1f}", ha="left", va="center", fontsize=11.5, fontweight="bold", color=C.INK)
    a.axhspan(3.5, 8.5, color=C.MUTED, alpha=0.16, lw=0, zorder=0)
    a.text(
        XL[1] * 0.93,
        3.62,
        f"compute per AI wafer,\n2028→30: ×{cpw:.2f},\n{cpw_share:.0%} of the gap",
        ha="right",
        va="top",
        fontsize=9.5,
        color=C.INK,
        fontweight="bold",
        linespacing=1.15,
    )
    a.set_ylim(n + 1.6, -0.6)
    a.set_yticks([])
    from matplotlib.transforms import blended_transform_factory

    tr = blended_transform_factory(a.transAxes, a.transData)
    for i, (nm, ln) in enumerate(zip(names, lines)):
        a.text(-0.015, i + 0.04, nm, transform=tr, ha="right", va="bottom", fontsize=9.8, fontweight="bold", color=C.RED if i in (0, 8) else C.INK)
        a.text(-0.015, i + 0.06, ln, transform=tr, ha="right", va="top", fontsize=8.2, color=C.GRAPHITE, linespacing=1.0)
    a.set_xscale("log")
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

    a.xaxis.set_major_locator(FixedLocator([5, 10, 20, 50, 100, 200, 500]))
    a.xaxis.set_minor_formatter(NullFormatter())
    a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a.set_xlim(*XL)
    a.grid(axis="y", visible=False)
    a.grid(axis="x", visible=True)
    F.ptitle(a, f"From our {ours:.1f}M to CTS's {cts30:.1f}M H100e (×{tot:.2f})")
    hand = [
        mpatches.Patch(facecolor=C.INK, alpha=0.85, label="CTS input sourced (forecast, analysts, roadmap)"),
        mpatches.Patch(facecolor="none", hatch="////", edgecolor=C.INK, label="CTS input assumed"),
        mpatches.Patch(facecolor="none", edgecolor=C.GRAPHITE, label="arithmetic"),
        mpatches.Patch(facecolor="none", hatch="////", edgecolor=C.RED, label="ours: placeholder (see note)"),
    ]
    fig.legend(
        handles=hand,
        loc="lower left",
        bbox_to_anchor=(0.075, 0.118),
        ncol=4,
        frameon=False,
        fontsize=9,
        handlelength=1.6,
        columnspacing=1.4,
        labelcolor=C.GRAPHITE,
    )
    fig.text(0.075, 0.098, FOOT, ha="left", va="top", fontsize=9.5, color=C.GRAPHITE, linespacing=1.25)
    # right: HBM
    bx = [0, 1, 2.0, 2.62]
    b.bar(0, cts30 - YL[0], bottom=YL[0], color=C.INK, width=0.6)
    b.bar(1, hb_lim - YL[0], bottom=YL[0], color="none", edgecolor=C.INK, hatch="////", width=0.6, lw=1.4)
    b.bar(2.0, ours - YL[0], bottom=YL[0], color=C.RED, width=0.5)
    b.bar(2.62, ours_off - YL[0], bottom=YL[0], color="none", edgecolor=C.RED, ls="-" if not prov else "--", width=0.5, lw=1.4)
    import matplotlib.patheffects as pe

    wk = [(0, float(c30["p10"]), float(c30["p90"])), (2.0, float(o30["p10"]), float(o30["p90"]))] + ([(2.62, off_lo, off_hi)] if off_lo else [])
    for xw, lo_, hi_ in wk:
        halo = [pe.Stroke(linewidth=4.2, foreground=C.CREAM), pe.Normal()]  # visible over the dark bars and the cream ground alike
        b.vlines(xw, lo_, hi_, color=C.GRAPHITE, lw=1.6, zorder=6, path_effects=halo)
        b.hlines([lo_, hi_], xw - 0.08, xw + 0.08, color=C.GRAPHITE, lw=1.6, zorder=6, path_effects=halo)
    tx = [f"{cts30:.1f}", f"{hb_lim:.1f}\ninferred", f"{ours:.1f}", f"{ours_off:.1f}" + ("\nprovisional" if prov else "")]
    ty = [float(c30["p90"]), hb_lim, float(o30["p90"]), off_hi if off_hi else ours_off]
    for x, t, y, cl in zip(bx, tx, ty, [C.INK, C.INK, C.RED, C.RED]):
        b.text(x + (0.1 if x == 2.62 else 0), y * 1.06, t, ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=cl, linespacing=1.1)
    b.set_xticks(bx)
    b.set_xticklabels(["CTS as\npublished", "CTS, HBM-\nlimited", "Ours,\ncap on", "cap\noff"], fontsize=9.5)
    b.set_xlim(-0.5, 3.1)
    log_y(b, "{:,.0f}", subs=(1.0, 2.0, 5.0))
    b.set_ylim(*YL)
    F.ptitle(b, "Counting HBM")
    finish(fig, axes, out, "G5")
    R.write(out / "G5_data.csv")
    print(
        f"G5 written: total x{tot:.3f}, cpw x{cpw:.3f} ({cpw_share:.3f}), resid {resid:.4f}, hbm-limited {hb_lim:.3f}, ours off {ours_off:.3f} "
        f"({'provisional' if prov else 'export'})"
    )


if __name__ == "__main__":
    kw = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[2:] if "=" in a}
    if "--gapwhy" in kw:
        GWD = Path(kw["--gapwhy"]).expanduser()
        GW, GP = GWD / "GAP_WHY.csv", GWD / "GAP_WHY_PATH.csv"
    main(sys.argv[1], float(kw["--hbmoff"]) if "--hbmoff" in kw else None, kw.get("--hbmoff-src"))
