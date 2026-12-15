"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-06; checks FB-RR-01, -03): the six WF6 derivations' kept low / high move from named constants used as
formula ends to computed()'s declared kept_ends (citing D-RS-RRTRIAGE-05, which kept them widen-only), so the formula holds only
the computed central; and they cite RRTL-006-u1 (RRTL-006 with its unit, ingested from claims_rrtri_u.csv) in place of RRTL-006.
Values unchanged. Run once from the repository root after the ingest; then python -m pipeline.derivations.generate --write.
"""

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
d = pd.read_csv(DER, dtype=str, keep_default_na=False)
for p in ["west.wf6.china_share"] + [f"rc.share.wf6.{k}" for k in ("us", "jp", "nl", "kr", "tw")]:
    i = d.index[d.param_id == p][0]
    a = json.loads(d.at[i, "args"])
    lo, hi = a["constants"].pop("lo"), a["constants"].pop("hi")
    if not a["constants"]:
        del a["constants"]
    assert a["formula"].pop("low") == "lo" and a["formula"].pop("high") == "hi", p
    a["kept_ends"] = {"low": [lo[0], lo[1], "D-RS-RRTRIAGE-05"], "high": [hi[0], hi[1], "D-RS-RRTRIAGE-05"]}
    a["inputs"] = {k: (["RRTL-006-u1", x] if e == "RRTL-006" else [e, x]) for k, (e, x) in a["inputs"].items()}
    d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
    d.at[i, "evidence_ids"] = ";".join("RRTL-006-u1" if e == "RRTL-006" else e for e in d.at[i, "evidence_ids"].split(";"))
    d.at[i, "reason"] += (
        " [lane RRTRIAGE, D-RS-RRTRIAGE-06: the kept low and high are declared kept_ends (D-RS-RRTRIAGE-05), not "
        "formula ends; RRTL-006 cited through RRTL-006-u1, its unit set (tonnes); values unchanged.]"
    )
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)
print("done")
