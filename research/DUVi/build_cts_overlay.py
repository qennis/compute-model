"""Builds research/DUVi/cts_assumptions.yaml: the config overlay "cts_assumptions" (DUVi step 3).

Run from the repository root:  PYTHONPATH=. python research/DUVi/build_cts_overlay.py

The overlay says, for each of eight blocks, what the CTS report assumes (the "theirs" setting) as (a) values for the parameters we
share, written as [low, central, high] (their P10 / P50 / P90 where they give three, drawn by our sampler in place of our range), and
(b) model switches where their structure differs from ours. A block "at ours" is the model as it stands (params/ and configs/toy.yaml
untouched). Nothing here edits params/: the overlay is applied in memory by research/DUVi/decomp.py (apply_overrides, the same call
the config's own `overrides` block uses).

Where a number of ours has to be derived from several of theirs (the starting output in M H100e a quarter, the growth of output per
fleet tool, the domestic scanners' count) the derivation is the Monte Carlo below, on their stated P10/P50/P90 (two-piece normal in log
space, as R1's cts_reimpl.py reads them), and its own P10/P50/P90 become the range. Every input number carries the row of
assumptions.csv it comes from (column ids).
"""
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/DUVi/cts_assumptions.yaml"
N = 200_000
Z90 = norm.ppf(0.9)
rng = np.random.default_rng(20261022)


def two_piece(q, u):
    """Value at quantile u of a two-piece normal in log space through (P10, P50, P90) = q."""
    lo, mid, hi = (np.log(x) for x in q)
    z = norm.ppf(u)
    return np.exp(mid + np.where(z < 0, z * (mid - lo) / Z90, z * (hi - mid) / Z90))


def draws(q):
    return two_piece(q, rng.uniform(1e-6, 1 - 1e-6, N))


def p3(x):
    """[P10, P50, P90] as plain floats, rounded to 4 significant figures."""
    return [float(f"{np.percentile(x, p):.4g}") for p in (10, 50, 90)]


# ---- their inputs (assumptions.csv ids in the comments) -------------------------------------------------------------
stock_1980 = (249, 270, 294)                  # E01: NXT:1980i imported by Chinese-owned fabs to 2026Q1
stock_other = 22 + 6                          # E02, E03: NXT:2050i and NXT:2100i
imports_after_q1 = (56, 58, 60)               # F08: 2026 imports after the end-of-Q1 measurement
adv_share = (0.27, 0.38, 0.53)                # E17: share of the NXT:1980i fleet at advanced logic or DRAM fabs
use_2026 = (0.05, 0.10, 0.20)                 # E18, F19: share of advanced-fab capacity on AI chips, 2026
use_2030 = (0.45, 0.52, 0.57)                 # F20: outside-China allocation in 2030 (the Baseline converges to it)
use_2035 = (0.53, 0.72, 0.89)                 # F20: and in 2035
perf_yr = (0.01, 0.03, 0.08)                  # F04: H100-eq per chip, annual growth
import_pace_yr = 90                           # F09, F14: the 2024-2025 pace, systems a year
commercial_year = (2030, 2033, 2036)          # F16: first year of a commercially viable domestic scanner
ramp_growth = (0.30, 0.50, 1.00)              # F17: yearly growth after 5, 10, 20 systems
# Appendix D, tables 19 and 23 (910C-equivalents a month per NXT:1980i): leading fab vs SMIC (logic) and CXMT (memory), then CoWoS yield
logic_lead, logic_cn = (80e3, 106e3, 140e3), (27e3, 49e3, 76e3)        # D06 via Table 23
mem_lead, mem_cn = (47e3, 61e3, 81e3), (11e3, 20e3, 32e3)              # D09 via Table 23
pack_lead, pack_cn = (0.97, 0.98, 0.99), (0.65, 0.75, 0.85)            # D11
h100e_per_910c = 800.0 / 989.0                # p.306 footnote 9 (989 TFLOP/s) and p.2xx (910C 800 TFLOPS at FP16)
# Table 45, existing stockpile at the Physical ceiling, P50 (all of the stockpile's tools on AI chips): per-tool output in 2027
stock_ceiling_2027 = 28.0                     # M H100e a year, 2027 (H-table 45, p.114)

# ---- fleet at the start of 2027 (TOOLS) ------------------------------------------------------------------------------
fleet = (np.array(stock_1980) + stock_other + np.array(imports_after_q1)).tolist()      # 333 / 356 / 382

