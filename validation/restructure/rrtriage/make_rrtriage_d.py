"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01d): the fixes from the independent check (CHECK_RRTRIAGE_FABLE.csv). Run once from the repository root,
after RRTRI-002 and RT16-005-g1 are ingested (pipeline.evidence.ingest validation/restructure/rrtriage/claims_rrtri_d.csv --collection
RRTRI --no-fetch); then python -m pipeline.derivations.generate --write. Edits derivations.csv (cut_lag_q (a), cut_lag_q.RASA (c),
the RT16-005-g1 re-cite on wind_q), parameter_rows.csv notes of those rows, and rewrites RRTRIAGE_ROWS.csv: the waiver rows relabelled
waiver-pending-main with their strict (c) values, the two D359 rows added, the WF6 / KR rows marked as depending on the waiver.
"""

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
ROWS = ROOT / "evidence/tables/parameter_rows.csv"
OUT = ROOT / "validation/restructure/rrtriage/RRTRIAGE_ROWS.csv"
TAG = "[lane RRTRIAGE, D-RS-RRTRIAGE-01d, 2026-12-06: "

d = pd.read_csv(DER, dtype=str, keep_default_na=False)


def row(p):
    """The derivations.csv index of parameter p."""
    return d.index[d.param_id == p][0]


def vals(i):
    """Row i's low|central|high."""
    a = json.loads(d.at[i, "args"])
    return "|".join(str(a[k]) for k in ("value_low", "value_central", "value_high"))


def set_vals(i, lo, c, hi):
    """Sets row i's low, central and high in its args."""
    a = json.loads(d.at[i, "args"])
    a.update(value_low=lo, value_central=c, value_high=hi)
    d.at[i, "args"] = json.dumps(a, ensure_ascii=False)


# (a) nonfab.rented.cut_lag_q: 0|0|0 re-cited on RRTRI-002 (both steps stand)
i = row("nonfab.rented.cut_lag_q")
b_cut = vals(i)
set_vals(i, "0", "0", "0")
d.at[i, "evidence_ids"] += ";RRTRI-002"
WHY_CUT = (
    "(a) through both steps (2|4|8 -> 0|0|1, IFR f86aa1b5; 0|0|1 -> 0|0|0, RT16 6c63bae8): re-cited on RRTRI-002 (quarters; a "
    "registered conversion of RT16-002 / RT16-006, A, captured: federalregister.gov 2026-23529, 'This rule is effective November 19, "
    "2026', and the licence requirement on new transfers in the regulatory text effective that date): the lag from the rule's "
    "taking effect to the bar on new leases is 0. The savings clause (RT16-015, 30 days) covers shipments already en route, and the "
    "90 days (RT16-001) are the legacy run-off (wind_q), not this lag. Value 0|0|0 (the 01 round's (c) high 1 withdrawn)."
)
d.at[i, "reason"] += " " + TAG + WHY_CUT + "]"

# (c) nonfab.rented.cut_lag_q.RASA: through both steps, the union of 2|4|8 (f86aa1b5^) and 0|0|0 with the old central
i = row("nonfab.rented.cut_lag_q.RASA")
b_rasa = vals(i)
set_vals(i, "0", "4", "8")
WHY_RASA = (
    "(c) through both steps (2|4|8 -> 0|0|1, IFR f86aa1b5; -> 0|0|0, RT16 6c63bae8): the row is the lag from RASA's own enactment "
    "(nonfab.rented.rule_enact_q.RASA) to its legal step under rented_rule enacted; RT16-002 / RRTRI-002 measure the interim final "
    "rule's lag, not RASA's (the row before IFR: 'RASA sets no deadline and SA 6211 adds an advisory-committee step'), and the "
    "IFR-01/-09 rows are uncaptured, with no unit. Range back to the union of 2|4|8 and 0|0|0, central the old 4: 0|4|8, as its twin "
    "rule_enact_q.RASA went back to f86aa1b5^."
)
d.at[i, "reason"] += " " + TAG + WHY_RASA + "]"

