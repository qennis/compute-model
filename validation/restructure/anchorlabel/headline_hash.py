"""D-RS-AL-01: pt_headline's new arm (lead slice, M x TC, seed 1 x 1000) plus the West core levels: sha256 of every per-draw array.
Run from the worktree root: python validation/restructure/anchorlabel/headline_hash.py <out.json> (before and after; HEADLINE_BITID.csv)."""

import hashlib
import sys
import json
from pathlib import Path
import numpy as np
import yaml

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from model import batch, bseries, core, phase2, west_core
from model.p6out import LEAD, slice_cfg

cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
cfg["params_dir"] = str(ROOT / cfg["params_dir"])
c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
grid = core.make_grid(c["horizon"])
t = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
phase2._CUT_HIGH["v"] = core.ranged(t).get("scenario.cut_start_q", (0, 0, float(t.value_central["scenario.cut_start_q"])))[2]
names, X = core.sample(t, 1000, 1, *core.sampling_args(c))
P = batch.values_batch(t, names, X)
ser, _ = bseries.series(P, c, grid, [("M", "TC")])
out = {}
h = hashlib.sha256(np.ascontiguousarray(X).tobytes())
out["draws_X"] = h.hexdigest()
for k in sorted(ser[("M", "TC")]):
    v = ser[("M", "TC")][k]
    if isinstance(v, np.ndarray):
        out[f"series|{k}"] = hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
wc = west_core.simulate_batch(P, c, grid)["west_core"]
for reg in west_core.REGIONS:
    for k in sorted(wc[reg]):
        v = wc[reg][k]
        if isinstance(v, np.ndarray):
            out[f"west_core|{reg}|{k}"] = hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
s = ser[("M", "TC")]["relative_installed"]
print("relative q16 p50", float(np.median(s[:, 16])), "q28", float(np.median(s[:, 28])))
Path(sys.argv[1]).write_text(json.dumps(out, indent=0, sort_keys=True))
print(len(out), "arrays hashed")
