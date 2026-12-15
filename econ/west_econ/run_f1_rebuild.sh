#!/bin/zsh
# Lane F1 (D-RS-F1-03): the firm tables at the rebuild settings (waterfall_v2 38d1447b, allocator sigma floor 0.02), in the order
# D438-z10g asks for: the D438-k controls run, pooled (D438-run (4) against the floor-0.02 headline runs_c_z10f_floor002) and
# COMMITTED (the D438-n G4 check) before the Z7 tables are pooled against them; then the z10-fix decomposition (floor 0.05, lo).
#   zsh econ/west_econ/run_f1_rebuild.sh [<root>]      # default ~/match_data/restructure_f1/rebuild; run_in_background; resumable
# Every step stops the chain on failure. At most 4 engine processes at a time (one batch at a time, --jobs 4).
set -u
W=${0:A:h:h:h}
cd $W
PY=${F1_PY:-$W/.venv/bin/python}          # D-RS-A2-07f: F1_PY overrides
export PYTHONPATH=$W
R=${1:-$HOME/match_data/restructure_f1/rebuild}
GIT=(git -C $HOME/match_data/restructure_f1)
STATES=S0q_squeezed,S4_policed,S2_policed,S2_tolerated
H=${F1_H:-$HOME/match_data/retal_v2_runs/d438/runs_c_z10f_floor002}        # D-RS-A2-07f: F1_H overrides; 38d1447b at floor 0.02, every state, lo / hi / dummy
REFMAP="S2_tolerated=$H,S2_policed=$H,S0q_squeezed=$H,S4_policed=$H"
mkdir -p $R
log() { echo "$(date '+%F %T') $*" | tee -a $R/CHAIN.log; }

batch() {    # batch <table> <root> <floor> <firm draws> [<states>] [<cases>]
  $PY -m econ.west_econ.firms_run batch --table $1 --root $2 --floor $3 --firm-draws $4 --states ${5:-$STATES} --cases ${6:-dummy,lo,hi} --jobs 4 \
    || { log "STOP: batch $1 failed (see $2/logs)"; exit 1; }
}

pool() {     # pool <pool table> <root> [<k root>]
  local extra=()
  [[ -n ${3:-} ]] && extra=(--k-root $3)
  $PY econ/west_econ/pool_firms.py --table $1 --root $2 --out $2 --states $STATES --seeds 1,2,3,4,5 --ref-c $H --ref-k $H \
      --ref-map $REFMAP $extra > $2/pool.log 2>&1 || { log "STOP: pool $1 failed (see $2/pool.log)"; tail -20 $2/pool.log; exit 1; }
  log "pool $1 ok: $(grep -E 'gate|pool_firms \(' $2/pool.log | tr '\n' ' ' | cut -c1-300)"
}

log "F1 rebuild chain start (commit $(git rev-parse --short HEAD); root $R)"
batch k_main     $R/runs_k_main     0.02 0
batch k_notesla  $R/runs_k_notesla  0.02 0
pool main    $R/runs_k_main
pool notesla $R/runs_k_notesla
# D438-n G4: the control's pooled gate and manifest must be committed before the Z7 pool reads them
$GIT add -f $R/runs_k_main/*.csv $R/runs_k_main/*.json $R/runs_k_notesla/*.csv $R/runs_k_notesla/*.json
$GIT commit -q -m "F1 rebuild: D438-k controls pooled at 38d1447b floor 0.02 (runs_k_main, runs_k_notesla; D-RS-F1-03 (1))" \
  || { log "STOP: commit of the controls failed"; exit 1; }
log "controls committed: $($GIT rev-parse --short HEAD)"
batch z7_main    $R/runs_z7_main    0.02 1
batch z7_notesla $R/runs_z7_notesla 0.02 1
pool z7_main    $R/runs_z7_main    $R/runs_k_main
pool z7_notesla $R/runs_z7_notesla $R/runs_k_notesla
$GIT add -f $R/runs_z7_main/*.csv $R/runs_z7_main/*.json $R/runs_z7_notesla/*.csv $R/runs_z7_notesla/*.json
$GIT commit -q -m "F1 rebuild: Z7 firm tables pooled at 38d1447b floor 0.02 (D-RS-F1-03 (2))" || log "note: nothing new to commit"
# (3) decomposition: the D438-z10 allocator fix alone (38d1447b at 0.05), z7_notesla, lo, S0q / S4 (reported, not gated)
batch z7_notesla $R/runs_z10fix_z7_notesla 0.05 1 S0q_squeezed,S4_policed lo
log "F1 rebuild chain end"
