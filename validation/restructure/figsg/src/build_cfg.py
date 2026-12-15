"""One switch for the CTS pack's model build. MATCH_BUILD=cc616859 (env) selects the new build; default
1857fdc1. From cc616859 on, the realloc states live in the main export (one pass), so RDIR = CANON when that export holds them."""

import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4]))  # the repo root, for pipeline.paths
from pipeline.paths import data_dir  # noqa: E402

BUILD = os.environ.get("MATCH_BUILD", "1857fdc1")
DATE = "20261209"
RUN = f"grid-{DATE}-{BUILD}"
Q = data_dir() / "qexport"
CANON = Q / RUN
ALLX = Q / f"{RUN}-all"
RDIR = Q / f"{RUN}-realloc" if (Q / f"{RUN}-realloc").exists() else CANON
RRUN = RDIR.name
GRID = Path(__file__).resolve().parents[4] / "grid/GRID.csv"
