"""Servicing reach by servicer category and legal layer (research/Q8/model_handoff.md sections 2 and 4; D198-D200).

Q5's rule (the variant service_reach_broad, model.service_reach: broad): the servicing ban bites broadly, so a lever's servicing cut
denies all the servicing it is set to (service:US 1.0; an ally's mirror, less its leakage). Q8 found that this holds for the policy on
US-produced tools but overstates the reach elsewhere. Under model.service_reach q8 (the config's setting; a config without the key
reads broad) a lever's servicing bite is multiplied by its effective reach: the share of the servicing it is set to deny that a licence
requirement with a denial policy actually covers.

The table (research/Q8/servicing_reach.csv; research/Q8/model_handoff.md section 2). A cell is the parameter reach.<column>.<category>,
drawn over Q8's low / central / high (grade C judgement); weights reach.w.<set>.<category> (grade D placeholders, research targets)
give each category's share of the servicing of a tool's origin, normalised within the set.

    column   reads                                             set of categories (origin of the tools serviced)
    cur      current EAR                                       both sets (the reach of the controls in force today)
    us       the bill on US-produced tools, 3(c)(1)            US: on in every certification scenario
    cb       the bill on allied tools, 3(c)(3)                 ally: only after a (B) filing (C-B scenarios, and the imposed windows)
    ca       allied tools in C-A / C-none (the ally's own law)  ally

    category        US-produced tools (US set)              allied tools (ally set)
    us_firm         us, cur                                 cb, cur; ca = cur ("as current")
    a5_us           us, cur (0: exempt, 744.6(d)(4)(i))     cb, cur; ca = reach.ca.a5_us (0)
    us_firm_nonus   us, cur (Chinese staff of US firms'     not in the set (cb "n/a", ca "-": they do not service allied tools)
                    China subsidiaries included: Q8's
                    "as US-firm row")
    ally_home       not in the set (us "n/a")               cb, cur; ca = the ally's own split (NL / JP rows below)
    ally_china_sub  in us_firm_nonus (above)                cb, cur; ca = the ally's own split
    third_party     us, cur                                 cb, cur; ca = cur ("~0 beyond items": what items carry, as today)
    remote          us, cur                                 cb, cur; ca = cur ("as current")
    grandfathered   weight 0: the model's fleets are the Chinese-owned fleet (litho.N_W0 and the groups sized on it), which
                    leaves out the grandfathered foreign-owned fabs (Samsung Xi'an, SK hynix Wuxi, TSMC Nanjing). No row.

The ally's own split: NL.service_reach_if_NL_adopts_denial (NL) and JP.service_reach_if_JP_acts (JP); the rest of the allies (KR, SG)
read NL's, as model.cert_scenario's rest follows NL by default (no Q8 row for them).

Effective reach of a column for a set: R = sum_c w_c x cell_c / sum_c w_c. What the bite is multiplied by is the bill's increment over
today's coverage: Q8's cells are totals (today's reach included), and the status quo's effect is the baseline's (model.china_pre_cut:
the pre-cut shares), so a scenario's servicing cut is f = clip((R - B) / (1 - B), 0, 1), B today's coverage the baseline does not
already hold (`base`): each category's cur cell where that coverage is item-based and fleet-wide, 0 where it is fab-specific and the
lever's pre-cut shares already remove those fabs (FAB_SPECIFIC: US persons on the US lever, 744.6(c)(2)(i)). The same under every
china_pre_cut setting, so a pre-cut share of 0 is the model without the flag. model.service_reach_base increment_all
(variant reach_increment_all): every category's cur cell in B.

Which column a lever reads: US, the us column. An allied lever (NL, JP, KR, SG): the cb column where the US imposes the controls on the
ally's items (the scenario's imposed window: imposed:<lever>, before certification under late_cert, after a US reimposition; this is
how model.cert_scenario's C-B scenarios reach china.simulate, model/cert.py), the ca column where the ally's own controls apply
(certified). Any other lever (the companions' JPX, CHIPS) is not servicing a Q8 row covers: no factor. Only the S. 4281 scenarios
(model.bill_text S4281): Q8's table is for S. 4281 alone.

model.bis_response (D199; research/Q8/model_handoff.md section 4, research/Q8/bis_discretion.md): BIS's response after a (B) filing, a
reported switch, never drawn. It moves the cb cells only: R-component (an indirect, item-by-item "essential components" rule; servicing
reached through items, Reading B) maps each drawn cell onto the low end of its range, [low, central]; R-direct (direct jurisdiction and
a servicing licence binding any servicer, Readings A/C) onto the high end, [central, high], by the same monotone map of the draw (so
paired draws stay paired); R-slow and R-modify leave the reach as drawn (they are timing and modification: model.cert_scenario's
C-B-slow and C-B-partial carry them); unspecified (default): the cells over their full ranges, as Q8 defines the reach factor (an
average over the readings). Coherence (`coherent`, `combinations`, `check`: for the reports, not enforced in the model, since only
R-direct and R-component move a number and both go with every C-B scenario): R-slow goes only with C-B-slow, R-modify only with
C-B-partial; for an ally in C-A, C-none or legacy the response has nothing to act on (no (c)(3) rules) and is ignored.

Every function here runs on a per-draw parameter dict (numbers) and on a batch one (columns (N, 1)) with the same operations in the
same order (no builtin sum: tests/test_batch_china.py checks the two bit for bit).
"""

