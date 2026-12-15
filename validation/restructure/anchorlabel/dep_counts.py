"""D-RS-AL-01, -01b: GRID dependency lists before / after per West-core row, recomputed by grid.cts_dep.annotate on the frozen
grid/GRID.csv (not rewritten). Run from the worktree root:
  python validation/restructure/anchorlabel/dep_counts.py validation/restructure/anchorlabel/GRID_DEP_COUNTS.csv"""

import fnmatch
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path.cwd()))
from grid import cts_dep  # noqa: E402

man = json.load(open("grid/GRID_MANIFEST.json"))
m = man["cts_dependent"]["paths"]
paths = {p: (v["path"], v["reason"]) for p, v in m.items()}
kinds = {p: v["kind"] for p, v in m.items()}
df = pd.read_csv("grid/GRID.csv", low_memory=False, usecols=["combo", "side", "axis", "line", "status", "cts_dependent_params"])
stored = df.cts_dependent_params.fillna("")
old = cts_dep.annotate(df, paths, kinds).cts_dependent_params
assert (old == stored).all(), "the rule before does not reproduce the stored lists"
new = cts_dep.annotate(df, paths, kinds, power_mode="anchored").cts_dependent_params
sb, sa = stored.map(lambda x: set(filter(None, x.split(";")))), new.map(lambda x: set(filter(None, x.split(";"))))
pats = (cts_dep.GW0_ROW, cts_dep.KW_ROWS) + cts_dep.NO_CELL_ROWS + cts_dep.STOCK_ROWS
rows = []
for name in sorted(set(m) | {cts_dep.KW_ROWS}):
    if not any(fnmatch.fnmatchcase(name, x) for x in pats) and name != cts_dep.KW_ROWS:
        continue
    f = (lambda s: any(fnmatch.fnmatchcase(p, name) for p in s)) if "*" in name else (lambda s: name in s)
    b, a = sb.map(f), sa.map(f)
    kept = df[a].groupby(["side", "axis", "line"]).size()
    rows.append(
        dict(
            row=name,
            cells_listing_before=int(b.sum()),
            cells_listing_after=int(a.sum()),
            cells_losing=int((b & ~a).sum()),
            cells_gaining=int((a & ~b).sum()),
            kept_on=";".join(f"{s}|{x}|{ln}" for s, x, ln in kept.index),
        )
    )
ruled = {r["row"] for r in rows}
other = int(sum(len((x - y) - ruled) + len((y - x) - ruled) for x, y in zip(sb, sa)))
rows.append(dict(row="any other row", cells_listing_before=None, cells_listing_after=None, cells_losing=other, cells_gaining=0, kept_on=""))
dep_b, dep_a = int((stored != "").sum()), int((new != "").sum())
rows.append(dict(row="cts_dependent (any row)", cells_listing_before=dep_b, cells_listing_after=dep_a, cells_losing=dep_b - dep_a, cells_gaining=0, kept_on=""))
out = pd.DataFrame(rows).assign(grid_run=man["run_id"], cells=len(df), power_mode="anchored", decision="D-RS-AL-01, D-RS-AL-01b")
out.to_csv(sys.argv[1], index=False)
print(out.drop(columns=["grid_run", "decision"]).to_string(index=False))
