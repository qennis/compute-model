"""D-RS-EUNDO-01: ruling 0b, the E undo re-applied on integration 42e3ce37.

- west_core.sales.2022-2026: method, function, evidence_ids and args from restructure/rrtriage 3c2ba30b (= the rows before PX1,
  5c2eb5fc^: CTS Table A38's points); reason kept, this entry's tag appended.
- west_core.sales.2027: the current row (its PX1 low formula and inputs as integration has them) with cts27 = USC1-CTS-015-g1 47M as
  central and high (as make_rrtriage_04.py did, D-RS-RRTRIAGE-04).
- parameter_rows notes of the six rows: the tag appended.
Run once from the worktree root, then python -m pipeline.derivations.generate --write.
"""

import csv
import io
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = ROOT / "evidence/tables/derivations.csv"
PR = ROOT / "evidence/tables/parameter_rows.csv"
SRC = "3c2ba30b"  # restructure/rrtriage, E applied (D-RS-RRTRIAGE-04)
TAG = (
    "[lane EUNDO, D-RS-EUNDO-01, 2026-12-07: Quinn's ruling 0b (\"b) yes\"): E undone, PX1's level (no second unit source) back "
    "to {x}; rows as on restructure/rrtriage (D-RS-RRTRIAGE-04)]"
)
X26 = "CTS Table A38's point, grade C"
X27 = "the union of old and new: low PX1's computed 2.13e7, central and high CTS's 47M (USC1-CTS-015-g1), grade C"

d = pd.read_csv(DER, dtype=str, keep_default_na=False)
src = pd.read_csv(
    io.StringIO(subprocess.check_output(["git", "show", f"{SRC}:evidence/tables/derivations.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
).set_index("param_id")


def idx(p):
    """Row index of a parameter in the derivations table (exactly one)."""
    i = d.index[d.param_id == p]
    assert len(i) == 1, p
    return i[0]


for y in range(2022, 2027):
    p = f"west_core.sales.{y}"
    i = idx(p)
    for c in ("method", "function", "evidence_ids", "args"):
        d.at[i, c] = src.loc[p, c]
    d.at[i, "reason"] += " " + TAG.format(x=X26)

i = idx("west_core.sales.2027")
a = json.loads(d.at[i, "args"])
assert "cts27" not in a["inputs"]
a["inputs"]["cts27"] = ["USC1-CTS-015-g1", 47000000]
a["formula"]["central"] = "cts27"
a["formula"]["high"] = "cts27"
a["value_central"], a["value_high"] = "4.7e+07", "4.7e+07"
d.at[i, "args"] = json.dumps(a, ensure_ascii=False)
d.at[i, "evidence_ids"] += ";USC1-CTS-015-g1"
d.at[i, "reason"] += " " + TAG.format(x=X27)
d.to_csv(DER, index=False, quoting=csv.QUOTE_ALL)

r = pd.read_csv(PR, dtype=str, keep_default_na=False)
for y in range(2022, 2028):
    m = r.param_id == f"west_core.sales.{y}"
    assert m.sum() == 1, y
    r.loc[m, "note"] = r.loc[m, "note"] + " " + TAG.format(x=X26 if y < 2027 else X27)
r.to_csv(PR, index=False, quoting=csv.QUOTE_ALL)
print("done")