from __future__ import annotations

import numpy as np

from .cert import SCENARIOS, scenario_of

US_SET = ("us_firm", "a5_us", "us_firm_nonus", "third_party", "remote")
ALLY_SET = ("us_firm", "a5_us", "ally_home", "ally_china_sub", "third_party", "remote")
ALLIES = ("NL", "JP", "KR", "SG")
SPLIT = {
    "NL": "NL.service_reach_if_NL_adopts_denial",
    "JP": "JP.service_reach_if_JP_acts",
    "KR": "NL.service_reach_if_NL_adopts_denial",
    "SG": "NL.service_reach_if_NL_adopts_denial",
}
CA_AS_CURRENT = ("us_firm", "third_party", "remote")
CA_SPLIT = ("ally_home", "ally_china_sub")
RESPONSES = ("unspecified", "R-direct", "R-component", "R-slow", "R-modify")
REQUIRES = {"R-slow": ("C-B-slow",), "R-modify": ("C-B-partial",)}  # a response that is one C-B scenario's own definition
C_B = ("C-B-fast", "C-B-slow", "C-B-partial")


# the texts with a reach table: S. 4281 (Q8), SA 6691 sec. 6040 (D-HC-50) and FY27 NDAA Sec. 10323 (D-RS-ADD237-07: its rows
# reach.cb.<cat>.NDAA10323 are the (c)(2)(A) direct-jurisdiction cells, drawn at the SA 6691 cells' quantile)
TEXTS = ("S4281", "SA6691", "NDAA10323")
DIRECT = ("SA6691", "NDAA10323")  # the texts whose (c)(2) reaches the allies' items directly (no essential-components route)


def on(cfg) -> bool:
    """Whether the reach factors apply: model.service_reach q8 and a text with a reach table (TEXTS)."""
    m = cfg["model"]
    return m.get("service_reach", "broad") == "q8" and m.get("bill_text", "S4281") in TEXTS


def response(cfg) -> str:
    """model.bis_response (default unspecified), checked against RESPONSES."""
    r = cfg["model"].get("bis_response", "unspecified")
    if r not in RESPONSES:
        raise ValueError(f"model.bis_response: unknown response {r!r} (one of {', '.join(RESPONSES)})")
    return r


def _cb(p, cat, resp, text="S4281"):
    """A cb cell under the BIS response: the drawn value, or its monotone map onto the low or the high end of its range. Under a text
    with its own row (reach.cb.<cat>.<text>: SA 6691's direct jurisdiction; D-HC-50) that row, with no response map: the text
    fixes the route the responses choose between under S. 4281."""
    own = f"reach.cb.{cat}.{text}"
    if text != "S4281" and own in p:
        return p[own]
    name = f"reach.cb.{cat}"
    x = p[name]
    if resp not in ("R-component", "R-direct"):
        return x
    lo, c, hi = p["_rows"][name]
    if hi <= lo:
        return x
    if resp == "R-component":
        return lo + (x - lo) * (c - lo) / (hi - lo)
    return c + (x - lo) * (hi - c) / (hi - lo)


