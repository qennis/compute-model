#!/bin/zsh
# CTS pack rebuild on one model build (figures, captions, headline.csv, numbers_check.csv, inventory.csv).
# usage: MATCH_BUILD=<sha8> [MATCH_GRID_DATE=YYYYMMDD] [MATCH_CTS_PACK_DIR=<pack>] run_pack.sh
# Every folder comes from build_cfg.py (python src/build_cfg.py prints them): exports MATCH_QEXPORT / MATCH_QEXPORT_ALL, GRID.csv
# MATCH_GRID_CSV, figsg inputs MATCH_FIGSG_WORK (default validation/pilz/merge_cts/figsg_inputs), figure scratch MATCH_FIGSG_OUT
# (or OUTDIR), the pack MATCH_CTS_PACK_DIR (required for any run other than the 9 Dec one; a *_2026-12-09 folder is refused for a
# new run), the earlier pack's withdrawn figures MATCH_CTS_PREV_FIGURES (captions / numbers_check), G9 part MATCH_RUN9.
# DRYRUN=1 stops after figures and captions. NC_ARGS: extra numbers_check_1857.py arguments (e.g. --no-g5-legacy).
# A new pack folder needs an inventory.csv to refresh: set MATCH_CTS_PREV_PACK=<old pack> to seed it (its 'repo' rows are kept).
set -euo pipefail
: ${MATCH_BUILD:?set MATCH_BUILD}
export MATCH_BUILD
S=${0:A:h:h}                       # validation/restructure/figsg
REPO=${S:h:h:h}
if [[ -n ${MATCH_PY:-} ]]; then PY=$MATCH_PY
elif [[ -x $REPO/.venv-uv/bin/python ]]; then PY=$REPO/.venv-uv/bin/python
else PY=~/MATCH/.venv/bin/python; fi
export PYTHONPATH=$REPO${PYTHONPATH:+:$PYTHONPATH}
[[ -n ${OUTDIR:-} ]] && export MATCH_FIGSG_OUT=$OUTDIR
cfg() { $PY -c "import sys; sys.path.insert(0, '$S/src'); import build_cfg as b; print($1)"; }
C=$(cfg 'b.CANON'); A=$(cfg 'b.ALLX'); O=$(cfg 'b.OUTDIR'); P=$(cfg 'b.pack_dir()')
echo "run $(cfg 'b.RUN')  canon $C  all $A  out $O  pack $P  inputs $(cfg 'b.WORK')"
if [[ -n ${DRYRUN:-} ]]; then STOP=1; else STOP=0; fi
for d in $C $A; do test -f $d/manifest.json || { echo "missing $d"; exit 1; }; done
mkdir -p $O
cd $S
$PY -c "
import sys; sys.path.insert(0,'src'); import figs236, figs as F
from pathlib import Path
E=F.Export(Path('$C'), None, Path('$A')); F.G1(E, Path('$O'), False)"
$PY g1_main/g1_1857.py $O/G1_data.csv $O
$PY src/figs236.py $C $O --all=$A G2 G3 G4 G7
$PY src/g8_ndaa.py $O
$PY src/figs89.py $O G9a G9b
$PY src/g5_build_check.py $O          # skips (exit 0) when the 8 Dec export is gone
$PY src/captions_1857.py $O
[[ $STOP == 1 ]] && { echo "dry run: figures and captions in $O"; exit 0; }
mkdir -p $P/figures $P/supporting
cd $O
cp G1.png G1.svg G1_data.csv G2.png G2.svg G2_data.csv G3.png G3.svg G3_data.csv G4.png G4.svg G4_data.csv G7.png G7.svg G7_data.csv \
   G8.png G8.svg G8_data.csv G9a.png G9a.svg G9a_data.csv G9b.png G9b.svg G9b_data.csv captions.txt alt_text.txt $P/figures/
cp G8_CONSISTENCY.csv G8_derived.csv G9_TW_RESIDUE.csv $P/supporting/
[[ -f G5_BUILD_CHECK.csv ]] && cp G5_BUILD_CHECK.csv $P/supporting/
cd $S
$PY src/headline.py $C $A --out=$P/headline.csv
$PY src/numbers_check_1857.py ${=NC_ARGS:-}
if [[ ! -f $P/inventory.csv ]]; then
  [[ -n ${MATCH_CTS_PREV_PACK:-} ]] || { echo "no $P/inventory.csv: set MATCH_CTS_PREV_PACK=<old pack> to seed it"; exit 1; }
  cp ${~MATCH_CTS_PREV_PACK}/inventory.csv $P/inventory.csv
fi
$PY src/inventory_pack.py
$PY src/numbers_check_1857.py ${=NC_ARGS:-} | tail -1
