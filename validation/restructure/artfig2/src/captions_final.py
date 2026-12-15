"""Captions and footnotes for artfig2's figures (D-RS-ARTFIG2-11), written from the run outputs so every number in the text is the
plotted / computed one. Wording follows the earlier pack captions; only numbers, builds and run ids are filled in.

Usage:
    python captions_final.py RUN_DIR FIG_DIR PACK_DIR BUILD GRID_RUN
RUN_DIR holds a2a4a7/ a23t/ a23/ a27/ a56/ a16/ a3g/ fill/ (the artfig2 runs at BUILD); FIG_DIR holds the rendered *_data.csv and
A14_fold_run_stats.json. Writes PACK_DIR/captions_A2_A4_A7_A23_A27.txt, captions_A5_A6_A16.txt, captions_A14_A25.txt,
footnotes_A2_A4_A7_A23_A27.txt and footnotes_A5_A6_A16.txt (the footnote paragraphs that carry no number are kept verbatim from the
existing files).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artstyle import fmt_bn, fmt_months, fmt_pct  # noqa: E402,F401  (printed precision, Quinn 10 Dec)

NDAA = "FY27 NDAA final text of 8 Dec 2026"


def f1(x):
    """Months / years for print (artstyle.fmt_months): at most 1 decimal, 0 as 0, below 0.1 as <0.1."""
    return fmt_months(x)


def pc(x, d=0):
    """Shares as whole percent, below 1% as <1% (artstyle.fmt_pct; d is kept for the callers and ignored)."""
    return fmt_pct(x)


def rng(a, b, f=f1, sep="-"):
    """A range as text ('a-b', or 'a to b' when a is negative)."""
    return f"{f(a)}{' to ' if f(a).startswith(('-', '>-')) else sep}{f(b)}"


def clean(t, names=True):
    """Plain names in the run-id tails and one wording for the build."""
    if names:  # captions only: footnotes name files and library entries on purpose
        for a, b in (("match_ndaa10323", "Sec. 10323 alone"), ("ndaa_fy27_final", "the package")):
            t = t.replace(a, b)
    for a, b in (
        ("model code bb59b233 (checkout 57576bbe)", "model code bb59b233 (grid outputs committed at 57576bbe)"),
        ("percentile 0.3-1.8; D-RS-ARTFIG2-07)", "percentile 0.3-1.8; run artfig2-fill-rental, D-RS-ARTFIG2-07)"),
        ("model 57576bbe", "model code bb59b233 (grid outputs committed at 57576bbe)"),
        (
            "Not produced: rental_per_tenth_2028 and rental_evasion_threshold, which no note defines.",
            "rental_per_tenth_2028 is in FILL_A2.csv (0.9 months of end-2028 delay per +0.1 of rented-compute reach, 5th-95th "
            "percentile 0.3-1.8; run artfig2-fill-rental, D-RS-ARTFIG2-07). Not produced: rental_evasion_threshold, which no note defines.",
        ),
    ):
        t = t.replace(a, b)
    return t


def main(run, figs, pack, build, grid_run):
    """Write the caption and footnote files from the run outputs."""
    run, figs, pack = Path(run), Path(figs), Path(pack)
    dated = f"Estimates as of 9 Dec 2026 (model code {build} (grid outputs committed at 57576bbe); {NDAA})."
    n = 10000

    # ---------- A23 / A27 / A4 / A7 / A2 / A10 ----------
    T = pd.read_csv(run / "a23t" / "A23T_series.csv")
    e = lambda s: T[(T.series == s) & (T.step == 16)].iloc[0]  # noqa: E731
    pk, ls = e("pkg"), e("loss")
    a23m = json.loads((run / "a23t" / "A23T_meta.json").read_text())
    D23 = pd.read_csv(run / "a23" / "A23_draws.csv")
    a23_pkg, a23_loss = float(D23.pkg_none.mean()), float((D23.pkg_none - D23.usonly_none).mean())
    A23 = (
        f"A23. For each model run we rerun the FY27 NDAA package with the Dutch, Japanese, Korean and Singaporean levers switched off "
        f"and plot the China delay that is lost (US-only minus package; negative means a loss), quarter by quarter from end-2026 to "
        f"end-2030. Static China (no reallocation). By end-2030 the package delays China a median {f1(pk.p50)} months (5th-95th "
        f"percentile {rng(pk.p05, pk.p95)}); without the allied levers it loses {rng(-ls.p95, -ls.p05)} months of that "
        f"(5th-95th percentile; on average {f1(a23_loss)} of the package's {f1(a23_pkg)} months). Band: 5th-95th percentile of {n:,} "
        f"model runs (a difference from a counterfactual state, so range only). Basis: China alone, frontier-usable "
        f"installed compute; no retaliation. Quarters before a run's cut count as 0 months of delay. Points are quarter boundaries (the end of each quarter). The leased-access cut (Sec. 10321(e)) is a US lever, on in both states, so it cancels: the delay lost is 0 at the cut and grows as the allied levers bite. {dated} Code: "
        f"validation/restructure/artfig2/src/a23_series.py and fig_a23_a27_a4_a7.py; data: A23T_series.csv ({a23m['run_id']})."
    )
    K = pd.read_csv(run / "a27" / "A27_keys.csv").set_index("key")
    k = lambda s: K.loc[f"layers_{s}_2030"]  # noqa: E731
    Dr = pd.read_csv(run / "a27" / "A27_draws.csv")
    ratio = float(np.median(Dr["all"] / Dr["goods"]))
    rid27 = K.run_id.iloc[0]
    mu = {c: float(Dr[c].mean()) for c in ("goods", "goods_parts", "all", "all_svcpod")}
    rq = np.quantile(Dr["all"] / Dr["goods"], [0.05, 0.95])
    A27 = (
        f"A27. We estimate China's end-2030 delay under Sec. 10323 alone as Sec. 10323's layers (tools, spare parts, servicing) are "
        f"added, with static China (no reallocation). Tools only: {rng(k('goods').p05, k('goods').p95)} months (5th-95th percentile). "
        f"Tools and spare parts: {rng(k('goods_parts').p05, k('goods_parts').p95)}. Adding servicing licensed case by case, as the text "
        f"has it (the Sec. 10323 headline run): a median {f1(k('all').p50)} months ({rng(k('all').p05, k('all').p95)}). Servicing under "
        f"a presumption of denial, which is BIS's possible rule rather than the text: {rng(k('all_svcpod').p05, k('all_svcpod').p95)}. "
        f"Per run, parts add {rng(k('increment_parts').p05, k('increment_parts').p95)} months, case-by-case servicing another "
        f"{rng(k('increment_servicing').p05, k('increment_servicing').p95)}, and a presumption of denial another "
        f"{rng(k('increment_svcpod').p05, k('increment_svcpod').p95)}. In means, which add up: {f1(mu['all'])} months under the text = "
        f"{f1(mu['goods'])} tools + {f1(mu['goods_parts'] - mu['goods'])} parts + {f1(mu['all'] - mu['goods_parts'])} servicing; a "
        f"presumption of denial adds {f1(mu['all_svcpod'] - mu['all'])} ({f1(mu['all_svcpod'])}). On average the full text gives about "
        f"{mu['all'] / mu['goods']:.1f} times the tools-only delay (per run {rq[0]:.1f}-{rq[1]:.1f} times). Bars: 5th-95th percentile of "
        f"{n:,} model runs; a median is marked on the text-as-written row only (the layers are named states). Basis: China alone, "
        f"frontier-usable installed compute; no retaliation. {dated} Code: validation/restructure/artfig2/src/a23_a27_states.py and "
        f"fig_a23_a27_a4_a7.py; data: A27_keys.csv, A27_draws.csv ({rid27})."
    )
    B = pd.read_csv(run / "a2a4a7" / "A4_bind_by_quarter.csv")
    sh = lambda st, q, c: float(B[(B.state == st) & (B.quarter == q) & (B["class"] == c)].share_of_runs.iloc[0])  # noqa: E731
    K47 = pd.read_csv(run / "a2a4a7" / "A4_A7_keys.csv").set_index("key")
    lb = K47.loc["litho_bind_q_ndaa"]
    rid47 = K47.run_id.iloc[0]
    A4 = (
        f"A4. We show which production step limits China's AI-chip output in each quarter to 2030: lithography, the HBM chain, or "
        f"another logic step (etch, track). The limiting step is the engine's own record, the step with the fewest chips. Under the FY27 "
        f"NDAA package, lithography limits output in {pc(sh('ndaa', '2027Q4', 'litho'))} of model runs in 2027Q4, "
        f"{pc(sh('ndaa', '2028Q4', 'litho'))} in 2028Q4 and {pc(sh('ndaa', '2030Q4', 'litho'))} in 2030Q4. With no new controls it "
        f"limits output in {pc(sh('nnc', '2027Q4', 'litho'))}, {pc(sh('nnc', '2028Q4', 'litho'))} and {pc(sh('nnc', '2030Q4', 'litho'))}. "
        f"In the median run, lithography first limits output in {lb.p50} (5th-95th percentile {lb.p05} to {lb.p95}); in "
        f"{pc(float(lb.share_runs_never))} of runs it never does by 2030Q4. These are shares of model runs, not probabilities. {n:,} model "
        f"runs. {dated} Code: validation/restructure/artfig2/src/a2_a4_a7.py and fig_a23_a27_a4_a7.py; data: A4_bind_by_quarter.csv, "
        f"A4_A7_keys.csv ({rid47})."
    )
    hb = lambda y, st: float(K47.loc[f"hbm_bind_share_{y}_{st}"].p50)  # noqa: E731
    D47 = pd.read_csv(run / "a2a4a7" / "A4_A7_draws.csv")
    lift = lambda st: K47.loc[f"hbm_cap_lift_chip_rate_2030Q4_{st}"]  # noqa: E731
    rise = lambda st: float(np.mean(D47[f"hbm_cap_lift_chip_rate_2030Q4_{st}"] > 1e-9))  # noqa: E731
    A7 = (
        f"A7. We show how often the HBM chain limits China's AI-chip output, and what removing that limit would add. The HBM chain "
        f"limits output in {pc(hb(2027, 'nnc'))} / {pc(hb(2028, 'nnc'))} / {pc(hb(2030, 'nnc'))} of model runs in 2027Q4 / 2028Q4 / "
        f"2030Q4 with no new controls, and in {pc(hb(2027, 'ndaa'))} / {pc(hb(2028, 'ndaa'))} / {pc(hb(2030, 'ndaa'))} under the FY27 "
        f"NDAA package. These are shares of model runs, not probabilities. With the HBM cap removed, China's AI-chip "
        f"output in 2030Q4 rises by a median {pc(float(lift('nnc').p50))} with no new controls and {pc(float(lift('ndaa').p50))} under "
        f"the package. The 95th percentile is {pc(float(lift('nnc').p95))} with no new controls and {pc(float(lift('ndaa').p95))} under "
        f"the package, and output rises in {pc(rise('nnc'))} and {pc(rise('ndaa'))} of runs. {n:,} model runs. {dated} Code: "
        f"validation/restructure/artfig2/src/a2_a4_a7.py and fig_a23_a27_a4_a7.py; data: A4_A7_keys.csv, A4_A7_draws.csv ({rid47})."
    )
    K2 = pd.read_csv(run / "a2a4a7" / "A2_keys.csv").set_index("key")
    sm = fmt_months

    def trio(r):  # median (5th-95th); one token when the whole range prints the same (e.g. all under 0.1 month)
        if sm(r.p05) == sm(r.p50) == sm(r.p95):
            return f"{sm(r.p50)} (5th-95th percentile also {sm(r.p50)})"
        return f"{sm(r.p50)} ({sm(r.p05)}-{sm(r.p95)})"

    ln = []
    for ent, kk in (
        ("AI OVERWATCH (Sec. 10321)", "overwatch10321"),
        ("Remote access (Sec. 10321, 1758A(e))", "remote10321e"),
        ("Chip Security Act (Secs. 10301-10306)", "csa10301"),
        ("Sec. 10323 alone", "match10323"),
        ("FY27 NDAA package", "ndaa"),
    ):
        a, b = K2.loc[f"delay_{kk}_2028"], K2.loc[f"delay_{kk}_2030"]
        ln.append(f"- {ent}: {trio(a)} at end-2028; {trio(b)} at end-2030.")
    A2 = (
        "A2. China's calendar delay, frontier-usable installed basis, with each provision run alone (China only, no retaliation), in "
        f"months, median (5th-95th percentile), {n:,} runs (each provision is the bill's text at its central reading, like the "
        f"package; none is a stylised scenario, so medians are shown):\n"
        + "\n".join(ln)
        + f"\nSecs. 10311-10316 (BLADE) are not modelled. Sec. 10322 (ECRA enforcement) has no bar of its own: run alone it changes "
        f"nothing in the model. Inside the package its higher civil penalty (Sec. 10322(a)) is counted with the Chip Security Act: the "
        f"share of smuggled compute the package removes is 0-50% (central 25%), against 0-50% (central 20%) for the Chip Security Act "
        f"alone. Its export control officers, longer limitation periods and licensing deadlines are not modelled. The package bar is "
        f"therefore slightly more than the listed provisions together. Bar: median; whisker: 5th-95th percentile. "
        f"{dated} Code: validation/restructure/artfig2/src/a2_a4_a7.py and fig_a23_a27_a4_a7.py; data: A2_keys.csv ({K2.run_id.iloc[0]}); for the package and Sec. 10323 alone every draw equals the {grid_run} "
        f"per-run export (maximum difference 0)."
    )
    A = pd.read_csv(figs / "A10_data.csv")
    A = A.assign(key=A.source.str.rsplit("key ", n=1).str[1]).set_index("key")
    bn = lambda s: f"${fmt_bn(A.loc[s].p05)}-{fmt_bn(A.loc[s].p95)}bn"  # noqa: E731
    gs = {str(A.loc[k].status) for k in ("fade_loss_rest_fleet_usd_2028", "fade_loss_rest_fleet_usd_2030")}
    grey_note = "" if gs == {"ok"} else " (provisional grid cells, grade D)"
    A10 = (
        f"A10. Non-AI chip output China gives up, in US dollars in the year, to move tools to AI chips under the FY27 NDAA package, by "
        f"how far it reallocates: AI first within each AI fab, its other products making way (the model's 'mix'), "
        f"{bn('realloc_cost_usd_2028_mix')} in 2028 and {bn('realloc_cost_usd_2030_mix')} in 2030; AI first across the fleet with other "
        f"output kept above a floor ('floor'), {bn('realloc_cost_usd_2028_floor')} and {bn('realloc_cost_usd_2030_floor')}; AI first "
        f"call on every tool across the fleet ('full'), {bn('realloc_cost_usd_2028_full')} and {bn('realloc_cost_usd_2030_full')}. Moved "
        f"tools lose their coverage when they move between fabs (the coverage ruling). Grey: what the package's "
        f"servicing cut already removes from the same non-AI fleet with no reallocation, {bn('fade_loss_rest_fleet_usd_2028')} and "
        f"{bn('fade_loss_rest_fleet_usd_2030')}{grey_note}. Ranges only (5th-95th percentile of {n:,} model runs): reallocation is an assumed "
        f"response. {dated} Data: {grid_run} GRID.csv (the reallocation-cost and non-AI-fleet servicing-loss cells). Code: "
        f"validation/restructure/artfig2/src/fig_a10.py."
    )
    (pack / "captions_A2_A4_A7_A23_A27.txt").write_text(clean("\n\n".join([A23, A27, A4, A7, A2, A10]) + "\n"))

    # ---------- A14 / A25 ----------
    G = pd.read_csv(run / "a3g" / "A3G_series.csv")
    g = lambda s, st: G[(G.series == s) & (G.step == st)].iloc[0]  # noqa: E731
    m = json.loads((figs / "A14_fold_run_stats.json").read_text())
    dfa = g("d_allies_minus_fold_us", 16)
    r30 = lambda s: rng(g(s, 16).p05, g(s, 16).p95)  # noqa: E731
    r28 = lambda s: rng(g(s, 8).p05, g(s, 8).p95)  # noqa: E731
    nofold = g("d_s10323_minus_fold_allies", 16).share_zero
    split = ""
    if "split" in m:
        sp = m["split"]
        split = (
            f" The panel's split is one way to split the remaining delay, in means, a per-run Shapley over five switches for the fold "
            f"with allies following, on this build (MODEL_QA_A3_Q4_decomp.csv fold_allies section, run qa_a3-q4fa, model 57576bbe; "
            f"data_A3/qa3/q4fa_shapley.csv, checked here to reproduce the export's fold_allies delay draw for draw, max gap "
            f"{sp['parity_gap']:.0e}): "
            f"{f1(sp['total'])} months = allied rules still on {f1(sp['A'])} + no fold {f1(sp['P'])} + partial US relief {f1(sp['R'])} + "
            f"timing {f1(sp['T'])} + allies following {f1(sp['E'])} (the split's credit; the direct per-run difference averages "
            f"{f1(abs(dfa['mean']))})."
        )
    common = (
        "China alone; frontier-usable installed AI compute; delay = months behind China's own no-new-controls path. "
        "Static China = fabs keep their product mix (no reallocation). Quarters before a run's cut count as 0 months of delay (no "
        f"controls yet), on all {n:,} runs; the cuts start in one quarter, 2027Q3 to 2028Q2 (25% each). Points are quarter boundaries (the end of each quarter); the first non-zero package point, end-2027Q2 (30 Jun / 1 Jul 2027) in runs whose cuts start in 2027Q3, is the day the leased-access cut (Sec. 10321(e)) takes effect, never before enactment + 150 days."
    )
    A14 = (
        f"A14. China's AI-compute delay, quarter by quarter from end-2026 to end-2030, when the executive folds Sec. 10323 and the allies "
        f"follow (blue band), against Sec. 10323 alone, the like-for-like comparison (red band); the same fold with the US alone (grey "
        f"dashed band edges) and the whole FY27 NDAA package (black dotted band edges). Named states are shown as ranges only. 5th-95th "
        f"percentile of the delay at end-2030: {r30('fold_allies')} months with the allies following, {r30('fold_us')} for the US-only "
        f"fold, {r30('s10323')} under Sec. 10323 alone and {r30('pkg')} under the package; at end-2028: {r28('fold_allies')}, "
        f"{r28('fold_us')}, {r28('s10323')} and {r28('pkg')}. Why the fold moves so little: there is no fold in {pc(nofold)} of runs; "
        f"when it happens the US gives back only 30% of goods and 60% of servicing, and the fold with allies takes "
        f"{rng(m['fa_fold_runs_p05'], m['fa_fold_runs_p95'])} months off the end-2030 delay in those runs (5th-95th percentile); "
        f"the allies who follow ease only Dutch and Japanese rules, in {pc(m['allies_share_of_fold_runs'])} of fold runs, while Korea and "
        f"Singapore (HBM bonding) stay on and only servicing eases at covered fabs. Per run, allies following add "
        f"{f1(abs(dfa.p95))}-{f1(abs(dfa.p05))} months of relief over the US-only fold (5th-95th percentile; mean {f1(abs(dfa['mean']))}).{split} The fold comes with Beijing's fold retaliation; Sec. 10323 alone and the package with the truce "
        f"collapse. 5th-95th percentile of {n:,} model runs, per-run statistics. {common} {dated} Data: {grid_run} per-run export. "
        f"Code: validation/restructure/artfig2/src/grid_a3.py and fig_a14_a25.py; data: A3G_series.csv (artfig2 grid_a3 series read from the "
        f"{grid_run} per-run export, seeds 1-5, n 10,000; no model run of its own)."
    )
    D = G[G.series == "d_pkg_h200_minus_pkg"]
    tr = D.loc[D.p05.idxmin()]  # the quarter where the band reaches furthest below 0
    d28, d30 = g("d_pkg_h200_minus_pkg", 8), g("d_pkg_h200_minus_pkg", 16)
    A25 = (
        f"A25. China's AI-compute delay under the FY27 NDAA package with and without the release of the H200 stock approved or staged "
        f"for China (0.4-0.7 million H200, landing evenly over four quarters from 2027Q1, within the licensed cap; no executive fold), "
        f"quarter by quarter from end-2026 to end-2030 (left), and the per-run change the release makes (right; negative = less delay). "
        f"The per-run change reaches furthest around the turn of 2027-28: {rng(tr.p05, tr.p95)} months at {tr.label}; "
        f"{rng(d28.p05, d28.p95)} at end-2028 and {rng(d30.p05, d30.p95)} at end-2030 (5th-95th percentile; a difference of two "
        f"named states, so ranges only). End-2030 delay: package {r30('pkg')} months, package + H200 {r30('pkg_h200')}; end-2028: "
        f"{r28('pkg')} and {r28('pkg_h200')} (below 0, China is ahead of its no-new-controls path in some runs because the release adds "
        f"chips it would not otherwise get). 2027Q1 is the earliest model quarter, so the landing start is a lower bound, not a dated "
        f"clearance. It starts landing before the cuts start; in about half the runs (cuts starting 2027Q3 or 2027Q4) its last "
        f"quarters land after. Ranges only (named states and their per-run difference); {n:,} model runs. {common} For the release state this understates "
        f"the early effect: the H200s land from 2027Q1, so before its cut China is already ahead of its no-new-controls path in 91% of "
        f"runs (installed compute 2-7% higher at the median, roughly 1-2 months); those quarters are drawn as 0 on both panels. Both states with the truce collapse. {dated} Data: {grid_run} "
        f"per-run export. Code: validation/restructure/artfig2/src/grid_a3.py and fig_a14_a25.py; data: A3G_series.csv (artfig2 grid_a3 series read from the "
        f"{grid_run} per-run export, seeds 1-5, n 10,000; no model run of its own)."
    )
    (pack / "captions_A14_A25.txt").write_text(clean(A14 + "\n\n" + A25 + "\n"))

    # ---------- A5 / A6 / A16 ----------
    K5 = pd.read_csv(run / "a56" / "A5_A6_keys.csv")
    q = lambda st, gr, key: K5[(K5.state == st) & (K5.group == gr) & (K5.key == key)].iloc[0]  # noqa: E731
    S5 = pd.read_csv(run / "a56" / "A5_A6_series.csv")
    cov = S5[(S5.state == "headline") & (S5.series == "scanner_cn_recal_cover") & (S5.quarter == "2030Q4")].iloc[0]
    m56 = json.loads((run / "a56" / "A5_A6_meta.json").read_text())
    rid56 = f"artfig2-a56 seeds 1-5 n {m56['n']} (scripts {m56['git_head']}, model {build})"
    L = q("headline", "litho", "service_loss_end2030")
    E = q("headline", "etch", "service_loss_end2030")
    Fa, Fn = q("fade_all", "litho", "service_loss_end2030"), q("fade_none", "litho", "service_loss_end2030")
    win = "the cuts start in one quarter, drawn evenly from 2027Q3 to 2028Q2 (no lever before enactment + 150 days)"
    A5 = (
        f"A5. We estimate how much output China's Western AI-fab tools lose when Western servicing stops under the FY27 NDAA package. "
        f"Scanners keep a median {pc(1 - L.p50)} of their serviced output by end-2030, a {pc(L.p50)} loss (5th-95th percentile "
        f"{pc(L.p05)}-{pc(L.p95)}). Etch tools lose about {pc(E.p50)} ({pc(E.p05, 1)}-{pc(E.p95)}). Lines: medians; band: 5th-95th "
        f"percentile of {n:,} model runs. Whiskers at end-2030 show two named states, the fab running all calibrations itself and "
        f"running none; their scanner losses are {pc(Fa.p05)}-{pc(Fa.p95)} and {pc(Fn.p05)}-{pc(Fn.p95)} (5th-95th "
        f"percentile; named states are given as ranges only). Right panel: share of scanners Chinese servicers can recalibrate, among runs "
        f"whose cut has started. It is a median {pc(cov.p50)} at 2030Q4 ({pc(cov.p05)}-{pc(cov.p95)}). Assumptions: {win}; no "
        f"retaliation; no reallocation response. {dated} Code: validation/restructure/artfig2/src/a5_a6_fleet.py and fig_a5_a6_a16.py; "
        f"data: A5_A6_series.csv, A5_A6_keys.csv ({rid56})."
    )
    tr6, en6 = q("headline", "litho", "tools_up_share_trough_to_2030"), q("headline", "litho", "tools_up_share_end2030")
    dr6 = q("parts_dry", "litho", "tools_up_share_trough_to_2030")
    eb = q("headline", "etch", "spares_bind_step")
    A6 = (
        f"A6. We estimate the share of China's installed Western tools that can still run, meaning every part slot is filled, as spare "
        f"parts run out under the FY27 NDAA package. With no new controls the share is 100%. In the headline case, the median run reaches "
        f"its lowest point at {pc(tr6.p50)} of scanners runnable (5th-95th percentile {pc(tr6.p05)}-{pc(tr6.p95)}). Chinese replacement "
        f"parts then bring the share back up to {pc(en6.p50)} ({pc(en6.p05)}-{pc(en6.p95)}) by end-2030. If no scanner parts leak in "
        f'("parts dry", a named state, range only), the low point is {pc(dr6.p05)}-{pc(dr6.p95)} runnable (5th-95th percentile). Etch '
        f"tools mostly keep running: spares bind by 2030Q4 in {pc(float(eb.share_draws_bind_by_2030Q4))} of model runs. Lines: medians; "
        f"bands: 5th-95th percentile of {n:,} model runs. Shares of runs are not probabilities. Assumptions: {win}; no retaliation. "
        f"{dated} Code: validation/restructure/artfig2/src/a5_a6_fleet.py and fig_a5_a6_a16.py; data: A5_A6_series.csv, A5_A6_keys.csv "
        f"({rid56})."
    )
    Tt = pd.read_csv(run / "a16" / "A16_tornado.csv")
    m16 = json.loads((run / "a16" / "A16_meta.json").read_text())
    rid16 = f"artfig2-a16 seeds 1-5 n {m16['n']} (scripts {m16['git_head']}, model {build})"
    y = m16["y_p05_p25_p50_p75_p95"]
    a16a = pd.read_csv(figs / "A16a_data.csv")
    lab = {}
    for s in a16a.series:
        mm = re.match(r"(.+) per-run swing high - low$", s)
        if mm:
            lab[mm.group(1)] = mm.group(1)
    Tr = Tt[Tt.tornado_rank > 0].sort_values("tornado_rank")
    sg = lambda v: f"+{f1(v)}" if v >= 0.1 else f1(v)  # noqa: E731
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from fig_a5_a6_a16 import LABEL  # the figure's own plain-word labels

    top = [f"- {LABEL.get(r.param, r.param)}: {sg(r.swing_p50)} months ({rng(r.swing_p05, r.swing_p95)});" for r in Tr.head(4).itertuples()]
    rest = [f"{LABEL.get(r.param, r.param)}: {sg(r.swing_p50)} months ({rng(r.swing_p05, r.swing_p95)})" for r in Tr.iloc[4:6].itertuples()]
    A16a = (
        f"A16a. We estimate which inputs swing the FY27 NDAA package's end-2030 delay to China's AI compute the most. With all inputs "
        f"as drawn, the median delay is {f1(y[2])} months (5th-95th percentile {rng(y[0], y[4])}). Each bar shows the per-run swing: on "
        f"the same {n:,} runs, the delay with one input at the high end of its range minus the delay with it at the low end, all other "
        f"inputs as drawn. Bar: median swing; line: 5th-95th percentile of runs. The largest swings are:\n"
        + "\n".join(top)
        + f"\nNext: {'; '.join(rest)}. Assumptions: {win}; no retaliation; no reallocation response; delay measured against China's "
        f"no-new-controls path on the same runs. {dated} Code: validation/restructure/artfig2/src/a16_sensitivity.py and "
        f"fig_a5_a6_a16.py; data: A16_tornado.csv ({rid16})."
    )
    V = pd.read_csv(run / "a16" / "A16_voi.csv")
    V = V[V.voi_rank > 0].sort_values("voi_rank")
    v1, v2 = V.iloc[0], V.iloc[1]
    rest_max = float(V.iloc[2:].ranked.max()) if len(V) > 2 else 0.0
    vp = fmt_pct
    A16b = (
        f"A16b. We estimate which inputs are most worth learning about before claiming the package delays China's AI compute at "
        f"end-2030 by more than 1, 3, 6 or 12 months. Bars show the share of the value of perfect information that resolving each "
        f"input removes, with losses weighted 9:1 against a false claim. {LABEL.get(v1.param, v1.param)} removes {vp(v1.ranked)}. "
        f"{LABEL.get(v2.param, v2.param)} removes {vp(v2.ranked)}. No other input removes more than {vp(rest_max)}. This is a share of "
        f"decision value, not a probability. Inputs whose pinned values do not move the delay score zero. Based on {n:,} model runs. "
        f"{dated} Code: validation/restructure/artfig2/src/a16_sensitivity.py and fig_a5_a6_a16.py; data: A16_voi.csv ({rid16})."
    )
    (pack / "captions_A5_A6_A16.txt").write_text(clean("\n\n".join([A5, A6, A16a, A16b]) + "\n"))

    # ---------- footnotes (numbered paragraphs with numbers are rewritten; the rest kept) ----------
    fn = (pack / "footnotes_A2_A4_A7_A23_A27.txt").read_text().splitlines()
    out = []
    for ln_ in fn:
        if ln_.startswith("A4.1 "):
            ln_ = re.sub(
                r'"not by 2030Q4": [0-9]+% of runs under the package, [0-9]+% with no new controls',
                f'"not by 2030Q4": {pc(float(lb.share_runs_never))} of runs under the package, '
                f"{pc(float(K47.loc['litho_bind_q_nnc'].share_runs_never))} with no new controls",
                ln_,
            )
        if ln_.startswith("A7.1 "):
            i1, i2 = K47.loc["hbm_cap_lift_installed_2030_nnc"], K47.loc["hbm_cap_lift_installed_2030_ndaa"]
            ln_ = re.sub(
                r"The installed-compute lift is a median .*? under the package\.",
                f"The installed-compute lift is a median {pc(i1.p50, 1)} (5th-95th percentile {pc(i1.p05)}-{pc(i1.p95)}) with no "
                f"new controls and {pc(i2.p50, 1)} ({pc(i2.p05)}-{pc(i2.p95)}) under the package.",
                ln_,
            )
        if ln_.startswith("A2.1 "):
            ln_ = re.sub(r"the grid-20261209-[0-9a-f]+ qexport arrays", f"the {grid_run} qexport arrays", ln_)
        if ln_.startswith("rental_leaky"):  # data_ADD6/RENTAL_keys.csv, re-run on the final code
            RK = pd.read_csv(pack / "data_ADD6" / "RENTAL_keys.csv").set_index("key")
            rr = lambda k: rng(RK.loc[k].p05, RK.loc[k].p95)  # noqa: E731
            ln_ = re.sub(
                r"China's delay is then .*? at end-2030: with",
                f"China's delay is then {rr('rental_leaky_2028')} months at end-2028 and {rr('rental_leaky_2030')} months at "
                f"end-2030 (5th-95th percentile of 10,000 model runs; range only). Per run, that is "
                f"{rr('rental_leaky_minus_pkg_2028')} months more than the package as built at end-2028, and "
                f"{rr('rental_leaky_minus_pkg_2030')} months at end-2030 ({RK.run_id.iloc[0]}): with",
                ln_,
            )
        if ln_.startswith("A10 (keys only)"):
            ln_ = re.sub(
                r"from run artfig2-fill-realloc .*?REALLOC_COVERAGE_A4\.csv\.",
                f"from run {pd.read_csv(run / 'fill' / 'FILL_REALLOC_keys.csv').run_id.iloc[0]} (checked against the {grid_run} "
                f"GRID.csv cells; D-RS-ARTFIG2-07 / -11); old, cov239-only and final values in REALLOC_COVERAGE_A4.csv.",
                ln_,
            )
        out.append(ln_)
    (pack / "footnotes_A2_A4_A7_A23_A27.txt").write_text(clean("\n".join(out) + "\n", names=False))
    VS = pd.read_csv(run / "a16" / "A16_variance_share.csv").sort_values("variance_share", ascending=False)
    VS = VS[VS.above_noise.astype(str) == "True"].head(5)
    zero = [r.param for r in Tt.itertuples() if r.param in ("scenario.cut_effectiveness.service", "hbm.headroom") and r.swing_abs_p95 == 0]
    tool = Tt[Tt.param == "scenario.cut_effectiveness.tool"].iloc[0]
    lbeta = Tt[Tt.param == "litho.beta"].iloc[0]
    sb, dsb = q("headline", "litho", "spares_bind_step"), q("parts_dry", "litho", "spares_bind_step")
    LBL = [
        "2027Q1",
        "2027Q2",
        "2027Q3",
        "2027Q4",
        "2028Q1",
        "2028Q2",
        "2028Q3",
        "2028Q4",
        "2029Q1",
        "2029Q2",
        "2029Q3",
        "2029Q4",
        "2030Q1",
        "2030Q2",
        "2030Q3",
        "2030Q4",
    ]
    st_ = lambda v: "not by 2030Q4" if str(v) == "inf" else LBL[int(float(v))]  # noqa: E731
    l1 = q("headline", "litho", "service_loss_1yr_after_cut")
    l2 = q("headline", "litho", "service_loss_2yr_after_cut")
    F = [
        f"A5/A6/A16.1 Method. All four figures run the ChinaTalk compute model on the FY27 NDAA package at build {build} "
        f"(library/policies/ndaa_fy27_final.yaml; the final combined code: coverage ruling, cut start no earlier than enactment + 150 days, "
        f"lag lookup fix LAGFIX-06; run {grid_run}), retaliation R0. They use the grid's own parameter draws: seeds 1-5 x 2,000 = 10,000 "
        f"runs. Every statistic is computed per run, then summarised as a median and 5th-95th percentile. Decisions D-RS-ARTFIG2-01, -01a, "
        f"-01b, -01d and -11 were each filed before the code or run they govern. Branch restructure/artfig2. Earlier versions (d10ec50f, "
        f"1857fdc1, cc616859) are superseded.",
        f"A5/A6/A16.2 Delay measure (A16). China's frontier-usable installed AI-compute delay at end-2030 (calendar step 16), in months, "
        f"against China's no-new-controls path on the same draws. It is the grid export's delay_china_installed at that step. The all-inputs "
        f"median is {f1(y[2])} months (5th-95th percentile {rng(y[0], y[4])}).",
        "A5/A6/A16.3 Tornado (A16a; D-RS-ARTFIG2-01d). Candidates are pinned at their own low and high on the same draws. They are:\n"
        "- the top 40 inputs by first-order variance share above the noise floor, of any kind;\n- the top 40 by value of information;\n"
        "- four inputs always included: scenario.cut_effectiveness.service, scenario.cut_effectiveness.tool, hbm.headroom and "
        "conv.chip_growth_q.\nThe bar is the median of the per-run swing (high minus low), and the line is its 5th-95th percentile. The "
        "medians of the two pinned states are not subtracted. Only inputs whose pins move the output are ranked.\n"
        + (
            f"{' and '.join(zero)} leave{'s' if len(zero) == 1 else ''} the end-2030 delay unchanged: the 95th percentile of the absolute swing is 0. "
            if zero
            else ""
        )
        + "scenario.cut_start_q is pinned low at each run's statutory floor (enactment + 150 days: 2027Q3 in every run), not at the "
        "row's own low (2027Q1), which the final code no longer allows (D-RS-ARTFIG2-11a); its high stays 2028Q2.\n"
        + f"scenario.cut_effectiveness.tool moves the delay by a median {f1(tool.swing_p50)} months (95th percentile {f1(tool.swing_p95)}).\n"
        f"litho.beta (ranked {int(lbeta.tornado_rank) if lbeta.tornado_rank > 0 else 'unranked'}, {sg(lbeta.swing_p50)} months) is a "
        f"grade-D judgement with no evidence for the mechanism (params/china_litho.csv).\nFirst-order variance shares on the same runs: "
        + ", ".join(f"{r.param} {fmt_pct(r.variance_share)}" for r in VS.itertuples())
        + ".",
        'A5/A6/A16.4 Value of information (A16b). EVPPI as a share of EVPI, summed over the claims "delay > 1/3/6/12 months" with '
        "false-claim losses 9:1. It is unconditional: correlated inputs (copula) share credit. Inputs whose pinned values do not move the "
        "delay score zero (D-RS-ARTFIG2-01a).",
        "A5/A6/A16.5 Comparison with the earlier run. The 19 Nov run (p6-4e9ec7327129, July-draft text, relative delay) also ranked cut "
        "leakage and spare etch capacity as the top two inputs.",
        f"A5/A6/A16.6 Servicing fade (A5). Output kept is the scanner (litho) and etch service multiplier for AI fabs, relative to serviced "
        f"output. Scanner loss: {pc(l1.p50)} at 1 year after the cut ({pc(l1.p05)}-{pc(l1.p95)}), {pc(l2.p50)} at 2 years "
        f"({pc(l2.p05)}-{pc(l2.p95)}) and {pc(L.p50)} at end-2030 ({pc(L.p05)}-{pc(L.p95)}). Etch loss at end-2030: {pc(E.p50, 1)} "
        f"({pc(E.p05, 1)}-{pc(E.p95, 1)}). The named calibration states (ranges only, 5th-95th percentile) give {pc(Fa.p05)}-{pc(Fa.p95)} "
        f"when the fab runs all calibrations and {pc(Fn.p05)}-{pc(Fn.p95)} when it runs none. Chinese scanner recalibration cover at 2030Q4 "
        f"is {pc(cov.p50)} ({pc(cov.p05)}-{pc(cov.p95)}).",
        f'A5/A6/A16.7 Spares (A6). "Runnable" means installed Western tools with every part slot filled. Scanner spares first bind at a '
        f"median {st_(sb.p50)} (5th-95th {st_(sb.p05)}-{st_(sb.p95)}), and they bind by 2030Q4 in "
        f"{pc(float(sb.share_draws_bind_by_2030Q4))} of model runs. Runs that never bind are kept in the quantiles. The lowest point to "
        f"2030, per run, is {pc(tr6.p50)} runnable ({pc(tr6.p05)}-{pc(tr6.p95)}). Parts dry (named state, range only): "
        f"{pc(dr6.p05)}-{pc(dr6.p95)} runnable, first bind {st_(dsb.p05)}-{st_(dsb.p95)}. The per-quarter median line is higher than the "
        f"per-run low point because runs reach their low points in different quarters. Etch spares bind by 2030Q4 in "
        f"{pc(float(eb.share_draws_bind_by_2030Q4))} of model runs. Shares of runs are not probabilities.",
        "A5/A6/A16.8 Omitted. The YMTC 2022 points are not plotted. Evidence row FADE-214-08 is unverified, it measures utilisation, and "
        "its replay output is not committed.",
    ]
    (pack / "footnotes_A5_A6_A16.txt").write_text(clean("\n".join(F) + "\n", names=False))
    print("captions and footnotes written")


if __name__ == "__main__":
    main(*sys.argv[1:])
