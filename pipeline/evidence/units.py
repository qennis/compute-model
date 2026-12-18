"""Units: one pint registry for evidence and parameters, and the mapping from the project's free-text units to it.

Parameter units (every unit string in params*/*.csv) are mapped exhaustively: every one must resolve, and a test checks that.
Evidence units (about a thousand free-text strings) are mapped where they are units at all; the rest
(qualitative, labels, mixed units such as "US$ / % of value") are kept as text with unit_valid = False.

Counting units are dimensions of their own, so a derivation that turns tools a year into scanners a quarter type-checks,
while one that adds tools to wafers does not. Shares, ratios, multiples, quantiles and probabilities are dimensionless.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pint

DEFINITIONS = """
tool = [tool]
scanner = tool
system = tool
light_source = tool
part = [part]
kit = part
wafer = [wafer]
die = [die]
chip = [chip]
gpu = chip
card = chip
package = chip
hbm_unit = [hbm_unit]
compute_unit = [compute]
H100e = compute_unit
tool_pass = [tool_pass]
employee = [person]
person = employee
fte = employee
profile = [profile]
posting = [posting]
occurrence = [event]
event = occurrence
USD = [usd]
EUR = [eur]
RMB = [cny]
JPY = [jpy]
KRW = [krw]
TWD = [twd]
quarter = 3 * month = qtr
power_unit = [power_unit]
pulse = [pulse]
lever = [lever]
percentage_point = [percentage_point]
index_point = [index_point]
"""


@lru_cache(maxsize=1)
def registry() -> pint.UnitRegistry:
    """A pint registry with the project's unit definitions."""
    ureg = pint.UnitRegistry()
    for line in DEFINITIONS.strip().splitlines():
        ureg.define(line.strip())
    return ureg


