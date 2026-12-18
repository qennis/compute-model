"""The pack's ARTICLE_NUMBERS.csv on the final grid grid-20261209-bb59b233.
= the figure scripts' rows (at the final code), each export/GRID row re-derived here and checked, + rows they no longer emit,
recomputed here from the final GRID.csv / exports, + the side files ARTICLE_NUMBERS_<x>.csv (merged as build_pack.merge_side_files:
a key from two sources kept once when the values agree). Adds a status column.
Usage: python build_article_numbers.py FIGA_CSV OLD_CSV QEXPORT GRID_CSV OUT_CSV SIDE_CSV...
Run id / build wording from artfig/src/packenv.py (MATCH_BUILD, MATCH_GRID_RUN, MATCH_GRID_COMMIT; defaults = the 9 Dec pack)."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rgids import packenv  # noqa: E402

figa, old, qx, gcsv, out, *sides = sys.argv[1:]
RID = packenv.GRID_RUN  # default grid-20261209-bb59b233
S = (1, 2, 3, 4, 5)
ld = lambda c, k: np.concatenate([np.load(f"{qx}/{c}/s{s}.npz")[k] for s in S])  # noqa: E731
# FIGA_CSV may be "a.csv,b.csv": the first file's row wins for a key
_f = [pd.read_csv(x) for x in figa.split(",")]
_f[1:] = [d[~d.key.isin(set().union(*[set(e.key) for e in _f[: i + 1]]))] for i, d in enumerate(_f[1:])]
_f[1:] = [d[d.run_id.astype(str).ne(RID) | ~d.status.astype(str).str.contains("recomputed here|retired", na=False)] if "status" in d else d for d in _f[1:]]
N = pd.concat(_f, ignore_index=True)[list(_f[0].columns)]
O = pd.read_csv(old)
G = pd.read_csv(gcsv, low_memory=False)
N["status"] = ""


def chk(i, x, qs):
    """Re-derives row i's quantiles qs from the values x and sets its status (matches, or MISMATCH with the keys)."""
    x = np.asarray(x, float)
    bad = [
        k
        for k in qs
        if pd.notna(N.at[i, k])
        and not np.isclose(float(N.at[i, k]), np.quantile(x, {"p05": 0.05, "p25": 0.25, "p50": 0.5, "p75": 0.75, "p95": 0.95}[k]), atol=1e-9)
    ]
    N.at[i, "status"] = "final; re-derived from the final export: matches" if not bad else f"MISMATCH {bad}"


for i, r in N.iterrows():
    sc, srcc = str(r.source_column), str(r.scenario_state)
    if sc.startswith(("export delay_china_installed step", "realloc export delay_china_installed step")):
        st = int(sc.split()[-1])
        x = ld(srcc, "delay_china_installed")[:, st]
        chk(i, np.nan_to_num(x), ["p05", "p25", "p50", "p75", "p95"])
    elif sc.startswith(("export china_installed_total_", "realloc export china_installed_total_")):
        st = 8 if "2028" in str(r.date) else 16
        chk(i, ld(srcc, sc.split()[-1])[:, st], ["p05", "p25", "p50", "p75", "p95"])
    elif sc.startswith("export cut"):
        cut = ld("ndaa_fy27_final+retal_tc", "cut")
        if r.key == "cut_start_range":
            ok = cut.min() == r.p05 and cut.max() == r.p95
        else:
            ok = np.isclose(np.mean(cut == int(r.key[-1])), r.p50, atol=1e-9)
        N.at[i, "status"] = "final; re-derived from the final export cut: matches" if ok else "MISMATCH"
    elif sc.startswith("GRID.csv") and "realloc_cost" in sc:
        g = G[
            (G.combo == srcc.split(" ")[0])
            & (G.side == "china")
            & (G.axis == "usd")
            & (G.line == "realloc_cost")
            & (G.horizon.astype(str) == str(r.date).split(".")[0])
        ]
        ok = len(g) == 1 and all(np.isclose(float(g.iloc[0][k]), float(r[k]), equal_nan=True) for k in ("p05", "p95"))
        N.at[i, "status"] = "final; matches the final GRID.csv cell" if ok else "MISMATCH"
    elif "lead_years" in r.key or "lag(China, US)" in sc:
        N.at[i, "status"] = "final; named years-behind rule = the lagfix02 lookup (D-ART-A15-YB-01)"
    elif str(r.run_id).startswith("a2-rv2"):
        o = O[O.key == r.key]
        same = len(o) == 1 and all(
            np.isclose(float(o.iloc[0][k]), float(r[k]), equal_nan=True) for k in ("p05", "p50", "p95") if pd.notna(r[k]) or pd.notna(o.iloc[0][k])
        )
        N.at[i, "status"] = "unchanged: truce-retaliation run with no FY27 NDAA lever (the cut start does not enter)" if same else "changed vs _pre_a5"
    else:
        N.at[i, "status"] = f"final; figA ({r.run_id})"
