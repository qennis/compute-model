"""Triage of the flagged in-force rows: re-test of the triaged rows with pipeline.derivations.basis on the current tables (D-RS-RRTRIAGE-01).
For each row: the pre-change values (the before of the flagged step), the values now, and apply_rederive._rule_a with basis grades
(the label LABEL_A_WIDEN means nothing narrows or moves relative to the pre-change values). Writes RRTRIAGE_RETEST.csv."""

import json
from pathlib import Path

import pandas as pd

from pipeline.derivations import basis
from pipeline.derivations.apply_rederive import _rule_a

ROOT = Path(__file__).resolve().parents[3]
T = ROOT / "evidence/tables"
E = pd.read_csv(T / "evidence.csv", dtype=str, keep_default_na=False, usecols=lambda k: k in basis.COLUMNS)
D = pd.read_csv(T / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
R = pd.read_csv(ROOT / "validation/restructure/rrtriage/RRTRIAGE_ROWS.csv", dtype=str, keep_default_na=False)
PRE = {
    "west_core.sales.2022": "|250000|",
    "west_core.sales.2023": "|590000|",
    "west_core.sales.2024": "|2.2e+06|",
    "west_core.sales.2025": "|6.3e+06|",
    "west_core.sales.2026": "|1.7e+07|",
    "west_core.sales.2027": "|4.7e+07|",
    "nonfab.rented.rule_enact_q": "0|2|4",
    "nonfab.rented.cut_lag_q": "2|4|8",
}  # the before of the first flagged step
out = []
for r in R.itertuples():
    pre = PRE.get(r.param, None if r.branch.startswith("c") else r.before)  # (c) undos: no rule-(a) test (D-RS-RRTRIAGE-01d)
    a = json.loads(D.at[r.param, "args"] or "{}")
    now = "|".join(str(a.get(k, "")) for k in ("value_low", "value_central", "value_high"))
    ids = [x for x in D.at[r.param, "evidence_ids"].split(";") if x]
    recs = basis.assess(r.param, ids, E, None, D.at[r.param, "function"], a)
    g, s = basis.grades_and_sources(recs)
    if pre is None:  # (c) undos: compare with the before of the flagged step's parent, recorded in the why text
        verdict = "see before/after: the undo restores the pre-change central and the union of the ranges"
    else:
        verdict = _rule_a(tuple(pre.split("|")), tuple(now.split("|")), list(g), g, s)
    out.append(
        dict(
            param=r.param,
            branch=r.branch,
            pre_change=pre or "",
            now=now,
            counted=";".join(f"{k}={v}" for k, v in basis.counted(recs).items()),
            rule_a_basis=verdict,
        )
    )
pd.DataFrame(out).to_csv(ROOT / "validation/restructure/rrtriage/RRTRIAGE_RETEST.csv", index=False)
print(pd.DataFrame(out)[["param", "branch", "counted", "rule_a_basis"]].to_string(max_colwidth=70))
