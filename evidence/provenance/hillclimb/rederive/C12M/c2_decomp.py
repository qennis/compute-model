"""C2 decomposition (main's 097, items 1 and 2): C2's West delay by input (each input alone; leave-one-out), the binding input per draw,
and a first-order variance split of C2's West delay at end-2030 over the rows the model draws. Basis and construction as c12_runner.py
(article basis F: SA 6691, C-B-fast; west_case_texts on; retaliation_c merged in memory; cut 2027Q3; installed; West delay
delay_west_installed of (M-mix, text) placed at the cut). The West's delay does not depend on the C-B branch (fast and slow give the
same West arrays to the bit in the 10k run), so F only.

Single-input and leave-one-out texts are built IN MEMORY as named variants (no config in the repo changes):
- an input named in C2's text (optics_module ... tungsten): alone = {case: C2_only, target: dc, <input>: C2's depth, cascade: C2's};
  case C2_only is in no channel's case list, so the case-attached inputs are off; leave-one-out = C2 without that key.
- an input C2 attaches by case through channel tai_chips (backend, legacy_chips, memory, neon, wf6, fabtool): alone = {case: C2_<input>,
  target: dc, cascade: C2's} with tai_chips' cases[C2_<input>] = {<input>: C2's depth} and C2_<input> added to its scope;
  leave-one-out = C2 with case C2_no_<input> (C2's case entries without that input).
- cascade: leave-one-out only (C2 with cascade 0); it scales knock-on cuts and has no effect of its own.
Binding input: the West block's own `bind` output (bwest: the input whose cover is lowest, or "gate") at the quarter, for C2.
Variance split: the repo's estimator, pipeline.validation.evppi.evppi_estimation (penalised cubic splines, 5-fold cross-fitted,
Var(E[Y|x]) / Var(Y)), on the rows the West's C2 run draws; screened first by a binned estimate (20 quantile bins) over every
ranged row, then the spline estimate on the top 60 and a noise floor from 20 permutations of the top row. Grades from
evidence/tables/parameter_grades.csv.
usage (cwd = a clean worktree at 42b6ee8): N_DRAWS=10000 python -I <this file> OUTDIR"""
import copy, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, ranged, tied_rows   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2                                                       # noqa: E402
from gaprun_t import item_cfg                                                           # noqa: E402

N = int(os.environ.get("N_DRAWS", "50"))
CUT = 2
KEY = {"end-2028 (2028Q4)": 7, "end-2030 (2030Q4)": 15, "end-2032 (2032Q4)": 23}
BASIS = [{"measures": []}, {"west_case_texts": "on"}]
META = {"label", "case", "target", "cascade"}