# rows the figure scripts no longer emit
add = []
have = set(N.key)
for key, entry, h in [
    ("delay_match10323_q8", "match_ndaa10323", "q8"),
    ("delay_match10323_q16", "match_ndaa10323", "q16"),
    ("delay_overwatch10321_q8", "overwatch_ndaa10321", "q8"),
    ("delay_overwatch10321_q16", "overwatch_ndaa10321", "q16"),
    ("delay_remote10321e_q8", "remote_ndaa10321e", "q8"),
    ("delay_remote10321e_q16", "remote_ndaa10321e", "q16"),
    ("delay_csa10301_q8", "csa_ndaa10301", "q8"),
    ("delay_csa10301_q16", "csa_ndaa10301", "q16"),
    ("delay_ndaa_q8", "ndaa_fy27_final", "q8"),
    ("delay_ndaa_q16", "ndaa_fy27_final", "q16"),
    ("delay_ndaa_svcpod_q16", "match_ndaa10323_svcpod", "q16"),
]:
    if key in have:
        continue
    o = O[O.key == key].iloc[0].to_dict()
    g = G[(G.entry == entry) & (G.combo == entry) & (G.side == "china") & (G.axis == "months") & (G.line == "delay_installed") & (G.horizon == h)].iloc[0]
    o.update(
        p05=g.p05,
        p50=g.p50,
        p95=g.p95,
        run_id=RID,
        source_column=o["source_column"],
        status="final; recomputed here from the final GRID.csv cell (figA no longer emits it)",
    )
    add.append(o)
for key, combo, st in [
    ("delay_ndaa_fold_2028", "match_ndaa10323_fold+retal_tcf", 8),
    ("delay_ndaa_fold_2030", "match_ndaa10323_fold+retal_tcf", 16),
    ("delay_ndaa_standdown_2028", "match_ndaa10323_standdown+retal_tc", 8),
    ("delay_ndaa_standdown_2030", "match_ndaa10323_standdown+retal_tc", 16),
]:
    if key in have:
        continue
    o = O[O.key == key].iloc[0].to_dict()
    x = ld(combo, "delay_china_installed")[:, st]
    assert np.isfinite(x).all()
    q = np.quantile(x, [0.05, 0.25, 0.75, 0.95])
    o.update(p05=q[0], p25=q[1], p50=np.nan, p75=q[2], p95=q[3], run_id=RID, status="final; recomputed here from the final export (named state: range only)")
    add.append(o)
for key in ("cut_start_share_q0", "cut_start_share_q1"):
    o = O[O.key == key].iloc[0].to_dict()
    cut = ld("ndaa_fy27_final+retal_tc", "cut")
    o.update(
        p50=float(np.mean(cut == int(key[-1]))),
        run_id=RID,
        source_column="export cut (rint(scenario.cut_start_q) after the statutory floor)",
        status="retired by CUTSTART: no run starts before 2027Q3 (share 0); do not quote",
    )
    add.append(o)
