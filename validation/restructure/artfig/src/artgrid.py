"""Shared reader for the GRID figures (build 1857fdc1, run grid-20261209-1857fdc1). No model runs.

Two sources, both read-only:
  * GRID.csv at integration d4c87443 (~/match_wt/integration/grid/GRID.csv): per-cell p05 / p50 / p95 over 10,000 runs.
  * the per-draw export ~/match_data/qexport/grid-20261209-1857fdc1[-realloc]/<combo>/s<1..5>.npz (manifest.json; D-RS-QX-01):
    China installed H100e by quarter, baseline and shocked, per draw (seeds 1-5 x 2,000).
Calendar-date delays (end-2028, end-2030) are computed per draw from the export with the model's own lag function
(model.phase2.lag, identical in this checkout and the integration worktree; checked in code) on the configured lag basis (falls_out):
months by which China's shocked installed stock trails its own baseline at that date. China alone; stock_def fu (the
frontier-usable stock, the export's default: manifest china_sources.stock_def). The grid's own months cells are at q<k> quarters
after each run's cut, which is a drawn date, so they are not calendar dates; check_against_grid() confirms the per-draw method
reproduces the grid's q16 cell from the same export.
"""

from __future__ import annotations

import json
import os as _os
from pathlib import Path

import numpy as np

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
import sys as _sys  # noqa: E402

_sys.path.append(str(REPO))  # the repo root, for pipeline.paths
from pipeline.paths import data_dir  # noqa: E402

INTEG = Path(_os.environ["MATCH_ARTFIG_INTEG"]) if _os.environ.get("MATCH_ARTFIG_INTEG") else REPO  # the release tree (D-RS-RELCLEAN-03)
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import packenv  # noqa: E402  (the one place for the run identity: MATCH_BUILD, MATCH_GRID_RUN, MATCH_QEXPORT, MATCH_GRID_CSV)
import stockdef  # noqa: E402  (the headline stock definition's wording)

GRID_CSV = packenv.GRID_CSV  # the final GRID (MATCH_GRID_CSV overrides)

BUILD = packenv.BUILD  # the model build; MATCH_BUILD overrides it (one switch, shared with build_pack.py)
RUN = packenv.GRID_RUN  # default grid-20261209-<BUILD>; MATCH_GRID_RUN overrides
QX = packenv.QEXPORT  # MATCH_QEXPORT overrides (tools/reproduce.sh sets it)
QXR = Path(f"{QX}-realloc")  # from build cc616859 on, the realloc states are in QX (load() looks there first)
if not QXR.exists():
    QXR = QX
SEEDS = (1, 2, 3, 4, 5)
# China level step s = END of label s - 1; step 0 = end-2026Q4, step 8 = end-2028Q4, step 16 = end-2030Q4
STEP = {"2026": 0, "2027": 4, "2028": 8, "2029": 12, "2030": 16}
# West arrays: index j = label j (2027Q1..2030Q4), END of quarter
WSTEP = {"2027": 3, "2028": 7, "2029": 11, "2030": 15}


def _lag():
    import inspect
    import sys

    sys.path.insert(0, str(REPO))
    from model import phase2

    src = inspect.getsource(phase2.lag) + inspect.getsource(phase2.falls_out)
    other = (INTEG / "model/phase2.py").read_text()
    assert inspect.getsource(phase2.lag) in other and inspect.getsource(phase2.falls_out) in other, (
        f"lag differs from integration ({BUILD}): merge integration into restructure/artfig first"
    )
    return phase2.lag, src


def lag_basis():
    """The configured lag basis (configs/toy.yaml model.lag_basis; 'level' if unset)."""
    import yaml

    return yaml.safe_load((INTEG / "configs/toy.yaml").read_text())["model"].get("lag_basis", "level")


def load(combo: str, keys=None) -> dict:
    """Per-draw arrays of one combo, seeds 1-5 concatenated in seed order (QX first, then the realloc export)."""
    root = QX if (QX / combo).exists() else QXR
    zs = [np.load(root / combo / f"s{s}.npz") for s in SEEDS]
    ks = keys or zs[0].files
    return {k: np.concatenate([z[k] for z in zs]) for k in ks}


def us_key(combo: str, key: str) -> str:
    """D-PILZ-MERGE-MIRROR-01 (model.us_stock_mirror): the US comparison series of an export key us_installed_<x>: its mirrored twin
    us_installed_mirror_<x> (the US on China's stock definition) when the export holds it, else the key itself (an export made with
    the flag off: the all-chips US, the published basis)."""
    root = QX if (QX / combo).exists() else QXR
    twin = key.replace("us_installed_", "us_installed_mirror_", 1)
    return twin if twin in np.load(root / combo / f"s{SEEDS[0]}.npz").files else key


