"""FILL_A2.csv, FILL_A2_runs.csv, FILL_A2_runs2.csv on the final code 57576bbe / grid-20261209-bb59b233.
Same rows and definitions as the _pre_a5 files; values from: fill_a2_static.py (counts, h200, overwatch), fill_a2.py --part rental,
fill_a2.py --part realloc (run with the artfig2 figure scripts), fill_a2b.py exports / hbm.
Usage: python build_fill_a2.py OLD_DIR RG_DIR REALLOC_DIR OUT_DIR [SUITE_TEXT]
Run ids / commits / export path in the text from artfig/src/packenv.py via rgids.py (MATCH_BUILD, MATCH_GRID_RUN, MATCH_GRID_COMMIT,
MATCH_QEXPORT, MATCH_GRID_NOTE); the per-lane paths printed are RG_DIR / REALLOC_DIR as given; MATCH_SUITE_LOG names the suite log.
Defaults = the 9 Dec pack's text."""

import json
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rgids import AT, GRID_NOTE, GRID_RUN, OLD, QX, model_checkout, tilde  # noqa: E402
import os  # noqa: E402

old, rg, rl, out = (Path(x) for x in sys.argv[1:5])
suite = sys.argv[5] if len(sys.argv) > 5 else ""
O = pd.read_csv(old / "FILL_A2.csv").set_index("key")
S = json.loads((rg / "fill/FILL_A2_static.json").read_text())
RN = pd.read_csv(rg / "fill/FILL_RENTAL_keys.csv").set_index("key")
RL = pd.read_csv(rl / "FILL_REALLOC_keys.csv").set_index("key")
RLM = json.loads((rl / "FILL_REALLOC_meta.json").read_text())
EX = pd.read_csv(rg / "fill2/EXPORT_KEYS.csv").set_index("key")
H = pd.read_csv(rg / "fill2/HBM_LOGIC.csv").set_index(["state", "quantity"])
MC = model_checkout()  # 'model code bb59b233 (checkout 57576bbe)'
SUITE_LOG = os.environ.get("MATCH_SUITE_LOG") or "~/match_data/scratch_gate/suite_combo_a5b.log"
FIN = f"filled; final grid ({GRID_NOTE})"
R = {}
R["n_judgement_rows"] = (
    f"{S['n_judgement_rows']:,}",
    f"evidence/tables/parameter_grades.csv (context main, method = judgement) joined to the {S['setup_rows']:,} rows of "
    f"grid/build.py setup() (the canonical table) at {AT}"
    + (" (+1 since 65052c38: h200.hk_stock_m, grade D, D-RS-FILL237-01c)" if OLD else "")  # the 9 Dec build's note
    + ". Over all "
    f"{S['n_graded_main']:,} graded main rows it is {S['n_judgement_all_main']:,}. Script validation/restructure/rgnum/src/fill_a2_static.py",
    FIN,
)
R["n_params_retal"] = (
    f"{S['n_params_retal']:,}",
    f"params_retal/retal_cost.csv through pipeline.retal.params.headline_table, at {AT}; {S['n_params_retal_ranged']:,} of them "
    "ranged (low < high); unchanged since 2249cd91 (params_retal/ untouched). Script fill_a2_static.py",
    "filled; unchanged",
)
R["n_test_functions"] = (
    f"{S['n_test_functions']:,}",
    f"'def test_' functions under tests/ at {AT} (a17_methods.py rule; 2,270 at 65052c38). Script fill_a2_static.py",
    FIN,
)
if suite:
    R["suite_result"] = (suite, f"confirmation full suite on {AT} (lead's run, {SUITE_LOG}; not re-run here)", FIN)
else:
    R["suite_result"] = (
        "not final",
        f"confirmation full suite on {AT} still running when this file was written ({SUITE_LOG})"
        + ("; the earlier combo-a5 run gave 3,205 passed / 19 failed, all 19 fixed in bb59b233 (D-RS-A5COMBO-01a)" if OLD else ""),
        "cannot_fill_yet: the suite on the final code had not finished; quote the lead's 191-reply result",
    )
