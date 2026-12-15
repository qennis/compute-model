"""DTP runner (main's note 028, reply 085; ~/match_comms/notes/briefs/DTP_PREREG.md): domestic toolmakers' imported subsystems
(model.dom_tool_parts lever, china.dom_kit) as STATES on main's article basis (D-HC-77 / D307), against a default made here on the
same draws, split by lever (US increment against JP; NL and KR have no rows) and by group. Never a default.

Basis exactly as the LU runner (evidence/provenance/hillclimb/rederive/LU/lu_runner.py) and main's runs_framing side_cal.py /
post_framing.py: ndaa_text_measures + {measures: []}; F = C-B-fast, S = + cert_scenario C-B-slow; slice central/defect
(gaprun_t.item_cfg); scenario.cut_start_q held at 2 (2027Q3; asserted); the remote-access rule drawn; calendar quarters from 2027Q1;
installed level; k = 7, 15, 23 (2028Q4, 2030Q4, 2032Q4); MATCH alone (match_given_rule_cal) for M, M-mix, M-full; both joint
(both_joint|M-mix); per-draw differences, median and middle half.

Rows: DTP/harvest_dtp.csv (dom_imp shares, stock_q, loc_q) added in memory (gaprun_t.add_rows: rows params/ lacks; a row params/
has must carry the same values), each on its own random stream, so holding a row at 0 moves that row only and the splits share
the draws.
States (settings and row holds on the basis):
  D               default (dom_tool_parts none)
  DEL             deliveries: dom_tool_parts lever, every row
  DEL_US / DEL_JP only that lever's share rows (the other lever's held at 0); the interaction DEL - DEL_US - DEL_JP is reported
  DEL_<group>     only that group's share rows (etch, track, litho, hbm_tsv, hbm_depo, hbm_bond, hbm_thin, hbm_metro)
  DEL_SCN         (only once FIX-100 is applied, detected from china.dom_kit's signature) DEL under dom_kit_clock scenario, the rule
                  before, so the fix's own effect is reported
  UPK / DELUPK    (only with DTP_UPKEEP=1, after D335/D335b are applied: model.dom_tool_upkeep builds D339's esc_d part, rows
                  etch.esc and etch.dom_esc.jp_share as registered) upkeep alone, and deliveries plus upkeep
Provenance (commit, sha256 of `git diff HEAD`, the changed files, sha256 of each patch in DTP_PATCHES) goes to dtp_meta.jsonl; the
run tree must hold no changes outside those patches (DTP_ALLOW_DIRTY=1 overrides, recorded).

usage (cwd = a clean worktree at a stated commit, patches applied): N_DRAWS=50 python -I <this file> OUTDIR [F S]
env: N_DRAWS (default 50), DTP_STATES (comma list; default all available), DTP_UPKEEP, DTP_PATCHES (colon-separated patch files),
MAIN_TOOLS (default ~/match_data/main_tools/runs_framing/tools), DTP_ALLOW_DIRTY."""
import csv, hashlib, inspect, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2, china                                                # noqa: E402
from gaprun_t import item_cfg, add_rows                                                 # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASES = sys.argv[2:] or ["F", "S"]
N = int(os.environ.get("N_DRAWS", "50"))
CUT_Q = 2
KEY = {"2028Q4": 7, "2030Q4": 15, "2032Q4": 23}
NONE_RULE = {"rented_rule": "none"}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}
BASIS = {"F": [{"measures": []}], "S": [{"measures": []}, SLOW]}
ALLIED = ["M", "M-mix", "M-full"]
UPKEEP = bool(os.environ.get("DTP_UPKEEP"))
PATCHES = [Path(x) for x in os.environ.get("DTP_PATCHES", "").split(":") if x]


def provenance():
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = sorted(l[3:] for l in git("status", "--porcelain", "--untracked-files=no").splitlines())
    allowed = {l[len("+++ b/"):].strip() for p in PATCHES for l in p.read_text().splitlines() if l.startswith("+++ b/")}
    extra = [f for f in changed if f not in allowed]
    if extra and not os.environ.get("DTP_ALLOW_DIRTY"):
        sys.exit(f"dtp_runner: the run tree has changes outside the stated patches ({extra}); use a clean worktree (or DTP_ALLOW_DIRTY=1)")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return dict(commit=git("rev-parse", "HEAD").strip(), diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
                changed=changed, outside_patches=extra, patches={str(p): sha(p) for p in PATCHES}, runner_sha256=sha(__file__),
                harvest_sha256=sha(HERE / "harvest_dtp.csv"))


def harvest_rows(path):
    out = []
    for r in csv.DictReader(open(path)):
        a = json.loads(r["args"])
        out.append(dict(param=r["param_id"], block=r["block"], value_low=a.get("value_low", ""), value_central=a.get("value_central", ""),
                        value_high=a.get("value_high", ""), unit=r["unit"], placeholder=r["placeholder"], ledger_id="", note=r["note"]))
    return out


PROV = provenance()
cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
cfg0["stochastic"]["draws"] = N
rows = harvest_rows(HERE / "harvest_dtp.csv")
if UPKEEP:      # D335b: the part is D339's esc_d, built by the setting; refuse a tree without the patch
    assert any(pc.get("name") == "esc_d" and "dom_tool_upkeep" in (pc.get("flag") if isinstance(pc.get("flag"), list) else [pc.get("flag")])
               for pc in cfg0["china"]["parts"]), "D335b is not applied (esc_d under dom_tool_upkeep)"