# Every unit string used in params*/*.csv -> a pint expression. Dimensionless kinds keep their meaning in `kind`.
PARAM_UNITS: dict[str, tuple[str, str]] = {
    "share": ("dimensionless", "share"),
    "quarters": ("quarter", "duration"),
    "year": ("year", "calendar year (a date on the decimal-year axis)"),
    "multiple": ("dimensionless", "multiple"),
    "ratio": ("dimensionless", "ratio"),
    "share per quarter": ("1/quarter", "rate"),
    "lever": ("dimensionless", "lever name (categorical)"),
    "per quarter": ("1/quarter", "rate"),
    "": ("dimensionless", "unstated"),
    "nm": ("nanometer", "length"),
    "-": ("dimensionless", "unstated"),
    "multiplier": ("dimensionless", "multiple"),
    "Weibull shape": ("dimensionless", "shape parameter"),
    "share of the donor pool": ("dimensionless", "share"),
    "share of fleet": ("dimensionless", "share"),
    "share of t=0 capacity": ("dimensionless", "share"),  # <g>.dom_n0_share, the domestic share of t=0 capacity (D339)
    "share of nonfab.licensed.cap": ("dimensionless", "share"),  # concession.cap_rise
    "share of the category's servicing": ("dimensionless", "share"),  # the reach cells reach.<column>.<category>
    "share of the ally's servicing": ("dimensionless", "share"),  # the NL and JP own-law splits
    "relative weight": ("dimensionless", "weight"),  # the headcount weights reach.w.*
    "months": ("month", "duration"),
    "share of China share": ("dimensionless", "share"),
    "years": ("year", "duration"),
    "parts/tool": ("part/tool", "intensity"),
    "multiple of baseline tool imports": ("dimensionless", "multiple"),
    "quantile": ("dimensionless", "quantile"),
    "share of group": ("dimensionless", "share"),
    "units/quarter": ("1/quarter", "flow (model units)"),
    "share of throughput": ("dimensionless", "share"),
    "x fab output per quarter at 2027Q1": ("dimensionless", "multiple"),
    "tools (weight)": ("tool", "count (relative weight)"),
    "tools": ("tool", "count"),
    "tools (relative weights)": ("tool", "count (relative weight)"),
    "probability": ("dimensionless", "probability"),
    "share of tools": ("dimensionless", "share"),
    "share of compute": ("dimensionless", "share"),  # conv.scv.infer_share (D-PILZ-MERGE-ALLCOMPUTE-01)
    "accelerators": ("chip", "count"),  # conv.scv.n_run, conv.scv.n_island (D-PILZ-MERGE-ALLCOMPUTE-01)
    "share of tier drift removed": ("dimensionless", "share"),  # svc.scanner_q1.reach_* (D-RS-FADE-06)
    "share of scanner hours": ("dimensionless", "share"),  # svc.scanner_q1.repair_down (D-RS-FADE-06)
    "units/unit power": ("1/power_unit", "intensity (model units)"),
    "tool-passes/unit": ("tool_pass", "intensity (model units)"),
    "multiplier on hbm.headroom": ("dimensionless", "multiple"),
    "share of installed per quarter": ("1/quarter", "rate"),
    "tools/quarter": ("tool/quarter", "flow"),
    "correlation": ("dimensionless", "correlation"),
    "share of the gap": ("dimensionless", "share"),
    "units/unit": ("dimensionless", "intensity (model units)"),
    "weight": ("dimensionless", "weight"),
    "tool-passes/wafer": ("tool_pass/wafer", "intensity"),
    "x imports": ("dimensionless", "multiple"),
    "yield": ("dimensionless", "share"),
    "compute/chip": ("compute_unit/chip", "intensity"),
    "compute/unit power": ("compute_unit/power_unit", "efficiency"),
    "multiple of baseline pace": ("dimensionless", "multiple"),
    "per tool-quarter": ("1/(tool*quarter)", "rate per tool"),
    "share per event": ("1/event", "loss per event"),
    "hours per event": ("hour/event", "duration per event"),
    "hours per quarter": ("hour/quarter", "conversion"),
    # repl.rent.*, repl.buy.*: a price per H100e counts the H100e as a unit, as the evidence's price per GPU-hour
    # (USD/hour) and per chip (USD) count the GPU; the per-H100e conversion is in each derivation's formula
    "USD per H100e-hour": ("USD / hour", "price per H100e-hour (rent)"),
    "USD per H100e": ("USD", "price per H100e (purchase)"),
    "share a year": ("1/year", "rate"),  # repl.decline_yr
    "kits/tool": ("part/tool", "intensity"),
    "share of domestic litho tools": ("dimensionless", "share"),
    "x cap0": ("dimensionless", "multiple"),
    "x litho imports per tool": ("dimensionless", "multiple"),
    "x Western tool": ("dimensionless", "multiple"),
    "x stock.cover_months": ("dimensionless", "multiple"),
    "months of gross failures": ("month", "duration (stock cover)"),
    "months of non-poolable failures": ("month", "duration (stock cover)"),
    "wafers/quarter": ("wafer/quarter", "flow"),
    "dies/wafer": ("die/wafer", "intensity"),
    "HBM units/chip": ("hbm_unit/chip", "intensity"),
    "quarters of t=0 output": ("quarter", "duration (stock in quarters of output)"),
    "elasticity": ("dimensionless", "elasticity"),
    "share of output": ("dimensionless", "share"),
    "multiple of baseline chip output": ("dimensionless", "multiple"),
    "quarters after 2027Q1": ("quarter", "date offset"),
    "quarters after the cut begins": ("quarter", "date offset"),
    "exponent": ("dimensionless", "exponent"),
    "quarters after the cuts begin": ("quarter", "date offset"),
    "quarters from enactment": ("quarter", "duration (phase 8b timing rows)"),
    "quarters after day 150": ("quarter", "duration (phase 8b timing rows)"),
    "share of baseline output": ("dimensionless", "share"),
    "quarters of t=0 chip output": ("quarter", "duration (stock in quarters of output)"),
    "share of t=0 chip output per quarter": ("1/quarter", "rate"),
    "share of logic output": ("dimensionless", "share"),
    "power": ("power_unit", "model units"),
    "share of P_W0 per quarter": ("1/quarter", "rate"),
    "share of power additions": ("dimensionless", "share"),
    "share of the storage/UPS segment": ("dimensionless", "share"),
    "share of gate": ("dimensionless", "share"),
    "share of soften_full_q": ("dimensionless", "share"),
    "multiple of P_W0": ("dimensionless", "multiple"),
    # compute in millions of H100-equivalents (the research's unit), and a yearly drain
    "M H100e": ("1e6 * H100e", "stock (compute)"),
    "M H100e per quarter": ("1e6 * H100e / quarter", "flow (compute)"),
    "share per year": ("1/year", "rate"),
    "W (facility) per H100e": ("watt / H100e", "intensity (facility power per compute)"),  # params_levels/ (D-RS-D1-03)
    "TB/s per H100e": ("terabyte / second / H100e", "intensity (memory bandwidth per compute)"),  # params_levels/bandwidth.csv (D-PILZ-BANDWIDTH-03)
    "M chips a year": ("1e6 * chip / year", "flow (chips)"),  # nonhbm.demand_cap_mcards_yr (D-PILZ-BANDWIDTH-02)
    "H100e per chip": ("H100e / chip", "intensity (compute per chip)"),  # nonhbm.h100e_per_card0 (D-PILZ-BANDWIDTH-02)
    # D-RS-INT-07: params/west_retal.csv (west.P_W0_gw, west.v2s.*) and params/west_core.csv (D-RS-C2-14) rows; a B300e is
    # counted as a chip (its H100e content is the drawn row west_core H100e per B300e, so no fixed conversion is defined)
    "GW": ("gigawatt", "power"),
    "GW facility": ("gigawatt", "power (facility)"),
    "months of China-origin use": ("month", "duration (stock cover)"),
    "B300e per wafer": ("chip / wafer", "intensity (chips per wafer)"),
    "B300e per year": ("chip / year", "flow (chips)"),
    "H100e per B300e": ("H100e / chip", "intensity (compute per chip)"),
    "H100e per H200": ("H100e / chip", "intensity (compute per chip)"),  # conv.h100e_per_h200 (D-RS-FILL237-01)
    "M H200": ("1e6 * chip", "stock (chips)"),  # h200.hk_stock_m (D-RS-FILL237-01c)
    "kW facility per B300e": ("kilowatt", "power per B300e (the B300e counted as the unit, as lane B2's per-H100e prices)"),
    "per year": ("1/year", "rate"),  # D337: VA/K, value added a year per unit of capital stock
    "USD bn a year": ("1e9 * USD / year", "money a year"),  # econ.china_econ: customs import paces, the rest's fab-gate value
    "USD bn": ("1e9 * USD", "money"),  # econ.china_econ: the imported tool fleet's gross customs value
    "hard-downs per tool per year": ("1/year", "rate"),  # fade.discrete.<class>.hard_down_yr (D-RS-E2-1)
    "share of hard-downs": ("dimensionless", "share"),  # fade.discrete.<class>.fix_inhouse
    "share of unserviced tools": ("dimensionless", "share"),  # fade.discrete.<class>.stockout_max
    "share of the cut": ("dimensionless", "share"),  # takeover.re_*_max (D-RS-E2-2)
    # retaliation build (params_retal/, plan section retaliation_cost; D288-D297): stock in weeks, table-year money, the 2025 price
    # conversion (deflator ratios and exchange rates), toolmakers' fiscal-year revenue, and two shares
    "weeks": ("week", "duration (stock cover)"),
    "USD mn, 2017": ("1e6 * USD", "money (2017 prices)"),
    "USD mn, 2019": ("1e6 * USD", "money (2019 prices)"),
    "JPY mn, 2020": ("1e6 * JPY", "money (2020 prices)"),
    "EUR million, 2025": ("1e6 * EUR", "money (2025)"),
    "USD million, FY to 30 Jun 2026": ("1e6 * USD", "money (fiscal year)"),
    "USD million, FY to 26 Oct 2025": ("1e6 * USD", "money (fiscal year)"),
    "USD million, FY to 28 Jun 2026": ("1e6 * USD", "money (fiscal year)"),
    "JPY million, FY to Mar 2026": ("1e6 * JPY", "money (fiscal year)"),
    # params_econ/toolmaker_revenue.csv (D-B3-01)
    "EUR million a year": ("1e6 * EUR", "money (a year, latest fiscal year)"),
    "USD million a year": ("1e6 * USD", "money (a year, latest fiscal year)"),
    "JPY million a year": ("1e6 * JPY", "money (a year, latest fiscal year)"),
    "share of revenue": ("dimensionless", "share"),
    "share of China system sales": ("dimensionless", "share"),
    "share of displaced revenue": ("dimensionless", "share"),
    "share of service revenue": ("dimensionless", "share"),
    "years of system sales": ("year", "duration"),
    "share of sub_full_q": ("dimensionless", "share"),
    "share of the stockpile releasable to civilians": ("dimensionless", "share"),
    "ratio (USD, 2025 / 2017)": ("dimensionless", "price ratio"),
    "ratio (USD, 2025 / 2019)": ("dimensionless", "price ratio"),
    "ratio (USD, 2025 / 2020)": ("dimensionless", "price ratio"),
    "ratio (JPY, 2025 / 2020)": ("dimensionless", "price ratio"),
    "ratio (KRW, 2025 / 2019)": ("dimensionless", "price ratio"),
    "ratio (TWD, 2025 / 2019)": ("dimensionless", "price ratio"),
    "ratio (EUR, 2025 / 2019)": ("dimensionless", "price ratio"),
    "JPY per USD, 2020": ("JPY / USD", "exchange rate"),
    "JPY per USD, 2025": ("JPY / USD", "exchange rate"),
    "KRW per USD, 2019": ("KRW / USD", "exchange rate"),
    "KRW per USD, 2025": ("KRW / USD", "exchange rate"),
    "TWD per USD, 2019": ("TWD / USD", "exchange rate"),
    "TWD per USD, 2025": ("TWD / USD", "exchange rate"),
    "EUR per USD, 2019": ("EUR / USD", "exchange rate"),
    "EUR per USD, 2025": ("EUR / USD", "exchange rate"),
}

