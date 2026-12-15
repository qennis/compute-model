"""Parameter rows a model configuration draws but does not read (D-HC-23).

The function, unread_rows, lives in model.core (the Morris and Sobol screens use it to drop the rows); it is re-exported here.

A structural setting can leave a row in the parameter tables that the default no longer reads: it is still drawn, so it still enters
the sensitivity analyses and the value of information, where a run made before the change ranks it as if it mattered. The decision
brief and the model card mark such rows (pipeline.reports.decision_brief, pipeline.reports.model_card) and do not count them in a
ranking. The rules, from the model code that reads each row:

- model.<j>_share (model.core.share_rows): split reads west.<j>.exposure x west.<j>.origin_share in place of
  west.<j>.china_share; joint reads west.<j>.china_share and not west.<j>.exposure (origin_share is read under both);
- model.import_rate (model.china.import_pace): own reads <group>.rate_q in place of <group>.M0_rel for every group with a
  rate_q row; relative reads M0_rel and not rate_q;
- model.tc_depth (model.core.depth_rows): shared reads retal.TC.depth for every input, not the group rows of
  tc_depth_groups; split reads every row (retal.TC.depth stays read by the inputs no group lists).
- model.<j>_supply (model.core.own_supply): own reads west.<j>.supply_own in place of west.supply_slack x
  west.<j>.supply_ratio0 (under any west_supply but common; the ratio0 row is then read and discarded, which moves nothing); common
  reads supply_ratio0 and not supply_own.
- model.west_supply (model.west._sites): common reads no input's west.<j>.supply_own or west.<j>.spare_china
  (every input is in the common pool: west.supply_slack x supply_ratio0, and west.spare_china_share); own, own_net and own_gate read
  them (nd_magnet's supply_own under its own setting, above).
- model.consumable_cover (model.core.cover_months): own reads <part>.cover_months in place of stock.cover_months x
  <part>.cover_scale for every part with a cover_months row (the scale row is then read and discarded, which moves nothing); scaled
  reads cover_scale and not cover_months (stock.cover_months stays read by every other part).
- model.hbm_headroom (model.core.headroom_scale): binding reads hbm.backend_headroom (the HBM chain's capacity at its
  tightest step) in place of hbm.headroom (the step multipliers stay read, as the steps' slack over the tightest); common reads
  hbm.headroom and not hbm.backend_headroom.
- model.leak_runoff (model.china, the allied leakage's run-off): step reads ally.leakage.window_q (the scenario key
  leak_window_q) and not ally.leakage.decay_q; exponential reads decay_q and not window_q.
- the yield curves (model.core._unread_curves): a curve.* row is read only by a segment the
  configuration has (china._curve): the reference curve SMIC N+2 (defect-limited) always; the AI logic lines on model.curve_ai at
  model.smic_op; CXMT's share on model.curve_hbm under front_end_split pooled only; the rest on model.curve_rest under fleet_split;
  each on the curved channels of the scanner table in use (model.scanner_table), overlay in model.overlay_mode's columns. Under
  yield_map node_x, service_fade single or a table with no curved channel no curve row is read. Every other curve row is unread (the
  N+3 rows under curve_ai n2, the 16/14nm rows under curve_rest n28, G4 under split, the linear overlay columns under rss, ...).
- model.west_core (D-RS-C2-14): buildout reads none of the West core's rows (west_core.*). model.west_core_power (under
  stockflow; D-RS-AL-01, -01b): anchored scales every cohort's kW so the end-2026 stock needs (1 + west.chip_margin) x GW0, so
  GW0 (west_core.gw0.us) and kW per chip (west_core.kw_per_*) cancel from compute, months and binding, exact to rounding
  (<= 3e-14 relative): the power path's scale is west.chip_margin (grade C). gw0.us still sets the reported GW lines
  (installed_power, power_short), so it is listed as "not read by compute or months" (model.core.PARTLY_READ), not unread; kW
  reaches only diagnostics: unread. margin takes GW0 from the stock's rated need: gw0.us unread, kW "not read by compute or
  months" (it sets the GW lines). evidence reads both. Under any power setting west_core.b300e_per_wafer.* feed only the wafers
  diagnostic (unread), and under west_core_scope west west_core.us_flow_ratio.* move only the US region (unread). The screens
  score compute and months, so all of these are left out of them.
- model.growth_basis (FIX-050) and model.tc_depth_draw (FIX-051) read the same rows under either setting: no rule. Under
  tc_depth_draw comonotonic the group depth rows are read but drawn as a function of retal.TC.depth's draw (tied_to, below).

Tied rows (D-HC-26, D228): a row drawn at its anchor's quantile (model.core.tied_rows; FIX-051) is one
uncertainty with its anchor, not a parameter of its own: knowing the anchor's draw fixes it. The value of information and the
variance shares score the group under the anchor (whose own estimate already conditions on the whole group) and give the tied rows
zero, with the anchor named (pipeline.validation.voi, pipeline.validation.evppi); the decision brief and the model card mark them.
"""

from __future__ import annotations

from collections.abc import Iterable

# unread_rows lives with the model code that reads the rows (the sensitivity screens use it too); re-exported here
from model.core import tied_rows
from model.core import unread_rows as unread_rows


def tied_to(cfg: dict, params: Iterable[str]) -> dict[str, str]:
    """{row: anchor} for the rows in `params` that the configuration draws at an anchor's quantile (model.core.tied_rows), where
    the anchor is in `params` too and read by the configuration. A tie whose anchor is unread is no tie here (D-HC-63/64): the row
    is read and scored itself, the anchor scores zero as unread; otherwise both would score zero (under the defaults
    scenario.service_compliance.imposed, whose anchor scenario.service_denial.imposed is unread). A config without the
    setting ties only the always-on twins (the .derisk rows and the compliance row; model.core.tied_rows)."""
    params = set(params)
    un = unread_rows(cfg, params)
    return {r: a for r, a in tied_rows(cfg).items() if r in params and a in params and a not in un}


def tied_why(anchor: str) -> str:
    """The note a tied row carries in place of its own score."""
    return f"scored with {anchor}: drawn at its quantile (model.core.tied_rows), one uncertainty with it"
