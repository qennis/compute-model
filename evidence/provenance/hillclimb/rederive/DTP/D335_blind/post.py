import sys, yaml, numpy as np
sys.path.insert(0, sys.argv[1]); W=sys.argv[1]
from model import china
from model.core import load_params, values, make_grid
cfg=yaml.safe_load(open(W+'/configs/toy.yaml')); t=load_params(W+'/'+cfg['params_dir']); grid=make_grid(cfg['horizon'])
p0=values(t)
over={f"etch.esc_d.{k}": p0[f"etch.esc.{k}"] for k in ("k","mean_yr","n","r","omega_q","pi","cover_scale","dom_share0","dom_share_end","dom_start_yr","dom_end_yr","alpha","delta_q","r_keep")}
over |= {"etch.esc_d.fleet_share":0.4,"etch.esc_d.lever":"JP","etch.alpha_tool":0.0,"etch.headroom":0.3}
p=values(t, over)
c=dict(cfg, model=cfg["model"]|{"dom_tool_upkeep":True,"sunset":False,"surge":False,"repair_mode":"constant","fleet_split":False,"leaky_cuts":False})
base=china.simulate(p,c,grid); sc=china.simulate(p,c,grid,{"JP":1.0},base=base)
u=sc["util"]["etch"]; print("util", np.round(u[:28],4).tolist()); print("bind", sc["bind"][:28])
src=open('hand_calc_B.py').read().replace("expo=1.0 if up>0 else 0.0","expo=(UT[t] if not policy else 1.0) if up>0 else 0.0").replace("m0,a0,d0,S0,f0=run(True)","UT=%r\nm0,a0,d0,S0,f0=run(True)"%u.tolist())
exec(src)
for s in (10,18,26): print(s, "hand(with model util)", down[s]/N[s], "model", 1-sc["U"]["etch"]["D"][s]/sc["N"]["etch"]["D"][s])
