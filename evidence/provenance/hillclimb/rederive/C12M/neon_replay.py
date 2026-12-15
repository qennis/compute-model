"""NEON2022 replay (D341; pre-registration ~/match_comms/notes/briefs/NEON2022_PREREG.md v2, sha256 88696be9...; D341a, main's 105):
the 2022 neon shock on the West's months model, a backtest of C2's fab-gas channel. NOTHING here may run at 10,000 draws before the
lead files D341a; smoke tests at <= 50 draws only.

As registered (D341), with D341a's two depths:
- input neon (west.v4_retal.tai_chips), attached by a new in-memory case N22 (tai_chips cases[N22] = {neon: 1.0}, N22 in its scope);
  text {case: N22, cascade: 0}: no other input cut; model.west_case_texts on; west.neon.pre_cut 0 (as registered).
- west.neon.china_share overridden (in the in-memory table only; each row keeps its own draw's quantile) by the shock's share:
  DEPTH "H" (D341a headline, Bain-based: the 2022 shock as it reached the chip industry) 0.25|0.30|0.45;
  DEPTH "R" (D341 as registered: Ukraine's share of semiconductor-grade / world capacity) 0.45|0.55|0.70.
- every other row as drawn, with C2's seed and sampling; nothing tuned. Start: the model's cut step (scenario.cut_start_q = 2),
  standing for 2022Q1; length: the whole window.
- semantics A (primary: no target key; every buyer short, outbidding as drawn) and B (C2's target dc).
- the West's delay delay_west_installed of (M-mix, text), q quarters since the start; "2022Q4" = q 3, "2023Q4" = q 7; reported q 1-8.
Verdict, per depth, under A (B reported against the same bar): PASS if the median at q 3 and q 7 is <= 0.25 months AND the share of
draws above 1.0 month is <= 10% at both; else FAIL. Judging (D341/main's 105): the outcome record is "no loss reported ex post"
(grade C); a PASS is labelled WEAK, never validation; with no outcome record the verdict is INCONCLUSIVE (OUTCOME env: c | none).
usage (cwd = a clean worktree at the stated commit): N_DRAWS=50 OUTCOME=c python -I <this file> OUTDIR"""
import copy, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid                         # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model import phase2                                                                # noqa: E402
from gaprun_t import item_cfg                                                           # noqa: E402

N = int(os.environ.get("N_DRAWS", "50"))
OUTCOME = os.environ.get("OUTCOME", "c")         # c: "no loss reported ex post" (grade C); none: no outcome record found
PREREG_SHA = "88696be909190b75256e323e05f61e58ca10c4e9523d8e6ae286c5e82cfcf099"
CUT = 2
DEPTHS = {"H": ("0.25", "0.30", "0.45"), "R": ("0.45", "0.55", "0.70")}
BAR_MED, BAR_TAIL, TAIL_SHARE = 0.25, 1.0, 0.10
QS = list(range(1, 9))


def with_range(table, row, v):
    t = table.copy()
    t.loc[row, ["value_low", "value_central", "value_high"]] = list(v)
    return t


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = git("status", "--porcelain", "--untracked-files=no").split()
    assert not changed, f"run from a clean worktree ({changed})"
    prereg = Path.home() / "match_comms/notes/briefs/NEON2022_PREREG.md"
    sha = hashlib.sha256(prereg.read_bytes()).hexdigest()
    assert sha == PREREG_SHA, f"the pre-registration changed after filing ({sha})"
    prov = dict(commit=git("rev-parse", "HEAD").strip(), runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                prereg_sha256=sha, draws=N, outcome=OUTCOME)
    t0 = time.time()
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    cfg0["stochastic"]["draws"] = N
    tai = copy.deepcopy(cfg0["west"]["v4_retal"]["tai_chips"])
    tai["cases"]["N22"] = {"neon": 1.0}
    tai["scope"] = list(tai["scope"]) + ["N22"]
    cfg0["west"] = dict(cfg0["west"], v4_retal=dict(cfg0["west"]["v4_retal"], tai_chips=tai))
    texts = {"N22A": {"label": "2022 neon shock, all buyers (A)", "case": "N22", "cascade": 0},
             "N22B": {"label": "2022 neon shock, C2's target dc (B)", "case": "N22", "target": "dc", "cascade": 0}}
    table0 = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")),
                             {"scenario.cut_start_q": CUT, "west.neon.pre_cut": 0.0})
    grid = make_grid(cfg0["horizon"])
    rows, verdicts = [], []
    for d, v in DEPTHS.items():
        table = with_range(table0, "west.neon.china_share", v)
        it = dict(name=f"n22{d}", pairs=[["M-mix", n] for n in texts], variant="ndaa_text_measures",
                  variants_also=[{"measures": []}, {"west_case_texts": "on"}], retaliation_extra=texts, series=["delay_west_installed"])
        _, _, stack, _ = phase2.ensemble(table, item_cfg(cfg0, it), grid, keep=["delay_west_installed", "d_west"])
        for n in texts:
            W = stack[("M-mix", n)]["delay_west_installed"]
            np.save(OUT / f"west_{d}_{n}.npy", W)
            for q in QS:
                x = W[:, q]
                rows.append(dict(depth=d, china_share=" | ".join(v), semantics=n[-1], q_since_start=q, median=np.median(x),
                                 p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(), share_gt_025=(x > BAR_MED).mean(),
                                 share_gt_1=(x > BAR_TAIL).mean(), n=len(x)))
            ok = all(np.median(W[:, q]) <= BAR_MED and (W[:, q] > BAR_TAIL).mean() <= TAIL_SHARE for q in (3, 7))
            if OUTCOME == "none":
                label = "INCONCLUSIVE (no outcome record); model numbers reported"
            else:
                label = "WEAK PASS (against 'no loss reported ex post', grade C; not a validation)" if ok else "FAIL (the gas channel is overstated against the record)"
            verdicts.append(dict(depth=d, semantics=n[-1], role=("headline (D341a)" if d == "H" else "as registered (D341)") +
                                 ("; primary" if n.endswith("A") else "; C2 semantics, reported"), passes_bar=ok, verdict=label,
                                 median_q3=float(np.median(W[:, 3])), median_q7=float(np.median(W[:, 7])),
                                 share_gt1_q3=float((W[:, 3] > 1).mean()), share_gt1_q7=float((W[:, 7] > 1).mean())))
        del stack
    R = pd.DataFrame(rows); R.to_csv(OUT / "NEON2022_RESULTS.csv", index=False, float_format="%.4f")
    V = pd.DataFrame(verdicts); V.to_csv(OUT / "NEON2022_VERDICTS.csv", index=False, float_format="%.4f")
    with open(OUT / "neon_meta.json", "w") as f:
        json.dump(dict(prov, wall_s=round(time.time() - t0, 1), depths=DEPTHS, bars=dict(median=BAR_MED, tail=BAR_TAIL, share=TAIL_SHARE)), f, indent=1)
    pd.set_option("display.width", 250)
    print(json.dumps(prov)); print(V.round(3).to_string(index=False))
    print(R.pivot_table(index=["depth", "semantics"], columns="q_since_start", values="median").round(3).to_string())


if __name__ == "__main__":
    main()
