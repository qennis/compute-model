"""LU runner (notes 023/024/027/072/073; block LU): the leak_units variant (C-A rows) and the C-B leakage floor as STATES on main's
article basis (D-HC-77 / D307), against a default run made here on the same draws. Neither is a default.

Basis, as main's runs_framing/tools/side_cal.py and post_framing.py (read them; this reuses gaprun_t.item_cfg and add_rows):
- the SA 6691 sec. 6040 text: variant ndaa_text_measures + {measures: []}; F = C-B-fast (the variant's own), S = + cert_scenario
  C-B-slow; slice central / defect (gaprun_t.item_cfg); MATCH's cut start held at 2027Q3 (scenario.cut_start_q = 2, in the
  in-memory table only; the cut step is asserted); the remote-access rule drawn (the default);
- calendar quarters from 2027Q1 (index 0), months (3 x quarters of lag on the installed level, bseries.lag at the config's basis);
  reported at 2028Q4 / 2030Q4 / 2032Q4 (k = 7, 15, 23);
- MATCH alone = side_cal's match_given_rule_cal for M (none), M-mix, M-full; both joint (mix) = side_cal's both_joint|M-mix;
  allied share per draw = (MATCH - MATCH with cert C-none) / MATCH where MATCH > 0.05 months (post_framing group 4).
- The floor rows join the `ally` sampling group in memory (stochastic.common.ally.up + "ally.leak_floor_cb.*"), as
  variant_snippet.yaml registers it; the .leak_units rows are tied to their value rows (core.tied_rows, in the patch).
States (model settings added to the basis; the harvest's rows are added in memory, on their own streams):
  D            default: full bite after the grandfather window (the article basis as it stands)
  U            leak_units {leak_rows: units} (reads only C-A's row and the floor row: expected equal to D on C-B)
  FV / FU      floor, tools only (cover tools), value / units, scope all (NL, JP on its own row, KR and SG copying NL)
  FVN / FUN    the same, scope NL (the Dutch lever only)
  FVA / FUA    floor on tools, parts and servicing (cover all: Dutch-style licensing of everything, B17-031-g1), scope all
  FVAN / FUAN  the same, scope NL
  CA_D / CA_U  the C-A own state (cert_scenario C-A, ca_layer own), default / leak_units: where C-A's rows are read at all.
Per-draw differences (each state against D; CA_U against CA_D; and the cover-all floors against the C-A own state, which they
approach) are computed draw by draw, then median and middle half (p25-p75).
Provenance: the commit, the sha256 of `git diff HEAD` of the run tree, the modified tracked files and the sha256 of
model_patch.diff go to lu_meta.jsonl. The run tree must be clean apart from the patch's files (LU_ALLOW_DIRTY=1 overrides, recorded).

Integrated code (D324 committed at 2f87127 and after): no patch is applied; the run tree must then be clean, the harvest's rows are in
params/ (add_rows only checks they carry the same values), and the meta records patch_applied false. The floor rows join
stochastic.common.ally in memory, as D324 states (configs/toy.yaml does not list them; under the default, floor off, they are unread).
FINAL_DUMMY=1 (main's 108 rule; C12M/final_hooks.py): no allied lever in text M, the rule not drawn: every level should be 0.
usage (cwd = a clean worktree at a stated commit; with model_patch.diff applied only before 2f87127): N_DRAWS=50 python -I <this file> OUTDIR [F S]
env: N_DRAWS (default 50), LU_STATES (default all), LU_EXTRA (JSON list of settings dicts added to the basis; diagnostics only),
MAIN_TOOLS (default ~/match_data/main_tools/runs_framing/tools), LU_ALLOW_DIRTY."""
import csv, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "C12M"))   # final_hooks (python -I does not add the script's folder)
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2                                                       # noqa: E402
from gaprun_t import item_cfg, add_rows                                                 # noqa: E402
import final_hooks as FH                                                                # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASES = sys.argv[2:] or ["F", "S"]
N = int(os.environ.get("N_DRAWS", "50"))
CUT_Q = 2
KEY = {"2028Q4": 7, "2030Q4": 15, "2032Q4": 23}
NONE_RULE = {"rented_rule": "none"}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}
EXTRA = json.loads(os.environ.get("LU_EXTRA", "[]"))     # diagnostics only: model settings added to every basis (not the article basis)
BASIS = {"F": [{"measures": []}] + EXTRA + FH.dummy_basis(), "S": [{"measures": []}, SLOW] + EXTRA + FH.dummy_basis()}
CA = {"cert_scenario": {"NL": "C-A", "JP": "C-A", "rest": "as_NL"}, "ca_layer": "own"}
ON = {"imposed_leak_floor": "on"}
UN = {"leak_rows": "units"}
NL = {"imposed_leak_floor_scope": "NL"}
ALLK = {"imposed_leak_floor_cover": "all"}
STATE = {"D": [], "U": [UN],
         "FV": [ON], "FU": [ON, UN], "FVN": [ON, NL], "FUN": [ON, UN, NL],
         "FVA": [ON, ALLK], "FUA": [ON, UN, ALLK], "FVAN": [ON, ALLK, NL], "FUAN": [ON, UN, ALLK, NL],
         "CA_D": [CA], "CA_U": [CA, UN]}
