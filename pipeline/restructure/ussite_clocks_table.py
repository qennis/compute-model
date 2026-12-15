"""Both ramp clocks' effects per named state (D-RS-USS-02 items 3-4), from ussite_effect's files (no model run).

Reads validation/restructure/ussite/ussite_<state>_range_<clock>.csv and ussite_levels_<state>_range_<clock>.csv (states quarter, half,
cts; clocks step and increment; 1,000 draws seed 1, M x TC, lag and ramp drawn) and writes ussite_clocks_effect.csv: per state, clock
and quarter (8, 16, 28), the M x TC relative delay (default and state: median, p05, p95), the paired difference (median, p05, p95),
the migrated compute rented_us (median, model units) and the step clock's paired median over the increment clock's, minus 1. The zero
state is bit for bit the default under both clocks (tests/test_us_site_migration.py) and is written as 0.

Usage: python -m pipeline.restructure.ussite_clocks_table
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "validation" / "restructure" / "ussite"
STATES = {"zero": 0.0, "quarter": 0.25, "half": 0.5, "cts": 0.64}
CLOCKS = ("increment", "step")


def main() -> None:
    """Write both clocks' effects per named state."""
    rows = []
    for st, m in STATES.items():
        for ck in CLOCKS:
            for q in (8, 16, 28):
                r = dict(state=st, m=m, clock=ck, q=q, pair="M x TC", side="relative")
                if st == "zero":
                    r.update(
                        paired_diff_p50=0.0,
                        paired_diff_p05=0.0,
                        paired_diff_p95=0.0,
                        migrated_p50=0.0,
                        source="bit for bit the default (test_flag_off_and_m_zero_change_nothing, both clocks)",
                    )
                    rows.append(r)
                    continue
                d = pd.read_csv(OUT / f"ussite_{st}_range_{ck}.csv")
                x = d[(d.pair == "M x TC") & (d.side == "relative") & (d.q.astype(str) == str(q))].iloc[0]
                lv = pd.read_csv(OUT / f"ussite_levels_{st}_range_{ck}.csv")
                y = lv[(lv.series == "rented_us") & (lv.q == q)].iloc[0]
                r.update(
                    {
                        k: x[k]
                        for k in ("old_p05", "old_p50", "old_p95", "new_p05", "new_p50", "new_p95", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95")
                    },
                    migrated_p50=y["new_p50"],
                    git=x["git"],
                    source=f"ussite_{st}_range_{ck}.csv",
                )
                rows.append(r)
    df = pd.DataFrame(rows)
    key = ["state", "q"]
    inc = df[df.clock == "increment"].set_index(key)
    stp = df[df.clock == "step"].set_index(key)
    ratio = (stp.paired_diff_p50 / inc.paired_diff_p50 - 1).rename("step_over_increment_diff_p50")
    mratio = (stp.migrated_p50 / inc.migrated_p50 - 1).rename("step_over_increment_migrated_p50")
    df = df.merge(ratio.reset_index(), on=key, how="left").merge(mratio.reset_index(), on=key, how="left")
    df.to_csv(OUT / "ussite_clocks_effect.csv", index=False, float_format="%.6g")
    print(
        df[
            [
                "state",
                "clock",
                "q",
                "paired_diff_p50",
                "paired_diff_p05",
                "paired_diff_p95",
                "migrated_p50",
                "step_over_increment_diff_p50",
                "step_over_increment_migrated_p50",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
