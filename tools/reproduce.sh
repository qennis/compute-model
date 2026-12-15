#!/usr/bin/env bash
# make reproduce: the article's numbers and figures rebuilt from this tree, then compared cell by cell with outputs/.
#
#   1. the results grid and its per-run export (grid/build.py, 10,000 runs per state)          ~20-25 min with JOBS=3
#   2. the rebuilt GRID.csv against the shipped one (grid/GRID.csv.gz), every value column
#   3. the figure lanes' own model runs (validation/restructure/artfig2/src: A2/A4/A7, A23, A27, the A23 series, the reallocation
#      fill, A5/A6, A16's sensitivity and value of information, the A3 grid series, A10's paired fade loss)   ~15 min
#   4. every figure (validation/restructure/artfig and artfig2 scripts) from 1-3 and the shipped inputs in data/
#   5. ARTICLE_NUMBERS.csv: the figure scripts' numbers, the figure lanes' side files, and the rows re-derived from the export
#      and GRID.csv (validation/restructure/rgnum/src/build_article_numbers.py)
#   6. tools/compare_outputs.py: every ARTICLE_NUMBERS value and every <figure>_data.csv against outputs/
#
# Everything is written under $OUT (default build/reproduce); nothing in the tree changes. Environment: JOBS (grid workers,
# default 3: about 4.5 GB), OUT, PY (default: uv run --frozen python), SKIP_GRID=1 / SKIP_LANES=1 (reuse $OUT's grid and export /
# its figure-lane runs). A step that fails stops the script; its log is in $OUT/logs/.
set -euo pipefail
cd "$(dirname "$0")/.."
R=$PWD
OUT=${OUT:-$R/build/reproduce}
JOBS=${JOBS:-3}
PY=${PY:-uv run --frozen python}
RUN=${RUN:-grid-repro}
BUILD=bb59b233  # the label the published numbers carry (model build of the final run grid-20261209-bb59b233)
export MATCH_DATA_DIR=${MATCH_DATA_DIR:-$R/data} MATCH_RELEASE_DIR=$OUT/release MATCH_COMMS_DIR=$OUT/comms PYTHONPATH=$R
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
export MATCH_A17_LABEL=${MATCH_A17_LABEL:-compute-model 1.0.0}  # A17's counts are of this tree
QX=$OUT/qexport/$RUN
GRID=$OUT/grid/GRID.csv
A2=$OUT/artfig2
FIG=$OUT/pack
rm -rf "$FIG" "$OUT/sides" "$OUT/numbers_work"  # the figures and numbers are always rebuilt
mkdir -p "$OUT/grid" "$A2" "$FIG/figures" "$OUT/logs" "$MATCH_RELEASE_DIR" "$MATCH_COMMS_DIR"
t0=$(date +%s)
step() { echo "=== $1 ($(( ($(date +%s) - t0) / 60 )) min)"; }
COMBOS=ndaa_fy27_final+retal_tc,match_ndaa10323+retal_tc,match_ndaa10323_fold+retal_tcf,match_ndaa10323_standdown+retal_tc,match_ndaa10323_lapse+retal_tc,ndaa_fy27_final+retal_tc+realloc_none,ndaa_fy27_final+retal_tc+realloc_floor,ndaa_fy27_final+retal_tc+realloc_mix,ndaa_fy27_final+retal_tc+realloc_full,match_ndaa10323_fold_h200+retal_tcf,ndaa_fy27_final+retal_tai,match_s4281+retal_tc,match_ndaa10323_fold_allies+retal_tcf,ndaa_fy27_final_h200+retal_tc

if [ "${SKIP_GRID:-0}" != 1 ]; then
  step "1/6 grid and per-run export (grid/build.py, --jobs $JOBS)"
  rm -rf "$QX"
  $PY grid/build.py --run-id "$RUN" --jobs "$JOBS" --out "$GRID" --notes "$OUT/grid/GRID_NOTES.csv" --scratch "$OUT/scratch" \
    --export-series "$QX" --export-combos "$COMBOS" --export-realloc ndaa_fy27_final+retal_tc > "$OUT/logs/grid.log" 2>&1
fi
step "2/6 the rebuilt grid against grid/GRID.csv.gz"
set +e
$PY tools/compare_grid.py "$GRID" grid/GRID.csv.gz | tee "$OUT/logs/compare_grid.log"
g=${PIPESTATUS[0]}
set -e

