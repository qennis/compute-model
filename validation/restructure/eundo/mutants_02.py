"""D-RS-EUNDO-02 (review finding FB-EU-03): cn_sales / allies_share mutants against (a) the new value registry and table gate at
HEAD, and (b) the old frozen half as at 42e3ce37 (its tests/test_west_core.py from git, on 42e3ce37's sales rows), to measure the old
half's detection threshold on cn_sales alone. The gate's own call (2,000 draws, seed 1). Writes EUNDO_MUTANTS_02.csv."""

import importlib.util
import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import test_west_core as T  # noqa: E402

from pipeline.paths import data_dir  # noqa: E402

SCR = data_dir() / "scratch_eundo"
SCR.mkdir(parents=True, exist_ok=True)
(SCR / "old_test_west_core.py").write_bytes(subprocess.check_output(["git", "show", "42e3ce37:tests/test_west_core.py"], cwd=ROOT))
spec = importlib.util.spec_from_file_location("old_wc", SCR / "old_test_west_core.py")
O = importlib.util.module_from_spec(spec)
spec.loader.exec_module(O)
O.ROOT = ROOT
cfg0, cfg, table, grid = T.setup.__wrapped__()
base = pd.read_csv(
    io.StringIO(subprocess.check_output(["git", "show", "42e3ce37:params/west_core.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
).set_index("param")
old_table = table.copy()
for y in range(2022, 2028):
    for c in ("value_low", "value_central", "value_high"):
        old_table.loc[f"west_core.sales.{y}", c] = base.loc[f"west_core.sales.{y}", c]


def cn_times(t, f):
    """A copy of the table with the cn_sales rows 2022-2026 scaled by f."""
    t = t.copy()
    for y in range(2022, 2027):
        for c in ("value_low", "value_central", "value_high"):
            if str(t.loc[f"west_core.cn_sales.{y}", c]) != "":
                t.loc[f"west_core.cn_sales.{y}", c] = repr(float(t.loc[f"west_core.cn_sales.{y}", c]) * f)
    return t


def allies(t, v):
    """A copy of the table with west_core.allies_share's central set to v."""
    t = t.copy()
    t.loc["west_core.allies_share", "value_central"] = v
    return t


out = []
cases = (
    [("cn x1 (none)", lambda t: t)]
    + [(f"cn_sales.2022-2026 x{f}", (lambda f: lambda t: cn_times(t, f))(f)) for f in (2, 3, 4, 5, 6, 8, 10)]
    + [("allies_share 0.097 -> 0.11", lambda t: allies(t, "0.11")), ("allies_share 0.097 -> 0.15", lambda t: allies(t, "0.15"))]
)
for label, m in cases:
    tn, to = m(table), m(old_table)
    bad = T._cts_a38_registry(tn)
    d, P = T._gate_draws(tn, cfg, grid)
    ok_new, rows_new = T._end2026_gate(d, P, tn)
    d0, P0 = O._gate_draws(to, cfg, grid)
    ok_old, rows_old = O._end2026_gate(d0, P0, to)
    fr = [r for r in rows_old if r[1] == "frozen"]
    out.append(
        {
            "mutant": label,
            "new_registry": "FAIL" if bad else "PASS",
            "new_registry_failures": "; ".join(map(str, bad)),
            "new_table_gate": "PASS" if ok_new else "FAIL",
            "old_gate_at_42e3ce37": "PASS" if ok_old else "FAIL",
            "old_frozen_rows": "; ".join(map(str, fr)),
            "old_frozen_us_p50_over_anchor": round(fr[0][4] / fr[0][2] - 1, 4),
            "old_frozen_west_p50_over_anchor": round(fr[1][4] / fr[1][2] - 1, 4),
        }
    )
    print({k: v for k, v in out[-1].items() if k != "new_registry_failures"}, flush=True)
pd.DataFrame(out).to_csv(ROOT / "validation/restructure/eundo/EUNDO_MUTANTS_02.csv", index=False)