table0 = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
table = apply_overrides(add_rows(table0, rows), {"scenario.cut_start_q": CUT_Q})
SHARES = [r["param"] for r in rows if ".dom_imp." in r["param"]]
LEVERS = sorted({s.rsplit(".", 1)[1] for s in SHARES})
GROUPS = sorted({s.split(".dom_imp.")[0] for s in SHARES})
hold = lambda keep: {s: 0.0 for s in SHARES if not keep(s)}
DEL = {"dom_tool_parts": "lever"}
STATE = {"D": ([], {}), "DEL": ([DEL], {})}
for L in LEVERS:
    STATE[f"DEL_{L}"] = ([DEL], hold(lambda s, L=L: s.endswith(f".dom_imp.{L}")))
for g in GROUPS:
    STATE[f"DEL_{g}"] = ([DEL], hold(lambda s, g=g: s.startswith(f"{g}.dom_imp.")))
if "lever_start" in inspect.signature(china.dom_kit).parameters:       # FIX-100 applied: the rule before as a state
    STATE["DEL_SCN"] = ([DEL, {"dom_kit_clock": "scenario"}], {})
if UPKEEP:
    STATE["UPK"] = ([{"dom_tool_upkeep": True}], {})
    STATE["DELUPK"] = ([DEL, {"dom_tool_upkeep": True}], {})
STATES = os.environ.get("DTP_STATES", ",".join(STATE)).split(",")
COMPARE = [(s, "D") for s in STATES if s != "D"] + ([("DELUPK", "DEL")] if UPKEEP else []) + \
          ([("DEL", "DEL_SCN")] if "DEL_SCN" in STATES else [])
grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps


def cal_lag(z1, z0, basis):
    return 3 * bseries.lag(bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs], basis)[0]


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(),
                share_lt0=(x < -1e-9).mean(), share_gt0=(x > 1e-9).mean(), n=len(x))


out_rows, checks = [], []
for b in BASES:
    t0 = time.time()
    it = dict(name=f"dtp_{b}", pairs=[["M", "R0"]], variant="ndaa_text_measures", variants_also=BASIS[b])
    cfgD = item_cfg(cfg0, it)
    cfgDn = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + [NONE_RULE]))
    assert cfgD["model"]["rented_rule"] == "drawn" and cfgDn["model"]["rented_rule"] == "none"
    basis = phase2.lag_basis(cfgD)
    res, base = {}, None
    for st in STATES:
        settings, held = STATE[st]
        tab = apply_overrides(table, held) if held else table
        cfg = item_cfg(cfg0, dict(it, variants_also=BASIS[b] + settings))
        params, X = sample(tab, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
        P = bseries.derived(values_batch(tab, params, X), cfg)
        assert (np.asarray(bseries.cut_steps(P, grid)) == CUT_Q).all()
        zr = bseries._china(P, cfg, grid)
        if base is None:
            base = (zr, bseries._china(P, cfgDn, grid))
        else:   # the no-MATCH baseline reads no dom_imp row and no flag of this block: checked, then the first state's is used
            d = np.abs(bseries._level(zr, "installed") - bseries._level(base[0], "installed")).max()
            checks.append(dict(basis=b, check=f"{st}: no-MATCH baseline equals D's", value=float(d), expected="0"))
        allied, _, _ = phase2.specs(cfg)
        for a in ALLIED:
            za = bseries._china(P, cfg, grid, allied[a], base[0])
            res[(st, a, "alone")] = cal_lag(za, base[0], basis)
            if a == "M-mix":
                res[(st, a, "both_joint")] = cal_lag(za, base[1], basis)
            del za
        del zr, P
    np.savez_compressed(OUT / f"dtp_{b}.npz", **{"|".join(k): v for k, v in res.items()})
    for (st, a, what), x in res.items():
        for lab, k in KEY.items():
            out_rows.append(dict(basis=b, state=st, reference="", allied=a, measure=what, quarter=lab, kind="level", **stats(x[:, k])))
    for st, ref in COMPARE:
        for a in ALLIED:
            for what in ("alone", "both_joint"):
                if (st, a, what) in res and (ref, a, what) in res:
                    d = res[(st, a, what)] - res[(ref, a, what)]
                    for lab, k in KEY.items():
                        out_rows.append(dict(basis=b, state=st, reference=ref, allied=a, measure=what, quarter=lab,
                                             kind="per-draw difference", **stats(d[:, k])))
    if all(s in STATES for s in ("DEL", "DEL_US", "DEL_JP", "D")):      # the product's interaction term, per draw
        for a in ALLIED:
            g = lambda s: res[(s, a, "alone")]
            d = (g("DEL") - g("D")) - (g("DEL_US") - g("D")) - (g("DEL_JP") - g("D"))
            for lab, k in KEY.items():
                out_rows.append(dict(basis=b, state="DEL - DEL_US - DEL_JP", reference="D", allied=a, measure="alone", quarter=lab,
                                     kind="interaction (per draw)", **stats(d[:, k])))
    print(f"[dtp_runner] {b} done in {time.time() - t0:.0f}s", flush=True)
    with open(OUT / "dtp_meta.jsonl", "a") as f:
        f.write(json.dumps(dict(basis=b, draws=N, states=STATES, levers=LEVERS, groups=GROUPS, cut_start_q=CUT_Q,
                                wall_s=round(time.time() - t0, 1), **PROV)) + "\n")

tag = "".join(BASES)
R = pd.DataFrame(out_rows); R.to_csv(OUT / f"DTP_RESULTS_{tag}.csv", index=False, float_format="%.4f")
C = pd.DataFrame(checks); C.to_csv(OUT / f"DTP_CHECKS_{tag}.csv", index=False)
print(json.dumps(PROV, indent=1))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 3000)
print(C.to_string(index=False))
print(R[R.kind != "level"].round(3).to_string(index=False))
