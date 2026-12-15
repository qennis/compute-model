"""OWNER named variant (main's 105, item 4): C2's hardware channel when Chinese-owned plants OUTSIDE China are cut too, against ORIGIN
(the headline: China's export controls bind exports from PRC territory). Built in memory; no config or model change.

ORIGIN: the registered rows. OWNER: for every hardware input j of C2's text (the text keys; not tai_chips' case inputs), each draw's
west.<j>.china_share (and its .v4 twin where one exists) becomes origin + (1 - origin) x owned_offshore_share_j, applied to the drawn
values before core's derived step (so the sub-tier split of the effective-share inputs sees the raised share), with the rest of the
draw unchanged.
What the code allows, stated: the West block has one Chinese share per input and one cut path; a separate slice that RAMPS BACK
over the input's own resp_lag would need a model change (a second, decaying cut path per input). So OWNER here is STATIC: the
offshore slice is cut for the whole window and recovers only through the input's own rows (rerouting, the supply response alpha
after resp_lag_q, substitution, redesign), as the onshore share does. It is therefore an upper case of OWNER; the ramped form can
be written as a patch on request.
owned_offshore_share_j: L7's block OWN rows (evidence/provenance/hillclimb/rederive/OWN/proposals.csv: west.<j>.owned_offshore_share
for optics_module (800G+; OWNER_OPTICS_ALL=1 reads the all-speeds reference .all), ai_board, electronics, transformer), added to the
table in memory until registered (gaprun_t.add_rows; each on its own random stream, so every other draw is unchanged and ORIGIN is
the registered model's) and DRAWN per draw; an input with no OWN row has no owned offshore share (0).
The West's delay: bseries.west_delays (the delay the ensemble's series computes, installed compute), at each draw's cut + q; checked
equal to phase2.ensemble's delay_west_installed for ORIGIN's C2 at the reported quarters.
Reported: the hardware channel (C2-dc-hardware-only, case C2_hw) and C2 itself, under ORIGIN and OWNER, at end-2028/2030/2032
(q 5/13/21), per draw: median [middle half], and OWNER - ORIGIN per draw. WF6 (D340a): the REGISTERED west.wf6.china_share
(0.05|0.10|0.30; refused unless params/ carries it, WF6_UNAPPLIED=1 for a smoke); WF6_S4=1 runs the named variant wf6_share_s4
(0.3|0.6|0.9, in memory).
Final re-run (2026-11-18): WEST_PERF / WEST_PERF_GROWTH (the perf passes, D356, 138-reply) and FINAL_DUMMY (main's 108 rule) as
final_hooks.py; the OWN rows are registered in params/ at the final commit (add_rows then only checks they carry the same values).
Outputs tagged OWNER_RESULTS_<tag>.csv, owner_meta_<tag>.json.
usage (cwd = a clean worktree at the stated commit): N_DRAWS=50 python -I <this file> OUTDIR"""
import copy, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, str(Path(__file__).resolve().parent))      # python -I (-P) does not put the script's folder on the path
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from model.batch import values_batch                                                    # noqa: E402
from model import bseries, phase2                                                       # noqa: E402
from gaprun_t import item_cfg, add_rows                                                 # noqa: E402
import csv                                                                              # noqa: E402
import final_hooks as FH                                                                # noqa: E402

N = int(os.environ.get("N_DRAWS", "50"))
CUT = 2
KEY = {"end-2028 (2028Q4)": 5, "end-2030 (2030Q4)": 13, "end-2032 (2032Q4)": 21}   # q since the cut
OWN = Path(__file__).resolve().parents[1] / "OWN" / "proposals.csv"
WF6_ROW = "west.wf6.china_share"
WF6_S4 = ("0.3", "0.6", "0.9")              # D340a's named variant wf6_share_s4: the rule before (S3/S4 grade-D default)
WF6_D340A = ("0.05", "0.10", "0.30")        # D340a (main's 113): China's direct WF6 role, as registered once the rows are applied


