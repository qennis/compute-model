"""West block: power additions in two segments, each gated by its own inputs.

Segments k: grid-connected compute, and the storage/UPS that compute needs to run.
    dP_k = min(dP_gate,k, min over inputs j of segment k of X_j / q_j)
Transformers gate both segments; battery cells gate only storage/UPS. Compute is
energized only as far as storage/UPS covers it:
    P_W = min(P_compute / (1 - share), P_storage / share)
With `storage_mode: ups_bess` (awaiting sign-off) only the UPS part of the segment is
strictly required. Compute short of grid-scale BESS is energized anyway after
west.bess_delay_q, and scarce cells go wherever they energize the most compute.

As in the China block, a call without `base` is the baseline: inputs are ordered up to
a target stock, limited by a supply-capacity path, and the split of that inflow into
o_j (other), s_j (substitution) and m_j0 (China) is recorded. A call with `base`
replays those paths with m_j = m_j0 * (1 - c_Z[j]).

Toy simplifications (see docs/ASSUMPTIONS.md):
- The compute gate is (1 - share) of dP_gate. The storage gate is whatever storage is
  missing for the compute built so far, so storage can catch up after a shortfall.
- An input short for two segments is split in proportion to what each asks for. Under ups_bess this
  lets optional BESS crowd out compute in the baseline, so a cell cut can free transformers and
  raise West compute slightly (over 0.5% in about 1% of draws, at most about 2%). Giving compute
  priority is worse: it starves the UPS that compute needs.
- Inputs arriving in a step can be used in that step.
- s_j is exogenous and displaces Chinese supply in the baseline too.
- N_W is set from baseline power: N_W * p_W = (1 + chip_margin) * P_W0(t) * eta_W.
"""

import numpy as np

from .core import (
    case_texts_on,
    cut_window,
    depth_rows,
    derisk_rows,
    derived,
    margin_path,
    named_scope,
    own_supply,
    ramp,
    retal_rows,
    share_rows,
    stacked,
    subtier_rows,
    used,
    v4_cfg,
    v4_rows,
    v4_text,
    v4_twin_set,
)


def flag_on(cfg, key):
    """An off|on setting (model.west_tool_gate, model.west_buyer_target): on (or true); a config without the key reads off."""
    return cfg["model"].get(key, "off") in ("on", True)


def _used(out, p, cfg, base):
    """used_compute (flag): compute in use, as on China's side (core.used). An extra outcome; C is unchanged."""
    if cfg["model"].get("used_compute", False):
        out["C_used"] = used(out["C"], out["C"] if base is None else base["C"], p["west.use_share"], p["west.idle_usable"])
    return out


def _retaliation(p, cfg, grid, c_Z):
    """A retaliation set as numbers by input, its time shape by step, and its first and end step.

    A value is a number, a parameter name, or a product "a*b" of parameter names (a depth x a share). Other keys:
    sunset (True or False, in place of model.sunset), end_q (a parameter: quarters after the start at which a concession
    eases the cut), relief (a parameter or number: the share of the cut lifted from then on; all of it by default), and end2_q and
    relief2 for a second such break. Under model.tc_depth split each input reads its group's depth row (core.depth_rows)."""
    c_Z = named_scope(
        cfg, depth_rows(cfg, v4_text(cfg, c_Z))
    )  # D317: a named case's out-of-scope inputs not cut; v4 West channels (core.v4_text): a listed channel's keys added to the texts it names
    one = lambda x: float(np.prod([p[k] for k in x.split("*")])) if isinstance(x, str) else float(x)  # noqa: E731
    val = lambda x: stacked(one, x)  # noqa: E731  (D333: a list stacks its layers)
    case_texts_on(cfg, c_Z)  # D333: C1, C2, target dc, stacked depths need model.west_case_texts on
    first, end = cut_window(grid, p, cfg, c_Z.get("sunset"))
    steps_ = np.arange(grid.n)
    shape = ((steps_ >= first) & (steps_ < end)).astype(float)
    for k in ("", "2"):  # up to two breaks: an acute phase passing into a plateau, then a concession
        # phase 4 (fold): relief_u, relief_prob: the break happens only in the draws where p[relief_u] < p[relief_prob]
        if f"end{k}_q" in c_Z and ("relief_u" not in c_Z or p[c_Z["relief_u"]] < val(c_Z["relief_prob"])):
            shape[steps_ >= first + grid.steps(val(c_Z[f"end{k}_q"]))] *= 1 - val(c_Z.get(f"relief{k}", 1.0))
    # case, target: the case a text belongs to (TCB, TAI; core.v4_text reads it under model.west_v4_by_case) and
    # the buyers it names (TAI-n; _sites reads it under model.west_buyer_target on, and a text naming buyers is refused without it)
    assert "target" not in c_Z or flag_on(cfg, "west_buyer_target"), "a text with `target` (TAI-n) needs model.west_buyer_target: on"
    special = ("sunset", "end_q", "relief", "end2_q", "relief2", "relief_u", "relief_prob", "case", "target")
    # Other keys pass through as numbers: an input's name (the cut on China's direct supply of it), node:<n> (the cut on the
    # Chinese upstream inputs of allied supplier n, west_nodes) and cascade (the share of each direct cut that China also
    # applies to every allied supplier's upstream for the same input: no Chinese material in goods made for the West).
    return {j: val(v) for j, v in c_Z.items() if j not in special}, shape, first, end


def _add(xs):
    """A left fold of +, from 0: what the batch twin (bwest) computes for a sum of per-draw arrays. The built-in sum() does not
    match it on Python floats: from Python 3.12 it sums exact floats with Neumaier's compensation (but numpy floats plainly),
    so a per-draw run on Python-float parameters (core.values) differed from the batch run in the last bit (D-RS-INT-23)."""
    out = 0
    for x in xs:
        out = out + x
    return out


