#!/bin/zsh
# usage: wf_chain.sh <commit> [--state NAME=r1,r2 ...]; exports the commit's tree (git archive) into ~/match_data/scratch_wfall/trees,
# takes the lock ~/match_data/locks/effect.slot1, runs wf_eval.py (grid path, seeds 1-5 x 2,000), releases the lock, deletes the tree.
c=$1; shift
S=~/match_data/scratch_wfall; HERE=${0:A:h}
tag=$c; [[ $# -gt 0 ]] && tag=${c}_states
out=$S/npz/${tag}.npz
[[ -f $out ]] && { echo "have $out"; exit 0; }
free=$(df -g ~ | awk 'NR==2{print $4}'); (( free < 4 )) && { echo "STOP: disk ${free} GB free"; exit 1; }
d=$S/trees/$c; rm -rf $d; mkdir -p $d
have=" $(git -C ~/MATCH ls-tree --name-only $c | tr '\n' ' ') "
paths=()
for p in model configs params params_resp params_retal params_smic params_ymtc params_econ params_china_econ params_levels analysis_plan docs/reorg/FIX_LOG.md library draws grid pipeline econ evidence/tables pyproject.toml; do
  [[ $have == *" ${p%%/*} "* ]] && paths+=$p
done
git -C ~/MATCH archive $c $paths | tar -x -C $d --exclude 'grid/GRID*.csv'
until mkdir ~/match_data/locks/effect.slot1 2>/dev/null; do sleep 20; done
trap 'rmdir ~/match_data/locks/effect.slot1 2>/dev/null' EXIT
while :; do f=$(awk '{print $2}' ~/match_data/memguard.status | sed 's/free=//;s/%//'); [[ $f -ge 35 ]] && break; echo "wait mem $f"; sleep 30; done
t=$(date +%s)
cd $d && NUMBA_NUM_THREADS=4 MATCH_WORKERS=2 PYTHONPATH=$d ~/MATCH/.venv-uv/bin/python $HERE/wf_eval.py --root $d --out $out.tmp.npz --n 2000 --seeds 1 2 3 4 5 "$@" > $S/logs/${tag}.log 2>&1 && mv $out.tmp.npz $out
rc=$?
rmdir ~/match_data/locks/effect.slot1 2>/dev/null; trap - EXIT
cd ~; rm -rf $d
echo "$c rc=$rc $(( $(date +%s)-t ))s"
