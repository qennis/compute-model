"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01 / -01d): gathers the effect runs (alone_*, cumulative_*, strict_*, variant_*) into RRTRIAGE_EFFECT.csv
(one row per run x side x quarter; levels too) and flags any paired median over the effect gate (q16 +-0.15, q28 +-0.3 months)."""

from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent
fr = []
for f in sorted(D.glob("*.csv")):
    if f.stem.split("_")[0] in ("alone", "cumulative", "strict", "variant"):
        fr.append(pd.read_csv(f).assign(run=f.stem))
E = pd.concat(fr, ignore_index=True)
q = pd.to_numeric(E.q, errors="coerce")
E["over_gate"] = (E.side != "level") & (((q == 16) & (E.paired_diff_p50.abs() > 0.15)) | ((q == 28) & (E.paired_diff_p50.abs() > 0.3)))
E = E[["run"] + [c for c in E.columns if c != "run"]]
E.to_csv(D / "RRTRIAGE_EFFECT.csv", index=False, float_format="%.6g")
print(E[E.over_gate][["run", "q", "side", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].to_string())
