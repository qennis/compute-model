"""Writes validation/restructure/px/CTS_INDEPENDENCE_px3.csv (lane PX3, D-RS-PX3-01): one row per assigned param, from the per-group
files research/PX3/indep_svc.csv, indep_nonfab.csv, indep_rest.csv; a param not yet in any is written with status 'open'.
Run from the repository root: python research/PX3/make_independence.py <rows.csv (the lane's 66 rows of CTS_IFP_DEPENDENT_ROWS.csv)>"""
import sys
from pathlib import Path

import pandas as pd

COLS = ["param_id", "who", "status", "our_low", "our_central", "our_high", "cts_ifp_value", "old_low", "old_central", "old_high",
        "primary_evidence_ids", "method", "diff_and_why", "grade_before", "grade_after", "basis", "cts_ifp_sets"]
ROOT = Path(__file__).resolve().parents[2]
lane = pd.read_csv(sys.argv[1])
parts = [pd.read_csv(f) for f in sorted((ROOT / "research/PX3").glob("indep_*.csv"))]
done = pd.concat(parts)[COLS].drop_duplicates("param_id", keep="last") if parts else pd.DataFrame(columns=COLS)
miss = lane[~lane.param_id.isin(done.param_id)]
openrows = pd.DataFrame({"param_id": miss.param_id, "who": miss.who, "status": "open", "grade_before": miss.grade,
                         "grade_after": miss.grade, "diff_and_why": "not yet reached"})
out = pd.concat([done, openrows])[COLS]
out["_o"] = out.param_id.map({p: i for i, p in enumerate(lane.param_id)})
out.sort_values("_o").drop(columns="_o").to_csv(ROOT / "validation/restructure/px/CTS_INDEPENDENCE_px3.csv", index=False)
print(out.status.value_counts().to_string())