# ---- domestic (indigenous) scanners: cumulative count by the end of 2035, as a flat rate a quarter ----------------------
year = two_piece(commercial_year, rng.uniform(1e-6, 1 - 1e-6, N))
growth = two_piece(ramp_growth, rng.uniform(1e-6, 1 - 1e-6, N))
cum = np.zeros(N)
for y in range(2026, 2036):
    k = y - np.round(year)                                    # years since the commercial-equivalence year
    out = np.where(k < 0, 0.0, np.where(k == 0, 5.0, np.where(k == 1, 10.0, np.where(k == 2, 20.0, 20.0 * (1 + growth) ** np.maximum(k - 2, 0)))))
    cum += out
A_rate = cum / 36.0                                           # tools a quarter over 2027Q1 to 2035Q4 (36 quarters)

# ---- output per fleet tool: convergence to mature yields by 2031, then the performance factor ------------------------------
# Balanced logic/HBM split (p.86): a tool's blended output is the harmonic combination of its logic and memory throughputs, then the
# packaging yield. Ratio of mature (leading fab) to 2026 (SMIC / CXMT) levels:
u = rng.uniform(1e-6, 1 - 1e-6, (6, N))
L1, M1 = two_piece(logic_cn, u[0]), two_piece(mem_cn, u[1])
L2, M2 = two_piece(logic_lead, u[0]), two_piece(mem_lead, u[1])        # same quantile: one draw of "how good a fab is"
pk1, pk2 = two_piece(pack_cn, u[2]), two_piece(pack_lead, u[2])
conv_ratio = (1 / (1 / L2 + 1 / M2)) * pk2 / ((1 / (1 / L1 + 1 / M1)) * pk1)
# AI-use share of advanced capacity: 2026 value (E18) to the 2030 allocation (F20) by 2031, to the 2035 allocation by 2035
uq = rng.uniform(1e-6, 1 - 1e-6, (4, N))
use26, use30, use35 = (two_piece(x, uq[i]) for i, x in enumerate((use_2026, use_2030, use_2035)))
perf = two_piece(perf_yr, uq[3])
g1 = conv_ratio * use30 / use26                       # growth of AI output per fleet tool, 2027Q1 to 2031Q1 (16 quarters)
g2 = (use35 / use30) * (1 + perf) ** 4                # 2031Q1 to 2035Q1 (16 quarters)
r1 = g1 ** (1 / 16) - 1
r2 = g2 ** (1 / 16) - 1
late_share = r2 / r1

# ---- starting output of the AI subfleet, M H100e a quarter at 2027Q1 --------------------------------------------------------
# AI-allocated tools x per-tool output in 2027. Per-tool output: the ceiling's 28 M H100e a year over the stockpile's tools
# (270 + 28) at P50, and R1's implied AI share at the Baseline (0.036 of the ceiling in 2027 = 0.38 x 0.10 within rounding).
per_tool_yr = stock_ceiling_2027 / (270 + stock_other) * 1e6           # H100e a tool a year, 2027 (about 94,000)
fl = two_piece(fleet, rng.uniform(1e-6, 1 - 1e-6, N))
ad = two_piece(adv_share, rng.uniform(1e-6, 1 - 1e-6, N))
us = two_piece(use_2026, rng.uniform(1e-6, 1 - 1e-6, N))
# the per-tool output at P10/P90 is wide (16 / 28 / 47 M at the ceiling): draw it as its own factor
pt = two_piece((16 / 298 * 1e6, per_tool_yr, 47 / 298 * 1e6), rng.uniform(1e-6, 1 - 1e-6, N))
# their per-tool output is the 2027 average over the year (Table 45 is annual), ours starts at 2027Q1 and grows within the year at the
# first-phase rate, so the quarterly start is the year's output over the sum of the four quarters' growth factors
r1_for_start = r1[rng.permutation(N)]
within = sum((1 + r1_for_start) ** k for k in range(4))
out0 = fl * ad * us * pt / 1e6 / within                                # M H100e a quarter at 2027Q1

R = lambda x, n=4: [float(f"{v:.{n}g}") for v in x]

