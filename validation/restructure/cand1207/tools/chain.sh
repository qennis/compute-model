#!/bin/zsh
# usage: chain.sh <seeds...> -- <commits...>: for each commit, export its tree (git archive, the evaluator's paths, grid outputs
# GRID*.csv excluded), one grid-path evaluation, then delete the tree. One tree on disk at a time; stops if the disk has < 4 GB free.
W=~/match_data/cand1207/waterfall
seeds=(); while [[ $1 != -- ]]; do seeds+=$1; shift; done; shift
for c in "$@"; do
  [[ -f $W/npz/${c}_grid_n2000_s${(j::)seeds}.npz ]] && { echo "have $c"; continue; }
  free=$(df -g ~ | awk 'NR==2{print $4}')
  (( free < 4 )) && { echo "STOP: disk ${free} GB free"; exit 1; }
  d=$W/trees/$c
  rm -rf $d; mkdir -p $d
  have=" $(git -C ~/MATCH ls-tree --name-only $c | tr '\n' ' ') "
  paths=()
  for p in model configs params params_resp params_retal params_smic params_ymtc params_econ params_china_econ params_levels analysis_plan docs/reorg/FIX_LOG.md library draws grid pipeline econ evidence/tables pyproject.toml; do
    [[ $have == *" ${p%%/*} "* ]] && paths+=$p
  done
  git -C ~/MATCH archive $c $paths | tar -x -C $d --exclude 'grid/GRID*.csv'
  $W/tool/ev.sh $c $seeds
  rm -rf $d
done
echo chain-done