HU = json.loads((rg / "fill/H200_UPLIFT.json").read_text())
n_, nt_, no_, md_, lsd = HU["net_add_share_total"], HU["nominal_ratio_total"], HU["net_add_share"], HU["net_add_mh100e"], HU["licensed_stock_diff"]
R["h200_uplift_2027"] = (
    f"{100 * n_[1]:.0f}% ({100 * n_[0]:.0f}-{100 * n_[2]:.0f}%)",
    f"what the H200 release adds by end-2027 in the model, over China's end-2026 installed compute (baseline, total incl. rented abroad): "
    f"(ndaa_fy27_final_h200+retal_tc - ndaa_fy27_final+retal_tc) china_installed_total_shocked[:,4] / china_installed_total_baseline[:,0], per run, "
    f"10,000 runs, {QX}; net add {md_[1]:.2f}M H100e ({md_[0]:.2f}-{md_[2]:.2f}), all of it licensed stock (diff {lsd[1]:.2f}M); nothing in "
    f"{100 * HU['share_zero']:.0f}% of runs (stock netted against the scheduled licensed flow and the 50% cap, library/policies/ndaa_fy27_final_h200.yaml). "
    f"On China's own base (excl. rented abroad) {100 * no_[1]:.0f}% ({100 * no_[0]:.0f}-{100 * no_[2]:.0f}%). Script validation/restructure/rgnum/src/h200_uplift.py; A5-ATK-07",
    FIN + "; redefined as the modelled net add (A5-ATK-07), was the static gross ratio",
)
R["h200_nominal_ratio_2027"] = (
    f"{100 * nt_[1]:.0f}% ({100 * nt_[0]:.0f}-{100 * nt_[2]:.0f}%) (nominal, not the modelled effect)",
    "nominal stock h200.hk_stock_m (drawn 0.4|0.5|0.7 M H200, x 1.0 H100e per H200) / china_installed_total_baseline[:,0] (end-2026), per run, "
    "before netting against the licensed flow and the cap; the modelled effect is h200_uplift_2027. Script h200_uplift.py",
    FIN + "; separately labelled static ratio (A5-ATK-07)",
)
w, lic, cap, mx = S["overwatch_headroom"], S["licensed_per_yr"], S["cap_per_yr"], S["max_lic_over_cap"]
R["overwatch_cap_headroom"] = (
    f"{w[1]:.1f}M H100e/yr ({w[0]:.1f}-{w[2]:.1f}M); cap binds in {100 * S['share_runs_bind']:.0f}% of runs",
    f"per run, 2027-2030 mean of 0.5 x us_added_q_shocked (annual) - china_added_q_licensed_shocked (annual), {QX}/ndaa_fy27_final+retal_tc, "
    f"10,000 runs; licensed {lic[1]:.3f}M/yr ({lic[0]:.3f}-{lic[2]:.2f}) vs cap {cap[1]:.1f}M/yr ({cap[0]:.1f}-{cap[2]:.1f}); max licensed/cap "
    f"{100 * mx[1]:.2f}% ({100 * mx[0]:.2f}-{100 * mx[2]:.1f}%); no run-year binds (also {100 * S['share_runs_bind_none']:.0f}% under no new controls). "
    "China only: Macau not a separate series; cap read as 50% of annual US additions. Script fill_a2_static.py",
    FIN,
)
r = RN.loc["rental_per_tenth_2028"]
R["rental_per_tenth_2028"] = (
    f"{r.p50:.1f} months per +0.1 of reach (5-95%: {r.p05:.1f}-{r.p95:.1f})",
    f"{tilde(rg / 'fill/FILL_RENTAL_keys.csv')} (pack copy data_FILL_A5/); run {str(r.run_id).replace(f'model {AT}', MC)}; "
    "validation/restructure/rgnum/src/fill_a2.py (branch restructure/combo-a5); D-RS-ARTFIG2-07",
    FIN,
)
src_rl = (
    f"{tilde(rl / 'FILL_REALLOC_keys.csv')} (pack copy data_FILL_A5/); run {RLM['run_id']}; check vs the final GRID.csv realloc cells "
    f"(max gap {max(RLM['checks'].values()):g}); lane artfig2, D-RS-ARTFIG2-11"
)
for s in ("floor", "mix", "full"):
    a = RL.loc[f"realloc_cost_pp_y2_{s}"]
    b = RL.loc[f"realloc_cost_usd_y2_{s}"]
    R[f"realloc_cost_pp_y2_{s}"] = (f"{a.p05:.1f}-{a.p95:.1f} percentage points", src_rl, FIN)
    R[f"realloc_cost_usd_y2_{s}"] = (f"${b.p05:.1f}-{b.p95:.1f}bn a year", src_rl, FIN)
