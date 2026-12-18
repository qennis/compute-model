"""Sensitivity (scratch): factors with each split.<f>.g_near replaced by that draw's g_hist (2024-26 historical rate continued to the break)."""
import os, sys
os.environ.setdefault("MATCH_ROOT", str(__import__("pathlib").Path(__file__).resolve().parents[3]))
sys.path.insert(0, os.environ["MATCH_ROOT"]); sys.path.insert(0, os.path.join(os.environ["MATCH_ROOT"], "validation/pilz/wafer"))
from grid import build as gb
import ref_run
_orig=gb.batch_P
def patched(*a,**k):
    P=_orig(*a,**k)
    for f in ("ai_share","die_yield","pkg_yield","per_area"):
        P[f"split.{f}.g_near"]=P[f"split.{f}.g_hist"]
    return P
gb.batch_P=patched
for s in range(1,6):
    df=ref_run.run(s,2000,{"chip_gain_form":"factors"}); df.to_csv(f"{os.path.dirname(__file__)}/hist_s{s}.csv",index=False)
    print(s, df.delay_ndaa_2030.median(), df.dom_all_2030.median(), flush=True)
