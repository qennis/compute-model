"""QV: two robustness specifications, never the default. litho_uptime_floor (model.litho_uptime_floor record; review AR13 F2(c)): the
litho group's Western scanners running as the parts channels leave them are at least litho.uptime_floor of the fleet for the first
litho.uptime_floor_q quarters after the cut starts. alt_tier_tsv (model.alt_tier_tsv on; blocks HBL and MEMT): the capacity tier's cap
scaled by the binding HBM group's chips over the baseline's. With both off the model is the one before (identity); each variant moves
the output its way; the batch paths equal the per-draw code and the kernel the numpy path."""

import functools
import re

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, bseries, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows

FLOOR, FLOOR_Q = "litho.uptime_floor", "litho.uptime_floor_q"


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_flags_off_variants_in_the_set_and_unread_rows():
    cfg, table, _ = _setup()
    assert cfg["model"]["litho_uptime_floor"] == "off" and cfg["model"]["alt_tier_tsv"] == "off"  # never the default
    v = cfg["variants"]
    assert v["litho_uptime_floor"] == {"litho_uptime_floor": "record"} and v["alt_tier_tsv"] == {"alt_tier_tsv": "on"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    for sp in ("litho_uptime_floor", "alt_tier_tsv"):
        assert sp in plan["robustness_rule"]["specs"] and sp in cfg["phase6"]["specs"], sp
    for name, x in v.items():  # no old-rule set or chain step carries them (off is the rule everywhere)
        if isinstance(x, dict):
            assert x.get("litho_uptime_floor", "off") in ("off", "record") and (name == "litho_uptime_floor" or "litho_uptime_floor" not in x), name
            assert name == "alt_tier_tsv" or "alt_tier_tsv" not in x, name
    assert {"litho_uptime_floor", "alt_tier_tsv"} <= set(sides.verified()[1])  # China-only settings
    u = unread_rows(cfg, table.index)
    assert FLOOR in u and FLOOR_Q in u
    u = unread_rows(_with(cfg, litho_uptime_floor="record"), table.index)
    assert FLOOR not in u and FLOOR_Q not in u
    t = table.loc[[FLOOR, FLOOR_Q]]
    assert list(t.value_central.astype(float)) == [0.935, 8.0] and (t.value_low == "").all() and (t.value_high == "").all()
    assert all(e in table.loc[FLOOR, "note"] for e in ("W4-078", "Q3-I-040"))  # the record it is read from


# --- the floor ----------------------------------------------------------------------------------------------------------------------

HARD = {
    "litho.light_src.r_keep": 0.05,
    "scenario.cut_effectiveness.part": 1.0,
    "litho.light_src.alpha": 0.0,
    "litho.stage_optics.alpha": 0.0,
    "litho.gen_spares.alpha": 0.0,
    "litho.dom_jp_part.alpha": 0.0,
    "litho.resist.alpha": 0.0,
}


def _hard(P, n):
    """Draws whose scanners lose most of their parts channel (AR13 F2's draw 545: the light source's refurbishment and the parts'
    substitution at the bottom of their ranges, the cut fully effective on parts)."""
    return dict(P, **{k: np.full(n, v) for k, v in HARD.items()})


def _lift_q(z):
    """The quarter the licensed lift switches on (block DR, licensed_lift latch): the first quarter whose licensed stream more than
    doubles the quarter before's (the switch replaces the ration flow by the alternative supply); the run's length if never."""
    x = np.asarray(z["nonfab"]["licensed"], dtype=float)
    jump = np.flatnonzero(x[1:] > 2.0 * np.maximum(x[:-1], 1e-12))
    return int(jump[0]) + 1 if jump.size else len(x)


# --- the floor's bars (D-RS-TF-03: decided after the advocate/skeptic debate) ----------------------------------------------------

EXTRA = [(1, 6), (3, 2), (4, 10), (5, 2)]  # hard cases of the 96-draw sweep (validation/restructure/testfix/FLOOR_SWEEP.csv)
JP_VARIANT = {"etch.dom_esc.jp_share": 0.8}  # seed 811 draw 4 at the row's central (FB-TF-14)


def _draws():
    """The committed draws: seed 811 x 6, the sweep's hard cases (seed n x 12), and seed 811's draw 4 at jp_share 0.8."""
    cfg, table, _ = _setup()
    P = _hard(_P(table, cfg, 6, 811), 6)
    out = [batch.draw(P, i) for i in range(6)]
    for seed, i in EXTRA:
        out.append(batch.draw(_hard(_P(table, cfg, 12, seed), 12), i))
    return out + [dict(out[4], **JP_VARIANT)]


def _cut(p, S, s):
    lever = s.get("lever_name") or p.get(f"{s['params']}.lever")
    return bool(S.get(lever))


def _down(cfg, z, zb):
    """The litho shortfall kappa reads (china._chain_output, kappa_mode capacity_need): max(0, 1 - litho_raw / the baseline's
    litho_need), from the run's own outputs."""
    assert cfg["model"].get("kappa_mode") == "capacity_need", "bar B's intensity channel reads kappa_mode capacity_need"
    return np.maximum(0.0, 1.0 - z["litho_raw"] / np.maximum(zb["litho_need"], china.EPS))


def _side_ok(p, cfg, S, a, b, g, t, dn=None):
    """B2-B4 for group g at step t: less running capacity; the W tools lost (a share of the fleet) within the largest fill loss
    among g's W parts; for a non-litho g, a part pool on a cut lever lower with the floor. Returns the first failing bar or ''."""
    # B2 (D-RS-TF-03i): running capacity, W and D weighted by their per-tool rates as china._raw (china.py:1518) reads them
    if not b["raw_U"][g][t] < a["raw_U"][g][t]:
        # process intensity (D-RS-TF-04g, FB-TF-38): cap = raw / (kappa0 (1 + beta x down)) (china._chain_output), so a group's
        # chips fall with its running capacity unchanged when the floor run's litho shortfall is larger. That shortfall is then
        # litho's own: its throughput lower, which must pass litho's own B2-B3, or the baseline's need higher (the floored baseline)
        if dn is not None and g != "litho" and dn[1][t] > dn[0][t] * (1 + 1e-12) + 1e-15:
            if b["litho_raw"][t] < a["litho_raw"][t] * (1 - 1e-12):
                return _side_ok(p, cfg, S, a, b, "litho", t)
            return ""
        return "(B2) the binding side has no less running capacity"
    parts = [s for s in china.part_specs(p, cfg) if s["group"] == g]
    fill = lambda z, n: z["installed"][n][t] / z["slots"][n][t] if z["slots"][n][t] > 0 else 1.0
    loss = max([fill(a, s["name"]) - fill(b, s["name"]) for s in parts if s["vintage"] == "W"] or [0.0])
    if (a["U"][g]["W"][t] - b["U"][g]["W"][t]) / b["N"][g]["W"][t] > loss + 1e-9:
        return "(B3) more W tools lost than any W part's fill"
    lower_pool = lambda s: b["Q"][s["name"]][t] < a["Q"][s["name"]][t] - 1e-9
    if g != "litho" and not any(lower_pool(s) and _cut(p, S, s) for s in parts):  # litho: dropped, B2 + B3 imply it (03i)
        return "(B4) no part pool of the binding side is lower"
    return ""


def _bar_b(p, cfg, S, a, b, end, tag, a0, b0):
    """Bar B (production) at every step where made is lower with the floor; a = the run without it, b = with it; a0, b0 their
    baselines (for the litho shortfall kappa reads)."""
    dn = (_down(cfg, a, a0), _down(cfg, b, b0))
    _, _, grid = _setup()
    gain = china._grown(p, cfg, grid, p["conv.chip_growth_q"], np.arange(grid.n) * grid.dt_q) ** (1 - p["conv.chip_growth_tool_share"])
    for t in np.flatnonzero(b["made"] < a["made"] * (1 - 1e-9) - 1e-12):
        B = b["side"][t]
        assert not (t < end and B == "litho"), ("(B0) litho binds a shortfall before floor_end", tag, t)
        X = (lambda z: z["hbm_side"][t]) if B == "hbm" else (lambda z: z["chips"][B][t])
        assert a["made"][t] - b["made"][t] <= (X(a) - X(b)) * gain[t] * (1 + 1e-9) + 1e-12, ("(B1) made lost beyond the binding side's chips", tag, t, B)
        if B != "hbm":
            why = _side_ok(p, cfg, S, a, b, B, t, dn)
        else:
            hb = [g for g in b["chips"] if g in a["chips"] and cfg["china"]["groups"][g]["chain"] == "hbm"]
            g_h = min(hb, key=lambda g: b["chips"][g][t])
            if b["chips"][g_h][t] < a["chips"][g_h][t] * (1 - 1e-12):
                why = _side_ok(p, cfg, S, a, b, g_h, t, dn)
            else:  # the outside memory: a logic group lower with its cut pool lower, or the imported HBM stock drawn earlier
                logic = any(
                    b["chips"][g][t] < a["chips"][g][t] and not _side_ok(p, cfg, S, a, b, g, t, dn)
                    for g in b["chips"]
                    if cfg["china"]["groups"][g]["chain"] == "logic"
                )
                early = np.any(np.cumsum(b["mem_drawn"])[:t] > np.cumsum(a["mem_drawn"])[:t] * (1 + 1e-12))
                why = "" if logic or early else "(B5) outside memory lower with no logic loss and no earlier draw"
        assert not why, (why, tag, t, B)


def _c_allowed(a, b, dt):
    """Bar C's bound, derived from the stock's own recursion (retire_mode split, china.simulate: by_age = concat([added],
    (by_age x f_t)[:-1])), so for d = x_on - x_off: d_{t+1} = f_on x shift(d) + (f_on - f_off) x shift(x_off) + (added_on -
    added_off), with every survival <= 1. A lower stock at t is then at most (i) what entered less before t (production at its FU share and the non-fab inflow,
    whose response streams answer each run's own shortfall: D-RS-TF-04a), each step's carried by the floor run's own survival of
    its cohorts (china._cohort_share of its surv_hist), plus
    (ii) what the floor run's lower survival retired sooner, bin by bin: sum over u < t of sum over bins (f_off - f_on)+ x the off
    run's stock in that bin before step u's survival (by_age_hist; D-RS-TF-04). (ii) is the scarcity stretch (L (1 + lambda s_t)),
    smaller when the floor run is less short of its baseline."""

    def entered(z):  # what entered the counted stock at each step (made at its FU share + the non-fab inflow, the response's
        # licensed and smuggled flows included): bin 0 of the next step's stock by age; the last step's entry is in no N_Z
        return np.concatenate((z["by_age_hist"][1:, 0], [0.0])) / dt

    carried = (china._cohort_share(b["surv_hist"]) * (entered(b) - entered(a))[None, :]).sum(axis=1)  # no BLAS: plain sums
    retired = (np.maximum(a["surv_hist"] - b["surv_hist"], 0.0) * a["by_age_hist"]).sum(axis=1)
    return -carried * dt + np.concatenate(([0.0], np.cumsum(retired)[:-1]))  # signed (D-RS-TF-04g, FB-TF-35)


def _bar_c(a, b, switch_ok, tag, dt):
    """Bar C (stock), two-sided (D-RS-TF-04g): at every step the off run's stock less the floor run's is at most _c_allowed, the
    recursion's signed bound (negative where the floor run took in more, so its stock must be that much higher, less what it
    retired sooner); with the response, D345a's later switch is the one exception. Tolerance: rounding only."""
    allowed = _c_allowed(a, b, dt)
    for t in np.flatnonzero(a["N_Z"] - b["N_Z"] > allowed + 1e-12 * a["N_Z"]):
        sw = switch_ok and _lift_q(b) > _lift_q(a) and _lift_q(a) <= t
        assert sw, ("(C) stock lower beyond the production lost and the stretch's retirement", tag, t, a["N_Z"][t] - b["N_Z"][t], allowed[t])


def _entry_ok(p, cfg, z, base, dt, tag):
    """D-RS-TF-04c item 1 (FB-TF-26): what enters the counted stock, as bar C reads it (bin 0 of the next step's
    by_age_hist), is the model's production and non-fab inflow at their FU shares, computed apart from the stock (china.simulate:
    entered[t] = made_in = w["made"] x made; inflow_in = sum(w[k] x out["nonfab"][k][t]) for k != rented, china.py:2685, 2697;
    by_age = concat([(made_in + inflow_in) dt], ...), china.py:2730). The FU shares as china.simulate builds w (china.py:2141)."""
    m = cfg["model"]
    assert m.get("nonfab") == "components" and m.get("retire_mode") == "split", "bar C's entry check reads the components / split run"
    nf, tier = china.nonfab_keys(m), m.get("fu_threshold", "T2k")
    w = {k: 1.0 for k in ("made",) + nf}
    if m.get("stock_def", "all") == "fu":
        w = dict(
            made=p[f"conv.fu.share_new.{tier}"],
            licensed=p[f"nonfab.licensed.fu_share.{tier}"],
            smuggled=p[f"nonfab.smuggled.fu_share.{tier}"],
            stockpile=p[f"conv.fu.share_new.{tier}"],
            rented=p["nonfab.rented.fu_share"],
        )
        if china.COMPLIANT in nf:
            w[china.COMPLIANT] = p[f"nonfab.compliant.fu_share.{tier}"]
    want = (w["made"] * z["made"] + sum(w[k] * z["nonfab"][k] for k in nf if k != "rented")) * dt
    got = z["by_age_hist"][1:, 0]
    # the one exception: a scenario's stock above its baseline's sheds the excess from its youngest cohorts (scarce_life_held's
    # stretch, response_cap held: china.py:2570-2595), so bin 0 is lower there, never higher
    at_cap = np.zeros(got.size, bool) if base is None else z["N_Z"][1:] >= base["N_Z"][1:] * (1 - 1e-12)
    ok = np.isclose(got, want[:-1], rtol=1e-12, atol=0.0) | (at_cap & (got <= want[:-1] * (1 + 1e-12)))
    assert ok.all(), ("(C) what enters the stock is not the FU production and inflow", tag, np.flatnonzero(~ok))


def _inflow_ok(p, grid, a0, a, b0, b, response, tag):
    """D-RS-TF-04c items 2-3: the floor run's non-fab streams. Response off: equal to the off run's, stream by stream. Response on
    (china.simulate's demand_response block): a stream is lower with the floor only where the response's own rule lets it be: the
    lagged shortfall s_ = max(0, 1 - made[t - lag] / base made[t - lag]) (china.py:2654) or the gap base N_Z - N_Z that caps
    what the response adds (china.py:2657) is smaller; for licensed, s_ smaller at any step up to t (the latch) or more licensed taken
    at an earlier step (the cumulative cap), china.py:2662-2675. a0, b0: the baselines of the off run a and the floor run b."""
    for k in a["nonfab"]:
        x0, x1 = np.asarray(a["nonfab"][k]), np.asarray(b["nonfab"][k])
        if not response:
            assert np.array_equal(x0, x1), ("(C) a non-fab stream differs with the floor, response off", tag, k)
            continue
        lag = max(1, grid.steps(p["nonfab.response.lag_q"]))

        def short(z, z0):
            r = np.maximum(0.0, 1.0 - z["made"] / np.maximum(z0["made"], china.EPS))
            return np.concatenate((np.zeros(lag), r[:-lag]))

        s0, s1 = short(a, a0), short(b, b0)
        g0, g1 = np.maximum(0.0, a0["N_Z"] - a["N_Z"]), np.maximum(0.0, b0["N_Z"] - b["N_Z"])
        less = s1 < s0 * (1 - 1e-12)
        if k == "licensed":  # the latch keeps an earlier smaller shortfall's effect; the cumulative cap leaves less after the
            # floor run took more licensed earlier (dr["cap"][t] - dr["cum"], china.py:2662-2675)
            more = np.concatenate(([False], np.maximum.accumulate(x1 > x0 * (1 + 1e-12))[:-1]))
            less = np.maximum.accumulate(less) | more
        ok = less | (g1 < g0 * (1 - 1e-12))
        bad = np.flatnonzero((x1 < x0 * (1 - 1e-12)) & ~ok)
        assert bad.size == 0, ("(C) a non-fab stream lower with the floor where the response's shortfall and gap are not", tag, k, bad)


def _floor_bars(cfg, on, draws, tamper=None):
    """Bars A, B, C on the draws; returns (draws where the floor held scanners up before its end, draws where they fell below the
    floor after it). tamper(i, z0, z1, y0, y1) -> (z1, y1): the output mutants only."""
    _, _, grid = _setup()
    S = phase2.specs(cfg)[0]["M"]
    nodr, nodr_on = _with(cfg, demand_response="off"), _with(on, demand_response="off")
    held = fell = 0
    for i, p in enumerate(draws):
        end = grid.cut_step(p) + grid.steps(p[FLOOR_Q])
        b0, b1 = china.simulate(p, cfg, grid), china.simulate(p, on, grid)
        z0, z1 = china.simulate(p, cfg, grid, S, base=b0), china.simulate(p, on, grid, S, base=b1)
        c0, c1 = china.simulate(p, nodr, grid), china.simulate(p, nodr_on, grid)
        y0, y1 = china.simulate(p, nodr, grid, S, base=c0), china.simulate(p, nodr_on, grid, S, base=c1)
        if tamper is not None:
            z1, y1 = tamper(i, z0, z1, y0, y1)
        # A: the floor's definition. The baseline exactly (its own fleet: D-RS-TF-03 item 1); the scenario one-sided, since the
        # floor's lower per-tool use feeds back on litho's own pools (D-RS-TF-02a (ii))
        nb = b1["N"]["litho"]["W"]
        assert np.array_equal(b1["U"]["litho"]["W"], np.maximum(b0["U"]["litho"]["W"], np.where(np.arange(grid.n) < end, p[FLOOR] * nb, 0))), (
            "(A) the baseline's uptime is not the floored one",
            i,
        )
        n = z1["N"]["litho"]["W"]
        u0, u1 = z0["U"]["litho"]["W"], z1["U"]["litho"]["W"]
        assert np.all(u1[:end] >= p[FLOOR] * n[:end] - 1e-9), ("(A) the scenario's uptime is below floor x fleet", i)
        # A (D275; D-RS-TF-03d): the litho parts' wear and exposure read the unfloored count (U_parts), never the floored U, at
        # every step, in every run; and the floored uptime is max(unfloored, floor x fleet) inside the window, the unfloored after it
        lit = [
            (x["name"], x["vintage"], china._get(p, x["params"], "mean_yr", "part") < cfg["model"]["consumable_threshold_yr"])
            for x in china.part_specs(p, cfg)
            if x["group"] == "litho"
        ]  # a consumable (flow) part as china._parts reads it
        for z, tag in ((b0, "base off"), (b1, "base on"), (z0, "off"), (z1, "on"), (y0, "off, no response"), (y1, "on, no response")):
            for name, v, flow in lit:
                assert np.array_equal(z["wear_tools"][name], z["U_unfloored"]["litho"][v]), (
                    "(A) a litho part's wear reads the floored count, not U_parts",
                    i,
                    tag,
                    name,
                )
                # the use itself (D-RS-TF-03f, FB-TF-18): what the failures and the drain read, recomputed from the unfloored count
                uu, up, cr = z["U_unfloored"]["litho"][v], z["up_used"][name], z["can_run_used"][name]
                safe = np.where(up > 0, up, 1.0)
                if flow:
                    want, got = np.where(up > 0, cr * uu / safe, 0.0), z["running_used"][name]
                else:  # set at step t from that step's wear, read by _step_cohort at t + 1
                    want, got = (z["wear_util"]["litho"] * np.where(up > 0, np.minimum(1.0, uu / safe), 0.0))[:-1], z["exposure_used"][name][1:]
                assert np.array_equal(got, want), ("(A) a litho part's exposure as used is not from the unfloored count", i, tag, name)
        for z in (b0, b1, z0, z1, y0, y1):  # every flow part's drain is the code's (D-RS-TF-04h; china.simulate's flow drain):
            for x in china.part_specs(p, cfg):  # f = min(the pool before it, n x rate x the running tools x the group's wear util)
                if china._get(p, x["params"], "mean_yr", "part") < cfg["model"]["consumable_threshold_yr"]:
                    nm = x["name"]
                    want = np.minimum(z["pool_pre"][nm], z["drain_rate"][nm] * z["running_used"][nm] * z["wear_util"][x["group"]])
                    assert np.allclose(z["drain"][nm], want, rtol=1e-12, atol=0.0), (
                        "(A) a flow part's drain is not the code's",
                        i,
                        nm,
                    )  # rtol: n x rate x running is ordered (n x running) x rate there
        for z in (b0, b1, z0, z1, y0, y1):  # the floor touches litho's W count only (china.simulate: g == lg and v == "W")
            for g in z["U"]:
                for v in z["U"][g]:
                    assert (g == "litho" and v == "W") or np.array_equal(z["U"][g][v], z["U_unfloored"][g][v]), (
                        "(A) the floor moved a count other than litho's W",
                        i,
                        g,
                        v,
                    )
        for z in (b1, z1, y1):
            uf, nn = z["U_unfloored"]["litho"]["W"], z["N"]["litho"]["W"]
            assert np.array_equal(z["U"]["litho"]["W"], np.where(np.arange(grid.n) < end, np.maximum(uf, p[FLOOR] * nn), uf)), (
                "(A) the floored uptime is not max(unfloored, floor x fleet) in the window and the unfloored after it",
                i,
            )
        _bar_b(p, cfg, S, z0, z1, end, (i, "response on"), b0, b1)
        _bar_b(p, cfg, S, y0, y1, end, (i, "response off"), c0, c1)
        for z, zb, tag in (
            (b0, None, "base off"),
            (b1, None, "base on"),
            (z0, b0, "off"),
            (z1, b1, "on"),
            (y0, c0, "off, no response"),
            (y1, c1, "on, no response"),
        ):
            _entry_ok(p, cfg, z, zb, grid.dt_q, (i, tag))
        _inflow_ok(p, grid, c0, y0, c1, y1, False, (i, "response off"))
        _inflow_ok(p, grid, b0, z0, b1, z1, True, (i, "response on"))
        _bar_c(y0, y1, False, (i, "response off"), grid.dt_q)
        _bar_c(z0, z1, True, (i, "response on"), grid.dt_q)
        held += bool(np.any(u1[:end] > u0[:end] + 1e-9))
        fell += bool(np.any(u1[end:] < p[FLOOR] * n[end:] - 1e-9))  # after the end, below the floor again
    assert held, "the floor held no scanner up in any draw"
    assert fell, "the scanners never fell below the floor after its end"
    return held, fell


def test_the_floor_holds_the_scanners_up_for_its_quarters_then_lets_them_fall():
    """The floor (litho_uptime_floor record) on hard draws: seed 811 x 6, the 96-draw sweep's hard cases and seed 811's draw 4 at
    jp_share 0.8 (D-RS-TF-03). Bars as decided after the advocate/skeptic debate:
    A: the floor's definition. The baseline's uptime is max(off, floor x its own fleet), exactly. The scenario's is at least
       floor x fleet through floor_end (D-RS-TF-03f: not the off run's, since parts ageing can leave it a little lower,
       D-RS-TF-03c, FB-TF-15). D275: the litho parts' wear and exposure read the unfloored count (U_parts,
       output wear_tools) at every step in every run, and the floored uptime is max(unfloored, floor x fleet) inside the window and
       the unfloored after it (D-RS-TF-03d; pool levels are not compared: parts ageing can lower them, D-RS-TF-03c).
    B: at every step where made is lower with the floor (either response setting), on the side binding in the floor run
       (`side`: a logic group, or "hbm", the weakest HBM group plus outside memory):
       B0: before floor_end it is not litho.
       B1: made lost <= that side's chip loss x gain^(1 - s).
       B2-B4: the side has less running capacity (W and D weighted by their per-tool rates, china._raw; D-RS-TF-03i); its W tools
       lost (a share of the fleet) are within the largest fill loss among its W parts; for a non-litho side, one of its part
       pools on a cut lever is lower (for litho B2 + B3 imply a lower fill).
       For outside memory: a logic group lower that way, or the imported HBM stock drawn earlier.
       The mechanisms: QVMECH's pull-forward of a cut pool (qvmech.csv), litho's own pools (D-RS-TF-02a (ii)), and the imported
       HBM stock.
    C: a lower stock is at most what entered less before it (production and the non-fab inflow), carried by the model's own
       survival of the cohorts (retire_mode split), plus what the floor run's smaller scarcity stretch retired sooner, bin by bin
       (derived from the stock's recursion; D-RS-TF-03a, D-RS-TF-04a: _c_allowed); or, with the response, D345a's later switch.
    No fitted size cap and no "never lower before floor_end": the evidence refutes both (FB-TF-14; D-RS-TF-02a). The size is
    guarded by the derived bounds (B1, C) and shown by test_the_floor_bars_catch_realistic_size_errors (D-RS-TF-04)."""
    cfg, _, _ = _setup()
    _floor_bars(cfg, _with(cfg, litho_uptime_floor="record"), _draws())


@pytest.mark.parametrize("mutant", ["floor_disabled", "floor_zero"])
def test_the_floor_bars_fail_if_the_floor_stops_holding_the_scanners_up(mutant):
    """With the floor switched off (the flag off in the 'on' run), the scenario's uptime falls below floor x fleet (bar A). At zero
    (litho.uptime_floor 0) the floor holds no scanner up."""
    cfg, _, _ = _setup()
    draws = _draws()
    if mutant == "floor_disabled":
        on, match = cfg, "(A) the scenario's uptime is below floor x fleet"
    else:
        on, match, draws = _with(cfg, litho_uptime_floor="record"), "the floor held no scanner up", [dict(p, **{FLOOR: 0.0}) for p in draws]
    with pytest.raises(AssertionError, match=re.escape(match)):
        _floor_bars(cfg, on, draws)


def _shift(x, t, d):
    """x with d moved out of step t into step t + 1: cumulative production d lower at step t only."""
    x = np.array(x, dtype=float)
    x[t], x[t + 1] = x[t] - d, x[t + 1] + d
    return x


def _mut_condition(i, z0, z1, y0, y1):  # draw 4, step 20 (litho binds): made 0.2% of cumulative lower there only
    if i != 4:
        return z1, y1
    c0, c1 = np.cumsum(z0["made"]), np.cumsum(z1["made"])
    return dict(z1, made=_shift(z1["made"], 20, c1[20] - 0.998 * c0[20])), y1


def _mut_dip(k, run):  # FB-TF-01's mutant: draw 4's stock 0.3% lower from step k to the horizon
    def f(i, z0, z1, y0, y1):
        if i != 4:
            return z1, y1
        if run == "b":
            return z1, dict(y1, N_Z=np.concatenate([y1["N_Z"][:k], 0.997 * y0["N_Z"][k:]]))
        return dict(z1, N_Z=np.concatenate([z1["N_Z"][:k], 0.997 * z0["N_Z"][k:]])), y1

    return f


def _mut_stock(t, x, run):  # D-RS-TF-04: draw 4's floor-run stock x lower at step t only (no switch: lift at 36)
    def f(i, z0, z1, y0, y1):
        if i != 4:
            return z1, y1
        k = {"on": z1, "off": y1}[run]
        k = dict(k, N_Z=np.where(np.arange(k["N_Z"].size) == t, (1 - x) * k["N_Z"], k["N_Z"]))
        return (k, y1) if run == "on" else (z1, k)

    return f


def _mut_made(t, x):  # D-RS-TF-04: draw 4's floor-run production x lower at step t only (response on)
    def f(i, z0, z1, y0, y1):
        if i != 4:
            return z1, y1
        return dict(z1, made=np.where(np.arange(z1["made"].size) == t, (1 - x) * z1["made"], z1["made"])), y1

    return f


_C_MSG, _B1_MSG = "(C) stock lower beyond the production lost and the stretch's retirement", "(B1) made lost beyond the binding side's chips"


_STOCK_CASES = [(20, 0.01), (20, 0.005), (30, 0.01), (30, 0.005)]  # (step, size); D-RS-TF-04g restores 0.5% at step 20


@pytest.mark.parametrize(
    "tamper, match",
    [(_mut_stock(t, x, r), _C_MSG) for r in ("on", "off") for t, x in _STOCK_CASES] + [(_mut_made(t, x), _B1_MSG) for t in (9, 14) for x in (0.01, 0.005)],
    ids=[f"stock{x:.1%}_s{t}_resp_{r}" for r in ("on", "off") for t, x in _STOCK_CASES] + [f"made{x}_s{t}" for t in (9, 14) for x in ("1%", "0.5%")],
)
def test_the_floor_bars_catch_realistic_size_errors(tamper, match):
    """Main's 12:30 ask (D-RS-TF-04): a stock error of 1% / 0.5% at one step (20 and 30; the floor's window is 5-12, its
    shortfall 13-15) fails bar C, and a production error of 1% / 0.5% fails B1, mid-window (step 9, where the runs make the same)
    and at a shortfall step (14, where B1 binds with equality), on the committed draws. Bar C is two-sided (D-RS-TF-04g), so a dip
    is caught even where the floor run's stock stays above the off run's (0.63% above at step 20 since D-RS-FLT-03)."""
    cfg, _, _ = _setup()
    with pytest.raises(AssertionError, match=re.escape(match)):
        _floor_bars(cfg, _with(cfg, litho_uptime_floor="record"), _draws(), tamper=tamper)


@pytest.mark.parametrize(
    "tamper, match",
    [
        (_mut_condition, "(B1) made lost beyond the binding side's chips"),
        (_mut_dip(17, "b"), "(C) stock lower beyond the production lost and the stretch's retirement"),
        (_mut_dip(25, "b"), "(C) stock lower beyond the production lost and the stretch's retirement"),
        (_mut_dip(17, "c"), "(C) stock lower beyond the production lost and the stretch's retirement"),
        (_mut_dip(25, "c"), "(C) stock lower beyond the production lost and the stretch's retirement"),
    ],
    ids=["condition", "dip17_b", "dip25_b", "dip17_c", "dip25_c"],
)
def test_the_floor_bars_catch_output_mutants(tamper, match):
    """Output mutants on draw 4 (D-RS-TF-01d, kept by D-RS-TF-03): made lower at a step with no chip loss; the review's stock dips."""
    cfg, _, _ = _setup()
    with pytest.raises(AssertionError, match=re.escape(match)):
        _floor_bars(cfg, _with(cfg, litho_uptime_floor="record"), _draws(), tamper=tamper)


# The skeptic's model mutants (D-RS-TF-03 item 6), each a source patch of china.simulate applied by monkeypatch, in the floor run only.
_LOOP_U = "        # fleet_split: from here on the chain is the AI subfleet's (UA); wear and the part pools stay the whole fleet's (U)\n"
MODEL_MUTANTS = {
    "nonlitho_after_end_-2%": (
        _LOOP_U,
        "        if floor_on and not policy and t >= floor_end:\n"
        "            U = {g: (U[g] if g == lg else {v: 0.98 * x for v, x in U[g].items()}) for g in U}\n" + _LOOP_U,
    ),
    "nonlitho_in_window_-1%": (
        _LOOP_U,
        "        if floor_on and not policy and t < floor_end:\n"
        "            U = {g: (U[g] if g == lg else {v: 0.99 * x for v, x in U[g].items()}) for g in U}\n" + _LOOP_U,
    ),
    "consumables_drain_+20%": (
        'f = min(s["S"], s["n"] * running * s["rate"] * uw[g])',
        'f = min(s["S"], s["n"] * running * s["rate"] * uw[g] * (1.2 if floor_on and not policy else 1.0))',
    ),
    "pools_take_floored_count": ("                U_parts[g][v] = U[g][v]\n", ""),
    "floor_on_all_groups": ('if floor_on and v == "W" and g == lg and t < floor_end:', 'if floor_on and v == "W" and t < floor_end:'),
    "made_lost_outside_chain_0.3%": ('        out["made"][t] = made\n', '        out["made"][t] = made * (0.997 if floor_on and not policy else 1.0)\n'),
    "exposure_reads_floored_U": (
        's["exposure"] = uw[g] * (min(1.0, U_parts[g][v] / up) if up > 0 else 0.0)',
        's["exposure"] = uw[g] * (min(1.0, U[g][v] / up) if up > 0 else 0.0)',
    ),  # FB-TF-18
    "made_entering_x0.997": (
        'entered[t] = made_in = w["made"] * made\n',
        'entered[t] = made_in = w["made"] * made * (0.997 if floor_on and not policy else 1.0)\n',
    ),  # FB-TF-26 (D-RS-TF-04c)
    "made_entering_x0.95": (
        'entered[t] = made_in = w["made"] * made\n',
        'entered[t] = made_in = w["made"] * made * (0.95 if floor_on and not policy else 1.0)\n',
    ),  # FB-TF-26 (D-RS-TF-04c)
    "inflow_entering_x0.9": (
        'inflow_in = sum(w[k] * out["nonfab"][k][t] for k in nf if k != "rented")',
        'inflow_in = sum(w[k] * out["nonfab"][k][t] for k in nf if k != "rented") * (0.9 if floor_on and not policy else 1.0)',
    ),  # FB-TF-26 (D-RS-TF-04c)
    "inflow_entering_x0.5": (
        'inflow_in = sum(w[k] * out["nonfab"][k][t] for k in nf if k != "rented")',
        'inflow_in = sum(w[k] * out["nonfab"][k][t] for k in nf if k != "rented") * (0.5 if floor_on and not policy else 1.0)',
    ),  # FB-TF-26 (D-RS-TF-04c)
    "nonfab_streams_x0.9": (
        'out["nonfab"][k][t] = streams[k][t] * start * (1 - reach[k][t])\n',
        'out["nonfab"][k][t] = streams[k][t] * start * (1 - reach[k][t]) * (0.9 if floor_on and not policy else 1.0)\n',
    ),  # FB-TF-26 (D-RS-TF-04c)
    "kappa_reads_a_hidden_down": (
        'need = (out["litho_raw"][t] if policy else base["litho_need"][t]) if by_need else None\n',
        'need = (out["litho_raw"][t] if policy else base["litho_need"][t]) if by_need else None  # mutant\n        need = need * 1.02 if floor_on and not policy and need is not None else need\n',
    ),  # D-RS-TF-04g (FB-TF-38)
}


def _patched_simulate(old, new):
    """china.simulate with one source edit, compiled in a copy of the module's namespace (no file is changed)."""
    import inspect
    import textwrap

    src = textwrap.dedent(inspect.getsource(china.simulate))
    assert src.count(old) == 1, old
    src = src.replace(old, new)
    if old == "                U_parts[g][v] = U[g][v]\n":  # the pools take the count after the floor (china.py:2483's rule undone)
        anchor = '                if v == "W":\n                    short = n_tools - U[g][v] > 1.0 + EPS\n'
        assert src.count(anchor) == 1
        src = src.replace(anchor, "                U_parts[g][v] = U[g][v]\n" + anchor)
    ns = dict(vars(china))
    exec(compile(src, china.__file__, "exec"), ns)
    return ns["simulate"]


MODEL_MATCH = {  # the bar each mutant fails first on the committed draws (D-RS-TF-03a, 03g)
    "nonlitho_after_end_-2%": "(B2) the binding side has no less running capacity",
    "nonlitho_in_window_-1%": "(B2) the binding side has no less running capacity",
    "consumables_drain_+20%": "(A) a flow part's drain is not the code's",  # D-RS-TF-04h (was B2)
    "pools_take_floored_count": "(A) a litho part's wear reads the floored count, not U_parts",
    "floor_on_all_groups": "(A) the floor moved a count other than litho's W",  # D-RS-TF-04g (was B2)
    "made_lost_outside_chain_0.3%": "(B1) made lost beyond the binding side's chips",
    "exposure_reads_floored_U": "(A) a litho part's exposure as used is not from the unfloored count",
    "made_entering_x0.997": "(C) what enters the stock is not the FU production and inflow",
    "made_entering_x0.95": "(C) what enters the stock is not the FU production and inflow",
    "inflow_entering_x0.9": "(C) what enters the stock is not the FU production and inflow",
    "inflow_entering_x0.5": "(C) what enters the stock is not the FU production and inflow",
    "nonfab_streams_x0.9": "(C) a non-fab stream differs with the floor, response off",
    "kappa_reads_a_hidden_down": "(B2) the binding side has no less running capacity",
}


@pytest.mark.parametrize("mutant", list(MODEL_MUTANTS))
def test_the_floor_bars_catch_model_mutants(mutant, monkeypatch):
    """D-RS-TF-03 item 6: each model mutant makes a bar fail on the committed draws, at the bar named in MODEL_MATCH."""
    cfg, _, _ = _setup()
    monkeypatch.setattr(china, "simulate", _patched_simulate(*MODEL_MUTANTS[mutant]))
    match = MODEL_MATCH[mutant]
    with pytest.raises(AssertionError, match=re.escape(match)):
        _floor_bars(cfg, _with(cfg, litho_uptime_floor="record"), _draws())


def test_the_floor_at_zero_or_for_no_quarters_is_the_model_without_it():
    cfg, table, grid = _setup()
    S = phase2.specs(cfg)[0]["M"]
    P = _hard(_P(table, cfg, 3, 812), 3)
    on = _with(cfg, litho_uptime_floor="record")
    for i in range(3):
        p = batch.draw(P, i)
        b0 = china.simulate(p, cfg, grid)
        z0 = china.simulate(p, cfg, grid, S, base=b0)
        for q in (dict(p, **{FLOOR: 0.0}), dict(p, **{FLOOR_Q: -float(grid.n)})):
            b1 = china.simulate(q, on, grid)
            z1 = china.simulate(q, on, grid, S, base=b1)
            for k in ("C", "N_Z", "made", "mem_fitted"):
                assert np.array_equal(z0[k], z1[k]) and np.array_equal(b0[k], b1[k]), k


def test_the_floor_shortens_the_delay():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 16, 813)
    pairs = [("M", "TC")]
    d0 = bseries.series(P, cfg, grid, pairs)[0]["M", "TC"]["delay_china_installed"][:, 16]
    d1 = bseries.series(P, _with(cfg, litho_uptime_floor="record"), grid, pairs)[0]["M", "TC"]["delay_china_installed"][:, 16]
    assert np.median(d1) <= np.median(d0) and np.mean(d1) < np.mean(d0)