def simulate(p, cfg, grid, c_Z=None, base=None, rng=None):
    """Run the West block. `c_Z` maps input name -> retaliation cut fraction. Returns arrays by step."""
    if cfg["model"].get("west_core", "buildout") == "stockflow":  # D-RS-C2-01: the stock-and-flow core on this block's power
        from .west_core import simulate_one

        return simulate_one(p, cfg, grid, c_Z, base, rng)
    cfg = v4_cfg(cfg, c_Z)  # v4 West channels (model.west_v4; core.v4_cfg): the listed channels' lists and settings, here and never at load
    p = derived(p, cfg)  # phase 7 (Q5): the fold's rows as the new structure gives them (core.derived), as the China block reads them
    p = retal_rows(
        v4_rows(derisk_rows(subtier_rows(share_rows(p, cfg), cfg), cfg), cfg), cfg
    )  # D323: core.retal_rows under model.retal_rows v2; core.v4_rows: the listed channels' .v4 twins (and .fcc under west_fcc draft); D-HC-63: core.derisk_rows under model.west_derisk; FE8-5: core.subtier_rows under model.subtier_shares net; D219, D221: under model.<j>_share split, nd_magnet's and dy_magnet's china_share = exposure x origin_share
    if cfg["model"].get("west_mode", "segments") == "sites":
        return _sites(p, cfg, grid, c_Z or {}, base)
    c_Z, shape, cut_step, cut_end = _retaliation(p, cfg, grid, c_Z or {})
    policy = base is None
    T, dt = grid.n, grid.dt_q
    inputs, segments = list(cfg["west"]["inputs"]), {k: list(v) for k, v in cfg["west"]["segments"].items()}
    if cfg["model"].get("west_subtier"):  # optional sub-tier inputs, cut by any retaliation
        for j, segs in cfg["west"]["subtier"].items():  # that cuts every regular input
            inputs.append(j)
            for k in segs:
                segments[k].append(j)
            if c_Z and all(c_Z.get(i, 0.0) >= 1.0 for i in cfg["west"]["inputs"]):
                c_Z = {**c_Z, j: 1.0}
    g = lambda j, key: p[f"west.{j}.{key}"]
    share = p["west.storage_share"]
    per_compute = share / (1 - share)  # storage/UPS power needed per unit of compute
    split = cfg["model"].get("storage_mode", "complementary") == "ups_bess"
    ups = p["west.ups_share"] if split else 1.0  # part of the segment that is strictly required
    delay = grid.steps(p["west.bess_delay_q"])
    gate = p["west.gate0"] * p["west.P_W0"] * (1 + p["west.gate_growth"]) ** (np.arange(T) * dt)  # per quarter
    exog = {k: {j: np.zeros(T) for j in inputs} for k in ("o", "s", "m0")} if policy else base["exog"]
    # Baseline demand for input j per unit of total gate: the segments it serves.
    seg_share = {"compute": 1 - share, "storage": share}
    use_share = {j: _add(seg_share[k] for k in segments if j in segments[k]) for j in inputs}

    z = lambda: np.zeros(T)
    out = dict(P_W=z(), P_compute=z(), P_storage=z(), dP=z(), gate=gate, exog=exog, X={j: z() for j in inputs}, bind=[])
    power = {"compute": (1 - share) * p["west.P_W0"], "storage": share * p["west.P_W0"]}
    X = {j: g(j, "stock_months") / 3.0 * g(j, "q") * use_share[j] * gate[0] for j in inputs}
    for t in range(T):
        compute_gate = (1 - share) * gate[t] * dt
        # Storage wanted: enough to cover the compute that exists after this step's compute gate.
        ask = {"compute": compute_gate, "storage": max(0.0, (power["compute"] + compute_gate) * share / (1 - share) - power["storage"])}
        wanted = {j: g(j, "q") * _add(ask[k] for k in segments if j in segments[k]) for j in inputs}
        avail = {}
        for j in inputs:
            if policy:
                target = g(j, "stock_months") / 3.0 * g(j, "q") * use_share[j] * gate[t]
                capacity = g(j, "supply_ratio0") * g(j, "q") * use_share[j] * gate[0] * (1 + g(j, "supply_growth")) ** (t * dt) * dt
                inflow = min(capacity, max(0.0, wanted[j] + target - X[j]))
                china = g(j, "china_share")
                s = inflow * china * g(j, "sub_cover") * ramp(grid.year[t], g(j, "sub_start_yr"), g(j, "sub_end_yr"), 0.0, 1.0)
                exog["o"][j][t], exog["s"][j][t], exog["m0"][j][t] = inflow * (1 - china), s, inflow * china - s
            c = c_Z.get(j, 0.0) * shape[t] if g(j, "lever") == "Z" else 0.0
            avail[j] = max(0.0, X[j] + exog["o"][j][t] + exog["s"][j][t] + exog["m0"][j][t] * (1 - c) - g(j, "e") * dt)
        # Each input covers this fraction of what its segments ask for.
        cover = {j: min(1.0, avail[j] / wanted[j]) if wanted[j] > 0 else 1.0 for j in inputs}
        built = {k: ask[k] * min([1.0] + [cover[j] for j in segments[k]]) for k in segments}
        short = min(cover, key=cover.get)
        out["bind"].append(short if cover[short] < 1.0 - 1e-12 else "gate")
        out["P_compute"][t], out["P_storage"][t] = power["compute"], power["storage"]
        # Energized compute. Storage is split between UPS and BESS so as to energize the most:
        # compute that has waited out the BESS delay needs only its UPS; the rest needs both.
        waited = out["P_compute"][t - delay] if t >= delay else out["P_compute"][0]
        ups_only = min(power["compute"], waited, power["storage"] / (ups * per_compute))
        left = power["storage"] - ups * per_compute * ups_only  # storage left for newer compute, which needs both
        both = min(power["compute"] - ups_only, left / per_compute)
        out["P_W"][t] = (ups_only + both) / (1 - share)
        out["dP"][t] = _add(built.values())
        for j in inputs:
            out["X"][j][t] = X[j]
            X[j] = avail[j] - g(j, "q") * _add(built[k] for k in segments if j in segments[k])
        for k in segments:
            power[k] += built[k]

    # Chips are exogenous and sized on baseline power, so the West is power-bound by chip_margin.
    mpath = margin_path(p["west.chip_margin"], lambda: p["west.chip_margin_drift"], cfg, grid)  # model.west_margin_path (None: constant)
    n_w = ((1 + p["west.chip_margin"]) if mpath is None else mpath) * out["P_W"] * p["west.eta_W"] / p["west.p_W"] if policy else base["N_W"]
    out["N_W"] = n_w
    out["C"] = np.minimum(n_w * p["west.p_W"], out["P_W"] * p["west.eta_W"])
    out["B_W"] = n_w - out["C"] / p["west.p_W"]  # delivered chips without power
    return _used(out, p, cfg, base)


