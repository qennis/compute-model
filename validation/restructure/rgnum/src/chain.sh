#!/bin/bash
# Regenerate the non-figure article numbers on the final code 57576bbe / grid-20261209-bb59b233.
# One heavy process at a time; waits while swap > 3 GB (memguard.status).
set -e
WT=$HOME/match_wt/cutstart; OUT=$HOME/match_data/rgnum_bb59b233; QX=$HOME/match_data/qexport/grid-20261209-bb59b233
PY=$HOME/MATCH/.venv-uv/bin/python; SRC=$WT/validation/restructure/rgnum/src
export PYTHONPATH=$WT OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1
cd $WT; mkdir -p $OUT/add6 $OUT/fill $OUT/fill2 $OUT/qa3
waitmem() { while true; do s=$(sed -E 's/.*swap=([0-9]+)MB.*/\1/' $HOME/match_data/memguard.status); [ "$s" -lt 3000 ] && break; echo "wait swap ${s}MB"; sleep 30; done; }
step() { echo "=== $1 $(date +%T)"; waitmem; }
for p in ${PARTS:-a4mix a27b rental fillrental exports hbm q4 q4s q4fa q3}; do
  step $p
  case $p in
    a4mix|a27b|rental) $PY -W ignore $SRC/addendum6.py --part $p --build 57576bbe --qexport $QX --out $OUT/add6 > $OUT/add6/$p.log 2>&1 ;;
    fillrental) $PY -W ignore $SRC/fill_a2.py --part rental --build 57576bbe --qexport $QX --out $OUT/fill > $OUT/fill/rental.log 2>&1 ;;
    exports) $PY -W ignore $SRC/fill_a2b.py exports $QX $OUT/fill2/EXPORT_KEYS.csv > $OUT/fill2/exports.log 2>&1 ;;
    hbm) $PY -W ignore $SRC/fill_a2b.py hbm $OUT/fill2/HBM_LOGIC.csv > $OUT/fill2/hbm.log 2>&1 ;;
    q3|q4|q4s|q4fa) $PY -W ignore $SRC/qa3/$p.py > $OUT/qa3/$p.log 2>&1 ;;
  esac
  echo "=== $p done $(date +%T)"
done
