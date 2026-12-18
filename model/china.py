"""China block: tool fleets by vintage, part pools with age cohorts, chips, compute.

One call to `simulate` is one deterministic trajectory. Called without `base` it is the
baseline: imports of parts follow an order-up-to rule and the resulting paths m_p0(t)
and a_p0(t) are recorded, as is P_Z0(t). Called with `base` it replays those paths:
    m_p(t|S) = m_p0(t) * (1 - c_A[lever])
    a_p(t|S) = a_p0(t) + alpha_p * G_p(t - delta_p),   G_p = m_p0 - m_p
    A_g(t|S) = A_g0(t) + alpha_g * (M_g0 - M_g)(t - delta_g)

Toy simplifications (see docs/ASSUMPTIONS.md):
- Non-poolable failures: a share (1 - pi_p) of failures cannot be served from the shared
  pool. They are served from dedicated spares if any exist (stock.dedicated_months, 0 by
  default), otherwise the tool stays down until a spare of that part *arrives*
  (repair return, domestic supply or import). Arrivals serve those tools first.
- Cannibalization is free and complete: U = min over part slots of the tools that slot
  can keep up, so missing parts are concentrated in as few tools as possible.
- Wear tracks throughput: failures scale with n_p * u_g * U, where u_g is the group's
  utilization (1 at the binding group). For age-cohort parts u_g is last step's value.
  Idle parts age but do not fail.
- A part whose mean life is under `consumable_threshold_yr` years is a flow
  consumable: use = slots * u_g * dt / mean life, no age bins, fully poolable.
- Domestic-vintage tools carry no modelled parts unless the config lists some.
"""

import functools
import math
import re

import numpy as np

from . import cert
from . import us_migration
from . import reach as svc_reach
from .core import EPS, cover_months, cut_window, derived, drift_copula, floor_tools, hbm_cap_on, headroom_scale, initial_ages, lagged, ramp, used, weibull_bins

ETA_BINS = 9  # efficiency classes of the chip stock under eta_mode: vintage
NONFAB = ("licensed", "smuggled", "stockpile", "rented")  # the streams of non-fab compute under nonfab: components
COMPLIANT = "compliant"  # model.compliant stream (block CC): licence-free export-compliant cards, the fifth stream (last, so sums keep their order)


def nonfab_keys(model: dict) -> tuple:
    """The non-fab streams a run carries: NONFAB, and the licence-free compliant cards last under model.compliant stream (block CC)."""
    return NONFAB + (COMPLIANT,) if model.get("compliant", "none") == "stream" else NONFAB


def stock_pen(model: dict, p: dict):
    """D-PILZ-ALLCOMPUTE-02 (PILZ-1234 lane 3): stock_def fu_pen, the penalised all-compute stock. The frontier-usable stock at
    model.fu_threshold plus the chips it leaves out (the scattered pool: of the starting stock and of every stream's addition) at the
    per-draw discount d = conv.small_cluster_value: every FU weight w becomes w + d x (1 - w) and the FU starting stock n0 becomes
    n0 + d x (n_all - n0); the rest (1 - d) stays the scattered pool. d = 0 is fu bit for bit, d = 1 is the all-chips count (with the
    FU fleet's use rows). d is conv.small_cluster_value under model.small_cluster_d row (the key's default; the lane's retired
    judgement), or the conditional scenario's per-draw value under s1 | s2 | s3 (D-PILZ-MERGE-ALLCOMPUTE-01; small_cluster_d below).
    Returns d, or None when the stock is not fu_pen."""
    if model.get("stock_def", "all") != "fu_pen":
        return None
    sc = model.get("small_cluster_d", "row")
    if sc == "row":
        return p["conv.small_cluster_value"]
    return small_cluster_d(p, sc, small_cluster_R(model, p))


# D-PILZ-MERGE-ALLCOMPUTE-01 (the merge debate's ruling, debates/merge_allcompute_ruling.csv): the small-cluster value cannot be
# derived from evidence, so the headline counts every chip (stock_def all). The penalised stock stays as three NAMED CONDITIONAL
# scenarios (model.small_cluster_d s1 | s2 | s3, variants stock_pen_s1..s3), each labelled with its unevidenced assumption, none
# central: d = A x e + (1 - A) x v_rem per draw, A = min(1, s / (1 - s) x R) the share of the scattered pool frontier work absorbs,
# s = i + (1 - i)(1 - f_t) q the share of a lab's compute that runs on clusters under the threshold (i inference, PZAC-017; f_t final
# runs' share of R&D, Q4-2-045 / B8-016; q the small-cluster share of the other R&D: 0 in s1 / s2, conv.scv.q_other in s3, no
# evidence), R = FU / (all - FU) of the draw's starting stock, e = conv.scv.util (PZAC-011), v_rem = M^(-ln 1.5 / ln 8) x e the value
# of a chip in island pretraining over M = n_run / n_island islands (PZAC-002 / PZAC-008; Q4-2-050 ladder), 0 in s1. The rollout term
# f_t x r x rho of the debate's s (mean about 0.006 of s, at most about 0.023) is left out. R is the starting stock's ratio, held
# over the horizon. "row" reads conv.small_cluster_value (the lane's retired
# judgement 0.02|0.5|1.0, D-PILZ-ALLCOMPUTE-02/-03; not reported).
SCV_ROWS = {
    "row": ("conv.small_cluster_value",),
    "s1": ("conv.scv.infer_share", "conv.scv.util"),
    "s2": ("conv.scv.infer_share", "conv.scv.util", "conv.scv.n_run", "conv.scv.n_island"),
    "s3": ("conv.scv.infer_share", "conv.scv.final_run_share", "conv.scv.q_other", "conv.scv.util", "conv.scv.n_run", "conv.scv.n_island"),
}
DILOCO_EXP = math.log(1.5) / math.log(8)  # PZAC-002: 1 to 8 islands costs 1.5x training compute; M^-0.195 (6x at 10,000, PZAC-002)


