# E1 (D-HC-E1-02): central-value trace of service_local; usage: python service_local_central.py <repo root>
import sys; from pathlib import Path
ROOT=Path(sys.argv[1]); sys.path.insert(0,str(ROOT))
import numpy as np, yaml
from model import phase2
from model.core import apply_overrides, load_params, make_grid, values
from model.scenarios import variant_cfg
cfg=yaml.safe_load(open(ROOT/"configs/toy.yaml")); cfg["params_dir"]=str(ROOT/cfg["params_dir"])
table=apply_overrides(load_params(cfg["params_dir"]),cfg.get("overrides")); grid=make_grid(cfg["horizon"])
p=values(table)
print({k:p[k] for k in ["service.scanner.cover","service.scanner.cover_growth_q","service.scanner.cover_max","service.local_cover","service.local_lag_q"]})
def run(spec, **ov):
    c=variant_cfg(cfg,spec); m=dict(c["model"], **ov.pop("model",{})); c=dict(c,model=m)
    out,_=phase2.series(dict(p,**ov),dict(c,phase2=c["phase6"]),grid,[("M","TC")]); r=out["M","TC"]
    return r["relative_installed"], r["fade_loss_ai"]
for lab,spec,ov in [("default","default",{}),("service_local","service_local",{}),("sl cover1.0 lag0","service_local",{"service.local_cover":1.0,"service.local_lag_q":0}),
                    ("setup_mode recal","default",{"model":{"setup_mode":"recal"}}),("setup recal + sl 1.0/0","service_local",{"model":{"setup_mode":"recal"},"service.local_cover":1.0,"service.local_lag_q":0})]:
    m,f=run(spec,**ov); print(f"{lab:28s} months q4/8/12/16 {np.round(m[[4,8,12,16]],2)}  fade_loss_ai {np.round(f[[4,8,12,16]],3)}")
dr={k:p[k]*10 for k in p if k.startswith("svc.scanner_q1.") and k.endswith(".drift_q")}
m,f=run("default",**dr); print(f"{'drift x10 (cap check)':28s} months {np.round(m[[4,8,12,16]],2)} fade_loss_ai {np.round(f[[4,8,12,16]],3)}")
rc={k:1.0 for k in p if k.startswith("svc.scanner.") and k.endswith(".recal")}
m,f=run("service_local",**rc); print(f"{'sl rows as is, recal=1':28s} months {np.round(m[[4,8,12,16]],2)} fade_loss_ai {np.round(f[[4,8,12,16]],3)}")
m,f=run("default",**rc); print(f"{'no sl, recal=1':28s} months {np.round(m[[4,8,12,16]],2)} fade_loss_ai {np.round(f[[4,8,12,16]],3)}")
m,f=run("service_local",**rc,**{"service.local_cover":1.0,"service.local_lag_q":0}); print(f"{'sl 1.0/0, recal=1':28s} months {np.round(m[[4,8,12,16]],2)} fade_loss_ai {np.round(f[[4,8,12,16]],3)}")
