#!/bin/zsh
# The SINGLE final re-run, months side (coordinator's FINALRUN brief, 2026-11-18; main's 040, 041, 138-reply; D352, D354, D355, D356).
# ONLY on the lead's go-ahead, at the final commit the lead names:  COMMIT=<sha> zsh run_final_10k.sh
# Builds one clean detached worktree at COMMIT and runs every job from THAT worktree's runners (the commit must carry this folder's
# final_hooks.py and the extended runners; refused otherwise), serially, nice 10, MATCH_WORKERS=4, 10,000 draws, article basis.
# Nothing in the main tree is touched. Each job appends one provenance line to $OUT/jobs.jsonl (job, env, commit, runner and
# gaprun_t sha256, start/end, wall, rc) and keeps its own log with /usr/bin/time -l; each runner writes its own meta as well.
# A job that fails is recorded (rc != 0) and the run goes on; the summary at the end lists every rc.
#
# Jobs (PERF_PASSES default "default embodied2 off": fleet as registered; west_perf_embodied2 (D356); west_perf_growth false, the
# outer bound):
#   c12  base, F S, every pass          C1/C2/TC/R4 West delay; MATCH none/mix/full, the rule, both joint; nets; C2 - C1
#   c12  mix_partial, F S, every pass   D355: realloc.mix.ceiling 0.5; MATCH alone and net of C1, C2
#   c12  mix_partial_reach, F S, every pass   D355: + realloc.mix.reach 0.4
#   c2b  every pass                     C2's split, WF6 rows, and D354's variants (c2_gas_hfclock, c2_tai_depth_0.9/0.7, c2_no_gas,
#                                       west_stock_x3), with nets on F and S
#   owner every pass                    OWNER vs ORIGIN (C2, C2-hardware-only)
#   c12  drift_sum, F, default pass     D355's sensitivity cell: MATCH alone none / mix (no West text)
#   lu   F S, default pass              the LU states on the integrated code (no patch; LU's own runner, read from the worktree)
# Expected machine time (10k, 4 workers, this Mac mini; from the 10k runs at 42b6ee8 / 528b6a3 / 61443d5): about 25-45 minutes in
# all; peak memory about 5-6 GB per job (serial). See ~/match_comms/notes/rederive/L9_REPORT_FINALRUN.md.
# Driver test (no result can be read from it): DRIVER_DUMMY_WT=<an existing scratch worktree> runs the same jobs there with FINAL_DUMMY=1
# (main's 108 rule), 20 draws, dirty tree allowed, no worktree created or removed.
set -u
if [[ -n "${DRIVER_DUMMY_WT:-}" ]]; then COMMIT=${COMMIT:-$(git -C $DRIVER_DUMMY_WT rev-parse HEAD)}; fi
COMMIT=${COMMIT:?set COMMIT to the final commit the lead names}
REPO=/Users/chinatalk/MATCH
PY=$REPO/.venv-uv/bin/python
SHORT=${COMMIT[1,12]}
WT=${WT:-$HOME/match_data/final_runs/wt_$SHORT}
OUT=${OUT:-$HOME/match_data/final_runs/out_10k_$SHORT}
PERF_PASSES=(${=PERF_PASSES:-default embodied2 off})
export N_DRAWS=${N_DRAWS:-10000} MATCH_WORKERS=4 MAIN_TOOLS=$HOME/match_data/main_tools/runs_framing/tools
unset FINAL_DUMMY C12_ALLOW_DIRTY LU_ALLOW_DIRTY C12_STATE C12_TEXTS C12_ALLIED WEST_PERF WEST_PERF_GROWTH C2B_D354 WF6_UNAPPLIED WF6_S4 OWNER_OPTICS_ALL
if [[ -n "${DRIVER_DUMMY_WT:-}" ]]; then
  WT=$DRIVER_DUMMY_WT; OUT=${OUT%/}_DRIVER_DUMMY
  export FINAL_DUMMY=1 C12_ALLOW_DIRTY=1 LU_ALLOW_DIRTY=1 N_DRAWS=20
  mkdir -p $OUT; cd $WT
