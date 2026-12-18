"""One place for the article / CTS pack builders' run identity (PILZ-MERGE prep, 18 Dec 2026).

Every pack script reads the grid run, model build, per-run export, GRID.csv, the dated wording and the caption tail from here,
so a new grid needs only environment variables, not edits. Defaults are the values the 9 Dec pack was built with (grid
grid-20261209-bb59b233, model code bb59b233, grid outputs committed at 57576bbe, "Estimates as of 9 Dec 2026"), so the old
outputs reproduce unchanged when nothing is set.

  MATCH_BUILD        model build label (sha8 of the code the grid was built from)          default bb59b233
  MATCH_GRID_DATE    YYYYMMDD part of the run id                                           default 20261209
  MATCH_GRID_RUN     grid run id                                                           default grid-<GRID_DATE>-<BUILD>
  MATCH_GRID_COMMIT  commit holding the grid outputs (register-canonical commit)           default 57576bbe for bb59b233, else none
  MATCH_QEXPORT      per-run export dir                                                    default <data_dir>/qexport/<GRID_RUN>
  MATCH_GRID_CSV     GRID.csv                                                              default <repo>/grid/GRID.csv
  MATCH_PACK_DATE    the date in "Estimates as of <date>"                                  default 9 Dec 2026
  MATCH_NDAA_TEXT    the NDAA text the estimates read                                      default FY27 NDAA final text of 8 Dec 2026
  MATCH_CAPTION_TAIL text appended to every caption (BLOB-PILZ-MERGE item 12)              default empty (old captions unchanged)
  MATCH_PUBLIC_DATA  prefix that replaces the local data root (~/match_data/) in captions   default empty (paths kept);
                     "data/" = the public repo's layout (compute-model ships the data root as data/)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))  # the repo root, for pipeline.paths
from pipeline.paths import data_dir  # noqa: E402

OLD_BUILD, OLD_DATE, OLD_GRID_COMMIT = "bb59b233", "20261209", "57576bbe"


def _env(name: str, default: str) -> str:
    v = os.environ.get(name)
    return v if v else default


BUILD = _env("MATCH_BUILD", OLD_BUILD)
GRID_DATE = _env("MATCH_GRID_DATE", OLD_DATE)
GRID_RUN = _env("MATCH_GRID_RUN", f"grid-{GRID_DATE}-{BUILD}")
GRID_COMMIT = _env("MATCH_GRID_COMMIT", OLD_GRID_COMMIT if BUILD == OLD_BUILD else "") or None
QEXPORT = Path(_env("MATCH_QEXPORT", str(data_dir() / "qexport" / GRID_RUN)))
GRID_CSV = Path(_env("MATCH_GRID_CSV", str(REPO / "grid/GRID.csv")))
PACK_DATE = _env("MATCH_PACK_DATE", "9 Dec 2026")
NDAA_TEXT = _env("MATCH_NDAA_TEXT", "FY27 NDAA final text of 8 Dec 2026")
CAPTION_TAIL = os.environ.get("MATCH_CAPTION_TAIL", "")
PUBLIC_DATA = os.environ.get("MATCH_PUBLIC_DATA", "")
ESTIMATES_AS_OF = f"Estimates as of {PACK_DATE}"


def _check_identity() -> None:
    """Fail loud instead of printing old ids over new data (or new ids over old data)."""
    new_data = any(os.environ.get(k) for k in ("MATCH_QEXPORT", "MATCH_GRID_CSV", "MATCH_GRID_RUN"))
    if not os.environ.get("MATCH_BUILD") and new_data and not os.environ.get("MATCH_ALLOW_OLD_BUILD"):
        raise SystemExit("packenv: MATCH_QEXPORT / MATCH_GRID_CSV / MATCH_GRID_RUN set but MATCH_BUILD is not: set MATCH_BUILD to the "
                         "grid's build (or MATCH_ALLOW_OLD_BUILD=1 to re-read the 9 Dec build from another place)")
    if BUILD != OLD_BUILD:
        miss = [k for k in ("MATCH_PACK_DATE",) if not os.environ.get(k)]
        if not (os.environ.get("MATCH_GRID_RUN") or os.environ.get("MATCH_GRID_DATE")):
            miss.append("MATCH_GRID_RUN or MATCH_GRID_DATE")
        if miss:
            raise SystemExit(f"packenv: MATCH_BUILD={BUILD} is a new build: also set {', '.join(miss)}")
    m = QEXPORT / "manifest.json"
    if m.is_file():
        import json  # noqa: PLC0415

        mm = json.loads(m.read_text())
        rid, head = str(mm.get("run_id", "")), str(mm.get("git_head", ""))
        if rid and rid != GRID_RUN and not rid.startswith(GRID_RUN):
            raise SystemExit(f"packenv: {m} is run {rid}, not MATCH_GRID_RUN={GRID_RUN}")
        if head and BUILD != OLD_BUILD and not head.startswith(BUILD):
            raise SystemExit(f"packenv: {m} was built at {head[:12]}, not MATCH_BUILD={BUILD}")


_check_identity()


def build_words(build: str | None = None) -> str:
    """The pack's one build-id wording: 'model code <b> (grid outputs committed at <c>)', or 'model code <b>' when the
    grid-output commit is not known (unregistered build)."""
    b = build or BUILD
    if GRID_COMMIT and b == BUILD:
        return f"model code {b} (grid outputs committed at {GRID_COMMIT})"
    if b == OLD_BUILD:
        return f"model code {b} (grid outputs committed at {OLD_GRID_COMMIT})"
    return f"model code {b}"


def dated(build: str | None = None) -> str:
    """Rule 5: the dating sentence every caption carries."""
    return f"{ESTIMATES_AS_OF} ({build_words(build)}; {NDAA_TEXT})."


def public_paths(text: str) -> str:
    """Local data-root paths (~/match_data/..., the absolute data_dir()) as the public repo names them (MATCH_PUBLIC_DATA)."""
    if not PUBLIC_DATA:
        return text
    for root in (str(data_dir()).rstrip("/") + "/", "~/match_data/", "$HOME/match_data/"):
        text = text.replace(root, PUBLIC_DATA)
    return text


def with_tail(caption: str) -> str:
    """A caption with the item-12 tail ('‖ Model: compute-model 1.1.0 (released <date>). Code and data: ...') appended once,
    and local data paths made public when MATCH_PUBLIC_DATA is set. Idempotent."""
    caption = public_paths(caption)
    t = CAPTION_TAIL.strip()
    if not t or caption.rstrip().endswith(t):
        return caption
    return f"{caption.rstrip()} {t}"


def describe() -> dict:
    return {
        "build": BUILD, "grid_run": GRID_RUN, "grid_commit": GRID_COMMIT or "", "qexport": str(QEXPORT), "grid_csv": str(GRID_CSV),
        "pack_date": PACK_DATE, "ndaa_text": NDAA_TEXT, "caption_tail": CAPTION_TAIL, "public_data": PUBLIC_DATA,
    }


if __name__ == "__main__":  # print the identity a run will use (RUNBOOK: check before building)
    for k, v in describe().items():
        print(f"{k}={v}")
