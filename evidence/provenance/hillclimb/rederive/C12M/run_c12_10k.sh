#!/bin/zsh
# C12M 10,000-draw runs (main's 030, D338): ONLY on the lead's go-ahead (after the dollar run), one at a time. Builds a clean detached
# worktree at COMMIT (no patch needed: D333/D338 are committed), runs F then S (nice 10, MATCH_WORKERS=4 as main's runs_framing/run.sh),
# removes the worktree. c12_meta.jsonl records the commit and hashes. Nothing in the main tree is touched.
set -e
COMMIT=${COMMIT:?set COMMIT to the commit the lead names}
REPO=/Users/chinatalk/MATCH
HERE=$REPO/evidence/provenance/hillclimb/rederive/C12M
WT=${WT:-$HOME/match_data/c12_runs/wt_$COMMIT[1,12]}
OUT=${OUT:-$HOME/match_data/c12_runs/out_10k_$COMMIT[1,12]}
mkdir -p $OUT
git -C $REPO worktree add --detach $WT $COMMIT
trap "git -C $REPO worktree remove --force $WT" EXIT
cd $WT
export MATCH_WORKERS=4 MAIN_TOOLS=$HOME/match_data/main_tools/runs_framing/tools
for B in F S; do
  N_DRAWS=10000 /usr/bin/time -l nice -n 10 $REPO/.venv-uv/bin/python -I $HERE/c12_runner.py $OUT $B > $OUT/c12_$B.log 2>&1
  tail -1 $OUT/c12_meta.jsonl | cut -c1-200
done
echo ALLDONE
