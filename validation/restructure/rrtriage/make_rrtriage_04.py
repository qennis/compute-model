"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-04): the rulings on E (west_core.sales) and JP applied to derivations.csv.

- west_core.sales.2022-2026: back to the pre-PX1 rows (5c2eb5fc^: CTS Table A38 points; method, function, evidence ids and args as
  they were), the current reason kept with the ruling appended.
- west_core.sales.2027: the union of old and new: low = PX1's computed low (its formula and inputs kept), central and high = CTS's
  47,000,000 (USC1-CTS-015-g1): 2.13e7|4.7e7|4.7e7.
- ally.leakage.JP: strict (c), central 0.9 -> 0.6 (covers unchanged).
WF6 is not touched (its branch is decided separately, D-RS-RRTRIAGE-05). Run once from the repository root, then again with --notes (parameter_rows notes);
then python -m pipeline.derivations.generate --write.
"""

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
TAG = "[lane RRTRIAGE, D-RS-RRTRIAGE-04, 2026-12-06: "
# parameter_rows notes (the params files' note column): the ruling appended (run with --notes after the derivation edit)
if "--notes" in sys.argv:
    PR = ROOT / "evidence/tables/parameter_rows.csv"
    r = pd.read_csv(PR, dtype=str, keep_default_na=False)
    add = {
        f"west_core.sales.{y}": "[lane RRTRIAGE, D-RS-RRTRIAGE-04: PX1 undone by main's ruling 224 s1 (no second unit source); "
        + ("CTS Table A38's point (C)]" if y < 2027 else "union of PX1 and CTS: low PX1 2.13e7, central/high CTS 47M (C)]")
        for y in range(2022, 2028)
    }
    add["ally.leakage.JP"] = "[lane RRTRIAGE, D-RS-RRTRIAGE-04: central 0.9 -> 0.6, strict (c) by main's ruling 223 s5 (0.9 had no capture)]"
    for p, s in add.items():
        m = r.param_id == p
        assert m.sum() == 1, p
        r.loc[m, "note"] = r.loc[m, "note"] + " " + s
    r.to_csv(PR, index=False, quoting=csv.QUOTE_ALL)
    print("notes done")
    raise SystemExit

d = pd.read_csv(DER, dtype=str, keep_default_na=False)
old = pd.read_csv(
    io.StringIO(subprocess.check_output(["git", "show", "5c2eb5fc^:evidence/tables/derivations.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
).set_index("param_id")


def idx(p):
    """The derivations.csv index of parameter p (exactly one row)."""
    i = d.index[d.param_id == p]
    assert len(i) == 1, p
    return i[0]


# RRTRIAGE_ROWS.csv relabelled with the rulings (run with --rows)
if "--rows" in sys.argv:
    OUT = ROOT / "validation/restructure/rrtriage/RRTRIAGE_ROWS.csv"
    L = pd.read_csv(OUT, dtype=str, keep_default_na=False)
    L["ruling_04"] = ""
    for y in range(2022, 2028):
        m = L.param == f"west_core.sales.{y}"
        assert m.sum() == 1
        L.loc[m, "branch"] = "c"
        L.loc[m, "ruling_04"] = (
            "applied: main's ruling 224 s1 (a) (main's, not Quinn's): undo to the rows before PX1; no second unit "
            "source for the PX1 level; the end-2026 gate is a reported diagnostic (E_GATE_DIAGNOSTIC.csv), not a "
            "decision test, until re-registered under its own D-number"
        )
    m = L.param == "ally.leakage.JP"
    L.loc[m, ["branch", "after", "ruling_04"]] = ["c", "0.2|0.6|1.0", "applied: main's ruling 223 s5: strict (c), 0.9 had no capture"]
    for p in ["west.wf6.china_share"] + [f"rc.share.wf6.{k}" for k in ("us", "jp", "nl", "kr", "tw")]:
        m = L.param == p
        L.loc[m, "ruling_04"] = (
            "branch B of 224 s2 as amended by 226 (D340's denominator is the West's fabs' use, not world demand): "
            "left as it stands; main's debate sets central and width (WF6_BRANCH_CHECK.csv)"
        )
    L.to_csv(OUT, index=False)
    raise SystemExit

E = (
    "main's ruling 224 section 1 (main's, not Quinn's): ruling E was one-way (a second independent unit source, or undo); none was "
    "found, so the PX1 level, which has no second unit source, is undone to the rows before PX1 (5c2eb5fc^){x}. The end-2026 gate is "
    "not used for this ruling (a reported diagnostic until re-registered under its own D-number)."
)
for y in range(2022, 2027):
    p = f"west_core.sales.{y}"
    i = idx(p)
    for c in ("method", "function", "evidence_ids", "args"):
        d.at[i, c] = old.loc[p, c]
    d.at[i, "reason"] += " " + TAG + E.format(x=": CTS Table A38's point, grade C") + "]"

i = idx("west_core.sales.2027")
a = json.loads(d.at[i, "args"])
a["inputs"]["cts27"] = ["USC1-CTS-015-g1", 47000000]
a["formula"]["central"] = "cts27"
a["formula"]["high"] = "cts27"
a["value_central"], a["value_high"] = "4.7e+07", "4.7e+07"
d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
d.at[i, "evidence_ids"] += ";USC1-CTS-015-g1"
d.at[i, "reason"] += " " + TAG + E.format(x=": the union of old and new, low PX1's computed 2.13e7, central and high CTS's 47M (USC1-CTS-015-g1, C)") + "]"

i = idx("ally.leakage.JP")
a = json.loads(d.at[i, "args"])
assert a["value_central"] == "0.9"
a["value_central"] = "0.6"
d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
d.at[i, "reason"] += (
    " " + TAG + "main's ruling 223 section 5 (main's, not Quinn's): strict (c). D-HC-47's central 0.9 was adopted "
    "with no capture; back to 0.6 (the central before D-HC-47); ends and covers unchanged: 0.2|0.6|1.0.]"
)
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)
print("done")
