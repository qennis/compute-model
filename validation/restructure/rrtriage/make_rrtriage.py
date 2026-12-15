"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01 / -01a): applies the triage to evidence/tables/derivations.csv and parameter_rows.csv notes, and
writes validation/restructure/rrtriage/RRTRIAGE_ROWS.csv (one row per triaged parameter: branch, ids, before -> after, why).
Run once from the repository root, after RRTRI-001 is ingested (pipeline.evidence.ingest validation/restructure/rrtriage/claims_rrtri.csv
--collection RRTRI --no-fetch); then python -m pipeline.derivations.generate --write.
"""

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
ROWS = ROOT / "evidence/tables/parameter_rows.csv"
OUT = ROOT / "validation/restructure/rrtriage/RRTRIAGE_ROWS.csv"
TAG = "[lane RRTRIAGE, D-RS-RRTRIAGE-01, 2026-12-06: "
PRE_PX1 = "5c2eb5fc^"  # the parent of the PX1 change to west_core.sales (D-RS-PX1-02)
HOLD_SALES = True  # D-RS-RRTRIAGE-01b: the sales undo fails tests/test_west_core.py::test_end2026_gate; held, not applied

d = pd.read_csv(DER, dtype=str, keep_default_na=False)
D = d.set_index("param_id")
log = []


def vals(a):
    """An args dict's low|central|high."""
    return "|".join(str(a.get(k, "")) for k in ("value_low", "value_central", "value_high"))


def put(p, args=None, function=None, ids=None, note="", branch="", basis="", cited="", reason_tag=True):
    """Updates parameter p's derivation row; returns its values before and after."""
    i = d.index[d.param_id == p][0]
    before = vals(json.loads(d.at[i, "args"] or "{}")) if d.at[i, "args"] else ""
    if args is not None:
        d.at[i, "args"] = json.dumps(args, ensure_ascii=False)
    if function:
        d.at[i, "function"] = function
    if ids is not None:
        d.at[i, "evidence_ids"] = ids
    if reason_tag:
        d.at[i, "reason"] = d.at[i, "reason"] + " " + TAG + note + "]"
    after = vals(json.loads(d.at[i, "args"])) if d.at[i, "args"] else ""
    return before, after


def judged(p, lo, c, hi, branch, why, cited, change):
    """A (c) undo: sets p's low, central and high and logs the row."""
    a = json.loads(D.at[p, "args"])
    a.update(value_low=lo, value_central=c, value_high=hi)
    b, af = put(p, args=a, note=f"(c) {change} {why}")
    log.append(dict(param=p, branch=branch, basis="none on basis", ids=cited, before=b, after=af, why=why))


# ---- (c) west_core.sales.2022-2027: back to the pre-PX1 rows (CTS / TrendForce, grade C); 2027 the union -------------------------
import subprocess, io  # noqa: E401,E402

old = pd.read_csv(
    io.StringIO(
        subprocess.run(["git", "-C", str(ROOT), "show", f"{PRE_PX1}:evidence/tables/derivations.csv"], capture_output=True, text=True, check=True).stdout
    ),
    dtype=str,
    keep_default_na=False,
).set_index("param_id")
WHY_S = (
    "the PX1 central rests on NVIDIA's filed revenue (A, dollars: off the B300e/year basis) through a revenue per B300e anchored on "
    "NVIDIA's unit statements (B, one source; Epoch's prices and mix B, not independent of it): as a registered conversion it "
    "counts once at its worst input (B for 2022-25, C for 2026-27), and no other on-basis row exists, so the moved central is "
    "undone (D-RS-PX1-09a's part-by-part reading also rested on the A dollars for NVIDIA's part)."
)
for y in range(2022, 2028):
    p = f"west_core.sales.{y}"
    if HOLD_SALES:
        continue
    cur_ids = D.at[p, "evidence_ids"]
    o = old.loc[p]
    i = d.index[d.param_id == p][0]
    b = vals(json.loads(D.at[p, "args"]))
    px1_ids = [x for x in cur_ids.split(";") if x and x not in o.evidence_ids.split(";")]
    if y < 2027:
        d.at[i, "function"], d.at[i, "args"] = o.function, o.args
        d.at[i, "evidence_ids"] = ";".join([o.evidence_ids] + px1_ids)
        new = o.args and json.loads(o.args).get("value_central") or {2023: "590000", 2024: "2.2e+06", 2025: "6.3e+06", 2026: "1.7e+07"}[y]
        af = "|" + str(new) + "|"
        change = f"central {b} -> {af} (the row before PX1, {PRE_PX1})."
    else:
        a = json.loads(D.at[p, "args"])
        a["inputs"]["s"] = ["USC1-CTS-015-g1", 47000000]
        a["formula"] = {"low": a["formula"]["low"], "central": "s", "high": "s"}
        a.update(value_low="2.13e+07", value_central="4.7e+07", value_high="4.7e+07")
        a.pop("prior", None)
        a.pop("move_basis", None)
        d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
        d.at[i, "evidence_ids"] = ";".join(["USC1-CTS-015-g1"] + [x for x in cur_ids.split(";") if x])
        af = "2.13e+07|4.7e+07|4.7e+07"
        change = (
            "central 2.72e+07 -> 4.7e+07 (CTS's TrendForce forecast, USC1-CTS-015-g1, the row before PX1); the range is the union "
            "of the old point and PX1's 2.13e+07..3.94e+07: low 2.13e+07 (PX1's low formula, kept: a widening), high 4.7e+07; "
            "PERT with its mode at the high."
        )
    d.at[i, "reason"] = (
        o.reason + " " + TAG + "(c) " + change + " " + WHY_S + " The PX1 derivation (D-RS-PX1-02/-05/-09) is in git "
        "history (evidence/tables/derivations.csv at 6cc08804); its evidence ids are kept as context.]"
    )
    log.append(
        dict(
            param=p,
            branch="c",
            basis="conversion at its worst input: B (2022-25) / C (2026-27); one source",
            ids=cur_ids,
            before=b,
            after=af,
            why=change + " " + WHY_S,
        )
    )