# Common evidence unit strings -> pint expressions (others go through the cleaner below, then fail softly).
EVIDENCE_UNITS: dict[str, str] = {
    "%": "percent",
    "percent": "percent",
    "% domestic": "percent",
    "% of value": "percent",
    "% share": "percent",
    "% of total net sales": "percent",
    "% of net system sales": "percent",
    "% of revenue": "percent",
    "% of market": "percent",
    "% of supply": "percent",
    "% of purchases": "percent",
    "% of units": "percent",
    "% of equipment": "percent",
    "% domestic equipment": "percent",
    "% (approx.)": "percent",
    "% efficiency": "percent",
    "% ad valorem": "percent",
    "% MFU": "percent",
    "% of respondents": "percent",
    "fraction": "dimensionless",
    "share": "dimensionless",
    "share of capacity": "dimensionless",
    "share of wafer revenue": "dimensionless",
    "probability": "dimensionless",
    "multiple": "dimensionless",
    "per quarter": "1/quarter",
    "nm": "nanometer",
    "nm (3 sigma)": "nanometer",
    "nm on-product overlay": "nanometer",
    "nm pitch": "nanometer",
    "pm": "picometer",
    "mm2": "millimeter**2",
    "months": "month",
    "days": "day",
    "weeks": "week",
    "hours": "hour",
    "year": "year",
    "years": "year",
    "quarters (accounting life)": "quarter",
    "months (shipment to acceptance)": "month",
    "t": "metric_ton",
    "t/yr": "metric_ton/year",
    "t/month": "metric_ton/month",
    "t/qtr": "metric_ton/quarter",
    "kg": "kilogram",
    "kg/yr": "kilogram/year",
    "t REO": "metric_ton",
    "g/drive": "gram",
    "GWh": "gigawatt_hour",
    "GWh/yr": "gigawatt_hour/year",
    "GW": "gigawatt",
    "MW": "megawatt",
    "USD": "USD",
    "US$": "USD",
    "USD bn": "1e9*USD",
    "US$B": "1e9*USD",
    "USD million": "1e6*USD",
    "US$M": "1e6*USD",
    "USD/yr": "USD/year",
    "USD bn/yr": "1e9*USD/year",
    "USD million/yr": "1e6*USD/year",
    "$/kg": "USD/kilogram",
    "EUR m": "1e6*EUR",
    "EUR million": "1e6*EUR",
    "EUR billion": "1e9*EUR",
    "JPY million": "1e6*JPY",
    "JPY billion": "1e9*JPY",
    "JPY 100 million": "1e8*JPY",
    "USD thousand": "1e3*USD",
    "USD billion": "1e9*USD",  # the toolmakers' filing units (D-B3-01)
    "RMB": "RMB",
    "RMB bn": "1e9*RMB",
    "RMB M": "1e6*RMB",
    "RMB 10,000": "1e4*RMB",
    "units": "dimensionless",
    "units/yr": "1/year",
    "units/yr (customs)": "1/year",
    "count": "dimensionless",
    "systems": "tool",
    "systems (approx., litho plus metrology)": "tool",
    "tools (台)": "tool",
    "units (台/套)": "tool",
    "light sources": "tool",
    "GPUs": "chip",
    "cards": "chip",
    "units (packages)": "chip",
    "910C packages (Epoch estimate)": "chip",
    "H100e": "H100e",
    "wafers/mo": "wafer/month",
    "k wafers/month (12-inch)": "1e3*wafer/month",
    "DRAM wafers/month into HBM": "wafer/month",
    "FTE": "fte",
    "employees": "employee",
    "employees (approx.)": "employee",
    "people": "person",
    "staff": "person",
    "LinkedIn profiles": "profile",
    "profiles": "profile",
    "postings": "posting",
    "posting": "posting",
    "occurrences": "occurrence",
    "billion pulses": "1e9*pulse",
    "pulses": "pulse",
    "TFLOPS": "dimensionless",
    "wt%": "percent",
    # D-RS-STG-01: never coerce a unit into another quantity. pint reads a bare "pp" as a typographic point (a length) and "fm" as
    # fermi; a percentage-point change is not a percent, an index (base in the row's notes) is not a count.
    "pp": "percentage_point",
    "percentage points": "percentage_point",
    "fm": "femtometer",
    "index": "index_point",
    "per week": "1/week",
    "units (systems)": "tool",
}

