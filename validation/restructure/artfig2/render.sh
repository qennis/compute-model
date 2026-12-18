#!/bin/bash
# usage: render.sh REPO LANE_RUNS GRID_CSV A2_LAYOUT_CSV OUTDIR [A10PAIR_KEYS_CSV] -- the artfig2 figures (A2, A4, A5, A6, A7, A10, A14,
# A16a, A16b, A23, A25, A27) from the figure lanes' run outputs (validation/restructure/artfig2/data/final, or a reproduction's)
set -e
R=$1; D=$2; G=$3; L=$4; OUT=$5; K=${6:-$R/validation/restructure/a10pair/data/A10PAIR_keys.csv}; mkdir -p "$OUT"
PY=${PY:-uv run --frozen python}
B=${BUILD:-${MATCH_BUILD:-bb59b233}}  # the model build label the figures carry
S=$R/validation/restructure/artfig2/src
cd "$R"
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=$R
$PY -W ignore $S/fig_a23_a27_a4_a7.py $D/a23t $D/a27 $D/a2a4a7 "$OUT" $B "$L" > "$OUT/log_a23.txt" 2>&1
$PY -W ignore $S/fig_a14_a25.py $D/a3g "$OUT" $B > "$OUT/log_a14.txt" 2>&1
$PY -W ignore $S/fig_a5_a6_a16.py $D/a16 $D/a56 "$OUT" $B > "$OUT/log_a16.txt" 2>&1
$PY -W ignore $S/fig_a10.py "$G" "$OUT" $B "$K" > "$OUT/log_a10.txt" 2>&1
echo done
