#!/bin/zsh
# LU 10,000-draw runs (notes 023/024/073): ONLY on the lead's go-ahead (after the S6 dollars), one at a time. Builds a clean detached
# worktree at COMMIT, applies model_patch.diff, runs F then S (nice 10, MATCH_WORKERS=4 as main's runs_framing/run.sh), removes the
# worktree. lu_meta.jsonl records the commit, the diff's and the patch's sha256. Nothing in the main tree is touched.
set -e
COMMIT=${COMMIT:-59cbb290178ea5de2f492a22bd1515c85ca231e2}
REPO=/Users/chinatalk/MATCH
LU=$REPO/evidence/provenance/hillclimb/rederive/LU
WT=${WT:-$HOME/match_data/lu_runs/wt_$COMMIT[1,12]}
OUT=${OUT:-$HOME/match_data/lu_runs/out_10k_$COMMIT[1,12]}
mkdir -p $OUT
git -C $REPO worktree add --detach $WT $COMMIT
trap "git -C $REPO worktree remove --force $WT" EXIT
git -C $WT apply $LU/model_patch.diff
cd $WT
export MATCH_WORKERS=4 MAIN_TOOLS=$HOME/match_data/main_tools/runs_framing/tools
for B in F S; do
  N_DRAWS=10000 /usr/bin/time -l nice -n 10 $REPO/.venv-uv/bin/python -I $LU/lu_runner.py $OUT $B > $OUT/lu_$B.log 2>&1
  tail -1 $OUT/lu_meta.jsonl | cut -c1-200
done
echo ALLDONE