def cell(p, column, cat, ally=None, resp="unspecified", text="S4281"):
    """The reach of one category under one column (see the module's table)."""
    if column == "cb":
        return _cb(p, cat, resp, text)
    if column == "ca":
        if cat in CA_AS_CURRENT:
            return p[f"reach.cur.{cat}"]
        if cat in CA_SPLIT:
            return p[SPLIT[ally]]
        return p[f"reach.ca.{cat}"]
    return p[f"reach.{column}.{cat}"]


def reach(p, cats, wset, column, ally=None, resp="unspecified", text="S4281"):
    """Effective reach of a column over a set of categories: sum_c w_c x cell_c / sum_c w_c (sequential sums, in the set's order)."""
    num = den = 0.0
    for cat in cats:
        w = p[f"reach.w.{wset}.{cat}"]
        num = num + w * cell(p, column, cat, ally, resp, text)
        den = den + w
    return num / den


# Today's coverage that is fab-specific (D198): 744.6's US-person servicing control reaches only the
# advanced-node fabs of Chinese-headquartered entities (744.6(c)(2)(i), (c)(3)(i)(C), (d)(5); Q8-R2-015, Q8-R2-016, Q8-R2-017 and the
# verifier's correction Q8-V-001), which are the fabs the US lever's pre-cut shares (logic.pre_cut.US, hbm.pre_cut.US) already remove
# from the baseline. Counted in the base it would be counted twice, so on the US lever its base is 0. Every other category's current
# coverage is item-based and fleet-wide (items, technology releases, US-origin software), as is every category's on the allied levers,
# whose pre-cut shares are 0 (logic.pre_cut.NL, hbm.pre_cut.JP/KR/SG): their base is today's coverage.
FAB_SPECIFIC = {"us": ("us_firm",), "ally": ()}


def base(p, cfg, cats, wset):
    """Today's coverage the bill's increment is measured from, over a set (weighted as `reach`): the cur cells, except a category whose
    current coverage is fab-specific and already in the baseline's pre-cut shares (FAB_SPECIFIC), whose base is 0.
    model.service_reach_base increment_all (variant reach_increment_all): every category's cur cell."""
    every = cfg["model"].get("service_reach_base", "by_category") == "increment_all"
    num = den = 0.0
    for cat in cats:
        w = p[f"reach.w.{wset}.{cat}"]
        if every or cat not in FAB_SPECIFIC[wset]:
            num = num + w * p[f"reach.cur.{cat}"]
        den = den + w
    return num / den


def _factor(total, b):
    """The bill's share of the servicing today's controls leave uncovered (and the baseline leaves serviced): (R - B) / (1 - B)."""
    return np.minimum(1.0, np.maximum(0.0, (total - b) / (1.0 - b)))


def factors(p, cfg, lever):
    """The lever's reach factors: {"us": f} for the US lever; {"cb": f, "ca": f} for an allied lever; None for any other lever or
    when the reach does not apply (on(cfg) false: Q5's broad rule)."""
    if not on(cfg):
        return None
    if lever == "US":
        return {"us": _factor(reach(p, US_SET, "us", "us"), base(p, cfg, US_SET, "us"))}
    if lever in ALLIES:
        resp = response(cfg)
        b = base(p, cfg, ALLY_SET, "ally")
        text = cfg["model"].get("bill_text", "S4281")
        return {"cb": _factor(reach(p, ALLY_SET, "ally", "cb", lever, resp, text), b), "ca": _factor(reach(p, ALLY_SET, "ally", "ca", lever), b)}
    return None