STATES = os.environ.get("LU_STATES", ",".join(STATE)).split(",")
# comparisons (state, reference): every state against D; CA_U against CA_D; the cover-all floors against the C-A own state
COMPARE = [(s, "D") for s in STATE if s != "D"] + [("CA_U", "CA_D"), ("FVA", "CA_D"), ("FUA", "CA_U")]
ALLIED = ["M", "M-mix", "M-full"]


def provenance():
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = sorted(l[3:] for l in git("status", "--porcelain", "--untracked-files=no").splitlines())
    patch = HERE / "model_patch.diff"
    patch_files = sorted({l[len("+++ b/"):].strip() for l in patch.read_text().splitlines() if l.startswith("+++ b/")})
    extra = [f for f in changed if f not in patch_files]
    if extra and not os.environ.get("LU_ALLOW_DIRTY"):
        sys.exit(f"lu_runner: the run tree has changes outside the patch ({extra}); run from a clean worktree (or LU_ALLOW_DIRTY=1)")
    return dict(commit=git("rev-parse", "HEAD").strip(), diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
                changed=changed, outside_patch=extra, patch_applied=bool(set(changed) & set(patch_files)), dummy=FH.DUMMY, patch_sha256=hashlib.sha256(patch.read_bytes()).hexdigest(),
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                harvest_sha256=hashlib.sha256((HERE / "harvest_leak_units.csv").read_bytes()).hexdigest())


def harvest_rows():
    """The harvest's rows as gaprun_t rows_extra (values as the derivations evaluate them)."""
    out = []
    for r in csv.DictReader(open(HERE / "harvest_leak_units.csv")):
        a = json.loads(r["args"])
        out.append(dict(param=r["param_id"], block=r["block"], value_low=a["value_low"], value_central=a["value_central"],
                        value_high=a["value_high"], unit=r["unit"], placeholder=r["placeholder"], ledger_id="", note=r["note"]))
    return out


PROV = provenance()
import model.cert as _cert                                                              # noqa: E402
assert hasattr(_cert, "FLOOR_ROWS") and hasattr(_cert, "floor_cover"), "model_patch.diff (this version) is not applied in the run tree"
cfg0 = FH.dummy_cfg(variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default"))
cfg0["stochastic"]["draws"] = N
ally = cfg0["stochastic"]["common"]["ally"]
ally["up"] = list(ally["up"]) + ["ally.leak_floor_cb.*"]          # variant_snippet.yaml piece 3
table0 = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
table = apply_overrides(add_rows(table0, harvest_rows()), {"scenario.cut_start_q": CUT_Q})
grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps


def cal_lag(z1, z0, basis):
    return 3 * bseries.lag(bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs], basis)[0]


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(),
                share_lt0=(x < -1e-9).mean(), share_gt0=(x > 1e-9).mean(), n=len(x))