NON_UNITS = re.compile(r"^(|qualitative|n/a.*|date|dates|label|text|status|policy|spec|various|scheme|mixed|rule scope|sigma)$", re.I)


def param_unit(text: str) -> tuple[str, str]:
    """(pint expression, kind) for a parameter's unit string. Raises KeyError on an unknown string."""
    expr, kind = PARAM_UNITS[text.strip()]
    registry().parse_expression(expr)  # fails loudly if the mapping is wrong
    return expr, kind


def evidence_unit(text: str) -> tuple[str, bool]:
    """(pint expression or '', valid) for an evidence unit string. Non-units and mixed units are ('', False)."""
    t = (text or "").strip()
    if NON_UNITS.match(t):
        return "", False
    expr = EVIDENCE_UNITS.get(t)
    if expr is None:
        if any(sep in t for sep in (";", " / ", ",")):  # several quantities in one cell
            return "", False
        cleaned = re.sub(r"\s*\(.*?\)\s*", " ", t).strip()
        expr = EVIDENCE_UNITS.get(cleaned, cleaned)
        # pint would read "hours-days" as a subtraction and "weeks/months" (a range in words) as a ratio: refuse both,
        # and anything with a currency sign or several words.
        if re.search(r"[-$+]|\s", expr) and expr not in EVIDENCE_UNITS.values():
            return "", False
        parts = expr.split("/")
        times = {"second", "minute", "hour", "day", "week", "month", "quarter", "year"}
        if len(parts) == 2 and all(p.rstrip("s").lower() in times for p in parts):
            return "", False
    try:
        registry().parse_expression(expr)
        return expr, True
    except Exception:  # pint raises several error types for unparseable strings
        return "", False


def dimensionality(expr: str) -> str:
    """The dimensionality of a unit expression, as a string."""
    return str(registry().parse_expression(expr or "dimensionless").dimensionality)