# The imposed servicing row (D-HC-64, D-HC-62). scenario.service_denial.imposed carries two quantities: under service_reach broad
# the share denied, reach included; under q8, where reach.cb.* counts the reach, compliance with the reached share.
# - model.imposed_service_row compliance (the config's setting): under q8 with a reach table (`on`), a scenario whose lever's
#   servicing is that row reads scenario.service_compliance.imposed in its place, a row defined as compliance only (0.2 | 0.6 | 1;
#   drawn comonotonic with service_denial.imposed, core.tied_rows, so the numbers are the same draw for draw); denial (variant
#   imposed_service_denial; also a config without the key) reads service_denial.imposed itself.
# - model.cb_service_compliance drawn (variant cb_service_compliance, a named sensitivity): on an allied lever's C-B route in the
#   headline family (the leak path, the steps where the 3(c)(3) column is read), the reached servicing is denied at
#   scenario.service_compliance.imposed instead of in full. Only where servicing otherwise bites in full (china.ally_leak_class "none":
#   ally_leak_scope part, the default, or service); under class the class row already sets it, under all the leak row and window do.
#   full (the config's setting; also a config without the key): compliance 1 from the lever's start.
COMPLIANCE_ROW = "scenario.service_compliance.imposed"
DENIAL_ROW = "scenario.service_denial.imposed"


def own_service_row(cfg, own):
    """The row a lever's own servicing entry (c_A's service:<lever>) is read from: COMPLIANCE_ROW in DENIAL_ROW's place under
    model.imposed_service_row compliance with the reach on; otherwise the entry itself."""
    if own == DENIAL_ROW and on(cfg) and cfg["model"].get("imposed_service_row", "denial") == "compliance":
        return COMPLIANCE_ROW
    return own


def cb_compliance(cfg) -> bool:
    """Whether the C-B route's reached servicing is denied at COMPLIANCE_ROW (model.cb_service_compliance drawn, with the reach on)."""
    return cfg["model"].get("cb_service_compliance", "full") == "drawn" and on(cfg)


def imposed_service(c_A, lever) -> bool:
    """A scenario without leak:<lever> whose allied servicing is the US imposing (the cb column): imposed:<lever>, or the phase-2 imposed
    denial row as the lever's servicing (M-NLimposed-p2, the phase-2/3 imposed scenarios)."""
    return bool(c_A.get(f"imposed:{lever}")) or c_A.get(f"service:{lever}") == "scenario.service_denial.imposed"


def coherent(cert, resp) -> bool:
    """Whether a certification scenario and a BIS response make sense together (docs/phase8b/readings/SVC.md). A response has nothing
    to act on outside the C-B scenarios: coherent (ignored)."""
    if cert not in C_B or resp == "unspecified":
        return True
    return cert in REQUIRES.get(resp, C_B)


def check(cfg, c_A) -> None:
    """Raise if the scenario puts an ally in a certification scenario that the BIS response contradicts (only under the reach): for a
    report that pairs a configuration with scenarios."""
    if not on(cfg):
        return
    resp = response(cfg)
    if resp == "R-component" and cfg["model"].get("bill_text", "S4281") in DIRECT:
        raise ValueError(
            f"model.bis_response R-component contradicts {cfg['model']['bill_text']}: its (c)(2) reaches the allies' items "
            "directly, with no essential-components route (block NDA, D-HC-50; D-RS-ADD237-07)"
        )
    for ally in ALLIES:
        if c_A.get(ally) and not coherent(scenario_of(cfg, ally, c_A), resp):
            raise ValueError(
                f"model.bis_response {resp} contradicts {ally}'s certification scenario {scenario_of(cfg, ally, c_A)} "
                f"({resp} goes only with {', '.join(REQUIRES[resp])}; docs/phase8b/readings/SVC.md)"
            )


def combinations(cert_scenarios=SCENARIOS, responses=RESPONSES):
    """Every (certification scenario, BIS response) pair: (cert, resp, status), status coherent, ignored (no (c)(3) rules for the
    response to act on) or incoherent. For the reports and the readings."""
    out = []
    for c in cert_scenarios:
        for r in responses:
            status = "ignored" if c not in C_B and r != "unspecified" else "coherent" if coherent(c, r) else "incoherent"
            out.append((c, r, status))
    return out
