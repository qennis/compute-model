"""D-RS-EUNDO-01c item 3, -01d: a leading "current basis" statement on the six west_core.sales rows' derivation reasons
and on west_core.sales_scale's; the PX1 text stays after it, marked as history. Text only. The parameter_rows notes are NOT edited:
they are written into params/*.csv and enter the parameter-table version (tried: 66a526cfca8a -> faae6953d35d), which must stay.
Run once from the worktree root; generate --check must still give 66a526cfca8a."""

import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
HIST = " The PX1 text that follows is history (undone; it no longer sets the value).]"
EV = {
    2022: ("USC1-CTS-011-g1", "250,000"),
    2023: ("USC1-CTS-011-g1", "590,000"),
    2024: ("USC1-CTS-012-g1", "2,200,000"),
    2025: ("USC1-CTS-013-g1", "6,300,000"),
    2026: ("USC1-CTS-014-g1", "17,000,000"),
}
CUR = {
    f"west_core.sales.{y}": (
        f"[Current basis (D-RS-EUNDO-01, Quinn's ruling 0b; text D-RS-EUNDO-01c): CTS Table A38's {y} point, "
        f"{v} B300e (the US designers, B300e column; {e}, TrendForce via CTS), grade C, adopted as stated; "
        + ("in A38 the 2022 cell sits in the quote of USC1-CTS-011-g1, whose own value is 2023's. " if y == 2022 else "")
        + "PX1's revenue-based level is undone for want of a second unit source (D-RS-RRTRIAGE-04)."
        + HIST
    )
    for y, (e, v) in EV.items()
}
CUR["west_core.sales.2027"] = (
    "[Current basis (D-RS-EUNDO-01, Quinn's ruling 0b; text D-RS-EUNDO-01c): central and high CTS's 47,000,000 "
    "B300e (USC1-CTS-015-g1, TrendForce's calendar-2027 forecast via CTS); low 2.13e7 kept from PX1's computed "
    "low (the union of old and new, D-RS-RRTRIAGE-04; it sits on PX1's 2026 level, +25% over CTS's 17M: open "
    "for main, EUNDO_OPEN.csv). Drawn PERT with its mode at the high, so skewed DOWN (drawn median about "
    "43.7M), not up; the high is CTS's point, not 'the fastest observed growth (21%) at Rubin 0.9'; the 2026 "
    "quarter shares at the centrals are 0.164 / 0.212 / 0.273 / 0.352." + HIST
)
CUR["west_core.sales_scale"] = (
    "[Current basis (D-RS-EUNDO-01c): with west_core.sales.2022-2026 back on CTS Table A38's points "
    "(D-RS-EUNDO-01), this scale is CTS's +-25% band at 80% on TrendForce's series (USC1-CTS-020-g1), the "
    "only uncertainty on those points; Microsoft Maia, Intel Gaudi and the other US designers are inside "
    "TrendForce's US-designers column, not carried here. Values unchanged. The PX1 'anchored series' wording "
    "that follows is history.]"
)
d = pd.read_csv(DER, dtype=str, keep_default_na=False)
for p, t in CUR.items():
    for df, col, key in ((d, "reason", "param_id"),):
        m = df[key] == p
        assert m.sum() == 1, p
        assert not df.loc[m, col].iloc[0].startswith("[Current basis"), p
        df.loc[m, col] = t + " " + df.loc[m, col]
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)
print("done")