overlay = {
    "name": "cts_assumptions",
    "source": "Brown and Khan (2026), research/DUVi/assumptions.csv (R1); built by research/DUVi/build_cts_overlay.py",
    "how_applied": ("model.core.apply_overrides on the parameter table (a list is [low, central, high]: their P10/P50/P90, drawn by our "
                    "sampler in place of our range; a number fixes the row), model flags merged into configs/toy.yaml's model block, "
                    "and the scenario keys in `policy` and in the SERVICE and REALLOC blocks' policy_theirs / policy_ours. Blocks not at theirs stay at the model as it is."),
    "common": {
        "lead_slice": {"setup_p": "central", "smic_op": "defect"},
        "overrides": {"scenario.cut_start_q": 0.0},
        "note_common": ("Every configuration of the decomposition cuts at 2027Q1 (their ban starts in 2027) and measures from there, "
                        "so the timing of the cut is not a block."),
    },
    "policy": {
        "name": "cts_ban",
        "scenario": {"NL": 1, "sunset": False, "eff:NL": 1.0},
        "note": ("A China-wide ban on new DUVi exports: the Dutch lever (immersion scanners; litho.tool_lever) at 1, effective at once, no "
                 "leakage, no certification lag, no sunset. The same in every configuration. Servicing, spares and the reallocation response "
                 "are the blocks SERVICE and REALLOC."),
    },
    "blocks": {
        "TOOLS": {
            "what": ("The tool-count inputs: installed base, domestic scanners, import pace, allocation to advanced fabs and to AI, and "
                     "no response of domestic output to the ban (their indigenous path does not depend on imports)."),
            "ids": ["E01", "E02", "E03", "E04", "E17", "E18", "F08", "F09", "F14", "F16", "F17", "F18", "F19", "F20", "F23"],
            "model": {},
            "overrides": {
                "litho.N_W0": R(fleet),
                "litho.M0": import_pace_yr / 4.0,
                "litho.A_start": 1.0,
                "litho.A_end": 1.0,
                "litho.A_scale": R(p3(A_rate)),
                "litho.tau_D_rel": 1.0,
                "litho.qual_lag_q": 0.0,
                "litho.alpha_tool": 0.0,
                "fleet.logic.ai_fab_share": list(adv_share),
                "fleet.logic.ai_inflow_share": adv_share[1],
                "fleet.logic.ai_divert_q": 0.0,
                "fleet.logic.ai_use_share": list(use_2026),
                "fleet.logic.ai_use_growth_q": R(sorted((u30 / u26) ** (1 / 16) - 1 for u26, u30 in zip(use_2026, use_2030))),
            },
            "notes": [
                "litho.N_W0: 1980i + 2050i + 2100i at 2026Q1 (E01-E03) plus the 2026 imports after the end-of-Q1 measurement (F08); "
                "their 1970i and older (E04) are outside the model of AI chips and so outside this count.",
                "litho.M0: the 2024-2025 pace, 90 systems a year (F09, F14): the no-ban path, flat; their Robust and Acceleration paths are other scenarios.",
                "litho.A_start = litho.A_end = 1 and litho.A_scale = the count's rate: their indigenous path (none before the commercial-equivalence year, then 5, 10, 20 systems "
                "and +30/50/100% a year, F16, F17) cannot be written as our start-and-ramp, so it enters as the flat rate that gives "
                "the same count of scanners by the end of 2035 (P10/P50/P90 of the Monte Carlo above, divided by 36 quarters). "
                "It puts them earlier than they arrive; the count in 2035 is theirs. tau_D_rel 1 and qual_lag_q 0: equivalent to "
                "an NXT:1980i and counted on delivery.",
                "litho.alpha_tool 0: no substitution of domestic scanners for lost imports (their indigenous production is independent of the ban).",
                "fleet.logic.*: allocation to advanced fabs (E17; new tools enter at the same share, its central, F18) and to AI (E18); AI-use growth to the 2030 allocation (F19, F20). In our "
                "model these shares set who bears a shortfall (they matter only with reallocation); the baseline's growth in AI output "
                "is in the block PERF.",
            ],
        },
        "CONV": {
            "what": ("The conversion of scanners to chips: wafer capacity, exposures, dies, yields, packaging (Appendix D). Our model "
                     "is normalised (conv.cap0, d, y_L, h, y_H = 1), so only the starting output in M H100e is a number."),
            "ids": ["D01", "D03", "D04", "D06", "D08", "D09", "D11", "D12", "E19"],
            "model": {},
            "overrides": {"conv.output_mh100e_q": R(p3(out0))},
            "notes": [
                "conv.output_mh100e_q = AI-allocated tools in 2027 (fleet x advanced share x AI-use share) x their per-tool output in 2027 "
                "(28 M H100e a year at the Physical ceiling over the 298-tool stockpile: Table 45, p.114), spread over the four quarters of 2027 "
                "at the first-phase growth of the block PERF (so that the fabs' 2027 total is theirs), P10/P50/P90 of the product. "
                "This scales the absolute outcomes in M H100e and cancels from every ratio and every delay: no throughput, yield, "
                "dies-per-wafer or exposure input of Appendix D has a counterpart that moves a relative outcome in our model.",
            ],
        },
        "COMPL": {
            "what": ("Complementary bottlenecks: they assume etch, deposition, metrology, HBM stacking, packaging and power never bind "
                     "(lithography is the only constraint, p.108); ours has etch, track, five HBM groups and a power margin."),
            "ids": ["F01", "D13"],
            "model": {},
            "overrides": {"etch.headroom": 50.0, "track.headroom": 50.0, "hbm.headroom": 50.0, "conv.P_Z_margin": 100.0},
            "notes": ["Headrooms of 50 times the litho capacity make lithography the only binding group in every draw."],
        },
        "PERF": {
            "what": ("Output per fleet tool over time. Theirs: one chip (Ascend 910C) whose throughput converges from SMIC and CXMT "
                     "levels to mature levels by 2031, one performance factor of 1/3/8% a year, and the Baseline's rising AI share of "
                     "advanced capacity. Ours: compute per chip made grows by conv.chip_growth_q a quarter (two phases), chips keep the "
                     "efficiency of their quarter of making (eta_mode cohort), and HBM capacity per tool grows by hbm.growth_q."),
            "ids": ["F03", "F04", "F05", "F19", "F20", "D06", "D09", "D11"],
            "model": {},
            "overrides": {
                "conv.chip_growth_q": R(sorted(p3(r1))),
                "conv.growth_break_yr": 2031.0,
                "conv.growth_late_share": R(sorted(p3(late_share))),
                "hbm.growth_q": R([np.percentile(r1, 50)])[0],
            },
            "notes": [
                "Their output per fleet tool rises by (mature / 2026 throughput) x (AI-use share in 2030 / in 2026) to 2031 and by (AI-use "
                "share 2035 / 2030) x (1 + performance factor)^4 after (Monte Carlo above, on D06, D09, D11, E18, F04, F19, F20). It is written "
                "as our two-phase per-quarter growth, break in 2031. Our model puts yield learning, node, design and the AI share of the fleet "
                "into the one row conv.chip_growth_q, so convergence, the performance factor and the allocation path cannot be swapped "
                "separately: this block is all three.",
                "hbm.growth_q is set to the same growth at its central: their HBM throughput converges with their logic throughput (Table 23).",
            ],
        },
        "SERVICE": {
            "what": ("Servicing and spares: they model no scanner failures, retirements or servicing losses (p.121); a servicing ban is "
                     "outside the model. Ours withdraws OEM service and repair of the Dutch-vendor scanners and their spares (the fade "
                     "of the scanner subsystems), on top of the servicing the Dutch licence and US rules already withdraw."),
            "ids": ["F06", "H06"],
            "model": {"china_pre_cut": "none"},
            "overrides": {},
            "policy_theirs": {"service:NL": 0.0, "off:part:stage_optics": True, "off:part:gen_spares": True},
            "policy_ours": {"service:NL": 1.0},
            "notes": ["At theirs: the ban cuts new scanners only: no service denial, no cut of the Dutch-vendor spares, and no share of the "
                      "fleet already without service in the baseline."],
        },
        "REALLOC": {
            "what": ("Reallocation: in their model the split of tools between AI and other products is a scenario input, not a "
                     "response to the ban. Ours lets China move tools, parts, servicers and product mix to the AI subfleet after a cut."),
            "ids": ["F10", "F20", "F21"],
            "model": {},
            "overrides": {},
            "policy_theirs": {"realloc": "none"},
            "policy_ours": {"realloc": "full"},
            "notes": ["Ours is the full-priority reading (the model reports no reallocation and full priority side by side, never "
                      "averaged); the 128 configurations with REALLOC at theirs are the decomposition at our no-reallocation headline."],
        },
        "NONFAB": {
            "what": ("The non-fab streams of compute: licensed imports, smuggled chips, the stockpile of foreign-made dies, rented "
                     "compute abroad. They count production in China's fabs only."),
            "ids": ["F01"],
            "model": {"chip_imports": False},
            "overrides": {},
            "notes": ["chip_imports false: no compute from outside China's fabs is added to the stock."],
        },
        "STOCK": {
            "what": ("What the stock counts: they have no stock (annual production); ours counts the frontier-usable stock "
                     "(clusters of 2,000 or more cards at organisations that train or serve frontier models), not every chip."),
            "ids": ["F03"],
            "model": {"stock_def": "all"},
            "overrides": {},
            "notes": ["stock_def all: every chip counts, as in production totals. Acts on the stock and the delay, not on the flow of "
                      "chips from the fabs."],
        },
    },
}


if __name__ == "__main__":
    a = p3(A_rate)
    OUT.write_text(yaml.safe_dump(overlay, sort_keys=False, width=140))
    print("wrote", OUT)
    print("fleet", fleet, "A rate", a, "r1", p3(r1), "late share", p3(late_share), "out0", p3(out0), "conv ratio", p3(conv_ratio))