step "3/6 the figure lanes' model runs (artfig2)"
S2=validation/restructure/artfig2/src
if [ "${SKIP_LANES:-0}" != 1 ]; then
$PY $S2/a2_a4_a7.py --build $BUILD --qexport "$QX" --out "$A2/a2a4a7" > "$OUT/logs/a2a4a7.log" 2>&1
$PY $S2/a23_a27_states.py --fig a23 --build $BUILD --out "$A2/a23" > "$OUT/logs/a23.log" 2>&1
$PY $S2/a23_a27_states.py --fig a27 --build $BUILD --out "$A2/a27" > "$OUT/logs/a27.log" 2>&1
$PY $S2/a23_series.py --build $BUILD --out "$A2/a23t" > "$OUT/logs/a23t.log" 2>&1
$PY $S2/fill_a2.py --part realloc --build $BUILD --qexport "$QX" --grid-csv "$GRID" --out "$A2/fill" > "$OUT/logs/fill.log" 2>&1
$PY $S2/a5_a6_fleet.py --out "$A2/a56" > "$OUT/logs/a56.log" 2>&1
$PY $S2/a16_sensitivity.py --out "$A2/a16" --workers "$JOBS" > "$OUT/logs/a16.log" 2>&1
$PY $S2/grid_a3.py "$QX" "$A2/a3g" > "$OUT/logs/a3g.log" 2>&1
$PY $S2/q4fa_split.py "$QX" "$A2/a3g" > "$OUT/logs/q4fa.log" 2>&1
$PY validation/restructure/a10pair/src/a10_paired.py --grid-csv "$GRID" --out "$A2/a10pair" > "$OUT/logs/a10pair.log" 2>&1
fi
set +e
$PY tools/compare_outputs.py lanes "$A2" validation/restructure/artfig2/data/final | tee "$OUT/logs/compare_lanes.log"
l1=${PIPESTATUS[0]}
$PY tools/compare_outputs.py lanes "$A2/a10pair" validation/restructure/a10pair/data | tee -a "$OUT/logs/compare_lanes.log"
l2=${PIPESTATUS[0]}
set -e

step "4/6 figures"
export MATCH_QEXPORT="$QX" MATCH_GRID_CSV="$GRID"
S1=validation/restructure/artfig/src
for s in a3_timeline a11_a12_truce a17_methods a19_magnets a20_packages a21_options a22_concessions a24_approvals grid_figs grid_levels; do
  if [ "$s" = a22_concessions ] || [ "$s" = a24_approvals ]; then
    if ! $PY tools/captures_present.py; then echo "   $s: skipped (its third-party captures are manifest-only: see raw/MANIFEST_MANIFEST_ONLY.csv)"; continue; fi
  fi
  $PY $S1/$s.py "$FIG" > "$OUT/logs/$s.log" 2>&1  # A17: the full model diagram, counts recounted from this tree
done
bash $S2/../render.sh "$R" "$A2" "$GRID" outputs/figures/A2_data.csv "$FIG/figures" "$A2/a10pair/A10PAIR_keys.csv" > "$OUT/logs/artfig2_render.log" 2>&1

step "5/6 article numbers"
SD=$OUT/sides
mkdir -p "$SD/figures"
S3=validation/restructure/rgnum/src
$PY $S3/numbers_a2_a4_a7_a23_a27.py "$A2/a23" "$A2/a27" "$A2/a2a4a7" "$SD/ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv" "$GRID" > "$OUT/logs/n247.log" 2>&1
$PY $S3/numbers_a5_a6_a16.py "$A2/a16" "$A2/a56" "$SD/ARTICLE_NUMBERS_A5_A6_A16.csv" > "$OUT/logs/n56.log" 2>&1
cp "$FIG/figures/A17_data.csv" "$SD/figures/"
$PY tools/assemble_numbers.py "$FIG" "$SD" "$QX" "$GRID" outputs/ARTICLE_NUMBERS.csv "$OUT/ARTICLE_NUMBERS.csv" > "$OUT/logs/numbers.log" 2>&1

step "6/6 compare with outputs/"
set +e
$PY tools/compare_outputs.py numbers "$OUT/ARTICLE_NUMBERS.csv" outputs/ARTICLE_NUMBERS.csv | tee "$OUT/logs/compare_numbers.log"
a=${PIPESTATUS[0]}
SKIPF=""
$PY tools/captures_present.py > /dev/null || SKIPF="--skip A22,A24"
$PY tools/compare_outputs.py data "$FIG/figures" outputs/figures $SKIPF | tee "$OUT/logs/compare_figures.log"
b=${PIPESTATUS[0]}
ok() { [ "$1" = 0 ] && echo identical || echo DIFFER; }
step "done: grid $(ok $g), figure-lane runs $(ok $(( l1 || l2 ))), article numbers $(ok $a), figure data $(ok $b)"
exit $(( g || l1 || l2 || a || b ))