cols = [c for c in O.columns if not c.endswith(".1") and c not in ("scenario/state", "run id", "source column")]
M = pd.concat([N, pd.DataFrame(add)[[c for c in cols if c in add[0]] + ["status"]]], ignore_index=True)
# side files
SD = []
for p in sides:
    d = pd.read_csv(p).rename(columns={"scenario/state": "scenario_state", "run id": "run_id", "source column": "source_column"})
    if "status" not in d:
        d["status"] = "final; " + p.split("/")[-1]
    SD.append(d)
M = pd.concat([M] + SD, ignore_index=True)
num = M[["p05", "p50", "p95"]].apply(pd.to_numeric, errors="coerce")
drop = []
for k, ix in M[M.duplicated("key", keep=False)].groupby("key").groups.items():
    v = num.loc[ix].to_numpy(float)
    if np.allclose(v, v[0], atol=1e-9, equal_nan=True):
        drop += list(ix[1:])
    else:
        raise SystemExit(f"duplicate key with different values: {k} {v}")
M = M.drop(index=drop)
# start-quarter shares dated by quarter label; one wording for each build id (below)
QL = {0: "2027Q1", 1: "2027Q2", 2: "2027Q3", 3: "2027Q4", 4: "2028Q1", 5: "2028Q2"}
for i in M.index[M.key.str.match(r"cut_start_share_q\d$")]:
    M.at[i, "date"] = QL[int(M.at[i, "key"][-1])]
M["quantity"] = (
    M.quantity.astype(str).str.replace(" (realloc_cost)", "", regex=False).str.replace(" (retal_tc)", "", regex=False)
)  # published text: no raw state names
M["quantity"] = M.quantity.str.replace("draws per scenario in the canonical grid", "draws per scenario in the grid", regex=False)
M["quantity"] = M.quantity.str.replace("(all of the above)", "(all modelled provisions)", regex=False)
# model-scale facts from figures/A17_data.csv (a17_methods.facts() at checkout fddc657e), not the figure-branch head c7aa4461
A17 = pd.read_csv(Path(sides[0]).parent / "figures" / "A17_data.csv", dtype=str).set_index("x")
CK = "checkout fddc657e (57576bbe merged into the figure branch)"
for i in M.index[M.run_id.astype(str).str.contains("c7aa4461")]:
    k = M.at[i, "key"]
    if k in A17.index:
        M.at[i, "p50"] = float(A17.at[k, "p50"])
    M.at[i, "run_id"] = CK
    M.at[i, "status"] = str(M.at[i, "status"]).replace("checkout c7aa4461", "checkout fddc657e")
Q16 = (
    "; q16 falls in 2031Q3-2032Q2, beyond the 2030 horizon; for cuts starting 2027Q4 or later it is at or after Sec. 10323's five-year sunset "
    "(Dec 2031 - Jan 2032), where the model keeps the controls on (savings-clause reading). Not for quotation: use the end-2030 columns."
)
for i in M.index[M.key.str.match(r"delay_.*_q16$")]:  # q16 is past the 2030 horizon: flagged not for quotation
    if Q16 not in M.at[i, "quantity"]:
        M.at[i, "quantity"] = M.at[i, "quantity"] + Q16
    if "do not quote" not in str(M.at[i, "status"]):
        M.at[i, "status"] = f"{M.at[i, 'status']}; do not quote"
M["run_id"] = M.run_id.astype(str).replace(
    {
        "checkout fddc657e": "checkout fddc657e (57576bbe merged into the figure branch)",
        "build bb59b233": "model code bb59b233 (grid outputs committed at 57576bbe)",
        f"build {packenv.BUILD}": packenv.build_words(),  # grid_figs' run_id f"build {BUILD}" (same as the line above by default)
    }
)
bad = M[M.status.str.contains("MISMATCH|changed vs", na=False)]
print(M.status.str.split(";").str[0].value_counts().to_string())
print("problems:", bad[["key", "status"]].to_string() if len(bad) else 0)
M.to_csv(out, index=False)
print(len(M), "rows")