# --- the capacity tier on the TSV chain ---------------------------------------------------------------------------------------------


def test_the_tier_shrinks_with_the_hbm_chain_and_the_baseline_is_unchanged():
    cfg, table, grid = _setup()
    S = phase2.specs(cfg)[0]["M-full"]
    P = _P(table, cfg, 6, 821)
    on = _with(cfg, alt_tier_tsv="on")
    cut = 0
    for i in range(6):
        p = batch.draw(P, i)
        b0, b1 = china.simulate(p, cfg, grid), china.simulate(p, on, grid)
        for k in ("C", "N_Z", "made", "mem_fitted", "chip_rate"):
            assert np.array_equal(b0[k], b1[k]), k  # the tier's baseline stays in mem.alt_share_max
        z0, z1 = china.simulate(p, cfg, grid, S, base=b0), china.simulate(p, on, grid, S, base=b1)
        assert np.all(z1["mem_fitted"] <= z0["mem_fitted"] * (1 + 1e-12) + 1e-15)  # a smaller tier
        assert np.all(z1["made"] <= z0["made"] * (1 + 1e-12))  # so no more chips
        cut += bool(np.any(z1["made"] < z0["made"] * (1 - 1e-9)))
    assert cut  # the tier binds somewhere under full priority


def test_the_tier_lengthens_the_delay():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 16, 823)
    pairs = [("M", "TC"), ("M-full", "TC")]
    r0 = bseries.series(P, cfg, grid, pairs)[0]
    r1 = bseries.series(P, _with(cfg, alt_tier_tsv="on"), grid, pairs)[0]
    for a, _ in pairs:
        d0, d1 = r0[a, "TC"]["delay_china_installed"][:, 16], r1[a, "TC"]["delay_china_installed"][:, 16]
        assert np.median(d1) >= np.median(d0) and np.mean(d1) >= np.mean(d0), a


