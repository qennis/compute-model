"""MOD-R tests (13 Nov 2026), run as a script from the repo root:
    MATCH_WORKERS=2 nice .venv/bin/python -I docs/writeup/v3/tonight/rt/tests_rt.py [--no-model] [--run runs/p6-...]
--no-model skips the tests that start a (small, 20-draw) model process: T1-T3. Never run them during the rebuild.
Each test prints PASS/FAIL and a number; the script exits 1 on any failure."""
import argparse, json, subprocess, sys, tempfile, zlib
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, ".")
RT = Path("docs/writeup/v3/tonight/rt")
sys.path.insert(0, str(RT))
import gaprun_t, retal_by_bill as rbb, fold_weight as fw   # noqa: E402
from model.core import PARAM_COLUMNS, load_params, sample   # noqa: E402

FAILS = []
N = 20


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""), flush=True)
    if not ok:
        FAILS.append(name)


# --- the R1 / R4t texts and rows (the exact ones in items_tonight.json) --------------------------------------------------------
ITEMS = json.loads((RT / "items_tonight.json").read_text())
DEF = ITEMS["defs"]
TCd, R4d, DEAL_ROW = DEF["retaliation_extra"]["TCd"], DEF["retaliation_extra"]["R4d"], DEF["rows_extra"][0]


def r4t(s, ai=True):
    sc = {p: 0.0 for p in DEF["r4t_ai_rows"]} if ai else {}
    sc.update({p: 1.0 - s for p in DEF["r4t_commodity_rows"]})
    return {"scale_rows": sc}