def small_cluster_R(model: dict, p: dict):
    """R = FU / (all - FU) of the draw's starting stock (stock_scope in_china: the in-China rows), the scattered pool's size against
    the FU stock; inf where the FU stock is every chip."""
    if model.get("stock_scope", "with_offshore") == "in_china":
        fu0, all0 = p["conv.fu.N_Z0_quarters.T2k.in_china"], p["conv.N_Z0_quarters.in_china"]
    else:
        fu0, all0 = p[f"conv.fu.N_Z0_quarters.{model.get('fu_threshold', 'T2k')}"], p["conv.N_Z0_quarters"]
    fu0, all0 = np.asarray(fu0, float), np.asarray(all0, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(all0 > fu0, fu0 / np.where(all0 > fu0, all0 - fu0, 1.0), np.inf)


def small_cluster_d(p: dict, scenario: str, R):
    """The per-draw small-cluster value d of a conditional scenario s1 | s2 | s3 (see SCV_ROWS above)."""
    i, e = np.asarray(p["conv.scv.infer_share"], float), np.asarray(p["conv.scv.util"], float)
    q = (1 - np.asarray(p["conv.scv.final_run_share"], float)) * np.asarray(p["conv.scv.q_other"], float) if scenario == "s3" else 0.0
    s = i + (1 - i) * q
    A = np.minimum(1.0, np.where(np.isfinite(R), s / (1 - s) * np.where(np.isfinite(R), R, 0.0), 1.0))
    if scenario == "s1":
        v = 0.0
    elif scenario in ("s2", "s3"):
        M = np.maximum(np.asarray(p["conv.scv.n_run"], float) / np.asarray(p["conv.scv.n_island"], float), 1.0)
        v = M ** (-DILOCO_EXP) * e
    else:
        raise ValueError(f"model.small_cluster_d: {scenario!r} is not row, s1, s2 or s3")
    d = A * e + (1 - A) * v
    return float(d) if np.ndim(d) == 0 else d


def pen_w(w, d):
    """A weight (an FU share) under stock_def fu_pen: w + d x (1 - w); w itself when d is None (stock_pen)."""
    return w if d is None else w + d * (1 - w)


KR_SG = ("KR", "SG")  # hbm_kr_sg (flag, phase 7, Q7): the Korean and Singaporean levers on the HBM bonders


def licensed_cap_mode(cfg) -> str | None:
    """licensed_cap (flag, phase 7; FX11, AR11 #3): which drawn state's licensed stream the cap nonfab.licensed.cap binds. all
    (default from FX11): both, since the cap is the US's, on every licensed export (the ration stream stops where its cumulative reaches
    the cap, and a demand response's switched flow and the ration flow share one cumulative). true (variant licensed_cap_fill; the rule
    before FX11, and an old run's config): the fill state's only. false (variant licensed_cap_off; also a config without the key): no
    cap (phase 4). Returns "all", "fill" or None."""
    v = cfg["model"].get("licensed_cap", False)
    return "all" if v == "all" else "fill" if v is True else None


NONFAB_UNITS = ("output", "cap", "x_unit")


def nonfab_unit(p, cfg):
    """nonfab_unit (flag; D-RS-F1R-01): the unit of the non-fab block. Returns (scale, cap_unit): every non-fab stream
    (and the demand response's fill flow) is its share row x scale, and the licensed cap nonfab.licensed.cap (M H100e) is
    cap / cap_unit, both in quarters of t=0 output. The share rows are written in nonfab.x_unit_mh100e (0.30M H100e a quarter, B9b's
    2027Q1 domestic AI-chip output, their evidence divided by it); the model's quarter of t=0 output is conv.output_mh100e_q M H100e
    (the same quantity, drawn; the unit of the starting-stock additions and of pipeline.levels).
    output (default from D-RS-F1R-01): scale = nonfab.x_unit_mh100e / conv.output_mh100e_q, cap_unit = conv.output_mh100e_q, the draw's
    own: the whole block in the model's unit. cap (variant nonfab_unit_cap; for comparison only): scale 1,
    cap_unit conv.output_mh100e_q. x_unit (variant nonfab_unit_x; the rule before, and a config without the key): scale 1, cap_unit
    nonfab.x_unit_mh100e. Works on a draw's scalars or a batch's arrays alike."""
    mode = cfg["model"].get("nonfab_unit", "x_unit")
    assert mode in NONFAB_UNITS, f"model.nonfab_unit: {mode!r} is not one of {NONFAB_UNITS}"
    if mode == "x_unit":  # the rule before reads the row only where the cap is read (a phase-6 table has none)
        return 1.0, (p["nonfab.x_unit_mh100e"] if "nonfab.x_unit_mh100e" in p else None)
    out = p["conv.output_mh100e_q"]
    return (p["nonfab.x_unit_mh100e"] / out if mode == "output" else 1.0), out


SMUGGLED_ANCHORS = ("fab", "world")
SMUGGLED_ANCHOR_OFFSET_Q = 2.5  # quarters from mid-2026 (the anchor year's middle) to the middle of 2027Q1 (the first step's flow)


def smuggled_anchor(cfg) -> str:
    """model.smuggled_anchor (flag; D-PILZ-SMUGGLING-01): fab (the rule before, and a config without the key) or world."""
    mode = (cfg.get("model") or {}).get("smuggled_anchor", "fab")
    assert mode in SMUGGLED_ANCHORS, f"model.smuggled_anchor: {mode!r} is not one of {SMUGGLED_ANCHORS}"
    return mode


SMUGGLED_RESPONSES = ("share", "replace")


def smuggled_response(cfg) -> str:
    """model.smuggled_response (flag; D-PILZ-MERGE-SMUGGLING-03): how far the demand response's smuggled channel can go.
    share (the rule before, and a config without the key): smuggled additions rise by nonfab.smuggled.e_short x the lagged shortfall
    s x the stream, within the stock's gap to the baseline (FX11). replace: the same, and the chips that rise adds at step t are also
    at most the domestic output the cut took at t - L (w_made x (made_baseline - made) x dt at the step s is read on) less what the
    licensed response added this step: at most one smuggled chip per domestic chip lost, so a deeper cut cannot be answered by more
    chips than it took, whatever the stream's anchor."""
    mode = (cfg.get("model") or {}).get("smuggled_response", "share")
    assert mode in SMUGGLED_RESPONSES, f"model.smuggled_response: {mode!r} is not one of {SMUGGLED_RESPONSES}"
    return mode


LICENSED_HK_STOCKS = ("off", "land")
HK_STOCK_LAND_Q = 4.0  # quarters: the HK stock's admitted part lands over calendar 2027 (2027Q1-Q4), the row's own year


def licensed_hk_stock(cfg) -> str:
    """model.licensed_hk_stock (flag; D-PILZ-MERGE-H200-02): off (the rule before, and a config without the key) or land."""
    mode = (cfg.get("model") or {}).get("licensed_hk_stock", "off")
    assert mode in LICENSED_HK_STOCKS, f"model.licensed_hk_stock: {mode!r} is not one of {LICENSED_HK_STOCKS}"
    return mode


def hk_stock_q(p, cap_unit):
    """model.licensed_hk_stock land (D-PILZ-MERGE-H200-02): the part of the US-licensed H200 stock held in Hong Kong that Beijing's
    gates let into use in China (Hong Kong data centres included) during 2027, in the licensed stream's unit (quarters of t=0 output):
    h200.hk_stock_m (M H200) x h200.hk_admit_2027 (share) x conv.h100e_per_h200 / cap_unit. A draw's scalar or a batch's (N,)."""
    assert cap_unit is not None, "model.licensed_hk_stock land needs the cap's unit (nonfab_unit)"
    for k in ("h200.hk_stock_m", "h200.hk_admit_2027", "conv.h100e_per_h200"):
        assert k in p, f"model.licensed_hk_stock land reads {k} (params/fill237.csv, params/pilz_h200.csv since D-PILZ-MERGE-H200-05)"
    return p["h200.hk_stock_m"] * p["h200.hk_admit_2027"] * p["conv.h100e_per_h200"] / cap_unit


def world_ai_volume(p, cfg, grid):
    """Global AI-chip volume by step, M H100e a quarter, (N, T) (a batch) or (T,) (one draw's scalars): the West core's world shipments
    of US-designed AI accelerators plus Chinese designers' sales (west_core.shipments: CTS Table A38's TrendForce series
    west_core.sales.<y> / west_core.cn_sales.<y> to 2027, x west_core.sales_scale, then west_core.ship_growth_yr a year; never cut: the
    baseline series, as drawn; Chinese designers' sales scaled as model.west_core_cn_scale says), x west_core.h100e_per_b300e (one B300e = 5,000 dense FP8 TFLOP/s = 2.52653 H100e: MATCH's 8-bit dense
    basis, 1,979 TFLOP/s an H100e). The same draws' rows the West core reads, so the share multiplies a series drawn consistently with it."""
    from . import west_core

    if grid.spq != 1:
        raise NotImplementedError("model.smuggled_anchor world: quarterly grid only (steps_per_quarter 1), as west_core.shipments")
    keys = [k for k in p if k.startswith("west_core.")]
    P1 = {k: np.ravel(np.asarray(p[k], dtype=float)) for k in keys}
    N = max(len(v) for v in P1.values())
    S0, _, CN, _, c0 = west_core.shipments(P1, cfg, grid, {}, N)
    k = np.ravel(np.asarray(p["west_core.h100e_per_b300e"], dtype=float))
    W = (S0 + CN)[:, c0 : c0 + grid.n] * k[:, None] / 1e6
    return W if any(np.ndim(p[k_]) for k_ in keys) else W[0]


def smuggled_world_stream(p, cfg, grid):
    """model.smuggled_anchor world (D-PILZ-SMUGGLING-01): the smuggled stream as a share of global AI-chip volume, in the share rows'
    unit (nonfab.x_unit_mh100e M H100e a quarter; nonfab_unit converts it as every stream). Share during the quarter = the 2026 share
    nonfab.smuggled.world_share x (1 + nonfab.smuggled.world_drift_near) ** (2.5 + min(q, 4)) x (1 + nonfab.smuggled.world_drift_late)
    ** max(q - 4, 0), q the quarters since 2027Q1 (2.5: mid-2026 to the middle of 2027Q1; near: to end-2027, late: 2028 on), times
    world_ai_volume. Works on a draw's scalars (T,) or a batch's (N, 1) columns (N, T)."""
    q = np.arange(grid.n) * grid.dt_q
    share = (
        p["nonfab.smuggled.world_share"]
        * (1 + p["nonfab.smuggled.world_drift_near"]) ** (SMUGGLED_ANCHOR_OFFSET_Q + np.minimum(q, 4.0))
        * (1 + p["nonfab.smuggled.world_drift_late"]) ** np.maximum(q - 4.0, 0.0)
    )
    return share * world_ai_volume(p, cfg, grid) / p["nonfab.x_unit_mh100e"]


def licensed_stock_flow(eased, stock_q, n_steps, dt):
    """licensed_stock (D-RS-FILL237-01): a one-off licensed chip stock released with a concession (the H200 release state). eased:
    (T,) or (N, T), the scenario's eased steps (the concession drawn and in force); stock_q: the stock in the licensed stream's unit
    (quarters of t=0 output: chips x H100e per chip / the cap's unit), a scalar or (N,); n_steps: the landing window in steps. Returns
    the flow per quarter that lands it evenly over n_steps steps from each run's first eased step (zero where nothing is eased). The
    stock is the inventory the licensed stream draws on (D-RS-FILL237-01d): the caller lands it IN PLACE of the scheduled flow
    (max(scheduled, this flow)), not on top, and BEFORE the cap nonfab.licensed.cap, which clips it with the rest of the licensed flow."""
    eased = np.asarray(eased, bool)
    T = eased.shape[-1]
    first = np.where(eased.any(axis=-1), eased.argmax(axis=-1), T)
    steps = np.arange(T)
    on = (steps >= np.asarray(first)[..., None]) & (steps < np.asarray(first)[..., None] + int(n_steps))
    return on * (np.asarray(stock_q, dtype=float)[..., None] / (int(n_steps) * dt))


def demand_setup(p, cfg, grid, policy, state, capped, c_A, risen, T):
    """demand_response (flag, block DR): China answers the cut's shortfall in its own chip output. on: in a scenario
    (never the baseline, which has no shortfall), from step t on the streams read s = max(0, 1 - made / made(baseline)) at step
    t - L, L = nonfab.response.lag_q quarters (at least one step): Beijing lifts its rationing of licensed purchases where the drawn
    state is ration (licensed_state mixed) and nonfab.licensed.u < nonfab.licensed.fill_prob + nonfab.licensed.kappa x s; the stream is
    then the fill state's flow (nonfab.licensed.share_fill, its concession too), never above what the US cap (nonfab.licensed.cap,
    raised by a concession under licensed_cap_rise) leaves after every licensed chip so far, and never below the ration flow (itself
    never above what the cap leaves under licensed_cap all, FX11: rcap); and smuggled additions rise by nonfab.smuggled.e_short x s.
    Capped (FX11, AR11 #2) so the response restores and never over-restores: the chips its extra flows add to
    the stock at step t (each w x start x (1 - reach) x dt x the extra flow: the switched licensed flow less the ration flow it
    replaces, and the smuggled flow's rise) are together at most max(0, N_Z(baseline, t) - N_Z(t)), the scenario's stock shortfall at
    t before this step's additions; licensed first, smuggled from what is left. N_Z counts the response's earlier additions, so the
    cap is on its running total too. Both act before the lever's and the measures' reach, so a channel a measure closes carries no
    response. Rented compute has no response: a scenario reads its leased pool from the baseline. off (default;
    variant demand_response_off): the rule before, no response. Returns None (off) or the response's
    state.

    licensed_lift (flag, FX13): latch (default): once Beijing lifts its rationing (the test above passes at a step), it
    stays lifted for the rest of the run, a state decision taken once (no single-quarter lifts, no second switch); the stream is then the
    fill state's flow until the US cap binds. The cap is cumulative over the run (nonfab.licensed.cap M H100e over 2027Q1-2035Q4 in
    all, every licensed chip of the draw counted against it), not a rate a year. quarterly (variant licensed_lift_quarterly, the rule
    before): the test is re-decided every quarter, so the lift switches off where the shortfall falls back below the threshold.

    response_cap (flag, FX16 on FX15's finding): held (default): the response never takes the stock above the
    baseline's at any step. The cap above binds the response's additions at the step they enter; but a stock short of the baseline's
    loses fewer chips to retirement than the baseline's (under lifetime and split the chips it went short of earlier are the ones that
    would have retired, before the response's younger chips; FX15: +0.042% at step 35, seed 11 draw 0 under A1; under constant, a
    smaller stock retires less at the same rate), so the stock can pass the baseline's later. So at each step, after retirement (the stock as N_Z reads it, leased
    compute in), the excess of the stock over the baseline's is removed from the response's surviving chips, at most all of them,
    youngest cohort first: they are the marginal chips, the last bought to answer a shortfall that has since closed, and the age
    profile of the rest (domestic output, the streams as they would be with no response) is left as it was. The response's chips
    are tracked by cohort beside the stock (the extra licensed and smuggled chips that entered at each step, aged and retired as the
    stock is), so a cohort never loses more than the response put in it. The flows booked as bought (out["nonfab"], the licensed
    cumulative under the US cap) are left as they were. step (variant response_cap_step, the rule before; also a config without the
    key): only the cap at the step the chips enter."""
    if policy or cfg["model"].get("demand_response", "off") not in ("on", True):
        return None
    dr = dict(
        lag=max(1, grid.steps(p["nonfab.response.lag_q"])),
        kappa=p["nonfab.licensed.kappa"],
        e_s=p["nonfab.smuggled.e_short"],
        switch=cfg["model"].get("licensed_state", "uniform") == "mixed" and state == "ration",
        cum=0.0,
        rcap=capped and licensed_cap_mode(cfg) == "all",
        latch=cfg["model"].get("licensed_lift", "quarterly") == "latch",
        lifted=False,
        held=cfg["model"].get("response_cap", "step") == "held",
        repl=smuggled_response(cfg) == "replace",
    )
    if dr["switch"]:
        q = np.arange(T) * grid.dt_q
        sf = p["nonfab.licensed.share_fill"]
        alt = sf * (np.ones(T) if capped else (1 + p.get("nonfab.licensed.growth_q", 0.0)) ** q)
        if "licensed_add" in c_A:  # a concession within the fill state (china.simulate's add() in that state)
            add = p[f"{c_A['licensed_add']}_fill"] if isinstance(c_A["licensed_add"], str) else c_A["licensed_add"]
            alt = alt * (1 + add * risen / sf)
        scale, cap_unit = nonfab_unit(p, cfg)  # D-RS-F1R-01: the fill flow and the cap in the model's unit
        alt = alt * scale
        cap = np.full(T, np.inf)
        if capped:
            cap = np.full(T, p["nonfab.licensed.cap"] / cap_unit)
            if cfg["model"].get("licensed_cap_rise", "none") == "concession" and risen.any():
                cap = cap * (1 + p["concession.cap_rise"] * risen)
        dr.update(alt=alt, cap=cap)
    return dr


# rented_runoff (flag; v3 model change 1, D-HC-61): how a remote-access rule (the drawn rule in both
# arms, and RASA as a measure in the bill's arm) removes the covered share of the leased pool that existed before it took effect. New
# leases are barred at once, as before (the stream is cut by the reach from the rule's step); only the existing covered pool runs off:
# - the on-demand and short-reservation share nonfab.rented.runoff_now of it leaves at the rule's step (nothing to grandfather);
# - wound down (branch W): the rest leaves over nonfab.rented.wind_q quarters from the rule's step, on model.rented_wind_shape: linear
#   (default), cliff (all of it at wind_q) or late_ramp (linear over the window's second half). A modelling choice: BIS's precedents
#   give compliance dates, not paths;
# - grandfathered (branch G): each covered cohort stays until its age in the leased pool reaches nonfab.rented.contract_term_q (its
#   remaining term is the term less its age: the model's own pool ages give the run-off); cohorts already older leave at the rule's
#   step. Under retire_mode constant (no ages) a geometric run-off with mean remaining term 0.55 x contract_term_q.
# mixed (default): the branch is drawn, G where nonfab.rented.runoff_gf_u < nonfab.rented.runoff_gf_prob; grandfather and wind force it
# (named conditions). none (variant rented_runoff_none, the rule before, and the fallback where a config has no key): the covered pool
# leaves at once at the rule's step. The run-off is applied as a weight on each cohort of the leased pool when it is read (the pool
# itself, its retirement and the operators' drain, rented_termination, are unchanged), so nothing is counted twice; a scenario reads its
# own weights against its baseline's on the same pool, each rule on its own clock.
RUNOFF_MODES = ("none", "mixed", "grandfather", "wind")
WIND_SHAPES = ("linear", "cliff", "late_ramp")


def runoff_mode(cfg_model) -> str:
    """model.rented_runoff, checked against RUNOFF_MODES (none when the key is missing)."""
    mode = cfg_model.get("rented_runoff", "none")
    assert mode in RUNOFF_MODES, f"model.rented_runoff: {mode!r} is not one of {RUNOFF_MODES}"
    return mode


def runoff_table(p, cfg_model, dt, T, aged):
    """The run-off's per-draw terms (scalar rows, or arrays of draws): (gf, age_on, n, K, A). gf: branch G drawn (or forced); age_on:
    G read on the pool's ages (aged: the leased pool has age columns, retire_mode lifetime or split); n: runoff_now; K: the term in steps
    (at least 1); A[..., tau]: the share of a covered cohort that existed before the rule still accessible tau steps after the rule's
    step, where it does not read ages (branch W: its shape's mean over the step; branch G under retire_mode constant, geometric).
    Computed by elementwise operations and repeated multiplication only (no pow, no exp), so the scalar, numpy and kernel paths read
    the same numbers."""
    mode = runoff_mode(cfg_model)
    shape = cfg_model.get("rented_wind_shape", "linear")
    assert shape in WIND_SHAPES, f"model.rented_wind_shape: {shape!r} is not one of {WIND_SHAPES}"
    # each setting reads only the rows it uses (unread_rows in model/core.py): mixed all five; grandfather no wind-down; wind no contract term
    if mode == "mixed":
        gf = np.asarray(p["nonfab.rented.runoff_gf_u"], float) < np.asarray(p["nonfab.rented.runoff_gf_prob"], float)
    else:
        gf = np.asarray(mode == "grandfather")
    n = np.asarray(p["nonfab.rented.runoff_now"], float)
    term = np.asarray(p["nonfab.rented.contract_term_q"] if mode != "wind" else 1.0, float)
    w = np.asarray(p["nonfab.rented.wind_q"] if mode != "grandfather" else 0.0, float)
    K = np.maximum(1, np.rint(term / dt)).astype(np.int64)
    sh = np.broadcast(gf, n, term, w).shape
    S_w, S_g = np.empty(sh + (T + 1,)), np.empty(sh + (T + 1,))
    q = 1.0 - dt / (0.55 * term)
    S_g[..., 0] = 1.0
    # branch W: the shape's mean over the step [tau dt, (tau + 1) dt), not its value at the step's start, so a window shorter than a
    # step reads as part of a step (continuous with the step at wind_q -> 0) rather than a whole step.
    # F(y) is the shape's integral from 0 to y: linear z - z^2 / 2w (z = min(y, w)); cliff min(y, w); late_ramp min(y, h) + the
    # linear form on the second half (h = w / 2).
    wp = np.where(w > 0, w, 1.0)
    hp = wp / 2

    def F(y):
        if shape == "linear":
            z = np.minimum(y, w)
            return np.where(w > 0, z - z * z / (2 * wp), 0.0)
        if shape == "cliff":
            return np.minimum(y, np.maximum(w, 0.0))
        z = np.clip(y - w / 2, 0.0, w / 2)
        return np.where(w > 0, np.minimum(y, w / 2) + z - z * z / (2 * hp), 0.0)

    F0 = F(0.0)
    for tau in range(T + 1):
        if tau:
            S_g[..., tau] = S_g[..., tau - 1] * q
        F1 = F((tau + 1) * dt)
        S_w[..., tau] = np.clip((F1 - F0) / dt, 0.0, 1.0)
        F0 = F1
    S_g = np.maximum(S_g, 0.0)
    A = (1.0 - n)[..., None] * np.where(np.asarray(gf)[..., None], S_g, S_w)
    return dict(gf=gf, age_on=gf & bool(aged), n=n, K=K, A=A)


def runoff_access(t, s, en, e, age, ro):
    """The share of a covered cohort accessible at step t under a rule in force over [s, en) (en = T: no end), the cohort having entered
    the pool at step e with age `age` (steps) at t: 1 outside the window; 0 for a cohort that entered after the rule's step (a new lease,
    barred); otherwise the run-off. Elementwise over arrays: s, en and ro's terms per draw (N, 1), e and age per column; or scalars."""
    s, en = np.asarray(s), np.asarray(en)
    A = ro["A"]
    idx = np.clip(t - s, 0, A.shape[-1] - 1)
    a_t = np.take_along_axis(A, idx.reshape(A.shape[:-1] + (1,)), -1)[..., 0] if A.ndim > 1 else A[idx]
    n, K, age_on = ro["n"], ro["K"], ro["age_on"]
    if A.ndim > 1:
        a_t, n, K, age_on = a_t[:, None], n.reshape(-1, 1), K.reshape(-1, 1), age_on.reshape(-1, 1)
    sched = np.where(age_on, np.where(age < K, 1.0 - n, 0.0), a_t)
    return np.where((t < s) | (t >= en), 1.0, np.where(e >= s, 0.0, sched))


def runoff_weights(t, e, age, ro, rs, rb, ms=None):
    """(Hb, Hs): the weight of each cohort of the leased pool (as the pool holds it: a cohort that entered after the drawn rule's step
    is already cut by its reach in the stream) at step t, in the baseline (the drawn rule: step rs, reach rb, 0 where it is not drawn)
    and, with ms = (start, end, reach, nested) for the scenario's own lever on rented compute, in the scenario (Hs is None without it).
    nested (a measure beside the bill, CHIPS_rented): the measure and the rule reach the same leased compute (the smaller reach inside
    the larger), each share leaving on the clock of the first rule that removes it; otherwise (the bill's CHIPS lever) the lever's reach
    multiplies what the rule leaves. At no run-off and both rules in force this is 1 - max(a, b) of the raw cohort, the rule before."""
    Ab = runoff_access(t, rs, np.iinfo(np.int64).max, e, age, ro)
    Hb = np.where(e >= rs, 1.0, 1.0 - rb * (1.0 - Ab))
    if ms is None:
        return Hb, None
    s, en, ra, nested = ms
    Aa = runoff_access(t, s, en, e, age, ro)
    if nested:
        x = np.minimum(ra, rb)
        G = 1.0 - x * (1.0 - np.minimum(Aa, Ab)) - (ra - x) * (1.0 - Aa) - (rb - x) * (1.0 - Ab)
        sb = 1.0 - rb
        Hs = np.where(e >= rs, np.where(sb > 0, G / np.where(sb > 0, sb, 1.0), 0.0), G)
    else:
        Hs = Hb * (1.0 - ra * (1.0 - Aa))
    return Hb, Hs


def runoff_classes(t, rent, pre_b, pre_a, ro, rs, rb, ms):
    """retire_mode constant (no age columns): the leased pool in three classes by when its compute entered (before both rules' steps,
    between them, after both: pre_b and pre_a are the parts that entered before the drawn rule's and the lever's step), each with its
    weights. Returns (num, den): the pool weighted as the scenario and as the baseline read it. Elementwise (scalars or arrays)."""
    s_a = ms[0] if ms is not None else np.iinfo(np.int64).max
    lo_b = np.asarray(rs) <= np.asarray(s_a)
    p_lo, p_hi = np.where(lo_b, pre_b, pre_a), np.where(lo_b, pre_a, pre_b)
    e_lo, e_hi = np.minimum(rs, s_a), np.maximum(rs, s_a)
    num = den = 0.0
    for amt, e in ((p_lo, -1), (p_hi - p_lo, e_lo), (rent - p_hi, e_hi)):
        Hb, Hs = runoff_weights(t, e, 0, ro, rs, rb, ms)
        num = num + amt * (Hs if Hs is not None else Hb)
        den = den + amt * Hb
    return num, den


def _runoff_read(t, rent, pre_b, pre_a, ro, rs, rb, ms, policy, b_rented, rent_cut):
    """china.simulate's leased compute in reach at step t under rented_runoff: the baseline reads its pool weighted by the drawn rule's
    run-off; a scenario reads its baseline's leased compute x (its pool weighted as the scenario reads it / weighted as the baseline
    does), so with no lever of its own (or one that reaches nothing) it reads the baseline's, bit for bit (bchina._runoff_read_b)."""
    if np.ndim(rent):  # retire_mode lifetime or split: index j holds the cohort that entered at step t - 1 - j, of age j + 1
        age = np.arange(1, rent.size + 1)
        Hb, Hs = runoff_weights(t, t - age, age, ro, rs, rb, ms)
        if policy:
            return float(np.sum(rent * Hb))
        num, den = np.sum(rent * Hs), np.sum(rent * Hb)
    else:
        if policy:
            if t < rs:
                return rent
            Hb, _ = runoff_weights(t, -1, 0, ro, rs, rb)
            return float((rent - pre_b) + pre_b * Hb)
        num, den = runoff_classes(t, rent, pre_b, pre_a, ro, rs, rb, ms)
    return float(b_rented * (num / den)) if den > 0 else b_rented * (1 - rent_cut)


def _us_migrate(out, p, cfg, grid, T, rented_nr, rent_init, w_rented, retire, drain, surv0, rule_step):
    """rented_us_migration share (D-RS-USS-01) in the baseline: the leased pool with no rule (the same starting pool, the stream
    before the rule's cut, the same termination and retirement as the loop's `rent`), what the rule removed at each step against the
    leased compute the baseline reads, and the share that has migrated to US-located sites, added to rented and N_Z. In the baseline
    nothing in the loop reads N_Z or rented back (no stretch, response or kept chips), so adding it after the loop is the same stock."""
    dt = grid.dt_q
    m, lag, ramp_q = us_migration.rows(p, cfg["model"])
    start = out["chip_rate"][0]
    adds = w_rented * (rented_nr * start) * dt
    keep = (1 - p["conv.rho"]) ** dt
    if retire == "split":
        step = lambda P, a: np.concatenate(([a], (P * surv0)[:-1]))
    elif retire == "lifetime":
        step = lambda P, a: np.concatenate(([a], P[:-1]))
    else:
        step = lambda P, a: keep * P + a
    R_nr = us_migration.counterfactual(rent_init, adds, T, drain, step, np.sum)
    mig = us_migration.migrated(
        out["rented"], R_nr, T, rule_step, lag, ramp_q, dt, m, us_migration.clock(cfg["model"])
    )  # D-RS-USS-02: rented_us_migr_clock step | increment
    out["rented"] = out["rented"] + mig
    out["N_Z"] = out["N_Z"] + mig
    out["rented_us"] = mig


def runoff_lever(reach_raw, T):
    """(start, end, reach) of a scenario's lever on rented compute from its reach by step (one draw: a (T,) series): the first step it
    is above 0, the first step after that it is 0 again (T: never), its value there (the window is one interval: china.win)."""
    on = np.asarray(reach_raw) > 0
    if not on.any():
        return T, T, 0.0
    s = int(np.argmax(on))
    off = np.flatnonzero(~on[s:])
    return s, (s + int(off[0]) if off.size else T), float(np.asarray(reach_raw)[s])


def _get(p, prefix, key, kind):
    """<prefix>.<key>, falling back to default.<kind>.<key>."""
    name = f"{prefix}.{key}"
    return p[name] if name in p else p[f"default.{kind}.{key}"]


def countrywide(gc: dict, cfg: dict) -> bool:
    """A group whose servicing every covered-SME control reaches countrywide (read under service_scope facility_named): `countrywide:
    true`, or the list of bill texts that name its tools (block NDA: SA 6691 names the TSV tools)."""
    v = gc.get("countrywide")
    return v is True or (isinstance(v, list) and cfg["model"].get("bill_text", "S4281") in v)


def covered_share(p, cfg: dict, g: str):
    """The share of group g's Western fleet at covered facilities under the bill text (block NDA, D258): <g>.covered_share.<text>, then
    <g>.covered_share, then default.group.covered_share.<text>, then default.group.covered_share."""
    t = cfg["model"].get("bill_text", "S4281")
    for k in (f"{g}.covered_share.{t}", f"{g}.covered_share", f"default.group.covered_share.{t}"):
        if k in p:
            return p[k]
    return p["default.group.covered_share"]


@functools.cache
def row_terms(x: str):
    """A row expression's terms, [(plus, row)]: "a+b-c" -> [(True, a), (True, b), (False, c)] (no row name holds '+' or '-'). A sum
    without '-' is read exactly as before (each row's value, unnegated, in order)."""
    return tuple((sg != "-", k) for sg, k in re.findall(r"([+-]?)([^+-]+)", x))


def row_value(p, k: str):
    """One term of a row expression: the row's value; round(<row>) is the row rounded half to even (np.rint, as grid.cut_step and
    bchina._isteps round the cut; D-RS-RCREG-02). Works on one draw or a batch."""
    if k.startswith("round(") and k.endswith(")"):
        return np.rint(p[k[6:-1]])
    return p[k]


def covered_rows_guard(cfg: dict, c_A: dict) -> None:
    """covered_rows fleet_only (D-RS-FIX237-04): a scenario whose covered-facility rows are not derived for its text (the FY27 NDAA
    Sec. 10323 family: covered_share.SA6691 encodes July's named firms, not (k)(8)) runs only under the fleet scope; service_scope
    facility / facility_named and resist_reach facility, which read those rows, are refused."""
    if c_A.get("covered_rows") == "fleet_only" and (
        cfg["model"].get("service_scope", "fleet") != "fleet" or cfg["model"].get("resist_reach", "fleet") == "facility"
    ):
        raise ValueError(
            "covered_rows fleet_only: this scenario's covered-facility rows (covered_share.<bill_text>) are not derived for "
            "its text (FY27 NDAA Sec. 10323(k)(8)); run it under service_scope fleet and resist_reach fleet (D-RS-FIX237-04)"
        )


def covered_tier_share(p, cfg: dict, item: str, lever: str, part_info: dict, pre_kinds=()):
    """covered_tier prohibit (D-RS-K8A237-03): the share c of a goods cut (tool:<g>[:<lever>], part:<name>) at Sec. 10323(k)(8) covered
    facilities: tool items their group's covered_share; part:<name> its part's group's (part_specs' vendor copies <name>_<lever> by
    their base part); part:dom_<g>:<lever> (subsystems sold to the PRC toolmakers, every one a (k)(8)(C) covered facility through
    EAR 744.23(a)(4), D-RS-ADD237-15/-16) 1. A part on a covered-facility reach under resist_reach facility: 0 (that variant already
    scales its cut by the covered share). Where the kind is in china_pre_cut's kinds, the share already denied under the rules in
    force (<chain>.pre_cut.<lever>, at covered fabs) is taken out first: c' = max(0, c - pre) / (1 - pre), since the cut is applied
    to the 1 - pre not yet cut."""
    kind, name = item.split(":")[:2]
    groups = cfg["china"]["groups"]
    if kind == "part" and name.startswith("dom_"):
        g, c = name[4:], 1.0
    else:
        if kind == "tool":
            g = name
        else:
            pc = part_info.get(name) or part_info.get(name.rsplit("_", 1)[0])  # part_specs' per-vendor copies: <name>_<lever> / _other
            if pc is None:
                raise KeyError(f"covered_tier: no part config for {item}")
            if pc.get("reach") == "covered" and cfg["model"].get("resist_reach", "fleet") == "facility":
                return 0.0
            g = pc["group"]
        c = covered_share(p, cfg, g)
    if kind in pre_kinds and g in groups:
        pre = p.get(f"{groups[g]['chain']}.pre_cut.{lever}", 0.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            c = np.where(np.asarray(pre) < 1.0, np.maximum(0.0, c - pre) / (1.0 - np.asarray(pre)), 0.0)
        c = float(c) if np.ndim(c) == 0 else c
    return c


def service_cover(p, cfg: dict, g: str, gc: dict):
    """service_scope (flag): fleet = a cut ends OEM service and repair on every Western tool of the group (1). facility = only on the
    group's covered share (covered_share). facility_named = as facility, except groups `countrywide` under the text, which lose it
    fleet-wide."""
    scope = cfg["model"].get("service_scope", "fleet")
    return 1.0 if scope == "fleet" or (scope == "facility_named" and countrywide(gc, cfg)) else covered_share(p, cfg, g)


def split_cover(covered, s0) -> dict:
    """FIX-081 (block NDA finding 1): with the fleet split, the AI subfleet is covered in full, since both texts' limb (A) names every
    advanced-node fab of a China-headquartered entity, which the AI subfleet is; the covered share is the group fleet's, so the rest
    keeps (covered - s0) / (1 - s0) of it (none where the AI subfleet alone exceeds it). The rule before applied the fleet's share to
    the AI subfleet too. {ai, rest, fleet}; fleet = 1 leaves all three at 1."""
    rest = np.clip((covered - s0) / (1 - s0), 0.0, 1.0)
    return {"ai": 1.0, "rest": rest, "fleet": s0 + (1 - s0) * rest}


def repair_rest(gs, lever):
    """china_pre_cut (flag) for the parts' repair cut (F3, D-RS-BF-01 item 2): the share of the covered tools that still have the
    lever's service, 1 - (1 - new) / covered on the fleet's covered share gs["covered"] (svc_cover["fleet"]), the share the repair
    cut is then scaled by; 1 where nothing is covered. Scalars or arrays (bchina's draws)."""
    cov = gs["covered"]
    pre = 1.0 - gs["new"](gs["chain"], lever, "service")
    if np.ndim(cov) == 0 and np.ndim(pre) == 0:
        return max(0.0, 1.0 - pre / cov) if cov > 0 else 1.0
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.asarray(cov) > 0, np.maximum(0.0, 1.0 - pre / cov), 1.0)


def brick_clock(comps, exposed, delay_q, dt_q):
    """The brick multiplier by step (brick scenario, phase 4; D-RS-BF-01 item 1, F2): 1 - exposed where brick.delay_q quarters have
    passed since the group's servicing was first cut by ANY of its service levers (comps [(cut by step, lever)]: the earliest start
    across the levers), else 1. Steps count from the first step any lever's cut is above 0, as the rule before counted lever 0's.
    Works on (T,) and (N, T) cuts (the last axis is time)."""
    on = np.logical_or.reduce(np.broadcast_arrays(*[np.asarray(c) > 0 for c, _ in comps]))
    return 1 - exposed * (on & ((np.cumsum(on, axis=-1) - 1) * dt_q >= delay_q))


def ageing_use(rate_up, k_cut, dt_q):
    """ageing_basis pulses (D259; block PAP2, from RPAP-028: lens compaction is dose-driven): a scanner's use relative to its use at
    the cut, the kept uptime exp(-cumulative net uptime loss since the cut) lagged one step, 1 before and at the cut; by step on the
    last axis. The rows in china.ageing.rows drift at their rate times this. Uptime lost to missing parts or idling is left out."""
    k = np.asarray(k_cut)
    d = np.cumsum(np.where(k >= 0, rate_up, 0.0) * dt_q, axis=-1)
    return np.exp(-np.concatenate([np.zeros_like(d[..., :1]), d[..., :-1]], axis=-1))


def ageing_rows(cfg: dict, table: str) -> tuple:
    """The rows that age with use under ageing_basis pulses (china.ageing), () under calendar (variant ageing_calendar, the rule before)."""
    ag = cfg["china"].get("ageing", {})
    return tuple(ag.get("rows", ())) if cfg["model"].get("ageing_basis", "calendar") == "pulses" and table == ag.get("table") else ()


def _fleet_share(p, spec):
    """A number, a param name, or '1-<param name>'."""
    if isinstance(spec, str):
        return 1.0 - p[spec[2:]] if spec.startswith("1-") else p[spec]
    return float(spec)


def _grown(p, cfg, grid, rate, quarters):
    """Cumulative gain after `quarters` (a number or an array) of growth at `rate` a quarter.
    growth_phase two (flag): from conv.growth_break_yr on the rate is its share conv.growth_late_share (yield, the AI share
    of wafers, density and HBM wafer starts rise fast and then flatten). A share of 1 is the constant rate, exactly."""
    gain = (1 + rate) ** quarters
    if cfg["model"].get("growth_phase", "constant") == "two":
        # a break before the start is a break at the start: the t=0 calibration (gain 1) is not rescaled
        late = np.maximum(0.0, quarters - max(0.0, p["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr)
        gain = gain * ((1 + rate * p["conv.growth_late_share"]) / (1 + rate)) ** late
    return gain


# chip_gain_form factors (flag, lane wafer pilz-5): the factor rows of compute per chip made. Each pair is a growth a quarter before
# and after model.chip_gain_break; the logic factors (the AI share of the logic fleet's wafers, die yield) are more good dies a
# wafer start, each needing its HBM stack, the design factors (package yield, compute per die area) compute per chip.
SPLIT_LOGIC_ROWS = (("split.ai_share.g_near", "split.ai_share.g_late"), ("split.die_yield.g_near", "split.die_yield.g_late"))
SPLIT_DESIGN_ROWS = (("split.pkg_yield.g_near", "split.pkg_yield.g_late"), ("split.per_area.g_near", "split.per_area.g_late"))
# each factor's optional ceiling on its index, split.<factor>.max_index (a share or a yield cannot pass it; no row: no cap)
SPLIT_FACTORS = ("ai_share", "die_yield", "pkg_yield", "per_area")
SPLIT_CAP_ROWS = tuple(f"split.{f}.max_index" for f in SPLIT_FACTORS)


def split_gain(p, cfg, grid, T):
    """chip_gain_form factors: (lgain, dgain), the logic and design paths of compute per chip made over steps 0..T-1, each exactly
    1 at t=0. With x = t x grid.dt_q quarters from the start and xb the quarters to model.chip_gain_break (default 2030.0; a break
    before the start is a break at the start), a factor I(a, b) = (1 + a)^min(x, xb) x (1 + b)^max(x - xb, 0), capped at
    split.<factor>.max_index where that row exists (factors ai_share, die_yield, pkg_yield, per_area);
    lgain = I(ai share) x I(die yield), dgain = I(package yield) x I(compute per die area). (The four-die packaging penalty is not
    here: it is its own flag, a multiplier on made.) Per-draw numbers may be floats (china.simulate: (T,) paths) or (N, 1) arrays
    (bchina: (N, T) paths); the one function serves both, so they compute the same numbers."""
    rows = [r for pair in SPLIT_LOGIC_ROWS + SPLIT_DESIGN_ROWS for r in pair]
    if lack := [r for r in rows if r not in p]:
        raise KeyError(f"model.chip_gain_form factors reads the factor rows, and the parameters lack {lack}")
    v = lambda r: np.asarray(p[r], dtype=float)  # noqa: E731
    qy = grid.dt_q / grid.dt_yr  # quarters a year
    x = np.arange(T) * grid.dt_q
    xb = max(0.0, float(cfg["model"].get("chip_gain_break", 2030.0)) - grid.year[0]) * qy
    near, late = np.minimum(x, xb), np.maximum(x - xb, 0.0)

    def idx(k, a, b):
        i = (1 + v(a)) ** near * (1 + v(b)) ** late
        return i if p.get(SPLIT_CAP_ROWS[k]) is None else np.minimum(i, v(SPLIT_CAP_ROWS[k]))

    lgain = idx(0, *SPLIT_LOGIC_ROWS[0]) * idx(1, *SPLIT_LOGIC_ROWS[1])
    dgain = idx(2, *SPLIT_DESIGN_ROWS[0]) * idx(3, *SPLIT_DESIGN_ROWS[1])
    return lgain, dgain


def chip_gain_form(cfg):
    """model.chip_gain_form: lumped (default) or factors; factors refuses chip_growth_cut (its slipped roadmap is one lumped rate)."""
    form = cfg["model"].get("chip_gain_form", "lumped")
    if form not in ("lumped", "factors"):
        raise ValueError(f"model.chip_gain_form must be lumped or factors, not {form!r}")
    if form == "factors" and cfg["model"].get("chip_growth_cut", "none") != "none":
        raise ValueError("model.chip_gain_form factors does not run under chip_growth_cut (the slip is a lumped roadmap); set chip_growth_cut: none")
    return form


def _chip_grown(p, cfg, grid, quarters):
    """Cumulative gain in compute per chip made after `quarters` (model.baseline_growth true or chip).
    chip_growth_basis (flag, D-PILZ-CHIPGAIN-01). flat (default, the rule before): conv.chip_growth_q, shaped by _grown (growth_phase
    two: its share conv.growth_late_share from conv.growth_break_yr on). series (variant chip_growth_series): the rate derived from
    the historical chip series (validation/pilz/chipgain), conv.chipser.near_q up to conv.growth_break_yr and conv.chipser.late_q from
    then on (growth_phase two; constant: the near rate throughout). Its own late rate, so hbm.growth_q's late share is untouched."""
    if cfg["model"].get("chip_growth_basis", "flat") != "series":
        return _grown(p, cfg, grid, p["conv.chip_growth_q"], quarters)
    near = p["conv.chipser.near_q"]
    gain = (1 + near) ** quarters
    if cfg["model"].get("growth_phase", "constant") == "two":
        late = np.maximum(0.0, quarters - max(0.0, p["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr)
        gain = gain * ((1 + p["conv.chipser.late_q"]) / (1 + near)) ** late
    return gain


def pkg_mult(p, cfg, grid, T):
    """Packaging-yield multiplier on compute per chip made, by step (D-PILZ-CHIPGAIN-02). pkg_penalty (flag). none (default, the
    rule before): 1. four_die (variant pkg_four_die): Ascends with four compute dies a package (the 960 and 970 on one expert call,
    RASC-015/016) lose the share conv.pkg4.loss of good compute in assembly relative to the two-compute-die 950 the t=0 output is
    calibrated on; the four-die share of output rises linearly from 0 at conv.pkg4.start_yr (the 960's date on Huawei's roadmap) to 1
    over conv.pkg4.ramp_q quarters, on Huawei's share of China's domestic AI-chip output (conv.pkg4.huawei_share; the other designers
    keep their packages): 1 - loss x share x huawei_share. Lost packages take their good dies with them, so it multiplies the chips
    made whichever chain binds; wear and utilisation are untouched (the dies were processed)."""
    if cfg["model"].get("pkg_penalty", "none") != "four_die":
        return np.ones(T)
    yrs = np.asarray(grid.year[:T], dtype=float)  # decimal year at the start of each step
    share = np.clip((yrs - p["conv.pkg4.start_yr"]) / max(p["conv.pkg4.ramp_q"] / 4.0, 1e-9), 0.0, 1.0)
    return 1.0 - p["conv.pkg4.loss"] * share * p["conv.pkg4.huawei_share"]


def active(cfg):
    """The config with the groups and parts that are switched on. An entry with `flag: <name>` is read only when model.<name>
    is set, one with `unless: <name>` only when it is not (phase 3: japan_items adds the coater/developer group and
    photoresist, and gives SiC rings a Japanese share)."""
    if cfg.get("_active"):
        return cfg
    # D335b: a `flag` may be a list, read when ANY of its settings is set (esc_d, the D etch tools' Japanese chuck, under
    # dom_n0_tied or dom_tool_upkeep: one part, never two)
    flag = lambda f: any(bool(cfg["model"].get(x)) for x in f) if isinstance(f, list) else bool(cfg["model"].get(f))
    on = lambda e: flag(e["flag"]) if "flag" in e else not cfg["model"].get(e["unless"]) if "unless" in e else True
    china = dict(cfg["china"], groups={k: v for k, v in cfg["china"]["groups"].items() if on(v)}, parts=[pc for pc in cfg["china"]["parts"] if on(pc)])
    return dict(cfg, china=china, _active=True)


def kr_sg(cfg):
    """hbm_kr_sg (flag, phase 7; research/Q7/model_handoff.md sections 0.1 and 3): Korean and Singaporean levers on the HBM bonders at
    covered facilities, after the ally trigger. Read only under hbm_vendors b21 (under hbm_lever the bonders' single lever is KR,
    never cut, as in phase 5)."""
    return bool(cfg["model"].get("hbm_kr_sg", False)) and cfg["model"].get("hbm_vendors", "lever") == "b21"


def vendors(p, cfg, name):
    """tool_vendors (flag): lever -> share of a group's Western tools (fleet and new imports) from that lever's vendors,
    for a group with `vendors` in the config (share: etch) or `vendors_hbm` (share_hbm: the HBM groups too).
    None with the flag off or without the key: the group's single tool lever."""
    gc, mode = cfg["china"]["groups"][name], cfg["model"].get("tool_vendors", "lever")
    spec = gc.get("vendors") if mode != "lever" else None
    spec = spec or (gc.get("vendors_hbm") if mode == "share_hbm" else None)
    # hbm_vendors b21 (flag, phase 6): the HBM groups' vendor shares from B21, as shares of the whole group; the rest
    # (domestic, Korean, Israeli, Singaporean, European tools) is on no lever and is never cut. Scaled down where a draw sums above 1.
    if "vendors_b21" in gc and cfg["model"].get("hbm_vendors", "lever") == "b21":
        spec = gc["vendors_b21"]
        # hbm_kr_sg (flag, phase 7, Q7): the group's Korean and Singaporean vendors (`vendors_kr_sg`: the bonders' Hanmi-class tools on KR,
        # ASMPT and Besi on SG) come off the uncut remainder onto levers of their own, which the scenarios marked hbm_kr_sg cut.
        if kr_sg(cfg) and "vendors_kr_sg" in gc:
            spec = {**spec, **gc["vendors_kr_sg"]}
    if not spec:
        return None
    out = {lever: share for lever, x in spec.items() if (share := _fleet_share(p, x)) > 0}
    total = sum(out.values())
    return {lever: share / total for lever, share in out.items()} if total > 1 else out


def part_specs(p, cfg):
    """The config's parts. tool_vendors (flag): a part with `follow_vendors` in a group split by vendor becomes one
    alternative per vendor lever, fitted to that vendor's share of the tools (as the litho light sources are)."""
    out = []
    for pc in active(cfg)["china"]["parts"]:
        if pc.get("follow_kr_sg") and kr_sg(cfg):
            # hbm_kr_sg (flag, phase 7, Q7): the part (the bonders' heads, lever KR) follows the vendors' tools onto their levers, so a
            # KR cut does not stop every bonder's heads; the rest of the group keeps its own supply on no lever, uncut as before.
            # bond_head_vendors (flag, phase 8, Q21): all (default): the heads of every vendor on a lever follow it, the
            # US and Japanese bonders' (hbm.bond.share_us, _jp) as the Korean and Singaporean ones. kr_sg (variant bond_head_kr_sg,
            # phase 7): only the Korean and Singaporean bonders' heads; the US and Japanese ones stay in the uncut remainder.
            # With every share at 0 the part is what it was: one alternative, never cut.
            follow = KR_SG if cfg["model"].get("bond_head_vendors", "kr_sg") == "kr_sg" else None
            split = {lever: share for lever, share in (vendors(p, cfg, pc["group"]) or {}).items() if follow is None or lever in follow}
            out += [dict(pc, name=f"{pc['name']}_{lever.lower()}", lever_name=lever, fleet_share=share) for lever, share in split.items()]
            if not split:
                out.append(dict(pc, lever_name="OTHER"))
            elif sum(split.values()) < 1 - 1e-9:
                out.append(dict(pc, name=f"{pc['name']}_other", lever_name="OTHER", fleet_share=1 - sum(split.values())))
            continue
        split = vendors(p, cfg, pc["group"]) if pc.get("follow_vendors") else None
        if not split or len(split) == 1 and p[pc.get("lever", f"{pc['params']}.lever")] in split:
            out.append(pc)
        else:
            out += [dict(pc, name=f"{pc['name']}_{lever.lower()}", lever_name=lever, fleet_share=share) for lever, share in split.items()]
            if sum(split.values()) < 1 - 1e-9:  # phase 6 (B21): the tools from vendors on no lever keep their own part supply
                out.append(dict(pc, name=f"{pc['name']}_other", lever_name="OTHER", fleet_share=1 - sum(split.values())))
    return out


CHANNELS = ("mix", "parts", "consumables", "tools", "service")  # fleet_split: how the rest of the fleet can serve the AI subfleet


def fleet_shares(p, grid, name, chain, cfg_model=None):
    """fleet_split (flag, phase 4): a group's tools by use. `fab` is the share at AI-relevant fabs (SMIC's advanced lines, the
    Huawei-linked fabs, CXMT); of those the share fleet.<chain>.ai_use_share works on AI chips at the start, growing by
    ai_use_growth_q a quarter (the baseline's own shift of wafers to AI: bookkeeping only, the baseline's output already has it).
    s: the AI subfleet by step. near: the same fabs' other products. far: the rest of China's fleet. Foreign-owned fabs are in none."""
    get = lambda key: p.get(f"fleet.{name}.{key}", p[f"fleet.{chain}.{key}"])
    quarters = np.arange(grid.n) * grid.dt_q
    fab = get("ai_fab_share")
    # ai_inflow own (flag, phase 5; A3): the AI fabs take the share fleet.<chain>.ai_inflow_share of new imports (B20: 30, 22 and 11%
    # of Chinese-owned immersion imports in 2023-25) rather than their share of the fleet, and fleet.<chain>.ai_divert_q scanners a
    # quarter are moved to them from the rest of China's fleet (diversion in place), both in the baseline as in every scenario.
    # The fleet grows at the litho import rate (litho.M0 / litho.N_W0) for every group of the chain. fleet: fab share fixed (phase 4).
    fab_t = np.full(grid.n, fab)
    if (cfg_model or {}).get("ai_inflow", "fleet") == "own" and f"fleet.{chain}.ai_inflow_share" in p:
        r = p["litho.M0"] / p["litho.N_W0"]
        fab_t = np.clip((fab + (get("ai_inflow_share") * r + get("ai_divert_q") / p["litho.N_W0"]) * quarters) / (1 + r * quarters), 0.0, 1.0)
    s = fab_t * np.minimum(1.0, get("ai_use_share") * (1 + get("ai_use_growth_q")) ** quarters)
    s = np.clip(s, 1e-6, 1 - 1e-6)  # a group entirely in the AI subfleet (a range's corner) still has a rest to divide by
    return dict(fab=fab_t, s=s, near=np.maximum(0.0, fab_t - s), far=np.maximum(0.0, 1.0 - fab_t))


def drift_rate(p, cfg, table, sub):
    """A subsystem's drift per quarter with no OEM service (service_fade subsystems).

    drift_draws (flag, phase 5; blocks MT, MT2). copula (default): the row as drawn (its own triangular on Q1's range),
    its quantile coupled with its mechanism's severity quantile through a one-factor Gaussian copula at model.drift_corr
    (core.drift_copula), so the rows' errors move together and every row's stated range stays reachable. common (variant drift_common,
    D238 to MT2): the row's table central x its own deviation svc.<table>.<sub>.dev (drawn
    triangular about 1) x the severity factor of its mechanism (svc.severity.<china.severity[table]>, drawn once per run,
    triangular with the mode at 1), kept inside the row's table range. A joint worst case then comes only through the common
    factor, not through independent rows each landing high. uniform_indep (variant): the row as drawn, each row on its own
    (phase 4)."""
    name = f"svc.{table}.{sub}.drift_q"
    # copula (default from block MT2): the row's own draw, coupled with its mechanism's severity quantile at
    # model.drift_corr (core.drift_copula): every row keeps its stated range and family. independent (variant drift_independent;
    # uniform_indep is the same code): each row as drawn, on its own. common (variant drift_common, D238): table central x dev x severity.
    if cfg["model"].get("drift_draws") == "copula":
        return float(drift_copula(p, cfg, table, sub))
    if cfg["model"].get("drift_draws", "uniform_indep") != "common":
        return p[name]
    lo, c, hi = p["_rows"][name]
    s = p[f"svc.severity.{cfg['china']['severity'][table]}"]
    return float(np.clip(s * c * p[f"svc.{table}.{sub}.dev"], lo, hi))


def setup_yield_rate(p, cfg, table, pv):
    """The yield channel's loss exponent per set-up event (model.setup_loss, block PAP verifier, D256). share (default): an event not
    restored keeps 1 - yield_loss of the yield for good, as the row and realloc_derate define it, so lambda events a quarter compound to
    (1 - yield_loss x p) ** (lambda t) = exp(-lambda t x -ln(1 - yield_loss x p)); exponent (variant setup_loss_exponent, the rule
    before): yield_loss x p itself as the exponent, which equals the share form for small losses and understates it at the row's high
    (0.8: 0.8 against 1.61). Works on one draw or a batch."""
    x = p[f"svc.{table}.setup.yield_loss"] * pv
    if cfg["model"].get("setup_loss", "exponent") == "exponent":
        return x
    return -np.log(1.0 - np.minimum(x, 0.999))


def realloc_coverage_lost(cfg):
    """model.realloc_coverage (D-RS-COV239-01, the owner's ruling: "Tools moved within fabs should still have full coverage.
    Tools moved between fabs should lose coverage."). lost (default): a whole tool moved between fabs (the far channels of floor / full /
    drawn) is installed without the OEM (realloc_install unserviced) and runs as an unserviced Western tool on the AI lines thereafter
    (Chinese servicer cover only); OEM servicers (service_local's staff) are not redeployed between fabs. free (variant
    realloc_coverage_free, the rule before): moved tools keep the AI subfleet's service and install as model.realloc_install says.
    mix (within the AI fabs) is the same under both."""
    return cfg["model"].get("realloc_coverage", "free") == "lost"


def realloc_install(cfg):
    """model.realloc_install as read by realloc_derate: unserviced whenever realloc_coverage is lost (D-RS-COV239-01 (2a))."""
    return "unserviced" if realloc_coverage_lost(cfg) else cfg["model"].get("realloc_install", "oem")


def unserviced_ratio(u, sa):
    """D-RS-COV239-01 (2b): a moved tool's output relative to the AI subfleet's average tool, min(1, u / s_ai), u the group's
    unserviced multiplier on the AI lines. 1 where s_ai is 0 (the channel does not run there). Works on one draw or a batch."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sa > 0, np.minimum(1.0, u / np.where(sa > 0, sa, 1.0)), 1.0)


def realloc_derate(p, cfg, g, derate):
    """A relocated tool's output on an AI line relative to a native one, realloc.tools.derate, under model.realloc_install
    (block MT2). oem (default until decided; the rule since phase 4): the row as drawn (B15's moves were OEM-installed).
    unserviced: a scanner (the litho group) moved into the AI fabs is installed, calibrated and matched without the OEM (S. 4281's
    servicing definition names installation; Q8-R1-033), which is one post-interruption set-up event of the scanner table
    (china.setup): with probability p (model.setup_p) the set-up is not restored and the tool keeps 1 - yield_loss of its yield and
    loses hours / hours_q of its time, as the set-up rows count an event's loss for good. Process tools (etch: the 2025Q1 record) keep
    the row. Works on one draw or a batch."""
    if realloc_install(cfg) != "unserviced" or g != cfg["china"]["litho_group"]:
        return derate
    t = cfg["china"]["setup"]["table"]
    pv = p[f"svc.{t}.setup.p_{cfg['model'].get('setup_p', 'central')}"]
    return derate * (1 - p[f"svc.{t}.setup.yield_loss"] * pv) * (1 - p[f"svc.{t}.setup.hours"] / p[f"svc.{t}.setup.hours_q"] * pv)


def fade_floor(p, cfg, table):
    """The long-run floor of an unserviced tool's output under the subsystem fade (flag model.fade_floor; block MT). none (default; variant-free, the rule since phase 4): 0, every subsystem's drift compounds and an unserviced tool's
    output heads to zero. row: the table's row svc.<table>.floor (0 where the table has none): the share of a serviced tool's output an
    unserviced one keeps for good (a fab moves a drifted scanner to looser layers or products rather than scrapping its output), so
    the share lost is (1 - floor) x (1 - the subsystem product)."""
    if cfg["model"].get("fade_floor", "none") != "row":
        return 0.0
    return p.get(f"svc.{table}.floor", 0.0)


def ally_leak_class(cfg, c_A, kind, lever):
    """model.ally_leak_scope (block MT2): what a mirror lever's leak row (ally.leakage.<L>, with leak_extra
    where imposed) and its grandfather window apply to. The one episode on record is a tool-delivery window (the Dutch NXT:2000i+
    deliveries of September-December 2023, RS1-001/002); servicing was not controlled then, and the one servicing denial on record
    (US persons, October 2022) stopped at once.
    - part (default from MT2, on block PL's customs reading): tools keep the row and window; parts leak for good at the US lever's
      class row scenario.cut_effectiveness.part, with no window (Dutch- and Japanese-origin 8486.90 parts into China rose after the
      2023 and 2024 Dutch rules; the only origin whose parts fell was the US, a reduced, continuing flow under denial); OEM servicing
      bites in full from the lever's start, as under service.
    - service (variant ally_leak_service): tools and parts keep the row and window; OEM servicing bites from the lever's start with
      no window, at the rate it reaches after the window (no leak; the 3(c)(3) or own-law reach factor as before).
    - class (variant ally_leak_class): tools keep the row and window; parts and servicing bite as the US lever's do, at the class
      rows scenario.cut_effectiveness.part / .service (permanent leakage, no window).
    - all (variant ally_leak_all, the rule before): one row and one window for tools, parts and servicing.
    A lever under C-A's own licensing (leak_window_q:<L> None: ally.leakage_ca.<L> covers goods and servicing alike, B17-031) keeps
    its one row under every setting. Returns None (the row and window apply), "none" (bites in full) or "class" (the class row)."""
    mode = cfg["model"].get("ally_leak_scope", "all")
    if mode == "all" or kind == "tool" or not cfg["model"].get("leaky_cuts"):
        return None
    if f"leak_window_q:{lever}" in c_A and c_A[f"leak_window_q:{lever}"] is None:
        return None
    if mode == "service":
        return "none" if kind == "service" else None
    if mode == "part":
        return "none" if kind == "service" else "class"
    return "class"


def pre_cut_ai(p, cfg, chain, lever, conc_value):
    """model.pre_cut_ai (block MT2): the AI subfleet's share of a lever's Western tools already without that
    lever's service. conc (default; the rule since phase 4): conc_value, the fleet share concentrated at the AI fabs by
    fleet.pre_cut_conc. row: the row <chain>.pre_cut_ai.<lever> where it exists (else conc_value). Works on one draw or a batch."""
    if cfg["model"].get("pre_cut_ai", "conc") != "row" or f"{chain}.pre_cut_ai.{lever}" not in p:
        return conc_value
    v = p[f"{chain}.pre_cut_ai.{lever}"]
    if np.ndim(conc_value) == 0:
        return float(v)
    v = np.asarray(v, dtype=float)
    return np.broadcast_to(v.reshape(-1, *([1] * (np.ndim(conc_value) - 1))) if v.ndim == 1 else v, np.shape(conc_value))


DOM_KIT_LEVERS = ("US", "JP", "NL", "KR")


def dom_kit(p, cfg, g, cut_part, quarters, first_q, lever_start=None):
    """model.dom_tool_parts (block MT2): the share of a group's domestic tool deliveries that the cuts on the
    domestic toolmakers' own imported subsystems leave. Chinese toolmakers are covered facilities under S. 4281 3(g)(9)(B)(iv), so
    each lever's part cut reaches them (cut_part(lever): its part cut by step, leakage included). The makers' filings (CN2:
    RCN2-018 to -026, RET-008) name US RF power and plasma sources (pre-2022 data), Japanese gate valves and robots, US/JP MFCs.
    lever: the product over levers L with a row <g>.dom_imp.<L> of 1 - <g>.dom_imp.<L> x cut_part(L) x w_L(t) (a tool needs every
    critical subsystem), where w_L is 0 while the makers' stocks last (dom_imp.stock_q quarters since the lever's cut) and then falls
    linearly to 0 over dom_imp.loc_q quarters as they localise or reroute. none (default, the rule before): 1, domestic deliveries
    untouched by the bill; a group with no row: 1. Works on one draw (floats) or a batch (rows (N,), first_q (N, 1)).
    model.dom_kit_clock (FIX-100, DTP_PREREG.md; read only under dom_tool_parts lever): lever (default), each lever's clock starts at
    that lever's own first cut step, lever_start(L) in quarters (the first step its window win(L) is on; +inf where it never is),
    so an allied lever that starts later gets its full stock period after its own start; scenario (the rule before), every lever's
    clock starts at the scenario's cut start first_q."""
    rows = [L for L in DOM_KIT_LEVERS if f"{g}.dom_imp.{L}" in p]
    if cfg["model"].get("dom_tool_parts", "none") != "lever" or not rows:
        return 1.0
    clock = cfg["model"].get("dom_kit_clock", "lever")
    if clock not in ("lever", "scenario"):
        raise ValueError(f"model.dom_kit_clock: unknown setting {clock!r} (lever or scenario)")
    col = lambda v: np.asarray(v, dtype=float).reshape(-1, 1) if np.ndim(v) == 1 else v
    sq, lq = col(p["dom_imp.stock_q"]), col(p["dom_imp.loc_q"])
    clock_of = lambda start: (lambda since: (since >= sq) * np.clip(1.0 - (since - sq) / np.maximum(lq, EPS), 0.0, 1.0))(np.asarray(quarters) - col(start))
    w0 = None
    out = 1.0
    for L in rows:
        if clock == "scenario" or lever_start is None:
            w = w0 = clock_of(first_q) if w0 is None else w0
        else:
            w = clock_of(lever_start(L))
        out = out * (1.0 - col(p[f"{g}.dom_imp.{L}"]) * cut_part(L) * w)
    return out


def dom_n0_share(p, cfg, g):
    """model.dom_n0 (D339, block DOMW): the domestic share of a group's t=0 capacity, which starts in
    vintage D rather than W. none (default, the rule before): 0, the whole t=0 fleet is Western (W). share (variant dom_n0): the row
    <g>.dom_n0_share (etch, track), 0 for a group without one. The share is of CAPACITY: the t=0 Western fleet is (1 - d) n0 at the
    same per-tool throughput tau_W, the domestic stock d n0 / tau_D_rel tools at tau_D, so capacity at t=0 (headroom x litho capacity)
    and the capacity-equivalent fleet (the base of fleet_growth) are unchanged; the import pace stays on the acquired fleet N_W0.
    The two config-only switches of the block are read through `active` (entries with `flag:`): dom_n0_tied (sub-variant (b): the D
    etch tools' rf_gen_d and esc_d parts; esc_d also under dom_tool_upkeep, D335b) and hbm_parts_vendor (wheel_blade and
    metro_module with follow_vendors)."""
    if cfg["model"].get("dom_n0", "none") != "share" or f"{g}.dom_n0_share" not in p:
        return 0.0
    return p[f"{g}.dom_n0_share"]


def first_on(on, dt_q):
    """FIX-100: the first step at which a boolean window is on, in quarters (+inf where it never is); one draw (T,) or a batch (N, T)."""
    on = np.asarray(on, dtype=bool)
    i = np.argmax(on, axis=-1).astype(float)
    return np.where(on.any(axis=-1), i * dt_q, np.inf)


LN2 = math.log(2.0)


def _curve(p, cfg, seg, ch):
    """(D50, beta) of a segment's yield curve on a channel (yield_map curves, phase 6 R1; research/Q2/model_handoff.md).
    seg: logic (the AI subfleet's logic lines, model.curve_ai: n2 SMIC N+2 | n3 SMIC N+3), hbm (CXMT's HBM front end, model.curve_hbm:
    g4 CXMT G4 | ai, the AI logic curve) or rest (model.curve_rest: n28 | n16). Overlay is read from the RSS columns, or the linear ones
    under model.overlay_mode linear; SMIC's overlay D50 comes from the operating-point reading model.smic_op (defect | litho).
    ref: the curve Q1's yield units are read on, SMIC N+2 under the lead (defect-limited) reading, whatever the variant."""
    m = cfg["model"]
    node = {"ref": "n2", "logic": m.get("curve_ai", "n2"), "hbm": m.get("curve_hbm", "g4"), "rest": m.get("curve_rest", "n28")}[seg]
    node = m.get("curve_ai", "n2") if node == "ai" else node
    op = "defect" if seg == "ref" else m.get("smic_op", "defect")
    if ch == "overlay":
        ch = "overlay_lin" if m.get("overlay_mode", "rss") == "linear" else "overlay_rss"
    d50 = f"curve.{node}.{ch}_{op}.d50" if node in ("n2", "n3") and ch.startswith("overlay") else f"curve.{node}.{ch}.d50"
    return p[d50], p[f"curve.{node}.{ch}.beta"]


def on_curve(p, cfg, seg, ch, D):
    """Relative yield on a segment's curve, given a cumulative drift D in Q1's yield units (Y = exp(-D) on the reference curve, SMIC N+2
    under the lead reading; research/Q2/model_handoff.md): the physical error is Delta = D50_ref (D / ln2)^(1 / beta_ref), and
    Y = exp(-ln2 (Delta / D50_seg)^beta_seg). On the reference curve itself this is exp(-D) (the default AI logic lines); the N+3 variant
    and the litho-limited reading put the AI logic lines on a more sensitive curve at the same physical error."""
    d_ai, b_ai = _curve(p, cfg, "ref", ch)
    d_s, b_s = _curve(p, cfg, seg, ch)
    delta = d_ai * (np.maximum(D, 0.0) / LN2) ** (1.0 / b_ai)
    return np.exp(-LN2 * (delta / d_s) ** b_s)


def hbm_curve_share(p, cfg):
    """The share of the AI subfleet's scanners read on the HBM curve in the scanner fade (kept), or None for none.
    front_end_split (flag, block SPL). split (default): CXMT's DRAM scanners are not logic capacity.
    The AI subfleet's front-end groups (litho, etch, track) are a pool of SMIC's advanced lines, the Huawei-linked fabs and CXMT
    (fleet.*.ai_fab_share; B14-002, B14-003). That pool is counted in logic chips (_chain_output). So the logic chain's scanners fade on
    the AI logic curve alone (SMIC N+2), and CXMT's share, whose fade would land on DRAM, drops out of the logic chain. It feeds
    nothing: CXMT's DRAM front end cannot bind the HBM chain in 2027-2030 (block HFE). Every flow into the pool (imports, diversion,
    moves, parts) is taken to split in the same proportion, so the logic chain's path relative to its calibrated t=0 level is the
    pool's on the logic curve. pooled (variant front_end_pooled, the rule before; also a config without the key): the pool is read
    as logic capacity, with the share fleet.logic.ai_hbm_share (CXMT) on the HBM curve, (1 - h) y(logic) + h y(hbm)."""
    if cfg["model"].get("front_end_split", "pooled") == "split":
        return None
    return p[cfg["china"]["hbm_share"]] if "hbm_share" in cfg["china"] else 0.0


def near_cxmt_share(p, cfg, chain):
    """The share of the logic chain's "near" pool (the AI fabs' other products, fleet_shares) that is CXMT's commodity DRAM, taken out
    of it, or None for none. near_split (flag, block TIDY, from block SPL's section 6). split
    (default): the logic chain's AI fabs (fleet.logic.ai_fab_share) are SMIC's advanced lines, the Huawei-linked fabs and CXMT, so its
    near pool holds CXMT's commodity-DRAM tools. Those are no logic capacity: the mix channel cannot move them onto logic lines (nor
    the idle_tools net pool count them). Their servicers are another matter (FX11, AR11 #1): an OEM's field staff
    are not firm-specific, so the service channel under mix keeps the whole near pool as its donors (key near_svc). Under block SPL's
    proportionality assumption CXMT's share of every logic-chain group's near pool is its share of the AI fabs' scanners,
    fleet.logic.ai_hbm_share, h, so the pool is near x (1 - h). The HBM chain's near pool is CXMT's own and keeps it. pooled (variant
    near_pooled, the rule before; also a config without the key or without china.hbm_share): the whole near pool."""
    if chain != "logic" or cfg["model"].get("near_split", "pooled") != "split" or "hbm_share" not in cfg["china"]:
        return None
    return p[cfg["china"]["hbm_share"]]


REACH_LEVELS = ("none", "half", "all")
REACH_S_LEVELS = ("none", "all")  # model.cal_reach_S (D-RS-FADE-07c): all | none only


def reach_spec(p, cfg, table):
    """model.fade_form reach (D-RS-FADE-06): None unless the flag is on and `table` is china.reach.table.
    Else the held rows (skipped in the drift loop, never zeroed), each tier row's (level, reach value) (tier F: the fab-run
    calibrations, model.cal_reach_F, default all; tier O: the ASML-gated ones, model.cal_reach_O, default none), the coupling loop
    term's (level, value) (model.reach_coupling F, default, or O) and svc.<table>.repair_down (the extra share of hours lost to slower
    repair, from the cut, not scaled by reach). A tier row's rate is drift x grow x (1 - max(R_tier, rc)) + loop x (1 - max(R_loop,
    rc)), over slow, with rc = recal x cover: max, not a product, so one capability is never credited twice."""
    m = cfg["model"]
    if m.get("fade_form", "continuous") != "reach":
        return None
    rc = cfg["china"].get("reach", {})
    if table != rc.get("table"):
        return None
    lv = {}
    names = {"F": m.get("cal_reach_F", "all"), "O": m.get("cal_reach_O", "none")}  # literal keys: the side lists read them (D-RS-RED-01)
    for t in ("F", "O"):
        name = names[t]
        if name not in REACH_LEVELS:
            raise ValueError(f"model.cal_reach_{t}: {name!r} not in {REACH_LEVELS}")
        lv[t] = (f"{t}:{name}", p[f"svc.{table}.reach_{t}.{name}"])
    cpl = m.get("reach_coupling", "F")  # F: the headline (D-RS-FADE-06d); O: "golden-tool re-anchoring lost"
    if cpl not in ("O", "F"):
        raise ValueError(f"model.reach_coupling: {cpl!r} not in ('O', 'F')")
    # cal_reach_F_ai_yield (D-RS-FADE-06h): the tier-F rows' overlay / focus / cd yield channels on the AI subfleet only
    # take this level (and the loop term with them when coupling is on tier F); uptime channels and the rest stay at cal_reach_F
    ay = m.get("cal_reach_F_ai_yield", "follow")
    if ay in (None, "follow"):
        ay = m.get("cal_reach_F", "all")  # follow (default): the AI yield channels at cal_reach_F
    if ay not in REACH_LEVELS:
        raise ValueError(f"model.cal_reach_F_ai_yield: {ay!r} not in {REACH_LEVELS}")
    lv_ai = (f"F:{ay}", p[f"svc.{table}.reach_F.{ay}"])
    tier = {s: lv["F"] for s in rc.get("tier_F", ())}
    tier.update({s: lv["O"] for s in rc.get("tier_O", ())})
    # tier S (D-RS-FADE-07c item 1): rows where a verified capture shows the fab runs the calibration AND it runs
    # on ASML software / models. Empty on current evidence (07c). model.cal_reach_S all (default) | none reads the same scenario rows
    # as F's levels (svc.<table>.reach_F.all / .none); a third level is refused. Read only when china.reach.tier_S is not empty, so an
    # empty S leaves the spec (and its tag) as before.
    tier_s = tuple(rc.get("tier_S", ()))
    s_tag = ()
    if tier_s:
        both = sorted(set(tier_s) & (set(rc.get("tier_F", ())) | set(rc.get("tier_O", ()))))
        if both:
            raise ValueError(f"china.reach.tier_S: {both} also in tier_F / tier_O")
        sname = m.get("cal_reach_S", "all")
        if sname not in REACH_S_LEVELS:
            raise ValueError(f"model.cal_reach_S: {sname!r} not in {REACH_S_LEVELS}")
        tier.update({s: (f"S:{sname}", p[f"svc.{table}.reach_F.{sname}"]) for s in tier_s})
        s_tag = (("S", sname, tier_s),)
    tier_ai = {s: (lv_ai if s in rc.get("tier_F", ()) and s not in rc.get("tier_O", ()) else v) for s, v in tier.items()}
    out = dict(
        held=frozenset(rc.get("held", ())),
        tier=tier,
        loop=lv[cpl],
        repair=p[f"svc.{table}.repair_down"],
        tag=("reach", lv["F"][0], lv["O"][0], cpl, tuple(sorted(rc.get("held", ())))) + ((("ai_yield", ay),) if lv_ai[0] != lv["F"][0] else ()) + s_tag,
    )
    out["ai"] = dict(out, tier=tier_ai, loop=lv_ai if cpl == "F" else lv[cpl])
    return out


CLOCK_TERMS = ("grow", "loop", "cover", "ageing")


def clock_terms(cfg):
    """model.cut_clock_terms (D-RS-FADE-06h item 4; read only under cut_clock lever): the k_cut terms on the lever's own clock, a
    list from CLOCK_TERMS or 'all' (default): the gate's grow, the coupling loop, the cover growth (service_local's lag and the
    reallocation service reach with it) and ageing_use's start."""
    t = cfg["model"].get("cut_clock_terms", "all")
    t = CLOCK_TERMS if t == "all" else tuple(t)
    bad = [x for x in t if x not in CLOCK_TERMS]
    if bad:
        raise ValueError(f"model.cut_clock_terms: {bad} not in {CLOCK_TERMS}")
    return t


def reach_for(rs, which, channel):
    """The reach spec a row reads: the AI subfleet's yield channels (not uptime) read rs['ai'] (cal_reach_F_ai_yield), else rs."""
    return rs if rs is None or which != "ai" or channel == "uptime" else rs["ai"]


def reach_rate(rs, sub, d, lp, slow, recal, cov_w):
    """A drift row's rate under model.fade_form reach (reach_spec): d = drift x grow (0 for a held row kept for its coupling share),
    lp = the row's coupling loop term (0 if none). A row in no tier keeps the continuous rule. Where the row's tier and the loop's tier
    are at the same level or reach value, or the row has no loop term, the continuous expression is evaluated with max(R, rc) in place of rc, so at
    both tiers none (R = 0, rc >= 0) the result is the continuous one bit for bit."""
    rc = recal * cov_w
    if sub not in rs["tier"]:
        return (d + lp) / slow * (1 - rc)
    (nr, Rr), (nl, Rl) = rs["tier"][sub], rs["loop"]
    if nr == nl or np.all(np.asarray(Rr) == np.asarray(Rl)) or (np.ndim(lp) == 0 and lp == 0.0):
        return (d + lp) / slow * (1 - np.maximum(Rr, rc))
    return (d * (1 - np.maximum(Rr, rc)) + lp * (1 - np.maximum(Rl, rc))) / slow


def reach_s_brick_guard(cfg, brick):
    """D-RS-FADE-07c item 1: cal_reach_S none means the fab loses ASML's remote / software support for the tier-S rows; a
    brick scenario (a remote disable) removes the same channel, so the two together would count it twice. Refused when tier S has rows
    (moot while S is empty)."""
    if (
        brick
        and cfg["model"].get("fade_form", "continuous") == "reach"
        and cfg["china"].get("reach", {}).get("tier_S")
        and cfg["model"].get("cal_reach_S", "all") == "none"
    ):
        raise ValueError(
            "model.cal_reach_S none in a brick scenario: the remote / software channel would be counted twice (D-RS-FADE-07c); use one or the other"
        )


def repair_items(p, cfg):
    """[(lever, item)] of china.reach.repair_parts (D-RS-FADE-07d item 4): the ASML-origin scanner parts whose legal cut is the litho
    parts clock svc.<table>.repair_down reads; each part's lever from the config (lever_name) or its row (<params>.lever)."""
    names = cfg["china"].get("reach", {}).get("repair_parts", ())
    out = []
    for pc in active(cfg)["china"]["parts"]:
        if pc["name"] in names:
            if pc.get("follow_vendors") or pc.get("follow_kr_sg"):
                raise ValueError(f"china.reach.repair_parts: {pc['name']} is split by vendor; name a part on one lever")
            out.append((pc["lever_name"] if "lever_name" in pc else p[pc.get("lever", f"{pc['params']}.lever")], f"part:{pc['name']}"))
    return out


def reach_repair(rs, clock):
    """The litho uptime factor of svc.<table>.repair_down under fade_form reach (D-RS-FADE-07d item 4; 07c item 4 timed it on the
    servicing window, wrongly): 1 - repair_down x the litho parts clock, from the step after the clock's first step (no elapsed parts-
    cut time at that step; 07c's onset rule). clock: the legal cut on china.reach.repair_parts (window x lever share x the share not
    already cut; leakage does not lift it: grey supply is slower than ASML's emergency logistics), by step, (T,) or (N, T). It
    multiplies the service multiplier of the tools the parts layer has up, so a tool already down for a missing part is never charged
    it too: the extra loss over the parts layer is repair_down x (1 - that layer's loss), at most repair_down. 1.0 when rs is None."""
    if rs is None or clock is None:
        return 1.0
    clock = np.asarray(clock, dtype=float)
    pos = clock > 0
    b = np.argmax(pos, axis=-1)[..., None]
    after = (np.arange(clock.shape[-1]) > b) & pos.any(axis=-1)[..., None]
    r = np.asarray(rs["repair"], dtype=float)
    r = r.reshape(r.shape + (1,) * (clock.ndim - r.ndim)) if r.ndim else r
    return 1 - r * np.where(after, clock, 0.0)


def drift_weight(p, cfg):
    """How the drift rows on one curved channel combine (block LB): the weight w = svc.drift_combine under
    model.drift_combine drawn (default); None under sum (variant drift_combine_sum, the rule before: the rows' D add)."""
    return p["svc.drift_combine"] if cfg["model"].get("drift_combine", "sum") == "drawn" else None


def combine_rows(p, cfg, ch, D, rows, w):
    """A curved channel's drift D in Q1's yield units from its rows' own (block LB):
    (1 - w) x D + w x D_rss. D is the rows' sum, the rule before: on the reference curve that combines their physical errors as an
    L-beta norm, (sum Delta_i^beta)^(1/beta). D_rss recovers each row's error Delta_i = D50_ref (D_i / ln2)^(1/beta_ref) and puts their
    root sum of squares back on the curve, ln2 (sqrt(sum Delta_i^2) / D50_ref)^beta_ref (D50 cancels): independent errors, the high
    end. Below beta_ref 2 (the linear overlay curve's central, some drawn betas) D_rss is the smaller of the two. The rows are added
    in their table order, the same in the batch code (bchina._groups)."""
    b = _curve(p, cfg, "ref", ch)[1]
    acc = 0.0
    for x in rows:
        acc = acc + (x / LN2) ** (2.0 / b)
    return (1 - w) * D + w * (LN2 * acc ** (b / 2.0))


def realloc_policy(p, c_A):
    """A scenario's reallocation policy (key `realloc`): intensity by channel, the floor on the rest's output, and whether
    the rest of China's fleet beyond the AI fabs gives anything. none: the even spread. mix: only the AI fabs' own other
    products make way. floor: everything, until the rest's output would fall below realloc.rest_floor of its baseline.
    full: everything. drawn: everything at the drawn intensity realloc.intensity."""
    name = c_A.get("realloc", "none")
    lam = {"none": 0.0, "mix": 1.0, "floor": 1.0, "full": 1.0, "drawn": p.get("realloc.intensity", 0.0)}[name]
    return dict(name=name, lam=lam, far=name not in ("none", "mix"), floor=p["realloc.rest_floor"] if name == "floor" else 0.0)


def _reached(lag, ramp, k, dt):
    """Share of a channel's reach open k quarters into the cut: nothing for `lag` quarters, then a straight line over `ramp`.
    The caller reads a channel's lag and ramp as it reads its reach: the group's row, then the chain's, then the common one
    (FIX-008: the etch group's own lag for whole tools, realloc.tools.lag_q.etch, was never read)."""
    return float(np.clip((k + dt - lag) / max(ramp, dt), 0.0, 1.0)) if k >= 0 else 0.0


def _pipeline(x, fill, steps, share=1.0):
    """import_qual pipeline: imports by step (`x`) as they join the working fleet `steps` steps later; the first `steps` steps take
    the imports already in the pipeline at t=0, at the rate `fill`. With 0 steps, `x` itself. `share` (import_qual_scope ai, phase 8
    Q5): only that share of the imports goes through the pipeline, the rest is productive on arrival; 1 is every import."""
    if steps <= 0:
        return x
    k = min(steps, len(x))
    lagged_x = np.concatenate((np.full(k, fill), x[: len(x) - k]))
    return lagged_x if share == 1.0 else (1 - share) * np.asarray(x, dtype=float) + share * lagged_x


# import_backlog once (FIX-046): the backlog the pipeline releases is never more than this share of the acquired fleet (a guard on the
# ranges' joint corners, where lag x import rate would reach the whole fleet; the sampled draws stay well below it).
BACKLOG_CAP = 0.9


def import_backlog(n_acq, fill, steps, share, n, dt):
    """import_backlog once (FIX-046): the working fleet at t=0 and the pipeline's t=0 rate. <group>.N_W0 (`n_acq`) is the fleet acquired
    by t=0, which includes the imports still in the qualification pipeline; the pipeline releases them over its first min(steps, n)
    steps at `fill` a quarter on the share `share` of imports it applies to (_pipeline), so they are N_W0's, not additional: the working
    fleet at t=0 is N_W0 less that backlog, and each tool enters production once. Where the backlog would pass BACKLOG_CAP x N_W0 the
    release rate is scaled down to it (the identity holds on the scaled rate). Returns (working fleet, fill)."""
    backlog = share * fill * dt * min(steps, n)
    cap = BACKLOG_CAP * n_acq
    if backlog > cap:
        fill = fill * (cap / backlog)
        backlog = cap
    return n_acq - backlog, fill


def fleet_growth(n0, m, a_q, tau_d_rel, dt):
    """growth_basis total (FIX-050): the baseline fleet's capacity by step relative to t=0, as the run builds it with no cut: the working
    fleet n0, plus the Western tools joining it (`m`, the imports through the qualification pipeline) and the domestic tools qualified
    (`a_q`) at tau_D_rel of a Western tool's throughput, each summed up to the step before (a step's arrivals count from the next). The
    model retires no tools (a tool is down only while a part is missing), so nothing is taken off."""
    return 1.0 + lagged((np.cumsum(m) + tau_d_rel * np.cumsum(a_q)) * dt, 1) / n0


def per_tool_gain(total, fleet, floor=True):
    """growth_basis total (FIX-050): the per-tool gain that makes the baseline's capacity follow the chain's total path (`total`) on
    the baseline fleet's own growth (`fleet`). floor (default; every chain whose tools are not built to the path, and the HBM groups
    under hbm_import_flat): floored at 1, so where the fleet alone outgrows the path a tool keeps its t=0 throughput (the capacity then
    follows the fleet) rather than losing throughput nothing says it loses. Not floored (the HBM groups under hbm_import_pace buildout,
    FX17; D277): the fleet is built to the drawn path itself, and <group>.build_rel above 1 means more tools per unit
    of wafer starts (taller HBM stacks need more TSV and bonding steps per wafer), not more wafers, so the line's capacity stays on its
    drawn path G(t) whatever build_rel is; a gain below 1 is the extra tools a wafer needs."""
    return np.maximum(1.0, total / fleet) if floor else total / fleet


def ai_import_share(p, name, chain, cfg_model):
    """import_qual_scope (flag, phase 8; Q5): the share of a group's new Western imports that goes to the AI subfleet,
    the share Q3's qualification lag applies to. ai (default): fleet.<group or chain>.ai_inflow_share under ai_inflow own where the
    chain has the row (logic: scanners, tracks, etch), else the group's AI-fab share fleet.<group or chain>.ai_fab_share, which is
    what the AI fabs take of new imports under ai_inflow fleet (the HBM chain, which has no inflow row). all (variant import_qual_all):
    1, every import (phase 7). A chain with neither row (a backtest's own config) keeps 1."""
    if (cfg_model or {}).get("import_qual_scope", "all") != "ai":
        return 1.0
    get = lambda key: p.get(f"fleet.{name}.{key}", p.get(f"fleet.{chain}.{key}"))
    if (cfg_model or {}).get("ai_inflow", "fleet") == "own" and get("ai_inflow_share") is not None:
        return float(get("ai_inflow_share"))
    return 1.0 if get("ai_fab_share") is None else float(get("ai_fab_share"))


def import_pace(p, cfg_model, g, lg, n_acq, get):
    """A group's baseline Western imports a quarter at t=0 (m0). An absolute <group>.M0 row where there is one (litho). import_rate
    (flag, block GR; D212): own (default), a group with an own-rate row <group>.rate_q (imports a quarter over the fleet
    acquired by t=0, read from China's customs counts: etch, CU1) imports rate_q x <group>.N_W0, its pace decoupled from
    lithography's; relative (variant import_rate_relative, the rule before), and every group without such a row (the HBM groups and
    track, which no customs line reaches): M0_rel x litho.M0 / litho.N_W0 x <group>.N_W0, the group's rate relative to lithography's.
    `get` reads a group row with its default (china._get). A config without the key (the backtests) keeps relative."""
    if f"{g}.M0" in p:
        return p[f"{g}.M0"]
    if (cfg_model or {}).get("import_rate", "relative") == "own" and f"{g}.rate_q" in p:
        return p[f"{g}.rate_q"] * n_acq
    return get("M0_rel") * p[f"{lg}.M0"] / p[f"{lg}.N_W0"] * n_acq


def buildout_on(p, cfg_model, gc, g) -> bool:
    """model.hbm_import_pace (flag, block HIP): whether a group's baseline Western
    imports follow the HBM line's build-out. buildout (default): every group of the HBM chain with the relative import rule (no
    absolute <group>.M0), domestic deliveries relative to its imports (<group>.A_rel_start) and a capacity path to follow (the chain's
    `growth` rows, read under model.baseline_growth chain or true). flat (variant hbm_import_flat, the rule before; also a config
    without the key, the backtests, or a run without the chain's growth path): none, import_pace's flat m0 = M0_rel x lithography's
    rate x N_W0."""
    m = cfg_model or {}
    return (
        m.get("hbm_import_pace", "flat") == "buildout"
        and gc.get("chain") == "hbm"
        and f"{g}.M0" not in p
        and f"{g}.A_rel_start" in p
        and "growth" in gc
        and m.get("baseline_growth") in (True, "chain")
    )


def buildout_pace(p, get, n_acq, adds, a_rel, a_rel0, pipe_q):
    """model.hbm_import_pace buildout: a group's baseline Western imports a quarter, by step. One draw for the line: the build-out
    follows the chain's drawn capacity path (<chain>.growth_q, _grown: hbm.growth_q to conv.growth_break_yr, then its late share
    under growth_phase two). `adds` is that path's increment a quarter over its t=0 level, (G(t + 1) - G(t)) / dt; the group's fleet
    adds <group>.build_rel x adds x its working fleet at t=0 a quarter, Western and domestic tools together, so at build_rel 1 the
    fleet built with no lag at full throughput is the path itself (fleet_growth gives 1 + build_rel x (G(t) - 1)) and the per-tool
    gain is the residual: the domestic tools' lower throughput (tau_D_rel) and the qualification lags; the fleet outgrows the path
    only where build_rel is above 1 (more tools per wafer), and the capacity does not (per_tool_gain unfloored here, FX17).
    The record behind it: hbm.growth_q is CXMT's HBM wafer path (SemiAnalysis 30 -> 55 -> 100 kwspm
    over 2027-28, 0.16 a quarter compound; c7-hbmgrowth-001/003, Q7-A-094), which as additions is 0.21 (2027) to 0.29 (2027-28) of
    the end-2026 level a quarter (RHBX-007; CGS 0.28, MS 0.38), and Epoch's tenfold by 2030 (RAIU-G14's page) is the same 0.155
    compound to 2030, so the additions keep rising with the path after 2028 until its break. Western imports are the share
    1 / (1 + a_rel) of the additions, a_rel the group's domestic deliveries over its imports by step (ramp(A_rel_start, A_rel_end) x
    A_scale, as _groups reads it; `a_rel0` its value at t=0), so a rising domestic share displaces imports rather than adding to
    them. <group>.M0_rel is not read, and model.pullforward does not apply (its share is of the 2026 customs pace).
    The working fleet at t=0 is <group>.N_W0 (`n_acq`, acquired by t=0) less the imports still in the qualification pipeline
    (import_backlog: `pipe_q` quarters of the t=0 import rate, the AI share x the lag's quarters; 0 without the pipeline or under
    import_backlog twice), which are the build-out's own: n0 = N_W0 / (1 + pipe_q x rate(0) / (1 + a_rel0)), so import_backlog on the
    t=0 rate returns this n0 (FIX-046's identity). The backlog's share of N_W0 is x / (1 + x), x = pipe_q x rate(0) / (1 + a_rel0);
    where it would pass BACKLOG_CAP (x above 9, beyond the ranges' joint corner: at most 3.96 there) the working fleet is held at
    (1 - BACKLOG_CAP) x N_W0, the n0 import_backlog's cap returns, so the imports are sized on the fleet the run starts with in
    every case (FX15). Scalar or per draw: `adds` and `a_rel` by step, (T,) or (N, T); the rest numbers or (N, 1) columns."""
    rate = get("build_rel") * adds
    rate0 = rate[..., :1] if np.ndim(rate) > 1 else rate[0]
    n_work = np.maximum(n_acq / (1.0 + pipe_q * rate0 / (1.0 + a_rel0)), (1.0 - BACKLOG_CAP) * n_acq)
    return rate * n_work / (1.0 + a_rel)


def hbm_beta_read(cfg_model, gc) -> bool:
    """model.hbm_beta (flag, block HBC; block PRT's mechanism finding 1): whether a group's kappa reads the logic
    shortfall. _chain_output divides every group's capacity by kappa0 x (1 + beta x down), `down` the LOGIC litho group's shortfall
    (the share of SMIC-class immersion scanners down, or how far their throughput falls short of the need): for the logic chain's
    process tools (etch, track) the line's own coupling, rework passes and line imbalance while its scanners are down. none (default):
    the HBM groups (chain hbm: TSV etch, deposition, bonding, thinning, metrology, on CXMT's and the packagers' lines) do not read it,
    beta x down = 0, since no record ties their throughput to the logic scanners; their <group>.beta rows are unread
    (unread_rows in model/core.py). logic (variant hbm_beta_logic, the rule before; also a config without the key, the backtests): every group
    reads it."""
    return gc.get("chain") != "hbm" or (cfg_model or {}).get("hbm_beta", "logic") == "logic"


def dom_pace_on(p, cfg_model, pre) -> bool:
    """model.rf_ramp (flag, block RFP): whether a part's domestic share of its
    replacements is drawn as a pace. pace (default): every part with a <part>.dom_pace row (etch.rf_gen: the only part whose record
    measures a pace); the other parts keep the endpoint ramp. endpoints (variant rf_ramp_endpoints, the rule before; also a config
    without the key, the backtests): no part, core.ramp(year, dom_start_yr, dom_end_yr, dom_share0, dom_share_end) for all."""
    return (cfg_model or {}).get("rf_ramp", "endpoints") == "pace" and f"{pre}.dom_pace" in p


def dom_pace_share(year, start, share0, share_end, pace):
    """model.rf_ramp pace: a part's domestic share of its replacements by step. dom_share0 until dom_start_yr, then moving toward
    dom_share_end (a ceiling: what can be qualified on Western chambers; a floor where a draw puts it below dom_share0) at dom_pace
    share points a year, and held there; dom_end_yr is not read (it is where the two meet, (dom_share_end - dom_share0) / dom_pace
    years after the start). The pre-cut pace: the faster response to a cut stays in <part>.alpha / delta_q. Scalar or per draw: `year`
    (T,), the rest numbers or (N, 1) columns."""
    gap = share_end - share0
    return share0 + np.sign(gap) * np.minimum(np.abs(gap), pace * np.maximum(0.0, np.asarray(year) - start))


def surge_multiple(p, cfg, kind):
    """The surge's multiple of the baseline pace for tools or parts (model.surge). Tools: min(surge.multiple, surge.delivery_cap).
    Parts, surge_parts (D-HC-49): own (default), surge.parts.multiple (the record shows no broad pre-control jump in parts, B18-016,
    RSC-021); tool (variant surge_parts_tool, the rule before): the tools' multiple."""
    tool = min(p["surge.multiple"], p["surge.delivery_cap"])
    if kind == "part" and cfg["model"].get("surge_parts", "tool") == "own":
        return p["surge.parts.multiple"]
    return tool


def surge_share(lost, m0, cfg):
    """The share of a group's (or part's) imports the cut removes, which is what China buys ahead of (model.surge_scope, D-HC-49):
    cut (default), the largest share of the baseline pace the cut takes at any step, in [0, 1] (a cut on one vendor's share of a group,
    or a partial lever, buys ahead only that share); all (variant surge_scope_all, the rule before): 1, the group's whole pace."""
    if cfg["model"].get("surge_scope", "all") == "all":
        return 1.0
    return float(np.clip(np.max(np.asarray(lost) / np.maximum(np.asarray(m0), 1e-300)), 0.0, 1.0))


def surge_at(lost, first, p, cfg, grid):
    """(step, window in quarters) of a group's or part's surge (model.surge_window, D-HC-49). us_rule (default): at the US cut, the
    window t.us_rule (enactment to the (c)(1) US rules in effect; the same interval surge.window_q stood for, now drawn once: block
    STK finding 1); cut (variant surge_window_cut, the rule before): at the US cut, surge.window_q; group (variant surge_window_group):
    at the group's own first cut (the first step with a loss), t.us_rule plus the quarters from the US cut to that step. group has no
    bound on an allied-only group's window, and the one dated allied window on record (the Dutch window of 2023) shows no machine surge
    (STK finding 2), so it is a variant."""
    how = cfg["model"].get("surge_window", "cut")
    if how == "cut":
        return first, p["surge.window_q"]
    if how == "us_rule":
        return first, p["t.us_rule"]
    at = max(int(np.argmax(np.asarray(lost) > 0)), first)
    return at, p["t.us_rule"] + (at - first) * grid.dt_q


def _groups(p, cfg, grid, cut, new=lambda chain, lever, kind: 1.0, c_A=None, first=0, lever_start=None, legal=None):
    """Per-group constants and tool flows. `cut(lever)` is the cut fraction by step; `new` is the share of it not already
    in force (china_pre_cut). `legal(lever, item)` is the legal cut on a part (china.simulate always passes it): under fade_form
    reach it builds the litho parts clock of svc.<table>.repair_down; legal None means no parts clock and no repair_down, for
    direct test callers only (D-RS-FADE-SW-01b; tests/test_fade_reach.py checks every engine caller passes it)."""
    quarters = np.arange(grid.n) * grid.dt_q
    lg = cfg["china"]["litho_group"]
    out = {}
    reach_s_brick_guard(cfg, (c_A or {}).get("brick"))  # D-RS-FADE-07c: cal_reach_S none and brick never together (tier S not empty)
    for name, gc in cfg["china"]["groups"].items():
        g = gc.get("params", name)  # a group may borrow another group's rows
        get = lambda key: _get(p, g, key, "group")  # noqa: B023
        # hbm_backend_pre_cut (flag, phase 7; research/Q7/model_handoff.md section 0.2, current controls). chain (default, the handoff's
        # case (b), consistent with its hbm.pre_cut.US): <chain>.pre_cut.<lever> on every group of the chain. none (case (a): no US
        # content, no knowledge): the groups in china.uncut_today (bonders, thinners) have no share already cut today.
        new_g = (
            (lambda chain, lever, kind: 1.0)
            if cfg["model"].get("hbm_backend_pre_cut", "chain") == "none" and name in cfg["china"].get("uncut_today", ())
            else new
        )
        n_acq = p[f"{g}.N_W0"]  # the fleet acquired by t=0 (litho.N_W0's note: 'acquired' is not installed)
        # Per-tool throughput is derived so that capacity at t=0 = headroom * cap0.
        unit = p["conv.cap0"] * (p["conv.d"] * p["conv.y_L"] * p["conv.h"] / p["conv.y_H"] if gc["chain"] == "hbm" else 1.0)
        headroom = get("headroom") * headroom_scale(p, cfg, gc)  # model.hbm_headroom (block HB, D231; core.headroom_scale)
        if "slack" in gc and cfg["model"].get("scanner_slack", True):  # phase 6 (decision 6): scanner slack over the binding need (SMIC backtest)
            headroom = headroom * p[gc["slack"]]
        # import_qual (flag, phase 7; Q3-P39, research/Q3/model_handoff.md section 4 point 3). pipeline: an imported Western tool joins
        # the working fleet fleet.import_qual_lag_q quarters (whole steps) after it arrives, installed and qualified (2.5-28 months on
        # the record): the group's arrivals are its imports of that many steps earlier, cut or not, and before that the imports already
        # in the pipeline at t=0, at the t=0 rate. A constant import rate arrives at the same rate, so the baseline changes only where
        # imports change with time (pullforward; the HBM groups' build-out, hbm_import_pace). The domestic response still follows the
        # imports lost. arrival: productive on arrival.
        qual = grid.steps(p["fleet.import_qual_lag_q"]) if cfg["model"].get("import_qual", "arrival") == "pipeline" else 0
        # import_qual_scope (flag, phase 8; Q5): ai (default), the lag applies to the AI subfleet's share of the group's
        # imports only (ai_import_share), the rest of China's fleet takes its imports on arrival; all (variant import_qual_all): every import.
        q_share = ai_import_share(p, name, gc["chain"], cfg["model"]) if qual else 1.0
        # hbm_import_pace (flag, block HIP; buildout_on, buildout_pace): buildout (default), an HBM group's imports by step follow the
        # HBM line's build-out, the Western share of its additions over the working fleet at t=0; flat (variant hbm_import_flat, the
        # rule before): import_pace, flat.
        buildout = buildout_on(p, cfg["model"], gc, g)
        if buildout:
            a_rel = ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"]) * get("A_scale")
            pipe_q = q_share * grid.dt_q * min(qual, grid.n) if qual and cfg["model"].get("import_backlog", "once") == "once" else 0.0
            G = lambda q: _grown(p, cfg, grid, p[f"{gc['growth']}.growth_q"], q)  # noqa: E731, B023
            m0 = buildout_pace(p, get, n_acq, (G(quarters + grid.dt_q) - G(quarters)) / grid.dt_q, a_rel, a_rel[0], pipe_q)
        else:
            m0 = np.full(grid.n, import_pace(p, cfg["model"], g, lg, n_acq, get))
        # pullforward (flag, phase 4): the share import.pullforward_share of today's import pace is buying ahead of controls and
        # runs off over import.pullforward_decay_q quarters, cut or no cut (0: ordering continues at the current pace, as CTS assumes).
        # Not on a build-out pace (hbm_import_pace buildout): that is the record's capacity additions for 2027-28, not the 2026
        # customs pace the share is measured on.
        if cfg["model"].get("pullforward") and not buildout:
            m0 = m0 * (1 - p["import.pullforward_share"] * np.clip(quarters / max(p["import.pullforward_decay_q"], grid.dt_q), 0.0, 1.0))
        # import_backlog (flag, phase 8b, FIX-046). once (default): the imports already in the pipeline at t=0, which it releases over its
        # first steps at the t=0 rate (`fill`), are part of <group>.N_W0 (acquired by t=0), so the working fleet at t=0 (n0) is N_W0 less
        # that backlog (import_backlog), and each tool enters production once. twice (variant fix046_old, the rule before): the working
        # fleet is N_W0 and the backlog joins it on top. n0 is the working fleet everywhere below: the per-tool throughput (capacity at t=0
        # is calibrated on the tools working at t=0), the vendors' fleets (service_vendors share), and in _parts the slots, pools and age
        # bins of the parts. Without the pipeline (import_qual arrival) the two are the same.
        n0, fill = n_acq, m0[0]
        if qual and cfg["model"].get("import_backlog", "once") == "once":
            n0, fill = import_backlog(n_acq, fill, qual, q_share, grid.n, grid.dt_q)
        tau_w = headroom * unit * get("kappa0") / n0
        if f"{g}.A_start" in p:  # domestic deliveries: absolute, or relative to baseline imports
            a0 = ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_start"], p[f"{g}.A_end"])
        else:
            a0 = m0 * ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"])
        a0 = a0 * get("A_scale")
        # baseline_growth (flag): a chain with a `growth` prefix grows by <prefix>.growth_q a quarter, the same under a cut; 0 changes
        # nothing. growth_basis (flag, FIX-050): total (default), the row is the chain's total capacity growth (hbm.growth_q: CXMT's HBM
        # wafer starts, Q7-A-094), so the per-tool gain is that path over the baseline fleet's own growth (per_tool_gain), never below 1
        # except on a build-out pace (hbm_import_pace buildout, FX17; D277): there build_rel above 1 is more tools per wafer, not more
        # wafers, so the gain is not floored and the capacity is the drawn path whatever build_rel is;
        # per_tool (variant growth_per_tool, the rule before): the path is a per-tool gain on top of the fleet's growth.
        gain = np.ones(grid.n)
        if cfg["model"].get("baseline_growth") in (True, "chain") and "growth" in gc:
            gain = _grown(p, cfg, grid, p[f"{gc['growth']}.growth_q"], quarters)
            if cfg["model"].get("growth_basis", "total") == "total":
                fleet = fleet_growth(n0, _pipeline(m0, fill, qual, q_share), lagged(a0, grid.steps(get("qual_lag_q"))), get("tau_D_rel"), grid.dt_q)
                gain = per_tool_gain(gain, fleet, floor=not buildout)
        # dom_n0 (flag, D339): the domestic share d of t=0 capacity starts in vintage D. tau_w and fleet_growth above are on the whole
        # (capacity-equivalent) fleet and stay as they were; from here n0 is the Western fleet, (1 - d) n0, which the service fade, the
        # vendors' fleets and the parts' slots and pools read; n0_D = d n0 / tau_D_rel domestic tools join N["D"] at t=0.
        d_n0 = dom_n0_share(p, cfg, g)
        n0_D = 0.0
        if cfg["model"].get("dom_n0", "none") == "share":
            n0_D, n0 = d_n0 * n0 / get("tau_D_rel"), (1.0 - d_n0) * n0
        tool_lever, ch = gc.get("tool_lever", p[f"{g}.tool_lever"]), gc["chain"]
        lost = m0 * cut(tool_lever, f"tool:{name}") * new_g(ch, tool_lever, "tool")  # (M_g0 - M_g)(t)
        # tool_vendors share (flag): a lever stops only its vendors' share of the group's tool imports; the lost shares add up.
        # The vendors not cut sell their baseline volume: they do not expand to take the lost orders.
        split = vendors(p, cfg, name)
        if split:
            lost = m0 * sum(share * cut(lever, f"tool:{name}:{lever}") * new_g(ch, lever, "tool") for lever, share in split.items())
            m_by = {
                lever: m0 * share * (1 - cut(lever, f"tool:{name}:{lever}") * new_g(ch, lever, "tool")) for lever, share in split.items()
            }  # imports by vendor
        # surge (flag, phase 4; on by default from D-HC-49): between passage and the cut China orders ahead: the tools
        # of the window at min(surge.multiple, surge.delivery_cap) times the baseline pace, less the baseline's own, arrive as the cut
        # begins. The window and where it lands: surge_at (model.surge_window).
        surge = 0.0
        if cfg["model"].get("surge") and np.any(lost > 0):
            at, window = surge_at(lost, first, p, cfg, grid)
            surge = (surge_multiple(p, cfg, "tool") - 1.0) * window * surge_share(lost, m0, cfg)
            lost = lost.copy()
            lost[max(at - 1, 0)] -= surge * m0[at] / grid.dt_q  # not a response-triggering loss: taken off after the response below
        # brick (a scenario key, phase 4; see below): a bricked fleet can be torn down, which speeds domestic tools and parts.
        bricked = bool((c_A or {}).get("brick")) and bool(gc.get("brick")) and p["brick.u"] < p["brick.possible"]
        teardown = None
        if bricked:
            open_ = 1.0 - p["brick.teardown.already_captured"]
            teardown = (1.0 + (p["brick.teardown.rate_mult"] - 1.0) * open_, p["brick.teardown.lag_cut_q"] * open_)
        # teardown (flag; lithowar Part 1). brick (default, the rule before): teardown only in a brick
        # scenario. denial (variant): also in a fade scenario, on the groups a brick would lock (scanners): a fleet whose OEM service is
        # cut can be opened up, so the gain is scaled by k, the most of the group's service cut over the horizon (0 to 1).
        if teardown is None and cfg["model"].get("teardown", "brick") == "denial" and gc.get("brick"):
            k = float(np.clip(np.max(cut(tool_lever, f"tool:{name}", "service")), 0.0, 1.0))
            if k > 0:
                open_ = (1.0 - p["brick.teardown.already_captured"]) * k
                teardown = (1.0 + (p["brick.teardown.rate_mult"] - 1.0) * open_, p["brick.teardown.lag_cut_q"] * open_)
        a_tool, d_tool = p[f"{g}.alpha_tool"], p[f"{g}.delta_tool_q"]
        if teardown:
            a_tool, d_tool = min(1.0, a_tool * teardown[0]), max(0.0, d_tool - teardown[1])
        deliveries = a0 + a_tool * lagged(np.maximum(lost, 0.0), grid.steps(d_tool))
        # FIX-103 (D351): the makers' subsystem cut is the new part of a lever's cut only (china_pre_cut: new_g, as every other part)
        deliveries = deliveries * dom_kit(
            p,
            cfg,
            g,
            lambda L: cut(L, f"part:dom_{name}:{L}", "part") * new_g(ch, L, "part"),  # noqa: B023
            quarters,
            first * grid.dt_q,
            lever_start,
        )
        # foreign_fix (flag, phase 4): the import-year profile of the Chinese-owned fleet (<vintage>_cn rows), in place of customs
        # weights that include the foreign-owned fabs, which S. 4281 exempts and litho.N_W0 already leaves out.
        vint = gc["vintage"] + ("_cn" if cfg["model"].get("foreign_fix") and any(k.startswith(f"{gc['vintage']}_cn.vintage.") for k in p) else "")
        years = sorted(
            y for k in p if k.startswith(f"{vint}.vintage.") if (y := int(k.rsplit(".", 1)[1])) + 0.5 <= grid.year[0]
        )  # tools already imported at t=0
        # service_mode decay (awaiting sign-off): Western tools lose throughput once OEM service is cut,
        # approaching a loss of service_loss with time constant service_tau_q.
        fade = np.ones(grid.n)
        # service_scope (flag; service_cover): fleet, facility (the share <group>.covered_share at facilities the bill's servicing rule
        # reaches; the fleet is one pool, so the loss is pro rata) or facility_named (as facility, groups `countrywide` fleet-wide).
        covered = service_cover(p, cfg, g, gc)
        # china_pre_cut (flag): a cut withdraws service only from the covered tools that still have it. The tools already without
        # that lever's service under controls in force are at covered facilities, so `rest` of the covered share is left to cut.
        rest = lambda lever, covered=covered, ch=ch, new=new_g: max(0.0, 1.0 - (1.0 - new(ch, lever, "service")) / covered) if covered > 0 else 1.0
        # fleet_split (flag, phase 4): the group is an AI subfleet and the rest (fleet_shares). The tools already without a lever's
        # service sit at the fabs under today's controls, which are mostly the AI fabs: the share fleet.pre_cut_conc of them is
        # put there first (0: spread evenly, the rule before), so a new denial reaches less of the AI subfleet and more of the rest.
        split_on = bool(cfg["model"].get("fleet_split"))
        sp = fleet_shares(p, grid, name, ch, cfg["model"]) if split_on else None
        if split_on and (h_near := near_cxmt_share(p, cfg, ch)) is not None:  # near_split (block TIDY): CXMT's DRAM out of the pool
            sp = dict(sp, near=sp["near"] * (1.0 - h_near), near_svc=sp["near"])  # FX11 (AR11 #1): the service channel keeps the whole pool
            # near_need (flag, FIX-086, D301). logic (default): the AI subfleet the reallocation fills is CXMT-free too, s x (1 - h), the
            # base its near donors are on; pool (variant near_need_pool, the rule before): the need on the whole s
            if cfg["model"].get("near_need", "pool") == "logic":
                sp["s_ai"] = np.clip(sp["s"] * (1.0 - h_near), 1e-6, None)  # floored as s is (fleet_shares)
        pol = realloc_policy(p, c_A or {}) if split_on else None
        svc_cover = split_cover(covered, sp["s"][0]) if split_on else {"ai": covered, "rest": covered, "fleet": covered}  # FIX-081

        def rest_of(lever, which, svc_cover=svc_cover, ch=ch, new=new_g):
            if not split_on:  # noqa: B023
                return rest(lever)  # noqa: B023
            pre = 1.0 - new(ch, lever, "service")
            pre_ai = min(1.0, pre * (1 - p["fleet.pre_cut_conc"]) + p["fleet.pre_cut_conc"] * min(1.0, pre / sp["fab"][0]))  # noqa: B023
            # pre_cut_ai (flag, block MT2). row: the AI subfleet's own share already denied the lever's service,
            # <chain>.pre_cut_ai.<lever> (the AI subfleet is at advanced-node fabs, the facilities the rules in force name), where the
            # row exists; the rest follows from the fleet's share as before. conc (default, the rule before): fleet.pre_cut_conc.
            pre_ai = pre_cut_ai(p, cfg, ch, lever, pre_ai)  # noqa: B023
            pre_x = pre_ai if which == "ai" else float(np.clip((pre - sp["s"][0] * pre_ai) / (1 - sp["s"][0]), 0.0, 1.0))  # noqa: B023
            return max(0.0, 1.0 - pre_x / svc_cover[which]) if svc_cover[which] > 0 else 1.0

        svc = {"ai": np.ones(grid.n), "rest": np.ones(grid.n)}
        svc_un = None  # D-RS-COV239-01 (2b): a moved (unserviced) tool's multiplier on the AI lines; None: the AI subfleet's own
        brick = np.ones(grid.n)
        if cfg["model"].get("service_mode") == "decay":
            comps = [(cut(tool_lever, f"tool:{name}", "service"), tool_lever)]
            # service_vendors share (flag): a group with `service_levers` (lever -> share of its Western tools from that
            # lever's vendors) loses service only on the tools whose vendor's government joins.
            if cfg["model"].get("service_vendors", "lever") == "share" and "service_levers" in gc:
                comps = [(_fleet_share(p, share) * cut(lever, f"tool:{name}", "service"), lever) for lever, share in gc["service_levers"].items()]
            # tool_vendors (flag): the same split as the imports, weighted by each vendor's share of the Western fleet as it
            # evolves (tools still bought from a vendor that has not joined keep their service).
            if split and cfg["model"].get("service_vendors", "lever") == "share":
                # import_qual pipeline: the vendors' tools join the working fleet as the group's do (below)
                fleet = {
                    lever: n0 * share + lagged(np.cumsum(_pipeline(m_by[lever], fill * share, qual, q_share)) * grid.dt_q, 1) for lever, share in split.items()
                }
                other = max(0.0, 1.0 - sum(split.values()))  # vendors on no lever (phase 6, B21): never cut, in the denominator
                whole = sum(fleet.values()) + other * (n0 + lagged(np.cumsum(_pipeline(m0, fill, qual, q_share)) * grid.dt_q, 1))
                comps = [(fleet[lever] / whole * cut(lever, f"tool:{name}:{lever}", "service"), lever) for lever in split]
            # service_fade subsystems (flag, phase 4; A0c): the fade is built from the tool's subsystems (china.subsystems in the
            # config: name and channel, uptime or yield). Each drifts by svc.<table>.<sub>.drift_q of its contribution a quarter with
            # no OEM service; Chinese servicers correct the share recal of that on the tools they cover; a yield subsystem drifts
            # node_x times slower at the rest's mature nodes than at the AI subfleet's (the table is written for multipatterning
            # nodes). Tool output is uptime x yield, the product over subsystems. single: one multiplier heading for service_loss.
            table = gc.get("subsystems") if cfg["model"].get("service_fade", "single") == "subsystems" else None
            if isinstance(table, dict):  # phase 6: the table by model.scanner_table (q1 | b13b)
                table = table[cfg["model"].get("scanner_table", "q1")]
            k_cut = (np.arange(grid.n) - first) * grid.dt_q  # quarters since the cuts began
            if table:
                # Chinese service capacity: the share of tools domestic and third-party servicers cover, growing with time since
                # the cut; service_local (flag; A0b.4) adds the OEMs' locally hired field staff who stay on, after a lag.
                def covers(k_cut, gc=gc, table=table, split_on=split_on, pol=pol, sp=sp):
                    """The recalibration coverage (ai, rest) on a clock k_cut (model.cut_clock, D-RS-FADE-06f)."""
                    cv = f"service.{gc.get('cover', table)}"
                    cover = np.minimum(p[f"{cv}.cover"] + p[f"{cv}.cover_growth_q"] * np.maximum(k_cut, 0.0), max(p[f"{cv}.cover_max"], p[f"{cv}.cover"]))
                    dom = np.clip(cover, 0.0, 1.0)  # the Chinese and third-party cover, before the OEMs' local staff (D-RS-COV239-01 (3))
                    if cfg["model"].get("service_local"):
                        cover = cover + p["service.local_cover"] * (k_cut >= p["service.local_lag_q"])
                    cover = np.clip(cover, 0.0, 1.0)
                    cov = {"ai": cover, "rest": cover}
                    if split_on and pol["lam"] > 0:  # reallocation, service channel: the rest's servicers are sent to the AI subfleet
                        # FX11 (AR11 #1): servicers are not firm-specific (an OEM's staff on CXMT's scanners can
                        # service SMIC's), so under mix the service channel's donors are the whole near pool, near_split or not; the near
                        # split takes CXMT's share out of the tools moved only (the mix channel and the idle pool)
                        donors = (1 - sp["s"]) if pol["far"] else sp.get("near_svc", sp["near"])
                        open_ = (
                            np.array([_reached(p["realloc.service.lag_q"], p["realloc.service.ramp_q"], k, grid.dt_q) for k in k_cut])
                            * pol["lam"]
                            * p["realloc.service.reach"]
                        )
                        if pol["far"] and cfg["model"].get("service_local") and realloc_coverage_lost(cfg):
                            # D-RS-COV239-01 (3): OEM servicers are not redeployed between fabs (servicing follows the licensed
                            # facility): the OEMs' local staff's share of the cover moves from the near pool (lines at the same AI fabs)
                            # only; the Chinese and third-party cover from the whole rest, as before
                            oem = cover - np.minimum(dom, cover)
                            want = np.minimum(1.0, cover + open_ * ((cover - oem) * donors + oem * sp.get("near_svc", sp["near"])) / sp["s"])
                        else:
                            want = np.minimum(1.0, cover * (1 + open_ * donors / sp["s"]))
                        if pol["floor"] > 0:
                            want = np.minimum(want, cover + (1 - pol["floor"]) * cover * (1 - sp["s"]) / sp["s"])
                        cov = {"ai": want, "rest": np.maximum(0.0, (cover * (1 - sp["s"]) - (want - cover) * sp["s"]) / (1 - sp["s"]))}
                    return cov

                cov = covers(k_cut)
                # scanner_gate (flag, phase 5; Q1/B13c): fails puts the scanner in the state where the set-up calibration after a major
                # interruption cannot be redone without ASML's reference wafers (W1-130, W1-212, grade A for the mechanism; nothing
                # bounds how likely it is): china.gate.no_recal rows get no Chinese correction, and the rows coupled to the gate
                # (china.gate.coupled) drift faster with time, by svc.gate.coupling_q a quarter. holds (default): routine loops keep running.
                gate = (
                    cfg["china"].get("gate", {})
                    if cfg["model"].get("scanner_gate", "holds") == "fails" and table == cfg["china"].get("gate", {}).get("table")
                    else {}
                )
                # Phase 6. A table entry is [subsystem, channel] or [subsystem, channel, alias]: the alias (table.subsystem) holds the
                # row's Chinese correction (recal) and node_x, so Q1's finer scanner rows share B13b's (Q1: 'net applies B13b's central
                # china_recal per row'). Channels: uptime; yield (process tools); overlay, focus and cd (scanners; `split` is the share
                # svc.<table>.overlay_share on overlay and the rest on focus).
                # setup_mode event (R3): the set-up rows named in china.setup lose lambda x per-event loss x p a quarter (yield: the
                # share of yield-value lost per event not restored; uptime: the extra hours over the hours in a quarter). p, the chance
                # a set-up is not restored without ASML, replaces the row's Chinese correction and is a slice (model.setup_p), never drawn.
                # recal: the static row as drawn, corrected like the others.
                cs = cfg["china"].get("setup", {})
                ev = {}
                if cfg["model"].get("setup_mode", "recal") == "event" and table == cs.get("table"):
                    pv, lam = p[f"svc.{table}.setup.p_{cfg['model'].get('setup_p', 'central')}"], p[f"svc.{table}.setup.lambda_q"]
                    ev = {
                        cs["yield"]: lam * setup_yield_rate(p, cfg, table, pv),
                        cs["uptime"]: lam * p[f"svc.{table}.setup.hours"] / p[f"svc.{table}.setup.hours_q"] * pv,
                    }
                # coupling (flag, R2): the loop-dependent rows (china.coupling.rows) are residuals after a stability loop whose fab-made
                # references weaken at r a quarter since the cut; each gains U_j x r x t, with U split in proportion to the rows' table
                # centrals (Q1 bracket 1b). The only coupling between rows: each row is otherwise drawn on its own (drift_draws independent).
                cc = cfg["china"].get("coupling", {})

                def loop_of(k_cut, table=table, cc=cc):
                    """The coupling loop terms on a clock k_cut (model.cut_clock, D-RS-FADE-06f)."""
                    loop = {}
                    if cfg["model"].get("coupling") and table == cc.get("table"):
                        loop = {s: p["_rows"][f"svc.{table}.{s}.drift_q"][1] for s in cc["rows"]}
                        loop = {
                            s: p[f"svc.{table}.coupling.U"] * c / sum(loop.values()) * p[f"svc.{table}.coupling.r"] * np.maximum(k_cut, 0.0)
                            for s, c in loop.items()
                        }
                    return loop

                loop = loop_of(k_cut)
                # yield_map (flag, R1). curves: the scanner channels are read on each segment's yield curve (kept); node_x is not used
                # for them. node_x (variant): every yield channel is one exponent and drifts node_x times slower on the rest.
                curves = cfg["model"].get("yield_map", "node_x") == "curves"
                # process_node_x (flag, phase 7; TOY_MODEL_PHASE7.md B.2, from Q7's evidence). q7 (default): the tables in
                # china.same_process (TSV etch, bonders, the other HBM tools) drift on the rest as on the AI subfleet: Q7's counts are of
                # China's HBM lines (N = W x r on its HBM wafer starts), so the rest of each HBM group runs the same HBM process, not a
                # mature node. rows (variant process_node_x_rows): their node_x rows, as every process table did before (phase 4-6).
                same = cfg["model"].get("process_node_x", "rows") == "q7" and table in cfg["china"].get("same_process", ())
                aged = ageing_rows(cfg, table)
                # fade_form reach (D-RS-FADE-06): tier factors, held rows skipped; None otherwise (repair_down: on the litho
                # parts clock below, D-RS-FADE-07d item 4, only when `legal` is given)
                rs = reach_spec(p, cfg, table)
                # drift_combine (block LB): the curved channels' rows kept apart as well (key _rows), combined in kept
                wc = drift_weight(p, cfg)

                def drift(which, k_cut=k_cut, cov=cov, loop=loop, k_age=None):  # cumulative loss exponent by channel, by step
                    rate, rows, per = {}, [], {}
                    for entry in cfg["china"]["subsystems"][table]:  # noqa: B023
                        sub, channel = entry[0], entry[1]
                        alias = f"svc.{entry[2]}" if len(entry) > 2 else f"svc.{table}.{sub}"  # noqa: B023
                        curved = curves and channel in ("overlay", "focus", "cd", "split")  # noqa: B023
                        held = rs is not None and sub in rs["held"]  # noqa: B023
                        if held and sub not in loop:  # noqa: B023
                            continue  # fade_form reach: a held row is not read (skipped, never zeroed: the coupling split reads _rows)
                        if sub in ev:  # noqa: B023
                            r = np.full(grid.n, ev[sub])  # noqa: B023
                        else:
                            slow = (
                                p.get(f"svc.{table}.{sub}.node_x", p.get(f"{alias}.node_x"))  # noqa: B023
                                if channel != "uptime" and not curved and which == "rest" and split_on and not same  # noqa: B023
                                else 1.0
                            )
                            recal = 0.0 if sub in gate.get("no_recal", ()) else p[f"{alias}.recal"]  # noqa: B023
                            grow = 1 + p["svc.gate.coupling_q"] * np.maximum(k_cut, 0.0) if sub in gate.get("coupled", ()) else 1.0  # noqa: B023
                            if rs is None:  # noqa: B023
                                r = (drift_rate(p, cfg, table, sub) * grow + loop.get(sub, 0.0)) / slow * (1 - recal * cov[which])  # noqa: B023
                            else:
                                d = 0.0 if held else drift_rate(p, cfg, table, sub) * grow  # noqa: B023
                                r = reach_rate(reach_for(rs, which, channel), sub, d, loop.get(sub, 0.0), slow, recal, cov[which])  # noqa: B023
                        rows.append((sub, channel, curved, r))
                    if aged:  # noqa: B023     ageing_basis pulses (D259): the aged rows, with their loop share, drift with use
                        use = ageing_use(sum(r for _, ch_, _, r in rows if ch_ == "uptime") + np.zeros(grid.n), k_cut if k_age is None else k_age, grid.dt_q)  # noqa: B023
                        rows = [(sub, ch_, cv, r * use if sub in aged else r) for sub, ch_, cv, r in rows]  # noqa: B023
                    for _sub, channel, curved, r in rows:
                        share = p[f"svc.{table}.overlay_share"] if channel == "split" else 1.0  # noqa: B023
                        for ch_, w in (("overlay", share), ("focus", 1 - share)) if channel == "split" else ((channel, 1.0),):
                            ch_ = ch_ if curved or ch_ == "uptime" else "yield"
                            rate[ch_] = rate.get(ch_, 0.0) + r * w
                            if curved and wc is not None:  # noqa: B023
                                per.setdefault(ch_, []).append(r * w)
                    out_ = {ch_: np.cumsum(x * grid.dt_q) for ch_, x in rate.items()}
                    if per:
                        out_["_rows"] = {ch_: [np.cumsum(x * grid.dt_q) for x in xs] for ch_, xs in per.items()}
                    return out_

                cum = {which: drift(which) for which in svc}
                lever_clock = cfg["model"].get("cut_clock", "scenario") == "lever"

                def cum_for(b):
                    """model.cut_clock (D-RS-FADE-06f): scenario (default) reads cum, every rate on the clock of the scenario's first cut;
                    lever: drift, coupling and cover growth on the clock of this lever's own first cut, step b."""
                    if not lever_clock:  # noqa: B023
                        return cum  # noqa: B023
                    k = (np.arange(grid.n) - b) * grid.dt_q
                    terms = clock_terms(cfg)
                    c = covers(k) if "cover" in terms else cov  # noqa: B023
                    lp = loop_of(k) if "loop" in terms else loop  # noqa: B023
                    kg = k if "grow" in terms else k_cut  # noqa: B023
                    ka = k if "ageing" in terms else k_cut  # noqa: B023
                    return {which: drift(which, k_cut=kg, cov=c, loop=lp, k_age=ka) for which in svc}  # noqa: B023

                def kept(which, b):
                    """_kept0 (repair_down is a parts term since D-RS-FADE-07d: reach_repair, on the litho parts clock)."""
                    return _kept0(which, b)

                def _kept0(which, b):
                    """Output multiplier of a tool without service from step b: uptime x yield. The scanner channels (curves): Q1's
                    rows are in yield units on the reference curve (SMIC N+2, lead reading); the AI logic lines, the share
                    fleet.logic.ai_hbm_share of the AI subfleet (CXMT; front_end_pooled only, hbm_curve_share) and the rest are each
                    on their own curve at the same physical error."""
                    cum_ = cum_for(b)  # noqa: B023
                    inc = {ch_: np.maximum(0.0, x - x[b]) for ch_, x in cum_[which].items() if ch_ != "_rows"}
                    plain = np.exp(-sum(x for ch_, x in inc.items() if ch_ in ("uptime", "yield")))
                    on = {ch_: x for ch_, x in inc.items() if ch_ in ("overlay", "focus", "cd")}
                    if not on:
                        return plain
                    per = cum_[which].get("_rows", {})  # drift_combine drawn (block LB): the rows' increments combined
                    on = {ch_: combine_rows(p, cfg, ch_, x, [np.maximum(0.0, r - r[b]) for r in per[ch_]], wc) if ch_ in per else x for ch_, x in on.items()}  # noqa: B023
                    if which == "rest" and split_on:  # noqa: B023
                        return plain * np.prod([on_curve(p, cfg, "rest", ch_, x) for ch_, x in on.items()], axis=0)
                    h = hbm_curve_share(p, cfg)  # front_end_split (block SPL): None, the logic curve alone
                    y = lambda seg: np.prod([on_curve(p, cfg, seg, ch_, x) for ch_, x in on.items()], axis=0)
                    return plain * (y("logic") if h is None else (1 - h) * y("logic") + h * y("hbm"))

            # brick (a scenario key, phase 4; A0b.1): a scenario is fade or brick, never both. In a brick scenario the groups marked
            # `brick` in the config (scanners) do not fade: brick.delay_q quarters after their servicing is cut the share
            # brick.exposed_share of them is locked or disabled and makes nothing, if a remote disable is possible at all
            # in this draw (brick.u < brick.possible). The other groups fade as in the fade scenario.
            brick_group = bool((c_A or {}).get("brick")) and bool(gc.get("brick"))
            if bricked:
                # F2 (D-RS-BF-01 item 1): the earliest start across the levers (was lever 0's alone)
                brick = brick_clock(comps, p["brick.exposed_share"], p["brick.delay_q"], grid.dt_q)
            repair_clock = None
            if table and rs is not None and legal is not None:
                # the litho parts clock (D-RS-FADE-07d item 4): the legal cut on the ASML-origin parts, the share not already cut
                ri = repair_items(p, cfg)
                repair_clock = np.clip(np.max([legal(lv, it) * new_g(gc["chain"], lv, "part") for lv, it in ri], axis=0), 0.0, 1.0) if ri else None
            for which in svc if not brick_group else ():
                loss = 0.0
                for c, lever in comps:  # one clock per lever: a lever that starts later (a scenario's lag) fades from its own start
                    c = c * rest_of(lever, which) * svc_cover[which]  # service_scope (flag): only the share at covered facilities loses service
                    since = np.maximum(0.0, np.cumsum(c > 0) - 1) * grid.dt_q  # quarters since this lever's cut began
                    if table:
                        began = np.flatnonzero(c > 0)
                        gone = 1 - kept(which, began[0]) if began.size else 0.0
                        if cfg["model"].get("fade_floor", "none") == "row":  # block MT: an unserviced tool keeps its floor
                            gone = (1 - fade_floor(p, cfg, table)) * gone
                        loss = loss + c * gone
                        continue
                    # service_shape recover (flag): in-house and third-party service is learned, so the share service_recover
                    # of the loss comes back with time constant service_learn_q. The loss is then a hump, not a plateau.
                    left = 1.0
                    if cfg["model"].get("service_shape", "plateau") == "recover":
                        left = 1 - get("service_recover") * (1 - np.exp(-since / get("service_learn_q")))
                    loss = loss + c * (1 - np.exp(-since / get("service_tau_q"))) * left * get("service_loss")
                svc[which] = 1 - loss
                if table and rs is not None and legal is not None:  # repair_down on the litho parts clock (D-RS-FADE-07d item 4)
                    svc[which] = svc[which] * reach_repair(rs, repair_clock)
            if split_on and pol["far"] and realloc_coverage_lost(cfg) and not brick_group:
                # D-RS-COV239-01b (1)-(2): a whole tool moved between fabs is unserviced while a lever denies servicing to the AI fabs:
                # each service lever's term on the AI side's own clock (its first cut, window, sunset, concessions, fold relief), at
                # the lever's cut share (a moved tool is at a covered AI fab and was not already denied)
                loss_u = 0.0
                for c, lever in comps:
                    # D-RS-COV239-01c: the lever's moved-tool share (no licence factor), on the comps' fleet weights
                    cs, cm = cut(lever, f"tool:{name}", "service"), cut(lever, f"tool:{name}", "moved")
                    with np.errstate(divide="ignore", invalid="ignore"):
                        c = np.where(cs > 0, c * (cm / np.where(cs > 0, cs, 1.0)), cm)
                    if table:
                        began = np.flatnonzero(c > 0)
                        gone = 1 - kept("ai", began[0]) if began.size else 0.0
                        if cfg["model"].get("fade_floor", "none") == "row":
                            gone = (1 - fade_floor(p, cfg, table)) * gone
                        loss_u = loss_u + c * gone
                        continue
                    since = np.maximum(0.0, np.cumsum(c > 0) - 1) * grid.dt_q
                    left = 1.0
                    if cfg["model"].get("service_shape", "plateau") == "recover":
                        left = 1 - get("service_recover") * (1 - np.exp(-since / get("service_learn_q")))
                    loss_u = loss_u + c * (1 - np.exp(-since / get("service_tau_q"))) * left * get("service_loss")
                svc_un = np.clip(np.ones(grid.n) - loss_u, 0.0, 1.0)  # D-RS-COV239-01d: a guard (no shipped state reaches it)
                if table and rs is not None and legal is not None:
                    svc_un = svc_un * reach_repair(rs, repair_clock)
            fade = svc["ai"] * brick
        out[name] = dict(
            chain=gc["chain"],
            n0=n0,
            n0_D=n0_D,
            covered=svc_cover["fleet"],
            rest=rest,
            new=new_g,
            tau={"W": tau_w, "D": tau_w * get("tau_D_rel")},
            fade=fade,
            gain=gain,
            split=sp,
            svc=svc,
            svc_un=svc_un,
            brick=brick,
            teardown=teardown,
            surge=surge,
            # model.hbm_beta none (hbm_beta_read): an HBM group's kappa does not read the logic shortfall (beta 0)
            kappa0=get("kappa0"),
            beta=get("beta") if hbm_beta_read(cfg["model"], gc) else 0.0,
            A0=a0,
            A=deliveries,
            # Western tools joining the working fleet: the imports (M_g), through the qualification pipeline (import_qual)
            M=_pipeline(m0 - lost, fill, qual, q_share),
            # a domestic tool counts toward capacity only after the qualification lag
            A_qualified=lagged(deliveries, grid.steps(get("qual_lag_q"))),
            tool_ages=[grid.year[0] - (y + 0.5) for y in years],
            tool_weights=[p[f"{vint}.vintage.{y}"] for y in years],
        )
    return out


def _parts(p, cfg, grid, groups, cut, base, new=lambda chain, lever, kind: 1.0, first=0):
    mc = cfg["model"]
    out = []
    for pc in part_specs(p, cfg):
        pre, gs = pc["params"], groups[pc["group"]]
        g = lambda key: _get(p, pre, key, "part")  # noqa: B023
        share = _fleet_share(p, pc.get("fleet_share", 1.0))
        slots0 = g("n") * share * (gs["n0"] if pc["vintage"] == "W" else gs.get("n0_D", 0.0))  # dom_n0 (D339): the D stock
        flow = g("mean_yr") < mc["consumable_threshold_yr"]
        lever = pc["lever_name"] if "lever_name" in pc else p[pc.get("lever", f"{pre}.lever")]
        s = dict(
            name=pc["name"],
            group=pc["group"],
            vintage=pc["vintage"],
            slot=pc["slot"],
            lever=lever,
            share=share,
            n=g("n"),
            pi=g("pi"),
            r=g("r"),
            omega=max(grid.steps(g("omega_q")), 1 if flow else 0),
            flow=flow,
            rate=grid.dt_yr / g("mean_yr"),  # expected failures per slot per step at full use
            dom_share=(
                dom_pace_share(grid.year, g("dom_start_yr"), g("dom_share0"), g("dom_share_end"), g("dom_pace"))
                if dom_pace_on(p, mc, pre)
                # rf_ramp (flag, block RFP; dom_pace_on): pace, the share's slope drawn
                else ramp(grid.year, g("dom_start_yr"), g("dom_end_yr"), g("dom_share0"), g("dom_share_end"))
            ),
            f_hist=[],
        )
        # Repair share over time. Spec: constant. repair_mode cut_dependent: a cut on the part's
        # lever leaves only the share r_keep of repair capability (OEM-dependent refurbishment).
        lost_repair = cut(lever, f"part:{s['name']}", "service") * (1 - g("r_keep")) if mc.get("repair_mode") == "cut_dependent" else 0.0
        # china_pre_cut (flag): repair already lost is not lost again. F3 (D-RS-BF-01 item 2): the share already cut is taken out of
        # the same covered share the cut is scaled by below, svc_cover["fleet"] (gs["covered"]; FIX-081's split_cover: with the fleet
        # split the AI subfleet is covered in full, so the fleet's covered share is max(covered, s0)), not the group's raw covered share
        # (gs["rest"]); the two differ only under service_scope facility / facility_named with a covered share below s0.
        lost_repair = lost_repair * repair_rest(gs, lever)
        if mc.get("service_scope", "fleet") != "fleet":  # repair is servicing: lost only for the tools at covered facilities
            lost_repair = lost_repair * gs["covered"]
        s["r_path"] = s["r"] * (1 - lost_repair) * np.ones(grid.n)
        if base is not None:  # scenario paths of imports and domestic supply
            m0 = base["exog"]["m0"][s["name"]]
            shortfall = m0 * cut(lever, f"part:{s['name']}") * gs.get("new", new)(gs["chain"], lever, "part")  # G_p(t)
            # resist_reach (D-HC-49; block RST finding M1): fleet (default), a part on a covered-facility reach (china.parts `reach:
            # covered`, the Japanese resist) is cut for the whole fleet, as servicing is under service_scope fleet; facility (variant
            # resist_facility): only the share <group>.covered_share is cut, and the fleet's one pool lets the rest reach the covered fabs
            # (full in-country diversion): the two bound the reach.
            if mc.get("resist_reach", "fleet") == "facility" and pc.get("reach") == "covered":
                shortfall = shortfall * covered_share(p, cfg, pc["group"])  # the text's own row where it has one (D258)
            s["m_path"] = m0 - shortfall
            a_part, d_part = g("alpha"), g("delta_q")
            if gs.get("teardown"):  # brick: a bricked fleet can be torn down (see _groups)
                a_part, d_part = min(1.0, a_part * gs["teardown"][0]), max(0.0, d_part - gs["teardown"][1])
            s["a_path"] = base["exog"]["a"][s["name"]] + a_part * lagged(shortfall, grid.steps(d_part))
            if mc.get("surge") and np.any(shortfall > 0):  # surge (flag): parts ordered ahead arrive as the cut begins
                at, window = surge_at(shortfall, first, p, cfg, grid)
                s["m_path"] = s["m_path"].copy()
                s["m_path"][max(at - 1, 0)] += (surge_multiple(p, cfg, "part") - 1.0) * window * surge_share(shortfall, m0, cfg) * m0[at] / grid.dt_q
        per_slot_yr = 1.0 / g("mean_yr")
        s["pool_per_slot"] = cover_months(p, cfg, pre, g("cover_scale")) / 12.0 * per_slot_yr  # model.consumable_cover (D226)
        s["S"] = s["pool_per_slot"] * slots0  # shared pool
        s["ded_per_slot"] = p["stock.dedicated_months"] / 12.0 * (1 - s["pi"]) * per_slot_yr
        s["D"] = s["ded_per_slot"] * slots0  # dedicated spares
        if flow:
            s["S"] += s["D"]  # a consumable has no tool-specific spares
            s["D"] = 0.0
            s["tools"] = share * (gs["n0"] if pc["vintage"] == "W" else gs.get("n0_D", 0.0))  # tools this part keeps supplied
        else:
            s["q"], w = weibull_bins(g("k"), g("mean_yr"), grid.dt_yr, mc["max_age_bins"])
            s["inst"] = initial_ages(w, gs["tool_ages"], gs["tool_weights"], grid.dt_yr) * slots0  # by age bin
            s["b_np"] = s["b_p"] = 0.0  # empty slots: non-poolable / poolable
        out.append(s)
    return out


def _repairs(s, t):
    lagged_t = t - s["omega"]
    return s["r_path"][t] * (s["f_hist"][lagged_t] if lagged_t >= 0 else s["f0"])


def _step_cohort(s, slots, t, policy, rng=None):
    """Failures, replacement and ageing for a part tracked in age bins. Returns (a, m)."""
    fails = s["inst"] * s["q"] * s["exposure"]  # expected failures by age bin
    if rng is not None and fails.sum() > 0:  # part-level randomness: a Poisson total, spread over
        fails = np.minimum(s["inst"], fails * rng.poisson(fails.sum()) / fails.sum())  # the bins as expected
    f = float(fails.sum())
    s["f_hist"].append(f)
    inst = s["inst"] - fails
    rep = _repairs(s, t)
    b_np = s["b_np"] + (1 - s["pi"]) * f
    b_p = s["b_p"] + s["pi"] * f
    use_d = min(s["D"], b_np)  # dedicated spares cover non-poolable failures
    s["D"] -= use_d
    b_np -= use_d
    want_d = max(0.0, s["ded_per_slot"] * slots - s["D"])  # dedicated spares below their target
    if policy:
        # Baseline: order what the down tools need (the pool cannot serve them), then enough to
        # refill the dedicated spares and bring the pool to target.
        a = s["dom_share"][t] * max(0.0, f - rep)
        local = rep + a
        m = max(0.0, b_np - local) + max(0.0, want_d + b_p + s["pool_per_slot"] * slots - s["S"] - max(0.0, local - b_np))
    else:
        a, m = s["a_path"][t], s["m_path"][t]
    # Arrivals go to tools the pool cannot serve; the pool, then arrivals, serve the other down tools;
    # what is left of the arrivals refills dedicated spares, then the pool.
    arrivals = rep + a + m
    use_np = min(arrivals, b_np)
    from_pool = min(s["S"], b_p)
    from_arrivals = min(arrivals - use_np, b_p - from_pool)
    use_p = from_pool + from_arrivals
    left = arrivals - use_np - from_arrivals
    top_d = min(left, want_d)
    s["D"] += top_d
    s["S"] += left - top_d - from_pool
    s["b_np"], s["b_p"] = b_np - use_np, b_p - use_p
    # Age by one step; replacements enter the youngest bin; the last bin absorbs.
    s["inst"] = np.concatenate(([use_d + use_np + use_p], inst[:-2], [inst[-2] + inst[-1]]))
    return a, m


def _receive_flow(s, tools_wanted, pool_target, util, t, policy):
    """Arrivals of a consumable for this step. Returns (a, m, tools the pool can supply at full use)."""
    rep = _repairs(s, t)
    if policy:
        full_use = s["n"] * tools_wanted * s["rate"]  # stock must cover every tool at full use,
        a = s["dom_share"][t] * max(0.0, full_use * util - rep)  # though actual use follows utilization
        m = max(0.0, full_use + pool_target - s["S"] - rep - a)
    else:
        a, m = s["a_path"][t], s["m_path"][t]
    s["S"] += rep + a + m
    return a, m, s["S"] / (s["n"] * s["rate"])


def _raw(gs, u, t):
    """Throughput of a group's running tools before kappa (Western tools fade without service)."""
    return (u["W"] * gs["tau"]["W"] * gs["fade"][t] + u["D"] * gs["tau"]["D"]) * gs["gain"][t]


def _wear_anchored(groups, util, t, realloc, base):
    """model.fleet_wear anchored (D-RS-B4A-01): each group's wear utilisation at step t of a scenario (fleet_split on). The AI side,
    s + moved x (1 - s) of the group's tools, at the AI chain's util[g]; the rest anchored on its own baseline balance: each group's
    capacity in units of the rest's baseline output is r / bu (r = raw_rest / the baseline's raw_rest, bu the baseline's util at t),
    the rest's output against its baseline F = min over the chain of r / bu over min over the chain of 1 / bu, and each group runs at
    F x bu / r, at most 1 (bu where r <= EPS). bchina._wear_anchored and bchina_jit._wear_anch_block are the same, operation for
    operation (the chains as there: logic, hbm, and any other as one)."""
    ch = {g: {"logic": 0, "hbm": 1}.get(groups[g]["chain"], 2) for g in groups}
    r, q, q0 = {}, {}, {}
    for g in groups:
        b = base["realloc"]["raw_rest"][g][t]
        r[g] = realloc["raw_rest"][g][t] / max(b, EPS) if b > EPS else 1.0
        bf = max(base["util"][g][t], EPS)
        q[g], q0[g] = r[g] / bf, 1.0 / bf
    lo = {c: min(q[g] for g in groups if ch[g] == c) for c in set(ch.values())}
    lo0 = {c: min(q0[g] for g in groups if ch[g] == c) for c in set(ch.values())}
    uw = {}
    for g in groups:
        bu = base["util"][g][t]
        u_rest = min(1.0, lo[ch[g]] / lo0[ch[g]] * bu / r[g] if r[g] > EPS else bu)
        s_ = groups[g]["split"]["s"][t]
        a = min(1.0, max(0.0, s_ + realloc["moved"][g][t] * (1.0 - s_)))
        uw[g] = u_rest + a * (util[g] - u_rest)  # this order: exactly u_rest where util equals it (D-RS-B4A-02)
    return uw


def _bu_calib(cfg):
    """model.bu_calib (D-RS-BU-01, D-RS-BU-01a): off (default) -> False | reported (each chain's most-utilised group at u*) -> "chain"
    | reported_group (every group at u*) -> "group"."""
    v = cfg["model"].get("bu_calib", "off")
    if v in (False, None, "off"):
        return False
    if v not in ("reported", "reported_group"):
        raise ValueError(f"model.bu_calib {v!r} (off | reported | reported_group)")
    if cfg["model"].get("fleet_wear", "shared") == "balanced":
        raise ValueError("model.bu_calib with model.fleet_wear balanced (a measurement variant) is refused (D-RS-BU-01)")
    return "chain" if v == "reported" else "group"


def _bu_k(util, chain_c, ustar):
    """model.bu_calib reported (D-RS-BU-01): each group's factor k = u* / the max util over its chain's groups (1 where that max is
    <= 1e-9), so the chain's most-utilised group wears at u*. bchina._bu_k and bchina_jit._bu_cal_block are the same."""
    mx = {}
    for g, c in chain_c.items():
        mx[c] = util[g] if c not in mx else max(mx[c], util[g])
    return {g: ustar / mx[c] if mx[c] > 1e-9 else 1.0 for g, c in chain_c.items()}


def _wear_consistent(groups, util, t, realloc, base, room, cap):
    """model.fleet_wear consistent (D-RS-B4A-04): each group's wear utilisation at step t of a scenario (fleet_split on). The AI side
    as anchored; the rest of group g at R_c x bu / r, at most 1 (bu where r <= EPS), R_c = min(1, room x min over the chain of r)
    (room = 1 + fleet.rest.headroom; no cap without model.rest_headroom), so R_logic is out["rest"]. bchina._wear_consistent and
    bchina_jit._wear_cons_block are the same, operation for operation (the chains as there: logic, hbm, and any other as one)."""
    ch = {g: {"logic": 0, "hbm": 1}.get(groups[g]["chain"], 2) for g in groups}
    r = {}
    for g in groups:
        b = base["realloc"]["raw_rest"][g][t]
        r[g] = realloc["raw_rest"][g][t] / max(b, EPS) if b > EPS else 1.0
    lo = {}
    for g in groups:
        c = ch[g]
        lo[c] = r[g] if c not in lo else min(lo[c], r[g])
    Rc = {c: min(1.0, room * x) if cap else x for c, x in lo.items()}
    uw = {}
    for g in groups:
        bu = base["util"][g][t]
        u_rest = min(1.0, Rc[ch[g]] * bu / r[g] if r[g] > EPS else bu)
        s_ = groups[g]["split"]["s"][t]
        a = min(1.0, max(0.0, s_ + realloc["moved"][g][t] * (1.0 - s_)))
        uw[g] = u_rest + a * (util[g] - u_rest)
    return uw


def _litho_raw(groups, U, lg, t):
    return _raw(groups[lg], U[lg], t)


def _chain_output(p, groups, U, N, lg, t, need=None, mode="min", mem=None, lgain=None, hcap=True):
    """Capacity by group (own units and chip-equivalent), chip output per quarter, litho shortfall.

    The shortfall drives kappa and eta. Spec: 1 - U_litho/N_litho, the share of litho tools down.
    With `need` (kappa_mode: capacity_need): how far litho throughput falls short of that need.
    With `lgain` (chip_growth_hbm logic, block CGH): the logic chain's chips are in grown units (x gain^s, the yield-and-node share of
    chip growth), so the bottleneck, the memory tiers, utilisation and wear all read the chain that binds after that growth.
    """
    if need is None:
        down = max(0.0, 1.0 - (U[lg]["W"] + U[lg]["D"]) / (N[lg]["W"] + N[lg]["D"]))
    else:
        down = max(0.0, 1.0 - _litho_raw(groups, U, lg, t) / need)
    cap = {g: _raw(gs, U[g], t) / (gs["kappa0"] * (1 + gs["beta"] * down)) for g, gs in groups.items()}
    per_chip = {
        g: p["conv.h"] / p["conv.y_H"] if gs["chain"] == "hbm" else 1.0 / (p["conv.d"] * p["conv.y_L"]) for g, gs in groups.items()
    }  # group throughput needed per chip
    chips = {g: cap[g] / per_chip[g] for g in groups}
    if lgain is not None:
        chips = {g: x * lgain if groups[g]["chain"] == "logic" else x for g, x in chips.items()}
    extra = 0.0
    if mem is not None:
        # memory_tiers (flag): what the domestic HBM chain is short of the logic chain is made up, in this order, by imported
        # HBM (a stock and a flow, in chips' worth) and by capacity-tier memory fitted to at most the share mem["alt"][t] of
        # logic output; a chip with capacity-tier memory counts as the share mem["alt_value"] of a chip.
        logic = min(x for g, x in chips.items() if groups[g]["chain"] == "logic")
        hm = min(x for g, x in chips.items() if groups[g]["chain"] == "hbm")
        short = max(0.0, logic - hm)
        mem["drawn"] = min(short, mem["stock"] / mem["dt"] + mem["flow"][t])
        alt = mem["alt"][t]
        if "tsv" in mem:  # alt_tier_tsv on (QV): the tier shares the HBM chain's back end; the binding group's share of the baseline's
            r = min([chips[g] / b[t] for g, b in mem["tsv"].items() if b[t] > 0] or [1.0])
            alt = alt * min(1.0, r)
        mem["fitted"] = min(short - mem["drawn"], alt * logic)
        if "capc" in mem:
            # nonhbm_count full (D-PILZ-BANDWIDTH-01): a chip without HBM counts at its full logic-die compute, and China absorbs at
            # most capc[t] x rate0 of them a quarter (the demand limit, in chip_rate's units; x lgain in the logic chain's grown units)
            mem["fitted"] = min(mem["fitted"], mem["capc"][t] * mem["rate0"] * (lgain if lgain is not None else 1.0))
            counted = mem["fitted"]
        else:
            counted = _alt_value(mem, t, min(hm, logic)) * mem["fitted"]
        mem["counted"] = counted  # output only (D-PILZ-BANDWIDTH-01): the non-HBM chips' counted compute, read by the bandwidth levels
        extra = mem["drawn"] + counted
        mem["extra"] = extra  # output only (D-RS-TF-03): the outside memory the HBM side adds, read by simulate's `side`
    out = _bottleneck(p, groups, chips, lg, mode, extra, hcap)
    util = {g: min(1.0, out / chips[g]) if chips[g] > 0 else 1.0 for g in groups}
    return cap, chips, out, util, down


def nonhbm_full(cfg_model) -> bool:
    """model.nonhbm_count (D-PILZ-BANDWIDTH-01): tier (default, also when absent) or full; any other value raises."""
    v = (cfg_model or {}).get("nonhbm_count", "tier")
    if v not in ("tier", "full"):
        raise ValueError(f"model.nonhbm_count must be tier or full, got {v!r}")
    return v == "full"


def nonhbm_capc(p, cfg, T):
    """The memory block's demand-limit keys under model.nonhbm_count full ({} under tier): capc (T,) per draw, the non-HBM chips China
    absorbs a quarter in quarters of t=0 output (nonhbm.demand_cap_mcards_yr / 4 x nonhbm.h100e_per_card0 / conv.output_mh100e_q),
    constant in cards, so growing in H100e with compute per chip made. Bottleneck min only (the fixed point of rate0 is solved for it)."""
    if not nonhbm_full(cfg["model"]):
        return {}
    if cfg["model"].get("bottleneck_mode", "min") != "min":
        raise ValueError("model.nonhbm_count full needs bottleneck_mode min")
    c = p["nonhbm.demand_cap_mcards_yr"] / 4.0 * p["nonhbm.h100e_per_card0"] / p["conv.output_mh100e_q"]
    c = np.asarray(c, dtype=float)
    return {"capc": np.full(T, float(c)) if c.size == 1 and c.ndim == 0 else np.repeat(c.reshape(-1, 1), T, axis=1), "rate0": np.inf}


def nonhbm_rate0(run_t0, mem):
    """rate0 under model.nonhbm_count full (FIX-102's t=0 output with the memory fill), where the demand limit reads rate0 itself:
    out(r) = min(logic, A + min(B, c r)) at t=0, with A the HBM tiers' chips and B the non-HBM chips before the limit. One call with
    no limit gives U = A + B (or the logic chain's output, B = 0); if c U >= B the limit does not bind and rate0 = U, else rate0 is the
    fixed point A / (1 - c) (c < 1 there, since c U < B <= U). run_t0(mem) -> (output, fitted); works on numbers or arrays."""
    m0 = dict(mem, rate0=np.inf)
    U, B = run_t0(m0)
    c = np.asarray(mem["capc"])[..., 0]
    A = U - B
    with np.errstate(divide="ignore", invalid="ignore"):
        fix = A / (1.0 - c)
    return np.where(c * U >= B, U, fix) if np.ndim(U) else (U if c * U >= B else float(fix))


def _alt_value(mem, t, h):
    """memory_tiers: the value of a chip with capacity-tier memory relative to an HBM chip at step t. mem_value constant (the rule
    before; variant mem_value_constant): mem["alt_value"][t]. share (default; block MEMT, block RTL's finding M3): in inference such a chip
    does prefill at an HBM chip's rate while the capacity tier is no more than the prefill share p of the quarter's chips, and the
    excess decodes at the decode value r: min(1, p/f) + max(0, 1 - p/f) x r for the capacity tier's share f = fitted / (h + drawn +
    fitted) of the quarter's chips (h the chips the domestic HBM chain supplies); the better tier lifts it toward its own value as
    before; in training mem.alt_training_value."""
    if "pre" not in mem:
        return mem["alt_value"][t]
    tot = h + mem["drawn"] + mem["fitted"]
    f = mem["fitted"] / tot if tot > 0 else 0.0
    q = mem["pre"] / f if f > mem["pre"] else 1.0
    vin = q + (1 - q) * mem["dec"]
    vin = vin + mem["better"][t] * max(0.0, mem["bv"] - vin)
    return mem["inf"][t] * vin + (1 - mem["inf"][t]) * mem["tv"]


def _ces(xs, sigma):
    """Equal-weight CES aggregate, scaled so equal inputs return themselves. sigma -> 0 gives the min."""
    xs = np.asarray(xs, dtype=float)
    low = xs.min()
    if low <= 0:
        return 0.0
    rho = (sigma - 1.0) / sigma
    return float(low * np.mean((xs / low) ** rho) ** (1.0 / rho))  # relative to the min, so it cannot overflow


def _bottleneck(p, groups, chips, lg, mode, extra=0.0, hcap=True):
    """Chip output from the groups' capacities (all in chips per quarter). Structural variants:

    min    the weakest group caps output (spec);
    ces    CES across the HBM steps, across the logic groups, then across the two chains;
    yield  litho caps output; a shortfall elsewhere scales it down, but only to conv.yield_floor.

    `extra` (memory_tiers) is memory from outside the domestic HBM chain, in chips' worth: it adds to that chain as a whole.
    `hcap` False (model.hbm_cap off, D-RS-HBM-01): the HBM groups do not enter, so the HBM chain does not cap output.
    """
    hbm = [x for g, x in chips.items() if groups[g]["chain"] == "hbm"] if hcap else []
    if mode == "ces":
        s = p["conv.ces_sigma"]
        logic = [x for g, x in chips.items() if groups[g]["chain"] == "logic"]
        return _ces([_ces(logic, s)] + ([_ces(hbm, s) + extra] if hbm else []), s)
    if mode == "yield":
        litho = chips[lg]
        if litho <= 0:
            return 0.0
        covered = min([1.0] + [x / litho for g, x in chips.items() if g != lg and groups[g]["chain"] != "hbm"] + ([(min(hbm) + extra) / litho] if hbm else []))
        return litho * (p["conv.yield_floor"] + (1 - p["conv.yield_floor"]) * covered)
    return min([x for g, x in chips.items() if groups[g]["chain"] != "hbm"] + ([min(hbm) + extra] if hbm else []))


def _best_first(power, compute, eff):
    """Compute that `power` runs when it goes to the most efficient chips first (classes of chips: compute, efficiency)."""
    order = np.argsort(-eff, kind="stable")
    c = compute[order]
    need = c / np.maximum(eff[order], EPS)
    return float(np.interp(power, np.concatenate(([0.0], np.cumsum(need))), np.concatenate(([0.0], np.cumsum(c)))))


def _cohort_share(surv):
    """retire_mode split: the share of the chips made at step c (columns) still in the stock at step t (rows), from surv[u, i], the
    survival of age bin i over step u. Chips made at step c are in bin 0 at step c + 1 and in bin u - c - 1 at step u."""
    T, bins = surv.shape
    out = np.zeros((T, T))
    for c in range(T):
        f = 1.0
        for t in range(c + 1, T):
            out[t, c] = f
            f = f * surv[t, t - c - 1] if t - c - 1 < bins else 0.0
    return out


def _scattered(stock0, adds, dt, rho=None, surv=None):
    """stock_def fu: the scattered pool (the chips the frontier-usable stock leaves out) by step: the starting stock `stock0` (by age bin
    under retire_mode lifetime or split, a number under constant) and the additions `adds` by step, retired by the same rule as the
    counted stock with no scarcity response: survival `surv` by age bin over a step (the oldest bin leaves), or the constant rate rho."""
    x, out = stock0, np.zeros(len(adds))
    for t, a in enumerate(adds):
        out[t] = np.sum(x)
        x = (1 - rho) ** dt * x + a * dt if surv is None else np.concatenate(([a * dt], (x * surv)[:-1]))
    return out


def with_measures(c_A, cfg):
    """model.measures (D261; blocks RASA, BILLS): the measures passed with the bill (configs/toy.yaml `measures`: each a set of
    CHIPS_<stream> lever keys) join every scenario in which the US lever is on, the bill's arm only; a key the scenario sets is kept."""
    names = cfg["model"].get("measures") or []
    if not names or c_A.get("US") in (None, 0, 0.0):
        return c_A
    out = dict(c_A)
    for n in names:
        for k, v in cfg.get("measures", {}).get(n, {}).items():  # a config without the block (the episodes' YMTC) has no such streams
            out.setdefault(k, v)
    return out


def simulate(p, cfg, grid, c_A=None, base=None, rng=None):
    """Run the China block. `c_A` maps lever -> allied cut fraction. Returns a dict of arrays by step.

    `rng` is None (failures at their expected values) or an integer seed for random part failures.
    The baseline and its scenarios must be given the same seed (common random numbers).
    """
    if cfg["model"].get("fade_form", "continuous") not in ("continuous", "reach") or cfg["model"].get("fleet_takeover"):
        raise NotImplementedError(
            "china.simulate: model.fade_form discrete and model.fleet_takeover (restructure lane E2, D-RS-E2-1/2) "
            "are built in the batch engine only (model.bchina)"
        )
    if cfg["model"].get("fleet_wear", "shared") not in ("shared", "anchored", "consistent"):  # anchored (D-RS-B4A-01): in both engines
        raise NotImplementedError(
            "china.simulate: model.fleet_wear by_group (restructure lane B4w, D-RS-B4W-01) is built in the batch engine only (model.bchina)"
        )
    c_A = with_measures(c_A or {}, cfg)
    covered_rows_guard(cfg, c_A)
    p = derived(p, cfg)  # phase 7 (Q5): the fold's rows as the new structure gives them, for every reader below (core.derived)
    # hbm_kr_sg (flag, phase 7, Q7): a scenario marked hbm_kr_sg (the phase-6 mirror and every scenario based on it) cuts the Korean and
    # Singaporean levers (KR, SG and their lag:, leak:, impose_q: and deadline_q: keys) as it cuts NL and JP. Without the flag, or
    # without hbm_vendors b21 (hbm_lever: the bonders' single lever is KR), those keys are dropped and the bonders are never cut, as
    # before. An unmarked scenario's KR keys (the diagnostic A3+KR) keep their phase-5 meaning.
    if c_A.get("hbm_kr_sg") and not kr_sg(cfg):
        c_A = {k: v for k, v in c_A.items() if k.rsplit(":", 1)[-1] not in KR_SG}
    # kr_sg_scenarios (flag, phase 8, Q20): all (default): the KR and SG levers are carried wherever NL and JP are, in the
    # fold's certification slip (cert_extra:KR, :SG), M-fold-p4's relief levers ("US,NL,JP,KR,SG") and the S4281 scenario (marked
    # hbm_kr_sg: extend, its KR and SG keys on the aligned rows as NL's and JP's). mirror (variant kr_sg_mirror_only, phase 7): only the
    # mirror's own cut carries them: those additions are dropped, so each scenario runs as it did in phase 7.
    elif c_A.get("hbm_kr_sg") and cfg["model"].get("kr_sg_scenarios", "mirror") == "mirror":
        if c_A["hbm_kr_sg"] == "extend":
            c_A = {k: v for k, v in c_A.items() if k.rsplit(":", 1)[-1] not in KR_SG and k != "hbm_kr_sg"}
        else:
            c_A = {k: v for k, v in c_A.items() if not (k.startswith("cert_extra:") and k.split(":", 1)[1] in KR_SG)}
        if "relief_levers" in c_A:
            c_A["relief_levers"] = ",".join(x for x in c_A["relief_levers"].split(",") if x not in KR_SG)
    # cert_scenario (switch, phase 8b, D194; model/cert.py): the certification scenario of each allied lever, as scenario keys
    # (legacy: the keys as written); kr_sg_imposed (phase 8 question 1): the KR and SG imposed-extra rows.
    c_A = cert.apply(c_A, cfg)
    cfg = active(cfg)
    rng = None if rng is None else np.random.default_rng(rng)
    policy = base is None
    integer = cfg["model"]["integer_tools"]
    # hbm_whole_tools (flag, phase 7, Q7's tool counts). false (default): the HBM groups' tools are counted fractionally, as configs/smic.yaml
    # counts its ten-scanner fleet: with a few tools a group split into vendor sub-fleets, a whole-tool floor on each part alternative would
    # take 20-60% of a group out of the baseline by construction. true (variant hbm_whole_tools): the floor everywhere (phase 4-6).
    # Phase 8 (Q19): every group is counted fractionally (configs/toy.yaml integer_tools false); the phase-7 rule (the
    # logic groups floored, the HBM groups not) is the variant whole_tools_logic, the phase-6 rule (every group floored) hbm_whole_tools.
    whole_tools = {g: integer and (gc["chain"] != "hbm" or cfg["model"].get("hbm_whole_tools", True)) for g, gc in cfg["china"]["groups"].items()}
    T, dt = grid.n, grid.dt_q

    # A scenario may carry, besides its lever fractions (phase 2: each text of the bill and each way an ally comes under it):
    #   sunset            True or False, in place of model.sunset
    #   lag:<lever>       quarters after the cuts begin at which this lever's cut begins (certification, waiver, delay)
    #   eff:<lever>       the share of this lever's cut on goods that binds, in place of scenario.cut_effectiveness
    #   service:<lever>   the share of this lever's OEM service and repair that is denied, in place of the service_text rule
    #   concession_q, relief:goods, relief:service   from concession_q quarters after the cuts begin, the shares relief:* of the
    #                     goods cut and of the service denial are given back (softer implementation: an executive concession)
    #   off:<item>        an item (part:<name>, tool:<group>) left out of the cut (one-lever-off attribution)
    # Phase 4:
    #   leak:<lever>      an ally that mirrors the US rules: the share of this lever's cut, goods and servicing alike, that still gets
    #                     through at the start (grandfathered contracts, licences case by case, servicing under existing agreements),
    #                     running off with time constant leak_decay_q. In place of eff:<lever> and service:<lever>.
    #   leak_decay_q:<lever>  this lever's own run-off time constant, in place of leak_decay_q; None: no run-off (D-HC-02)
    #   leak_window_q, leak_window_q:<lever>  under model.leak_runoff step (D-HC-13): the grandfather window, quarters from
    #                     the lever's start, after which its leakage stops; in place of the time constant; None: no run-off
    #   concession_u, concession_prob   the concession happens only in the draws where p[concession_u] < p[concession_prob] (fold)
    #   cert_extra:<lever>  quarters added to lag:<lever> in the draws where the concession happens: certification slips with the
    #                     fold (FIX-014; model.fold_cert always: in every draw, the rule before)
    #   brick             True: the brick scenario of servicing loss (see _groups); otherwise the fade
    #   realloc           the reallocation policy between the AI subfleet and the rest: none | mix | floor | full | drawn (fleet_split)
    # Phase 7:
    #   hbm_kr_sg         True: the scenario's KR and SG keys are the Korean and Singaporean levers on the HBM bonders (model.hbm_kr_sg)
    # Each value is a number, the name of a parameter, or (lags) a sum of names "a+b".
    def val(x, d=0.0):  # a number, a parameter name, or a sum "a+b" of parameter names ("-c": minus a row, D-RS-FIX237-06)
        return d if x is None else sum((row_value(p, k) if sg else -row_value(p, k)) for sg, k in row_terms(x)) if isinstance(x, str) else x

    first, end = cut_window(grid, p, cfg, c_A.get("sunset"))
    steps_ = np.arange(T)
    started = (steps_ >= first) & (steps_ < end)
    # late_cert (flag, phase 5; A6): an ally certified after the statutory deadline counts as imposed from impose_q:<lever> (the
    # deadline plus the time imposed controls take to bite) until it is certified (lag:<lever>). none: nothing before certification.
    # deadline (phase 6): from the deadline itself (deadline_q:<lever>), with no added imposition lag.
    late_mode = cfg["model"].get("late_cert", "none")
    late = late_mode in ("imposed", "deadline")
    # The scenario's concession happens in this draw: concession_q is given and, with concession_u / concession_prob (the fold), the
    # draw p[concession_u] falls below concession_prob.
    concedes = "concession_q" in c_A and ("concession_u" not in c_A or p[c_A["concession_u"]] < val(c_A["concession_prob"]))
    # fold_cert (flag, phase 7, FIX-014): fold (default), a scenario's cert_extra:<lever> delays that lever's certification only where
    # the concession happens, as the fold was specified in phase 4; always (variant fold_cert_always): in every draw, as phases 4-6 ran.
    cert_extra = (
        {k.split(":", 1)[1]: val(v) for k, v in c_A.items() if k.startswith("cert_extra:")}
        if concedes or cfg["model"].get("fold_cert", "fold") == "always"
        else {}
    )
    certified = lambda lever: steps_ >= first + grid.steps(val(c_A.get(f"lag:{lever}")) + cert_extra.get(lever, 0.0))

    def win(lever):
        on = certified(lever)
        key = f"deadline_q:{lever}" if late_mode == "deadline" and f"deadline_q:{lever}" in c_A else f"impose_q:{lever}"
        if late and key in c_A:
            on = on | (steps_ >= first + grid.steps(val(c_A[key])))
        return started & on

    eased = steps_ >= first + grid.steps(val(c_A["concession_q"])) if concedes else np.zeros(T, bool)
    relief = {k: 1 - eased * val(c_A.get(f"relief:{k}")) for k in ("goods", "service")}
    # relief_levers (phase 5; A4): the US fold gives back only these levers' cuts (e.g. "US"); without the key, every lever (phase 4).
    us_levers = c_A["relief_levers"].split(",") if "relief_levers" in c_A else None

    # An ally easing its own controls (phase 5; A4), keys per lever: from ease_q:<lever> quarters after the cuts begin, in the draws
    # where p[ease_u:<lever>] < ease_prob:<lever> (and, with ease_after_us:<lever>, only if the US fold happened: allies following),
    # the shares ease_goods:<lever> and ease_service:<lever> of that lever's cut are given back. reimpose_q:<lever> (with reimpose_u /
    # reimpose_prob): that many quarters after the ally eases, the United States imposes the controls on the ally's items itself
    # (S. 4281's imposed route), which ends the easing and bites with the imposed leakage.
    # Phase 6: with ease_joint_prob:<lever> the ally's solo easing is drawn jointly with the US fold: in the draws
    # where the US fold happened it eases with that probability (same draw ease_u), ease_joint_q:<lever> quarters after the cuts begin
    # (the fold plus Nexperia's 9 days); elsewhere with ease_prob:<lever> at ease_q:<lever>, the case where the US holds.
    def ally_ease(lever):
        none = np.zeros(T, bool)
        if f"ease_q:{lever}" not in c_A:
            return none, none
        joint = f"ease_joint_prob:{lever}" in c_A and eased.any()
        # Phase 8b (model.cert_scenario C-B-partial): without ease_u:<lever> the easing is not drawn: it happens in every draw.
        if f"ease_u:{lever}" in c_A and not p[c_A[f"ease_u:{lever}"]] < val(c_A[f"ease_joint_prob:{lever}" if joint else f"ease_prob:{lever}"]):
            return none, none
        if c_A.get(f"ease_after_us:{lever}") and not eased.any():
            return none, none
        q = val(c_A[f"ease_joint_q:{lever}" if joint else f"ease_q:{lever}"])
        e = steps_ >= first + grid.steps(q)
        if f"reimpose_q:{lever}" in c_A and p[c_A[f"reimpose_u:{lever}"]] < val(c_A[f"reimpose_prob:{lever}"]):
            return e, e & (steps_ >= first + grid.steps(q + val(c_A[f"reimpose_q:{lever}"])))
        return e, none

    ease = {}

    def relief_of(kind, lever):
        k = "service" if kind == "service" else "goods"
        us = relief[k] if us_levers is None or lever in us_levers else 1.0
        if lever not in ease:
            ease[lever] = ally_ease(lever)
        e, r = ease[lever]
        return us * (1 - (e & ~r) * val(c_A.get(f"ease_{k}:{lever}")))

    # c_A[lever] once the cut has started. A single item can also be cut on its own
    # with a key "part:<name>" or "tool:<group>" (diagnostics).
    # A cut fraction may be given as a parameter name (e.g. a vendor share that is drawn).
    frac = lambda key: p[c_A[key]] if isinstance(c_A.get(key), str) else c_A.get(key, 0.0)
    # leaky_cuts (flag): transshipment and grey markets let a share of a cut through. leak_scope says of what:
    # goods (tool and part imports; OEM service and repair stop in full, what third parties still do being
    # service_loss and r_keep), all (service and repair too), or class (a row each for tools, parts and service).
    scope = cfg["model"].get("leak_scope", "all") if cfg["model"].get("leaky_cuts") else None
    # service_reach (flag, phase 8b, D198; model/reach.py): q8, a lever's servicing bite (service and repair) is multiplied by its
    # effective reach, the share of that servicing a licence requirement with a denial policy covers, by servicer category and legal
    # layer (research/Q8/servicing_reach.csv): the US lever's 3(c)(1) column; an allied lever's 3(c)(3) column where the United
    # States imposes the controls on its items (imposed:<lever>, before certification under late_cert, after a reimposition: the
    # cert_scenario C-B scenarios), its own law's column where it is certified (C-A). bis_response (D199) moves the 3(c)(3) column.
    # broad (variant service_reach_broad): no factor, Q5's rule that the ban bites broadly.
    reach_f = {}

    def reach_of(kind, lever):
        if kind != "service":
            return None
        if lever not in reach_f:
            reach_f[lever] = svc_reach.factors(p, cfg, lever)
        return reach_f[lever]

    def leak_floor_on(kind, lever):
        # model.imposed_leak_floor (block LU; model/cert.py): whether the lever carries a floor that reaches this kind (tools always;
        # parts and servicing too under imposed_leak_floor_cover all). No key (the default): never.
        return f"leak_floor:{lever}" in c_A and (kind == "tool" or c_A.get(f"leak_floor_cover:{lever}") == "all")

    def floored(through, lever, imposed, run):
        # the floor phases in as the start leakage runs off (run: the grandfather window's share of the step, or the exponential
        # run-off): what still gets through is at least the floor row x (1 - run), in the imposed steps; inside the window the
        # imposed leak governs as before.
        return np.maximum(through, np.where(imposed, val(c_A[f"leak_floor:{lever}"]) * (1.0 - run), 0.0))

    def bite(kind, lever=None, pinned=False, moved=False):
        # moved (D-RS-COV239-01c): a Western tool moved between fabs, inside the lever's window and after its relief: no licence-
        # decision factor (the reach factor and its compliance row, service_cbc, service_text substitute's denial share), the
        # leakage kept (the leak rows, their run-off and floor, the cut_effectiveness rows, the lever's own service row)
        if f"leak:{lever}" in c_A:
            # Phase 5 (A5): imposed controls are a leakage too, drawn higher: leak + leak_extra x (1 - leak), with the same run-off.
            # They apply throughout with imposed:<lever>, before certification under late_cert, and after a US reimposition
            # (whose run-off starts again at the reimposition).
            lm = val(c_A[f"leak:{lever}"])
            li = lm + val(c_A.get(f"leak_extra:{lever}")) * (1 - lm)
            on = win(lever)
            imp = np.full(T, bool(c_A.get(f"imposed:{lever}"))) | (on & ~certified(lever))
            _, r = ease.setdefault(lever, ally_ease(lever))
            since = np.where(r, np.maximum(0.0, np.cumsum(r) - 1), np.maximum(0.0, np.cumsum(on) - 1)) * dt
            leak = np.where(imp | r, li, lm)
            # leak_runoff (flag, D-HC-13; D215): how the start leakage runs off. step (default): it gets through in full
            # until the grandfather window ends, leak_window_q quarters after the lever's start (or its reimposition), then not at all;
            # the step in which the window ends lets through the share of the step inside it. exponential (variant
            # leak_runoff_exponential, the rule before): it decays with time constant leak_decay_q.
            # leak_window_q:<lever> / leak_decay_q:<lever> (D-HC-02, model/cert.py: C-A's own rows) in place of the
            # scenario's leak_window_q / leak_decay_q; None (or no key): no run-off
            how = ally_leak_class(cfg, c_A, kind, lever)
            step = cfg["model"].get("leak_runoff", "exponential") == "step"

            def run():  # the share of the start leakage still running: the window's share of the step, or exp(-t / decay)
                if step:
                    dw = c_A[f"leak_window_q:{lever}"] if f"leak_window_q:{lever}" in c_A else c_A.get("leak_window_q")
                    return np.clip((val(dw, np.inf) - since) / dt, 0.0, 1.0)
                dq = c_A[f"leak_decay_q:{lever}"] if f"leak_decay_q:{lever}" in c_A else c_A.get("leak_decay_q")
                return np.exp(-since / max(val(dq, 1e9), EPS))

            if how is not None:
                # ally_leak_scope (block MT2): the lever's leak row and its window are a tool-delivery episode (the 2023
                # Dutch grandfather window). service: servicing bites in full from the lever's start; class: parts and servicing at
                # the US lever's class rows (bite0 under leak_scope class). The 3(c)(3) or own-law reach factor below, as before.
                res = (1.0 if how == "none" else bite0(kind, pinned, moved)) * np.ones(T) * relief_of(kind, lever)
                if leak_floor_on(kind, lever):
                    # imposed_leak_floor_cover all (block LU): parts and servicing licensed case by case as well, floored from the
                    # lever's start (they have no grandfather window under this scope), as C-A's own row covers goods and servicing
                    res = (1 - floored(1 - (1.0 if how == "none" else bite0(kind, pinned, moved)) * np.ones(T), lever, imp | r, 0.0)) * relief_of(kind, lever)
            elif leak_floor_on(kind, lever):
                ru = run()
                res = (1 - floored(leak * ru, lever, imp | r, ru)) * relief_of(kind, lever)
            elif step:
                dw = c_A[f"leak_window_q:{lever}"] if f"leak_window_q:{lever}" in c_A else c_A.get("leak_window_q")
                res = (1 - leak * np.clip((val(dw, np.inf) - since) / dt, 0.0, 1.0)) * relief_of(kind, lever)
            else:
                dq = c_A[f"leak_decay_q:{lever}"] if f"leak_decay_q:{lever}" in c_A else c_A.get("leak_decay_q")
                res = (1 - leak * np.exp(-since / max(val(dq, 1e9), EPS))) * relief_of(kind, lever)
            f = reach_of(kind, lever) if not moved else None
            if f is not None:  # the imposed window reads the 3(c)(3) column, the certified one the ally's own law
                res = res * (f["us"] if "us" in f else np.where(imp | r, f["cb"], f["ca"]))
                if how == "none" and "us" not in f and svc_reach.cb_compliance(cfg):
                    # cb_service_compliance drawn (D-HC-64, model/reach.py): the C-B route's reached servicing denied at the
                    # compliance row, not in full; the ally's own law (the ca column) as before
                    res = res * np.where(imp | r, p[svc_reach.COMPLIANCE_ROW], 1.0)
            if kind == "service" and f"service_cbc:{lever}" in c_A and not moved:
                # service_cbc:<lever> (D-RS-FIX237-02): servicing licensed case by case (FY27 NDAA Sec. 10323(k)(7), (c)(2)(B)(ii): a
                # licence requirement with no presumption of denial), the row's share of the reached servicing denied. No key: unchanged.
                res = res * val(c_A[f"service_cbc:{lever}"])
            return res
        own = c_A.get(f"service:{lever}" if kind == "service" else f"eff:{lever}")
        if own is not None and (kind == "service" or scope is not None):
            # imposed_service_row compliance (D-HC-64): the phase-2 imposed row read as compliance under q8 (model/reach.py)
            res = val(svc_reach.own_service_row(cfg, own) if kind == "service" else own) * relief_of(kind, lever)
        else:
            res = bite0(kind, pinned, moved) * relief_of(kind, lever)
        f = reach_of(kind, lever) if not moved else None
        if f is not None:
            res = res * (f["us"] if "us" in f else f["cb"] if svc_reach.imposed_service(c_A, lever) else f["ca"])
        return res

    def tier_bite(kind, lever, pinned=False):
        # covered_tier prohibit (D-RS-K8A237-03): a goods bite with the licence leakage taken out. A lever on the imposed / leak route:
        # its start leakage (grandfathered contracts and licences) and the LU floor are licences, so 1 (its class rows where
        # ally_leak_scope reads them); a lever on its own rows: as bite (eff:<lever> or bite0: enforcement leakage), before relief.
        if f"leak:{lever}" in c_A:
            how = ally_leak_class(cfg, c_A, kind, lever)
            return 1.0 if how in (None, "none") else bite0(kind, pinned)
        own = c_A.get(f"eff:{lever}")
        return val(own) if own is not None and scope is not None else bite0(kind, pinned)

    def bite0(kind, pinned=False, moved=False):
        if kind == "service" and cfg["model"].get("service_text", "introduced") == "substitute":
            return (
                1.0 if moved else p["scenario.service_denial"]
            )  # moved (D-RS-COV239-01c): no licence for it at all         # servicing licensed case by case: this share of service and repair is denied
        if scope is None or (scope == "goods" and kind == "service"):
            return 1.0
        if kind == "part" and scope == "class" and (pinned or cfg["model"].get("parts_supply", "drawn") == "leak_all"):
            # parts_supply (D-RS-FADE-06a, 06m): leakage at its row's high; stocked: on china.parts_supply.items only (cut passes
            # pinned), leak_all: on every part (the all-parts leakage pin, a parts-cut sensitivity)
            return p["_rows"]["scenario.cut_effectiveness.part"][0]
        return p[f"scenario.cut_effectiveness.{kind}"] if scope == "class" else p["scenario.cut_effectiveness"]

    # partial_cut (flag): what a lever set between 0 and 1 does. linear: the cut is the lever, in every class (30% of the tools fully
    # cut). service / convex: a lever at c withdraws the share c of every tool's OEM service and repair (convex: of every buyer's
    # new tools too), and what is left goes where it matters most, so the cut that bites is c ** scenario.partial_exponent. Levers at
    # 0 and 1 are untouched and an exponent of 1 is linear. Parts are left alone (stocks and repair already absorb a partial cut,
    # and it bites late and all at once); so are the CHIPS lever and the shares of a fleet (vendors, covered, pre_cut).
    bent = {"linear": (), "service": ("service",), "convex": ("service", "tool")}[cfg["model"].get("partial_cut", "linear")]
    partial = lambda c, kind: c ** p["scenario.partial_exponent"] if kind in bent else c
    whole = lambda lever, item: max(frac(lever), frac(item))
    if cfg["model"].get("tool_vendors", "lever") != "lever":
        # "tool:<group>:<lever>" is one vendor's share of a group (a diagnostic key, as is "tool:<group>" for all of them)
        whole = lambda lever, item: max(frac(lever), frac(item), frac(item.rsplit(":", 1)[0]) if item.count(":") == 2 else 0.0)
    part_info = {pc["name"]: pc for pc in cfg["china"]["parts"]}  # covered_tier (D-RS-K8A237-03)

    def cut(lever, item, kind=None):
        kind = kind or item.split(":")[0]
        if c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")):
            return np.zeros(T)
        if kind == "moved":  # D-RS-COV239-01c: a Western tool moved between fabs: the window, relief and leakage, no licence factor
            return win(lever) * bite("service", lever, moved=True) * whole(lever, item)
        ps_items = cfg["china"].get("parts_supply", {}).get("items", ())
        if kind == "part" and cfg["model"].get("parts_supply", "drawn") == "dry" and item in ps_items:
            res = win(lever) * partial(whole(lever, item), kind)  # parts_supply dry (D-RS-FADE-06a, 06m): no leakage (bite 1)
        elif kind == "part" and cfg["model"].get("parts_supply", "drawn") == "stocked" and item in ps_items:
            res = win(lever) * bite(kind, lever, pinned=True) * partial(whole(lever, item), kind)  # stocked (06m): leakage high, these parts only
        else:
            res = win(lever) * bite(kind, lever) * partial(whole(lever, item), kind)
        if c_A.get("covered_tier") == "prohibit" and kind in ("tool", "part"):
            # covered_tier prohibit (D-RS-K8A237-03; FY27 NDAA Sec. 10323(c)(1)(C), (c)(2)(B)(iii)): at the covered share c of the item's
            # group a tool or part is prohibited: no licence leakage (the imposed leak rows, the LU floor, case-by-case rows), only
            # the enforcement leakage the lever already carries (tier_bite), inside the lever's window, and no ally (g)(1) easing (it can
            # waive servicing only; the US fold's relief stays). The rest, 1 - c, keeps the countrywide tier's bite. Servicing is a
            # licence at covered facilities too ((c)(1)(B)): not tiered. No key: unchanged.
            c = covered_tier_share(p, cfg, item, lever, part_info, pre_kinds)
            dry = kind == "part" and cfg["model"].get("parts_supply", "drawn") == "dry" and item in ps_items
            stocked = kind == "part" and cfg["model"].get("parts_supply", "drawn") == "stocked" and item in ps_items
            b0 = 1.0 if dry else tier_bite(kind, lever, stocked)
            us = relief["goods"] if us_levers is None or lever in us_levers else 1.0
            res = c * (win(lever) * b0 * us * partial(whole(lever, item), kind)) + (1 - c) * res
        return res

    # china_pre_cut (flag): controls already in force (US rules since October 2022, the Dutch servicing licence since September
    # 2024) are not in the baseline's rows, which treat every Western tool as serviced and supplied. The share
    # <chain>.pre_cut.<LEVER> of a chain's Western tools sits at fabs that lever's government already denies; they are already
    # as degraded in the baseline as they will get, so a scenario's cut on that lever reaches only the rest. service: OEM
    # service and repair. installed: part imports too (the baseline's part flows are the fleet's need, not trade data).
    # all (trial): new tool imports too. The baseline is unchanged; no row, or a share of 0, changes nothing.
    pre_kinds = {"none": (), "service": ("service",), "installed": ("service", "part"), "all": ("service", "part", "tool")}[
        cfg["model"].get("china_pre_cut", "none")
    ]
    new = lambda chain, lever, kind: 1.0 - p.get(f"{chain}.pre_cut.{lever}", 0.0) if kind in pre_kinds else 1.0

    def legal(lever, item):
        """The legal cut on a part, without leakage (D-RS-FADE-07d item 4: the litho parts clock of repair_down), after the
        ally's own easing and the US fold's relief (D-RS-FADE-07i, FB-FD-01)."""
        if c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")):
            return np.zeros(T)
        return win(lever) * relief_of("part", lever) * partial(whole(lever, item), "part")

    groups = _groups(p, cfg, grid, cut, new, c_A, first, lambda L: float(first_on(win(L), grid.dt_q)), legal)  # FIX-100: each lever's own start
    parts = _parts(p, cfg, grid, groups, cut, base, new, first)
    # fleet_split (flag, phase 4): AI chips come from the AI subfleet, not the whole fleet. Parts, failures and tool counts are still
    # tracked for the whole fleet (one pool); what a scenario decides is who bears a shortfall. At the even spread (policy none)
    # the AI subfleet is a scaled copy of the fleet. Otherwise it is topped up, never above its baseline throughput, in this order:
    # idle tools at its own fabs (idle_tools flag), its fabs' other products (mix), parts and consumables taken from the rest's
    # running tools, and whole tools moved in from the rest; the rest's servicers are redirected in _groups. Each channel has a reach
    # (the share of the donor pool that is compatible or movable), a lag and ramp, and a ceiling (the most of the gap it can fill).
    split_on = bool(cfg["model"].get("fleet_split"))
    pol = realloc_policy(p, c_A) if split_on else None
    wear_anch = split_on and not policy and cfg["model"].get("fleet_wear", "shared") == "anchored"  # D-RS-B4A-01
    wear_cons = split_on and not policy and cfg["model"].get("fleet_wear", "shared") == "consistent"  # D-RS-B4A-04
    wear_cap = bool(cfg["model"].get("rest_headroom"))
    wear_room = 1 + p["fleet.rest.headroom"] if wear_cap else 1.0
    # model.bu_calib (D-RS-BU-01; off by default): reported puts each chain's most-utilised group's WEAR utilisation at the reported
    # fab utilisation u* = 1 / (1 + h) (fleet.rest.headroom's draw); k_c = u* / the chain's max util (the baseline's at t in a
    # scenario, its own in the baseline, the setup's at t=0). Only the utilisation the part pools wear at reads it (_bu_k).
    bu_cal = _bu_calib(cfg)
    ustar = 1.0 / (1.0 + p["fleet.rest.headroom"]) if bu_cal else 1.0
    chain_c = (
        {g: {"logic": 0, "hbm": 1}.get(groups[g]["chain"], 2) for g in groups} if bu_cal != "group" else {g: j for j, g in enumerate(groups)}
    )  # reported_group (D-RS-BU-01a): each group its own max
    if bu_cal and not policy:  # the baseline's k by step and its calibrated util, which every scenario wear rule reads as bu
        k_base = {g: np.array([_bu_k({h: base["util"][h][t] for h in groups}, chain_c, ustar)[g] for t in range(T)]) for g in groups}
        base_w = dict(base, util={g: k_base[g] * base["util"][g] for g in groups})  # read by the wear rules only
    realloc = {k: {g: np.zeros(T) for g in groups} for k in ("raw_ai", "raw_rest", "raw_rest_even", "moved", "short", "near_used")}
    b21 = cfg["model"].get("hbm_vendors", "lever") == "b21"  # phase 6 (decision 7): B21's donor reach for the HBM groups

    def get_r(channel, key, g):  # a channel's row for a group: its own, its chain's, or the common one
        for name in ([f"realloc.{channel}.{key}.b21.{g}"] if b21 else []) + [
            f"realloc.{channel}.{key}.{g}",
            f"realloc.{channel}.{key}.{groups[g]['chain']}",
            f"realloc.{channel}.{key}",
        ]:
            if name in p:
                return p[name]

    def allocate(g, U_g, N_g, up_by, t):
        """The AI subfleet's running tools in whole-fleet units ({W, D}), after reallocation. Fills realloc[...][g][t]."""
        gs, sp_ = groups[g], groups[g]["split"]
        s_, near, fab_, far_ = sp_["s"][t], sp_["near"][t], sp_["fab"][t], sp_["far"][t]
        sa_ = sp_.get("s_ai", sp_["s"])[t]  # near_need logic (FIX-086): the AI side on the CXMT-free base; 1 - s_ stays the rest
        tw, td, b, gain = gs["tau"]["W"], gs["tau"]["D"], gs["brick"][t], gs["gain"][t]
        sa, sr = gs["svc"]["ai"][t], gs["svc"]["rest"][t]
        even = (U_g["W"] * tw * b * sa + U_g["D"] * td) * gain  # the AI subfleet at its even share
        rest_even = (U_g["W"] * tw * b * sr + U_g["D"] * td) * gain  # the rest, likewise (each in whole-fleet units)
        realloc["raw_ai"][g][t], realloc["raw_rest"][g][t], realloc["raw_rest_even"][g][t] = even, rest_even, rest_even
        k = (t - first) * dt
        y = tw * sa * gain  # throughput of one working Western tool on AI lines
        if policy or k < 0 or y <= 0:
            return U_g
        gap = base["realloc"]["raw_ai"][g][t] - even
        if gap <= EPS * max(even, 1.0):
            return U_g
        need = gap * sa_ / y  # working tools the AI subfleet is short of
        work = U_g["W"] * b + U_g["D"] * td / tw  # working tools per unit of fleet, in Western-tool equivalents
        budget = np.inf
        if pol["floor"] > 0:
            budget = max(0.0, rest_even - pol["floor"] * base["realloc"]["raw_rest"][g][t]) * (1 - s_) / max(tw * sr * gain, EPS)
        got = cost = from_near = 0.0

        def take(pool, effect, price, ceiling):
            nonlocal got, cost, budget
            x = max(0.0, min(pool, (need - got) / max(effect, EPS), ceiling * need / max(effect, EPS), budget / price if price > 0 else np.inf))
            got, cost, budget = got + x * effect, cost + x * price, budget - x * price
            return x

        # realloc_lags (flag, phase 7): own (default): each channel's lag and ramp as its reach, the group's row first (FIX-008).
        # common: the common rows only, the rule before FIX-008, kept only so the phase-7 chain of effects can show the fix's effect.
        lags = (
            (lambda channel, key: p[f"realloc.{channel}.{key}"])
            if cfg["model"].get("realloc_lags", "own") == "common"
            else (lambda channel, key: get_r(channel, key, g))
        )
        reached = lambda channel: _reached(lags(channel, "lag_q"), lags(channel, "ramp_q"), k, dt)
        if cfg["model"].get("idle_tools"):  # A0b.3: idle tools at the AI fabs are spare capacity under any policy
            idle = p.get(f"idle.{g}.share", p[f"idle.{gs['chain']}.share"])
            # idle_kinds (flag, phase 7; research/Q3/model_handoff.md section 2): the pool, at the AI fabs and in the far pool alike, is
            # under-used capacity (kind 3: the row above; idle.logic.share is the scanner and track slack behind the etch constraint)
            # plus warehoused tools (kind 1: idle.warehoused.share). Kind 2 (installed, not qualified) is the import_qual pipeline, not
            # a pool. false: the one pool idle.<group>.share (phase 4).
            if cfg["model"].get("idle_kinds", False):
                idle = idle + p["idle.warehoused.share"]
            # idle_pool (flag, block IT, FIX-060). The idle share is a stock of idle tools observed at t=0, so the slack the
            # model already holds at t=0 is the same tools: each pool is the idle share beyond it. On the AI subfleet that slack is
            # 1 - the group's utilisation in the running baseline at t=0 (memory tiers and all: base["util"]); on the rest (the AI
            # fabs' other lines and the rest of the fleet) it is fleet.rest.headroom's spare, h / (1 + h) (0 without rest_headroom).
            # net (default): the handoff's pool (A0b.3), every idle tool at the AI fabs under any policy, each part net of its slack.
            # net_ai (variant idle_tools_net_ai): the AI subfleet's own net pool under any policy; the same fabs' other lines' net
            # pool moves only under a reallocation policy, as the mix channel moves those lines (below). gross (variant
            # idle_tools_gross, the rule before FIX-060): every idle tool at the AI fabs under any policy, the rest's pool in full.
            idle_mode = cfg["model"].get("idle_pool", "gross")
            gross = idle_mode == "gross"
            if gross:
                take(idle * fab_ * (sa_ / s_) * work, 1.0, 0.0, 1.0)  # FIX-086b: gross pool on the AI side's base (1 - h under near_need logic)
            else:
                idle_ai = max(0.0, idle - (1.0 - base["util"][g][0]))
                h = p["fleet.rest.headroom"] if cfg["model"].get("rest_headroom") else 0.0
                idle_far = max(0.0, idle - h / (1.0 + h))
                take((idle_ai * sa_ + (idle_far * near if idle_mode == "net" else 0.0)) * work, 1.0, 0.0, 1.0)
        if pol["lam"] > 0:
            lam = pol["lam"]
            # realloc_hbm_yield (flag, phase 7; Q3-P18, research/Q3/model_handoff.md sections 3 and 4.4): what the mix channel moves to
            # an HBM group yields realloc.mix.yield.hbm of its throughput (a DRAM wafer moved to HBM gives 1/3-1/4 of its commodity
            # bits); the donor still loses all of it. false: one for one (phase 6). The HBM groups' own lag and ramp (Q3-P16, Q3-P17:
            # realloc.mix.lag_q.hbm, realloc.mix.ramp_q.hbm) are read through get_r, as every channel's are since FIX-008.
            mix_yield = p["realloc.mix.yield.hbm"] if gs["chain"] == "hbm" and cfg["model"].get("realloc_hbm_yield", False) else 1.0
            if cfg["model"].get("idle_tools") and idle_mode == "net_ai":  # the near lines' net idle tools, as the mix channel, at no cost
                take(lam * get_r("mix", "reach", g) * reached("mix") * idle_far * near * work, mix_yield, 0.0, 1.0)
            from_near = take(lam * get_r("mix", "reach", g) * reached("mix") * near * work, mix_yield, 1.0, get_r("mix", "ceiling", g))
            if pol["far"]:
                # parts and consumables: the AI subfleet's Western tools that are down for a part, restored from the rest's running tools
                up = up_by[g, "W"]
                if up and U_g["W"] < N_g["W"] - EPS:
                    flow = {x["slot"]: x["flow"] for x in parts if x["group"] == g and x["vintage"] == "W"}
                    best = N_g["W"] * sa_
                    for slot, n_up in up.items():
                        ch_ = "consumables" if flow.get(slot) else "parts"
                        best = min(
                            best,
                            sa_ * n_up + lam * get_r(ch_, "reach", g) * reached(ch_) * (1 - s_) * n_up * (p["realloc.parts.yield"] if ch_ == "parts" else 1.0),
                        )
                    # FIX-084: the donors give no more running tools than they have ((1 - s) x work, less what the mix channel took)
                    # parts_room (flag): donors (default); none (variant parts_room_none): no such limit, the rule before FIX-084
                    room = max(0.0, (1 - s_) * work - cost) / (1.0 / p["realloc.parts.yield"]) if cfg["model"].get("parts_room", "none") == "donors" else np.inf
                    take(
                        min(max(0.0, best - sa_ * U_g["W"]), room),
                        b,
                        1.0 / p["realloc.parts.yield"],
                        min(get_r("parts", "ceiling", g), get_r("consumables", "ceiling", g)),
                    )
                # D-RS-COV239-01 (2): a whole tool moved between fabs loses coverage: installed without the OEM (realloc_derate) and
                # run as an unserviced tool (min(1, u / s_ai) of the AI subfleet's average tool); realloc_coverage free: the rule before
                derate = realloc_derate(p, cfg, g, get_r("tools", "derate", g))
                if realloc_coverage_lost(cfg):
                    # D-RS-COV239-01b (3): only the pool's Western share (w) loses coverage; Chinese-made tools keep the row
                    ratio = float(unserviced_ratio(gs["svc_un"][t], sa)) if gs.get("svc_un") is not None else 1.0
                    w = U_g["W"] * b / work if work > 0 else 1.0
                    derate = w * derate * ratio + (1 - w) * get_r("tools", "derate", g)
                if cfg["model"].get("idle_tools"):  # the rest's idle tools move at no cost to its output
                    take(lam * (idle if gross else idle_far) * get_r("tools", "reach", g) * reached("tools") * far_ * work, derate, 0.0, 1.0)
                take(lam * get_r("tools", "reach", g) * reached("tools") * max(0.0, far_ * work - cost), derate, 1.0, get_r("tools", "ceiling", g))
        realloc["raw_ai"][g][t] = even + got * y / sa_
        realloc["raw_rest"][g][t] = rest_even - cost * tw * sr * gain / (1 - s_)
        realloc["moved"][g][t] = cost / max((1 - s_) * work, EPS)
        realloc["short"][g][t] = max(0.0, 1.0 - got / need)
        realloc["near_used"][g][t] = from_near / max(near * work, EPS)
        return {"W": U_g["W"], "D": U_g["D"] + got * y / (sa_ * td * gain)}  # entered as unfaded tool-equivalents

    lg = cfg["china"]["litho_group"]
    exog = {"m0": {s["name"]: np.zeros(T) for s in parts}, "a": {s["name"]: np.zeros(T) for s in parts}} if policy else base["exog"]

    # kappa_mode capacity_need: litho shortfall is measured against the litho throughput the baseline used.
    by_need = cfg["model"].get("kappa_mode", "uptime_ratio") == "capacity_need"
    N = {g: {"W": gs["n0"], "D": gs.get("n0_D", 0.0)} for g, gs in groups.items()}  # dom_n0 (D339): the domestic stock at t=0
    mode = cfg["model"].get("bottleneck_mode", "min")
    # model.hbm_cap (D-RS-HBM-01): off, the HBM groups leave the bottleneck, in the loop only (D-RS-HBM-01a): the t=0 calibration
    # (output0, chips0, the t=0 utilisation, rate0) stays on the capped basis
    hcap = hbm_cap_on(cfg["model"])
    _, chips0, output0, util, _ = _chain_output(p, groups, N, N, lg, 0, mode=mode)  # with the whole t=0 fleet up
    u0 = util
    if bu_cal:  # model.bu_calib reported (D-RS-BU-01): the set-up's wear at the calibrated utilisation (k from its own util)
        k0 = _bu_k(util, chain_c, ustar)
        u0 = {g: min(1.0, k0[g] * util[g]) for g in groups}
    for s in parts:
        if s["flow"]:
            s["f0"] = s["n"] * s["tools"] * s["rate"] * u0[s["group"]]
        else:
            s["exposure"] = u0[s["group"]]
            s["f0"] = float((s["inst"] * s["q"]).sum()) * s["exposure"]
    # stock_def (flag, phase 7; research/Q4/model_handoff.md sections 1, 2, 6, 7): what the chip stock counts. all: every chip (the rule
    # before phase 7, and the default again since D-PILZ-MERGE-ALLCOMPUTE-01). fu (the default from phase 7 to the merge; variant
    # stock_fu_t2k): the frontier-usable (FU) stock: accelerators in clusters of at least model.fu_threshold (T1k | T2k | T10k)
    # owned or rented by organisations that train or serve frontier-class models, plus compute rented abroad. Its starting stock is
    # conv.fu.N_Z0_quarters.<T> quarters of t=0 output, and what enters it is weighted by its FU share `w`: domestic output, and with it
    # the stockpile of foreign-made dies (domestic output: Q6), by conv.fu.share_new.<T>; licensed and smuggled imports by
    # nonfab.<k>.fu_share.<T>; rented compute by nonfab.rented.fu_share. Retirement, the scarcity response, efficiency by cohort, power
    # and compute then run on the counted stock as they run on every chip under all; out["made"], out["inflow"] and out["nonfab"] stay
    # every chip (what China adds). The chips left out are the scattered pool (_scattered), read only by compute in use.
    # stock_def fu_pen (D-PILZ-ALLCOMPUTE-02; stock_pen): the FU stock's rules, with what it leaves out counted at the per-draw value d
    # of model.small_cluster_d (row: conv.small_cluster_value; s1..s3: small_cluster_d) (weights and starting stock through pen_w; the
    # scattered pool keeps the rest).
    fu = cfg["model"].get("stock_def", "all") in ("fu", "fu_pen")
    pen = stock_pen(cfg["model"], p)
    tier = cfg["model"].get("fu_threshold", "T2k")
    nf = nonfab_keys(cfg["model"])
    w = {k: 1.0 for k in ("made",) + nf}
    if fu:
        w = dict(
            made=p[f"conv.fu.share_new.{tier}"],
            licensed=p[f"nonfab.licensed.fu_share.{tier}"],
            smuggled=p[f"nonfab.smuggled.fu_share.{tier}"],
            stockpile=p[f"conv.fu.share_new.{tier}"],
            rented=p["nonfab.rented.fu_share"],
        )
        if COMPLIANT in nf:
            w[COMPLIANT] = p[f"nonfab.compliant.fu_share.{tier}"]
        w = {k: pen_w(v, pen) for k, v in w.items()}
    n0 = p[f"conv.fu.N_Z0_quarters.{tier}"] if fu else p["conv.N_Z0_quarters"]
    # stock_scope (flag, phase 8, Q18; Q4-P03, Q4-P07, research/Q4/model_handoff.md section 2): with_offshore (default):
    # the stock includes compute rented abroad, as above. in_china (variant stock_in_china): the stock in China only: the starting stock
    # is conv.N_Z0_quarters.in_china (stock_def all) or conv.fu.N_Z0_quarters.T2k.in_china (stock_def fu; the handoff gives the in-China
    # FU reading at the 2,000 threshold only), and compute rented abroad is left out: no leased part of the starting stock and no rented
    # stream (so the remote-access rule and lease terminations have nothing to act on). Each chip in China counts as under the default.
    in_china = cfg["model"].get("stock_scope", "with_offshore") == "in_china"
    n_all = p["conv.N_Z0_quarters"]  # every chip of the starting stock (the scattered pool's starting point under fu)
    if in_china:
        assert not fu or tier == "T2k", f"stock_scope in_china has no in-China frontier-usable starting stock at {tier} (Q4 gives T2k only)"
        n_all = p["conv.N_Z0_quarters.in_china"]
        n0 = p["conv.fu.N_Z0_quarters.T2k.in_china"] if fu else n_all
    if pen is not None:  # stock_def fu_pen: the starting stock's scattered part at the discount
        n0 = n0 + pen * (n_all - n0)
    # stock_idc high (variant, phase 7; Q4 section 2): IDC counts about 1.4-1.6 times Epoch's cards into China, mostly Nvidia, so the
    # starting stock gains conv.idc_extra M H100e at conv.output_mh100e_q M H100e a quarter of t=0 output (under fu at the licensed
    # imports' FU share). none: the stock as researched.
    idc = p["conv.idc_extra"] / p["conv.output_mh100e_q"] if cfg["model"].get("stock_idc", "none") == "high" else 0.0
    if idc:
        n0 = n0 + idc * w["licensed"]
    # compliant_stock0 (flag, block DR item 3; block CC finding 1): in: the starting stock gains the licence-free compliant cards China
    # bought in 2025-26 (RTX Pro 6000D, RTX 5090D, RTX Pro 5000), conv.compliant_stock0 M H100e at conv.output_mh100e_q M H100e a quarter
    # of t=0 output, as the IDC upside is added. Epoch's data-centre count and Q4's split (domestic, smuggled, licensed) leave them out.
    # They are in China (so under stock_scope in_china too) and owned (not leased), and under fu they count at the compliant stream's
    # FU share nonfab.compliant.fu_share.<T> (the rest joins the scattered pool). none (variant compliant_stock0_none): the rule before.
    cs0 = p["conv.compliant_stock0"] / p["conv.output_mh100e_q"] if cfg["model"].get("compliant_stock0", "none") == "in" else 0.0
    if cs0:
        n0 = n0 + cs0 * (pen_w(p[f"nonfab.compliant.fu_share.{tier}"], pen) if fu else 1.0)
    absolute = cfg["model"].get("import_shape", "share") == "absolute"
    # Reach of a scenario's CHIPS lever by step (reach is this lever's own leak: cut_effectiveness is not applied again).
    # A measure beside the bill (block BILLS, D260) is its own lever on one stream: CHIPS_<stream> (rented, licensed, smuggled,
    # stockpile; mem for imported HBM) with its own lag:/impose_q: keys and its reach row reach:CHIPS_<stream>; without that key the
    # stream is the CHIPS lever's.
    lever_of = lambda k: f"CHIPS_{k}" if f"CHIPS_{k}" in c_A else "CHIPS"  # noqa: E731
    reach_row = lambda k, d: c_A.get(f"reach:{lever_of(k)}", d)  # noqa: E731
    chips_cut = (
        win(lever_of("mem")) * frac(lever_of("mem")) * p[reach_row("mem", "scenario.import_reach")] if cfg["model"].get("import_cut", False) else np.zeros(T)
    )
    # memory_tiers (flag): the HBM block as a memory block of three tiers. Domestic HBM is the chain above. Imported HBM is a
    # stock of mem.import_stock_q quarters of t=0 chip output and a flow of mem.import_flow of it a quarter (stockpiles and what
    # still arrives; reached by the CHIPS lever, like other non-fab supply). Capacity-tier memory is fitted to chips the
    # HBM tiers cannot supply, up to the share mem.alt_share_max of logic output, and such a chip counts as
    # inference share x value in inference + (1 - inference share) x value in training of a chip. Conventional capacity-tier
    # memory is there from the start (mem.alt_inference_value); a better tier (phase-change and other storage-class memory)
    # lifts the inference value to mem.alt_b_inference_value from mem.alt_b_start_yr over mem.alt_b_ramp_q. A start year past
    # the horizon is "not within the horizon". None of it is touched by a cut on HBM tools (unless model.alt_tier_tsv on, below).
    mem = None
    if cfg["model"].get("memory_tiers") and any(gs["chain"] == "hbm" for gs in groups.values()):
        inference = ramp(grid.year, grid.year[0], grid.year[-1], p["mem.inference_share"], max(p["mem.inference_share"], p["mem.inference_share_end"]))
        better = np.where(
            grid.year >= p["mem.alt_b_start_yr"], ramp(grid.year, p["mem.alt_b_start_yr"], p["mem.alt_b_start_yr"] + p["mem.alt_b_ramp_q"] / 4.0, 0.0, 1.0), 0.0
        )
        in_inference = p["mem.alt_inference_value"] + better * max(0.0, p["mem.alt_b_inference_value"] - p["mem.alt_inference_value"])
        # mem_basis (flag; FIX-083, block HBM2): logic (default), the stock and flow are in quarters of the logic chain's t=0 output, as
        # their evidence (B6) counts them; output (variant mem_basis_output, the rule before): of t=0 output, which the HBM chain limits.
        o_mem = min(x for g, x in chips0.items() if groups[g]["chain"] == "logic") if cfg["model"].get("mem_basis", "output") == "logic" else output0
        mem = dict(
            stock=p["mem.import_stock_q"] * o_mem,
            flow=p["mem.import_flow"] * o_mem * (1 - chips_cut),
            dt=dt,
            alt=np.full(T, p["mem.alt_share_max"]),
            alt_value=inference * in_inference + (1 - inference) * p["mem.alt_training_value"],
        )
        # mem_value (flag; block MEMT, from block RTL's finding M3): share (default), the value in inference falls as the capacity tier
        # exceeds the prefill share of the quarter's chips (_alt_value; mem.alt_prefill_share, mem.alt_decode_value); constant (variant
        # mem_value_constant, the rule before; also a config without the key): mem.alt_inference_value for every such chip.
        if cfg["model"].get("mem_value", "constant") == "share":
            mem.update(
                pre=p["mem.alt_prefill_share"],
                dec=p["mem.alt_decode_value"],
                inf=inference * np.ones(T),
                better=better,
                bv=p["mem.alt_b_inference_value"],
                tv=p["mem.alt_training_value"],
            )
        # alt_tier_tsv (flag; QV, block HBL section 4, block MEMT section 6; robustness only): on (variant alt_tier_tsv), the capacity
        # tier is a stacked part made on the HBM chain's back end (TSV etch and fill, liner deposition, thinning, bonding, metrology:
        # every group of the HBM chain), so in a scenario its cap mem["alt"][t] is scaled by min(1, min over those groups of the
        # scenario's chips / the baseline's at t) (_chain_output). The tier's baseline stays in mem.alt_share_max (no double counting:
        # hbm.backend_headroom's calibration leaves the 950PR out). off (default): none of it is touched by a cut on HBM tools.
        if cfg["model"].get("alt_tier_tsv", "off") == "on" and not policy:
            mem["tsv"] = {g: base["chips"][g] for g, gs in groups.items() if gs["chain"] == "hbm"}
        # nonhbm_count (flag, D-PILZ-BANDWIDTH-01): full, a chip the HBM tiers cannot supply is built with non-HBM memory (LPDDR-class,
        # HiBL) and counts at its full logic-die compute (CTS's treatment), not at the capacity tier's value, but China absorbs at most
        # nonhbm.demand_cap_mcards_yr million such chips a year (the demand limit; RTX-class cards are the analogy), each of
        # nonhbm.h100e_per_card0 H100e at t=0 and growing with compute per chip made: capc = cards a quarter x H100e a card / the t=0
        # output (conv.output_mh100e_q), in quarters of t=0 output a quarter. tier (default; the rule before; also a config without
        # the key): the capacity tier's value (_alt_value), no demand limit.
        mem.update(nonhbm_capc(p, cfg, T))
    # FIX-102 (D350): the starting stock is n0 quarters of t=0 OUTPUT, the baseline's chip_rate[0] (the chain's minimum WITH the memory
    # fill), the unit of every stream (start = chip_rate[0]) and of conv.N_Z0_quarters / conv.output_mh100e_q (2027Q1 domestic output).
    # output0 is that minimum without the memory input (HBM-bound under memory_tiers); the memory stock and flow keep it (FIX-083).
    # The baseline computes chip_rate[0] at t=0 with the whole t=0 fleet up, on a copy of the memory state (nothing stored changes); a
    # scenario reads its baseline's. Without memory tiers the two are equal.
    # stock0_basis (flag, D350a): rate (default, FIX-102) as above; output (variant stock0_basis_output, the rule before; the historical
    # chain steps): output0, the minimum without the memory input
    if cfg["model"].get("stock0_basis", "output") == "output":
        rate0 = output0
    else:
        if not policy:
            rate0 = base["rate0"]
        elif mem is not None and "capc" in mem:  # nonhbm_count full: the demand limit reads rate0 (nonhbm_rate0's fixed point)

            def _t0(m_):
                r_ = _chain_output(p, groups, N, N, lg, 0, mode=mode, mem=m_)
                return r_[2], m_["fitted"]

            rate0 = nonhbm_rate0(_t0, mem)
        else:
            rate0 = _chain_output(p, groups, N, N, lg, 0, mode=mode, mem=dict(mem) if mem is not None else None)[2]
    if mem is not None and "capc" in mem:
        mem["rate0"] = rate0  # nonhbm_count full: the limit in the run's units (a scenario's, its baseline's rate0)
    n_z = n0 * rate0  # chip stock, in quarters of t=0 output
    # eta_mode vintage: chips keep the efficiency they were made with; bins run from best to worst.
    effs = p["conv.eta_Z0"] * (1 - p["conv.gamma"] * np.linspace(0.0, 1.0, ETA_BINS))
    bins = np.zeros(ETA_BINS)
    bins[0] = n_z
    bin_hist = np.zeros((T, ETA_BINS))
    imports = cfg["model"].get("chip_imports", False)
    # baseline_growth (flag): compute per chip made (yield, node, design, share of the fleet on AI chips) grows by
    # conv.chip_growth_q a quarter, for the baseline and every scenario alike. The stock is then in compute units;
    # non-fab compute is not scaled by it.
    # chip_gain_form (flag, lane wafer pilz-5). lumped (default): as above. factors (variant chip_gain_factors): compute per chip made
    # is the product of a logic path lg_arr (the AI share of the logic fleet's wafers, die yield: more good dies, each needing its HBM
    # stack, in place of gain^s) and a design path dg_arr (package yield, compute per die area: in place of gain^(1 - s));
    # split_gain. conv.chip_growth_q and conv.chip_growth_tool_share are not read; chip_growth_cut refused.
    factors = chip_gain_form(cfg) == "factors"
    if not factors:
        chip_gain = _chip_grown(p, cfg, grid, np.arange(T) * dt) if cfg["model"].get("baseline_growth") in (True, "chip") else np.ones(T)
    else:
        lg_arr, dg_arr = split_gain(p, cfg, grid, T) if cfg["model"].get("baseline_growth") in (True, "chip") else (np.ones(T), np.ones(T))
        chip_gain = lg_arr * dg_arr
    pkg = pkg_mult(p, cfg, grid, T)  # pkg_penalty (flag; pkg_mult): 1 under none
    # chip_growth_cut (flag): the share conv.chip_growth_tool_share of that growth (node migration, yield learning on
    # multi-patterning) needs Western tools, so a scenario's roadmap slips: each quarter it advances by only
    # 1 - share x loss while the cut lasts. shortfall: loss is how far litho throughput falls short of what the baseline
    # used (so leaks, the service fade, failed parts and domestic tools all count). tools: loss is the cut on litho tool
    # imports. The slip is never made up; growth resumes at the baseline rate at the sunset. A share of 0 changes nothing.
    growth_cut = cfg["model"].get("chip_growth_cut", "none") != "none" and cfg["model"].get("baseline_growth") in (True, "chip")
    slip_mode = cfg["model"].get("chip_growth_cut", "none") if not policy and growth_cut else "none"
    # chip_growth_hbm (flag, block CGH). logic (default since block CGH): the share s =
    # conv.chip_growth_tool_share of the growth in compute per chip made (yield learning and node migration: more good dies from the
    # same logic capacity, each needing its HBM stack) raises the logic chain's chips only, the rest (design: compute per die) every
    # chip made. The bottleneck reads the logic chips x gain^s against the HBM chain and the memory tiers, so chip output, utilisation
    # and wear follow the chain that binds after that growth; made is that output x gain^(1 - s), and chip_rate (made / gain) that
    # output / gain^s. Where the HBM chain binds, only the design part counts. Bottleneck min only, and not under chip_growth_cut, whose
    # slipped roadmap is its own path (read from the flag, not this run's slip_mode, so that a scenario and its baseline read one
    # rule). all (variant chip_growth_hbm_all, the rule before; also a config without the key): compute per chip made grows at
    # conv.chip_growth_q whichever chain binds. bchina (numpy and kernel paths) computes both.
    hbm_logic = cfg["model"].get("chip_growth_hbm", "all") == "logic" and mode == "min" and not growth_cut
    slip_cut = cut(p[f"{lg}.tool_lever"], f"tool:{lg}") * new(groups[lg]["chain"], p[f"{lg}.tool_lever"], "tool") * np.ones(T) if slip_mode == "tools" else None
    slip = 0.0  # quarters of per-chip growth lost so far
    # import_rental access (flag): the share conv.rent_share of non-fab additions, and conv.rent_stock0 of the starting
    # stock, is compute leased abroad: access, not chips China owns. It is added and ages out as in the baseline whatever
    # the scenario; the CHIPS lever switches off its reach of the whole leased pool while the cut lasts, and the pool is
    # back when the cut ends. Leased compute is not in the pool of old chips a scenario can keep. Shares of 0 change nothing.
    # nonfab components (flag, phase 3): non-fab compute is four streams, each nonfab.<k>.share x baseline output at t=0, growing
    # at its own nonfab.<k>.growth_q: licensed imports, smuggled chips, the stockpile of foreign-made dies and HBM (a flow that
    # stops at nonfab.stockpile.end_yr) and compute rented abroad (access, not chips China owns: the leased pool of import_rental).
    # The CHIPS lever reaches each as far as nonfab.<k>.reach (no row: not at all). A scenario may carry licensed_add: from
    # concession_q on, the licensed stream's share rises by that much over concession.licensed_ramp_q quarters (an executive
    # concession on chip licensing; the record is a step in level, not a change of growth rate).
    # merged: the one stream conv.import_share / conv.import_growth_q above.
    components = imports and cfg["model"].get("nonfab", "merged") == "components"
    rule_step = T  # rented_rule: the step from which a remote-access rule is in force (never)
    # rented_us_migration (flag, D-RS-USS-01; model/us_migration.py): share, the baseline also keeps the rented stream before the
    # rule's cut (rented_nr), for the leased pool with no rule that sets what the rule removed. none (default): nothing kept or read.
    usm = policy and us_migration.on(cfg["model"])  # rented_us_migr_m: the state of m (us_migration.rows)
    rented_nr = None
    dr = None  # demand_response (block DR): off, or this scenario's response (demand_setup)
    if components:
        quarters_ = np.arange(T) * dt
        # licensed_state (flag, phase 4): licensed imports are in one of two states, not a uniform draw over both. ration: Beijing
        # rations purchases (the record). fill: the US cap fills. mixed (default): the state is drawn, fill with probability
        # nonfab.licensed.fill_prob. A licensing concession acts within the state (licensed_add_ration, licensed_add_fill).
        # uniform: the one row nonfab.licensed.share over its whole range (phase 3).
        lic, state = p["nonfab.licensed.share"], cfg["model"].get("licensed_state", "uniform")
        add = lambda: val(c_A["licensed_add"])
        if state != "uniform":
            state = state if state != "mixed" else "fill" if p["nonfab.licensed.u"] < p["nonfab.licensed.fill_prob"] else "ration"
            lic = p[f"nonfab.licensed.share_{state}"]
            add = lambda: p[f"{c_A['licensed_add']}_{state}"] if isinstance(c_A["licensed_add"], str) else c_A["licensed_add"]
        streams = {k: (lic if k == "licensed" else p[f"nonfab.{k}.share"]) * (1 + p.get(f"nonfab.{k}.growth_q", 0.0)) ** quarters_ for k in NONFAB}
        # nonfab_growth two_phase (flag, phase 7; research/Q4/Q6/model_handoff.md sections 1-2): rented and smuggled compute grow at
        # nonfab.<k>.growth_q_near for the first four quarters (to 2027Q4) and at nonfab.<k>.growth_q_late after. single: one rate
        # nonfab.<k>.growth_q (phase 3).
        if cfg["model"].get("nonfab_growth", "single") == "two_phase":
            for k in ("rented", "smuggled"):
                streams[k] = (
                    p[f"nonfab.{k}.share"]
                    * (1 + p[f"nonfab.{k}.growth_q_near"]) ** np.minimum(quarters_, 4.0)
                    * (1 + p[f"nonfab.{k}.growth_q_late"]) ** np.maximum(quarters_ - 4.0, 0.0)
                )
        # smuggled_anchor (flag, D-PILZ-SMUGGLING-01): world, the smuggled stream is a share of global AI-chip volume by quarter
        # (smuggled_world_stream: nonfab.smuggled.world_share in 2026, drifting at world_drift_near / _late, x the West core's world
        # shipments in H100e), so it grows with world output; fab (the rule before, and a config without the key): the share rows
        # above, a multiple of 2027Q1 domestic output. The lever's and the measures' reach and the demand response act on it as before.
        if smuggled_anchor(cfg) == "world":
            streams["smuggled"] = smuggled_world_stream(p, cfg, grid)
        # licensed_cap (flag, phase 7; Q6 section 2), in a drawn state: the ration level grows at nonfab.licensed.growth_q_ration; the fill
        # state is the flow nonfab.licensed.share_fill, flat, until the cumulative flow reaches the cap nonfab.licensed.cap (below), then
        # nothing. false: both states grow at nonfab.licensed.growth_q, with no cap (phase 4). uniform (phase 3) has no state and no cap.
        capped = licensed_cap_mode(cfg) is not None and state != "uniform"
        if capped:
            streams["licensed"] = lic * (1 + (p["nonfab.licensed.growth_q_ration"] if state == "ration" else 0.0)) ** quarters_
        streams["stockpile"] = streams["stockpile"] * (grid.year < p["nonfab.stockpile.end_yr"])
        # compliant stream (flag; block CC): licence-free export-compliant cards (RTX Pro 6000D, RTX Pro 5000, RTX 5090D,
        # RTX PRO 5500: below the ECCN 3A090/4A090 thresholds, so no licence): nonfab.compliant.share x baseline output at t=0, growing at
        # nonfab.compliant.growth_q_near for the first four quarters (2027) and nonfab.compliant.growth_q_late after, in the baseline and
        # every scenario alike. No measure reaches them (no nonfab.compliant.reach row: the CHIPS lever and the measures leave them whole);
        # under stock_def fu they enter at nonfab.compliant.fu_share.<T> (no HBM, no fast interconnect). none (variant compliant_none):
        # no such stream (the rule before).
        if COMPLIANT in nf:
            streams[COMPLIANT] = (
                p["nonfab.compliant.share"]
                * (1 + p["nonfab.compliant.growth_q_near"]) ** np.minimum(quarters_, 4.0)
                * (1 + p["nonfab.compliant.growth_q_late"]) ** np.maximum(quarters_ - 4.0, 0.0)
            )
        # rented_rule drawn (flag, phase 7; Q6 section 2): a US remote-access rule, outside the bill. In the draws where
        # nonfab.rented.rule_u < nonfab.rented.rule_prob it takes effect nonfab.rented.rule_enact_q + nonfab.rented.cut_lag_q quarters after
        # 2027Q1 and removes nonfab.rented.rule_reach of the rented stream from then on, and of the leased pool at once (in the loop), in
        # the baseline and every scenario alike. none: no such rule (phase 3). The bill's CHIPS lever keeps nonfab.rented.reach.
        # enacted (variant rasa_enacted; block RASA, D260): the rule in every draw, as if RASA were law in both arms.
        rule_mode = cfg["model"].get("rented_rule", "none")
        if rule_mode == "enacted" or (rule_mode == "drawn" and p["nonfab.rented.rule_u"] < p["nonfab.rented.rule_prob"]):
            sfx = ".RASA" if rule_mode == "enacted" and "nonfab.rented.rule_enact_q.RASA" in p else ""  # RASA's own timing rows
            rule_step = grid.steps(p["nonfab.rented.rule_enact_q" + sfx] + p["nonfab.rented.cut_lag_q" + sfx])
            if usm:
                rented_nr = streams["rented"]
            streams["rented"] = streams["rented"] * np.where(steps_ >= rule_step, 1.0 - p["nonfab.rented.rule_reach"], 1.0)
        if in_china:  # stock_scope in_china: compute rented abroad is not in the stock
            streams["rented"] = np.zeros(T)
            rented_nr = None
        # nonfab_unit (flag, D-RS-F1R-01; nonfab_unit above): the share rows are written in nonfab.x_unit_mh100e (0.30M H100e a
        # quarter); under output every stream is converted to the model's unit, conv.output_mh100e_q on this draw (a concession's
        # addition below is a ratio to the licensed share, so it follows; the cap is converted at the same unit).
        nf_scale, cap_unit = nonfab_unit(p, cfg)
        if nf_scale != 1.0:
            streams = {k: v * nf_scale for k, v in streams.items()}
            if rented_nr is not None:
                rented_nr = rented_nr * nf_scale
        risen = np.zeros(T)
        if not policy and "licensed_add" in c_A:
            risen = np.clip(np.cumsum(eased) * dt / max(p["concession.licensed_ramp_q"], dt), 0.0, 1.0)
            streams["licensed"] = streams["licensed"] * (1 + add() * risen / lic)
        # licensed_hk_stock land (flag; D-PILZ-MERGE-H200-02): in every run (the baseline too), the admitted part of the Hong Kong H200
        # stock lands evenly over 2027 IN PLACE of the scheduled licensed flow (the same inventory, D-RS-FILL237-01d's netting), before the cap
        hk = (
            licensed_stock_flow(np.ones(T, bool), hk_stock_q(p, cap_unit), grid.steps(HK_STOCK_LAND_Q), dt)
            if licensed_hk_stock(cfg) == "land"
            else None
        )
        if not policy and "licensed_stock" in c_A:  # D-RS-FILL237-01/01d: a one-off stock released with the concession, netted, before the cap
            assert cap_unit is not None, "licensed_stock needs the cap's unit (nonfab_unit)"
            stock = val(c_A["licensed_stock"])
            if hk is not None and c_A["licensed_stock"] == "h200.hk_stock_m":  # D-PILZ-MERGE-H200-02: the fold releases the rest
                stock = stock * (1.0 - p["h200.hk_admit_2027"])
            stock_q = stock * val(c_A["licensed_stock_per_unit"]) / cap_unit
            # D-RS-FILL237-01d: in place of the scheduled flow in the landing quarters (the same inventory), not on top
            # D-RS-FILL238-02: licensed_stock_start_q (quarters after 2027Q1): the window opens at that step in every run, not at the fold
            land_from = steps_ >= grid.steps(val(c_A["licensed_stock_start_q"])) if "licensed_stock_start_q" in c_A else eased
            fold = licensed_stock_flow(land_from, stock_q, grid.steps(val(c_A["licensed_stock_land_q"])), dt)
            streams["licensed"] = np.maximum(streams["licensed"], fold if hk is None else fold + hk)  # disjoint chips: they add
            hk = None
        if hk is not None:
            streams["licensed"] = np.maximum(streams["licensed"], hk)
        if capped and (state == "fill" or licensed_cap_mode(cfg) == "all"):
            # The cap (M H100e) in quarters of t=0 output at cap_unit M H100e a quarter (nonfab_unit: conv.output_mh100e_q, the draw's,
            # by default from D-RS-F1R-01; nonfab.x_unit_mh100e, Q6's 0.30, the rule before). It binds on the
            # stream before the CHIPS lever's reach, and on a concession's addition too; in both states (FX11,
            # AR11 #3: the US caps every licensed export) under licensed_cap all, in the fill state only under true (the rule before).
            # licensed_cap_rise (flag, phase 8; Q16): concession (default), the cap is an executive (BIS) rule and past
            # concessions were licensing loosenings, so a licensing concession also raises the cap by concession.cap_rise of it, on the
            # concession's own ramp (concession.licensed_ramp_q), in whichever state the cap binds (licensed_cap_mode). none (variant
            # licensed_cap_fixed): the cap rises only with US sales and a concession never raises it (phase 7, Q6).
            cap = p["nonfab.licensed.cap"] / cap_unit
            if cfg["model"].get("licensed_cap_rise", "none") == "concession" and risen.any():
                cap = cap * (1 + p["concession.cap_rise"] * risen)
            room = cap - np.concatenate(([0.0], np.cumsum(streams["licensed"] * dt)[:-1]))
            streams["licensed"] = np.minimum(streams["licensed"], np.maximum(room, 0.0) / dt)
        dr = demand_setup(p, cfg, grid, policy, state, capped, c_A, risen, T)
        reach = {
            k: win(lever_of(k)) * frac(lever_of(k)) * p.get(reach_row(k, f"nonfab.{k}.reach"), 0.0) if cfg["model"].get("import_cut", False) else np.zeros(T)
            for k in nf
        }
        if COMPLIANT in reach:  # FX11 (AR11 #7): no lever reaches the licence-free compliant cards (D265), whatever keys a scenario carries
            reach[COMPLIANT] = np.zeros(T)
        rent_lever = runoff_lever(reach["rented"], T) + (lever_of("rented") != "CHIPS",)  # rented_runoff: the lever's own clock
        # A remote-access measure in the bill's arm (CHIPS_rented) and the drawn rule in both arms reach the same leased compute: the
        # scenario keeps 1 - max(a, b) of it where the baseline keeps 1 - b, so its cut relative to the baseline is that ratio's complement.
        if lever_of("rented") != "CHIPS":
            b = np.where(steps_ >= rule_step, p["nonfab.rented.rule_reach"], 0.0)
            reach["rented"] = 1.0 - (1.0 - np.maximum(reach["rented"], b)) / (1.0 - b)
    rental = imports and (components or cfg["model"].get("import_rental", "owned") == "access")
    assert not rental or cfg["model"].get("eta_mode", "stock") != "vintage", "leased compute does not track efficiency classes"
    rent_share = p["conv.rent_share"] if rental and not components and not in_china else 0.0
    rent_cut = reach["rented"] if components else chips_cut  # the lever's reach of the leased pool
    rent = 0.0  # leased pool on the baseline's path (a scenario reads its reach of it from the baseline run)
    retire = cfg["model"].get("retire_mode", "constant")
    if rental:
        # the leased part of the starting stock: conv.rent_stock0 of every chip (researched as including offshore compute). The offshore
        # stock keeps its quantity under fu (counted at nonfab.rented.fu_share) and under the IDC upside (the extra cards are in China):
        # rent_stock0 x conv.N_Z0_quarters x that share, as a share of the starting stock, all of it at most (the rows are drawn apart).
        # Phase 7 reading, logged in docs/phase7/deviations/q4q6.yaml.
        # rent_fu_bound (flag, FX13): record (default): under stock_def fu the share is at most
        # conv.fu.rent_share_max.<T>, the largest offshore share of the frontier-usable stock Q4's record allows (its offshore high
        # against the in-China frontier-usable stock's low corner), since the three rows, drawn apart, can give the leased pool the
        # whole FU stock. one (variant rent_fu_bound_one, the rule before): at most all of it.
        rent0 = p["conv.rent_stock0"]
        if fu or idc or cs0:  # the leased part keeps its quantity: the added cards are owned, in China
            top = p[f"conv.fu.rent_share_max.{tier}"] if fu and cfg["model"].get("rent_fu_bound", "one") == "record" else 1.0
            rent0 = min(top, rent0 * (p["conv.N_Z0_quarters"] * w["rented"] / n0))
        if in_china:  # stock_scope in_china: no leased part of the starting stock
            rent0 = 0.0
    if rental and retire not in ("lifetime", "split"):
        rent = rent0 * n_z
        n_z = n_z - rent  # n_z is the owned stock from here on
    # rented_termination (flag, phase 7; Q6 section 2): operators end leases, so the leased pool decays by nonfab.rented.termination_yr
    # a year, in the baseline and every scenario alike (a scenario reads the pool from the baseline). false: no such drain (phase 3).
    drain = (1 - p["nonfab.rented.termination_yr"]) ** grid.dt_yr if rental and components and cfg["model"].get("rented_termination", False) else 1.0
    # rented_runoff (above runoff_table): the covered pool that existed before a rule runs off, each rule on its own clock (the drawn
    # rule from rule_step at its reach, 0 where it is not drawn; a scenario's own lever from its window); none: the step below
    ro = runoff_table(p, cfg["model"], dt, T, retire in ("lifetime", "split")) if rental and components and runoff_mode(cfg["model"]) != "none" else None
    if ro is not None:
        rb_ro = p["nonfab.rented.rule_reach"] if rule_step < T else 0.0
        ms_ro = None if policy else rent_lever
        pre_b = pre_a = rent  # retire_mode constant: the part of the pool that entered before each rule's step
    # retire_mode lifetime (flag): the starting stock is N_Z0_quarters of output0, spread evenly over
    # ages up to N_Z0_quarters, or up to one lifetime if that is shorter. In the second case (most
    # draws) it is all gone after one lifetime, faster than under a constant rate.
    # retire_mode split (flag, phase 7): age bins up to conv.life_max_q (beyond it everything retires), the starting stock spread over
    # them as under lifetime; the bins no chip reaches within the horizon are left out.
    by_age = None
    if retire in ("lifetime", "split"):
        assert cfg["model"].get("eta_mode", "stock") != "vintage", f"retire_mode {retire} does not track efficiency classes"
        if retire == "lifetime":
            life = max(1, int(round(1.0 / p["conv.rho"] / dt)))
        else:
            life = max(1, int(round(p["conv.life_max_q"] / dt)))
        built_over = min(life, max(1, int(round(p["conv.N_Z0_quarters"] / dt))))
        if retire == "split":
            life = min(life, built_over + T)
        by_age = np.zeros(life)
        by_age[:built_over] = n_z / built_over
        profile = np.zeros(life)  # the age profile of the starting stock (the scattered pool's too)
        profile[:built_over] = 1.0 / built_over
        # stock_age young (flag): the stock was acquired at a rate growing by conv.stock_growth_q a quarter up to
        # 2027Q1, so each older quarter holds less (as west._sites does with west.gate0). 0 is the even spread.
        if cfg["model"].get("stock_age", "even") == "young":
            young = (1 + p["conv.stock_growth_q"] * dt) ** -np.arange(built_over, dtype=float)
            by_age[:built_over] = n_z * young / young.sum()
            profile[:built_over] = young / young.sum()
        if rental:  # the leased part of the starting stock has the age profile of the rest
            rent = rent0 * by_age
            by_age = by_age - rent
            n_z = n_z - rent.sum()
    # retire_mode split (flag, phase 7; research/Q4/model_handoff.md sections 3-4): retirement split into physical and economic. Every
    # age loses conv.rho_phys a quarter (unrepaired physical loss), and chips leave for economic reasons on a logistic in age centred on
    # the economic life L = conv.life_econ_q with standard deviation L/4 (no cliff): survival S(a) = 1 / (1 + exp((a - L) / s)),
    # s = (L/4) sqrt(3)/pi, so a bin's economic survival over a step is S(a + dt) / S(a). Scarcity acts on economic retirement only:
    # under scarce_life (china or both) a scenario short of chips stretches L to L (1 + lambda s_t), lambda = k / (1 - k), k =
    # conv.keep_share, with s_t = max(0, 1 - N_Z / N_Z(baseline)) at the step before (0 in the baseline); L is capped at conv.life_max_q.
    # This replaces the kept old chips of retire_mode lifetime (the rule before, which keeps them).
    if retire == "split":
        ages = np.arange(life) * dt
        k_keep = p["conv.keep_share"]
        lam = (k_keep / (1 - k_keep) if k_keep < 1 else np.inf) if cfg["model"].get("scarce_life", "none") != "none" else 0.0

        def survival(L):
            """Survival over one step by age bin (physical and economic) at an economic life L; the oldest bin leaves."""
            L = min(L, p["conv.life_max_q"])
            s = L / 4 * math.sqrt(3) / math.pi
            log_s = lambda a: -np.logaddexp(0.0, (a - L) / s)  # noqa: B023
            f = (1 - p["conv.rho_phys"]) ** dt * np.exp(log_s(ages + dt) - log_s(ages))
            f[-1] = 0.0
            return f

        surv0 = survival(p["conv.life_econ_q"])  # no scarcity: the baseline's, and the leased pool's in every run
        surv_hist = np.zeros((T, life))  # survival by bin over each step (efficiency by cohort)
        by_age_hist = np.zeros((T, life))  # output only (D-RS-TF-04): the stock by age bin before each step's survival
    # scarce_life_held (flag, D-RS-FIX2-03a): true (the default in configs/toy.yaml): the chips the stretch keeps are their own cohort
    # (stretch, by age bin), and where the stock is above the baseline's the excess leaves them first, youngest first, before the
    # response's (FX16): the stretch restores, never over-restores. false: the rule before (variant scarce_life_unheld), as an absent
    # key reads (D-RS-FIX2-04).
    stretch = np.zeros_like(by_age) if retire == "split" and lam and not policy and cfg["model"].get("scarce_life_held", False) else None
    # scarce_life (flag): chips past 1/rho stay available up to conv.life_max_q, and a scenario keeps them in
    # service for the share conv.keep_share of the chips it is short of the baseline. Never above the baseline.
    # (retire_mode lifetime only: under split the scarcity response is the stretch of the economic life.)
    old = None
    if by_age is not None and retire == "lifetime" and cfg["model"].get("scarce_life", "none") != "none":
        old = np.zeros(max(0, int(round(p["conv.life_max_q"] / dt)) - life))
    # old_power cost (flag): a kept chip needs conv.old_power_x times the power of another chip for the same compute.
    # Power goes to the other chips first; old ones are kept only as far as the rest can run them. 1 is par.
    old_cost = old is not None and not policy and cfg["model"].get("old_power", "par") == "cost"
    kept_hist = np.zeros(T)
    kept_share = np.zeros(T)  # of the pool of old chips, the share in service (eta_mode cohort)
    entered = np.zeros(T)  # domestic output that enters the counted stock, by step (stock_def fu: at its FU share)
    scattered_in = np.zeros(T)  # stock_def fu: what enters the scattered pool instead, by step

    # rented_us_migration (D-RS-USS-01): the leased pool as it starts (the loop changes `rent`), for the pool with no rule
    usm_key = usm  # the baseline under share always carries out["rented_us"] (zeros where the rule removes nothing)
    usm = usm and rented_nr is not None and rental
    rent_init = np.array(rent, dtype=float, copy=True) if usm else None
    z = lambda: np.zeros(T)
    out = dict(
        N_Z=z(),
        slip=z(),
        W_L=z(),
        H=z(),
        eta=z(),
        litho_raw=z(),
        litho_need=z(),
        chip_rate=z(),
        inflow=z(),
        made=z(),
        rented=z(),
        mem_drawn=z(),
        mem_fitted=z(),
        mem_counted=z(),
        exog=exog,
        rate0=rate0,
        U={g: {"W": z(), "D": z()} for g in groups},
        N={g: {"W": z(), "D": z()} for g in groups},
        util={g: z() for g in groups},
        wear_util={g: z() for g in groups},
        chips={g: z() for g in groups},
        Q={s["name"]: z() for s in parts},
        S={s["name"]: z() for s in parts},
        a={s["name"]: z() for s in parts},
        m={s["name"]: z() for s in parts},
        installed={s["name"]: z() for s in parts},
        slots={s["name"]: z() for s in parts},
        A={g: gs["A"] for g, gs in groups.items()},
        bind=[],
        limit={g: [] for g in groups},
        nonfab={k: z() for k in nf},
        side=[],
        hbm_side=z(),
        # output only (D-RS-TF-03d): the parts-limited uptime before the floor, and the tool count each part's wear reads
        U_unfloored={g: {"W": z(), "D": z()} for g in groups},
        wear_tools={s["name"]: z() for s in parts},
        # output only (D-RS-TF-03f): at the point of use, the exposure each cohort part's failures read, the running tools each
        # flow part's drain reads, and the slot's tools and the part's can_run they were computed from
        exposure_used={s["name"]: z() for s in parts},
        running_used={s["name"]: z() for s in parts},
        up_used={s["name"]: z() for s in parts},
        can_run_used={s["name"]: z() for s in parts},
        # output only (D-RS-TF-04h): each flow part's drain, its pool before the drain, and n x rate
        drain={s["name"]: z() for s in parts},
        pool_pre={s["name"]: z() for s in parts},
        drain_rate={s["name"]: z() for s in parts},
        raw_U={g: z() for g in groups},
    )  # output only (D-RS-TF-03i): each group's running capacity, _raw on the whole fleet's U

    # litho_uptime_floor (flag; QV; robustness only): record (variant litho_uptime_floor), the litho group's
    # Western scanners running as the parts channels leave them (U/N) are at least litho.uptime_floor of the fleet for the first
    # litho.uptime_floor_q quarters after the cut starts, the lowest annual utilisation of SMIC and YMTC through 2026Q1 with US-origin
    # service gone (campaign 15, D-HC-37); after them the uptime falls as the parts leave it. The fade is not floored, and the parts'
    # pools and wear keep the unfloored count (U_parts): the record's fabs ran on supply outside the parts rows' channels. off (default).
    floor_on = cfg["model"].get("litho_uptime_floor", "off") == "record"
    # response_cap held (FX16; demand_setup): the response's surviving chips by cohort, laid out as the stock (by_age, or one number)
    resp = None if dr is None or not dr["held"] else (0.0 if by_age is None else np.zeros_like(by_age))
    floor_end = first + grid.steps(p["litho.uptime_floor_q"]) if floor_on else 0
    for t in range(T):
        U, up_by = {}, {}
        U_parts = {g: {} for g in groups}
        for g in groups:
            U[g] = {}
            for v in "WD":
                n_tools = N[g][v]
                mine = [s for s in parts if s["group"] == g and s["vintage"] == v]
                # slot -> tools that slot can keep running; tools that no part of the slot covers need none
                up = {}
                for slot in {s["slot"] for s in mine}:
                    up[slot] = max(0.0, 1.0 - sum(s["share"] for s in mine if s["slot"] == slot)) * n_tools
                for s in (s for s in mine if not s["flow"]):
                    out["exposure_used"][s["name"]][t] = s["exposure"]  # output only (D-RS-TF-03f): what _step_cohort reads
                    out["a"][s["name"]][t], out["m"][s["name"]][t] = _step_cohort(s, s["n"] * s["share"] * n_tools, t, policy, rng)
                    s["can_run"] = min(s["share"] * n_tools, floor_tools(s["inst"].sum() / s["n"], whole_tools[g]))
                    up[s["slot"]] += s["can_run"]
                u_pre = min([n_tools] + [up[s["slot"]] for s in mine if not s["flow"]])
                for s in (s for s in mine if s["flow"]):
                    wanted = s["share"] * u_pre  # only tools that are otherwise up use consumables
                    a, m, supplied = _receive_flow(s, wanted, s["pool_per_slot"] * s["n"] * s["share"] * n_tools, util[g], t, policy)
                    out["a"][s["name"]][t], out["m"][s["name"]][t] = a, m
                    s["can_run"] = min(wanted, floor_tools(supplied, whole_tools[g]))
                    up[s["slot"]] += s["can_run"]
                U[g][v] = min([u_pre] + list(up.values()))
                out["U_unfloored"][g][v][t] = U[g][v]  # output only (D-RS-TF-03d)
                up_by[g, v] = up
                U_parts[g][v] = U[g][v]
                if floor_on and v == "W" and g == lg and t < floor_end:  # litho_uptime_floor record (QV): the record's floor
                    U[g][v] = max(U[g][v], p["litho.uptime_floor"] * n_tools)
                if v == "W":
                    short = n_tools - U[g][v] > 1.0 + EPS
                    out["limit"][g].append(min(up, key=up.get) if short and up else "")
                out["U"][g][v][t], out["N"][g][v][t] = U[g][v], n_tools

        for g in groups:  # output only (D-RS-TF-03i): W and D weighted by their per-tool rates, as the throughput reads them
            out["raw_U"][g][t] = _raw(groups[g], U[g], t)
        # fleet_split: from here on the chain is the AI subfleet's (UA); wear and the part pools stay the whole fleet's (U)
        UA = {g: allocate(g, U[g], N[g], up_by, t) for g in groups} if split_on else U
        # Litho uptime drives process intensity (kappa) and chip efficiency (eta).
        out["litho_raw"][t] = _litho_raw(groups, UA, lg, t)
        # capacity_need: litho falls short when its throughput drops below what the baseline used.
        need = (out["litho_raw"][t] if policy else base["litho_need"][t]) if by_need else None
        if factors:  # chip_gain_form factors: the logic path
            lgain = lg_arr[t] if hbm_logic else None
        else:
            lgain = chip_gain[t] ** p["conv.chip_growth_tool_share"] if hbm_logic else None
        cap, chips, chip_rate, util, down = _chain_output(p, groups, UA, N, lg, t, need, mode, mem, lgain, hcap)
        # output only (D-RS-TF-03): the side bottleneck mode min binds on, the weakest logic group or "hbm" (the weakest HBM group plus
        # the outside memory), and the HBM side's chips (grown units as chips); read by tests, by nothing in the model
        hbm_g = [c for g, c in chips.items() if groups[g]["chain"] == "hbm"]
        out["hbm_side"][t] = min(hbm_g) + (mem.get("extra", 0.0) if mem is not None else 0.0) if hbm_g else np.inf
        weak = min((g for g in groups if groups[g]["chain"] != "hbm"), key=chips.get)
        out["side"].append(weak if not hcap or chips[weak] <= out["hbm_side"][t] else "hbm")  # hbm_cap off: never the HBM side
        out_l = chip_rate  # chip_growth_hbm logic: the output in grown logic units
        if hbm_logic:
            chip_rate = out_l / lgain
        if mem is not None:
            mem["stock"] = max(0.0, mem["stock"] + (mem["flow"][t] - mem["drawn"]) * dt)
            out["mem_drawn"][t], out["mem_fitted"][t] = mem["drawn"], mem["fitted"]
            out["mem_counted"][t] = mem["counted"]  # D-PILZ-BANDWIDTH-01, output only: the non-HBM chips' counted compute
            if hbm_logic:  # FX13 (AR13 F5): the fitted memory in chip_rate's units (ungrown), as phase2's mem_fitted_share divides
                out["mem_fitted"][t] = mem["fitted"] / lgain
                out["mem_counted"][t] = mem["counted"] / lgain
        out["W_L"][t] = min(c for g, c in cap.items() if groups[g]["chain"] == "logic")
        out["H"][t] = min([c for g, c in cap.items() if groups[g]["chain"] == "hbm"] or [np.nan]) * p["conv.y_H"]
        out["eta"][t] = p["conv.eta_Z0"] * (1 - p["conv.gamma"] * down)
        if rental:  # leased compute in reach: the baseline's pool, less what the CHIPS lever switches off
            if ro is not None:  # rented_runoff: each cohort weighted by what the rules leave of it (runoff_weights)
                out["rented"][t] = _runoff_read(
                    t, rent, pre_b, pre_a, ro, rule_step, rb_ro, ms_ro, policy, base["rented"][t] if not policy else 0.0, rent_cut[t]
                )
            else:
                if policy and t == rule_step:  # rented_rule: the leased pool loses the rule's reach when it takes effect
                    rent = rent * (1 - p["nonfab.rented.rule_reach"])
                out["rented"][t] = np.sum(rent) if policy else base["rented"][t] * (1 - rent_cut[t])
            n_z = n_z + out["rented"][t]
        if stretch is not None and n_z > base["N_Z"][t]:
            # scarce_life_held (D-RS-FIX2-03a): the excess over the baseline leaves the stretch's kept chips first, youngest first
            rem, removed = n_z - base["N_Z"][t], 0.0
            for c in range(by_age.size):
                if rem <= 0:
                    break
                take = min(stretch[c], rem)
                stretch[c], by_age[c] = stretch[c] - take, by_age[c] - take
                rem, removed = rem - take, removed + take
            n_z = n_z - removed
        if dr is not None and dr["held"] and n_z > base["N_Z"][t]:
            # response_cap held (FX16; demand_setup): the stock after retirement above the baseline's: the excess leaves the response's
            # surviving chips, youngest cohort first, at most all of them
            rem, removed = n_z - base["N_Z"][t], 0.0
            if by_age is None:
                take = min(resp, rem)
                resp, removed = resp - take, removed + take
            else:
                for c in range(by_age.size):
                    if rem <= 0:
                        break
                    take = min(resp[c], rem)
                    resp[c], by_age[c] = resp[c] - take, by_age[c] - take
                    rem, removed = rem - take, removed + take
            n_z = n_z - removed
        kept = min(p["conv.keep_share"] * max(0.0, base["N_Z"][t] - n_z), old.sum()) if old is not None and not policy else 0.0
        out["N_Z"][t], out["chip_rate"][t] = n_z + kept, chip_rate
        n_z = n_z - out["rented"][t] if rental else n_z  # from here on, the owned stock
        kept_hist[t] = kept
        kept_share[t] = kept / old.sum() if kept > 0 else 0.0
        out["litho_need"][t] = out["litho_raw"][t] * util[lg]
        out["bind"].append(min(chips, key=chips.get))
        for g in groups:
            out["util"][g][t], out["chips"][g][t] = util[g], chips[g]

        # Wear follows throughput: consumables are used, and cohort exposure is set, at utilization u_g. model.fleet_wear anchored
        # (D-RS-B4A-01): in a scenario with fleet_split on, the AI side at u_g and the rest at its own rebalanced utilisation.
        uin = util
        if bu_cal:  # model.bu_calib reported (D-RS-BU-01): the AI side's (and shared's) wear at min(1, k x util)
            kt = _bu_k(util, chain_c, ustar) if policy else {g: k_base[g][t] for g in groups}
            uin = {g: min(1.0, kt[g] * util[g]) for g in groups}
        bw = base_w if bu_cal and not policy else base
        held_rr = floor_on and split_on and not policy and t < floor_end and (wear_anch or wear_cons)
        if held_rr:
            # litho_uptime_floor record, D-RS-FLT-03 fix (1): the rest's wear reads the litho group's rest throughput from the unfloored
            # count (the record's fabs ran on supply outside the channels, fab-wide), so the held scanners' rest output wears no cut
            # pool; out["rest"] and the AI chain keep the floored count. bchina and bchina_jit do the same operation.
            gl = groups[lg]
            kept_rr = realloc["raw_rest"][lg][t]
            realloc["raw_rest"][lg][t] = kept_rr - (U[lg]["W"] - U_parts[lg]["W"]) * gl["tau"]["W"] * gl["brick"][t] * gl["svc"]["rest"][t] * gl["gain"][t]
        uw = (
            _wear_anchored(groups, uin, t, realloc, bw)
            if wear_anch
            else _wear_consistent(groups, uin, t, realloc, bw, wear_room, wear_cap)
            if wear_cons
            else uin
        )
        if held_rr:
            realloc["raw_rest"][lg][t] = kept_rr
        for g in groups:  # D-RS-B4A-05: what each group's part pool wore at this step
            out["wear_util"][g][t] = uw[g]
        for s in parts:
            g, v = s["group"], s["vintage"]
            up = up_by[g, v][s["slot"]]
            running = s["can_run"] * U_parts[g][v] / up if up > 0 else 0.0  # this part's tools among those running
            if s["flow"]:
                out["running_used"][s["name"]][t] = running  # output only (D-RS-TF-03f): what the drain reads
                out["pool_pre"][s["name"]][t], out["drain_rate"][s["name"]][t] = s["S"], s["n"] * s["rate"]  # output only (D-RS-TF-04h)
                f = min(s["S"], s["n"] * running * s["rate"] * uw[g])
                out["drain"][s["name"]][t] = f  # output only (D-RS-TF-04h)
                s["S"] -= f
                s["f_hist"].append(f)
                installed = s["n"] * s["can_run"]
            else:
                s["exposure"] = uw[g] * (min(1.0, U_parts[g][v] / up) if up > 0 else 0.0)
                installed = s["inst"].sum()
            name = s["name"]
            out["wear_tools"][name][t] = U_parts[g][v]  # output only (D-RS-TF-03d): the count this part's wear read
            out["up_used"][name][t], out["can_run_used"][name][t] = up, s["can_run"]  # output only (D-RS-TF-03f)
            out["installed"][name][t], out["slots"][name][t] = installed, s["n"] * s["share"] * N[g][v]
            out["S"][name][t] = s["S"] + s["D"]
            out["Q"][name][t] = installed + s["S"] + s["D"]
            if policy:
                exog["a"][name][t], exog["m0"][name][t] = out["a"][name][t], out["m"][name][t]

        # chip_imports (flag): compute from outside China's fabs (imports, smuggling, offshore rental),
        # a fixed multiple of baseline output, cut only by the CHIPS lever (best efficiency class under eta_mode vintage).
        inflow = p["conv.import_share"] * (chip_rate if policy else base["chip_rate"][t]) if imports else 0.0
        if imports and absolute:  # import_shape absolute (flag): set against baseline output at t=0, then its own growth
            start = out["chip_rate"][0] if policy else base["chip_rate"][0]
            inflow = p["conv.import_share"] * start * (1 + p["conv.import_growth_q"]) ** (t * dt)
        leased = rent_share * inflow  # additions to the leased pool: the baseline's, in every run
        inflow = inflow - leased
        if cfg["model"].get("import_cut", False):  # a scenario's CHIPS lever reaches the share import_reach of it
            inflow *= 1 - chips_cut[t]
        inflow_in, leased_in = inflow, leased  # what enters the counted stock (nonfab merged: the one stream, in full)
        if components:
            start = out["chip_rate"][0] if policy else base["chip_rate"][0]
            if dr is not None:  # demand_response on (block DR): this step's streams answer the lagged shortfall
                added = 0.0  # response_cap held (FX16): the chips the response's extra flows add to the stock this step
                tl = t - dr["lag"]
                s_ = max(0.0, 1.0 - out["made"][tl] / max(base["made"][tl], EPS)) if tl >= 0 else 0.0
                # the response restores, never over-restores (FX11, AR11 #2; demand_setup): what its extra flows add
                # to the stock this step, licensed first, then smuggled, is at most the stock's shortfall against the baseline at t
                gap = max(0.0, base["N_Z"][t] - out["N_Z"][t])
                if dr["switch"]:
                    x_l = streams["licensed"][t]
                    if dr["rcap"]:  # licensed_cap all (FX11): the ration flow too within what the cap leaves after every licensed chip
                        x_l = min(x_l, max(dr["cap"][t] - dr["cum"], 0.0) / dt)
                    lic_t = x_l
                    on = p["nonfab.licensed.u"] < p["nonfab.licensed.fill_prob"] + dr["kappa"] * s_
                    if dr["latch"]:  # licensed_lift latch (FX13, AR13 F4): once lifted, lifted for the rest of the run
                        on = dr["lifted"] = on or dr["lifted"]
                    if on:
                        lic_t = max(x_l, min(dr["alt"][t], max(dr["cap"][t] - dr["cum"], 0.0) / dt))
                    d_l = w["licensed"] * start * (1 - reach["licensed"][t]) * dt
                    lim = gap / d_l if d_l > 0 else np.inf
                    if lic_t - x_l > lim:  # the switched flow above the ration flow it replaces, within the shortfall
                        lic_t = x_l + lim
                    gap = max(0.0, gap - d_l * (lic_t - x_l))
                    added = d_l * (lic_t - x_l)
                    streams["licensed"][t] = lic_t
                    dr["cum"] += lic_t * dt
                x_s = streams["smuggled"][t]
                d_s = w["smuggled"] * start * (1 - reach["smuggled"][t]) * dt
                lim = gap / d_s if d_s > 0 else np.inf
                if dr["repl"] and d_s > 0:  # smuggled_response replace (D-PILZ-MERGE-SMUGGLING-03): at most the lagged lost output
                    lost = w["made"] * (base["made"][tl] - out["made"][tl]) * dt if tl >= 0 else 0.0
                    lim = min(lim, max(0.0, lost - added) / d_s)
                streams["smuggled"][t] = x_s + lim if x_s * dr["e_s"] * s_ > lim else x_s * (1 + dr["e_s"] * s_)
                added = added + d_s * (streams["smuggled"][t] - x_s)
            for k in nf:
                out["nonfab"][k][t] = streams[k][t] * start * (1 - reach[k][t])
            leased = streams["rented"][t] * start
            inflow = sum(out["nonfab"][k][t] for k in nf if k != "rented")
            inflow_in = sum(w[k] * out["nonfab"][k][t] for k in nf if k != "rented")  # stock_def fu: at each stream's FU share
            leased_in = w["rented"] * leased
        out["inflow"][t] = inflow + leased * (1 - rent_cut[t])
        made = chip_rate * chip_gain[t]
        if hbm_logic:  # chip_growth_hbm logic (block CGH; see above): the output in grown logic units x gain^(1 - s)
            if factors:  # chip_gain_form factors: the design path
                made = out_l * dg_arr[t]
            else:
                made = out_l * chip_gain[t] ** (1 - p["conv.chip_growth_tool_share"])
        if slip_mode != "none":
            made = chip_rate * _chip_grown(p, cfg, grid, t * dt - slip)  # growth_phase two: a slipped roadmap reaches the break later
            loss = slip_cut[t] if slip_mode == "tools" else started[t] * max(0.0, 1.0 - out["litho_raw"][t] / max(base["litho_need"][t], EPS))
            slip += p["conv.chip_growth_tool_share"] * min(1.0, loss) * dt
            out["slip"][t] = slip
        made = made * pkg[t]  # pkg_penalty (flag): x 1 under none, bit for bit
        out["made"][t] = made
        entered[t] = made_in = w["made"] * made
        if fu:
            scattered_in[t] = (1 - w["made"]) * made + (
                sum((1 - w[k]) * out["nonfab"][k][t] for k in nf if k != "rented") + (1 - w["rented"]) * leased if components else 0.0
            )
        bin_hist[t] = bins
        bins = (1 - p["conv.rho"]) ** dt * bins
        where = min(1.0, down) * (ETA_BINS - 1)  # new chips split between the two nearest efficiency classes
        lo_bin = min(int(where), ETA_BINS - 2)
        bins[lo_bin] += made_in * dt * (1 - (where - lo_bin))
        bins[lo_bin + 1] += made_in * dt * (where - lo_bin)
        bins[0] += inflow_in * dt
        if drain != 1.0:  # rented_termination: operators end a share of the leases a year
            rent = rent * drain
            if ro is not None and by_age is None:
                pre_b, pre_a = pre_b * drain, pre_a * drain
        if resp is not None:  # response_cap held (FX16): the response's chips entering this step, within what enters
            add_in = min(added, (made_in + inflow_in) * dt)
        if by_age is None:  # spec: a constant share of the stock retires each quarter
            if resp is not None:
                resp = (1 - p["conv.rho"]) ** dt * resp + add_in
            n_z = (1 - p["conv.rho"]) ** dt * n_z + (made_in + inflow_in) * dt
            if ro is not None:  # rented_runoff: what enters after a rule's step joins no pre-rule part
                keep = (1 - p["conv.rho"]) ** dt
                pre_b = keep * pre_b + leased_in * dt if t < rule_step else keep * pre_b
                pre_a = keep * pre_a + leased_in * dt if ms_ro is None or t < ms_ro[0] else keep * pre_a
            rent = (1 - p["conv.rho"]) ** dt * rent + leased_in * dt
        elif retire == "split":  # physical and economic retirement by age; a scenario short of chips stretches the economic life
            s_t = 0.0 if policy or not lam or base["N_Z"][t] <= 0 else max(0.0, 1.0 - out["N_Z"][t] / base["N_Z"][t])
            surv_hist[t] = f_t = survival(p["conv.life_econ_q"] * (1 + lam * s_t)) if s_t > 0 else surv0
            if stretch is not None:  # scarce_life_held (D-RS-FIX2-03a): what only the stretch keeps joins its cohort
                other = by_age - stretch - resp if resp is not None else by_age - stretch
                stretch = np.concatenate(([0.0], (stretch * f_t + other * (f_t - surv0))[:-1]))
            by_age_hist[t] = by_age  # output only (D-RS-TF-04)
            by_age = np.concatenate(([(made_in + inflow_in) * dt], (by_age * f_t)[:-1]))
            n_z = by_age.sum()
            if resp is not None:
                resp = np.concatenate(([add_in], (resp * f_t)[:-1]))
            if rental:
                rent = np.concatenate(([leased_in * dt], (rent * surv0)[:-1]))
        else:  # retire_mode lifetime: chips retire when they reach 1/rho quarters
            if old is not None and old.size:
                old = np.concatenate((by_age[-1:], old[:-1]))
            by_age = np.concatenate(([(made_in + inflow_in) * dt], by_age[:-1]))
            n_z = by_age.sum()
            if resp is not None:
                resp = np.concatenate(([add_in], resp[:-1]))
            if rental:
                rent = np.concatenate(([leased_in * dt], rent[:-1]))
        for g, gs in groups.items():  # new tools arrive with their parts installed
            new = {"W": gs["M"][t] * dt, "D": gs["A_qualified"][t] * dt}
            for v in "WD":
                N[g][v] += new[v]
                for s in parts:
                    if s["group"] == g and s["vintage"] == v and not s["flow"]:
                        s["inst"][0] += s["n"] * s["share"] * new[v]

    if split_on:
        # The rest of the fleet (mature logic, NAND, commodity DRAM): its output against the baseline's, the weakest of the logic
        # chain's groups (the rest's own headroom is not known, so each group is taken as just enough at baseline). rest_even is
        # the same without reallocation: what the cut alone costs the rest.
        out["realloc"] = realloc
        logic = [g for g in groups if groups[g]["chain"] == "logic"]
        ref = realloc if policy else base["realloc"]
        # rest_headroom (flag, phase 6): each group has spare capacity fleet.rest.headroom over what the rest's
        # baseline output uses, so its output is min(1, (1 + headroom) x the ratio). false: just enough at baseline (phase 5).
        room = 1 + p["fleet.rest.headroom"] if cfg["model"].get("rest_headroom") else 1.0
        for name, key in (("rest", "raw_rest"), ("rest_even", "raw_rest_even")):
            x = np.min([realloc[key][g] / np.maximum(ref["raw_rest"][g], EPS) for g in logic], axis=0)
            out[name] = np.minimum(1.0, room * x) if cfg["model"].get("rest_headroom") else x
        out["fade"] = groups[lg]["svc"]  # phase 6: the scanner fade on the AI subfleet and on the rest (output multipliers)
    if retire == "split":  # output only (D-RS-TF-03): survival by age bin over each step, the stock's own retirement weights
        out["surv_hist"] = surv_hist
        out["by_age_hist"] = by_age_hist
    if usm:  # rented_us_migration share (D-RS-USS-01; model/us_migration.py): after the loop, before power and compute read N_Z
        _us_migrate(out, p, cfg, grid, T, rented_nr, rent_init, w["rented"], retire, drain, surv0 if retire == "split" else None, rule_step)
    elif usm_key:
        us_migration.rows(p, cfg["model"])  # the rows are set (asserted) wherever the flag is on
        out["rented_us"] = np.zeros(T)
    out["licensed_fill"] = bool(components and cfg["model"].get("licensed_state", "uniform") != "uniform" and state == "fill")
    # Power is sized on the baseline chip stock, so China is chip-bound at baseline by construction.
    chip_power = out["N_Z"] * p["conv.p_Z"]
    out["P_Z"] = (1 + p["conv.P_Z_margin"]) * chip_power / p["conv.eta_Z0"] if policy else base["P_Z"]
    # power_stock (flag, phase 3): shell and power are a stock that follows chip demand with a build lag: what stands at t was
    # sized, with the same margin, on the baseline's chip power need conv.power_lag_q quarters earlier (the need at the start
    # before that). So the baseline itself is power-bound wherever its need grows by more than the margin over the lag, and
    # a scenario, which needs less, runs on the baseline's stock. A lag of 0 is the fixed margin, exactly.
    if policy and cfg["model"].get("power_stock"):
        lag_ = grid.steps(p["conv.power_lag_q"])
        out["P_Z"] = (1 + p["conv.P_Z_margin"]) * np.concatenate((np.full(lag_, chip_power[0]), chip_power[: T - lag_])) / p["conv.eta_Z0"]
    by_cohort = cfg["model"].get("eta_mode", "stock") == "cohort"
    if old_cost and not by_cohort:
        own = out["N_Z"] - kept_hist  # chips within their life
        room = np.maximum(0.0, out["P_Z"] * out["eta"] / p["conv.p_Z"] - own)  # chips the spare power could run at par
        short_of_power = kept_hist * p["conv.old_power_x"] > room
        out["N_Z"] = own + np.minimum(kept_hist, room / p["conv.old_power_x"])
        chip_power = out["N_Z"] * p["conv.p_Z"]
    if cfg["model"].get("eta_mode", "stock") == "vintage":
        # Power goes to the most efficient chips first, so extra inefficient chips never lower compute.
        compute, need = bin_hist * p["conv.p_Z"], bin_hist * p["conv.p_Z"] / effs
        out["C"] = np.array(
            [np.interp(out["P_Z"][t], np.concatenate(([0.0], np.cumsum(need[t]))), np.concatenate(([0.0], np.cumsum(compute[t])))) for t in range(T)]
        )
        out["power_bound"] = out["P_Z"] < need.sum(axis=1)
    elif by_cohort:
        # eta_mode cohort: a chip keeps the efficiency of the quarter it was made in (out["eta"] at that step); the starting
        # stock and non-fab compute (leased too) are at full efficiency. Works on the chips' ages, so under either retire_mode.
        # In service at step t, of the chips made at step c: all of them within their life (constant: what the rate has left);
        # past it, the share of the old pool that is kept (kept chips are a cross-section of the pool). Power goes to the
        # most efficient chips first; under old_power cost a kept chip counts at its efficiency / conv.old_power_x, and
        # N_Z still counts the kept chips that get no power. retire_mode split: the share of each cohort its age bins kept.
        # stock_def fu: the chips made that entered the counted stock.
        eta0, x = p["conv.eta_Z0"], p["conv.old_power_x"] if old_cost else 1.0
        age = np.arange(T)[:, None] - np.arange(T)[None, :] - 1  # at step t (rows), of the chips made at step c
        worse = entered * dt * (out["eta"] < eta0)  # made below full efficiency, by step
        if by_age is None:
            own_w, kept_w = np.where(age >= 0, (1 - p["conv.rho"]) ** (dt * np.maximum(age, 0)), 0.0) * worse, np.zeros((T, T))
        elif retire == "split":
            own_w, kept_w = _cohort_share(surv_hist) * worse, np.zeros((T, T))
        else:
            own_w = ((age >= 0) & (age < life)) * worse
            kept_w = ((age >= life) & (age < life + (0 if old is None else old.size))) * kept_share[:, None] * worse
        if x == 1.0:  # kept chips are as any other
            own_w, kept_w, kept_full = own_w + kept_w, np.zeros((T, T)), np.zeros(T)
        else:
            kept_full = np.maximum(0.0, kept_hist - kept_w.sum(axis=1))
        full = np.maximum(0.0, out["N_Z"] - kept_full - own_w.sum(axis=1) - kept_w.sum(axis=1)) * p["conv.p_Z"]  # compute at full efficiency: run first
        rest = np.concatenate((kept_full[:, None], own_w, kept_w), axis=1) * p["conv.p_Z"]
        eff = np.concatenate(([eta0 / x], out["eta"], out["eta"] / x))
        need = full / eta0 + (rest / np.maximum(eff, EPS)).sum(axis=1)
        out["power_bound"] = out["P_Z"] < need
        tail = np.array(
            [_best_first(out["P_Z"][t] - full[t] / eta0, rest[t], eff) if out["power_bound"][t] and out["P_Z"][t] * eta0 > full[t] else 0.0 for t in range(T)]
        )
        out["C"] = np.where(out["power_bound"], np.minimum(out["P_Z"] * eta0, full + tail), chip_power)
    else:  # spec: one efficiency for the whole stock, set by the current litho shortfall
        out["C"] = np.minimum(chip_power, out["P_Z"] * out["eta"])
        out["power_bound"] = out["P_Z"] * out["eta"] < chip_power
        if old_cost:
            out["power_bound"] = out["power_bound"] | short_of_power
    spare = None
    if fu:
        # stock_def fu: the scattered pool, the chips the FU stock leaves out (of the starting stock, conv.N_Z0_quarters less the FU
        # stock, and of each addition), retired by the same rule with no scarcity response and no efficiency classes: compute = chips
        # x conv.p_Z. Its idle part (1 - conv.use_share_scattered) stands in for a cut at conv.scattered_usable (compute in use).
        left = max(0.0, n_all + idc + cs0 - n0) * rate0  # stock_scope in_china: of the in-China stock (FIX-102: t=0 output)
        if by_age is None:
            out["C_scattered"] = _scattered(left, scattered_in, dt, rho=p["conv.rho"]) * p["conv.p_Z"]
        else:
            out["C_scattered"] = _scattered(left * profile, scattered_in, dt, surv=surv0 if retire == "split" else np.ones(life)) * p["conv.p_Z"]
        spare = p["conv.scattered_usable"] * (1 - p["conv.use_share_scattered"]) * out["C_scattered"]
    if cfg["model"].get("used_compute", False):  # compute in use (an extra outcome; C is unchanged)
        # stock_def fu: the FU fleet's use share, its idle capacity's usable share and its use share by conv.use_share_end_yr
        # (conv.fu.*), and the scattered pool's spare beside it: used = min(use x c0, (use + usable x (1 - use)) x c + spare). The
        # in-use formula is the phase-7 reading of Q4 section 6 (it gives the rows, not the formula); spare 0 is the plain FU reading.
        pre = "conv.fu." if fu else "conv."
        use = p[f"{pre}use_share"]
        if cfg["model"].get("use_trend"):  # the idle capacity of the mid-2020s fills: the use share rises to conv.use_share_end
            use = ramp(grid.year, grid.year[0], p["conv.use_share_end_yr"], use, max(use, p[f"{pre}use_share_end"]))
        out["C_used"] = used(out["C"], out["C"] if policy else base["C"], use, p[f"{pre}idle_usable"], spare)
        # phase 3: both readings of the use share in every run, side by side (co-headlines), whatever use_trend says
        flat = p[f"{pre}use_share"]
        rising = ramp(grid.year, grid.year[0], p["conv.use_share_end_yr"], flat, max(flat, p[f"{pre}use_share_end"]))
        for name, share in (("C_used_flat", flat), ("C_used_trend", rising)):
            out[name] = used(out["C"], out["C"] if policy else base["C"], share, p[f"{pre}idle_usable"], spare)
    return out