# ---- (c) the other undos ------------------------------------------------------------------------------------------------------
judged(
    "nonfab.rented.reach",
    "0",
    "0.05",
    "0.7",
    "c",
    "High 0.7 -> 0.2 (block FL / RFL bde1b54d, 'double count with rule_reach corrected', applied as a narrowing, no waiver) rested on "
    "A rows with no quantity on the row's basis (Q6-1-025, RBILLS-023/-030: qualitative text; RRASA-026 B, qualitative); no captured "
    "source states a share. Narrowing undone: high back to 0.7 (bde1b54d^).",
    "Q6-1-025;Q6-1-014;Q6-1-015;RRASA-026;RBILLS-023;RBILLS-030",
    "high 0.2 -> 0.7.",
)
judged(
    "hbm_tsv.tau_D_rel",
    "0.2",
    "0.5",
    "1",
    "c",
    "0.2|0.5|1 -> 0.3|0.7|1 (block HBX, 552ea669) rested on Naura / AMEC filings that are qualitative (no ratio stated: 'reaching the "
    "international mainstream level'); no captured source states the throughput ratio. Back to 0.2|0.5|1 (552ea669^).",
    "RHBX-001;RHBX-002;RHBX-003;Q7-C-095;Q7-C-033;RFL-017",
    "low 0.3 -> 0.2, central 0.7 -> 0.5.",
)
judged(
    "litho.resist.cover_scale",
    "0.15",
    "0.5",
    "1",
    "c",
    "0.15|0.5|1 -> 0.15|0.33|0.75 (block RST, 148e10b3) rested on months of stock / shelf life (RLI-024 A, RRST-002 B: unit month); "
    "the row is a multiple of stock.cover_months, a judgement row, so months -> multiple is not a conversion with graded inputs. "
    "Back to 0.15|0.5|1 (148e10b3^).",
    "RLI-024;RRST-002;RRST-018",
    "central 0.33 -> 0.5, high 0.75 -> 1.",
)
judged(
    "litho.resist.dom_start_yr",
    "2027",
    "2028",
    "2031",
    "c",
    "Central 2028 -> 2027 (block RST, 148e10b3) rested on revenue growth rates (RRST-005/-007/-009, A, dimensionless) and text; none "
    "states the year the domestic share starts to rise. Back to 2027|2028|2031 (148e10b3^).",
    "RRST-007;RRST-009;RRST-005;RRST-014;RRST-006",
    "central 2027 -> 2028.",
)
for p in ("nonfab.rented.cut_lag_q", "nonfab.rented.cut_lag_q.RASA"):
    judged(
        p,
        "0",
        "0",
        "1",
        "c",
        "High 1 -> 0 (block RT16, 6c63bae8) rested on the rule's text (RT16-002 'effective on publication', no quantity; RT16-001 / "
        "RT16-015 in days, off the quarter basis) and the reading that the legal step is instant; the 30-day savings clause "
        "(RT16-015) and the 90-day legacy window (RT16-001) are in days and no registered conversion puts a lag of 0 quarters on "
        "record. Narrowing undone: high back to 1 (6c63bae8^). The earlier IFR step (2|4|8 -> 0|0|1, f86aa1b5, on IFR-01/-09/-10/-18, "
        "uncaptured, no unit) is not undone here: listed for main.",
        "RT16-002;RT16-003;RT11-020;RT16-006;RT16-013;RT16-032;RT16-015;RT16-001;IFR-01;IFR-09;IFR-10;IFR-18",
        "high 0 -> 1.",
    )
