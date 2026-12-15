# E1 (D-HC-E1-01, OQ-152): domestic share of the litho fleet by year, 100 draws, seed 4242; usage: python domestic_litho_share.py <repo root>
import sys; from pathlib import Path
ROOT=Path(sys.argv[1]); sys.path.insert(0,str(ROOT))
import numpy as np, yaml
from model import china, phase2, batch
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
cfg=yaml.safe_load(open(ROOT/"configs/toy.yaml")); cfg["params_dir"]=str(ROOT/cfg["params_dir"])
table=apply_overrides(load_params(cfg["params_dir"]),cfg.get("overrides")); grid=make_grid(cfg["horizon"])
names,X=sample(table,100,4242,*sampling_args(cfg)); P=batch.values_batch(table,names,X)
allied=phase2.specs(dict(cfg,phase2=cfg["phase6"]))[0]
yrs=[2028.0,2029.0,2029.75,2030.0]; idx=[int(np.argmin(abs(grid.year-y))) for y in yrs]
out={"base":[], "M":[]}; cuts=[]
for i in range(100):
    p=phase2.derived(batch.draw(P,i),cfg); b=china.simulate(p,cfg,grid); m=china.simulate(p,cfg,grid,allied["M"],base=b)
    cuts.append(grid.year[grid.cut_step(p)])
    for k,r in (("base",b),("M",m)):
        W,D=r["N"]["litho"]["W"],r["N"]["litho"]["D"]; out[k].append((D/(W+D))[idx])
print("cut year p05/p50/p95", np.percentile(cuts,[5,50,95]))
for k,v in out.items():
    v=np.array(v); print(k, "years", yrs); print("  domestic share of litho fleet p50", np.round(np.median(v,0),4), " p95", np.round(np.percentile(v,95,0),4))
