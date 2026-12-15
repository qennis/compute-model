"""RN-04 (main's 044; verify_rn.csv RN-04; RENTF addendum RRENTF-101..105): the rule's months at end-2028 / 2030 / 2032 / 2035 under
the PROPOSED nonfab.rented.growth_q_near / growth_q_late rows against the current ones. No row is applied: the ranges are set in
the in-memory table only (each row keeps its own uniform, so the comparison is per draw on the same draws).

Rows (low | central | high):
  current      near -0.05|0.03|0.1   late -0.1|0|0.08     (params/ as registered at the run's commit; asserted)
  P            near -0.05|0.05|0.1   late -0.1|0.06|0.14  (the RN-04 proposal, RRENTF-104 / 105, on RENTF_VERIFY.md's corrected reading)
  P_late03     near -0.05|0.05|0.1   late -0.1|0.03|0.14  (the sensitivity central 0.03)
  late_only    near as current       late as P            (attribution: the late row alone)
  near_only    near as P             late as current      (attribution: the near row alone)
The rule's months: side_cal's rule|installed (main's runs_framing tools), on the calendar from 2027Q1: 3 x bseries.lag of the
installed (frontier-usable under the default stock_def) level with the rule drawn against rented_rule none, no MATCH; article basis
(ndaa_text_measures + {measures: []}; the C-B branch is not read without MATCH, so F only); scenario.cut_start_q 2 as the
article basis holds it. Two bases for the rule: 'drawn' (the article's, as registered) and 'prob1' (nonfab.rented.rule_prob held
at 1, the verifier's rule-pack setup).
Reported per variant and basis: median [p25, p75] at k 7 / 15 / 23 / 35 (end-2028 / 2030 / 2032 / 2035) and the per-draw difference
against current.
Dummy (main's 108 rule): RN04_DUMMY=1 sets nonfab.rented.share and conv.rent_stock0 to 0|0|1e-9 (no rented additions and no leased
starting stock: the rule has nothing to remove; every month should be about 0).
usage (cwd = a clean worktree at the FIXED commit the lead names): N_DRAWS=1000 python -I <this file> OUTDIR
env: N_DRAWS (default 1000, at most 1000), MAIN_TOOLS, RN04_ALLOW_DIRTY, RN04_DUMMY."""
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

N = int(os.environ.get("N_DRAWS", "1000"))
assert 0 < N <= 1000, "RN-04 is measured at <= 1000 draws (main's 044)"
DUMMY = bool(os.environ.get("RN04_DUMMY"))
CUT = 2
KEY = {"end-2028": 7, "end-2030": 15, "end-2032": 23, "end-2035": 35}
NEAR, LATE = "nonfab.rented.growth_q_near", "nonfab.rented.growth_q_late"
CURRENT = {NEAR: ("-0.05", "0.03", "0.1"), LATE: ("-0.1", "0", "0.08")}
P = {NEAR: ("-0.05", "0.05", "0.1"), LATE: ("-0.1", "0.06", "0.14")}
VARIANTS = {"current": {}, "P": P, "P_late03": {NEAR: P[NEAR], LATE: ("-0.1", "0.03", "0.14")}, "late_only": {LATE: P[LATE]}, "near_only": {NEAR: P[NEAR]}}
BASES = {"drawn": {}, "prob1": {"nonfab.rented.rule_prob": 1}}


def with_range(table, rows):
    t = table.copy()
    for r, v in rows.items():
        assert r in t.index, r
        t.loc[r, ["value_low", "value_central", "value_high"]] = list(v)
    return t


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(), n=len(x))


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = sorted(l[3:] for l in git("status", "--porcelain", "--untracked-files=no").splitlines())
    if changed and not os.environ.get("RN04_ALLOW_DIRTY"):
        sys.exit(f"rn04_runner: the run tree has changes ({changed}); run from a clean worktree at the fixed commit")
    prov = dict(commit=git("rev-parse", "HEAD").strip(), changed=changed, diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), draws=N, dummy=DUMMY, variants=VARIANTS, bases=BASES)
    t0 = time.time()
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    cfg0["stochastic"]["draws"] = N
    table0 = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")), {"scenario.cut_start_q": CUT})
    reg = {r: tuple(str(float(table0.at[r, k])) for k in ("value_low", "value_central", "value_high")) for r in (NEAR, LATE)}
    assert reg == {r: tuple(str(float(x)) for x in v) for r, v in CURRENT.items()}, f"params/ rows are not the current ones: {reg}"
    if DUMMY:
        table0 = with_range(table0, {"nonfab.rented.share": ("0", "0", "1e-9"), "conv.rent_stock0": ("0", "0", "1e-9")})
    grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps
    it = dict(name="rn04", pairs=[["M", "R0"]], variant="ndaa_text_measures", variants_also=[{"measures": []}])
    cfg = item_cfg(cfg0, it)
    cfgn = item_cfg(cfg0, dict(it, variants_also=[{"measures": []}, {"rented_rule": "none"}]))
    assert cfg["model"]["rented_rule"] == "drawn" and cfgn["model"]["rented_rule"] == "none"
    basis = phase2.lag_basis(cfg)
    res = {}
    for bn, bo in BASES.items():
        for vn, rows in VARIANTS.items():
            table = apply_overrides(with_range(table0, rows), bo) if bo else with_range(table0, rows)
            params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
            Pb = bseries.derived(values_batch(table, params, X), cfg)
            assert (np.asarray(bseries.cut_steps(Pb, grid)) == CUT).all()
            zr, zn = bseries._china(Pb, cfg, grid), bseries._china(Pb, cfgn, grid)
            res[bn, vn] = 3 * bseries.lag(bseries._level(zr, "installed")[:, qs], bseries._level(zn, "installed")[:, qs], basis)[0]
            del Pb, zr, zn
            print(f"[rn04] {bn} {vn} done in {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(OUT / f"rn04{'_DUMMY' if DUMMY else ''}.npz", **{f"{b}|{v}": x for (b, v), x in res.items()})
    rows = []
    for (bn, vn), x in res.items():
        for lab, k in KEY.items():
            rows.append(dict(basis=bn, variant=vn, quarter=lab, kind="rule months", **stats(x[:, k])))
            if vn != "current":
                rows.append(dict(basis=bn, variant=vn, quarter=lab, kind="per draw: variant - current", **stats(x[:, k] - res[bn, "current"][:, k])))
    R = pd.DataFrame(rows)
    tag = "_DUMMY" if DUMMY else ""
    R.to_csv(OUT / f"RN04_RESULTS{tag}.csv", index=False, float_format="%.4f")
    with open(OUT / f"rn04_meta{tag}.json", "w") as f:
        json.dump(dict(prov, wall_s=round(time.time() - t0, 1)), f, indent=1)
    R["cell"] = R.apply(lambda r: f"{r['median']:.2f} [{r.p25:.2f}, {r.p75:.2f}]", axis=1)
    pd.set_option("display.width", 250)
    print(json.dumps({k: v for k, v in prov.items() if k not in ("variants", "bases")}))
    print(R.pivot_table(index=["basis", "kind", "variant"], columns="quarter", values="cell", aggfunc="first")[list(KEY)].to_string())
    if DUMMY:
        print(f"DUMMY mode: no output is a result. Largest |median|: {float(R['median'].abs().max()):.3g}")


if __name__ == "__main__":
    main()