def wf6_registered(table):
    """The registered west.wf6.china_share, refused unless it is D340a's (the rows applied), so no run of these runners can take the
    rule before by accident; WF6_UNAPPLIED=1 overrides (a pre-application smoke, recorded in the meta)."""
    v = tuple(str(float(table.at[WF6_ROW, k])) for k in ("value_low", "value_central", "value_high"))
    if v != tuple(str(float(x)) for x in WF6_D340A) and not os.environ.get("WF6_UNAPPLIED"):
        raise SystemExit(f"{WF6_ROW} is {v} in params/: D340a's rows are not applied yet (0.05|0.10|0.30); set WF6_UNAPPLIED=1 for a smoke")
    return v


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = git("status", "--porcelain", "--untracked-files=no").split()
    assert not changed or os.environ.get("C12_ALLOW_DIRTY"), f"run from a clean worktree ({changed})"
    own_rows = []
    for r in csv.DictReader(open(OWN)):
        a = json.loads(r["args"])
        own_rows.append(dict(param=r["param_id"], block=r["block"], value_low=a["value_low"], value_central=a["value_central"],
                             value_high=a["value_high"], unit=r["unit"], placeholder=r["placeholder"], ledger_id="", note=r["note"]))
    shares = {r["param"]: f"{r['value_low']}|{r['value_central']}|{r['value_high']}" for r in own_rows}
    optics_all = bool(os.environ.get("OWNER_OPTICS_ALL"))
    prov = dict(commit=git("rev-parse", "HEAD").strip(), runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), draws=N,
                owned_offshore_share_rows=shares, own_sha256=hashlib.sha256(OWN.read_bytes()).hexdigest(),
                optics_all_speeds=optics_all, wf6_share_s4=bool(os.environ.get("WF6_S4")),
                wf6_unapplied_override=bool(os.environ.get("WF6_UNAPPLIED")))
    t0 = time.time()
    cfg0 = FH.dummy_cfg(variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default"))
    cfg0["stochastic"]["draws"] = N
    WS, wset, ptag = FH.west_settings(cfg0)
    TAG = f"{ptag}{FH.dtag()}"
    prov.update(west_settings=wset, tag=TAG, dummy=FH.DUMMY, changed=changed)
    rc = cfg0["phase6"]["retaliation_c"]
    C2 = dict(rc["C2"])
    texts = {"C2": C2, "C2hw": dict(C2, case="C2_hw", label="C2-dc-hardware-only")}
    hw = [k for k in C2 if k not in ("label", "case", "target", "cascade")]
    table = apply_overrides(apply_overrides(add_rows(load_params(cfg0["params_dir"]), own_rows), cfg0.get("overrides")),
                            {"scenario.cut_start_q": CUT})
    prov["wf6_registered"] = wf6_registered(table)
    if os.environ.get("WF6_S4"):                 # the named variant wf6_share_s4, in memory
        table = table.copy()
        table.loc[WF6_ROW, ["value_low", "value_central", "value_high"]] = list(WF6_S4)
    table = FH.dummy_table(table)
    grid = make_grid(cfg0["horizon"])
    it = dict(name="own", pairs=[["M-mix", n] for n in texts], variant="ndaa_text_measures",
              variants_also=[{"measures": []}, {"west_case_texts": "on"}] + FH.dummy_basis() + WS,
              retaliation_extra={**rc, "C2hw": texts["C2hw"]}, series=["delay_west_installed"])
    cfg = item_cfg(cfg0, it)
    FH.check_settings(cfg, wset)
    params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
    _, rets, _ = phase2.specs(cfg)
    wt = {(n, False): rets[n] for n in texts}
    out = {}
    for case in ("ORIGIN", "OWNER"):
        V = values_batch(table, params, X)
        if case == "OWNER":
            for j in hw:
                srow = f"west.{j}.owned_offshore_share" + (".all" if j == "optics_module" and optics_all else "")
                if srow not in V:
                    continue                         # no OWN row: no owned offshore share
                s = np.asarray(V[srow], float)
                for row in (f"west.{j}.china_share", f"west.{j}.china_share.v4"):
                    if row in V:
                        o = np.asarray(V[row], float)
                        V[row] = o + (1.0 - o) * s
        P = bseries.derived(V, cfg)
        cut = np.asarray(bseries.cut_steps(P, grid))
        assert (cut == CUT).all()
        d = bseries.west_delays(P, cfg, grid, wt, ("installed",), lambda x: x)
        for n in texts:
            out[case, n] = 3.0 * np.asarray(d[(n, False)]["installed"])     # bseries.lag is in quarters; months as the series
        del P
    # check against the ensemble (ORIGIN, C2) at the reported quarters
    _, _, stack, _ = phase2.ensemble(table, cfg, grid, keep=["delay_west_installed", "d_west"])
    ens = stack[("M-mix", "C2")]["delay_west_installed"]
    chk = max(float(np.abs(out["ORIGIN", "C2"][:, CUT + q] - ens[:, q]).max()) for q in KEY.values())
    rows = []
    for lab, q in KEY.items():
        k = CUT + q
        for n in texts:
            for case in ("ORIGIN", "OWNER"):
                x = out[case, n][:, k]
                rows.append(dict(text=n, case=case, quarter=lab, median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(), n=N))
            x = out["OWNER", n][:, k] - out["ORIGIN", n][:, k]
            rows.append(dict(text=n, case="OWNER - ORIGIN (per draw)", quarter=lab, median=np.median(x), p25=np.percentile(x, 25),
                             p75=np.percentile(x, 75), mean=x.mean(), n=N))
    R = pd.DataFrame(rows); R.to_csv(OUT / f"OWNER_RESULTS_{TAG}.csv", index=False, float_format="%.4f")
    with open(OUT / f"owner_meta_{TAG}.json", "w") as f:
        json.dump(dict(prov, wall_s=round(time.time() - t0, 1), check_vs_ensemble_max_abs=chk, hardware_inputs=hw), f, indent=1)
    pd.set_option("display.width", 250)
    print(json.dumps(prov)); print("check vs ensemble (ORIGIN C2):", chk)
    R["cell"] = R.apply(lambda r: f"{r['median']:.2f} [{r.p25:.2f}, {r.p75:.2f}]", axis=1)
    print(R.pivot_table(index=["text", "case"], columns="quarter", values="cell", aggfunc="first").to_string())
    if FH.DUMMY:
        print(f"DUMMY mode: no output is a result. Largest |median| of any row: {float(R['median'].abs().max()):.3g}")


if __name__ == "__main__":
    main()
