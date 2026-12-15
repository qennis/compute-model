#!/bin/zsh
# CTS pack rebuild on one model build. usage: MATCH_BUILD=cc616859 run_pack.sh
set -euo pipefail
: ${MATCH_BUILD:?set MATCH_BUILD}
export MATCH_BUILD
W=~/match_release/work/figsg; PY=~/MATCH/.venv/bin/python; Q=~/match_data/qexport
C=$Q/grid-20261209-$MATCH_BUILD; A=$C-all; O=${OUTDIR:-$W/out1857}; P=~/match_release/cts_pack
if [[ -n ${DRYRUN:-} ]]; then STOP=1; else STOP=0; fi
for d in $C $A; do test -f $d/manifest.json || { echo "missing $d"; exit 1; }; done
cd $W
$PY -c "
import sys; sys.path.insert(0,'src'); import figs236, figs as F
from pathlib import Path
E=F.Export(Path('$C'), None, Path('$A')); F.G1(E, Path('$O'), False)"
$PY g1_main/g1_1857.py $O/G1_data.csv $O
$PY src/figs236.py $C $O --all=$A G2 G3 G4 G7
$PY src/g8_ndaa.py $O
$PY src/figs89.py $O G9a G9b
$PY src/g5_build_check.py $O
$PY src/captions_1857.py $O
[[ $STOP == 1 ]] && { echo "dry run: figures and captions in $O"; exit 0; }
cd $O
cp G1.png G1.svg G1_data.csv G2.png G2.svg G2_data.csv G3.png G3.svg G3_data.csv G4.png G4.svg G4_data.csv G7.png G7.svg G7_data.csv \
   G8.png G8.svg G8_data.csv G9a.png G9a.svg G9a_data.csv G9b.png G9b.svg G9b_data.csv captions.txt alt_text.txt $P/figures/
cp G8_CONSISTENCY.csv G8_derived.csv G9_TW_RESIDUE.csv G5_BUILD_CHECK.csv $P/supporting/
cd $W
$PY src/headline.py $C $A --out=$P/headline.csv
$PY src/numbers_check_1857.py
$PY src/inventory_pack.py
$PY src/numbers_check_1857.py | tail -1
