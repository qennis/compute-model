"""D-RS-RRTRIAGE-08 (checks FB-RRN-01 / -06): the six WF6 rows' kept_ends carry their prior end and their
registered range-rule source (D-RS-RRTRIAGE-01b; KEPT_END_SOURCES), args `row` names the row; the rc.share.wf6.* notes say the
in-force values; RRTL-006-u1's legacy_row_map row. Values unchanged. Re-runnable (idempotent)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.derivations.methods import KEPT_END_SOURCES  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
T = ROOT / "evidence/tables"
ROWS = ("west.wf6.china_share", "rc.share.wf6.us", "rc.share.wf6.jp", "rc.share.wf6.nl", "rc.share.wf6.kr", "rc.share.wf6.tw")
WHY = {
    "low": "the low the definition corrections widened the range to (D340 0.05; D349a 0, tw 0.05), which stands "
    "(D-RS-RRTRIAGE-01b); the evidence supports about 0.05-0.26 (branch A 0.064 or West-bound only 0.05)",
    "high": "the high keeps the range-rule prior's 0.9 (registered before D340 / D349: 9d5bab67 S4, rc rows until 3ab19054): "
    "D-RS-RRTRIAGE-01b undoes only the narrowing of the definition corrections (main's ruling D: a legitimate widening)",
}
TAG = (
    " [lane RRTRIAGE, D-RS-RRTRIAGE-08: kept_ends carry their prior end (low: the definition correction's low; high 0.9) and their registered range-rule source "
    "D-RS-RRTRIAGE-01b (the high 0.9 is the range registered before D340 / D349, kept widen-only; not chosen by effect); values unchanged.]"
)


def write(df: pd.DataFrame, path: Path) -> None:
    """Writes a table as the evidence tables are written (all fields quoted, LF line ends)."""
    df.to_csv(path, index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")


def main() -> None:
    """Rewrites the six rows' kept_ends, the rc.share.wf6.* notes and RRTL-006-u1's legacy_row_map row."""
    p = T / "derivations.csv"
    d = pd.read_csv(p, dtype=str, keep_default_na=False)
    for i in d.index[d.param_id.isin(ROWS)]:
        a = json.loads(d.at[i, "args"])
        new = {}
        for end, spec in a["kept_ends"].items():
            dec, prior = KEPT_END_SOURCES[(d.at[i, "param_id"], end)]  # the registry is the authority for prior and source
            new[end] = [float(spec[0]), prior, WHY[end], dec]
        a["kept_ends"], a["row"] = new, d.at[i, "param_id"]
        d.at[i, "args"] = json.dumps(a)
        if TAG not in d.at[i, "reason"]:
            d.at[i, "reason"] += TAG
    write(d, p)

    p = T / "parameter_rows.csv"
    r = pd.read_csv(p, dtype=str, keep_default_na=False)
    for i in r.index[r.param_id.str.startswith("rc.share.wf6.")]:
        low = "0.05" if r.at[i, "param_id"].endswith(".tw") else "0"
        r.at[i, "note"] = (
            "China's DIRECT share of the WF6 the country's fabs use (china_share_ic; D349/D349a, as west.wf6.china_share under D340a). "
            "The Chinese tungsten upstream of Japanese and Korean WF6 is not in this row (tungsten rows; first users only, so not priced "
            f"at the fabs). In force {low}|0.1|0.9: central 0.10 computed from the export and demand rows (D-RS-RRTRIAGE-05, main's ruling "
            f"via debate, 226); low {low} from D349a; high 0.9 the range-rule prior registered before D349, kept widen-only "
            "(D-RS-RRTRIAGE-01b, -08). Variant wf6_share_s4_dollar = 0.3|0.6|0.9. Grade D. Own tornado entry."
        )
    write(r, p)

    p = T / "legacy_row_map.csv"
    if ",RRTL-006-u1," not in p.read_text():
        with open(p, "a") as f:
            f.write("validation/restructure/rrtriage/claims_rrtri_u.csv,2,RRTL-006-u1,ingested after the migration (lane build script); stored verbatim\n")


if __name__ == "__main__":
    main()
