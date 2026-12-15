"""FILL_A2 rows for the FIGS-G keys: writes FILL_A2_figs.csv to the article pack and data/. Values from release 2249cd91 /
integration 65052c38 tables and the grid-20261209-cc616859 export (see each source cell)."""

import csv

from pipeline.paths import comms_dir

O = str(comms_dir() / "to_main/article_pack_2026-12-09/FILL_A2_figs.csv")
X = "~/match_data/qexport/grid-20261209-cc616859"
R = [
    (
        "n_judgement_rows",
        "1,228",
        "parameter rows",
        "exact count",
        "evidence/tables/parameter_grades.csv (context main, method = judgement) joined to the 1,697 rows of grid/build.py setup() (the canonical table); release 2249cd91 = integration 65052c38. Over all 7,484 graded main rows it is 2,732 (derivations.csv: 2,736). The old 995 matches neither",
        "filled",
    ),
    (
        "n_params_retal",
        "5,644",
        "parameters",
        "exact count",
        "params_retal/retal_cost.csv through pipeline.retal.params.headline_table (5,666 rows less 22 SENSITIVITY ONLY), the table draws/index.py draws for the dollar step; 1,987 of them ranged (low < high); release 2249cd91",
        "filled",
    ),
    (
        "remote_reach_total",
        "26-91% (assumed)",
        "share of China's rented compute",
        "input range",
        "nonfab.rented.reach.NDAA10321e 0.262 | 0.595 | 0.91 (params_resp/ndaa10321.csv; = 0.1 + 0.9 x the 19 Nov IFR's nonfab.rented.rule_reach 0.18 | 0.55 | 0.9, core.tied_rows); library/policies/remote_ndaa10321e.yaml; integration 65052c38",
        "filled",
    ),
    (
        "csa_reach_pkg",
        "0-50% (central 25%)",
        "share of smuggled chips stopped",
        "input range",
        "nonfab.smuggled.reach.ndaa_fy27_pkg 0 | 0.25 | 0.5 (CSA + Sec. 10322(a), D-RS-FIX237-05); library/policies/ndaa_fy27_final.yaml; integration 65052c38",
        "filled",
    ),
    (
        "ai_fab_share",
        "33% (18-53%)",
        "share of China's logic fleet",
        "input range",
        "fleet.logic.ai_fab_share 0.18 | 0.33 | 0.53 (params/china_fleet.csv); etch/deposition row fleet.etch.ai_fab_share 0.12 | 0.30 | 0.43; integration 65052c38",
        "filled",
    ),
    (
        "ai_use_share",
        "10% (5-33%)",
        "share of AI-relevant fabs' capacity, 2027Q1",
        "input range",
        "fleet.logic.ai_use_share 0.05 | 0.10 | 0.33 (params/china_fleet.csv), growing at fleet.logic.ai_use_growth_q 0 | 0.04 | 0.10 per quarter; integration 65052c38",
        "filled",
    ),
    (
        "n_test_functions",
        "2,270",
        "test functions",
        "exact count",
        "'def test_' functions under tests/ at integration 65052c38 (a17_methods.py rule; 2,269 at cc616859); pytest --collect-only collects 3,734 items (parametrized)",
        "filled",
    ),
    (
        "suite_result",
        "3,144 passed / 0 failed / 610 skipped / 6 xfailed",
        "tests",
        "exact count",
        "full suite on integration 65052c38 (lead's run, 09:04; not re-run here); release clone 2,619 passed + the REL-02 fix. Note: 3,144+610+6 = 3,760 vs 3,734 collected now (26 apart)",
        "filled",
    ),
    (
        "h200_uplift_2027",
        "27% (14-55%)",
        "share of China's end-2026 frontier-usable compute",
        "median+5-95",
        f"0.6M H100e (600,000 H200 x 1.0 H100e per H200: same FP8 dense rate as H100, the H200-equivalent basis of nonfab.licensed.cap / evidence Q6-2-039) / (china_installed_total_baseline - china_installed_rented_abroad_baseline)[:,0] (end-2026, 2.21M H100e, 1.10-4.32), per run, 10,000 runs, {X} baseline; on total incl. rented abroad 18% (10-34%)",
        "filled",
    ),
    (
        "overwatch_cap_headroom",
        "59.5M H100e/yr (35.5-98.2M); cap binds in 0% of runs",
        "H100e/yr",
        "median+5-95",
        f"per run, 2027-2030 mean of 0.5 x us_added_q_shocked (annual) - china_added_q_licensed_shocked (annual), {X}/ndaa_fy27_final+retal_tc, 10,000 runs; licensed 0.085M/yr (0.011-0.18) vs cap 59.6M/yr (35.5-98.3); max licensed/cap 0.25% (0.04-1.5%); no run-year binds (also 0% under no new controls). China only: Macau not a separate series; cap read as 50% of annual US additions",
        "filled",
    ),
    (
        "hbm_logic_growth_ratio",
        "",
        "",
        "",
        "domestic HBM and logic capacity series are not in either export (grid-20261209-cc616859{,-all}: 72 arrays, no hbm/logic/fleet capacity); needs an export run (route to ARTFIG2)",
        "cannot_exist: series not exported; needs a run",
    ),
    (
        "cts_hbmlimited_2030",
        "",
        "",
        "",
        "CTS publishes its HBM-limited case only as end-2030 medians (Table G6, evidence CONVOUT-CTS-HBM-004-c1: 44x / 11x / 9.0x no new controls); no interval exists to derive a range from",
        "cannot_exist: CTS gives medians only for the HBM-limited case",
    ),
]
with open(O, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["key", "value_text", "unit", "stat", "source", "status"])
    w.writerows(R)
print(len(R))
import shutil

shutil.copy(O, __import__("pathlib").Path(__file__).resolve().parents[1] / "data/FILL_A2_figs.csv")
