"""One switch for the CTS pack's model build, inputs and output folders (PILZ-MERGE prep, 18 Dec 2026: no hard-coded dates).

Environment (names shared with validation/restructure/artfig/src/packenv.py; defaults reproduce the 9 Dec pack scripts):
  MATCH_BUILD          model build (sha8)                                   default 1857fdc1 (this module's old default)
  MATCH_GRID_DATE      YYYYMMDD of the run id                               default 20261209
  MATCH_GRID_RUN       grid run id                                          default grid-<GRID_DATE>-<BUILD>
  MATCH_QEXPORT        canonical per-run export                             default <data_dir>/qexport/<RUN>
  MATCH_QEXPORT_ALL    all-chips export (stock_def all)                     default <MATCH_QEXPORT>-all
  MATCH_GRID_CSV       GRID.csv                                             default <repo>/grid/GRID.csv
  MATCH_FIGSG_WORK     figsg inputs (CTS_POINTS.csv, HISTORY.csv, pages.py, theme/, gapwhy/)
                                                                            default <repo>/validation/pilz/merge_cts/figsg_inputs
  MATCH_CTS_PACK_DIR   the pack being written / checked                     default <release_dir>/cts_pack, but only for the
                       9 Dec identity: with any other MATCH_GRID_DATE / MATCH_BUILD it must be set (pack_dir() stops otherwise), and
                       a *_2026-12-09 folder is refused for a new identity
  MATCH_FIGSG_OUT      figure scratch folder                                default <release_dir>/work/figsg/out1857 (old identity),
                                                                            else <data_dir>/figsg_out/<RUN>
  MATCH_RUN9           G9a / G9b retaliation grid part                      default a2-rv2-floor002-lfp237-05c8907d14ad
  MATCH_GRID_TAG       commit label of GRID.csv in captions / sources       default d4c87443 (integration commit of the 9 Dec grid)
  MATCH_NAMED_STATES   release results/named_states.csv                    default <release_dir>/chinatalk-compute-model/results/...
From cc616859 on, the realloc states live in the main export (one pass), so RDIR = CANON when that export holds them."""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.append(str(REPO))  # the repo root, for pipeline.paths
from pipeline.paths import data_dir, release_dir  # noqa: E402

OLD_BUILD, OLD_DATE = "1857fdc1", "20261209"


def _env(name: str, default: str) -> str:
    v = os.environ.get(name)
    return v if v else default


BUILD = _env("MATCH_BUILD", OLD_BUILD)
DATE = _env("MATCH_GRID_DATE", OLD_DATE)
RUN = _env("MATCH_GRID_RUN", f"grid-{DATE}-{BUILD}")
Q = data_dir() / "qexport"
CANON = Path(_env("MATCH_QEXPORT", str(Q / RUN))).expanduser()
ALLX = Path(_env("MATCH_QEXPORT_ALL", str(CANON.parent / f"{CANON.name}-all"))).expanduser()
_R = CANON.parent / f"{CANON.name}-realloc"
RDIR = _R if _R.exists() else CANON
RRUN = RDIR.name
GRID = Path(_env("MATCH_GRID_CSV", str(REPO / "grid/GRID.csv"))).expanduser()
WORK = Path(_env("MATCH_FIGSG_WORK", str(REPO / "validation/pilz/merge_cts/figsg_inputs"))).expanduser()
THEME = WORK / "theme"
GAPWHY = WORK / "gapwhy"
RUN9 = _env("MATCH_RUN9", "a2-rv2-floor002-lfp237-05c8907d14ad")
GRID_TAG = _env("MATCH_GRID_TAG", "d4c87443")
NAMED = Path(_env("MATCH_NAMED_STATES", str(release_dir() / "chinatalk-compute-model/results/named_states.csv"))).expanduser()
OLD_IDENTITY = DATE == OLD_DATE and BUILD in (OLD_BUILD, "cc616859") and "MATCH_GRID_RUN" not in os.environ
if not OLD_IDENTITY and not os.environ.get("MATCH_GRID_TAG"):
    GRID_TAG = os.environ.get("MATCH_GRID_COMMIT") or BUILD  # a new run never inherits the 9 Dec grid's commit label
OUTDIR = Path(
    _env("MATCH_FIGSG_OUT", str(release_dir() / "work/figsg/out1857" if OLD_IDENTITY else data_dir() / "figsg_out" / RUN))
).expanduser()


def pack_dir() -> Path:
    """The CTS pack folder (figures/, supporting/, headline.csv, numbers_check.csv ...)."""
    v = os.environ.get("MATCH_CTS_PACK_DIR")
    if not v:
        if not OLD_IDENTITY:
            raise SystemExit(f"run {RUN} is not the 9 Dec pack's: set MATCH_CTS_PACK_DIR (e.g. $MATCH_COMMS_DIR/outbox/cts_pack_<date>)")
        return release_dir() / "cts_pack"
    p = Path(v).expanduser()
    if not OLD_IDENTITY and "2026-12-09" in p.name:
        raise SystemExit(f"MATCH_CTS_PACK_DIR={p} is the 9 Dec pack, but the run is {RUN}: choose a new folder")
    return p


if __name__ == "__main__":  # print the identity a run will use
    for k in ("BUILD", "DATE", "RUN", "CANON", "ALLX", "RDIR", "GRID", "GRID_TAG", "WORK", "OUTDIR", "RUN9", "NAMED", "OLD_IDENTITY"):
        print(f"{k}={globals()[k]}")
    try:
        print(f"PACK={pack_dir()}")
    except SystemExit as e:
        print(f"PACK=<unset: {e}>")
