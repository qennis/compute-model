"""china_econ's own parameter rows (params_china_econ/, generated from evidence/tables/derivations.csv; the core never reads them)
and their draws on the shared draw index (SPEC_v1 section 2): model.core.sample with the run's seed and n, one stream per row keyed
by its name, so draw i is the core's draw i and adding a row here moves no other row's draws."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARAMS_DIR = ROOT / "params_china_econ"


def table(params_dir=PARAMS_DIR):
    """The china_econ parameter table (model.core.load_params on params_china_econ/)."""
    from model.core import load_params

    return load_params(params_dir)


def draws(n, seed, dist="pert", params_dir=PARAMS_DIR, rows=None):
    """(DataFrame n x rows) of econ.cn.* draws; fixed rows (no range) at their central value."""
    from model.core import ranged, sample

    t = table(params_dir)
    names, X = sample(t, n, seed, dist, rows=rows)
    out = pd.DataFrame(X, columns=names)
    for name in t.index:
        if name not in ranged(t):
            out[name] = float(t.value_central[name])
    return out
