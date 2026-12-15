"""DOMW runner (D339; main's 099/102): China's domestic starting tool base on main's article basis, as a measurement of the variant;
no default changes. The lead runs the 10k; smoke ONLY in dummy mode (main's 108 rule), DOMW_DUMMY=1.

Basis, as the LU/DTP/C12 runners (main's runs_framing side_cal.py / post_framing.py, D307): ndaa_text_measures + {measures: []};
F = C-B-fast, S = + cert_scenario C-B-slow; slice central/defect (gaprun_t.item_cfg); scenario.cut_start_q held at 2 (2027Q3;
asserted); the remote-access rule drawn; calendar quarters from 2027Q1; installed level; end-2028 / 2030 / 2032 (k 7, 15, 23).
States (model settings; D339's variants as registered at 528b6a3):
  D     default (dom_n0 none)                     A    dom_n0 share (sub-variant (a): the D stock immune to parts cuts)
  B     dom_n0 share + dom_n0_tied (sub-variant (b): US RF and JP chucks on the D etch tools)
  V     hbm_parts_vendor                          AV   dom_n0 share + hbm_parts_vendor
Each state is its own model: its no-MATCH baselines (rule drawn / rule none) are computed under its own settings (D339 changes the
starting fleet, so the baselines are not shared), on the same draws (one sample: the states differ by settings only).
Outputs per state and allied text (M = none, M-mix, M-full): MATCH alone (side_cal's match_given_rule_cal), the rule alone
(rule|installed), both joint (both_joint, M-mix); levels and per-draw differences from D (median, middle half, share < 0 and > 0).
Checks: the cut step; dom_n0 with every <g>.dom_n0_share held at 0 equals D (D339's bar), run in dummy mode.
DUMMY mode (DOMW_DUMMY=1): every <g>.dom_n0_share held at 0 AND the allied text replaced by a synthetic no-cut text (M with every
lever at 0), so no output can be read as a result; it exercises the states' code paths and checks the zero-share bar.
usage (cwd = a clean worktree at the stated commit): N_DRAWS=10000 python -I <this file> OUTDIR [F S]"""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2                                                       # noqa: E402
from gaprun_t import item_cfg                                                           # noqa: E402

N = int(os.environ.get("N_DRAWS", "50"))
DUMMY = bool(os.environ.get("DOMW_DUMMY"))
CUT = 2
KEY = {"end-2028 (2028Q4)": 7, "end-2030 (2030Q4)": 15, "end-2032 (2032Q4)": 23}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}
BASIS = {"F": [{"measures": []}], "S": [{"measures": []}, SLOW]}
STATE = {"D": {}, "A": {"dom_n0": "share"}, "B": {"dom_n0": "share", "dom_n0_tied": True}, "V": {"hbm_parts_vendor": True},
         "AV": {"dom_n0": "share", "hbm_parts_vendor": True}}
ALLIED = ["M", "M-mix", "M-full"]
ZERO_LEVERS = {"US": 0, "NL": 0, "JP": 0, "KR": 0, "SG": 0, "JPX": 0, "CHIPS": 0}


def cal_lag(z1, z0, basis, qs):
    return 3 * bseries.lag(bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs], basis)[0]


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(),
                share_lt0=(x < -1e-9).mean(), share_gt0=(x > 1e-9).mean(), n=len(x))


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    bases = sys.argv[2:] or ["F", "S"]
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = git("status", "--porcelain", "--untracked-files=no").split()
    assert not changed, f"run from a clean worktree ({changed})"
    prov = dict(commit=git("rev-parse", "HEAD").strip(), runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), draws=N,
                dummy=DUMMY)
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    cfg0["stochastic"]["draws"] = N
    table = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
    hold = {"scenario.cut_start_q": CUT}
    if DUMMY:
        hold.update({r: 0.0 for r in table.index if r.endswith(".dom_n0_share")})
    table = apply_overrides(table, hold)
    grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps
    rows, checks = [], []
    for b in bases:
        t0 = time.time()
        res = {}
        for st, settings in STATE.items():
            it = dict(name=f"domw_{b}_{st}", pairs=[["M", "R0"]], variant="ndaa_text_measures", variants_also=BASIS[b] + [settings])
            cfg = item_cfg(cfg0, it)
            cfgn = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + [settings, {"rented_rule": "none"}]))
            assert cfg["model"]["rented_rule"] == "drawn" and cfgn["model"]["rented_rule"] == "none"
            params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
            P = bseries.derived(values_batch(table, params, X), cfg)
            assert (np.asarray(bseries.cut_steps(P, grid)) == CUT).all()
            basis = phase2.lag_basis(cfg)
            zr, zn = bseries._china(P, cfg, grid), bseries._china(P, cfgn, grid)
            res[st, "rule", "rule"] = cal_lag(zr, zn, basis, qs)
            allied, _, _ = phase2.specs(cfg)
            for a in ALLIED:
                cA = {**allied[a], **ZERO_LEVERS} if DUMMY else allied[a]
                za = bseries._china(P, cfg, grid, cA, zr)
                res[st, a, "alone"] = cal_lag(za, zr, basis, qs)
                if a == "M-mix":
                    res[st, a, "both_joint"] = cal_lag(za, zn, basis, qs)
                del za
            del zr, zn, P
        np.savez_compressed(OUT / f"domw_{b}.npz", **{"|".join(k): v for k, v in res.items()})
        for (st, a, what), x in res.items():
            for lab, k in KEY.items():
                rows.append(dict(basis=b, state=st, allied=a, measure=what, quarter=lab, kind="level", **stats(x[:, k])))
                if st != "D":
                    rows.append(dict(basis=b, state=st, allied=a, measure=what, quarter=lab, kind=f"per-draw {st} - D",
                                     **stats(x[:, k] - res["D", a, what][:, k])))
        if DUMMY:   # D339's bar: dom_n0 with every share at 0 equals off
            for a in ["rule"] + ALLIED:
                w = "rule" if a == "rule" else "alone"
                checks.append(dict(basis=b, check=f"A (shares 0) vs D, {a} {w}", value=float(np.abs(res["A", a, w] - res["D", a, w]).max()), expected="0"))
        print(f"[domw] {b} done in {time.time() - t0:.0f}s", flush=True)
        with open(OUT / "domw_meta.jsonl", "a") as f:
            f.write(json.dumps(dict(basis=b, states=STATE, wall_s=round(time.time() - t0, 1), **prov)) + "\n")
    tag = "".join(bases) + ("_DUMMY" if DUMMY else "")
    R = pd.DataFrame(rows); R.to_csv(OUT / f"DOMW_RESULTS_{tag}.csv", index=False, float_format="%.4f")
    C = pd.DataFrame(checks); C.to_csv(OUT / f"DOMW_CHECKS_{tag}.csv", index=False)
    print(json.dumps(prov))
    if DUMMY:
        print("DUMMY mode: no output is a result.")
        print(C.to_string(index=False))
        print("largest |level| in dummy mode (should be 0 for MATCH alone):", float(R[(R.kind == "level") & (R.measure == "alone")]["median"].abs().max()))


if __name__ == "__main__":
    main()
