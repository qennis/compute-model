"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-05): the ruling applied to derivations.csv and parameter_rows.csv.

- west.wf6.china_share and rc.share.wf6.{us,jp,nl,kr,tw}: method computed. Central = X / (W - D_cn), D_cn = (c x W - X) / s,
  X = (Jan-Jul + Aug + Sep 2026 exports) x 12 / 9, rounded to the nearest 0.05 in the formula; inputs read from the in-force rows
  NFG-011 (c), NFG-017 (W), NFG-014 (s), RWFI-004, RRTL-006 (X). Low and high are the kept widen-only ends (named constants with
  their reason). Grade capped at D.
- nonfab.rented.reach: 0|0.05|0.7 -> 0|0.05|0.2 (D-HC-42 restored), grade capped at D.
Also prints the cross-checks D-RS-RRTRIAGE-05 records. Run once from the repository root; then generate --write.
"""

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
PR = ROOT / "evidence/tables/parameter_rows.csv"
TAG = "[lane RRTRIAGE, D-RS-RRTRIAGE-05, 2026-12-06: main's ruling via debate (226), not Quinn's: "
d = pd.read_csv(DER, dtype=str, keep_default_na=False)
r = pd.read_csv(PR, dtype=str, keep_default_na=False)
INPUTS = {"c": ["NFG-011", 0.30], "w": ["NFG-017", 9500], "s": ["NFG-014", 0.65], "jj": ["RWFI-004", 335.6], "au": ["RRTL-006", 45], "se": ["RRTL-006", 100.7]}
X = "((jj + au + se) * 12 / 9)"
SHARE = f"({X} / (w - (c * w - {X}) / s))"
CENTRAL = f"round({SHARE} * 20) / 20"
v = {k: x for k, (_, x) in INPUTS.items()}
x = (v["jj"] + v["au"] + v["se"]) * 12 / 9
dcn = (v["c"] * v["w"] - x) / v["s"]
share = x / (v["w"] - dcn)
print(f"X {x:.1f} t/yr; P {v['c'] * v['w']:.0f} t; D_cn {dcn:.1f} t; share {share:.4f} -> {round(share * 20) / 20}")
sep = 100.7 * 12
sep_all = sep / (v["w"] - dcn)
wb = (30 + 20.3 + 6) / 64  # RWFI-005 (Jan-Feb 2026): Taiwan, Malaysia, Japan of the 64 t total
wb_tj = (30 + 6) / 64  # Taiwan and Japan only
s08 = x / (v["w"] - (v["c"] * v["w"] - x) / 0.8)
CROSS = (
    f"September run-rate {sep:.0f} t/yr over the same denominator {sep_all:.3f}; West-bound at that rate by RWFI-005's split "
    f"(TW+MY+JP {wb:.2f}) {sep_all * wb:.3f}, (TW+JP {wb_tj:.2f}) {sep_all * wb_tj:.3f}; s = 0.8: {s08:.4f}"
)
print("cross-checks:", CROSS)
GRADE = (
    "computed from export tonnage (B, one customs series relayed twice), world demand (NFG-017, C, unverified), China's "
    "self-sufficiency (NFG-014, C, unverified) and one judgement step (China's output share = its capacity share, NFG-011); 224 s2 "
    "step 3 grades such a derivation D."
)
WHY_ENDS = (
    "the kept widen-only end (D-RS-RRTRIAGE-05): the evidence supports about 0.05-0.26 (branch A 0.064 or West-bound only 0.05; "
    "the September rate 0.22, D340a 0.23-0.26); the high 0.9 is kept, widen-only"
)
ROWS = {"west.wf6.china_share": ("0.05", "0.9")} | {f"rc.share.wf6.{k}": ("0", "0.9") for k in ("us", "jp", "nl", "kr")} | {"rc.share.wf6.tw": ("0.05", "0.9")}
for p, (lo, hi) in ROWS.items():
    i = d.index[d.param_id == p]
    assert len(i) == 1, p
    i = i[0]
    a = json.loads(d.at[i, "args"])
    ids = d.at[i, "evidence_ids"].split(";")
    assert all(e in ids for e, _ in INPUTS.values()), p
    lead = ["RWFI-004", "RRTL-006", "NFG-011", "NFG-017", "NFG-014"]  # D-RS-RRTRIAGE-05c: the formula's inputs in order, X rows first
    d.at[i, "evidence_ids"] = ";".join(lead + [e for e in ids if e not in lead])
    d.at[i, "method"] = "transformation"
    d.at[i, "function"] = "pipeline.derivations.methods:computed"
    d.at[i, "args"] = json.dumps(
        {
            "inputs": INPUTS,
            "constants": {"lo": [float(lo), WHY_ENDS], "hi": [float(hi), WHY_ENDS]},
            "formula": {"low": "lo", "central": CENTRAL, "high": "hi"},
            "value_low": lo,
            "value_central": "0.1",
            "value_high": hi,
            "grade_cap": {"grade": "D", "reason": GRADE},
        },
        ensure_ascii=False,
    )
    d.at[i, "reason"] += (
        " " + TAG + f"central {a['value_central']} -> 0.10 = X / (world - D_cn), D_cn = (P - X) / s, P = NFG-011 0.30 x "
        f"NFG-017 9,500, X = RWFI-004 + RRTL-006 annualised {x:.1f} t, s = NFG-014 0.65: {share:.4f}, rounded to the "
        "nearest 0.05; cross-checks (computed here): " + CROSS + "; "
        "strict 0.6 contradicted (about 3,700 t a year implied against 642 t exported); width kept widen-only; the "
        "Jan-Sep average likely understates 2027+ (+39% and +276% YoY).]"
    )
    m = r.param_id == p
    assert m.sum() == 1, p
    r.loc[m, "note"] += " [lane RRTRIAGE, D-RS-RRTRIAGE-05: central 0.10 computed (main's ruling via debate, 226); grade D]"

i = d.index[d.param_id == "nonfab.rented.reach"][0]
a = json.loads(d.at[i, "args"])
assert a["value_high"] == "0.7"
a["value_high"] = "0.2"
a["grade_cap"] = {
    "grade": "D",
    "reason": (
        "a judgement on qualitative text (no record states the share of rented compute the bill's "
        "CHIPS lever reaches after the rule); D-HC-42's definition correction restored."
    ),
}
d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
d.at[i, "reason"] += (
    " " + TAG + "high 0.7 -> 0.2: D-HC-42 restored and D-RS-RRTRIAGE-01 (c)'s undo of this row reversed. The 0.7 came "
    "from B9b-022's 'with a rule' values; in the default the rule is drawn with rule_prob 1 and the plain CHIPS lever "
    "multiplies the post-rule residual (model/china.py, model/bchina.py), so 0.7 counted rule_reach twice. A definition "
    "correction, not a narrowing; 0.7 stays valid only under rented_rule none (recorded for after the freeze).]"
)
m = r.param_id == "nonfab.rented.reach"
assert m.sum() == 1
r.loc[m, "note"] += " [lane RRTRIAGE, D-RS-RRTRIAGE-05: high back to 0.2 (D-HC-42 restored; main's ruling via debate); grade D]"
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)
r.to_csv(PR, index=False, quoting=csv.QUOTE_ALL)
print("done")
