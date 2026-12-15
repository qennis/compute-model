#!/bin/zsh
# usage: ev.sh <commit> [seeds...]; one grid-path evaluation (waterfall.py eval), run one at a time
c=$1; shift; seeds=(${@:-1 2 3 4 5})
W=~/match_data/cand1207/waterfall
out=$W/npz/${c}_grid_n2000_s${(j::)seeds}.npz
[[ -f $out ]] && { echo "have $out"; exit 0; }
while :; do f=$(awk '{print $2}' ~/match_data/memguard.status | sed 's/free=//;s/%//'); [[ $f -ge 35 ]] && break; echo "wait mem $f"; sleep 30; done
root=$W/trees/$c
t=$(date +%s)
cd $root && NUMBA_NUM_THREADS=4 MATCH_WORKERS=2 PYTHONPATH=$root ~/MATCH/.venv-uv/bin/python $W/tool/waterfall.py eval --root $root --path grid --n 2000 --seeds $seeds --out $out.tmp.npz > $W/logs/${c}_s${(j::)seeds}.log 2>&1 && mv $out.tmp.npz $out
echo "$c rc=$? $(( $(date +%s)-t ))s"
