"""QA-A3 Q3: share of China's non-AI fab output the cut takes at cut+8q (rest_loss_cut), realloc none, R0, China only, as fill_a2.run_realloc."""

import sys
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # this checkout's rgnum/src (was the cutstart worktree's copy; D-RS-RELCLEAN-02)
import pipeline.paths  # noqa: E402,F401  (the repo root on the path; data_dir via rgids)

from rgids import GRID_RUN, QEXPORT, RGNUM_OUT  # noqa: E402,F401  (packenv run identity; MATCH_RGNUM_OUT, MATCH_QEXPORT, MATCH_GRID_RUN)

QA3 = RGNUM_OUT / "qa3"  # outputs (D-RS-RELCLEAN-02: pipeline.paths); default <data_dir>/rgnum_bb59b233/qa3
import a23_a27_states as st
from model import bseries

gb, cfg0, table, grid, lib = st.setup()
H = 8
N = 2000
out = {}
cases = [
    ("pkg_cbc_drawn", "ndaa_fy27_final", None),
    ("m10323_cbc_drawn", "match_ndaa10323", None),
    ("m10323_cbc_central05", "match_ndaa10323", 0.5),
    ("m10323_cbc_1", "match_ndaa10323", 1.0),
    ("m10323_cbc_01", "match_ndaa10323", 0.1),
    ("svcpod", "match_ndaa10323_svcpod", None),
]
for tag, pol, pin in cases:
    vals = []
    for seed in (1, 2, 3, 4, 5):
        P = gb.batch_P(table, cfg0, seed, N)
        if pin is not None:
            P = dict(P, **{"ndaa10323.service_denial": np.full(N, pin)})
        c_A, cfg = st.state_inputs(gb, lib, cfg0, pol, "realloc_none", None, None)
        ref = f"{pol}+realloc_none"
        cfg_s = dict(cfg, phase2={"headline": ref, "allied": {ref: c_A}, "retaliation": {"R0": {}}, "report": {"grid": [[ref, "R0"]]}})
        ser, _ = bseries.series(P, cfg_s, grid, [(ref, "R0")])
        z = ser[(ref, "R0")]
        vals.append(np.asarray(z["rest_loss_cut"], float)[:, H])
    v = np.concatenate(vals)
    out[tag] = v
    print(tag, np.round(np.quantile(v, [0.05, 0.25, 0.5, 0.75, 0.95]), 3), flush=True)
pd.DataFrame(out).to_csv(str(QA3 / "q3_draws.csv"), index=False)
