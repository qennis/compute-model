"""C12M runner (main's note 030; D338; D331-D333): the months side of Quinn's headline retaliation cases C1 (truce collapse, with
Ann. 61 art. 4 on the toolmakers) and C2 (C1 stacked with the targeted AI cut, target dc) on main's article basis, with TC and R4 (and
TC + fab) beside them as named variants for continuity. Never changes a default.

Basis, exactly as main's runs_framing (tools/side_cal.py, tools/post_framing.py, items g_f / g_s; D-HC-77 / D307), plus D338's
switch: ndaa_text_measures + {measures: []}; F = C-B-fast, S = + cert_scenario C-B-slow; model.west_case_texts "on" (D333; the
article basis turns it on, the repo default stays off); the staged texts phase6.retaliation_c (C1, TAI-dc, C2) merged into
phase6.retaliation in memory (gaprun_t's retaliation_extra; a name already there must carry the same text); slice central/defect
(gaprun_t.item_cfg); scenario.cut_start_q held at 2 (2027Q3; asserted); the remote-access rule drawn; installed compute.
Clock and placement (post_framing): grid quarter k (k = 0 is 2027Q1); MATCH-indexed and West series (q since the cut) are placed at
k = q + 2, 0 before 2027Q3; the rule and the joint run are on the calendar from 2027Q1 (side_cal). Reported at end-2028 (2028Q4,
k 7), end-2030 (k 15), end-2032 (k 23).

The construction of "net of retaliation" is post_framing's group 7, unchanged: for each draw, X minus W, where
  X = MATCH alone (given the rule): phase2.ensemble's delay_china_installed for (a, R0), a in M (none) / M-mix / M-full, placed at
      the cut (main's g item); the rule (IFR) alone: side_cal's rule|installed (rule drawn vs rented_rule none, no MATCH); both joint
      (MATCH + rule vs neither): side_cal's both_joint|<a>|installed;
  W = the West's delay under a retaliation text: delay_west_installed for (M-mix, text), placed at the cut (the West's clock starts
      with MATCH's cuts); the West delay does not depend on the allied text (checked: M against M-mix, as post_framing checks).
  TC + fab adds post_framing's fab constants (0.18 at 8 and 0.35 at 16 quarters after the retaliation start, linear between,
  x q/16 past q 16; runs_10k's separate estimate). C1 and C2 carry no fab adder: C1's fab/toolmaker channel is Ann. 61 art. 4 on
  the D313 tool gate inside the model (D333), and nothing else is added.
Statistics: per draw first, then median, middle half (p25-p75), mean and the share below 0 (and above 0). C2 - C1 per draw (West
delay, and each net) is the escalation's own months.
Checks: MATCH from the ensemble equals side_cal's match_given_rule_cal at every reported quarter (to float32 storage, as main's);
the West delay of M and M-mix equal under every text; C2 >= C1 (West delay) per draw, D333's invariant C2 <= C1 on compute.
Provenance (commit, sha256 of `git diff HEAD`, changed files, runner sha256) goes to c12_meta.jsonl; the run tree must be clean
(C12_ALLOW_DIRTY=1 overrides, recorded).

Final re-run additions (2026-11-18; D355, D356, 138-reply; final_hooks.py):
- C12_STATE, a named state on top of the basis (param overrides in the in-memory table, model settings in the basis):
    base (default) | mix_partial (realloc.mix.ceiling = 0.5; D355) | mix_partial_reach (+ realloc.mix.reach = 0.4; D355)
    | drift_sum (model.drift_combine sum, the rule before; D355's sensitivity cell)
- C12_TEXTS (default C1,C2,TC,R4; may be empty: MATCH alone and the rule only) and C12_ALLIED (default M,M-mix,M-full).
- WEST_PERF / WEST_PERF_GROWTH (the West perf passes) and FINAL_DUMMY (main's 108 rule), as final_hooks.py documents.
Outputs carry the tag <state>_<perf pass>[_DUMMY]: C12_RESULTS_<bases>_<tag>.csv, C12_CHECKS_..., c12_<basis>_<tag>.npz; meta lines
record state, overrides, settings and tag.
usage (cwd = a clean worktree at a stated commit): N_DRAWS=50 python -I <this file> OUTDIR [F S]
env: N_DRAWS (default 50), MAIN_TOOLS (default ~/match_data/main_tools/runs_framing/tools), C12_ALLOW_DIRTY, C12_STATE, C12_TEXTS,
C12_ALLIED, WEST_PERF, WEST_PERF_GROWTH, FINAL_DUMMY."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, str(Path(__file__).resolve().parent))      # python -I (-P) does not put the script's folder on the path
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2                                                       # noqa: E402
from gaprun_t import item_cfg                                                           # noqa: E402
import final_hooks as FH                                                                # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASES = sys.argv[2:] or ["F", "S"]
N = int(os.environ.get("N_DRAWS", "50"))
CUT = 2
LAB = [f"{2027 + k // 4}Q{k % 4 + 1}" for k in range(36)]
KEY = {"end-2028 (2028Q4)": 7, "end-2030 (2030Q4)": 15, "end-2032 (2032Q4)": 23}
NONE_RULE = {"rented_rule": "none"}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}
BASIS = {"F": [{"measures": []}, {"west_case_texts": "on"}], "S": [{"measures": []}, SLOW, {"west_case_texts": "on"}]}
BL = {"F": "SA 6691 sec. 6040, C-B-fast", "S": "SA 6691 sec. 6040, C-B-slow"}
ALLIED = [a for a in os.environ.get("C12_ALLIED", "M,M-mix,M-full").split(",") if a]
FR = {"M": "none", "M-mix": "mix", "M-full": "full"}
TEXTS = [t for t in os.environ.get("C12_TEXTS", "C1,C2,TC,R4").split(",") if t]   # C1, C2 the headline (D338); TC, R4 named variants
STATES = {"base": ({}, {}),
          "mix_partial": ({"realloc.mix.ceiling": 0.5}, {}),                              # D355
          "mix_partial_reach": ({"realloc.mix.ceiling": 0.5, "realloc.mix.reach": 0.4}, {}),  # D355
          "drift_sum": ({}, {"drift_combine": "sum"})}                                     # D355's sensitivity cell (variant drift_combine_sum)
STATE = os.environ.get("C12_STATE", "base")
assert STATE in STATES, f"C12_STATE {STATE!r}: one of {list(STATES)}"
assert set(ALLIED) <= set(FR) and set(TEXTS) <= {"C1", "C2", "TC", "R4"}, (ALLIED, TEXTS)


def provenance():
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = sorted(l[3:] for l in git("status", "--porcelain", "--untracked-files=no").splitlines())
    if changed and not os.environ.get("C12_ALLOW_DIRTY"):
        sys.exit(f"c12_runner: the run tree has changes ({changed}); run from a clean worktree (or C12_ALLOW_DIRTY=1)")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return dict(commit=git("rev-parse", "HEAD").strip(), diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
                changed=changed, runner_sha256=sha(__file__), gaprun_t_sha256=sha(Path(item_cfg.__code__.co_filename)))


def fabq(q, a8, a16):
    """post_framing.fabq: the fab constant at q quarters since the retaliation start."""
    if q <= 0: return 0.0
    if q <= 8: return a8 * q / 8
    if q <= 16: return a8 + (a16 - a8) * (q - 8) / 8
    return a16 * q / 16



def cal_lag(z1, z0, basis):
    return 3 * bseries.lag(bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs], basis)[0]



def calq(M, k):
    q = k - CUT
    return np.zeros(M.shape[0]) if q < 0 else M[:, q]



def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(),
                share_below0=(x < -1e-9).mean(), share_above0=(x > 1e-9).mean(), n=len(x))




def main():
    global grid, qs
    PROV = provenance()
    cfg0 = FH.dummy_cfg(variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default"))
    cfg0["stochastic"]["draws"] = N
    WS, wset, ptag = FH.west_settings(cfg0)
    povr, sset = STATES[STATE]
    TAG = f"{STATE}_{ptag}{FH.dtag()}"
    extra_basis = ([sset] if sset else []) + FH.dummy_basis() + WS          # the perf pass last: nothing overrides it
    BASIS_ = {b: v + extra_basis for b, v in BASIS.items()}
    PROV.update(state=STATE, param_overrides=povr, state_settings=sset, west_settings=wset, tag=TAG, dummy=FH.DUMMY, allied=ALLIED)
    assert "retaliation_c" in cfg0["phase6"], "this commit has no phase6.retaliation_c (D333)"
    RET_EXTRA = dict(cfg0["phase6"]["retaliation_c"])
    table0 = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
    assert set(povr) <= set(table0.index), f"state {STATE}: rows {set(povr) - set(table0.index)} are not in params/"   # apply_overrides would add them
    table = FH.dummy_table(apply_overrides(table0, {"scenario.cut_start_q": CUT, **povr}))
    # D340a: no override here; the run reads params/' west.wf6.china_share as registered (0.3|0.6|0.9 before the rows are applied,
    # 0.05|0.10|0.30 after), recorded in the meta
    PROV["wf6_china_share"] = "|".join(str(table.at["west.wf6.china_share", k]) for k in ("value_low", "value_central", "value_high"))
    grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps
    PAIRS = [[a, "R0"] for a in ALLIED] + [["M-mix", t] for t in TEXTS] + [["M", t] for t in TEXTS]


    rows, checks = [], []
    for b in BASES:
        t0 = time.time()
        it = dict(name=f"c12_{b}", pairs=PAIRS, variant="ndaa_text_measures", variants_also=BASIS_[b], retaliation_extra=RET_EXTRA,
                  series=["delay_china_installed", "delay_west_installed"])
        cfg = item_cfg(cfg0, it)
        assert cfg["model"]["west_case_texts"] == "on" and cfg["model"]["rented_rule"] == ("none" if FH.DUMMY else "drawn")
        FH.check_settings(cfg, {**wset, **sset})
        # 1. the ensemble (main's g item): MATCH alone per allied text on R0, and the West's delay per retaliation text
        _, _, stack, _ = phase2.ensemble(table, cfg, grid, keep=it["series"] + ["d_china", "d_west"])
        china = {a: stack[(a, "R0")]["delay_china_installed"] for a in ALLIED}
        west = {t: stack[("M-mix", t)]["delay_west_installed"] for t in TEXTS}
        for t in TEXTS:
            checks.append(dict(basis=b, check=f"West delay {t}: M vs M-mix", value=float(np.abs(stack[("M", t)]["delay_west_installed"] - west[t]).max()), expected="0"))
        del stack
        # 2. side_cal's calendar runs: the rule alone, both joint, MATCH given the rule (the check against 1)
        cfgn = item_cfg(cfg0, dict(it, variants_also=BASIS_[b] + [NONE_RULE]))
        params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
        P = bseries.derived(values_batch(table, params, X), cfg)
        assert (np.asarray(bseries.cut_steps(P, grid)) == CUT).all()
        basis = phase2.lag_basis(cfg)
        allied, _, _ = phase2.specs(cfg)
        zr, zn = bseries._china(P, cfg, grid), bseries._china(P, cfgn, grid)
        rule = cal_lag(zr, zn, basis)
        both, given = {}, {}
        for a in ALLIED:
            za = bseries._china(P, cfg, grid, allied[a], zr)
            both[a], given[a] = cal_lag(za, zn, basis), cal_lag(za, zr, basis)
            del za
            checks.append(dict(basis=b, check=f"MATCH {a}: ensemble placed at 2027Q3 vs side_cal match_given_rule_cal (2027Q4-2033Q4)",
                               value=float(max(np.abs(given[a][:, k] - calq(china[a], k)).max() for k in range(3, 28))), expected="< 1e-5 (float32)"))
        for k in (KEY.values() if {"C1", "C2"} <= set(TEXTS) else []):
            checks.append(dict(basis=b, check=f"C2 West delay >= C1 West delay per draw at {LAB[k]} (D333: C2 <= C1 on compute)",
                               value=float((calq(west["C2"], k) < calq(west["C1"], k) - 1e-9).mean()), expected="0 (share of draws below)"))
        del zr, zn, P
        # 3. per-draw statistics
        for lab, k in KEY.items():
            q = k - CUT
            W = {t: calq(west[t], k) for t in TEXTS}
            if "TC" in W:
                W["TC + fab"] = W["TC"] + fabq(q, 0.18, 0.35)
            X_ = {f"MATCH alone ({FR[a]})": calq(china[a], k) for a in ALLIED}
            X_["Rule alone (IFR)"] = rule[:, k]
            X_.update({f"Both joint ({FR[a]})": both[a][:, k] for a in ALLIED})
            add = lambda group, item, west_state, x: rows.append(dict(group=group, basis=BL[b], item=item, west_state=west_state,
                                                                      quarter=lab, k=k, **stats(x)))
            for t, w in W.items():
                add("West delay (own row; clock from 2027Q3)", f"West delay: {t}", t, w)
            for xl, x in X_.items():
                add("China's delay (no retaliation)", xl, "R0", x)
                for t, w in W.items():
                    add("net (per draw): X minus West", f"{xl} minus West ({t})", t, x - w)
            # the escalation's own months: C2 - C1, per draw
            if not {"C1", "C2"} <= set(W):
                continue
            add("C2 minus C1 (per draw)", "West delay: C2 - C1", "C2 - C1", W["C2"] - W["C1"])
            for xl, x in X_.items():
                add("C2 minus C1 (per draw)", f"{xl} net: (X - W_C2) - (X - W_C1)", "C2 - C1", (x - W["C2"]) - (x - W["C1"]))
        print(f"[c12_runner] {b} done in {time.time() - t0:.0f}s", flush=True)
        with open(OUT / f"c12_meta.jsonl", "a") as f:
            f.write(json.dumps(dict(basis=b, draws=N, texts=TEXTS, retaliation_extra=sorted(RET_EXTRA), cut_start_q=CUT,
                                    wall_s=round(time.time() - t0, 1), **PROV)) + "\n")
        np.savez_compressed(OUT / f"c12_{b}_{TAG}.npz", rule=rule, **{f"china|{a}": china[a] for a in ALLIED},
                            **{f"both|{a}": both[a] for a in ALLIED}, **{f"west|{t}": west[t] for t in TEXTS})

    tag = "".join(BASES) + "_" + TAG
    R = pd.DataFrame(rows); R.to_csv(OUT / f"C12_RESULTS_{tag}.csv", index=False, float_format="%.4f")
    C = pd.DataFrame(checks); C.to_csv(OUT / f"C12_CHECKS_{tag}.csv", index=False)
    print(json.dumps(PROV, indent=1))
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 3000); pd.set_option("display.max_colwidth", 70)
    print(C.to_string(index=False))
    if FH.DUMMY:
        print(f"DUMMY mode: no output is a result. Largest |median| of any row: {float(R['median'].abs().max()):.3g}")
    R["cell"] = R.apply(lambda r: f"{r['median']:.2f} [{r.p25:.2f}, {r.p75:.2f}] <0:{r.share_below0:.2f}", axis=1)
    print(R.pivot_table(index=["basis", "group", "item"], columns="quarter", values="cell", aggfunc="first").to_string())


if __name__ == "__main__":
    main()
