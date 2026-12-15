"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-04): the end-2026 gate as a reported diagnostic for E, recomputed in code.

Both arms on the same draws (2,000, seed 1: the test's own call, tests/test_west_core.py::_gate_draws): PX1 (integration's
west_core.sales rows, e4667032) and the undo (the working tree's rows). Each arm's end-2026 US / West p50 against the D-RS-RRTRIAGE-03
units anchor, its floor reading (check RT-R3-02, 13.63M US) and CTS's 16M / 18M; and the undo's change in the West end-2026 stock.
Writes E_GATE_DIAGNOSTIC.csv. Usage (repository root): python validation/restructure/rrtriage/e_diagnostic.py
"""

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

FLOOR_US_RT_R3_02 = 13_630_000  # check RT-R3-02: the units anchor read as a floor (moved here from the test, D-RS-RRTRIAGE-06)

import yaml  # noqa: E402
from model import west_core  # noqa: E402
from model.core import apply_overrides, load_params, make_grid  # noqa: E402
from model.scenarios import variant_cfg  # noqa: E402

toy = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
cfg0 = variant_cfg(toy, "west_core_buildout")
cfg0["params_dir"] = str(ROOT / cfg0["params_dir"])
cfg = west_core.config(cfg0)
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
grid = make_grid(cfg["horizon"])

px1 = pd.read_csv(
    io.StringIO(subprocess.check_output(["git", "show", "restructure/integration:params/west_core.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
).set_index("param")
arms = {"undo": table.copy(), "px1": table.copy()}
for k in px1.index:
    if k.startswith("west_core.sales.") and k != "west_core.sales_scale":
        arms["px1"].loc[k, ["value_low", "value_central", "value_high"]] = px1.loc[k, ["value_low", "value_central", "value_high"]].tolist()
assert not arms["px1"].equals(arms["undo"])
floor = {"us": FLOOR_US_RT_R3_02, "west": FLOOR_US_RT_R3_02 * (T.FROZEN_US_SHARE + T.FROZEN_ALLIES_SHARE) / T.FROZEN_US_SHARE}
cts = {"us": 16e6, "west": 18e6}
rows, med = [], {}
for arm, t in arms.items():
    d, P = T._gate_draws(t, cfg, grid)
    for r in ("us", "west"):
        b = d[r]["installed_end2026"] / P["west_core.h100e_per_b300e"]
        p10, p50, p90 = np.percentile(b, [10, 50, 90])
        med[(arm, r)] = b
        for name, a in (
            ("units_anchor_D-RS-RRTRIAGE-03", T._frozen_anchor(r)),
            ("floor_reading_RT-R3-02", floor[r]),
            ("CTS_USC1-CTS-001/-004", cts[r]),
            ("table_anchor", T._end2026_anchor(t, r)),
        ):
            rows.append(
                dict(
                    arm=arm,
                    region=r,
                    anchor=name,
                    anchor_b300e=round(a),
                    p10=round(p10),
                    p50=round(p50),
                    p90=round(p90),
                    p50_vs_anchor=p50 / a - 1,
                    old_bar_pass=bool(abs(p50 / a - 1) < 0.15 and p10 < a < p90),
                )
            )
for r in ("us", "west"):
    rel = med[("undo", r)] / med[("px1", r)] - 1
    rows.append(
        dict(
            arm="undo_vs_px1",
            region=r,
            anchor="paired change in end-2026 stock",
            p50_vs_anchor=float(np.median(rel)),
            p50=round(np.median(med[("undo", r)])),
            p10=round(np.median(med[("px1", r)])),
        )
    )
out = pd.DataFrame(rows).assign(draws=2000, seed=1)
out.to_csv(ROOT / "validation/restructure/rrtriage/E_GATE_DIAGNOSTIC.csv", index=False, float_format="%.6g")
print(out.to_string())