def manifest(realloc=False):
    """The export's manifest.json (the realloc export's if `realloc`)."""
    return json.loads(((QXR if realloc else QX) / "manifest.json").read_text())


def delay_months(shocked: np.ndarray, baseline: np.ndarray, steps) -> np.ndarray:
    """Per-draw months by which `shocked` trails `baseline` at each step in `steps` -> (draws, len(steps))."""
    lag, _ = _lag()
    b = lag_basis()
    out = np.empty((shocked.shape[0], len(steps)))
    for i in range(shocked.shape[0]):
        d, _ = lag(shocked[i], baseline[i], b)
        out[i] = 3.0 * d[list(steps)]
    return out


_GQ: dict = {}


def check_against_grid(combo: str, z=None) -> int:
    """The export's per-draw delay_china_installed read at each draw's cut + h quarters (step cut + h) has the GRID's own
    q<h> quantiles (p05 / p50 / p95, to 1e-9), h = 4 and 8 (every draw's cut + 8 is on or before end-2030 for cuts 2027Q1-2028Q2).
    LAGFIX-06: this replaces the earlier check (re-running model.phase2.lag on the export's 17 levels): under lagfix06 the
    lookup reads the whole quarterly path (g_avg, the pause cap), so the 17-quarter window no longer reproduces the model's own
    delay in early quarters of some draws; the export's value is the model's. Returns the number of cells checked."""
    import pandas as pd

    if "g" not in _GQ:
        cols = ["combo", "side", "axis", "level", "line", "horizon", "p05", "p50", "p95"]
        g = pd.read_csv(GRID_CSV, usecols=cols, low_memory=False)
        _GQ["g"] = g[(g.side == "china") & (g.axis == "months") & (g.level == "diff") & (g.line == "delay_installed") & g.horizon.isin(["q4", "q8"])].copy()
    g = _GQ["g"]
    z = z if z is not None else load(combo, ["delay_china_installed", "cut"])
    e, c = z["delay_china_installed"], z["cut"].astype(int)
    n = 0
    for h in (4, 8):
        r = g[(g.combo == combo) & (g.horizon == f"q{h}")]
        if not len(r):
            continue
        v = e[np.arange(len(c)), c + h]
        assert np.allclose(np.percentile(v, (5, 50, 95)), r[["p05", "p50", "p95"]].to_numpy(float)[0], atol=1e-9), (combo, h)
        n += 1
    return n


def china_delay(combo: str, years=("2028", "2030"), check=True) -> dict:
    """China's delay (months, China alone, frontier-usable installed stock) at end-<year>: the export's own per-draw
    delay_china_installed at step s (s = 8: end-2028Q4; 16: end-2030Q4; NaN only before a draw's cut, i.e. no delay yet).
    check: the export ties to the GRID's q4 / q8 cells (check_against_grid)."""
    z = load(combo, ["delay_china_installed", "cut"])
    out = {}
    for y in years:
        e = z["delay_china_installed"][:, STEP[y]]
        out[y] = np.nan_to_num(e, nan=0.0)
    if check:
        assert check_against_grid(combo, z) == 2, f"{combo}: no GRID q4 / q8 cells to check against"
    return out


def china_delay_path(combo: str) -> np.ndarray:
    """(draws, 17) China delay by step (end-2026Q4 .. end-2030Q4); 0 before each draw's cut."""
    return np.nan_to_num(load(combo, ["delay_china_installed"])["delay_china_installed"], nan=0.0)


def west_delay(combo: str, years=("2028", "2030")) -> dict:
    """West's own delay (months) at end-<year>: delay_west_installed at index s = label of <year>Q4 (end of quarter)."""
    z = load(combo, ["delay_west_installed"])
    return {y: np.nan_to_num(z["delay_west_installed"][:, WSTEP[y]], nan=0.0) for y in years}


def grid():
    """GRID.csv as a DataFrame."""
    import pandas as pd

    return pd.read_csv(GRID_CSV, low_memory=False)


def cell(g, combo, line="delay_installed", horizon="q16", side="china", axis="months", level="diff"):
    """The GRID row for one combo / line / horizon / side / axis / level, or None."""
    r = g[(g.combo == combo) & (g.side == side) & (g.axis == axis) & (g.line == line) & (g.horizon == horizon) & (g.level == level)]
    return r.iloc[0] if len(r) else None


def q(a):
    """5th / 25th / 50th / 75th / 95th percentiles of a per-draw array."""
    return np.percentile(a, (5, 25, 50, 75, 95))
