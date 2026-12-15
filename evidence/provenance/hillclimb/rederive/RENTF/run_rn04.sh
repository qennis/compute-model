#!/bin/zsh
# RN-04 measurement (main's 044): the rule's months under the proposed growth rows vs the current, at 1,000 draws, on the FIXED code.
# ONLY on the lead's naming of the fixed commit:  COMMIT=<sha> zsh run_rn04.sh
# Clean detached worktree at COMMIT, nice 10, MATCH_WORKERS=4; the runner refuses a dirty tree and any N above 1,000; removes the
# worktree after. Nothing in the main tree is touched.
set -e
COMMIT=${COMMIT:?set COMMIT to the fixed commit the lead names}
REPO=/Users/chinatalk/MATCH
HERE=$REPO/evidence/provenance/hillclimb/rederive/RENTF
WT=${WT:-$HOME/match_data/rn04_runs/wt_$COMMIT[1,12]}
OUT=${OUT:-$HOME/match_data/rn04_runs/out_1k_$COMMIT[1,12]}
mkdir -p $OUT
git -C $REPO worktree add --detach $WT $COMMIT
trap "git -C $REPO worktree remove --force $WT" EXIT
cd $WT
unset RN04_DUMMY RN04_ALLOW_DIRTY
export MATCH_WORKERS=4 MAIN_TOOLS=$HOME/match_data/main_tools/runs_framing/tools N_DRAWS=1000
/usr/bin/time -l nice -n 10 $REPO/.venv-uv/bin/python -I $HERE/rn04_runner.py $OUT > $OUT/rn04.log 2>&1
cp $HERE/rn04_runner.py $OUT/rn04_runner.py.used
tail -30 $OUT/rn04.log