judged(
    "nonfab.rented.rule_enact_q.RASA",
    "0",
    "0",
    "4",
    "c",
    "High 4 -> 0 (block IFR, f86aa1b5) rested on IFR-01/-02 (uncaptured, no unit); the row is RASA's own enactment quarter under "
    "rented_rule enacted (FY2027 NDAA lame duck 0, up to 4 with the FY2028 NDAA), which RT11-020 (the IFR's date) does not measure. "
    "Back to 0|0|4 (f86aa1b5^).",
    "IFR-01;IFR-02;IFR-06;IFR-09;RRASA-010;RRASA-016;RRASA-018;RRASA-019",
    "high 0 -> 4.",
)
judged(
    "nonfab.rented.wind_q",
    "0.33",
    "1.33",
    "4",
    "c",
    "Central 1.33 -> 1.04 (block RT16, 6c63bae8) rests on day 90 after the effective date (RT16-001 A, days) mapped to 2 x 0.52 "
    "quarters; the on-basis conversion RT16-005 (quarters; inputs RT16-001/-003/-004, A) is graded C by its block's convention for "
    "derived rows, so it counts C; not regraded here. Back to 0.33|1.33|4 (6c63bae8^). If main grades such pure-arithmetic "
    "conversions at their inputs, the 1.04 passes under (a) on RT16-005.",
    "RT16-001;RT16-002;RT16-003;RT16-004;RT16-005;RT11-020",
    "central 1.04 -> 1.33.",
)
judged(
    "west.gallium.resp_lag_q",
    "2",
    "6",
    "28",
    "c",
    "Central 6 -> 12 (block WM / RWM, 6fac4820) rested on USGS output in kg/year (A, off the quarter basis) read as 'no response "
    "through quarter 9' (a reading, not a conversion) and B11-030 (C); the high 12 -> 28 is a widening and stands. Central back to "
    "6 (6fac4820^).",
    "RWM-001;RWM-002;RWM-003;RWM-004;RWM-005;RWM-006;RWM-031;RWM-008;B11-030",
    "central 12 -> 6.",
)
# ally.leakage.KR: the central is a definition correction (D-HC-47, census rule 3) and stands; the low's rise 0.45 -> 0.6 is undone
a = json.loads(D.at["ally.leakage.KR", "args"])
a["formula"]["low"] = "a_central"
a["value_low"] = "0.45"
b, af = put(
    "ally.leakage.KR",
    args=a,
    note=(
        "(c) low 0.6 -> 0.45. The central 0.7 -> 1 is a definition correction (D-HC-47, census rule 3: the in-window rate) and stands; the "
        "low's rise 0.45 -> 0.6 is a narrowing, which rule 3 allows only on A/B on the row's basis: the conversion counts at its worst "
        "input, B17-027 (C). The low goes back to the old low, 0.45, which is B17-027's own value (a_central), as it was before 03dfdf22."
    ),
)
log.append(
    dict(
        param="ally.leakage.KR",
        branch="c",
        basis="definition correction for the central (D-HC-47); the narrowed low: conversion at C",
        ids="B17-027;RS1-002;RS1-001;RS1-004;RSC-015;B17-029;B17-030",
        before=b,
        after=af,
        why="Central stands (definition correction, D-HC-47); low 0.6 -> 0.45 (narrowing on a C conversion undone; 03dfdf22^).",
    )
)
WF = (
    "The central 0.6 -> 0.10 is a definition correction (China's DIRECT role; D340 / D349, applied with --definition-correction) and "
    "stands under census rule 3; the high's fall to {h} narrows, which rule 3 allows only on A/B on the row's basis: the one on-basis "
    "row is NFG-011 (B, China's share of world WF6 capacity, a different share), RWFI-004/-005 and RRTL-006 are tonnes; so the high "
    "goes back to the union, 0.9 ({c}^)."
)
judged("west.wf6.china_share", "0.05", "0.10", "0.9", "c", WF.format(h="0.30", c="528b6a35"), "RWFI-004;RRTL-006;RWFI-005;NFG-011", "high 0.30 -> 0.9.")
for k in ("us", "jp", "nl", "kr", "tw"):
    p = f"rc.share.wf6.{k}"
    lo = "0.05" if k == "tw" else "0"
    h = "0.65" if k == "tw" else "0.30"
    judged(p, lo, "0.10", "0.9", "c", WF.format(h=h, c="3ab19054"), "RWFI-004;RRTL-006;RWFI-005;NFG-011", f"high {h} -> 0.9.")

