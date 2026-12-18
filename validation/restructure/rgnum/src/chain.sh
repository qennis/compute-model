#!/bin/bash
# Regenerate the non-figure article numbers on the final code 57576bbe / grid-20261209-bb59b233.
# One heavy process at a time; waits while swap > 3 GB (memguard.status).
# Every path / id is env-overridable (defaults = the 9 Dec run): WT (repo checkout at the model build), PY (its python),
# BUILD (MATCH_BUILD), QX (MATCH_QEXPORT), OUT (MATCH_RGNUM_OUT), LABEL (the --build label of the addendum6 / fill_a2 runs;
# 9 Dec: the checkout 57576bbe; default MATCH_GRID_COMMIT, else BUILD), MEMGUARD (the memguard status file).
set -e
BUILD=${BUILD:-${MATCH_BUILD:-bb59b233}}
if [ "$BUILD" = bb59b233 ]; then _commit=57576bbe; else _commit=; fi
LABEL=${LABEL:-${MATCH_GRID_COMMIT:-${_commit:-$BUILD}}}
WT=${WT:-$HOME/match_wt/cutstart}; OUT=${OUT:-${MATCH_RGNUM_OUT:-$HOME/match_data/rgnum_$BUILD}}
QX=${QX:-${MATCH_QEXPORT:-$HOME/match_data/qexport/${MATCH_GRID_RUN:-grid-${MATCH_GRID_DATE:-20261209}-$BUILD}}}
PY=${PY:-$HOME/MATCH/.venv-uv/bin/python}; SRC=$WT/validation/restructure/rgnum/src
MEMGUARD=${MEMGUARD:-$HOME/.local/state/match-memguard/memguard.status}
# the qa3 scripts read the run identity from packenv / rgids: pass the same values on
export MATCH_BUILD=$BUILD MATCH_QEXPORT=$QX MATCH_RGNUM_OUT=$OUT
export PYTHONPATH=$WT OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1
cd $WT; mkdir -p $OUT/add6 $OUT/fill $OUT/fill2 $OUT/qa3
waitmem() { [ -f "$MEMGUARD" ] || { echo "no memguard status at $MEMGUARD: not waiting"; return 0; }; while true; do s=$(sed -E 's/.*swap=([0-9]+)MB.*/\1/' $MEMGUARD); [ "$s" -lt 3000 ] && break; echo "wait swap ${s}MB"; sleep 30; done; }
step() { echo "=== $1 $(date +%T)"; waitmem; }
for p in ${PARTS:-a4mix a27b rental fillrental exports hbm q4 q4s q4fa q3}; do
  step $p
  case $p in
    a4mix|a27b|rental) $PY -W ignore $SRC/addendum6.py --part $p --build $LABEL --qexport $QX --out $OUT/add6 > $OUT/add6/$p.log 2>&1 ;;
    fillrental) $PY -W ignore $SRC/fill_a2.py --part rental --build $LABEL --qexport $QX --out $OUT/fill > $OUT/fill/rental.log 2>&1 ;;
    exports) $PY -W ignore $SRC/fill_a2b.py exports $QX $OUT/fill2/EXPORT_KEYS.csv > $OUT/fill2/exports.log 2>&1 ;;
    hbm) $PY -W ignore $SRC/fill_a2b.py hbm $OUT/fill2/HBM_LOGIC.csv > $OUT/fill2/hbm.log 2>&1 ;;
    q3|q4|q4s|q4fa) $PY -W ignore $SRC/qa3/$p.py > $OUT/qa3/$p.log 2>&1 ;;
  esac
  echo "=== $p done $(date +%T)"
done