else
  mkdir -p $OUT
  git -C $REPO worktree add --detach $WT $COMMIT || exit 1
  trap "git -C $REPO worktree remove --force $WT" EXIT
  cd $WT
  [[ -z "$(git status --porcelain --untracked-files=no)" ]] || { echo "worktree not clean"; exit 1; }
  [[ "$(git rev-parse HEAD)" == "$(git -C $REPO rev-parse $COMMIT)" ]] || { echo "worktree is not at COMMIT"; exit 1; }
fi
C12=$WT/evidence/provenance/hillclimb/rederive/C12M
LU=$WT/evidence/provenance/hillclimb/rederive/LU
[[ -f $C12/final_hooks.py ]] || { echo "COMMIT does not carry C12M/final_hooks.py and the extended runners: refused"; exit 1; }
grep -q "C12_STATE" $C12/c12_runner.py && grep -q "c2_gas_hfclock" $C12/c2b_runner.py && grep -q "final_hooks" $C12/owner_runner.py \
  && grep -q "final_hooks" $LU/lu_runner.py || { echo "COMMIT's runners are not the extended ones: refused"; exit 1; }
GAPRUN_SHA=$(shasum -a 256 $MAIN_TOOLS/gaprun_t.py | cut -d' ' -f1)

perf_env() {   # pass -> env assignments
  case $1 in
    default) echo "" ;;
    embodied2) echo "WEST_PERF=embodied2" ;;
    off) echo "WEST_PERF_GROWTH=0" ;;
    *) echo "BAD_PASS" ;;
  esac
}

job() {   # job NAME SCRIPT "ENV ASSIGNMENTS" ARGS...
  local name=$1 script=$2 envs=$3; shift 3
  local t0=$(date +%s) start=$(date -u +%FT%TZ)
  echo "[$start] $name: $envs $script:t $*"
  env ${=envs} /usr/bin/time -l nice -n 10 $PY -I $script $OUT "$@" > $OUT/$name.log 2>&1
  local rc=$?
  local t1=$(date +%s)
  $PY -I -c 'import json,sys; print(json.dumps(dict(job=sys.argv[1], env=sys.argv[2], args=sys.argv[3], commit=sys.argv[4], runner=sys.argv[5], runner_sha256=sys.argv[6], gaprun_t_sha256=sys.argv[7], draws=int(sys.argv[8]), start=sys.argv[9], wall_s=int(sys.argv[10]), rc=int(sys.argv[11]))))' \
    "$name" "$envs" "$*" "$(git rev-parse HEAD)" "${script#$WT/}" "$(shasum -a 256 $script | cut -d' ' -f1)" "$GAPRUN_SHA" "$N_DRAWS" "$start" "$((t1 - t0))" "$rc" >> $OUT/jobs.jsonl
  echo "    rc=$rc wall=$((t1 - t0))s"
}

for P in $PERF_PASSES; do
  E=$(perf_env $P); [[ $E == BAD_PASS ]] && { echo "unknown pass $P"; continue; }
  job c12_base_$P            $C12/c12_runner.py   "$E"                                              F S
  job c12_mix_partial_$P     $C12/c12_runner.py   "$E C12_STATE=mix_partial C12_TEXTS=C1,C2"        F S
  job c12_mix_partial_reach_$P $C12/c12_runner.py "$E C12_STATE=mix_partial_reach C12_TEXTS=C1,C2"  F S
  job c2b_$P                 $C12/c2b_runner.py   "$E"
  job owner_$P               $C12/owner_runner.py "$E"
done
job c12_drift_sum_default    $C12/c12_runner.py   "C12_STATE=drift_sum C12_TEXTS= C12_ALLIED=M,M-mix"  F
job lu_default               $LU/lu_runner.py     ""                                                 F S

echo "== summary (job rc wall_s)"
$PY -I -c 'import json,sys; [print(d["job"], d["rc"], d["wall_s"]) for d in map(json.loads, open(sys.argv[1]))]' $OUT/jobs.jsonl
echo ALLDONE $OUT
