"""E what-if table, seed 1 x 2,000: the headline match_s4281 + retal_tc on 534c7328 (A_s1.npz) against the same draws with
D-RS-RRTRIAGE-04's west_core.sales rows overlaid (E_s1.npz), paired per draw, plus the triage's own effect rows (E05.csv, not
re-derived). Run in the directory holding the inputs; writes ../E_WHATIF.csv."""

import numpy as np
import pandas as pd

A = np.load("A_s1.npz")
E = np.load("E_s1.npz")
H = "match_s4281+retal_tc"
LBL = "what-if: E gate not re-specified (Quinn's call)"
rows = []
for side, k in (("relative", "relative_installed"), ("china", "delay_china_installed"), ("west", "delay_west_installed")):
    for h in (16, 28):
        o = A[f"{H}|{k}"][:, h]
        n = E[f"{H}|{k}"][:, h]
        d = n - o
        rows.append(
            dict(
                label=LBL,
                source="this lane: 534c7328 with the E rows overlaid (params/west_core.csv west_core.sales.2022-2027 from restructure/rrtriage 3c2ba30b; the only value diff of params/ vs rrtriage-noE 056c68fa besides rows newer on noE: rule_reach low, rented_ussite.csv, wf6 notes, which were left at 534c7328)",
                combo=H,
                q=h,
                side=side,
                headline_p05=np.quantile(o, 0.05),
                headline_p50=np.median(o),
                headline_p95=np.quantile(o, 0.95),
                e_p05=np.quantile(n, 0.05),
                e_p50=np.median(n),
                e_p95=np.quantile(n, 0.95),
                paired_delta_p50=np.median(d),
                paired_delta_p05=np.quantile(d, 0.05),
                paired_delta_p95=np.quantile(d, 0.95),
                shift_in_medians=np.median(n) - np.median(o),
                share_draws_changed=(np.abs(d) > 1e-9).mean(),
                seed=1,
                draws=2000,
                e_rows="west_core.sales.2022 120000->250000; .2023 502000->590000; .2024 1.89e6->2.2e6; .2025 5.568e6->6.3e6; .2026 1.2226e7->1.7e7; .2027 2.13e7|2.72e7|3.94e7 -> 2.13e7|4.7e7|4.7e7 (D-RS-RRTRIAGE-04, CTS Table A38 points, grade C)",
            )
        )
out = pd.DataFrame(rows)
e = pd.read_csv("E05.csv")
b = pd.DataFrame(
    dict(
        label=LBL,
        source="branch restructure/rrtriage validation/restructure/rrtriage/alone_05E.csv (lane figures, different base "
        + e.git.astype(str)
        + "; not re-derived)",
        combo="M x TC",
        q=e.q,
        side=e.side,
        headline_p05=e.old_p05,
        headline_p50=e.old_p50,
        headline_p95=e.old_p95,
        e_p05=e.new_p05,
        e_p50=e.new_p50,
        e_p95=e.new_p95,
        paired_delta_p50=e.paired_diff_p50,
        paired_delta_p05=e.paired_diff_p05,
        paired_delta_p95=e.paired_diff_p95,
        shift_in_medians=e.new_p50 - e.old_p50,
        seed=e.seed,
        draws=e.draws,
        e_rows=e.region.fillna("").astype(str) + " " + e.unit.fillna("").astype(str) + " (paired_unit " + e.paired_unit.fillna("").astype(str) + ")",
    )
)
pd.concat([out, b]).to_csv("../E_WHATIF.csv", index=False, float_format="%.4f")
print(out[["q", "side", "headline_p50", "e_p50", "paired_delta_p50", "paired_delta_p05", "paired_delta_p95", "share_draws_changed"]].round(4).to_string())
