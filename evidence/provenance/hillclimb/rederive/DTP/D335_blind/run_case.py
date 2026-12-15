import sys, yaml, numpy as np
sys.path.insert(0, sys.argv[1])
from model import china
from model.core import load_params, values, make_grid
W=sys.argv[1]
cfg=yaml.safe_load(open(W+'/configs/toy.yaml')); t=load_params(W+'/'+cfg['params_dir']); grid=make_grid(cfg['horizon'])
p0=values(t)
over={f"etch.esc_d.{k}": p0[f"etch.esc.{k}"] for k in ("k","mean_yr","n","r","omega_q","pi","cover_scale","dom_share0","dom_share_end","dom_start_yr","dom_end_yr","alpha","delta_q","r_keep")}
over |= {"etch.esc_d.fleet_share":0.4,"etch.esc_d.lever":"JP","etch.alpha_tool":0.0,"etch.headroom":0.3}
p=values(t, over)
for case, extra in (("A",{}),("B",{"leaky_cuts":False})):
    res={}
    for up in (True, False):
        c=dict(cfg, model=cfg["model"]|{"dom_tool_upkeep":up,"sunset":False,"surge":False,"repair_mode":"constant","fleet_split":False}|extra)
        base=china.simulate(p,c,grid); sc=china.simulate(p,c,grid,{"JP":1.0},base=base)
        res[up]=(base,sc)
    base,sc=res[True]; off=res[False][1]
    print("CASE",case,"util etch base min/max",base["util"]["etch"].min(),base["util"]["etch"].max(),"scen",sc["util"]["etch"].min(),sc["util"]["etch"].max(), "binds", set(sc["bind"]), set(base["bind"]))
    for s in (4,5,10,18,23,26):
        N=sc["N"]["etch"]["D"][s]; U=sc["U"]["etch"]["D"][s]
        print(s, grid.labels[s], f"N_D={N:.3f} U_D={U:.3f} down={N-U:.3f} share={(N-U)/N if N else 0:.5f} S={sc['S']['esc_d'][s]:.3f} inst={sc['installed']['esc_d'][s]:.3f} slots={sc['slots']['esc_d'][s]:.3f} m={sc['m']['esc_d'][s]:.3f} a={sc['a']['esc_d'][s]:.3f} m0={base['m']['esc_d'][s]:.3f} a0={base['a']['esc_d'][s]:.3f} baseU/N={base['U']['etch']['D'][s]:.3f}/{base['N']['etch']['D'][s]:.3f} offU={off['U']['etch']['D'][s]:.3f} chip_rate on/off={sc['chip_rate'][s]:.5f}/{off['chip_rate'][s]:.5f}")
