"""D-RS-EUNDO-01: the test change is not a weakening. The value registry (tests/test_west_core.py::_cts_a38_registry,
test_sales_rows_are_cts_a38_points) and the table-anchor gate on this branch's table and on mutants; the end-2026 US / West p50 (the
gate's own call: 2,000 draws, seed 1). Writes validation/restructure/eundo/EUNDO_MUTANTS.csv. Run from the worktree root."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import test_west_core as T  # noqa: E402

cfg0, cfg, table, grid = T.setup.__wrapped__()
base = pd.read_csv(
    io.StringIO(subprocess.check_output(["git", "show", "42e3ce37:params/west_core.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
).set_index("param")


def mut(**rows):
    """A copy of the table with the given rows' (low, central, high) values replaced (None keeps a value)."""
    t = table.copy()
    for k, v in rows.items():
        for col, x in zip(("value_low", "value_central", "value_high"), v):
            if x is not None:
                t.loc[k, col] = x
    return t


px1 = {f"west_core.sales.{y}": tuple(base.loc[f"west_core.sales.{y}", c] for c in ("value_low", "value_central", "value_high")) for y in range(2022, 2028)}
cases = [
    ("this lane (E undone)", table),
    ("(a) 42e3ce37's sales rows (PX1 level)", mut(**px1)),
    ("(b) sales.2026 17M -> 16M only", mut(**{"west_core.sales.2026": (None, "16000000.0", None)})),
    ("(c) sales.2027 central 4.7e7 -> 2.72e7", mut(**{"west_core.sales.2027": (None, "27200000.0", None)})),
    ("(d) us_share central 0.75 -> 0.7", mut(**{"west_core.us_share": (None, "0.7", None)})),
]
out = []
for label, t in cases:
    bad = T._cts_a38_registry(t)
    d, P = T._gate_draws(t, cfg, grid)
    ok, rows = T._end2026_gate(d, P, t)
    p50 = {r: float(np.median(d[r]["installed_end2026"] / P["west_core.h100e_per_b300e"])) for r in ("us", "west")}
    out.append(
        {
            "case": label,
            "registry_test": "FAIL" if bad else "PASS",
            "registry_failures": "; ".join(map(str, bad)),
            "table_gate": "PASS" if ok else "FAIL",
            "gate_rows": "; ".join(map(str, rows)),
            "us_end2026_p50_B300e": round(p50["us"]),
            "west_end2026_p50_B300e": round(p50["west"]),
        }
    )
    print(out[-1])
pd.DataFrame(out).to_csv(ROOT / "validation/restructure/eundo/EUNDO_MUTANTS.csv", index=False)
