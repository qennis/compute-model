"""China's cost of reallocation and fade on the rest of its fleet (SPEC_v1 section 3a: realloc_cost, fade_loss).

The two tables phase 6 writes (rest_cost6.csv, fade_loss6.csv) are built here, by the functions model.p5out and model.p6out call
(the same rows, bit for bit: the reproduction gate), and beside them the per-draw usd line `realloc_cost` for every response
(econ.china_econ.run). The rest's output shares come from the core (model.china: z["rest"], z["rest_even"], z["fade"]); this module
only reads them from the ensemble's stack (pair -> series -> draws x quarters since the cut).

realloc_cost (D-B4-01): the rest of China's fleet (mature logic, NAND, commodity DRAM, power/analog: mature-node, phone-chip and DRAM
output) gives up output to feed the AI fabs. Two readings, never summed:
  direct  rest_loss - rest_loss_cut of the same scenario: the output the reallocation moves, on that scenario's own fleet path
          (the core's raw_rest_even less raw_rest; zero under policy none by construction);
  paired  rest_loss - rest_loss_cut of policy none, same regime, same response, same draws: rest_cost6's "from reallocation" part,
          which also carries the policy's knock-on effects on the fleet path. Reported as part paired_diagnostic, provisional: it is
          negative at the median because the core wears one shared tool and parts pool at the AI chain's utilisation, so reallocation
          lowers wear for the rest (its rest_loss_cut falls below none's); D-B4-01.
In usd at the rest's fab-gate value, drawn per draw (econ.cn.rest_value_usd_bn_yr, B16: 36 | 66 | 111 bn USD a year).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

CASES = ["hold", "fold"]
# rest_cost6's literal fab-gate values (B16), kept as they were for the reproduction of its columns
REST_VALUE_LITERAL = (66.0, 36.0, 111.0)
FADE_SERIES = ("fade_loss_ai", "fade_loss_rest", "rest_loss")


def POL(pol):
    """The pair-name suffix of a reallocation policy (blank for none)."""
    return "" if pol == "none" else f"-{pol}"


def name(regime, pol):
    """The (allied, retaliation) pair of a regime and reallocation policy (model.p5out.name)."""
    return f"M{POL(pol)}" + ("-fold" if regime == "fold" else ""), ("TCf" if regime == "fold" else "TC")


def _q(d):
    """model.p2out._q itself (quantiles by quarter since the cut), so the tables stay the phase-6 tables bit for bit."""
    from model.p2out import _q as q

    return q(d)


def rest_cost_rows(stack, pols, regimes=CASES):
    """rest_cost5.csv / rest_cost6.csv's rows (model.p5out section 5): the rest's loss share, total and from reallocation (less
    policy none's cut-only loss on the same draws), with the usd columns at B16's literal 66 (36-111) bn USD a year on the median."""
    v, lo, hi = REST_VALUE_LITERAL
    rows = []
    for regime in regimes:
        cut_only = stack[name(regime, "none")]["rest_loss_cut"]
        for pol in pols:
            ser = stack[name(regime, pol)]
            for part, x in (("total", ser["rest_loss"]), ("from reallocation", ser["rest_loss"] - cut_only)):
                q = _q(x)
                rows.append(
                    pd.DataFrame(
                        dict(
                            regime=regime,
                            policy=pol,
                            part=part,
                            **q,
                            usd_bn_yr_p50=q["p50"] * v,
                            usd_bn_yr_p50_low_value=q["p50"] * lo,
                            usd_bn_yr_p50_high_value=q["p50"] * hi,
                        )
                    )
                )
    return rows


def fade_rows(stack, pols, tag):
    """fade_loss6.csv's rows for one slice (model.p6out._slice): the fade's loss on the AI subfleet and the rest, and the rest's loss,
    by regime and policy. tag: the slice's columns (p, smic_op)."""
    rows = []
    for regime in CASES:
        for pol in pols:
            ser = stack[f"M{POL(pol)}" + ("-fold" if regime == "fold" else ""), "TCf" if regime == "fold" else "TC"]
            for s in FADE_SERIES:
                rows.append(pd.DataFrame(dict(regime=regime, policy=pol, series=s, **tag, **_q(ser[s]))))
    return rows


def realloc_shares(stack, pols, regimes=CASES):
    """{(regime, policy): {reading: draws x quarters}} of the rest's output share given up to reallocation (direct and paired)."""
    out = {}
    for regime in regimes:
        none = stack[name(regime, "none")]
        for pol in pols:
            ser = stack[name(regime, pol)]
            out[regime, pol] = {"direct": ser["rest_loss"] - ser["rest_loss_cut"], "paired": ser["rest_loss"] - none["rest_loss_cut"]}
    return out


def fade_shares(stack, pols, regimes=CASES):
    """{(regime, policy): {series: draws x quarters}} of the fade's loss shares (fade_loss: output lost on unserviced tools)."""
    return {(regime, pol): {s: stack[name(regime, pol)][s] for s in ("fade_loss_ai", "fade_loss_rest")} for regime in regimes for pol in pols}


def annual_usd(share, value_bn_yr, cut_q, start_year, quarters_per_year=4):
    """Per draw and calendar year, bn USD: the sum over the year's quarters of share x value / 4.

    share: draws x (K+1) quarters since the cut; value_bn_yr: (draws,) the drawn annual value; cut_q: (draws,) each draw's cut quarter
    counted from the grid's first quarter (start_year Q1). A quarter before the cut costs nothing. Returns (years, draws x years,
    covered: years in which every draw's quarters are all inside its slice or before its cut)."""
    share = np.asarray(share, float)
    n, k1 = share.shape
    cut_q = np.asarray(cut_q, int)
    last = int(cut_q.max()) + k1  # first calendar quarter index past every draw's slice
    n_years = -(-last // quarters_per_year)
    cal = np.zeros((n, n_years * quarters_per_year))
    idx = cut_q[:, None] + np.arange(k1)[None, :]
    np.put_along_axis(cal, idx, share * np.asarray(value_bn_yr, float)[:, None] / quarters_per_year, axis=1)
    usd = cal.reshape(n, n_years, quarters_per_year).sum(axis=2)
    end = (np.arange(n_years) + 1) * quarters_per_year  # quarter index past each year's last quarter
    covered = end[None, :] <= (cut_q[:, None] + k1)
    years = start_year + np.arange(n_years)
    return years, usd, covered.all(axis=0)