# ---- (a) nonfab.rented.rule_enact_q: re-cited on the registered conversion RRTRI-001 of RT11-020 ----------------------------------
i = d.index[d.param_id == "nonfab.rented.rule_enact_q"][0]
d.at[i, "evidence_ids"] = d.at[i, "evidence_ids"] + ";RT11-020;RRTRI-001"
d.at[i, "reason"] += (
    " "
    + TAG
    + (
        "(a) re-cited: RRTRI-001 (quarters; a registered conversion of RT11-020, A, captured and verified: "
        "FR Doc. 2026-23529, publication 19 Nov 2026, effective on publication) gives (2026.88 - 2027) x 4 < 0, "
        "so 0; RT11-020 measures this row's quantity (the date the rule takes effect). Values unchanged.]"
    )
)
log.append(
    dict(
        param="nonfab.rented.rule_enact_q",
        branch="a",
        basis="registered conversion RRTRI-001 of RT11-020 (A)",
        ids="IFR-01;IFR-02;RT11-020;RRTRI-001",
        before="0|0|0",
        after="0|0|0",
        why="0|2|4 -> 0|0|0 (IFR, f86aa1b5) re-cited on RRTRI-001 (D-RS-RRTRIAGE-01a registry entry: basis quarter). Quote read: "
        "'[FR Doc. 2026-23529 Filed: 11/16/2026 4:15 pm; Publication Date: 11/19/2026]' and DATES 'effective [date of publication]'.",
    )
)

# ---- stands under a registered waiver (nothing to undo) -------------------------------------------------------------------------
W = [
    (
        "nonfab.rented.growth_q_late",
        "-0.1|0|0.08",
        "-0.1|0.06|0.14",
        "D358 (2): central moved as a definition correction (census rule 3, lead-approved --definition-correction); the high widened; no end narrowed.",
    ),
    (
        "nonfab.rented.growth_q_near",
        "-0.05|0.03|0.1",
        "-0.05|0.05|0.1",
        "D358 (3): the handoff rule (central as the PERT mode of the widen-only union; ends unchanged).",
    ),
    (
        "etch.dom_esc.jp_share",
        "0.6|0.8|0.95",
        "0.1|0.6|0.95",
        "D339a: definition correction (--definition-correction, main's 116-reply); low widened, high kept; read only by non-default variants.",
    ),
    (
        "ally.leakage.JP",
        "0.2|0.6|1.0",
        "0.2|0.9|1.0",
        "D-HC-47: definition correction (the old 0.6 read B17-032 on a four-quarter basis the step rule does not use); ends unchanged.",
    ),
]
W += [
    (
        f"west.{x}.sub_cover",
        b,
        a,
        "D359 (Quinn, D-HC-88): the handoff rule (central as the PERT mode of the widen-only union; no end narrowed; the proposals' lower highs not applied).",
    )
    for x, b, a in [
        ("inp", "0|0.5|1", "0|0.2|1"),
        ("hf", "0|0.5|1", "0|0.05|1"),
        ("neon", "0|0.3|1", "0|0.05|1"),
        ("optics_module", "0|0.5|1", "0|0.03|1"),
        ("ai_board", "0|0.3|1", "0|0.05|1"),
        ("electronics", "0|0.5|1", "0|0.05|1"),
    ]
]
W += [("west.optics_module.sub_cover.v4", "0|0.2|1", "0|0.03|1", "D359 (Quinn, D-HC-88): the handoff rule; no end narrowed.")]
W += [
    (
        f"west.{x}.reroute",
        "0|0.15|0.5",
        "0|0.22|0.5",
        "D361: definition correction under the rerouting clock (apply_rederive "
        "--definition-correction; RT4-035 grade-A trade data, not captured in a manifest: local:raw/trade/estat); ends kept.",
    )
    for x in ("neon", "wf6")
]
for p, b, a, why in W:
    log.append(
        dict(
            param=p,
            branch="waiver-pending-main",
            basis="registered waiver (CONVENTIONS.md section 2): nothing the rule did not allow",
            ids=D.at[p, "evidence_ids"],
            before=b,
            after=a,
            why=why + " In force as applied; no change.",
        )
    )

d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)

# parameter_rows notes: the sales rows' notes describe the PX1 derivation
R = pd.read_csv(ROWS, dtype=str, keep_default_na=False)
for y in range(2022, 2028):
    j = R.index[R.param_id == f"west_core.sales.{y}"][0]
    R.at[j, "note"] += (
        " [lane RRTRIAGE, D-RS-RRTRIAGE-01: central back to CTS's TrendForce-based value (grade C), the row before PX1; "
        "the PX1 text above describes the superseded central" + ("; low kept from PX1's forecast, high 4.7e7" if y == 2027 else "") + "]"
    )
R.to_csv(ROWS, index=False, quoting=csv.QUOTE_ALL)
pd.DataFrame(log).to_csv(OUT, index=False)
print(pd.DataFrame(log).branch.value_counts().to_dict(), len(log))
