"""Reconciliation with independent estimates: where the model overlaps CTS's installed base and its allocation to advanced fabs,
Epoch-based stock estimates and SemiAnalysis capacity figures, compute the comparison, record the difference and explain it.

Each row: the quantity, the independent estimate (value, range, evidence ids), the model's corresponding quantity as the ensemble
draws it (5/50/95%), the difference at the centre, whether the ranges overlap, and the explanation (how the model's number was
built, and why it differs). Model quantities come from the canonical ensemble's draws (configs/toy.yaml, seed 1), or from the
derived parameter values where a row is fixed.

Usage: python -m pipeline.validation.reconcile   (writes validation/results/reconciliation.csv)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"


def main() -> None:
    """Write validation/results/reconciliation.csv: the model against independent estimates."""
    from model.core import family, load_params, sample, sampling_args

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    st = cfg["stochastic"]
    names, X = sample(table, 1000, st["seed"], *sampling_args(cfg))
    D = pd.DataFrame(X, columns=names)
    fixed = lambda n: float(table.value_central[n])
    # a row's range and the family the ensemble draws it from (model.core.family), for the explanations below
    rng_ = lambda n: f"{table.value_low[n]} | {table.value_central[n]} | {table.value_high[n]}, drawn {family(table, cfg, n)}"
    med = lambda n: float(np.median(D[n]))
    vint = {y: fixed(f"litho_cn.vintage.{y}") for y in (2016, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026)}
    pp = pd.read_parquet(RESULTS / "prior_predictive_baseline.parquet") if (RESULTS / "prior_predictive_baseline.parquet").exists() else None
    rows = []

    def add(quantity, source, est, lo, hi, evidence, model, explanation, model_desc):
        m = np.asarray(model, dtype=float)
        q05, q50, q95 = np.quantile(m, [0.05, 0.5, 0.95]) if m.size > 1 else (m.item(),) * 3
        rows.append(
            dict(
                quantity=quantity,
                independent_source=source,
                estimate=est,
                estimate_low=lo,
                estimate_high=hi,
                evidence=";".join(evidence),
                model_quantity=model_desc,
                model_q05=q05,
                model_q50=q50,
                model_q95=q95,
                difference_at_centre=q50 - est,
                ratio_at_centre=q50 / est if est else np.nan,
                ranges_overlap=not (hi < q05 or lo > q95),
                explanation=explanation,
            )
        )

    n_w0 = D["litho.N_W0"].to_numpy()
    add(
        "ASML immersion scanners at Chinese-owned fabs, 2026Q1",
        "CTS (Brown and Khan 2026), Appendix E",
        343,
        312,
        383,
        ["P2S-001", "P2A-001", "B14-002"],
        n_w0 - 3 * D["litho.M0"].to_numpy(),
        "The model's fleet at 2027Q1 (litho.N_W0) is CTS's count plus three quarters of 2026 imports at litho.M0, so N_W0 - 3 x M0 should recover CTS: at the centrals it does "
        "(390 - 3 x 16 = 342). The ensemble draws both uniformly and independently over asymmetric ranges (330 | 390 | 420 and 8 | 16 | 30), so the median draw is the "
        "midpoint of each range, not its central, and the implied 2026Q1 count centres on about 318, below CTS, with a wider spread.",
        "litho.N_W0 - 3 x litho.M0",
    )
    add(
        "Chinese-owned immersion fleet by import year, share bought in 2023-25",
        "CTS Appendix E (via B14)",
        (57 + 90 + 94) / 333,
        0.65,
        0.80,
        ["B14-014", "B14-015"],
        np.array([(vint[2023] + vint[2024] + vint[2025]) / sum(v for y, v in vint.items() if y <= 2025)]),
        "The model's import-year weights (litho_cn.vintage.*, foreign_fix) are B14's Chinese-owned counts, so the shares agree exactly; the 2016 row (32) lumps "
        "everything before 2019. Customs-based weights (litho.vintage.*, the rule before phase 4) put 62% in 2024-25 because they include foreign-owned fabs.",
        "litho_cn.vintage weights, 2023-25 over all to 2025",
    )
    add(
        "Share of the Chinese-owned immersion fleet at AI-relevant fabs",
        "CTS allocation (advanced logic plus advanced DRAM) / documented floor (B14)",
        0.36,
        0.21,
        0.50,
        ["B14-003", "B14-002"],
        D["fleet.logic.ai_fab_share"].to_numpy(),
        "fleet.logic.ai_fab_share (0.18 | 0.33 | 0.53) blends B14's documented floor (SMIC Shanghai plus CXMT, 0.21) and CTS's broad allocation (0.36) and widens "
        "it by the width rule; its centre sits 0.03 below CTS's, because B14 judged CTS's province residuals (Huawei-linked and unidentified fabs) only partly real.",
        "fleet.logic.ai_fab_share",
    )
    add(
        "Share of advanced-fab litho capacity used for AI chips",
        "CTS (5 / 10 / 20%)",
        0.10,
        0.05,
        0.20,
        ["B14-005"],
        D["fleet.logic.ai_use_share"].to_numpy(),
        f"fleet.logic.ai_use_share ({rng_('fleet.logic.ai_use_share')}) takes CTS's low and central and raises the high end (B15: SMIC's capacity going to "
        f"Huawei). Its median draw is {med('fleet.logic.ai_use_share'):.2f}, against CTS's centre of 0.10.",
        "fleet.logic.ai_use_share",
    )
    add(
        "China's AI compute stock at end-2026 (the model's t=0) in quarters of 2027Q1 domestic output",
        "Epoch-based stock (Q4: in-China 4.14M H100e plus offshore about 1.48M at end-2026, over 0.38M a quarter; Q4's Monte Carlo read at end-2026, "
        "pipeline/levels/stock0_date.py, D-RS-D1T-01)",
        14.6,
        5.3,
        31.4,
        ["Q4-D-003", "Q4-D-001", "Q4-D-006"],
        D["conv.N_Z0_quarters"].to_numpy(),
        f"conv.N_Z0_quarters ({rng_('conv.N_Z0_quarters')}; Q4-P02 since phase 7, re-dated to end-2026 by D-RS-D1T-01) is the all-chips stock, in China and "
        f"offshore, read under model.stock_def all; its median draw is {med('conv.N_Z0_quarters'):.1f} against Epoch's 14.6 at end-2026 (16.4 at the end of "
        "2027Q1). Since phase 7 the default counts the frontier-usable stock instead (conv.fu.N_Z0_quarters at the model's cluster threshold; Epoch's "
        "frontier-usable reading is 9.2 at clusters of 2,000+ at end-2026) and spreads it young (Q4-P12: 44% bought in 2026).",
        "conv.N_Z0_quarters",
    )
    if pp is not None:
        add(
            "China's AI compute growth a quarter, start of the baseline",
            "Epoch-based in-China stock 2025H2-2026H1 (Q4)",
            0.125,
            0.10,
            0.17,
            ["Q4-D-001"],
            pp.compute_growth_q.to_numpy(),
            "The baseline's growth combines tool-fleet growth, HBM capacity per tool (hbm.growth_q), compute per chip (conv.chip_growth_q) and non-fab streams; its "
            "median matches Epoch's, but its 5-95% range (about 1-36% a quarter) is far wider than any observed path: the growth rows are drawn independently.",
            "baseline installed compute, growth 2027Q1-2028Q1",
        )
    add(
        "China's data-centre power over the chips' own need",
        "SemiAnalysis public figure (24 GW, all data centres) over about 8 GW of chip-implied need (B7)",
        2.0,
        1.0,
        4.0,
        ["B7_limits-006.5"],
        D["conv.P_Z_margin"].to_numpy() if "conv.P_Z_margin" in D else np.array([fixed("conv.P_Z_margin")]),
        "conv.P_Z_margin (0 | 0.4 | 1.5) is the AI-suitable margin, not all data centres: legacy halls under 2 kW a rack cannot host AI and AI-suited halls are over 70% "
        "full (B7). SemiAnalysis's 24 GW is all data centres, so the ratio 3 (margin 2) is an upper bound the model's range stays below on purpose.",
        "conv.P_Z_margin",
    )
    add(
        "Growth of compute Chinese firms rent abroad, a quarter",
        "SemiAnalysis overseas leased capacity doubling 2026-29 (Q6)",
        0.06,
        0.03,
        0.09,
        ["Q6-1-023", "Q6-D-002"],
        D["nonfab.rented.growth_q"].to_numpy(),
        "nonfab.rented.growth_q (-0.05 | 0.05 | 0.12) brackets SemiAnalysis's doubling in three years (about 6% a quarter) and allows decline (rules on remote access). "
        "SemiAnalysis's figure excludes GPUs rented from Western clouds.",
        "nonfab.rented.growth_q",
    )
    add(
        "SMIC advanced-node output, 2025Q4 over 2023Q4",
        "B20 (SemiAnalysis 45k wpm end-2025; CSIS; TechInsights)",
        2.7,
        1.3,
        5.0,
        ["B20-007", "B20-006"],
        pd.read_parquet(RESULTS / "episode_smic.parquet").growth_2325.to_numpy() if (RESULTS / "episode_smic.parquet").exists() else np.array([np.nan]),
        "The SMIC replay reproduces the record's range in most draws but sits low (median about 2): its lines grow with scanner inflow and the etch transfer into "
        "SN2 in 2025 (stockpiled US tools) is not in the model, so the step at the record's centre is rarely reached. Not tuned (phase 6, decision 6).",
        "SMIC backtest growth (validation/results/episode_smic.parquet)",
    )
    R = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    R.to_csv(RESULTS / "reconciliation.csv", index=False)
    print(R[["quantity", "estimate", "estimate_low", "estimate_high", "model_q05", "model_q50", "model_q95", "ranges_overlap"]].to_string())


if __name__ == "__main__":
    main()