c = RL.loc["cut_share_nonAI_y2"]
R["cut_share_nonAI_y2"] = (f"{100 * c.p50:.0f}% (5-95%: {100 * c.p05:.0f}-{100 * c.p95:.0f}%)", src_rl, FIN)
src_ex = (
    f"{QX} (D-RS-QX-01); run {GRID_RUN} seeds 1-5 n 10000, {MC}; {tilde(rg / 'fill2/EXPORT_KEYS.csv')} "
    "(pack copy data_FILL_A5/); validation/restructure/rgnum/src/fill_a2b.py; D-RS-ARTFIG2-08"
)
e, f = EX.loc["delay_fold_h200_2030"], EX.loc["delay_fold_2030"]
R["delay_fold_h200_2030"] = (
    f"{e.p05:.1f}-{e.p95:.1f} months (fold without the H200 release: {f.p05:.1f}-{f.p95:.1f})",
    src_ex,
    FIN + "; superseded in FILL_A3 by delay_pkg_h200_*",
)
t, tc = EX.loc["west_delay_targeted_2030"], EX.loc["west_delay_tc_2030"]
R["west_delay_targeted_2030"] = (
    f"{t.p05:.1f}-{t.p95:.1f} months; with the truce collapse instead {tc.p05:.1f}-{tc.p95:.1f}",
    src_ex,
    FIN + "; range only: named retaliation state (A5-ATK-08)",
)
pr, nr = H.loc[("package", "ratio")], H.loc[("none", "ratio")]
R["hbm_logic_growth_ratio"] = (
    f"package {pr['median']:.1f} (5-95%: {pr.p05:.1f}-{pr.p95:.1f}); no new controls {nr['median']:.1f} ({nr.p05:.1f}-{nr.p95:.1f})",
    f"bchina.simulate(full=True) on {GRID_RUN}'s draws (grid.build.batch_P seeds 1-5 n 2000 each = 10000), {MC}, China only; "
    f"{tilde(rg / 'fill2/HBM_LOGIC.csv')} (+ per-run _draws.csv; pack copy data_FILL_A5/); validation/restructure/rgnum/src/fill_a2b.py; "
    f"D-RS-ARTFIG2-08. Growth multiples: HBM {H.loc[('package', 'hbm_growth')]['median']:.1f}x package vs {H.loc[('none', 'hbm_growth')]['median']:.1f}x none; "
    f"logic {H.loc[('package', 'logic_growth')]['median']:.1f}x vs {H.loc[('none', 'logic_growth')]['median']:.1f}x",
    FIN,
)
F = O.copy()
for k in R:
    if k not in F.index:
        F.loc[k, "unit"] = "share of China's end-2026 installed compute (nominal)"
        F.loc[k, "stat"] = "median+5-95"
F.loc["h200_uplift_2027", "unit"] = "share of China's end-2026 installed compute (modelled net add by end-2027)"
F.loc["west_delay_targeted_2030", "stat"] = "5-95 range only"
for k, (v, s, st) in R.items():
    F.loc[k, ["value_text", "source", "status"]] = [v, s, st]
for k in F.index:
    if k not in R:
        F.loc[k, "status"] = (
            F.loc[k, "status"]
            if str(F.loc[k, "status"]).startswith("cannot_exist")
            else str(F.loc[k, "status"]).split(";")[0] + "; unchanged by the final code (input row / count, no model run)"
        )
# PILZ-MERGE packs3 (final check A14): with MATCH_A25_H200=settled the H200 release state is worded as the item-8 settlement does
# (validation/pilz/merge_h200/H200_RECON.csv): a what-if release of the stock REPORTED in Hong Kong, not a stock shown to be US-licensed.
_H200_OLD = "H200 stock approved / staged for China, 0.4-0.7M"
_H200_NEW = "a what-if release of the whole H200 stock reported in Hong Kong (CTS's reading), 0.4-0.7M"


def _h200_words(df):
    import os
    if os.environ.get("MATCH_A25_H200", "") != "settled":
        return df
    return df.apply(lambda c: c.str.replace(_H200_OLD, _H200_NEW, regex=False) if c.dtype == object else c)


F = _h200_words(F)
F.reset_index().to_csv(out / "FILL_A2.csv", index=False)
for name in ("FILL_A2_runs.csv", "FILL_A2_runs2.csv"):
    o = pd.read_csv(old / name)
    for i, rr in o.iterrows():
        if rr.key in R and not str(rr.status).startswith(("cannot_exist", "not run here")):
            o.loc[i, ["value_text", "source", "status"]] = list(R[rr.key])
            if "stat" in o.columns and rr.key in F.index:  # stat follows FILL_A2.csv, so the files cannot drift
                o.loc[i, "stat"] = F.loc[rr.key, "stat"]
        elif str(rr.status).startswith(("cannot_exist", "not run here")):
            o.loc[i, "status"] = "superseded: filled since in FILL_A2.csv (final values there); " + str(rr.status)
    _h200_words(o).to_csv(out / name, index=False)
print(F[["value_text", "status"]].to_string())
