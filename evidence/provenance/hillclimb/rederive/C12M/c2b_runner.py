"""C2b (main's 101, item (ii), and the WF6/tungsten finding of L7's NFG_READING.md): C2's West delay split into its hardware channel and
its tai_chips channel (the fab gases neon and WF6, plus back-end, legacy chips, memory and the toolmakers' parts), per draw; the nets
of C2-dc-hardware-only; and C2 with WF6 counted once. Basis and construction exactly as c12_runner.py / c2_decomp.py (article
basis; west_case_texts on; retaliation_c merged in memory; cut 2027Q3; installed; the West's delay of (M-mix, text) placed at the cut;
MATCH alone = the ensemble's delay_china_installed for (a, R0) placed at the cut; the rule = side_cal's rule|installed; net = X - W
per draw, post_framing group 7). The West's delay does not depend on the C-B branch; MATCH's does, so its nets are given on F and S.

Named variants, built IN MEMORY (no config in the repo changes):
- C2-dc-hardware-only (`C2hw`): C2's text with case C2_hw, which no channel lists, so tai_chips attaches nothing: the hardware channel.
- the tai_chips channel alone (`C2tai`): {case: C2, target: dc, cascade: C2's}: only what tai_chips attaches for case C2.
- the fab-gas channel alone (`C2gas`): case C2_gas, with tai_chips' cases[C2_gas] = C2's neon and wf6 entries only.
- `C2_notungsten`: C2 without its tungsten key (tungsten's fab use excluded; west.tungsten is a hardware.chips input whose china_share
  is defined as the effective share, WF6 sub-tier included: "Tungsten for contacts and interconnect in the fabs").
- WF6 (D340a, main's 113): the default is the REGISTERED west.wf6.china_share (0.05|0.10|0.30, China's direct WF6 role; the runner
  refuses to run unless params/ carries it, WF6_UNAPPLIED=1 for a smoke). `C2_wf6s4` is the named variant wf6_share_s4: C2 with the
  row's range set back to 0.3|0.6|0.9 in the in-memory table only (each row keeps its own draw's quantile); `C2_wf6s4_notungsten`: both.
Overlap: C2 is a minimum over inputs, so the channels do not add. Per draw, with J = C2, H = hardware only, T = tai_chips only, the
Shapley split (the average of the two orders of adding the channels) is hw = (H + (J - T)) / 2, tai = (T + (J - H)) / 2, hw + tai = J;
also reported: H, T, J, the overlap H + T - J.
D354's named variants (final re-run, 2026-11-18; W2_VERIFY.md W2-02/03/04/06; main's 138-reply), each built in memory, run for C1 and
C2 (the West does not read the C-B branch: F only), reported as the West's delay, the variant minus the registered text per draw, and
the nets of MATCH alone (F and S) and the rule:
- c2_gas_hfclock: west.neon.soften_full_q and west.wf6.soften_full_q at HF's range 2|8|16 (west.hf.soften_full_q) in place of their
  4|20|60 copy of the minerals clock; each row keeps its own quantile (not HF's draw; W2-02).
- c2_tai_depth_0.9, c2_tai_depth_0.7: retal.TAI.depth at 0.9 / 0.7 (point) in place of 1 (W2-03; C1 does not read it).
- c2_no_gas: C2 without the fab-gas leg: hf out of C2's text, neon and wf6 out of tai_chips' case for it (case C2_nogas = C2's case
  less those two keys), as W2-04's "gas leg off" (C1 has no gas leg).
- west_stock_x3: every west.*.stock_months* and west.*.stock_own* row x3 (low, central, high; gaprun_t.transform), a proxy for the
  absent West pre-cut stockpiling (W2-06).
C2B_D354=0 skips them. WEST_PERF / WEST_PERF_GROWTH (perf passes) and FINAL_DUMMY as final_hooks.py; outputs tagged
C2B_RESULTS_<tag>.csv, c2b_<tag>.npz, c2b_meta_<tag>.json.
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
from gaprun_t import item_cfg, transform                                                # noqa: E402
import final_hooks as FH                                                                # noqa: E402

N = int(os.environ.get("N_DRAWS", "50"))
CUT = 2
KEY = {"end-2028 (2028Q4)": 7, "end-2030 (2030Q4)": 15, "end-2032 (2032Q4)": 23}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}
BASIS = {"F": [{"measures": []}, {"west_case_texts": "on"}], "S": [{"measures": []}, SLOW, {"west_case_texts": "on"}]}
ALLIED = ["M", "M-mix", "M-full"]
FR = {"M": "none", "M-mix": "mix", "M-full": "full"}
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


def calq(M, k):
    return np.zeros(M.shape[0]) if k < CUT else M[:, k - CUT]


def cal_lag(z1, z0, basis, qs):
    return 3 * bseries.lag(bseries._level(z1, "installed")[:, qs], bseries._level(z0, "installed")[:, qs], basis)[0]


def stats(x):
    x = np.asarray(x, float)
    return dict(median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75), mean=x.mean(),
                share_below0=(x < -1e-9).mean(), share_above0=(x > 1e-9).mean(), n=len(x))


def with_range(table, rows):
    t = table.copy()
    for r, (lo, c, hi) in rows.items():
        t.loc[r, ["value_low", "value_central", "value_high"]] = [lo, c, hi]
    return t


def main():
    OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout
    changed = git("status", "--porcelain", "--untracked-files=no").split()
    assert not changed or os.environ.get("C12_ALLOW_DIRTY"), f"run from a clean worktree ({changed})"
    prov = dict(commit=git("rev-parse", "HEAD").strip(), runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), draws=N,
                changed=changed)
    t0 = time.time()
    cfg0 = FH.dummy_cfg(variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default"))
    cfg0["stochastic"]["draws"] = N
    WS, wset, ptag = FH.west_settings(cfg0)
    TAG = f"{ptag}{FH.dtag()}"
    BASIS_ = {b: v + FH.dummy_basis() + WS for b, v in BASIS.items()}
    prov.update(west_settings=wset, tag=TAG, dummy=FH.DUMMY)
    rc = cfg0["phase6"]["retaliation_c"]
    C2 = dict(rc["C2"])
    tai = copy.deepcopy(cfg0["west"]["v4_retal"]["tai_chips"])
    tai["cases"]["C2_gas"] = {k: v for k, v in tai["cases"]["C2"].items() if k in ("neon", "wf6")}
    tai["cases"]["C2_nogas"] = {k: v for k, v in tai["cases"]["C2"].items() if k not in ("neon", "wf6")}     # D354 c2_no_gas
    tai["scope"] = list(tai["scope"]) + ["C2_gas", "C2_nogas"]
    cfg0["west"] = dict(cfg0["west"], v4_retal=dict(cfg0["west"]["v4_retal"], tai_chips=tai))
    texts = {"C1": dict(rc["C1"]), "C2": C2, "C2hw": dict(C2, case="C2_hw", label="C2-dc-hardware-only"),
             "C2tai": {"label": "C2's tai_chips channel alone", "case": "C2", "target": "dc", "cascade": C2["cascade"]},
             "C2gas": {"label": "C2's fab-gas channel alone", "case": "C2_gas", "target": "dc", "cascade": C2["cascade"]},
             "C2_notungsten": {k: v for k, v in C2.items() if k != "tungsten"}}
    extra = {**rc, **{n: t for n, t in texts.items() if n not in ("C1", "C2")}}
    C2_nogas = {**{k: v for k, v in C2.items() if k != "hf"}, "case": "C2_nogas", "label": "C2 without the fab-gas leg (D354)"}
    extra["C2_nogas"] = C2_nogas
    table0 = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")), {"scenario.cut_start_q": CUT})
    wf6_reg = wf6_registered(table0)
    tableW = FH.dummy_table(with_range(table0, {WF6_ROW: WF6_S4}))
    # D354's tables (from the registered table, before the dummy step; the dummy step is applied to each)
    D354 = {} if os.environ.get("C2B_D354") == "0" else {
        "c2_gas_hfclock": (with_range(table0, {"west.neon.soften_full_q": ("2", "8", "16"), "west.wf6.soften_full_q": ("2", "8", "16")}),
                           {"C1": "C1", "C2": "C2"}),
        "c2_tai_depth_0.9": (apply_overrides(table0, {"retal.TAI.depth": 0.9}), {"C1": "C1", "C2": "C2"}),
        "c2_tai_depth_0.7": (apply_overrides(table0, {"retal.TAI.depth": 0.7}), {"C1": "C1", "C2": "C2"}),
        "c2_no_gas": (table0, {"C2": "C2_nogas"}),
        "west_stock_x3": (transform(table0, {"scale_rows": {"west.*.stock_months*": 3, "west.*.stock_own*": 3}}), {"C1": "C1", "C2": "C2"})}
    for r in ("west.neon.soften_full_q", "west.wf6.soften_full_q", "retal.TAI.depth"):
        assert r in table0.index, f"D354: {r} is not in params/"
    assert ("hf" in C2 and {"neon", "wf6"} <= set(tai["cases"]["C2"])), "c2_no_gas: C2 has no gas keys to drop"
    assert table0.at["west.hf.soften_full_q", "value_central"] == "8", "c2_gas_hfclock: HF's clock is not 2|8|16 at this commit"
    table0 = FH.dummy_table(table0)
    grid = make_grid(cfg0["horizon"]); qs = grid.quarter_steps
    west, china, rule = {}, {}, {}
    # 1. West delays (F; the West does not read the branch) and MATCH alone on F and S
    for b in ("F", "S"):
        pairs = [[a, "R0"] for a in ALLIED] + ([["M-mix", n] for n in texts] if b == "F" else [])
        it = dict(name="c2b", pairs=pairs, variant="ndaa_text_measures", variants_also=BASIS_[b], retaliation_extra=extra,
                  series=["delay_china_installed", "delay_west_installed"])
        cfg = item_cfg(cfg0, it)
        FH.check_settings(cfg, wset)
        _, _, stack, _ = phase2.ensemble(table0, cfg, grid, keep=it["series"] + ["d_china", "d_west"])
        for a in ALLIED:
            china[b, a] = stack[(a, "R0")]["delay_china_installed"]
        if b == "F":
            for n in texts:
                west[n] = stack[("M-mix", n)]["delay_west_installed"]
            itW = dict(it, pairs=[["M-mix", "C2"], ["M-mix", "C2_notungsten"]], series=["delay_west_installed"])
            _, _, stW, _ = phase2.ensemble(tableW, item_cfg(cfg0, itW), grid, keep=["delay_west_installed", "d_west"])
            west["C2_wf6s4"] = stW[("M-mix", "C2")]["delay_west_installed"]
            west["C2_wf6s4_notungsten"] = stW[("M-mix", "C2_notungsten")]["delay_west_installed"]
            del stW
            for v, (tV, tx) in D354.items():
                itV = dict(it, pairs=[["M-mix", t] for t in tx.values()], series=["delay_west_installed"])
                _, _, stV, _ = phase2.ensemble(FH.dummy_table(tV), item_cfg(cfg0, itV), grid, keep=["delay_west_installed", "d_west"])
                for base, t in tx.items():
                    west[f"{v}|{base}"] = stV[("M-mix", t)]["delay_west_installed"]
                del stV
                print(f"[c2b] D354 {v} done in {time.time() - t0:.0f}s", flush=True)
        del stack
        # the rule (side_cal), on the calendar
        params, X = sample(table0, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
        P = bseries.derived(values_batch(table0, params, X), cfg)
        assert (np.asarray(bseries.cut_steps(P, grid)) == CUT).all()
        cfgn = item_cfg(cfg0, dict(it, variants_also=BASIS_[b] + [{"rented_rule": "none"}]))
        rule[b] = cal_lag(bseries._china(P, cfg, grid), bseries._china(P, cfgn, grid), phase2.lag_basis(cfg), qs)
        del P
        print(f"[c2b] {b} done in {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(OUT / f"c2b_{TAG}.npz", **{f"west|{n}": v for n, v in west.items()},
                        **{f"china|{b}|{a}": v for (b, a), v in china.items()}, **{f"rule|{b}": v for b, v in rule.items()})
    rows = []
    add = lambda group, item, lab, k, x, **kw: rows.append(dict(group=group, item=item, quarter=lab, k=k, **kw, **stats(x)))
    for lab, k in KEY.items():
        J, H, T, G = (calq(west[n], k) for n in ("C2", "C2hw", "C2tai", "C2gas"))
        for n in west:
            add("West delay", n, lab, k, calq(west[n], k))
        for v in D354:
            for base in ("C1", "C2"):
                if f"{v}|{base}" not in west:
                    continue
                xv = calq(west[f"{v}|{base}"], k)
                add("D354 (per draw, vs the registered text)", f"{v}: {base} - registered {base}", lab, k, xv - calq(west[base], k))
                for b in ("F", "S"):
                    for a in ALLIED:
                        add("D354 net (per draw): MATCH alone minus West", f"{v}: MATCH alone ({FR[a]}) minus West ({base})", lab, k,
                            calq(china[b, a], k) - xv, basis=b)
                    add("D354 net (per draw): rule minus West", f"{v}: Rule alone minus West ({base})", lab, k, rule[b][:, k] - xv, basis=b)
        add("split of C2 (per draw)", "hardware channel alone (C2-dc-hardware-only)", lab, k, H)
        add("split of C2 (per draw)", "tai_chips channel alone (neon, WF6, back-end, legacy chips, memory, fabtool)", lab, k, T)
        add("split of C2 (per draw)", "fab-gas channel alone (neon, WF6)", lab, k, G)
        add("split of C2 (per draw)", "joint (C2)", lab, k, J)
        add("split of C2 (per draw)", "overlap H + T - J", lab, k, H + T - J)
        add("split of C2 (per draw)", "Shapley: hardware = (H + (J - T)) / 2", lab, k, (H + (J - T)) / 2)
        add("split of C2 (per draw)", "Shapley: tai_chips = (T + (J - H)) / 2", lab, k, (T + (J - H)) / 2)
        add("WF6 (per draw, vs C2 as registered)", "wf6_share_s4 (0.3|0.6|0.9) - C2", lab, k, calq(west["C2_wf6s4"], k) - J)
        add("WF6 (per draw, vs C2 as registered)", "C2 without tungsten - C2", lab, k, calq(west["C2_notungsten"], k) - J)
        add("WF6 (per draw, vs C2 as registered)", "wf6_share_s4 without tungsten - C2", lab, k, calq(west["C2_wf6s4_notungsten"], k) - J)
        for b in ("F", "S"):
            for a in ALLIED:
                x = calq(china[b, a], k)
                for n in ("C2", "C2hw"):
                    add("net (per draw): MATCH alone minus West", f"MATCH alone ({FR[a]}) minus West ({n})", lab, k, x - calq(west[n], k), basis=b)
            for n in ("C2", "C2hw"):
                add("net (per draw): rule minus West", f"Rule alone minus West ({n})", lab, k, rule[b][:, k] - calq(west[n], k), basis=b)
    R = pd.DataFrame(rows); R.to_csv(OUT / f"C2B_RESULTS_{TAG}.csv", index=False, float_format="%.4f")
    with open(OUT / f"c2b_meta_{TAG}.json", "w") as f:
        json.dump(dict(prov, wall_s=round(time.time() - t0, 1), wf6_registered=wf6_reg, wf6_unapplied_override=bool(os.environ.get("WF6_UNAPPLIED")),
                       wf6_share_s4=WF6_S4, texts=list(texts), d354=list(D354)), f, indent=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 80)
    R["cell"] = R.apply(lambda r: f"{r['median']:.2f} [{r.p25:.2f}, {r.p75:.2f}] <0 {r.share_below0:.2f}", axis=1)
    R["basis"] = R.get("basis", pd.Series(index=R.index, dtype=object)).fillna("F")
    print(json.dumps(prov))
    print(R.pivot_table(index=["group", "basis", "item"], columns="quarter", values="cell", aggfunc="first").to_string())
    if FH.DUMMY:
        print(f"DUMMY mode: no output is a result. Largest |median| of any row: {float(R['median'].abs().max()):.3g}")


if __name__ == "__main__":
    main()