def _gate_path(p, cfg, grid, reach):
    """The non-China gate by step, relative to t=0: additions grow by west.gate_growth a quarter.
    west_gate_shape (flag; read by _sites only). ceiling: planned energized power (`reach` = the smaller of the site and power
    gates, per unit of the power gate) never passes west.gate_ceiling x P_W0 by the end of the run; a draw whose rate would
    pass it uses the highest constant rate that does not (gate0 and gate_growth are then tied by the ceiling; a ceiling
    out of reach is the constant rate, exactly). two: from west.gate_break_yr on the rate is its share
    west.gate_late_share, as china._grown does (a share of 1 is the constant rate, exactly). The path is the same in
    every run, so what is sized on it (demand, stocks, capacity, the floor, hardware orders) follows it."""
    quarters = np.arange(grid.n) * grid.dt_q
    rate, shape = p["west.gate_growth"], cfg["model"].get("west_gate_shape", "constant")
    if shape == "ceiling":
        room = (p["west.gate_ceiling"] - 1) / (reach * p["west.gate0"] * grid.dt_q)  # the sum of the path that fits under it
        if ((1 + rate) ** quarters).sum() > room:
            low, high = -1.0, rate
            for _ in range(60):  # bisection: the sum rises with the rate
                mid = (low + high) / 2
                low, high = (mid, high) if ((1 + mid) ** quarters).sum() <= room else (low, mid)
            rate = low
    growth = (1 + rate) ** quarters
    if shape == "two":
        late = np.maximum(
            0.0, quarters - max(0.0, p["west.gate_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr
        )  # a break before the start is one at the start
        growth = growth * ((1 + rate * p["west.gate_late_share"]) / (1 + rate)) ** late
    return growth


def outbid_gain(term, ob, normal, in_use, spare_held):
    """west_outbid_cap outside (FX14, review AR14 F1): what outbidding gives back while the recovery limit holds. Data centres take
    back the share ob of what the capped rule leaves them short, the gap: normal demand less the capped supply in use and the spare
    held at the cut's depth. `term` is the share ob of the capped loss on normal demand, bounded by other buyers' receipts (as in
    `met`), and caps it: the gain is min(term, ob x gap), never more than ob x the shortfall, so deliverable never passes normal
    demand through it. Scalars (west._sites) or arrays (bwest._sites)."""
    return np.minimum(term, ob * np.maximum(0.0, normal - in_use - spare_held))


WEEKS_PER_Q = 13.0  # as pipeline/retal/stockout.py
WEEKS_PER_MONTH = 4.345  # west.fabtool.stock_months is rc.stock.tool_parts.us (weeks) / 4.345


def tool_weekly(p, depth, weeks):
    """The toolmakers' shortfall share of their parts' normal use, week by week from the cut: the dollar step's
    stock-out (pipeline/retal/stockout.py missing, then drawdown) on the rows west.fabtool.*: missing m = depth x china_share x
    (1 - cover), cover = 1 - (1 - reroute x R(w)) (1 - A(w)), R a line to 1 at reroute_q quarters, A zero for west.soften_delay of
    soften_full_q then a line to 1; a stock of stock_months x 4.345 weeks of normal use covers the missing rate until it is spent.
    `depth` is a number or an array by week. float64 (tests/test_west_retal.py checks it against stockout.py at equal inputs)."""
    w = np.arange(weeks, dtype=float) / WEEKS_PER_Q
    R = np.clip(w / max(p["west.fabtool.reroute_q"], 1e-6), 0.0, 1.0)
    full = max(p["west.fabtool.soften_full_q"], 1e-6)
    wait = min(max(p["west.soften_delay"], 0.0), 1 - 1e-6) * full
    A = np.clip((w - wait) / (full - wait), 0.0, 1.0)
    cover = 1 - (1 - p["west.fabtool.reroute"] * R) * (1 - A)
    m = np.clip(np.asarray(depth, dtype=float) * p["west.fabtool.china_share"] * (1 - cover), 0.0, 1.0)
    over = np.maximum(np.cumsum(m) - p["west.fabtool.stock_months"] * WEEKS_PER_MONTH, 0.0)
    return np.clip(np.diff(over, prepend=0.0), 0.0, 1.0)


def reroute_clock(cfg, inputs, row, grid, cut_step, T):
    """model.west_reroute (D360, D-HC-88): {j: R_j by step} for the inputs the rerouting clock gates under clock (the
    default), or None under instant (variant west_reroute_instant; also a config without the key): the full rerouted
    share from the cut's first step. R_j(w) = clip((w - west.<j>.reroute_lag_q) / max(west.<j>.reroute_q, 1e-6), 0, 1), with w the
    quarters since the cut began at the step's midpoint: the toolmakers' parts form (tool_weekly) plus a lag, so a lag of 0 and a ramp
    of 0 give R = 1 from the first step. The cut that still reaches the West is c x (1 - reroute x R_j). An input with no clock rows,
    or whose reroute row is read from a v4 twin (west.optics_module.reroute.v4 is 1 - reach: Chinese-HQ offshore output Beijing does
    not stop, never interrupted), is not gated. No capacity bound. `row(name)` gives a row's value or None; for a batch (bwest) the
    values and `cut_step` are (N,) arrays and R_j is (T, N)."""
    if (cfg.get("model") or {}).get("west_reroute", "instant") != "clock":
        return None
    twins = {r for r, _ in v4_twin_set(cfg)}
    cut = np.asarray(cut_step, dtype=float)
    w = (np.arange(T, dtype=float).reshape((T,) + (1,) * cut.ndim) - cut + 0.5) * grid.dt_q
    out = {}
    for j in inputs:
        lag, q = row(f"west.{j}.reroute_lag_q"), row(f"west.{j}.reroute_q")
        if (lag is None and q is None) or f"west.{j}.reroute" in twins:
            continue
        lag, q = (0.0 if lag is None else lag), (0.0 if q is None else q)
        out[j] = np.clip((w - lag) / np.maximum(q, 1e-6), 0.0, 1.0)
    return out


def _tool_short(p, grid, depth, shape, cut_step):
    """tool_short by step (west_tool_gate on): the toolmakers' output lost, min(1, west.fabtool.k x the weekly shortfall), averaged
    over the weeks of each step from the cut (0 before it); the cut's time shape (`shape`: sunset, relief) scales the depth week by week."""
    T = grid.n
    out = np.zeros(T)
    if not depth or cut_step >= T:
        return out
    per = WEEKS_PER_Q * grid.dt_q  # weeks in a step
    weeks = int(np.ceil((T - cut_step) * per - 1e-9))
    step = cut_step + np.minimum((np.arange(weeks) / per + 1e-9).astype(int), T - cut_step - 1)
    lost = np.minimum(1.0, p["west.fabtool.k"] * tool_weekly(p, depth * shape[step], weeks))
    out[cut_step:] = np.bincount(step - cut_step, weights=lost, minlength=T - cut_step) / np.bincount(step - cut_step, minlength=T - cut_step)
    return out


def _sites(p, cfg, grid, c_Z, base, own_base=False):
    """west_mode: sites (trial). Compute needs a finished site and a power source, built separately:
        P_W = min(sites, power),   power = sum over sources (grid, gas, solar+storage, ...)
    A site takes its own inputs per unit of power (transformers, GOES, cooling magnets, UPS cells,
    electronics). Each source has a share of the non-China gate and its own inputs (cells and PV for
    solar+storage; none for grid and gas, whose limits sit in the gate). What differs from `segments`:
    - UPS is a small site input with first call on cells; grid-scale storage is one power source among
      several, so nothing optional competes with compute for a shared input.
    - Sites are not finished ahead of power, so a site-side cut cannot free cells for storage that then
      raises energized compute.
    - Unbuilt plan is a backlog, rebuilt at up to (1 + west.catchup) x the gate when inputs return.
    - The share west.src_flex of a source's shortfall is built by other sources west.src_flex_lag_q later.
    - pre_cut scales the cut on spare capacity as it does the cut on normal supply (otherwise a cut on supply already withheld would
      still cost compute wherever orders passed demand0 x the gate).
    - Orders are endogenous in every run (up to a supply-capacity path), so spare non-Chinese capacity
      takes up part of a cut. A cut removes the Chinese share of each order, less a response
      west.<j>.alpha after west.<j>.resp_lag_q (the mirror of the China block's alpha).
    - Data centres are the share dc_share of each input's market and can take the share `outbid` of
      what other buyers still receive. outbid = 0 is the proportional rationing of `segments`.
      west_outbid_form cut (trial flag): `outbid` is instead the share of data centres' own loss made up from other buyers.
    - Running sites need replacements (west.<j>.upkeep per unit of site power per quarter: UPS batteries,
      fans, power supplies). These have first call on every input. A unit of unmet replacement darkens a
      unit of site until it arrives, so retaliation can reach the installed base.
      (west_upkeep defer, below: the postponable share of electronics refresh comes after new building instead.)
    Known limit: an input that is short at baseline and that the cut does not reach waits in stock while a cut
    on another input holds building up. Delayed sites need no replacements meanwhile and hardware built later
    retires later, so once the other input returns compute can pass the baseline (by over 0.1% in about 5% of
    draws and over 1% in about 2%, at most about 8%). Nothing is created: the same deliveries are used later.
    Compute summed over the run passes the baseline only with the hardware layer (0.4% of draws, at most 0.4%).
    Measured on an earlier default (1,000 draws, sweeping retaliation, any quarter): above the baseline by over 0.1% in 1.7% of
    draws and over 1% in 0.6%, at most 4.7%; summed over the run at most 0.03%. Under west_soften_path line: 2.1%, 0.7%, at most
    6.3%, so the 6% the tests assert on a few draws is not a bound for that variant. On a later default (same measure): over 0.1% in
    0.8% of draws and over 1% in 0.1%, at most 1.5%; summed over the run at most 0.12%. The floor for the unsourced inputs removes most of it (west_floor in_gate: at most 2.4%).
    west_idle_stock (flag): banked is the above. resold caps a scenario's stock of each input at the baseline's
    stock at the same date, so the unused supply is lost to other buyers. Then sites and power never pass the
    baseline, and compute does only through hardware that was built later with spare supply (0.1-0.3% of draws,
    under 1%). The price is that a delayed build no longer catches up from stock, and that stock the scenario held
    before the cut is taken away as the baseline uses its own up. deferred takes no delivery that would lift a stock
    above the baseline's but keeps what is already held: about half the effect remains (2% of draws, at most about 2%).
    Nothing is replayed from the baseline except the chip path N_W.
    west_hardware (trial flag): chips, servers and optics become a third layer with its own gate
    ((1 + chip_margin) x the power gate) and inputs (InP, gallium, germanium), each layer a complement to the degree west.hw.<layer>.essential.
    Then N_W is built in every run and retaliation can leave the West chip-bound.
    west_supply (trial flag): own gives the inputs with a west.<j>.supply_own row their own supply ratio and Chinese share of
    spare capacity, outside the common slack; own_net also reads the gate as already containing their baseline shortage.
    own_gate (trial) reads it so at every date: such an input's capacity is never below what the baseline orders that quarter
    (the one other path replayed from the baseline).
    west_grid_inputs, west_gas_inputs (trial flags): a share of new grid or gas power needs inputs of its own.
    west_demand_base binding (default): baseline demand for a site or hardware input is counted on the gate that limits its
    orders (the smaller of the site and power gates), not on its own gate, so a gate that never binds adds no stock or capacity.
    west_gate_spare own (default, with own_gate): the ratios of the in-gate inputs are not read relative to the scarcest of
    them, so one has spare only once its own supply path passes what the baseline orders.
    west_stock own (default): an input with a west.<j>.stock_own row (built to order: transformers) uses it for stock_months.
    west_upkeep defer (default): for the inputs in west.sites.refresh (replacement that is hardware refresh), the share
    west.hw_keep_share of replacement demand is postponable: it is supplied after new sites and power, and while it waits the
    old equipment runs on, so it darkens nothing. The rest keeps first call and darkens what it cannot replace.
    west_site_alt (trial flag): the share west.<j>.site_alt of what a site needs of an input can come from an alternative with
    no Chinese exposure (lead-acid or nickel-zinc for UPS cells), west.<j>.site_alt_lag_q after the cut. Power sources cannot use it.
    west_soften_cap supply (default): k quarters into a cut, spare capacity, alpha, design_out and outbid
    together have made up at most the share k / west.soften_full_q of the Chinese supply it takes from normal demand (after
    rerouting). Below the cap they multiply as before; from soften_full_q on there is no cap. Until then spare capacity is held
    back at the cut's depth before rerouting, so the share made up is reroute + (1 - reroute) x k / soften_full_q and a partial
    leak does not open spare capacity. Spare here is capacity above what the baseline orders in that quarter: the part of spare
    the baseline itself uses loses only its Chinese share, so a cut with nothing Chinese behind it is the baseline. Rerouting, stocks, the UPS alternative, planned diversification and controls in force
    are outside the cap. response: the cap covers alpha, design_out and outbid only. none: no cap.
    west_outbid_cap outside (default; AR13 F1): outbidding is outside the
    west_soften_cap limit, as design_out is under west_design outside. While the limit holds, data centres still take back the share
    outbid of what the limited cut leaves them short, from what other buyers still receive (the form west_outbid_form gives it
    without the limit): ob x that shortfall (AR14 F1). New supply (alpha) and spare capacity held at the cut's depth stay
    on the limit's clock. Only for inputs a data centre or its equipment maker buys: the hardware layer's materials in
    west.sites.outbid_upstream stay inside the limit. inside (variant west_outbid_capped): the
    limit covers outbidding too, for every input.
    west_soften_path typed (default): an input with its own west.<j>.soften_full_q row uses it in place of
    the common row (minerals: new mines and refineries; electronics: another qualified maker), and for the inputs in
    west.sites.soften_delayed the share made up is zero for the first west.soften_delay of the full time, then a straight line to 1
    at the full time. The rest keep the common row and the straight line. line: the common row and the straight line for every input.
    west_sub_budget limit (default; read under west_soften_path typed): for the inputs in west.sites.soften_delayed
    (the minerals, whose limit is fitted to recorded paths that include the projects begun before the shock) planned diversification
    (sub_cover) counts against the limit: of the Chinese supply at the cut date, no more than the limit's share is back k quarters in,
    whether it was planned or made up. sum: planned diversification is outside the limit for every input, so the two add:
    1 - (1 - planned) x (1 - limit). Other inputs keep sum (their limit is fitted to other makers' response, and their planned plants
    largely exist). The baseline never reads the planned share, so neither moves it.
    west_floor unsourced (default; own_gate only): the own_gate floor also for every input without a
    west.<j>.supply_own row (a placeholder ratio, no evidence that it is short), so such an input never binds the baseline by itself.
    It is not read as in-gate anywhere else (netting, outbid) and its ratio counts only as spare above the baseline's order.
    in_gate: the floor for the inputs in west.sites.in_gate only.
    west_design outside (default): design_out is outside the west_soften_cap limit, after its own design_lag_q:
    redesign removes need, it is not supply from another maker, and it was measured apart from it. inside: the limit covers it too.
    west_gate_shape (trial flag): the time shape of the gate (_gate_path). constant: one growth rate of additions for the whole run.
    ceiling: the rate is limited so that planned power ends the run no higher than west.gate_ceiling x P_W0. two: a share of the
    rate after a break year. Every use of the gate below reads the one path, in the baseline and under a cut.
    west_even_rows (default): reads the rows listed in west.sites.even_rows (reroute for electrical steel,
    pre_cut for magnets).
    west_stock_dep (trial flag): for an input with a west.<j>.origin_share row (magnets) china_share is a product,
    the share of sites that need the input x the Chinese share of its supply (origin_share). The stock is then held for that share
    of sites only: stock months x china_share / origin_share. Without the flag it is months of every site's use set against the
    product, so it lasts origin_share / china_share times too long. Nothing else changes.
    west_tool_gate (flag): under on, while the Western fabs' tools are short the chips
    layer starts no more than the baseline's own starts that quarter x (1 - west.fabtool.cap_share x tool_short(t - west.fabtool.lag_q)),
    tool_short the toolmakers' output lost to a stock-out of their Chinese parts (_tool_short, the dollar step's arithmetic:
    pipeline/retal/stockout.py), cut at the depth of the text's `fabtool` key (attached by case: west.v4_retal.tai_chips). The baseline's
    starts are replayed from the baseline run (out["starts"], recorded under the flag). With no tool cut nothing is capped and the run is
    unchanged. (A factor on the gate term alone leaves out replacements and so moves the baseline; a factor on the whole ceiling bites
    only past the catch-up headroom.) Without the hardware layer (no chips layer), or when no text carries a fabtool cut (no listed channel attaches
    one), the gate caps nothing and its rows are listed as unread. off (variant west_tool_gate_off): no gate.
    west_buyer_target (flag): under on, a text with `target: named` (TAI-n) or `named_narrow` lands its cut
    only on the named buyers' share n of data-centre supply (west.<j>.named_share, .named_share.narrow; else west.named_share, .narrow):
    an input's deliverable is n x D_c + (1 - n) x min(D_0, max(normal, D_c)), D_c its deliverable at the text's full depth with outbid 0
    (the named buyers cannot bid supply away from others; the Chinese part of spare withheld at the cut's depth) and D_0 its deliverable
    with no cut, so other buyers' supply is not cut and their spare does not refill the named buyers' loss; west_slack gives a named input
    no priority over other buyers. The segments block (west_mode segments) has no buyers' shares: there
    `target` is dropped and the text runs as TAI. off (variant west_buyer_target_off): no named buyers; a text with `target` is refused.
    """
    target = c_Z.get("target") if flag_on(cfg, "west_buyer_target") else None  # read before _retaliation drops it
    c_Z, shape, cut_step, cut_end = _retaliation(p, cfg, grid, c_Z)
    T, dt = grid.n, grid.dt_q
    # west_inputs p3 (flag): the list of inputs with the phase-3 additions (west.sites_p3), where the config has one.
    spec = cfg["west"].get("sites_p3") if cfg["model"].get("west_inputs", "p2") == "p3" else None
    spec = spec or cfg["west"]["sites"]
    uses = {"site": list(spec["site"])} | {k: list(v) for k, v in spec["sources"].items()}  # in priority order
    sources = list(spec["sources"])
    free = [k for k in sources if not uses[k]] or sources  # sources that can take over a shortfall
    # Trial flags: the share west.src.<k>.input_dep of a source needs the inputs listed for it (new grid capacity
    # is mostly solar and batteries; turbines need yttrium coatings). The rest of the source needs none.
    extra = {k: list(v) for k, v in spec.get("source_inputs", {}).items() if cfg["model"].get(f"west_{k}_inputs")}
    for k, v in extra.items():
        uses[k] = uses[k] + v
    dep = {k: p[f"west.src.{k}.input_dep"] for k in extra}
    hardware = bool(cfg["model"].get("west_hardware"))
    layers = {f"hw:{k}": list(v) for k, v in spec["hardware"].items()} if hardware else {}  # trial: built, not given
    uses |= layers
    margin = 1 + p["west.chip_margin"]
    # model.west_margin_path drift (core.margin_path): the margin by step, its first step sizing the fleet at t=0; None: constant
    mpath = margin_path(p["west.chip_margin"], lambda: p["west.chip_margin_drift"], cfg, grid)
    if mpath is not None:
        margin = mpath[0]
    inputs = list(dict.fromkeys(j for v in uses.values() for j in v))
    if base is not None and any(j not in base["X"] for j in inputs):
        # A text inside a scoped channel's scope (tai_chips for TAI and TCB; core.v4_cfg) runs inputs the baseline leaves out: what
        # it replays from a baseline (the floor, the orders, the stocks, the chips layer's starts) comes from its own baseline with the
        # channel (`own_base`), built here; the baseline's compute stays the one it is compared with.
        own_b = _sites(p, cfg, grid, {}, None, own_base=True)
        base = {**base, **{k: own_b[k] for k in ("need", "ordered", "X", "starts") if k in own_b}}
    g = lambda j, key: p[f"west.{j}.{key}"]
    q = {(j, u): p.get(f"west.{j}.q_{u}", g(j, "q")) * dep.get(u, 1.0) for u in uses for j in uses[u]}
    raw = {k: p[f"west.src.{k}.share"] for k in sources}
    growth = _gate_path(p, cfg, grid, min(1.0, p["west.site_gate_ratio"]))
    gate0 = {k: p["west.gate0"] * p["west.P_W0"] * raw[k] / _add(raw.values()) for k in sources}  # per quarter
    gate0["site"] = p["west.gate0"] * p["west.P_W0"] * p["west.site_gate_ratio"]
    for u in layers:
        gate0[u] = p["west.gate0"] * p["west.P_W0"] * margin  # in units of the power it can use
    upkeep = {j: q[j, "site"] * p.get(f"west.{j}.upkeep", 0.0) for j in uses["site"]}  # per unit of site per quarter
    # Hardware retires at west.hw_life_q quarters (as China's chips do), so the running fleet needs replacing.
    life = max(1, grid.steps(p["west.hw_life_q"])) if layers else 1
    retire0 = margin * p["west.P_W0"] / (life * dt)  # per quarter at t=0, as if the fleet were spread evenly over ages
    fail = {u: p.get(f"west.{u.replace(':', '.')}.fail", 0.0) for u in layers}  # share of a layer failing in service per quarter
    # west_demand_base binding: sites are not finished ahead of power and hardware follows energized power, so
    # the orders of both follow the smaller of the site and power gates. gate (default): each layer's own gate.
    need0 = dict(gate0)
    if cfg["model"].get("west_demand_base", "gate") == "binding":
        if cfg["model"].get("west_binding_total", "parts") == "power":  # D-RS-FIX2-01a: the gates compared on their defining ratio
            need0["site"] = p["west.gate0"] * p["west.P_W0"] * min(p["west.site_gate_ratio"], 1.0)
        else:  # parts
            need0["site"] = min(gate0["site"], _add(gate0[k] for k in sources))
        need0 |= {u: margin * need0["site"] for u in layers}
    demand0 = {
        j: _add(q[j, u] * (need0[u] + (retire0 + fail[u] * margin * p["west.P_W0"] if u in layers else 0.0)) for u in uses if j in uses[u])
        + upkeep.get(j, 0.0) * p["west.P_W0"]
        for j in inputs
    }  # per quarter at t=0
    catchup = p["west.catchup"]
    flex, flex_lag = p["west.src_flex"], grid.steps(p["west.src_flex_lag_q"])
    # Supply capacity over baseline demand, and the Chinese share of the spare part of it. common: one slack factor
    # x the input's supply_ratio0. own (trial): an input with a west.<j>.supply_own row uses that ratio alone, and
    # its own west.<j>.spare_china if it has one; inputs without evidence stay in the common pool.
    # model.nd_magnet_supply (D224): nd_magnet's supply_own row is read only under own (core.own_supply).
    ratio = {j: p["west.supply_slack"] * g(j, "supply_ratio0") for j in inputs}
    spare_china = {j: p["west.spare_china_share"] for j in inputs}
    supply = cfg["model"].get("west_supply", "common")
    own = own_supply(p, cfg, inputs)
    if supply != "common":
        ratio |= {j: p[f"west.{j}.supply_own"] for j in own}
        spare_china |= {j: p[f"west.{j}.spare_china"] for j in inputs if f"west.{j}.spare_china" in p}
    # west_outbid spare_only (trial): an input in west.sites.in_gate that is short at baseline is rationed by allocation,
    # so a cut is shared pro rata. Other inputs keep their outbid: their being short is a draw, not a finding.
    short0 = {j: j in spec["in_gate"] and ratio[j] < 1 for j in inputs}
    spare_only = cfg["model"].get("west_outbid", "always") == "spare_only"
    outbid = {j: 0.0 if spare_only and short0[j] else g(j, "outbid") for j in inputs}
    named = None
    if target is not None:  # west_buyer_target on: the named share of each input the text cuts; no outbidding there
        assert target in ("named", "named_narrow", "dc"), f"target: {target!r} is not named or named_narrow (nor dc)"
        row = "named_share" if target == "named" else "named_share.narrow"
        # an input's own row where the tables have one, else the case's one assumption west.named_share(.narrow) (the named firms' share
        # of data-centre use, the factor every rc.named.<n|narrow>.<input>.us row shares). D333: dc (the AI build-out's buyers, whose
        # supply the West block's is): n = 1, so the input's deliverable is D_c, its deliverable at full depth with outbid 0
        named = {j: 1.0 if target == "dc" else p.get(f"west.{j}.{row}", p[f"west.{row}"]) for j in inputs if c_Z.get(j, 0.0) and g(j, "lever") == "Z"}
        outbid |= {j: 0.0 for j in named}
    # west_outbid_form cut (trial): west.<j>.outbid is the share of data centres' own lost supply that they get back from
    # other buyers, so it can never replace the whole cut. market: the share of other buyers' supply, which at a small
    # dc_share is several times data centres' own supply. west_outbid_lag (trial): none before west.outbid_lag_q after the
    # cut begins, since order books already placed decide deliveries inside the lead time.
    form = cfg["model"].get("west_outbid_form", "market")
    of_cut = {j: form == "cut" or (form == "cut_if_short" and short0[j]) for j in inputs}
    outbid_step = cut_step + (grid.steps(p["west.outbid_lag_q"]) if cfg["model"].get("west_outbid_lag") else 0)
    # west_gate_spare own (own_gate only): no netting. A ratio below 1 is a queue for the whole market, not spare for
    # data centres: the floor below already keeps the baseline whole, and the input has spare only once its own path passes it.
    if supply == "own_net" or (supply == "own_gate" and cfg["model"].get("west_gate_spare", "relative") != "own"):
        # The gate is calibrated on realised additions, so it already contains the non-Chinese shortage of the
        # inputs in west.sites.in_gate. Their ratios are read relative to the scarcest of them in each use: that
        # one has exactly what the gate needs and no spare, instead of slowing the baseline a second time.
        short = {u: min([1.0] + [ratio[j] for j in uses[u] if j in spec["in_gate"]]) for u in uses}
        ratio |= {j: ratio[j] / min(short[u] for u in uses if j in uses[u]) for j in inputs if j in spec["in_gate"]}
    # own_gate (trial): own_net holds only at t=0, since supply then grows at its own rate and demand at the gate's. Here
    # the gate contains the shortage at every date: capacity of an in-gate input is the larger of its own path and the
    # baseline's order of that quarter, so it has no spare and never binds the baseline by itself. The floor is taken
    # from the baseline run, so a scenario cannot move it; the Chinese share of it goes with a cut like any normal supply.
    # west_floor unsourced: the same floor for an input with no supply_own row, whose ratio is a placeholder and its shortage a draw,
    # and for an input in west.sites.own_floor, whose own row is a judgement with no record of a shortage at baseline.
    wide = cfg["model"].get("west_floor", "in_gate") == "unsourced"
    tracked = [j for j in inputs if j in spec["in_gate"] or (wide and (j not in own or j in spec.get("own_floor", [])))] if supply == "own_gate" else []
    floor = None  # the baseline's orders, by input and step
    if tracked and (base is not None or any(c_Z.values())):
        floor = (base or {}).get("need") or _sites(p, cfg, grid, {}, None)["need"]  # a base from another flag value has none

    z = lambda: np.zeros(T)
    out = dict(
        P_W=z(),
        P_site=z(),
        P_src=z(),
        dP=z(),
        gate=_add(gate0[k] for k in sources) * growth,
        X={j: z() for j in inputs},
        src={k: z() for k in sources},
        dark=z(),
        bind=[],
        hw={u.split(":")[1]: z() for u in layers},
    )
    out["need"] = {j: floor[j] for j in tracked} if floor else {j: z() for j in tracked}  # a base with more inputs (a scoped channel) keeps them
    built = {u: (p["west.P_W0"] if u == "site" else p["west.P_W0"] * gate0[u] / _add(gate0[k] for k in sources)) for u in uses}
    # The starting fleet is younger than an even spread: power has been growing at about gate0 a quarter.
    young = (1 + p["west.gate0"] * dt) ** -np.arange(life, dtype=float)
    by_age = {u: margin * p["west.P_W0"] * young / young.sum() for u in layers}
    for u in layers:
        built[u] = by_age[u].sum()
    hw = z()
    plan = dict(built)  # cumulative gate: what could have been built by now
    if cfg["model"].get("west_start_fill", "off") == "on":  # D-RS-C2-06, set by the West core only: the sources' projects
        for k in sources:  # under way at end-2026 finish in step 0, so sites build from 2027Q1
            built[k] += gate0[k] * growth[0] * dt
            plan[k] += gate0[k] * growth[0] * dt
    # Stock: the builders' own, in months of their whole use of the input. west_stock own: west.<j>.stock_own if there is one.
    own_stock = cfg["model"].get("west_stock", "common") == "own"
    months = {j: p[f"west.{j}.stock_own"] if own_stock and f"west.{j}.stock_own" in p else g(j, "stock_months") for j in inputs}
    if cfg["model"].get("west_stock_dep"):  # trial: the stock of the share of sites that need the input
        months |= {j: months[j] * min(1.0, g(j, "china_share") / p[f"west.{j}.origin_share"]) for j in inputs if f"west.{j}.origin_share" in p}
    X = {j: months[j] / 3.0 * demand0[j] for j in inputs}
    due = np.zeros(T + flex_lag + 1)  # shortfall handed to other sources, by delivery step
    retired = {u: 0.0 for u in layers}
    # scarce_life both (flag): hardware past west.hw_life_q stays available up to conv.life_max_q; a scenario keeps
    # it in service for the share west.hw_keep_share of what a layer is short of the baseline, and only where
    # there is power to run it. Orders are unchanged: old hardware fills in until new hardware arrives.
    keep_old = bool(layers) and cfg["model"].get("scarce_life", "none") == "both"
    old = {u: np.zeros(max(0, grid.steps(p["conv.life_max_q"]) - life)) for u in layers} if keep_old else {}
    # Hardware started in a step is finished west.hw.<layer>.lead_q later. What is in the works at t=0 is the
    # baseline's rate, and no cut can reach it.
    lead = {u: grid.steps(p.get(f"west.{u.replace(':', '.')}.lead_q", 0.0)) for u in layers}
    pipe = {u: np.zeros(T + lead[u] + 1) for u in layers}
    for u in layers:
        pipe[u][: lead[u]] = (gate0[u] * growth[: lead[u]] + retire0 + fail[u] * margin * p["west.P_W0"]) * dt
        by_age[u] *= 1 - pipe[u][0] / by_age[u].sum()  # the fleet at t=0 includes what arrives in the first step
    coming = {u: 0.0 for u in layers}
    owed = {j: 0.0 for j in upkeep}  # replacements not yet supplied
    # west_upkeep defer: the share west.hw_keep_share of the replacement need of the inputs in west.sites.refresh can
    # wait (the old equipment is kept running, as China's chips are under conv.keep_share): it comes after new building.
    defer = {j: p["west.hw_keep_share"] for j in upkeep if j in spec.get("refresh", [])} if cfg["model"].get("west_upkeep", "darken") == "defer" else {}
    later = {j: 0.0 for j in defer}  # postponed replacements not yet supplied
    rise = {j: 1 + p.get(f"west.{j}.q_growth", 0.0) for j in inputs}  # e.g. more InP lasers per transceiver each generation
    # west_idle_stock resold (flag): a scenario holds no more of an input than the baseline does at the same date. What
    # a builder cannot use because a cut has left another input short goes to other buyers, not into its own stock.
    # deferred (flag): the same for deliveries, but stock the scenario already holds stays with it until it is used.
    idle = cfg["model"].get("west_idle_stock", "banked") if base is not None else "banked"
    # west_site_alt (trial): the site's use of an input (not a power source's) can fall back on an alternative.
    alt = {j: p[f"west.{j}.site_alt"] for j in uses["site"] if f"west.{j}.site_alt" in p} if cfg["model"].get("west_site_alt") else {}
    # west_even_rows: the rows in west.sites.even_rows are read only with the flag; a missing or unread row is 0.
    unread = set() if cfg["model"].get("west_even_rows") else set(spec.get("even_rows", []))
    opt = lambda j, key: 0.0 if f"{j}.{key}" in unread else p.get(f"west.{j}.{key}", 0.0)
    capped = cfg["model"].get("west_soften_cap", "none")
    # west_soften_path typed: the input's own full time where it has a row, and a wait before the ramp for the inputs in soften_delayed.
    typed = capped != "none" and cfg["model"].get("west_soften_path", "line") == "typed"
    full_q = {j: p.get(f"west.{j}.soften_full_q", p["west.soften_full_q"]) if typed else p["west.soften_full_q"] for j in inputs} if capped != "none" else {}
    wait = {j: min(p["west.soften_delay"], 1 - 1e-9) if typed and j in spec.get("soften_delayed", []) else 0.0 for j in inputs}
    # west_soften_cap supply holds spare capacity back as a softener. That is capacity nobody was using: what the baseline itself
    # orders above normal demand (replacements on a growing base, a slow gate) is supply in use, and a cut takes only its Chinese
    # part. `usual` is the baseline's order by input and step (read from the baseline run, as the floor is).
    usual = None
    if capped == "supply" and any(c_Z.values()):
        usual = (base or {}).get("ordered") or _sites(p, cfg, grid, {}, None)["ordered"]  # a base from another flag value has none
    out["ordered"] = {j: z() for j in inputs}
    # west_sub_budget limit: for the delayed inputs the limit is on the Chinese share at the cut date (china0, set in the loop), so
    # planned diversification that arrives during the cut is part of what the limit allows, not an addition to it.
    one = typed and cfg["model"].get("west_sub_budget", "sum") == "limit"
    strict = {j: one and j in spec.get("soften_delayed", []) for j in inputs}
    china0 = {}
    design_in = cfg["model"].get("west_design", "inside") == "inside"
    # west_outbid_cap (flag; AR13 F1, AR14 F1-F3). outside (default): outbidding is not held by the recovery limit for the inputs
    # whose buyer is the data centre or its equipment maker (finished components). The limit is fitted on market-wide recovery records
    # (0-0.2 of a non-rerouted cut back inside two quarters); outbidding adds no supply, it moves supply from other buyers, so a
    # market-level record does not bound it for a buyer inside that market. The inputs in west.sites.outbid_upstream (the hardware
    # layer's minerals and materials, bought tiers upstream of the data centre) stay inside the limit: for them the market record is
    # the buyer's too. Data centres take back the share ob of what the limit leaves them short, bounded by other buyers' receipts as in
    # `met` (outbid_gain); spare capacity stays held at the cut's depth. inside (variant west_outbid_capped; also a config without the
    # key): the limit holds outbidding for every input.
    ob_out = capped != "none" and cfg["model"].get("west_outbid_cap", "inside") == "outside"
    upstream = set(spec.get("outbid_upstream", []))
    out["short"] = {j: z() for j in inputs}  # diagnostic: share of normal demand that cannot be delivered
    # west_nodes (flag, phase 3): the West's non-Chinese supply of an input comes from allied supplier nodes (west.nodes in the
    # config). node.<n>.<j>.share is node n's share of that non-Chinese supply and node.<n>.<j>.upstream the share of the node's
    # output of j that needs Chinese upstream material (no row: node.<n>.upstream, else none). A cut on a node's upstream
    # (c_Z node:<n>, or cascade x the direct cut on j) removes that share of its deliveries to the West, pro rata with its
    # other customers, after the node's own stock (node.stock_q quarters with no loss) and less what the node replaces: a
    # straight line to the share node.soften_ceiling over node.soften_full_q quarters. The loss is on supply that is not
    # Chinese, so the softeners of a direct cut (rerouting, the recovery limit) do not apply to it; outbidding, the UPS
    # alternative, redesign (design_out) and the West's own stocks do. With no node cut nothing changes.
    nodes = list(cfg["west"].get("nodes", [])) if cfg["model"].get("west_nodes") else []
    node_dep = {j: {n: p.get(f"node.{n}.{j}.share", 0.0) * p.get(f"node.{n}.{j}.upstream", p.get(f"node.{n}.upstream", 0.0)) for n in nodes} for j in inputs}
    node_cut = {n: c_Z.get(f"node:{n}", 0.0) for n in nodes}
    cascade = c_Z.get("cascade", 0.0)
    node_buffer = np.ones(T)
    if nodes:
        since = (np.arange(T) - cut_step) * dt - p["node.stock_q"]
        node_buffer = np.where(since < 0, 0.0, 1 - p["node.soften_ceiling"] * np.clip(since / max(p["node.soften_full_q"], 1e-9), 0.0, 1.0))
    # west_slack (flag, phase 3): demand-side slack. From west.slack.lag_q after a cut begins, the share west.slack.priority of
    # what AI data centres are short is made up by deferring other data-centre builds and by priority allocation, never more
    # than other buyers still receive. It is an order of priority, not new supply, so the recovery limit does not hold it back.
    slack = p["west.slack.priority"] if cfg["model"].get("west_slack") else 0.0
    slack_step = cut_step + (grid.steps(p["west.slack.lag_q"]) if slack else 0)
    out["node_loss"] = {j: z() for j in inputs}  # diagnostic: share of the input's supply lost through allied nodes
    # west_tool_gate on: the factor on the baseline's own chip starts by step (1 where no tool cut has reached the
    # fabs), and the baseline's starts (recorded by the scenario's own baseline run, `own_base`, replayed as the floor and `usual` are). A
    # baseline and a scenario without a tool cut record nothing and run unchanged.
    tool_cap = starts0 = None
    gate_on = flag_on(cfg, "west_tool_gate")
    fab = c_Z.get("fabtool", 0.0)
    record = gate_on and (own_base or bool(fab))  # starts: an own baseline's (replayed by a tool cut) and a tool cut's
    if gate_on and fab:
        short_t = _tool_short(p, grid, fab, shape, cut_step)
        lag = grid.steps(p["west.fabtool.lag_q"])
        tool_cap = 1 - p["west.fabtool.cap_share"] * np.concatenate((np.zeros(lag), short_t))[:T]
        out["tool_short"] = short_t
        if (tool_cap < 1).any():
            starts0 = (base or {}).get("starts")
            if starts0 is None:
                starts0 = _sites(p, cfg, grid, {}, None, own_base=True)["starts"]
    if record:
        out["starts"] = z()
    # west_reroute clock (D360, W2-10): the share rerouted through third countries ramps in after a lag (reroute_clock)
    clock = reroute_clock(cfg, inputs, lambda k: p.get(k), grid, cut_step, T)
    for t in range(T):
        qt = {(j, u): v * rise[j] ** (t * dt) for (j, u), v in q.items()}  # use per unit, rising where q_growth > 0
        out["P_site"][t], out["P_src"][t] = built["site"], _add(built[k] for k in sources)
        out["dark"][t] = min(built["site"], max([0.0] + [owed[j] / qt[j, "site"] for j in owed]))
        out["P_W"][t] = min(out["P_site"][t] - out["dark"][t], out["P_src"][t])
        for k in sources:
            out["src"][k][t] = built[k]
        for u in layers:  # the oldest cohort retires
            retired[u] = by_age[u][-1] + fail[u] * dt * by_age[u][:-1].sum()
            if keep_old and old[u].size:
                old[u] = np.concatenate((by_age[u][-1:], old[u][:-1] * (1 - fail[u] * dt)))
            by_age[u] = np.concatenate(([pipe[u][t]], by_age[u][:-1] * (1 - fail[u] * dt)))
            built[u] = by_age[u].sum()
        serving = dict(built)
        if keep_old and base is not None:
            for u in layers:
                gap = min(base["hw"][u.split(":")[1]][t], (margin if mpath is None else mpath[t]) * out["P_W"][t]) - built[u]
                serving[u] += min(p["west.hw_keep_share"] * max(0.0, gap), old[u].sum())
        for u in layers:
            out["hw"][u.split(":")[1]][t] = serving[u]
        ahead = max([serving[u] for u in layers] or [0.0])  # hardware in service: the layer furthest ahead, less
        ess = {u: p[f"west.{u.replace(':', '.')}.essential"] for u in layers}  # what each other layer lacks
        hw[t] = min([(1 - ess[u]) * ahead + ess[u] * serving[u] for u in layers] or [0.0])  # (a product would fall as `ahead` rises)
        if keep_old and base is not None:
            # FIX-053: kept hardware fills in at most up to the hardware the baseline runs at that date (its compute / eta_W). Each
            # layer is capped at the baseline's, but the mix above is not: a layer the scenario has more of than the baseline (`ahead`)
            # lifts the others' kept hardware past the baseline's whole. Never below what the scenario has without kept hardware.
            h0 = min([(1 - ess[u]) * max(built[k] for k in layers) + ess[u] * built[u] for u in layers])
            hw[t] = max(h0, min(hw[t], base["C"][t] / p["west.eta_W"]))
            # The per-layer diagnostic out["hw"] gets the same cap (AR3 M10): a layer's kept hardware is at most the
            # baseline's whole hardware, never below what the layer has without kept hardware. Nothing reads out["hw"] for C (hw[t]
            # above is what C uses); it is the baseline's per-layer gap above and a diagnostic.
            for u in layers:
                out["hw"][u.split(":")[1]][t] = max(built[u], min(serving[u], base["C"][t] / p["west.eta_W"]))
        ask = {}
        for u in uses:
            plan[u] += gate0[u] * growth[t] * dt
            ask[u] = max(0.0, min(plan[u] - built[u], gate0[u] * growth[t] * dt * (1 + catchup)))
        for u in layers:  # hardware follows energized power (margin x), so none is built for halls that cannot run
            coming[u] = pipe[u][t + 1 :].sum()  # started, not yet finished
            # Ordered for the power expected when it is finished: the most that could be energized by then.
            m_t = margin if mpath is None else mpath[t]  # drift: hardware follows the margin of the date, and its build
            reach = m_t * (out["P_W"][t] + out["gate"][t : t + max(1, lead[u])].sum() * dt)  # gate scales with it
            leaving = by_age[u][life - lead[u] :].sum() + fail[u] * dt * lead[u] * built[u]  # gone by then
            ask[u] = max(
                0.0,
                min(
                    reach + leaving - built[u] - coming[u],
                    (gate0[u] if mpath is None else gate0[u] * m_t / margin) * growth[t] * dt * (1 + catchup)
                    + max(retired[u], by_age[u][max(0, life - lead[u] - 1)] + fail[u] * dt * built[u]),
                ),
            )
            if starts0 is not None and u == "hw:chips" and tool_cap[t] < 1:  # west_tool_gate on, tools short: the fabs' capacity
                ask[u] = min(ask[u], starts0[t] * tool_cap[t])
        # Sites are not finished ahead of the power already built (no idle halls taking UPS cells).
        ask["site"] = min(ask["site"], max(0.0, _add(built[k] for k in sources) + due[t] - built["site"]))
        avail, side = {}, {}
        for j in inputs:
            if j in owed:
                worn = upkeep[j] * (built["site"] - out["dark"][t]) * dt  # dark sites wear nothing out
                owed[j] += worn * (1 - defer[j]) if j in defer else worn
            if j in later:
                later[j] += worn * defer[j]
            wanted = _add(qt[j, u] * ask[u] for u in uses if j in uses[u]) + owed.get(j, 0.0) + later.get(j, 0.0)
            # west_supply_growth (flag). absolute (variant west_supply_absolute): non-Chinese
            # capacity grows at the input's own supply_growth from t=0 demand, so spare capacity above the baseline's order vanishes when
            # demand grows faster. demand (default): it grows at least as fast as the West's demand path (the gate path), so spare
            # capacity stays at least its t=0 share of demand; an input whose own row grows faster keeps that.
            if cfg["model"].get("west_supply_growth", "absolute") == "demand":
                capacity = ratio[j] * demand0[j] * max((1 + g(j, "supply_growth")) ** (t * dt), growth[t]) * dt
            else:
                capacity = ratio[j] * demand0[j] * (1 + g(j, "supply_growth")) ** (t * dt) * dt
            order = max(0.0, wanted + months[j] / 3.0 * demand0[j] * growth[t] - X[j])
            if j in tracked:
                if floor is None:
                    out["need"][j][t] = order
                capacity = max(capacity, out["need"][j][t])
            order = min(capacity, order)
            out["ordered"][j][t] = order
            china = g(j, "china_share") * (1 - g(j, "sub_cover") * ramp(grid.year[t], g(j, "sub_start_yr"), g(j, "sub_end_yr"), 0.0, 1.0))
            cz_j = c_Z.get(j, 0.0) if g(j, "lever") == "Z" else 0.0
            # retal_depth (flag). total (default): a retaliation's depth is the total share
            # of the pre-control flow withheld, so on the supply the live control (pre_cut) leaves it withholds max(0, depth - pre_cut)
            # / (1 - pre_cut): the total is max(depth, pre_cut). increment (variant retal_depth_increment): the depth
            # is withheld from what the live control leaves, a total of pre_cut + (1 - pre_cut) x depth.
            if cz_j and cfg["model"].get("retal_depth", "increment") == "total":
                pre_j = opt(j, "pre_cut")
                cz_j = max(0.0, cz_j - pre_j) / (1 - pre_j) if pre_j < 1 else 0.0
            c = cz_j * shape[t] if g(j, "lever") == "Z" else 0.0
            # pre_cut: the share of the Chinese supply already withheld under a live control, in every run.
            # reroute: the share of a cut that still arrives through third countries.
            china *= 1 - opt(j, "pre_cut")
            live = 1 - opt(j, "pre_cut")  # the Chinese share of spare capacity is under the same control: a cut takes only the rest
            depth = c * live  # the cut before rerouting
            if clock is not None and j in clock:  # west_reroute clock (D360): the rerouted share ramps in
                c *= 1 - opt(j, "reroute") * clock[j][t]
            else:
                c *= 1 - opt(j, "reroute")
            routed = c  # the cut that reaches the West, before any softener of its own
            if t >= cut_step + grid.steps(g(j, "resp_lag_q")):
                c *= 1 - g(j, "alpha")
            # design_out: after design_lag_q, redesign removes this share of the need the cut left unmet. It is
            # applied to the loss, not to all use, or a cut would leave the West better off than no cut.
            held = routed  # the cut the time limit holds: west_design outside takes redesign off it
            if t >= cut_step + grid.steps(p.get(f"west.{j}.design_lag_q", 0.0)):
                c *= 1 - opt(j, "design_out")
                if not design_in:
                    held = routed * (1 - opt(j, "design_out"))
            # west_nodes: the share of non-Chinese supply lost because allied suppliers lose their Chinese upstream (nfrac), and
            # the same as a share of the whole market (nl). For an input only a share of sites need (origin_share), the
            # non-Chinese supply is that of the sites that need it.
            nfrac = 0.0
            if nodes and shape[t] > 0:
                # node_depth (FIX-080). net (default): the nodes' feed is today's flow, already under the same
                # all-destination control, so the cascade withholds the depth netted as the direct flow's (cz_j; equal to the stated
                # depth under retal_depth increment). stated (variant node_depth_stated): the stated depth.
                direct = cz_j if cfg["model"].get("node_depth", "stated") == "net" else (c_Z.get(j, 0.0) if g(j, "lever") == "Z" else 0.0)
                # D-RS-B1-02: a key node:<n>:<j> cuts node n's Chinese upstream of input j alone, in place of
                # node:<n> for that input (a v2 state's allied-country block names one input); a text without one reads node:<n>.
                nfrac = min(1.0, _add(node_dep[j][n] * max(c_Z.get(f"node:{n}:{j}", node_cut[n]), cascade * direct) for n in nodes) * shape[t] * node_buffer[t])
                if t >= cut_step + grid.steps(p.get(f"west.{j}.design_lag_q", 0.0)):
                    nfrac *= 1 - opt(j, "design_out")
            origin = p.get(f"west.{j}.origin_share")
            nonchina = max(0.0, g(j, "china_share") * (1 / origin - 1) if origin else 1 - g(j, "china_share"))
            others = (1 - g(j, "dc_share")) / g(j, "dc_share")  # other buyers' supply per unit of data-centre supply
            if slack and t >= slack_step and not (named and j in named):  # west_slack: priority for AI over other buyers (not for a named input)
                loss = min(1.0, c * china + nfrac * nonchina)
                give = min(slack, others * (1 - loss) / loss) if loss > 0 else 0.0
                c, held, nfrac = c * (1 - give), held * (1 - give), nfrac * (1 - give)
            nl = nfrac * nonchina
            out["node_loss"][j][t] = nl
            keep = max(0.0, 1 - c * china - nl)  # share of the whole market's supply that still arrives
            out["X"][j][t] = X[j]
            # What can be delivered: the supply that meets normal demand loses the Chinese share (less what data
            # centres take from other buyers); spare capacity above it is Chinese to the share west.spare_china_share.
            # (own_gate: for an in-gate input normal demand is the baseline's order, which includes upkeep and q_growth.)
            normal = out["need"][j][t] if j in tracked else min(capacity, demand0[j] * growth[t] * dt)
            ob = outbid[j] if t >= outbid_step else 0.0
            met = normal * (keep + ob * min(1 - keep, others * keep)) if of_cut[j] else normal * keep * (1 + ob * others)
            nls = nfrac * (1 - spare_china[j])  # of spare capacity, the allied part that needs Chinese upstream
            deliverable = met + (capacity - normal) * max(0.0, 1 - c * live * spare_china[j] - nls)
            # west_soften_cap: response, outbidding (west_design inside: and redesign; supply: and spare capacity, held at the cut's depth) together have
            # given back at most the share k / soften_full_q of what the rerouted cut takes from normal demand, k quarters after
            # it begins (none in the first quarter). Spare capacity is what arrives with none of them, until the cap ends.
            room = (t - cut_step) * dt / full_q[j] if capped != "none" and routed > 0 else 1.0
            if wait[j] > 0 and room < 1:  # nothing for the share `wait` of the full time, then a straight line
                room = max(0.0, (room - wait[j]) / (1 - wait[j]))
            if t == cut_step:
                china0[j] = china
            if room < 1:
                lost = min(1.0, held * (china0[j] if strict[j] else china) * (1 - room) + nl)  # of normal demand, with the softeners at the limit
                top = max(normal, min(capacity, usual[j][t])) if usual is not None else normal  # normal demand and the spare the baseline uses
                in_use = normal * (1 - lost) if top == normal else top - normal * lost - (top - normal) * min(1.0, routed * live * spare_china[j] + nls)
                spare_held = (capacity - top) * max(0.0, 1 - (depth if capped == "supply" else routed * live * spare_china[j]) - nls)
                if ob_out and ob > 0 and j not in upstream:  # west_outbid_cap outside: outbidding on what the limit leaves, as in `met`
                    in_use += float(
                        outbid_gain(normal * ob * (min(lost, others * (1 - lost)) if of_cut[j] else (1 - lost) * others), ob, normal, in_use, spare_held)
                    )
                deliverable = min(deliverable, in_use + spare_held)
            if named is not None and j in named:
                # west_buyer_target on: `deliverable` is the input's at the text's full depth with outbid 0 (TAI's, D_c).
                # The named share n of data-centre supply gets it; the rest gets its supply with no cut (D_0: normal supply and spare
                # less any node loss), but never more than the larger of its normal supply and D_c, so the unnamed buyers' spare does
                # not refill the named buyers' loss (one aggregate buyer would otherwise make TAI-n a plain cut at depth n). n = 1 is
                # TAI at outbid 0; the result falls with n and never below D_c.
                d0 = normal * max(0.0, 1 - nl) + (capacity - normal) * max(0.0, 1 - nls)
                deliverable = named[j] * deliverable + (1 - named[j]) * min(d0, max(normal, deliverable))
            out["short"][j][t] = max(0.0, 1 - deliverable / normal) if normal > 0 else 0.0
            avail[j] = max(0.0, X[j] + min(order, deliverable) - g(j, "e") * dt)
            # site_alt: the alternative fills what the cut took in this step (order - deliverable; nothing without a cut), up
            # to its share of the site's need. It is not cells: it cannot be stocked or passed on to a power source.
            if j in alt:
                side[j] = 0.0
                if (routed > 0 or nfrac > 0) and t >= cut_step + grid.steps(
                    g(j, "site_alt_lag_q")
                ):  # routed, not c: under the time cap a cut bites even where alpha is 1
                    side[j] = min(alt[j] * (qt[j, "site"] * ask["site"] + owed.get(j, 0.0)), max(0.0, order - deliverable))
                    avail[j] += side[j]
        for j in owed:  # replacements for running sites come first
            used = min(owed[j], avail[j])
            owed[j], avail[j] = owed[j] - used, avail[j] - used
        worst_owed = max(owed, key=lambda j: owed[j] / qt[j, "site"]) if owed else None
        short = worst_owed if worst_owed and owed[worst_owed] > 1e-12 else "gate"
        for u in uses:  # the site first, then each source in turn
            if u in layers:
                continue
            cover = {j: min(1.0, avail[j] / (qt[j, u] * ask[u])) if ask[u] > 0 else 1.0 for j in uses[u]}
            worst = min(cover, key=cover.get) if cover else None
            done = ask[u] * (cover[worst] if worst else 1.0)
            if u in dep and worst:  # only the dependent share of the source is held up
                done = ask[u] * (1 - dep[u] * (1 - cover[worst]))
            for j in uses[u]:
                avail[j] -= qt[j, u] * (ask[u] * cover[worst] if u in dep else done)
            if worst and cover[worst] < 1 - 1e-12:
                limits_now = (u == "site") == (built["site"] <= _add(built[k] for k in sources))
                short = worst if short == "gate" or (limits_now and owed.get(short, 0.0) <= 1e-12) else short
                if u in sources:  # part of a source's shortfall goes to other sources, later
                    moved = flex * max(0.0, gate0[u] * growth[t] * dt - done)  # of this step's gate only, not the backlog
                    plan[u] -= moved
                    due[t + flex_lag] += moved
            built[u] += done
            out["dP"][t] += done
            if u == "site":  # the input itself is used first; unused alternative is not kept
                avail |= {j: avail[j] - min(side[j], avail[j]) for j in alt}
        for j in later:  # postponed replacements, from what building left
            used = min(later[j], avail[j])
            later[j], avail[j] = later[j] - used, avail[j] - used
        for k in free:
            plan[k] += due[t] * gate0[k] / _add(gate0[f] for f in free)
            built[k] += due[t] * gate0[k] / _add(gate0[f] for f in free)
        m_t = margin if mpath is None else mpath[t]
        powered = m_t * min(built["site"] - out["dark"][t], _add(built[k] for k in sources))
        for u in layers:  # hardware last, for the power that now exists
            want = min(ask[u], max(0.0, powered - built[u] - coming[u])) if lead[u] == 0 else ask[u]
            cover = min([1.0] + [avail[j] / (qt[j, u] * want) for j in layers[u] if want > 0])
            for j in layers[u]:
                avail[j] -= qt[j, u] * want * cover
            if lead[u] == 0:
                by_age[u][0] += want * cover
                built[u] += want * cover
            else:
                pipe[u][t + lead[u]] += want * cover
            if record and u == "hw:chips":
                out["starts"][t] = want * cover
            if cover < 1 - 1e-12 and built[u] < powered / m_t:  # short of hardware for the power there is
                short = min(layers[u], key=lambda j: avail[j])
        if idle != "banked" and t + 1 < T:
            avail = {j: min(avail[j], max(base["X"][j][t + 1], X[j]) if idle == "deferred" else base["X"][j][t + 1]) for j in inputs}
        X = avail
        out["bind"].append(short)
    out["P_compute"], out["P_storage"] = out["P_site"], out["P_src"]  # the names the timeseries output uses
    # The stage each input serves (first use wins): site, a power source, or a hardware layer.
    out["stage"] = {j: next("site" if u == "site" else u.split(":")[1] if u in layers else "power" for u in uses if j in uses[u]) for j in inputs}
    if hardware:
        n_w = hw * p["west.eta_W"] / p["west.p_W"]
    else:
        n_w = ((1 + p["west.chip_margin"]) if mpath is None else mpath) * out["P_W"] * p["west.eta_W"] / p["west.p_W"] if base is None else base["N_W"]
    out["N_W"] = n_w
    out["C"] = np.minimum(n_w * p["west.p_W"], out["P_W"] * p["west.eta_W"])
    out["B_W"] = n_w - out["C"] / p["west.p_W"]
    return _used(out, p, cfg, base)
