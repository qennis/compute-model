"""China's carrying and buying-ahead cost of idle and stockpiled tools and parts (SPEC_v1 section 3a: idle_stockpile_cost; D-B4-02).

Per draw, in bn USD, on the shared draw index: the core's own drawn rows (surge.*, t.us_rule, idle.*; the model's X) and this module's
rows (params_china_econ/china_econ.csv, econ.cn.*, drawn with model.core.sample on the same seed and n: each row its own stream). The
core is not touched: the cost follows from the mechanics' drawn sizes, as the core states them (china.surge_multiple, surge_at,
surge_share), priced at China's customs import values.

Parts (each a `part` of the line; never summed with another line; the parts may be summed within the line only where they are all
`diff`):
  buying_ahead_tools  model.surge (on by default; off under the response no_buying_ahead): between passage and the cut China orders
                      tools at m = min(surge.multiple, surge.delivery_cap) times the pace over the window W (t.us_rule, or
                      surge.window_q under surge_window cut), of the share s the cut removes (surge_scope cut; 1 under all). Value
                      V = (m - 1) W s o T / 4, T the annual import value of front-end tools (econ.cn.tool_imports_usd_bn_yr, HS 8486.20),
                      o the Chinese-owned share (econ.cn.cn_owned_share; the foreign-owned fabs are exempt, D-B4-04).
                      The stock stands in for (m - 1) W quarters of the imports the cut stops, so it is held on average (m - 1) W / 2
                      quarters longer than a tool bought at the baseline pace, plus econ.cn.ahead_idle_q quarters crated before a
                      bay and a crew are free. Cost (r + d) V H / 4 over H quarters from the cut, r = econ.cn.fin_rate,
                      d = econ.cn.idle_depr_rate_yr. Baseline 0 (no cut, no surge); diff = shocked.
  buying_ahead_parts  the same for parts (surge.parts.multiple under surge_parts own; the tools' multiple under tool), at the parts'
                      import value (econ.cn.parts_imports_usd_bn_yr, HS 8486.90) and cut share, carried at r only (inventory is not
                      depreciated) for (m_p - 1) W / 2 quarters.
  idle_underused      installed tools the binding step leaves unused (idle.logic.share on the litho share of the fleet's value,
                      idle.etch.share on etch's): (r + d) x value a year. A level (baseline = shocked): the shock does not create
                      it. diff 0 where the model leaves the pool alone (idle_tools off); not_built under idle_tools responses, where
                      the core puts some of it to work but does not report how much (bounds: -level to 0).
  idle_warehoused     tools bought and not installed (idle.warehoused.share of the fleet's value), as idle_underused.
The fleet's value is the gross customs value of the front-end tools China imported (econ.cn.fleet_value_usd_bn) x the Chinese-owned
share (econ.cn.cn_owned_share, D-B4-04).
Not built: the pullforward (model.pullforward), which the core applies cut or no cut (its diff is zero by construction; its level
is a baseline cost outside the shock); a price premium on tools bought in a rush; storage cost (small beside financing).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PARTS = ("buying_ahead_tools", "buying_ahead_parts", "idle_underused", "idle_warehoused")


def _col(D, name):
    return np.asarray(D[name], float)


def surge_window(X, cfg):
    """The surge window in quarters per draw (china.surge_at): t.us_rule under surge_window us_rule or group (group adds the quarters
    from the US cut to a group's own first cut, not tracked here: the US-cut window is its lower bound), surge.window_q under cut."""
    how = cfg["model"].get("surge_window", "cut")
    return _col(X, "surge.window_q") if how == "cut" else _col(X, "t.us_rule")


def surge_multiples(X, cfg):
    """(tools, parts) multiples of the baseline pace per draw (china.surge_multiple)."""
    tool = np.minimum(_col(X, "surge.multiple"), _col(X, "surge.delivery_cap"))
    part = _col(X, "surge.parts.multiple") if cfg["model"].get("surge_parts", "tool") == "own" else tool
    return tool, part


def components(X, E, cfg):
    """Per-draw sizes: {part: dict(value=bn USD carried, rate=bn USD a year while carried, hold_q=quarters carried)}.

    X: the model's draws (DataFrame, the core's row names); E: this module's draws (econ.cn.*); cfg: the run's config (flags)."""
    m = cfg["model"]
    n = len(X)
    r, d = _col(E, "econ.cn.fin_rate"), _col(E, "econ.cn.idle_depr_rate_yr")
    out = {}
    owned = _col(E, "econ.cn.cn_owned_share")
    W = surge_window(X, cfg)
    mt, mp = surge_multiples(X, cfg)
    on = bool(m.get("surge"))
    scope_all = m.get("surge_scope", "all") == "all"
    for part, mult, pace, share, carry, idle_q in (
        ("buying_ahead_tools", mt, "econ.cn.tool_imports_usd_bn_yr", "econ.cn.cut_share_tools", r + d, _col(E, "econ.cn.ahead_idle_q")),
        ("buying_ahead_parts", mp, "econ.cn.parts_imports_usd_bn_yr", "econ.cn.cut_share_parts", r, np.zeros(n)),
    ):
        s = np.ones(n) if scope_all else _col(E, share)
        q_ahead = np.maximum(mult - 1.0, 0.0) * W  # quarters of the whole pace bought ahead
        # D-B4-04: only the Chinese-owned fabs' imports (econ.cn.cn_owned_share) buy ahead; the foreign-owned fabs are exempt
        value = q_ahead * s * _col(E, pace) * owned / 4.0 if on else np.zeros(n)
        hold = q_ahead / 2.0 + idle_q if on else np.zeros(n)
        out[part] = dict(value=value, rate=value * carry, hold_q=np.where(value > 0, hold, 0.0))
    fleet = _col(E, "econ.cn.fleet_value_usd_bn") * owned  # D-B4-04: the Chinese-owned fleet only
    under = fleet * (_col(E, "econ.cn.w_litho") * _col(X, "idle.logic.share") + _col(E, "econ.cn.w_etch") * _col(X, "idle.etch.share"))
    ware = fleet * _col(X, "idle.warehoused.share")
    for part, value in (("idle_underused", under), ("idle_warehoused", ware)):
        out[part] = dict(value=value, rate=value * (r + d), hold_q=np.full(n, np.inf))
    return out


def annual(comp, cut_q, start_year, n_years):
    """Per part: draws x years of bn USD (calendar years start_year ..). A buying-ahead stock is carried from the cut's quarter for
    hold_q quarters (a fractional last quarter pro rata); an idle pool is carried every year in full."""
    cut_q = np.asarray(cut_q, float)
    starts = np.arange(n_years * 4, dtype=float)  # calendar quarter index from start_year Q1
    out = {}
    for part, c in comp.items():
        rate_q = c["rate"][:, None] / 4.0
        if np.isinf(c["hold_q"]).all():
            cover = np.ones((len(cut_q), starts.size))
        else:
            a, b = cut_q[:, None], cut_q[:, None] + c["hold_q"][:, None]
            cover = np.clip(np.minimum(starts[None, :] + 1, b) - np.maximum(starts[None, :], a), 0.0, 1.0)
        out[part] = (rate_q * cover).reshape(len(cut_q), n_years, 4).sum(axis=2)
    return out


def status(part, level, cfg):
    """The grid status of a part's cell (SPEC section 3: ok | provisional | not_built; never blank)."""
    idle_on = bool(cfg["model"].get("idle_tools"))
    if part.startswith("idle_"):
        if level == "diff":
            return "not_built" if idle_on else "ok"
        return "provisional"
    return "provisional"


def levels(part, usd, cfg):
    """{level: draws x years} for a part: baseline, shocked and diff as the part defines them (module docstring)."""
    zero = np.zeros_like(usd)
    if part.startswith("buying_ahead"):
        return {"baseline": zero, "shocked": usd, "diff": usd}
    if cfg["model"].get("idle_tools"):
        return {"baseline": usd, "shocked": usd, "diff": np.full_like(usd, np.nan)}  # not_built: the core's use of the pool
    return {"baseline": usd, "shocked": usd, "diff": zero}


def frame(comp_annual, years, cfg):
    """Long per-draw table: draw, part, level, year, usd_bn."""
    rows = []
    for part, usd in comp_annual.items():
        for level, x in levels(part, usd, cfg).items():
            n, ny = x.shape
            rows.append(pd.DataFrame(dict(draw=np.repeat(np.arange(n), ny), part=part, level=level, year=np.tile(years, n), usd_bn=x.reshape(-1))))
    return pd.concat(rows, ignore_index=True)