# --- the three paths ----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("variant", ["litho_uptime_floor", "alt_tier_tsv"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant])
    P = _P(table, c, 4, 829)
    if variant == "litho_uptime_floor":  # the floor binds only on draws short of parts
        P = _hard(P, 4)
    pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
    bo, _ = bseries.series(P, c, grid, pairs)
    for i in range(4):
        o, _ = phase2.series(batch.draw(P, i), c, grid, pairs)
        for key, row in o.items():
            for k, x in row.items():
                assert np.allclose(bo[key][k][i], x, rtol=1e-9, atol=1e-12, equal_nan=True), (variant, key, k, i)
    S = phase2.specs(c)[0]["M-full"]
    b = bchina.simulate(P, c, grid, full=True)
    z = bchina.simulate(P, c, grid, S, base=b, full=True)
    for i in range(4):
        p = batch.draw(P, i)
        b1 = china.simulate(p, c, grid)
        z1 = china.simulate(p, c, grid, S, base=b1)
        for k in ("C", "N_Z", "made", "mem_fitted"):
            assert np.allclose(z[k][i], z1[k], rtol=1e-12, atol=0), (variant, k, i)
        assert np.allclose(z["U"]["litho"]["W"][i], z1["U"]["litho"]["W"], rtol=1e-12, atol=0)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("variant", ["litho_uptime_floor", "alt_tier_tsv"])
def test_kernel_equals_numpy_path(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant])
    P = _P(table, c, 16, 831)
    if variant == "litho_uptime_floor":
        P = _hard(P, 16)
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            res = []
            for a in ("M", "M-full"):
                S = phase2.specs(c)[0][a]
                b = bchina.simulate(P, c, grid, full=True)
                res.append((b, bchina.simulate(P, c, grid, S, base=b, full=True)))
            out[on] = res
    finally:
        bchina_jit.ON = True
    for r in range(2):
        for j in (0, 1):
            for k in ("C", "N_Z", "made", "mem_fitted", "chip_rate"):
                assert np.array_equal(out[True][r][j][k], out[False][r][j][k]), (variant, r, k, j)
            for g in out[True][r][j]["U"]:
                assert np.array_equal(out[True][r][j]["U"][g]["W"], out[False][r][j]["U"][g]["W"]), (variant, r, g, j)