# wind_q: RT16-005-g1 re-cited beside RT16-005 (one grading convention); values unchanged (still (c), F01)
i = row("nonfab.rented.wind_q")
d.at[i, "evidence_ids"] += ";RT16-005-g1"
d.at[i, "reason"] += (
    " "
    + TAG
    + (
        "RT16-005-g1 (RT16-005 regraded A: a pure-arithmetic conversion of A inputs carries its inputs' grade) "
        "re-cited. It states 0.52 quarters (day 90); the 1.04 central was 2 x 0.52 on the linear wind shape "
        "(D302), which no row states, so the (c) undo to 1.33 stands. Values unchanged.]"
    )
)
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)

R = pd.read_csv(ROWS, dtype=str, keep_default_na=False)
for p, t in (
    (
        "nonfab.rented.cut_lag_q",
        "0|0|0 re-cited (a) on RRTRI-002 (the rule's text: effective on publication, the licence requirement on new transfers from that date)",
    ),
    (
        "nonfab.rented.cut_lag_q.RASA",
        "0|4|8: (c) back to the union with the row before block IFR (2|4|8): the IFR's own lag "
        "does not measure RASA's; the note's '0, as nonfab.rented.cut_lag_q' is superseded",
    ),
):
    j = R.index[R.param_id == p][0]
    R.at[j, "note"] += f" [lane RRTRIAGE, D-RS-RRTRIAGE-01d: {t}]"
R.to_csv(ROWS, index=False, quoting=csv.QUOTE_ALL)

# ---- RRTRIAGE_ROWS.csv ---------------------------------------------------------------------------------------------------------
L = pd.read_csv(OUT, dtype=str, keep_default_na=False)
L["strict_c"] = ""
L["depends_on_ruling"] = ""
STRICT = {
    "nonfab.rented.growth_q_late": "-0.1|0|0.14",
    "nonfab.rented.growth_q_near": "-0.05|0.03|0.1",
    "etch.dom_esc.jp_share": "0.1|0.8|0.95",
    "ally.leakage.JP": "0.2|0.6|1.0",
    "west.inp.sub_cover": "0|0.5|1",
    "west.hf.sub_cover": "0|0.5|1",
    "west.neon.sub_cover": "0|0.3|1",
    "west.optics_module.sub_cover": "0|0.5|1",
    "west.ai_board.sub_cover": "0|0.3|1",
    "west.electronics.sub_cover": "0|0.5|1",
    "west.optics_module.sub_cover.v4": "0|0.2|1",
    "west.neon.reroute": "0|0.15|0.5",
    "west.wf6.reroute": "0|0.15|0.5",
}
WAIVER_NOTE = (
    " Not branch (a): the row still fails the basis re-test (RRTRIAGE_RETEST.csv); it stands only under the recorded waiver "
    "(CONVENTIONS.md section 2), and strict (c) would give strict_c. Main rules (D-RS-RRTRIAGE-01d item 1)."
)
for k, v in STRICT.items():
    m = L.param == k
    assert m.sum() == 1, k
    L.loc[m, "branch"] = "waiver-pending-main"
    L.loc[m, "strict_c"] = v
    L.loc[m, "depends_on_ruling"] = "waiver (RT-F01)"
    L.loc[m, "why"] = L.loc[m, "why"].str.replace(" In force as applied; no change.", "", regex=False) + WAIVER_NOTE