def run_items(items, out, runner=None):
    runner = runner or str(RT / "gaprun_t.py")
    f = Path(out) / "items.json"
    f.write_text(json.dumps(items))
    r = subprocess.run([sys.executable, "-I", runner, str(out), str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]


def ld(out, name):
    return pd.read_parquet(Path(out) / f"{name}_draws.parquet").set_index(["allied", "retaliation", "series", "draw", "q_since_cut"]).sort_index().value


def t0_unit():
    t = load_params("params")
    same = gaprun_t.transform(t, {"scale_rows": {"west.*.outbid": 1.0}})
    cols = ["value_low", "value_central", "value_high"]
    num = lambda df: df.loc[df.index.str.contains(r"\.outbid"), cols].replace("", np.nan).astype(float)
    check("T0a transform x1 leaves every outbid row's values equal", num(same).equals(num(t)))
    z = gaprun_t.transform(t, {"scale_rows": {"west.transformer.outbid*": 0.0}})
    check("T0b transform x0 zeroes the row", float(z.loc["west.transformer.outbid", "value_high"]) == 0.0)
    a = gaprun_t.add_rows(t, [DEAL_ROW])
    check("T0c rows_extra adds deal.q when params/ lacks it, else leaves it", "deal.q" in a.index and len(a) == len(t) + (0 if "deal.q" in t.index else 1))
    bad = dict(DEAL_ROW, value_central="3")
    try:
        gaprun_t.add_rows(a, [bad])
        check("T0d rows_extra refuses a row with other values", False)
    except AssertionError:
        check("T0d rows_extra refuses a row with other values", True)
    # PERT is location-scale: a row scaled by f draws f x its draw (u unchanged)
    t2 = gaprun_t.transform(t, {"scale_rows": {"west.goes.outbid": 0.3}})
    n1, X1 = sample(t.loc[["west.goes.outbid"]], 200, 1, "pert")
    n2, X2 = sample(t2.loc[["west.goes.outbid"]], 200, 1, "pert")
    check("T0e a scaled PERT row draws exactly factor x the draw", np.allclose(X2[:, 0], 0.3 * X1[:, 0], rtol=1e-12, atol=1e-15),
          f"max rel {np.max(np.abs(X2[:, 0] - 0.3 * X1[:, 0])):.2e}")


def t6_config():
    import yaml
    c = yaml.safe_load(open("configs/toy.yaml"))
    r = c["phase6"]["retaliation"]
    check("T6 configs/toy.yaml phase6.retaliation TCd / R4d = the texts the items carry", r.get("TCd") == TCd and r.get("R4d") == R4d)
    w = [tuple(x) for x in c["phase6"]["report"]["west"]]
    check("T6b report.west has (M, TCd) and (M, R4d); report.headline unchanged (8 pairs, replicate snapshot)",
          ("M", "TCd") in w and ("M", "R4d") in w and len(c["phase6"]["report"]["headline"]) == 8)
    t = load_params("params")
    have = "deal.q" in t.index
    same = have and [t.loc["deal.q", k] for k in ("value_low", "value_central", "value_high")] == ["1", "2", "4"]
    print(("INFO " if not have else ("PASS " if same else "FAIL ")) + "T6c deal.q in params/: " + ("not yet (append rt/rows_R.csv before any p6 run)" if not have else str(same)))
    if have and not same:
        FAILS.append("T6c")


def t1_e3(tmp):
    """gaprun_t with no new key equals stage_b gaprun.py, same item, same tree (E3 for the copy)."""
    it = {"name": "e3", "variant": "ndaa_all_measures", "pairs": [["M", "TC"], ["M-mix", "TC"], ["M-fold", "TCf"], ["M", "R0"]],
          "series": ["relative_installed", "delay_china_installed", "delay_west_installed"]}
    a, b = Path(tmp) / "a", Path(tmp) / "b"
    a.mkdir(), b.mkdir()
    run_items({"draws": N, "items": [it]}, a)
    run_items({"draws": N, "items": [it]}, b, "docs/writeup/v3/stage_b/runners/gaprun.py")
    d = float((ld(a, "e3") - ld(b, "e3")).abs().max())
    check("T1 E3: gaprun_t = stage_b gaprun.py (no transform)", d == 0.0, f"max|diff| {d}")


def t2_deal(tmp):
    it = {"name": "deal_inf", "variant": "default", "retaliation_extra": DEF["retaliation_extra"], "rows_extra": DEF["rows_extra"],
          "overrides": {"deal.q": 1e9}, "pairs": [["M", "TC"], ["M", "TCd"], ["M-mix", "TC"], ["M-mix", "TCd"], ["M", "R4"], ["M", "R4d"]]}
    it2 = {"name": "deal", "variant": "default", "retaliation_extra": DEF["retaliation_extra"], "rows_extra": DEF["rows_extra"],
           "pairs": [["M", "TC"], ["M", "TCd"], ["M", "R4"], ["M", "R4d"]]}
    run_items({"draws": N, "items": [it, it2]}, tmp)
    x = ld(tmp, "deal_inf")
    for a, r, rd in (("M", "TC", "TCd"), ("M-mix", "TC", "TCd"), ("M", "R4", "R4d")):
        d = float((x.loc[(a, r)] - x.loc[(a, rd)]).abs().max())
        check(f"T2 deal.q = 1e9: ({a}, {rd}) = ({a}, {r}) exactly", d == 0.0, f"max|diff| {d}")
    y = ld(tmp, "deal")
    w = lambda r: y.loc[("M", r, "delay_west_installed")]
    check("T2b deal.q drawn: R4d West delay <= R4's in every draw and quarter", bool((w("R4d") <= w("R4") + 1e-9).all()))
    check("T2c deal.q drawn: TCd West delay <= TC's in every draw and quarter", bool((w("TCd") <= w("TC") + 1e-9).all()))


def t3_r4t(tmp):
    base = {"variant": "default", "pairs": [["M-mix", "R4"], ["M", "R4"]]}
    its = [dict(base, name="r4"), dict(base, name="id", transform={"scale_rows": {p: 1.0 for p in DEF["r4t_ai_rows"] + DEF["r4t_commodity_rows"]}}),
           dict(base, name="s0noai", transform=r4t(0.0, ai=False))] + [dict(base, name=f"s{s}", transform=r4t(s)) for s in (0.0, 0.3, 0.7, 1.0)]
    run_items({"draws": N, "items": its}, tmp)
    r4 = ld(tmp, "r4")
    for nm in ("id", "s0noai"):
        d = float((ld(tmp, nm) - r4).abs().max())
        check(f"T3 R4t with s = 0 and no AI targeting ({nm}) = R4 exactly", d == 0.0, f"max|diff| {d}")
    m = [float(ld(tmp, f"s{s}").loc[("M-mix", "R4", "delay_west_installed")].mean()) for s in (0.0, 0.3, 0.7, 1.0)]
    m0 = float(r4.loc[("M-mix", "R4", "delay_west_installed")].mean())
    check("T3b mean West delay rises: R4 <= R4t(AI) <= s 0.3 <= 0.7 <= 1", all(x <= y + 1e-9 for x, y in zip([m0] + m, m)), str([round(v, 3) for v in [m0] + m]))


def t4_rbb(run):
    a = argparse.Namespace(run=run, H=rbb.DEF["H"], T=rbb.DEF["T"], G=rbb.DEF["G"], S="robustness")
    dc, dw, rel, n = rbb.load(a, "TC")
    u = rbb.u_draws(n)
    one, zero = np.ones(n), np.zeros(n)
    m, ch, R, Rn = rbb.months(dc, dw, u, zero, {b: one for b in rbb.BILLS})
    d = max(float(np.abs(m[w, k] - rel[w][k]).max()) for w in ("H", "T", "S") for k in rel[w])
    check("T4a p0 = 0, every p = 1 gives the TC pairs (headline, NDAA as written, MATCH alone)", d < 1e-9, f"max|diff| {d:.1e}")
    # the saved given-RASA pair charges TC to the MATCH arm only (RASA's arm without retaliation): under consistent charging (RASA alone
    # also retaliates) it cancels, so H - RASA-alone = that pair + dw
    dg = max(float(np.abs((m["H", k] - m["R", k]) - (rel["G"][k] + dw[k[1]])).max()) for k in rel["G"])
    check("T4a2 canonical H - RASA alone = the given-RASA pair + dw (TC cancels when RASA alone carries it too)", dg < 1e-9, f"max|diff| {dg:.1e}")
    m, ch, R, Rn = rbb.months(dc, dw, u, zero, {b: zero for b in rbb.BILLS})
    import pyarrow.parquet as pq
    r0 = pq.read_table(rbb.DEF["H"], columns=["q_since_cut", "draw", "value"], filters=[("allied", "==", "M"), ("retaliation", "==", "R0"),
                       ("series", "==", "relative_installed"), ("q_since_cut", "in", rbb.QQ)]).to_pandas()
    dr = max(float(np.abs(m["H", ("M", q)] - r0[r0.q_since_cut == q].sort_values("draw").value.to_numpy(np.float64)).max()) for q in rbb.QQ)
    check("T4b every p = 0 (no bill draws retaliation) gives the R0 pair", dr < 1e-5, f"max|diff| {dr:.1e} (float32 files)")
    m, ch, R, Rn = rbb.months(dc, dw, u, one, {b: one for b in rbb.BILLS})
    check("T4c p0 = 1 (retaliation whatever Congress does): zero paired charge for every bill",
          all(float(np.abs(ch[w][q]).max()) == 0.0 for w in ch for q in rbb.QQ))
    P = rbb.p_draws(n)
    p0, pb = rbb.regime_p("record_mineral", P, n)
    m, ch, R, Rn = rbb.months(dc, dw, u, p0, dict(pb, RASA=zero))
    check("T4d p_RASA = 0 (the arm adds no odds; the plan's p_arm = p0): zero charge on RASA's add-on",
          all(float(np.abs(ch["H"][q] - ch["T"][q]).max()) == 0.0 for q in rbb.QQ))
    prev, ok = None, True
    for pm in np.linspace(0, 1, 11):
        m, ch, R, Rn = rbb.months(dc, dw, u, p0, dict(pb, MATCH=np.full(n, pm)))
        cur = m["S", ("M-mix", 8)]
        if prev is not None and np.any(cur > prev + 1e-12):
            ok = False
        prev = cur
    check("T4e monotone: MATCH-alone months fall (weakly) in every draw as p_MATCH rises", ok)
    names, X = sample(pd.DataFrame([{**{k: "" for k in PARAM_COLUMNS}, "param": "retal.u", "value_low": "0", "value_central": "0.5",
                                     "value_high": "1"}]).set_index("param"), n, 1, "pert")
    check("T4f u = default_rng([1, crc32('retal.u')]) = the stream core.sample gives a row retal.u", np.allclose(X[:, 0], u, atol=1e-12)
          and np.array_equal(u, np.random.default_rng([1, zlib.crc32(b"retal.u")]).random(n)))


def t5_fw(run):
    a = argparse.Namespace(run=run, H=fw.DEF["H"], T=fw.DEF["T"], Hf="none", Tf="none")
    R, meta = fw.run(a)
    check("T5a TCf = TC in every draw where the model's fold is not drawn", meta["nonfold_max_abs_diff"] == 0.0)
    nv = R[R.rule == "never"]
    check("T5b rule never (pi = 0) = the hold pair (median)", bool(np.allclose(nv.p50, nv.hold_p50, atol=1e-9)))
    mr = R[R.rule == "model_rate"]
    hold, fold, forced, F, D = fw.load(a)
    dmax = 0.0
    for _, row in mr.iterrows():
        r, rf, q = row.response, fw.RESP[row.response], row.year * 4
        fn = fw.QUANT[row.quantity]
        dmax = max(dmax, abs(row["mean"] - float(fn(fold, rf, q).mean())))
    check("T5c pi = the model's own fold rate by depth quintile reproduces the model's TCf mean (IPW consistency)", dmax < 0.15, f"max|diff| {dmax:.3f} months; the IPW residual (fold.prob is tied to the relief rows within a quintile); the forced-fold items make it exact")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-model", action="store_true")
    ap.add_argument("--run", default="runs/p6-423ef162465e")
    a = ap.parse_args()
    t0_unit()
    t6_config()
    t4_rbb(a.run)
    t5_fw(a.run)
    if not a.no_model:
        for f in (t1_e3, t2_deal, t3_r4t):
            with tempfile.TemporaryDirectory(dir="docs/writeup/v3/tonight/v2/_scratch/modr") as tmp:
                f(tmp)
    print(f"\n{'ALL PASS' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
