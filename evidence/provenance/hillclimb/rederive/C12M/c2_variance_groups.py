"""C2 variance split, second pass (main's 097 item 2): the first pass (c2_decomp.py) found every West adjustment row's first-order share
carrying the copula factor sample.west_adjust.factor's signal (the rows of the `west_adjust` group are drawn coupled to it,
model.core.couple), so their shares overlap and do not add. Here, on the same 10,000 draws (core.sample with the run's seed and
sampling args, no model run; y = C2's West delay at end-2030 from c2_decomp_west.npz):
1. the factor's own share (and with its correlation row);
2. each row's share of what the factor leaves: Var(E[r | x]) / Var(y), r = y - E[y | factor, corr] (as voi.py's conditional value);
3. families of rows (main's list), each by one cross-fitted additive spline fit on its rows (pipeline.validation.evppi's spline_model
   and _cv_predict), scored as explained variance Var(y) - mean((y - g)^2), with and without the factor;
4. one joint additive fit on every family together: what the split explains in all.
usage (cwd = the clean worktree at 42b6ee8): python -I <this file> NPZ OUTDIR"""
import os, re, sys
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, sample, sampling_args, ranged, tied_rows   # noqa: E402
from model.scenarios import variant_cfg                                               # noqa: E402
from pipeline.validation.evppi import _cv_predict, spline_model                        # noqa: E402
from gaprun_t import item_cfg                                                         # noqa: E402

FAMILIES = [  # main's 097 item 2 list, then the rest; first match wins
    ("copula factor (west_adjust)", r"^sample\.west_adjust\."),
    ("depth (retal.*: TCB, C1 art. 4, cascade; TAI's depth is fixed at 1)", r"^retal\."),
    ("dc_share (the AI/data-centre share of each input)", r"\.dc_share(\.v4)?$"),
    ("rerouting and substitution speed (sub_cover, sub_end_yr, design_out, design_lag_q, resp_lag_q, alpha, reroute, soften)",
     r"\.(sub_cover|sub_end_yr|design_out|design_lag_q|resp_lag_q|alpha|reroute\w*|soften\w*|sub_full_q)(\.v4)?$"),
    ("stocks (stock_months)", r"\.stock(_months|_own)?(\.\w+)?$|^west\.v2\.stock"),
    ("the West's outbidding (outbid)", r"\.outbid"),
    ("China shares of each input (china_share, origin_share, exposure)", r"\.(china_share|origin_share|exposure)(\.v4)?$"),
    ("supply and gate (supply_ratio0, supply_own, gate, spare)", r"(supply|gate|spare)"),
    ("other West rows", r"^(west|node)\."),
    ("other rows (China side, sampling)", r".")]


def explained(X, y):
    g = _cv_predict(X, y, lambda: spline_model(X.shape[1]))
    return max(0.0, float(np.var(y) - np.mean((y - g) ** 2)))


def main():
    npz, out = sys.argv[1], Path(sys.argv[2])
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    N = 10000
    cfg0["stochastic"]["draws"] = N
    table = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")), {"scenario.cut_start_q": 2})
    cfg = item_cfg(cfg0, dict(name="v", pairs=[["M-mix", "R0"]], variant="ndaa_text_measures",
                              variants_also=[{"measures": []}, {"west_case_texts": "on"}]))
    params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
    y = np.load(npz)["C2"][:, 15 - 2]          # end-2030, q = 13 since the cut
    vy = float(np.var(y))
    Xd = pd.DataFrame(X, columns=params)
    tied = tied_rows(cfg)
    rg = ranged(table)
    rows = [c for c in Xd.columns if c in rg and Xd[c].std() > 0 and c not in tied]
    fam = {c: next(n for n, pat in FAMILIES if re.search(pat, c)) for c in rows}
    grades = pd.read_csv("evidence/tables/parameter_grades.csv")
    grades = grades.drop_duplicates("name").set_index("name")["grade"].to_dict()
    F = Xd[["sample.west_adjust.factor", "sample.west_adjust.corr"]].to_numpy()
    gF = _cv_predict(F, y, lambda: spline_model(2))
    r = y - gF
    res = [dict(level="factor", name="sample.west_adjust.factor (+ corr)", share=float(np.var(gF)) / vy)]
    # rows: own share and share of the residual; screened by a binned residual estimate, splines on the top 80
    def binned(x, z, bins=20):
        q = pd.qcut(x, bins, labels=False, duplicates="drop")
        m = pd.Series(z).groupby(q).agg(["mean", "var", "count"])
        return max(0.0, ((m["count"] * (m["mean"] - z.mean()) ** 2).sum() - m["var"].sum()) / len(z)) / vy
    scr = sorted(((binned(Xd[c].to_numpy(), r), c) for c in rows), reverse=True)[:80]
    for _, c in scr:
        x = Xd[c].to_numpy().reshape(-1, 1)
        res.append(dict(level="row", name=c, family=fam[c], grade=grades.get(c, ""),
                        share_given_factor=float(np.var(_cv_predict(x, r, lambda: spline_model(1)))) / vy,
                        share_own=float(np.var(_cv_predict(x, y, lambda: spline_model(1)))) / vy))
    rng = np.random.default_rng(1)
    floor = max(float(np.var(_cv_predict(rng.permutation(Xd[scr[0][1]].to_numpy()).reshape(-1, 1), r, lambda: spline_model(1)))) / vy
                for _ in range(20))
    # families: the top rows of each family (at most 40, by binned residual share) in one additive fit
    rank = {c: s for s, c in sorted(((binned(Xd[c].to_numpy(), r), c) for c in rows), reverse=True)}
    allcols = []
    for n, _ in FAMILIES:
        cols = sorted([c for c in rows if fam[c] == n], key=lambda c: -rank[c])[:40]
        if not cols:
            continue
        allcols += cols[:15]
        res.append(dict(level="family", name=n, n_rows=sum(fam[c] == n for c in rows), n_fitted=len(cols),
                        share_given_factor=explained(Xd[cols].to_numpy(), r) / vy, share_own=explained(Xd[cols].to_numpy(), y) / vy))
    allcols = list(dict.fromkeys(["sample.west_adjust.factor", "sample.west_adjust.corr"] + allcols))
    res.append(dict(level="joint", name=f"one additive fit on the factor and the top 15 rows of each family ({len(allcols)} rows)",
                    share=explained(Xd[allcols].to_numpy(), y) / vy))
    R = pd.DataFrame(res)
    R["noise_floor_rows"] = floor
    R.to_csv(out / "c2_variance_2030_groups_10k.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 90)
    print(f"var(y) {vy:.3f}  median {np.median(y):.3f}  floor {floor:.4f}")
    print(R[R.level != "row"].round(4).to_string(index=False))
    print(R[R.level == "row"].sort_values("share_given_factor", ascending=False).head(30).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