# WF6 and KR: (c) on the width, the central under the definition-correction waiver
for k, v in {
    "west.wf6.china_share": "0.05|0.6|0.9",
    "rc.share.wf6.us": "0|0.6|0.9",
    "rc.share.wf6.jp": "0|0.6|0.9",
    "rc.share.wf6.nl": "0|0.6|0.9",
    "rc.share.wf6.kr": "0|0.6|0.9",
    "rc.share.wf6.tw": "0.05|0.6|0.9",
    "ally.leakage.KR": "0.45|0.7|1",
}.items():
    m = L.param == k
    assert m.sum() == 1, k
    L.loc[m, "branch"] = "c (width) + waiver-pending-main (central)"
    L.loc[m, "strict_c"] = v
    L.loc[m, "depends_on_ruling"] = "definition-correction waiver (RT-F01 / F01)"
    L.loc[m, "why"] += (
        " The kept central is a definition correction under the same waiver as RT-F01; strict (c) also returns the old "
        "central (strict_c). If the redefinition stands, the old high is of the old quantity too, so the after is a "
        "conservative hybrid (D-RS-RRTRIAGE-01d item 5)."
    )
# cut_lag rows
m = L.param == "nonfab.rented.cut_lag_q"
L.loc[m, ["branch", "basis", "ids", "after", "why"]] = [
    "a",
    "registered conversion RRTRI-002 of RT16-002 / RT16-006 (A, captured)",
    "RT16-002;RT16-006;RT11-020;RRTRI-002",
    "0|0|0",
    WHY_CUT,
]
L.loc[m, "before"] = "0|0|0 (in force; 2|4|8 before IFR)"
m = L.param == "nonfab.rented.cut_lag_q.RASA"
L.loc[m, ["branch", "after", "why"]] = ["c", "0|4|8", WHY_RASA]
L.loc[m, "before"] = "0|0|0 (in force; 2|4|8 before IFR)"
m = L.param == "nonfab.rented.rule_enact_q"
L.loc[m, "depends_on_ruling"] = "grading convention (RT-U02): if pure-arithmetic conversions are C, (c) back to 0|2|4"
m = L.param == "nonfab.rented.wind_q"
L.loc[m, "why"] = (
    "Central 1.33 -> 1.04 (block RT16, 6c63bae8) rests on 2 x 0.52 quarters on the linear wind shape (D302); RT16-005 / "
    "RT16-005-g1 (A under D-RS-RRTRIAGE-01d item 4) state 0.52 quarters (day 90), not 1.04, so no on-basis row states the "
    "quantity (F01). Back to 0.33|1.33|4 (6c63bae8^). Holds under either grading convention."
)
L.loc[L.param == "nonfab.rented.cut_lag_q", "depends_on_ruling"] = "grading convention (RT-U02): if C, (c) back to 0|4|8"
new = [
    dict(
        param="west.inp.sub_end_yr",
        branch="waiver-pending-main",
        basis="registered waiver (D359, handoff rule); central moved on C",
        ids="W2R09-005;W2R09-006",
        before="2028|2029|2033",
        after="2028|2030|2033",
        why="D359 (Quinn, D-HC-88): the handoff rule (the C proposal's central as the PERT mode of the widen-only union; ends kept). "
        "One of the two D359 rows D359 itself says did not pass the mechanical check." + WAIVER_NOTE,
        strict_c="2028|2029|2033",
        depends_on_ruling="waiver (RT-F01)",
    ),
    dict(
        param="west.wf6.sub_cover",
        branch="waiver-pending-main",
        basis="registered waiver (D359, handoff rule); central moved on D",
        ids="W2R09-021;W2R09-025;NFG-015;NFG-011;NFG-012;NFG-013",
        before="0|0.3|1",
        after="0|0|1",
        why="D359 (Quinn, D-HC-88): the handoff rule (the D proposal's central as the PERT mode of the widen-only union; ends kept). "
        "One of the two D359 rows D359 itself says did not pass the mechanical check." + WAIVER_NOTE,
        strict_c="0|0.3|1",
        depends_on_ruling="waiver (RT-F01)",
    ),
]
L = pd.concat([L, pd.DataFrame(new)], ignore_index=True).fillna("")
L.to_csv(OUT, index=False)
print(L.branch.value_counts().to_dict(), len(L))