rows, checks = [], []
for b in BASES:
    t0 = time.time()
    it = dict(name=f"lu_{b}", pairs=[["M", "R0"]], variant="ndaa_text_measures", variants_also=BASIS[b])
    cfgD = item_cfg(cfg0, it)
    cfgDn = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + [NONE_RULE]))
    assert cfgD["model"]["rented_rule"] == ("none" if FH.DUMMY else "drawn") and cfgDn["model"]["rented_rule"] == "none"
    params, X = sample(table, N, cfgD["stochastic"]["seed"], *sampling_args(cfgD))
    P = bseries.derived(values_batch(table, params, X), cfgD)
    assert (np.asarray(bseries.cut_steps(P, grid)) == CUT_Q).all()
    basis = phase2.lag_basis(cfgD)
    zr = bseries._china(P, cfgD, grid)
    zn = bseries._china(P, cfgDn, grid)
    res = {}
    cfgC = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + [{"cert_scenario": {"NL": "C-none", "JP": "C-none", "rest": "as_NL"}}]))
    alliedC, _, _ = phase2.specs(cfgC)
    for a in ALLIED:
        res[("Cnone", a, "alone")] = cal_lag(bseries._china(P, cfgC, grid, alliedC[a], zr), zr, basis)
    for st in STATES:
        cfg = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + STATE[st]))
        if st != "D":     # the no-MATCH baselines do not read the allied settings: checked, then shared
            d = np.abs(bseries._level(bseries._china(P, cfg, grid), "installed") - bseries._level(zr, "installed")).max()
            checks.append(dict(basis=b, check=f"{st}: no-MATCH baseline equals D's", value=float(d), expected="0"))
        allied, _, _ = phase2.specs(cfg)
        for a in ALLIED:
            za = bseries._china(P, cfg, grid, allied[a], zr)
            res[(st, a, "alone")] = cal_lag(za, zr, basis)
            if a == "M-mix":
                res[(st, a, "both_joint")] = cal_lag(za, zn, basis)
            del za
    np.savez_compressed(OUT / f"lu_{b}{FH.dtag()}.npz", **{"|".join(k): v for k, v in res.items()})
    for (st, a, what), x in res.items():
        if st == "Cnone":
            continue
        for lab, k in KEY.items():
            rows.append(dict(basis=b, state=st, allied=a, measure=what, quarter=lab, kind="level", **stats(x[:, k])))
            if what == "alone" and ("Cnone", a, "alone") in res:
                mm, off = x[:, k], res[("Cnone", a, "alone")][:, k]
                ok = mm > 0.05
                sh = 100 * (mm[ok] - off[ok]) / mm[ok]
                if sh.size:
                    rows.append(dict(basis=b, state=st, allied=a, measure="allied share % (MATCH - C-none) / MATCH", quarter=lab,
                                     kind=f"per draw, MATCH > 0.05 ({ok.sum()} of {N})", **stats(sh)))
    for st, ref in COMPARE:
        for a in ALLIED:
            for what in ("alone", "both_joint"):
                if (st, a, what) in res and (ref, a, what) in res:
                    d = res[(st, a, what)] - res[(ref, a, what)]
                    for lab, k in KEY.items():
                        rows.append(dict(basis=b, state=st, allied=a, measure=what, quarter=lab, kind=f"per-draw {st} - {ref}", **stats(d[:, k])))
                    if st.startswith("F") and ref == "D":
                        # the floor lets more through, so it should not raise MATCH's months; it does in a few early cells (a smaller
                        # pre-cut surge: surge_scope cut buys ahead the share the cut removes). Reported as measured, not a failure.
                        for lab, k in KEY.items():
                            checks.append(dict(basis=b, check=f"{st} vs D, {a} {what}, {lab}: share of draws where the floor raises the months",
                                               value=float((d[:, k] > 1e-9).mean()), expected="small (the surge effect; reported)"))
    for a in ALLIED:
        if ("U", a, "alone") in res:
            checks.append(dict(basis=b, check=f"U vs D, {a} alone: largest |difference| on the C-B route", value=float(np.abs(res[("U", a, "alone")] - res[("D", a, "alone")]).max()), expected="0"))
    print(f"[lu_runner] {b} done in {time.time() - t0:.0f}s", flush=True)
    with open(OUT / "lu_meta.jsonl", "a") as f:
        f.write(json.dumps(dict(basis=b, draws=N, states=STATES, extra=EXTRA, cut_start_q=CUT_Q, wall_s=round(time.time() - t0, 1), **PROV)) + "\n")

tag = "".join(BASES) + FH.dtag()
R = pd.DataFrame(rows)
R.to_csv(OUT / f"LU_RESULTS_{tag}.csv", index=False, float_format="%.4f")
C = pd.DataFrame(checks)
C.to_csv(OUT / f"LU_CHECKS_{tag}.csv", index=False)
print(json.dumps(PROV, indent=1))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 2000)
print(C[C.expected == "0"].to_string(index=False))
print(R[R.kind.str.startswith("per-draw")].round(3).to_string(index=False))
if FH.DUMMY:
    print(f"DUMMY mode: no output is a result. Largest |median| of any level row: {float(R[R.kind == 'level']['median'].abs().max()):.3g}")
