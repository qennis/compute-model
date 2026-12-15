"""ARTICLE_NUMBERS.csv from a reproduction run, as the final pack assembled it.

usage: python tools/assemble_numbers.py PACK_DIR SIDES_DIR QEXPORT GRID_CSV TEMPLATE_CSV OUT_CSV

1. build_pack's assembly (validation/restructure/artfig/src/build_pack.py main, without re-running the scripts, which the
   reproduction ran already): the figure scripts' numbers_*.csv in PACK_DIR -> PACK_DIR/ARTICLE_NUMBERS.csv, captions, footnotes.
2. The keys the final assembly did not take from the figure scripts are left to step 3: the per-quarter and named-state delays
   that build_article_numbers re-derives from the export and GRID.csv (its list), and the standalone A2 delays, whose rows come
   from the figure lane's side file (ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv).
3. validation/restructure/rgnum/src/build_article_numbers.py with the side files in SIDES_DIR. TEMPLATE_CSV (the shipped
   outputs/ARTICLE_NUMBERS.csv) gives the wording of the re-derived rows; their values come from QEXPORT and GRID_CSV."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
pack, sides, qx, grid, template, out = map(Path, sys.argv[1:7])

sys.path.insert(0, str(ROOT / "validation/restructure/artfig/src"))
import build_pack as B  # noqa: E402

B.run = lambda script, o: None  # the scripts ran already
B.LANE = pack / "_lane"  # build_pack copies its data files to LANE/data: keep them out of the tree
B.LANE.mkdir(parents=True, exist_ok=True)
B.main(pack)

REDERIVED = {
    "delay_match10323_q8", "delay_match10323_q16", "delay_overwatch10321_q8", "delay_overwatch10321_q16", "delay_remote10321e_q8",
    "delay_remote10321e_q16", "delay_csa10301_q8", "delay_csa10301_q16", "delay_ndaa_q8", "delay_ndaa_q16", "delay_ndaa_svcpod_q16",
    "delay_ndaa_fold_2028", "delay_ndaa_fold_2030", "delay_ndaa_standdown_2028", "delay_ndaa_standdown_2030",
}
FROM_SIDE = {"delay_overwatch10321_2028", "delay_overwatch10321_2030", "delay_remote10321e_2028", "delay_remote10321e_2030", "delay_csa10301_2028", "delay_csa10301_2030"}
a = pd.read_csv(pack / "ARTICLE_NUMBERS.csv")
work = pack.parent / "numbers_work"  # not in PACK_DIR: build_pack merges every ARTICLE_NUMBERS_*.csv it finds there
work.mkdir(parents=True, exist_ok=True)
figa = work / "ARTICLE_NUMBERS_figures.csv"
a[~a.key.isin(REDERIVED | FROM_SIDE)].to_csv(figa, index=False)
tpl = work / "ARTICLE_NUMBERS_template.csv"  # the wording of the re-derived rows; build_article_numbers adds its own status column
pd.read_csv(template, dtype=str, keep_default_na=False).drop(columns=["status"], errors="ignore").to_csv(tpl, index=False)
cmd = [
    sys.executable, str(ROOT / "validation/restructure/rgnum/src/build_article_numbers.py"), str(figa), str(tpl), str(qx), str(grid), str(out),
    str(sides / "ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv"), str(sides / "ARTICLE_NUMBERS_A5_A6_A16.csv"),
]
sys.exit(subprocess.run(cmd).returncode)