def calq(M, k):
    return np.zeros(M.shape[0]) if k < CUT else M[:, k - CUT]


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(), share_gt0=(x > 1e-9).mean(), n=len(x))


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = git("status", "--porcelain", "--untracked-files=no").split()
    assert not changed, f"run from a clean worktree ({changed})"
    prov = dict(commit=git("rev-parse", "HEAD").strip(), runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), draws=N)
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    cfg0["stochastic"]["draws"] = N
    rc = cfg0["phase6"]["retaliation_c"]
    C2 = dict(rc["C2"])
    tai = cfg0["west"]["v4_retal"]["tai_chips"]
    c2_case = dict(tai["cases"]["C2"])
    text_inputs = [k for k in C2 if k not in META]
    case_inputs = list(c2_case)
    texts = {"C2": C2}
    tai = copy.deepcopy(tai)
    for k in text_inputs:
        texts[f"only:{k}"] = {"label": f"C2, {k} alone", "case": "C2_only", "target": "dc", k: C2[k], "cascade": C2["cascade"]}
        texts[f"loo:{k}"] = {kk: v for kk, v in C2.items() if kk != k}
    for k in case_inputs:
        tai["cases"][f"C2_{k}"] = {k: c2_case[k]}
        tai["cases"][f"C2_no_{k}"] = {kk: v for kk, v in c2_case.items() if kk != k}
        tai["scope"] = list(tai["scope"]) + [f"C2_{k}", f"C2_no_{k}"]
        texts[f"only:{k}"] = {"label": f"C2, {k} alone", "case": f"C2_{k}", "target": "dc", "cascade": C2["cascade"]}
        texts[f"loo:{k}"] = dict(C2, case=f"C2_no_{k}")
    texts["loo:cascade"] = dict(C2, cascade=0)
    cfg0["west"] = dict(cfg0["west"], v4_retal=dict(cfg0["west"]["v4_retal"], tai_chips=tai))
    extra = {**rc, **{n.replace(":", "__"): t for n, t in texts.items() if n != "C2"}}
    table = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")), {"scenario.cut_start_q": CUT})
    # D340a: no override; west.wf6.china_share as registered in params/, recorded in the meta
    prov["wf6_china_share"] = "|".join(str(table.at["west.wf6.china_share", k]) for k in ("value_low", "value_central", "value_high"))
    grid = make_grid(cfg0["horizon"])
    names = list(texts)
    west = {}
    t0 = time.time()
    for i in range(0, len(names), 12):          # chunks of 12 texts (memory)
        chunk = names[i:i + 12]
        pairs = [["M-mix", n.replace(":", "__")] for n in chunk]
        it = dict(name="c2d", pairs=pairs, variant="ndaa_text_measures", variants_also=BASIS, retaliation_extra=extra,
                  series=["delay_west_installed"])
        cfg = item_cfg(cfg0, it)
        _, _, stack, _ = phase2.ensemble(table, cfg, grid, keep=["delay_west_installed", "d_west"])
        for n in chunk:
            west[n] = stack[("M-mix", n.replace(":", "__"))]["delay_west_installed"]
        del stack
        print(f"[c2_decomp] texts {i + len(chunk)}/{len(names)} in {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(OUT / "c2_decomp_west.npz", **{n.replace(":", "__"): v for n, v in west.items()})
    # 1. by input
    rows = []
    inputs = text_inputs + case_inputs
    for lab, k in KEY.items():
        full = calq(west["C2"], k)
        rows.append(dict(input="C2 (all)", kind="C2", quarter=lab, **stats(full)))
        for x in inputs:
            a, l = calq(west[f"only:{x}"], k), calq(west[f"loo:{x}"], k)
            rows.append(dict(input=x, kind="alone", quarter=lab, **stats(a)))
            rows.append(dict(input=x, kind="C2 minus leave-one-out (marginal)", quarter=lab, **stats(full - l)))
        rows.append(dict(input="cascade", kind="C2 minus leave-one-out (marginal)", quarter=lab, **stats(full - calq(west["loo:cascade"], k))))
        A = np.column_stack([calq(west[f"only:{x}"], k) for x in inputs])
        top = np.array(inputs)[A.argmax(axis=1)]
        none = A.max(axis=1) <= 1e-9
        for x in inputs + ["(no single input delays)"]:
            share = float(((top == x) & ~none).mean()) if x in inputs else float(none.mean())
            if share > 0:
                rows.append(dict(input=x, kind="largest single-input delay (share of draws)", quarter=lab, median=share, n=N))
        rows.append(dict(input="sum of single-input medians / C2 median", kind="additivity", quarter=lab,
                         median=float(np.median(A.sum(axis=1)) / max(np.median(full), 1e-12)), n=N))
    # binding input from the West block itself (C2)
    it = dict(name="c2b", pairs=[["M-mix", "C2"]], variant="ndaa_text_measures", variants_also=BASIS, retaliation_extra=extra)
    cfg = item_cfg(cfg0, it)
    params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
    P = bseries.derived(values_batch(table, params, X), cfg)
    _, rets, _ = phase2.specs(cfg)
    base_w = bseries._west(P, cfg, grid, None, None)
    w = bseries._west(P, cfg, grid, {**rets["C2"], "sunset": False}, base_w)
    bind = np.asarray(w["bind"])
    for lab, k in KEY.items():
        vals, cnt = np.unique(bind[:, k], return_counts=True)
        for v, c in sorted(zip(vals, cnt), key=lambda z: -z[1]):
            rows.append(dict(input=str(v), kind="binding constraint in the West block (share of draws)", quarter=lab, median=c / N, n=N))
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "c2_by_input_10k.csv", index=False, float_format="%.4f")
    # 2. variance split at end-2030
    from pipeline.validation.evppi import evppi_estimation
    y = calq(west["C2"], 15)
    rg = ranged(table)
    Xd = pd.DataFrame(X, columns=params)
    tied = tied_rows(cfg)
    cand = [c for c in Xd.columns if c in rg and Xd[c].std() > 0 and c not in tied]
    vy = y.var()

    def binned(x, bins=20):
        q = pd.qcut(x, bins, labels=False, duplicates="drop")
        m = pd.Series(y).groupby(q).agg(["mean", "var", "count"])
        between = (m["count"] * (m["mean"] - y.mean()) ** 2).sum() / len(y)
        noise = (m["var"] * 1).sum() / len(y)          # E of the bias: (bins/N) x within variance, summed
        return max(0.0, between - noise) / vy

    scr = sorted(((binned(Xd[c].to_numpy()), c) for c in cand), reverse=True)
    top = [c for _, c in scr[:60]]
    grades = pd.read_csv("evidence/tables/parameter_grades.csv")
    grades = grades[grades.context == "main"].set_index("name")["grade"].to_dict() if "context" in grades else {}
    rows2 = []
    for c in top:
        rows2.append(dict(row=c, share_spline=evppi_estimation(Xd[c].to_numpy(), y) / vy, share_binned=dict((n, s) for s, n in scr)[c],
                          grade=grades.get(c, ""), tied_twins=";".join(sorted(t for t, a in tied.items() if a == c))))
    rng = np.random.default_rng(1)
    floor = max(evppi_estimation(rng.permutation(Xd[top[0]].to_numpy()), y) for _ in range(20)) / vy
    V = pd.DataFrame(rows2).sort_values("share_spline", ascending=False)
    V["noise_floor"] = floor
    V.to_csv(OUT / "c2_variance_2030_10k.csv", index=False, float_format="%.4f")
    print(json.dumps(prov), f"var(y) {vy:.4f} median {np.median(y):.3f}", flush=True)
    with open(OUT / "c2_decomp_meta.json", "w") as f:
        json.dump(dict(prov, wall_s=round(time.time() - t0, 1), texts=names, text_inputs=text_inputs, case_inputs=case_inputs,
                       sum_top60_spline=float(V.share_spline.sum()), noise_floor=floor), f, indent=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(V.head(25).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
