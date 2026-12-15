"""Build the qexport test fixture's export (tests/test_grid_export_series.py::tiny, flagged path only: seed 1, N=24, the
headline combo's group) into OUT, to exercise figs.py on the real array layout. Run from the qexport worktree root."""

import sys
from pathlib import Path

sys.path.insert(0, ".")
from grid import build as b

OUT = Path(sys.argv[1])
N = 24
HEAD = "+".join(b.HEADLINE)
cfg, _t, grid, lib = b.setup()
P = b.plan(lib, cfg)
combos = [c for c in P["core"] if c["combo"] == HEAD]
texts = {k: v for k, v in b.west_texts(lib, cfg, P).items() if k == (combos[0]["retal"], b.sunset_of(cfg, combos[0]["c_A"]))}
scratch, out = OUT / "scratch", OUT / "export"
scratch.mkdir(parents=True, exist_ok=True)
b.west_job((1, N, texts, [], str(scratch), True))
b.core_job((0, combos, (1,), N, str(scratch), "qx-fixture", str(out)))
b.export_manifest(out, "qx-fixture", (1,), N, b.tree_state(), combos=(HEAD,))
print("ok", out)
