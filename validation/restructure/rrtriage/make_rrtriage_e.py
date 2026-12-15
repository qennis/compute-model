"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01e): the rulings applied. Strict (c) on etch.dom_esc.jp_share (central 0.6 -> 0.8) and on the
WF6 centrals (west.wf6.china_share, rc.share.wf6.*: 0.10 -> 0.6); RRTRIAGE_ROWS.csv relabelled with each row's ruling. Run once from
the repository root; then python -m pipeline.derivations.generate --write."""

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
OUT = ROOT / "validation/restructure/rrtriage/RRTRIAGE_ROWS.csv"
TAG = "[lane RRTRIAGE, D-RS-RRTRIAGE-01e, 2026-12-06: "
d = pd.read_csv(DER, dtype=str, keep_default_na=False)


def setc(p, c, why):
    """Sets parameter p's central to c and appends the ruling to its reason."""
    i = d.index[d.param_id == p][0]
    a = json.loads(d.at[i, "args"])
    a["value_central"] = c
    d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
    d.at[i, "reason"] += " " + TAG + why + "]"


setc(
    "etch.dom_esc.jp_share",
    "0.8",
    "strict (c) by main's ruling B: D339a's central 0.6 was neither Quinn's decision nor computed from "
    "evidence on the corrected basis (the verifier: no record supports it as a most likely value); central back to 0.8 (D339a's "
    "before), the widened low 0.1 kept: 0.1|0.8|0.95.",
)
WF = (
    "strict (c) by main's ruling C: the 0.10 central is the Jan-Sep 2026 export rate over world demand (6.4-7.1%) times an assumed, "
    "unsourced 1.5 (China a third of world demand){x}; a judgement on that arithmetic, not computed from evidence on the corrected "
    "basis. Central back to 0.6 ({c}^); the (c) high 0.9 kept."
)
setc("west.wf6.china_share", "0.6", WF.format(x="", c="528b6a35"))
for k in ("us", "jp", "nl", "kr", "tw"):
    setc(f"rc.share.wf6.{k}", "0.6", WF.format(x=", and assumed country demand shares", c="3ab19054"))
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)

L = pd.read_csv(OUT, dtype=str, keep_default_na=False)
L["ruling_01e"] = ""
R = {
    "nonfab.rented.growth_q_late": "stands: Quinn (D-HC-87, D358)",
    "nonfab.rented.growth_q_near": "stands: Quinn (D-HC-87, D358)",
    "west.neon.reroute": "stands: main's ruling (D361, grade-A run-rate data), effectively (a)",
    "west.wf6.reroute": "stands: main's ruling (D361, grade-A run-rate data), effectively (a)",
    "ally.leakage.JP": "stands: B(ii), central 0.9 = B17-032's own value on the corrected (rate, no window) basis; decided by the lead",
    "ally.leakage.KR": "stands: C, central min(1, 0.45 / (1.34 / 4)) = 1 computed from B17-027 and RS1-002",
    "nonfab.rented.wind_q": "(c) stands: 1.04 = 2 x 0.52 assumes full service to day 90 then a stop; not purely derived (ruling A)",
    "nonfab.rented.rule_enact_q": "(a) stands: RRTRI-001 pure arithmetic on A (ruling A)",
    "nonfab.rented.cut_lag_q": "(a) stands: RRTRI-002 pure arithmetic on A (ruling A)",
}
for x in ("inp", "hf", "neon", "optics_module", "ai_board", "electronics"):
    R[f"west.{x}.sub_cover"] = "stands: Quinn (D-HC-88, D359)"
R["west.optics_module.sub_cover.v4"] = R["west.inp.sub_end_yr"] = R["west.wf6.sub_cover"] = "stands: Quinn (D-HC-88, D359)"
for p, r in R.items():
    m = L.param == p
    assert m.sum() == 1, p
    L.loc[m, "ruling_01e"] = r
    if r.startswith("stands"):
        L.loc[m, "branch"] = (
            "waiver-stands"
            if L.loc[m, "branch"].iloc[0] == "waiver-pending-main"
            else L.loc[m, "branch"].iloc[0].replace(" + waiver-pending-main (central)", " + central stands")
        )
        L.loc[m, "depends_on_ruling"] = ""
m = L.param == "etch.dom_esc.jp_share"
L.loc[m, ["branch", "after", "ruling_01e", "depends_on_ruling"]] = ["c", "0.1|0.8|0.95", "strict (c): neither Quinn's nor computed (ruling B)", ""]
for p in ["west.wf6.china_share"] + [f"rc.share.wf6.{k}" for k in ("us", "jp", "nl", "kr", "tw")]:
    m = L.param == p
    L.loc[m, "after"] = L.loc[m, "strict_c"]
    L.loc[m, ["branch", "ruling_01e", "depends_on_ruling"]] = ["c", "strict (c): central 0.10 rests on an assumed factor (ruling C)", ""]
m = L.param == "rc.share.wf6.us"
L.loc[m, "ruling_01e"] += "; retal dollar snapshot re-taken (D-RS-RRTRIAGE-02): TAI US va_direct y1 in_year q25 194.884 -> 195.973 (width alone)"
for y in range(2022, 2028):
    m = L.param == f"west_core.sales.{y}"
    L.loc[m, "ruling_01e"] = (
        "held: no second independent per-year source found (ruling E); the re-pinned non-circular gate "
        "(D-RS-RRTRIAGE-03, NVIDIA's unit statements) rejects the undone level (+34.6% US): conflict for main"
    )
L.to_csv(OUT, index=False)
print(L.branch.value_counts().to_dict(), len(L))
