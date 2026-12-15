"""Derivation methods: functions that take evidence rows (and arguments) and return a parameter's (low, central, high).

Every parameter's values come from exactly one derivation (evidence/tables/derivations.csv names it). The methods are
transformation (a value computed from evidence: adopted, rounded, interpolated, shifted, complemented), bounding (a range that
covers the evidence), pooling, elicitation, and explicit judgement with its reason; plus scenario definitions and definitional
constants. A function returns three strings, written verbatim to the params
file; numbers are formatted with :g unless `display` strings are given (and then they are checked to equal the number).
"""

from __future__ import annotations

import ast
import functools
import json
import math
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Context:
    """What a derivation can read: evidence rows by id (legacy_fields parsed), and parameters already derived."""

    evidence: dict[str, dict]
    derived: dict[str, tuple[str, str, str]] = field(default_factory=dict)
    elicitations: list[dict] | None = None  # rows of evidence/tables/elicitations.csv; None: read the table when needed
    # BUG-09 (D-RS-AUD-01): a value read follows supersession by the rule grades use (pipeline.evidence.inforce): a cited superseded id reads the
    # fields of its in-force row when that set is one row; a split (several in-force rows) reads the cited row itself. False: the
    # cited row's own fields, the rule before (tests compare the two).
    follow_supersession: bool = True
    _step: tuple[int, dict[str, list[str]]] | None = field(default=None, init=False, repr=False, compare=False)

    def in_force_id(self, evidence_id: str) -> str:
        """The id a value read of `evidence_id` resolves to (itself unless superseded by exactly one in-force row)."""
        if not self.follow_supersession:
            return evidence_id
        from pipeline.evidence.inforce import resolve, steps_from

        if self._step is None or self._step[0] != len(self.evidence):
            self._step = (len(self.evidence), steps_from((k, v["fields"]) for k, v in self.evidence.items() if isinstance(v.get("fields"), dict)))
        step = self._step[1]
        if evidence_id not in step:
            return evidence_id
        s = resolve(evidence_id, step)
        return s[0] if len(s) == 1 and s[0] in self.evidence else evidence_id

    def fields(self, evidence_id: str) -> dict:
        return self.evidence[self.in_force_id(evidence_id)]["fields"]

    def row(self, evidence_id: str) -> dict:
        return self.evidence[evidence_id]


FUNCTIONS: dict[str, Callable] = {}


def method(fn: Callable) -> Callable:
    """Register a derivation function in FUNCTIONS under "module:name"."""
    FUNCTIONS[f"{fn.__module__}:{fn.__name__}"] = fn
    return fn


def fmt(x: float | None) -> str:
    """A number in %g form, or an empty string for None."""
    return "" if x is None else f"{x:g}"


def _display(values: tuple[float | None, float | None, float | None], args: dict) -> tuple[str, str, str]:
    """Strings to write: :g of each number, or the `display` strings when given (each must equal its number)."""
    disp = args.get("display")
    if not disp:
        return fmt(values[0]), fmt(values[1]), fmt(values[2])
    for d, v in zip(disp, values):
        if (d == "") != (v is None) or (v is not None and not math.isclose(float(d), v, rel_tol=0, abs_tol=1e-12)):
            raise ValueError(f"display {disp} does not equal the computed values {values}")
    return tuple(disp)  # type: ignore[return-value]


def _f(x: str) -> float | None:
    return None if x in ("", None) else float(x)


# --- explicit judgement, scenario definitions, constants ------------------------------------------------------------------


@method
def judgement(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Explicit judgement: the values chosen by the modeller, with the reason recorded beside them. The evidence ids (if any)
    are what informed the choice; they do not compute it."""
    return args["value_low"], args["value_central"], args["value_high"]


@method
def scenario_definition(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """A value fixed by the definition of a scenario or a slice (not uncertain within it)."""
    return args["value_low"], args["value_central"], args["value_high"]


@method
def definitional_constant(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """A unit conversion or accounting constant: the product of its defining factors, e.g. hours in a quarter = 91 days x 24."""
    v = math.prod(float(x) for x in args["factors"])
    return _display((None, v, None), args)


# --- transformations of evidence --------------------------------------------------------------------------------------------


@method
def adopt_range(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Adopt the low/central/high of one sourcing-table row (the model parameter it proposes values for): its strings verbatim,
    or formatted with :g (args format = "g"), or given display strings checked to equal its numbers."""
    f = ctx.fields(evidence_ids[0])
    if args.get("format") == "g" or args.get("display"):
        return _display((_f(f["low"]), _f(f["central"]), _f(f["high"])), args)
    return f["low"], f["central"], f["high"]


@method
def adopt_claim(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Adopt the low / value / high of one ingested claim (the claims template: `value` is the central), formatted with :g:
    e.g. a research handoff's proposed values, ingested as an evidence row of their own (evidence/proposals/).
    args `suffix`: a unit written after each number in the claim's fields (e.g. "M" in "0.36M"), dropped before reading."""
    f = ctx.fields(evidence_ids[0])
    sfx = args.get("suffix", "")
    num = lambda k: _f(str(f.get(k, "")).strip().removesuffix(sfx) if sfx else f.get(k, ""))
    lo, c, hi = num("low"), num("value"), num("high")
    if c is None and args.get("central") == "midpoint" and lo is not None and hi is not None:
        c = (lo + hi) / 2  # a range with no central stated: drawn uniform, so its central is the midpoint
    return _display((lo, c, hi), args)


@method
def table_columns(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Read three columns of a derived-table row (e.g. Q1 drift_estimates uptime_low/central/high), optionally rounded."""
    f = ctx.fields(evidence_ids[0])
    vals = tuple(_f(f[c]) if c else None for c in args["columns"])
    if "round" in args:
        vals = tuple(None if v is None else round(v, args["round"]) for v in vals)
    return _display(vals, args)  # type: ignore[arg-type]


@method
def table_value(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """One column of a derived-table row as a fixed value, optionally rounded (e.g. the litho import-year weights)."""
    v = _f(ctx.fields(evidence_ids[0])[args["column"]])
    if "round" in args and v is not None:
        v = round(v, args["round"])
    return _display((None, v, None), args)


@method
def complement_reversed(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """1 - x of one end of an evidence range, as a fixed value: e.g. p (set-up not restored) = 1 - B13b's Chinese correction,
    with the slices reversed (p low = 1 - correction high). The range's columns are prefix + low/central/high, or args `columns`
    (low, central, high), e.g. a claims-template row's low/value/high."""
    f = ctx.fields(evidence_ids[0])
    cl, cc, ch = args.get("columns") or [args["prefix"] + k for k in ("low", "central", "high")]
    end = {"low": f[ch], "central": f[cc], "high": f[cl]}[args["slice"]]
    return _display((None, 1 - float(end), None), args)


@method
def operating_point_interval(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """D50 over an interval of SMIC's operating point (Q2 operating_point_sweep.csv rows for one node): low = the lowest
    interpolated P10 over the interval, central = the P50 at its midpoint, high = the highest P90 (41-point grid), rounded."""
    rows = sorted((ctx.fields(e) for e in evidence_ids), key=lambda r: float(r["OPO_nm"]))
    x = np.array([float(r["OPO_nm"]) for r in rows])
    col, (a, b) = args["column"], args["interval"]
    grid = np.linspace(a, b, 41)
    series = {k: np.array([float(r[f"{col}_{k}"]) for r in rows]) for k in ("P10", "P50", "P90")}
    lo = float(np.interp(grid, x, series["P10"]).min())
    hi = float(np.interp(grid, x, series["P90"]).max())
    c = float(np.interp((a + b) / 2, x, series["P50"]))
    return _display((round(lo, 3), round(c, 3), round(hi, 3)), args)


@method
def copy_parameter(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """The same values as another parameter (e.g. a row that stands in for a missing one)."""
    return ctx.derived[args["parameter"]]


@method
def calendar_shift(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """A calendar-year parameter moved back by the offset between a backtest's start and the model's (2027Q1)."""
    lo, c, hi = ctx.derived[args["parameter"]]
    v = round(float(c) - args["shift_years"], 6)
    return _display((None, v, None), args)


@method
def smic_inflow(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """SMIC's advanced-line scanner inflow a quarter (configs/smic.yaml): B20's new imports plus diversion in place, summed
    end by end; the high end capped so that the low starting fleet plus `quarters` of inflow stays within `cap_tools`
    (CTS's upper count for SMIC Shanghai plus the NXT:2050i arrivals), rounded down to 0.1."""
    imp, div, n0 = (ctx.fields(e) for e in evidence_ids)
    lo = float(imp["low"]) + float(div["low"])
    c = float(imp["central"]) + float(div["central"])
    hi = min(float(imp["high"]) + float(div["high"]), math.floor((args["cap_tools"] - float(n0["low"])) / args["quarters"] * 10) / 10)
    return _display((round(lo, 6), round(c, 6), round(hi, 6)), args)


@method
def headroom_from_utilisation(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Spare capacity from reported utilisation u (a share of capacity in use): headroom = 1/u - 1. args["utilisation"] maps each
    evidence id to the percentages it reports (each checked to appear in the row as "<value>%"); low from the highest utilisation,
    central from their mean, high from the lowest, rounded to args["round"] (4) decimals. No derivation uses it at present."""
    values: list[float] = []
    for eid, pcts in args["utilisation"].items():
        if eid not in evidence_ids:
            raise ValueError(f"{eid} is not among the derivation's evidence ids")
        text = json.dumps(ctx.fields(eid), ensure_ascii=False)
        for v in pcts:
            if f"{v:g}%" not in text:
                raise ValueError(f"{v}% is not in evidence row {eid}")
            values.append(v / 100)
    r = args.get("round", 4)
    lo, c, hi = 1 / max(values) - 1, 1 / (sum(values) / len(values)) - 1, 1 / min(values) - 1
    return _display((round(lo, r), round(c, r), round(hi, r)), args)


def _states(ctx: Context, eid: str, x: float | str) -> bool:
    """Whether evidence row `eid` states the number (or phrase) x anywhere in its record (formatted :g, or as written)."""
    text = json.dumps(ctx.fields(eid), ensure_ascii=False) + " " + json.dumps(ctx.row(eid).get("grade", ""))
    if isinstance(x, str):
        return x in text
    return any(s in text for s in {f"{x:g}", f"{x}", f"{x:.2f}".rstrip("0").rstrip("."), f"{100 * x:g}%"})


@method
def adopt_values(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Transformation: the parameter's values are an evidence row's (for evidence the bootstrap could not link by name).
    args value_low / value_central / value_high (as written in the params file) and `from`: {evidence id: [the numbers or phrase the
    row states for them]}; each is checked to appear in that row's record, and each number to equal one of the parameter's values."""
    vals = [args["value_low"], args["value_central"], args["value_high"]]
    nums = {float(v) for v in vals if v not in ("", None) and re.fullmatch(r"-?[0-9.eE+-]+", str(v))}
    for eid, xs in args["from"].items():
        if eid not in evidence_ids:
            raise ValueError(f"{eid} is not among the derivation's evidence ids")
        for x in xs:
            if not _states(ctx, eid, x):
                raise ValueError(f"evidence row {eid} does not state {x!r}")
            if not isinstance(x, str) and not any(math.isclose(float(x), n, rel_tol=1e-9, abs_tol=1e-12) for n in nums):
                raise ValueError(f"{x} from {eid} is not one of the parameter's values {vals}")
    return args["value_low"], args["value_central"], args["value_high"]


@method
def covers_evidence(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Bounding: a range that covers the evidence. args value_low / value_central / value_high and `covers`: {evidence
    id: [numbers the row states]}; each number is checked to appear in its row and to lie within [low, high]. The central is the
    row's own (the reason says how it was set). A covered row that restates the derivation (a derived row whose low, value and
    high are the derivation's own range) is refused: it would make the check vacuous."""
    lo, hi = float(args["value_low"]), float(args["value_high"])
    for eid, xs in args["covers"].items():
        if eid not in evidence_ids:
            raise ValueError(f"{eid} is not among the derivation's evidence ids")
        if restates(ctx.fields(eid), args):
            raise ValueError(f"evidence row {eid} restates the derivation's own range: it is not evidence of it")
        for x in xs:
            if not _states(ctx, eid, x):
                raise ValueError(f"evidence row {eid} does not state {x!r}")
            if not lo - 1e-12 <= float(x) <= hi + 1e-12:
                raise ValueError(f"{x} from {eid} lies outside [{lo}, {hi}]")
    return args["value_low"], args["value_central"], args["value_high"]


def restates(fields: dict, args: dict) -> bool:
    """Whether an evidence row is a derived reading whose low, value and high are the derivation's value_low, value_central and
    value_high."""
    if str(fields.get("uncertainty_type", "")).strip() != "derived":
        return False
    try:
        mine = [float(fields[k]) for k in ("low", "value", "high")]
        theirs = [float(args[k]) for k in ("value_low", "value_central", "value_high")]
    except (KeyError, TypeError, ValueError):
        return False
    return all(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12) for a, b in zip(mine, theirs))


def numbers_written(text: str) -> list[float]:
    """Every number written in a text as a number of its own (4 is not in 0.04 or 14), a percentage also as a share (12% gives 12
    and 0.12)."""
    out: list[float] = []
    for m in re.finditer(r"(?<![\d.])(\d+(?:,\d{3})*(?:\.\d+)?)(\s?%)?", text):
        v = float(m.group(1).replace(",", ""))
        out += [v, v / 100] if m.group(2) else [v]
    return out


def writes_number(ctx: Context, eid: str, x: float) -> bool:
    """Whether evidence row `eid` writes the number x in its record as a number of its own (the strict check)."""
    text = json.dumps(ctx.fields(eid), ensure_ascii=False)
    return any(math.isclose(v, x, rel_tol=1e-9, abs_tol=1e-12) for v in numbers_written(text))


_OPERATORS: dict[type, Callable] = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
_FUNCTIONS: dict[str, Callable] = {"min": min, "max": max, "round": round}


def formula_value(expr: str, names: dict[str, float]) -> float:
    """The value of an arithmetic formula over named numbers: + - * /, parentheses, unary minus, numbers, the names given, and
    min, max and round. The formula is parsed with ast and evaluated node by node over that whitelist; any other node (an
    attribute, a power, a comparison, a string, another function, an unknown name) is refused. Never eval."""

    def value(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return value(node.body)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
            return -value(node.operand) if isinstance(node.op, ast.USub) else value(node.operand)
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in names:
            return names[node.id]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS and node.args and not node.keywords:
            return _FUNCTIONS[node.func.id](*(value(a) for a in node.args))
        raise ValueError(f"{type(node).__name__} is not allowed in a formula: {ast.unparse(node) if isinstance(node, ast.expr) else expr!r}")

    try:
        return value(ast.parse(expr, mode="eval"))
    except (SyntaxError, ZeroDivisionError, TypeError) as e:
        raise ValueError(f"formula {expr!r}: {e}") from e


@functools.lru_cache(maxsize=1)
def registered_decisions() -> frozenset[str]:
    """The ids registered in analysis_plan/decisions.yaml and deviations.yaml (kept_ends cite one)."""
    import yaml

    root = Path(__file__).resolve().parents[2] / "analysis_plan"
    ids: set[str] = set()
    for f in ("decisions.yaml", "deviations.yaml"):
        doc = yaml.safe_load(open(root / f))
        items = doc.get("entries", doc.get("deviations", [])) if isinstance(doc, dict) else doc
        ids.update(str(e["id"]) for e in items if isinstance(e, dict) and "id" in e)
    return frozenset(ids)


# The registered range-rule source of each kept end (D-RS-RRTRIAGE-08, FB-RRN-01): (row, end) -> (decision id, prior end). The
# prior is the end of the range the range rule keeps (CONVENTIONS.md s. 2); a kept end may only widen it. A new entry is a reviewed
# change. WF6 (D-RS-RRTRIAGE-01b: where the definition corrections D340 / D349 also narrowed the high, only the narrowing is undone):
# the high's prior is the range registered before D340 / D349, 0.3|0.6|0.9 (9d5bab67 S4 for west.wf6.china_share; rc.share.wf6.*
# until 3ab19054), kept at 0.9; the low's prior is the low the definition corrections widened it to, which stands (D340 0.05; D349a
# 0, tw 0.05: integration 745f9fef's lows).
_WF6_LOWS = {
    "west.wf6.china_share": 0.05,
    "rc.share.wf6.us": 0.0,
    "rc.share.wf6.jp": 0.0,
    "rc.share.wf6.nl": 0.0,
    "rc.share.wf6.kr": 0.0,
    "rc.share.wf6.tw": 0.05,
}
KEPT_END_SOURCES: dict[tuple[str, str], tuple[str, float]] = {
    **{(r, "low"): ("D-RS-RRTRIAGE-01b", lo) for r, lo in _WF6_LOWS.items()},
    **{(r, "high"): ("D-RS-RRTRIAGE-01b", 0.9) for r in _WF6_LOWS},
}
# The current end of each registered kept end (D-RS-WG-01, PF-RR-1): the end the row carried before the kept step, from the record
# (integration 745f9fef's params, the base D-RS-RRTRIAGE-08a names: the lows as _WF6_LOWS; highs 0.30, rc.share.wf6.tw 0.65). A kept
# end may never give a range narrower than either its prior or its current end (widen_only_bound). A new entry is a reviewed change.
KEPT_END_CURRENT: dict[tuple[str, str], float] = {
    **{(r, "low"): lo for r, lo in _WF6_LOWS.items()},
    **{(r, "high"): (0.65 if r == "rc.share.wf6.tw" else 0.30) for r in _WF6_LOWS},
}


def widen_only_bound(end: str, prior: float, current: float) -> float:
    """D-RS-WG-01: the reference a widen-only end is held to, the wider of its prior and current ends: a low may not exceed
    min(prior, current), a high may not fall below max(prior, current)."""
    if not all(math.isfinite(v) for v in (prior, current)):  # D-RS-WG-01b (FB-WG-01): NaN compares False; fail closed
        raise ValueError(f"widen_only_bound: a non-finite prior {prior} or current end {current}")
    if end == "low":
        return min(prior, current)
    if end == "high":
        return max(prior, current)
    raise ValueError(f"widen_only_bound: {end!r} is not low or high")


def widen_only_narrows(end: str, x: float, prior: float, current: float) -> bool:
    """D-RS-WG-01: True when the end x gives a range narrower than the prior range or the current range at that end."""
    if not math.isfinite(x):  # D-RS-WG-01b (FB-WG-01)
        raise ValueError(f"widen_only_narrows: a non-finite {end} end {x}")
    ref = widen_only_bound(end, prior, current)
    return x > ref + 1e-12 if end == "low" else x < ref - 1e-12


@method
def computed(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Transformation: the parameter's values computed from numbers the evidence states: a sum of rows, a weighted
    mean, a complement, a unit conversion (months / 3), ... args `inputs`: {name: [evidence id, the number as the row states it]},
    each checked to be written in that row as a number of its own; `formula`: {low, central, high}, arithmetic over the input names
    (formula_value; an end left out is empty); optional `params`, {name: [parameter, end]} read from a parameter derived earlier; optional `constants`,
    {name: [number, reason]}, named judgement constants; optional `kept_ends`, {low | high: [value, prior, reason, decision id]},
    a kept widen-only end declared as a judgement end (not a formula end), no narrower than its prior or current end (D-RS-WG-01), its decision id and prior
    the registered range-rule source of that row's end (KEPT_END_SOURCES; args `row` names the row), bracketing the central;
    optional `display`; and value_low / value_central / value_high, the parameter's values
    as the params file writes them, which the formula must give exactly. The derivation's reason says where the formula is written."""
    names: dict[str, float] = {}
    for name, (eid, x) in args["inputs"].items():
        if eid not in evidence_ids:
            raise ValueError(f"{eid} is not among the derivation's evidence ids")
        if not writes_number(ctx, eid, float(x)):
            raise ValueError(f"evidence row {eid} does not write the number {x}")
        names[name] = float(x)
    # optional `params` (D-RS-FADE-06l): {name: [parameter, "low" | "central" | "high"]}, a parameter derived earlier in the table
    # (ctx.derived), read rather than typed
    for name, (param, end) in args.get("params", {}).items():
        if param not in ctx.derived:
            raise KeyError(f"{param} is not derived before this row (computed reads parameters derived earlier)")
        names[name] = float(ctx.derived[param][("low", "central", "high").index(end)])
    # optional `constants` (D-RS-FADE-06l): {name: [number, "why"]}, a judgement constant named, with its reason, not typed bare
    for name, (x, why) in args.get("constants", {}).items():
        if not str(why).strip():
            raise ValueError(f"constant {name}: no reason given")
        names[name] = float(x)
    formula = args["formula"]
    vals = tuple(formula_value(formula[k], names) if formula.get(k, "") != "" else None for k in ("low", "central", "high"))
    # optional `kept_ends` (D-RS-RRTRIAGE-06, -08): {"low" | "high": [value, prior, reason, decision id]}, a kept widen-only end
    # declared as a judgement end (not a formula end): never narrower than its prior end, and its decision id and prior are the
    # registered range-rule source of this row's end (KEPT_END_SOURCES, args `row`); it must bracket the computed central
    kept = args.get("kept_ends", {})
    if kept:
        vals = list(vals)
        row = args.get("row", "")
        for end, spec in kept.items():
            if end not in ("low", "high"):
                raise ValueError(f"kept_ends: {end!r} is not low or high")
            if formula.get(end, "") != "":
                raise ValueError(f"kept_ends: the {end} end is also a formula end")
            x, prior, why, dec = spec
            x, prior = float(x), float(prior)
            if not (math.isfinite(x) and math.isfinite(prior)):  # D-RS-WG-01b (FB-WG-01): NaN passes every comparison; refuse it
                raise ValueError(f"kept_ends: the {end} end {x} or its prior {prior} is not finite")
            if len(str(why).strip()) < 20:
                raise ValueError(f"kept_ends: the {end} end needs a reason (at least 20 characters)")
            if dec not in registered_decisions():
                raise ValueError(f"kept_ends: {dec!r} is not registered in analysis_plan")
            if (row, end) not in KEPT_END_SOURCES:
                raise ValueError(f"kept_ends: no registered range-rule source for {row!r} {end} (KEPT_END_SOURCES)")
            src_dec, src_prior = KEPT_END_SOURCES[(row, end)]
            if dec != src_dec:
                raise ValueError(f"kept_ends: {dec!r} is not the registered range-rule source of {row} {end} ({src_dec})")
            if abs(prior - src_prior) > 1e-12:
                raise ValueError(f"kept_ends: prior {prior:g} is not the registered prior of {row} {end} ({src_prior:g})")
            if (row, end) not in KEPT_END_CURRENT:  # D-RS-WG-01: fails closed without the row's current end
                raise ValueError(f"kept_ends: no registered current end for {row!r} {end} (KEPT_END_CURRENT)")
            current = KEPT_END_CURRENT[(row, end)]
            if widen_only_narrows(end, x, prior, current):  # D-RS-WG-01: against max(prior, current), not the prior alone
                raise ValueError(
                    f"kept_ends: the {end} end {x:g} narrows its prior {prior:g} or its current end {current:g} "
                    f"(widen-only: the {end} may be no narrower than {widen_only_bound(end, prior, current):g})"
                )
            vals[("low", "central", "high").index(end)] = x
        lo, c, hi = vals
        if c is None or (lo is not None and lo > c + 1e-12) or (hi is not None and hi < c - 1e-12):
            raise ValueError(f"kept_ends {kept} do not bracket the computed central {c}")
        vals = tuple(vals)
    out = _display(vals, args)  # type: ignore[arg-type]
    want = (args["value_low"], args["value_central"], args["value_high"])
    if out != want:
        raise ValueError(f"the formula gives {out}, the parameter's values are {want}")
    return out


# --- bounding ---------------------------------------------------------------------------------------------------------------


@method
def widened_range(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Bounding: the evidence row's range widened to the project's width rule (grade C may only widen; ranges must reach
    high/low >= 3 or +-50% for shares). The chosen ends are recorded in args and checked to contain the evidence range."""
    f = ctx.fields(evidence_ids[0])
    cl, cc, ch = args.get("columns", ["low", "central", "high"])  # B13b's subsystem table names them china_recal_low, ...
    lo, c, hi = _f(f[cl]), _f(f[cc]), _f(f[ch])
    out = (args["value_low"], args["value_central"], args["value_high"])
    olo, ohi = _f(out[0]), _f(out[2])
    if lo is not None and olo is not None and olo > lo + 1e-12 or hi is not None and ohi is not None and ohi < hi - 1e-12:
        raise ValueError(f"widened range {out} does not contain the evidence range {(lo, c, hi)}")
    return out


@method
def range_of_values(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Bounding: a range chosen to cover the values the evidence measures, its low, central and high given in args, with a check
    that every measured value (a row's value, and its low and high where given) lies in [low, high]. args `measures` names the
    cited rows that measure the quantity itself; the other cited rows bear on it without measuring it (the tool counts behind a
    share, a dated transfer) and are not checked. Without `measures`, every cited row is checked."""
    out = (args["value_low"], args["value_central"], args["value_high"])
    c = _f(out[1])
    lo, hi = (c if x is None else x for x in (_f(out[0]), _f(out[2])))
    if lo is None or hi is None or not lo <= (lo if c is None else c) <= hi:
        raise ValueError(f"range {out} is not low <= central <= high")
    for e in args.get("measures", evidence_ids):
        if e not in evidence_ids:
            raise ValueError(f"{e} is checked but not cited")
        f = ctx.fields(e)
        for k in ("value", "low", "high"):
            x = _f(str(f.get(k) or "").strip())
            if x is not None and not lo - 1e-12 <= x <= hi + 1e-12:
                raise ValueError(f"{e}: its {k} {x} lies outside the range {out}")
    return out


def _ordered(out: tuple[str, str, str]) -> tuple[str, str, str]:
    """out unchanged, after checking low <= central <= high (a missing end counts as the central)."""
    c = _f(out[1])
    lo, hi = (c if x is None else x for x in (_f(out[0]), _f(out[2])))
    if lo is None or hi is None or not lo - 1e-12 <= (lo if c is None else c) <= hi + 1e-12:
        raise ValueError(f"range {out} is not low <= central <= high")
    return out


# --- the census-correction rule and the handoffs against the range rule -----------------------------------------------------


@method
def census_rule(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """The census-correction rule (CONVENTIONS.md section 2): the values a correction to the derivation's evidence gives
    under the rule's points (recompute with the corrected number; widening carries; an unsupported central moves, keeping the width;
    narrowing only on A/B evidence), as pipeline.validation.census_rule computed them from validation/census/rule_phase8.yaml. args:
    value_low / value_central / value_high (the result), `before` (the values before the correction carried), `corrected` (the
    correcting evidence ids, each of which the derivation must cite) and `points` (the rule's points applied)."""
    missing = [i for i in args.get("corrected", []) if i not in evidence_ids]
    if missing:
        raise ValueError(f"the corrected rows {missing} are not among the derivation's evidence ids")
    return _ordered((args["value_low"], args["value_central"], args["value_high"]))


@method
def widen_only_union(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """A research handoff's adopted values under the range rule: the widen-only union of the parameter's prior range (args `prior`:
    [low, central, high], the p6 canonical run's values) and the handoff's range, with the handoff's central (the PERT mode). The
    handoff's values are its proposal row's (the first evidence id; claims template), or args `handoff` where the census-correction
    rule recomputed them. args `ends`: the ends that take the union (default both; an end the handoff narrows on A/B evidence keeps
    the handoff's value). A prior with no low or high (a fixed placeholder) has no range at that end, so the handoff's end
    stands."""
    if args.get("handoff"):
        lo, c, hi = (_f(x) for x in args["handoff"])
    else:
        f = ctx.fields(evidence_ids[0])
        lo, c, hi = _f(f.get("low", "")), _f(f.get("value", "")), _f(f.get("high", ""))
    plo, _, phi = (_f(x) for x in args["prior"])
    ends = args.get("ends", ["low", "high"])
    if "low" in ends and plo is not None and lo is not None:
        lo = min(lo, plo)
    if "high" in ends and phi is not None and hi is not None:
        hi = max(hi, phi)
    return _ordered(_display((lo, c, hi), args))


@method
def stated_rule(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """The values a handoff's stated rule gives (a stated rule is the derivation; the written values are transcription): args
    `inputs` {name: number} (each the handoff's own figure, the reason saying where it is written) and `formula` {low, central,
    high}, arithmetic over the names (formula_value; an end left out is empty), with optional `round` (decimals) and `display`."""
    names = {k: float(v) for k, v in args["inputs"].items()}
    vals = tuple(formula_value(args["formula"][k], names) if args["formula"].get(k, "") != "" else None for k in ("low", "central", "high"))
    if "round" in args:
        vals = tuple(None if v is None else round(v, args["round"]) for v in vals)
    return _ordered(_display(vals, args))  # type: ignore[arg-type]


@method
def shifted_parameter(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Another parameter's values with a constant added at each end (e.g. fold.prob.HSUB = fold.prob + 0.05, the Q5 handoff's
    stated rule), rounded to 6 decimals."""
    out = tuple(None if x == "" else round(float(x) + float(args["shift"]), 6) for x in ctx.derived[args["parameter"]])
    return _display(out, args)  # type: ignore[arg-type]


# --- the range rule's replacement branches (CONVENTIONS.md section 2 (b), (c); D-RS-RULE-03, -03b) ----------------------------------

REPLACEMENT_FUNCTIONS = ("elicited_pool", "elicited_slice", "judgement_replacement")


def _registered_at(args: dict, plan_hash: str, param: str) -> str | None:
    """When the pre-registration was registered in the evkit plan registry (pipeline.evkit.ledger), or None: also None when the
    registered plan does not name `param` (the row pooled, or the slice set) among its parameters (D-RS-RULE-03f, R2-08b)."""
    from pipeline.evkit.ledger import registry_lookup

    reg = registry_lookup(plan_hash, args.get("registry"))
    if not reg:
        return None
    named = {x.strip() for x in str(reg.get("parameter", "")).replace(";", ",").split(",")}
    return reg["t"] if param in named else None


def _incumbent(args: dict) -> tuple[float, float, float]:
    lo, c, hi = (float(x) for x in args["incumbent"])
    return lo, c, hi


def _bounds(args: dict) -> tuple[float | None, float | None]:
    b = args.get("bounds") or (None, None)
    return (None if b[0] is None else float(b[0]), None if b[1] is None else float(b[1]))


def _check_result(out: tuple[str, str, str], args: dict, grade: str) -> tuple[str, str, str]:
    want = (args["value_low"], args["value_central"], args["value_high"])
    if out != want:
        raise ValueError(f"the rule gives {out}, the derivation states {want}")
    if "elicitation_grade" in args and args["elicitation_grade"] != grade:
        raise ValueError(f"the rule gives grade {grade}, the derivation states {args.get('elicitation_grade')}")
    return out


def elicited_pool_result(ctx: Context, evidence_ids: list[str], args: dict):
    """The rule's Result for an elicited_pool derivation (also read by the range rule, apply_rederive.range_rule_branch)."""
    from pipeline.derivations import elicitation as E
    from pipeline.derivations import fade_map as F
    from pipeline.derivations.grades import eligible_incumbent

    rows = ctx.elicitations if ctx.elicitations is not None else E.read_table()
    return E.pool(
        rows,
        args["param"],
        args["prereg_sha"],
        _incumbent(args),
        eligible=eligible_incumbent(args["param"]).eligible_c,
        registered_at=_registered_at(args, args["prereg_sha"], args["param"]),
        unit=args.get("unit", ""),
        bounds=_bounds(args),
        how=args.get("pool", "linear"),
        map_free_judgement=bool(args.get("map_free_judgement", False)),
        include=args["elicitation_ids"],
        questions=F.QUESTIONS,
        recorded_only=F.RECORDED_ONLY,
    )


@method
def elicited_pool(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Elicitation (section 2 (c)): the linear pool of the experts' fitted PERTs for args `param` under the pre-registration
    args `prereg_sha` (pipeline.derivations.elicitation.pool: each answer mapped by its registered map; each 5-95 read as a 10-90;
    the 1.5x seed stretch; the union of the supports; the median of the modes; the width floor; grade C, or D if a step is
    missing; widen only if a class is missing or the row is not eligible at the anchor). args: `incumbent` [low, central, high]
    (the row's values before; the range rule checks it); `elicitation_ids` (every answered row); optional `unit`, `bounds`,
    `pool` ("linear"; anything else is refused), `map_free_judgement`, `registry`, `round`. Every row answers a question
    registered in fade_map.QUESTIONS for this parameter, with that question's map (a recorded-only question is refused); and value_low / value_central /
    value_high and `elicitation_grade`, which the rule must give exactly."""
    if "elicitation_grade" not in args:
        raise ValueError("an elicited pool states its grade (elicitation_grade: C, or D if a step is missing)")
    r = elicited_pool_result(ctx, evidence_ids, args)
    k = args.get("round", 6)
    return _check_result(_display((round(r.low, k), round(r.central, k), round(r.high, k)), args), args, r.grade)


def elicited_slice_result(ctx: Context, evidence_ids: list[str], args: dict):
    """(the pooled Result, the slice's new value) for an elicited_slice derivation."""
    from pipeline.derivations import elicitation as E
    from pipeline.derivations import fade_map as F
    from pipeline.derivations.grades import eligible_incumbent

    if args.get("slice") not in F.SLICES:
        raise ValueError(f"slice must be one of {sorted(F.SLICES)} (p_one is never re-anchored or retired)")
    rows = ctx.elicitations if ctx.elicitations is not None else E.read_table()
    eligible = all(eligible_incumbent(p).eligible_c for p in F.SLICES.values())
    r = E.pool(
        rows,
        F.SLICE_SET,
        args["prereg_sha"],
        F.incumbent(),
        eligible=eligible,
        registered_at=_registered_at(args, args["prereg_sha"], F.SLICE_SET),
        bounds=F.BOUNDS,
        include=args["elicitation_ids"],
        questions=F.QUESTIONS,
        recorded_only=F.RECORDED_ONLY,
    )
    if not r.qualifies:  # a slice is a point: a result that does not qualify changes nothing
        return r, F.INCUMBENT[args["slice"]]
    out, _ = E.slice_update("re-anchor", {F.SLICES[k]: v for k, v in F.INCUMBENT.items()}, r)
    return r, out[F.SLICES[args["slice"]]]


@method
def elicited_slice(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Elicitation (section 2 (c), Slices) for the fade protocol's p slices (pipeline.derivations.fade_map): the F5 answers pooled
    on the p basis with bounds 0-1 and the incumbent slices fixed in fade_map, the slices re-anchored (never drawn or averaged), and
    the point value of args `slice` (low / central / high). A result that does not qualify leaves the slice as it is. args:
    `prereg_sha`, `elicitation_ids`, optional `registry`, `round`, and value_central and `elicitation_grade`, which the rule must
    give exactly."""
    if "elicitation_grade" not in args:
        raise ValueError("an elicited slice states its grade (elicitation_grade: C, or D if a step is missing)")
    r, v = elicited_slice_result(ctx, evidence_ids, args)
    out = _display((None, round(v, args.get("round", 6)), None), args)
    return _check_result(out, {"value_low": "", "value_high": "", **args}, r.grade)


def judgement_replacement_result(ctx: Context, evidence_ids: list[str], args: dict):
    """The rule's Result for a judgement_replacement derivation (also read by apply_rederive.range_rule_branch). Each source's
    grade and source id are read from its evidence row (self-authored ids as D), its testimony flag, incentive class and source key
    from evidence/tables/testimony_sources.csv by source id (a testimony-like source not listed there is refused), and a news /
    trade-press row's document-or-testimony from its quantity basis (evidence/tables/quantity_basis.csv, R2-02d); the args give
    only each source's low / central / high (each checked to be written in the row) and keys that can only add merges."""
    from pipeline.derivations import elicitation as E
    from pipeline.derivations.grades import eligible_incumbent

    own = _self_authored()
    register = E.read_testimony()
    basis = E.read_quantity_basis()
    srcs = []
    for eid, s in args["sources"].items():
        if eid not in evidence_ids:
            raise ValueError(f"{eid} is not among the derivation's evidence ids")
        for k in ("low", "central", "high"):
            if not writes_number(ctx, eid, float(s[k])):
                raise ValueError(f"evidence row {eid} does not write its {k} {s[k]}")
        row = ctx.row(eid)
        if not row.get("source_id"):
            raise ValueError(f"evidence row {eid} has no source id: (b) reads independence from the source")
        stype = str(row.get("source_type") or ctx.fields(eid).get("source_type", ""))
        title = str(row.get("source_title") or ctx.fields(eid).get("source_title", ""))
        g = "D" if eid in own else str(row.get("grade", "") or "none")
        srcs.append(
            E.b_source(
                eid, g, float(s["low"]), float(s["central"]), float(s["high"]), str(row["source_id"]), stype, title, list(s.get("keys") or []), register, basis
            )
        )
    return E.replace_b(
        srcs,
        _incumbent(args),
        eligible=eligible_incumbent(args["param"]).eligible_b,
        registered_at=args.get("registered_at"),
        unit=args.get("unit", ""),
        bounds=_bounds(args),
    )


@method
def judgement_replacement(ctx: Context, evidence_ids: list[str], args: dict) -> tuple[str, str, str]:
    """Pooling under section 2 (b): an eligible judgement incumbent replaced on grade-C evidence from two or more independent
    sources (by source id), each stating a quantity on the row's basis (pipeline.derivations.elicitation.replace_b: the union of
    their ranges, floored as in (c); the median of their centrals; one source, or testimony of one incentive class, only widens).
    args: `param`, `incumbent` (the row's values before; the range rule checks it), `registered_at` (after the adoption commit),
    `sources` {evidence id: {"low", "central", "high" (each written in that row), optional "keys" (further independence keys, which
    only merge)}}; optional `unit`, `bounds`, `round`; and value_low / value_central / value_high, which the rule must give
    exactly."""
    r = judgement_replacement_result(ctx, evidence_ids, args)
    k = args.get("round", 6)
    return _check_result(_display((round(r.low, k), round(r.central, k), round(r.high, k)), args), args, r.grade)


def replacement_check(function: str, ctx: Context, evidence_ids: list[str], args: dict, before: tuple[str, str, str]) -> str:
    """'' when a replacement derivation (b) / (c) may change the row: its stated incumbent is the row's actual before-values
    and the rule's result qualifies; else why not (the range rule then falls back to (a))."""
    name = function.split(":")[-1]
    b = [None if x in ("", None) else float(x) for x in before]
    close = lambda x, y: x is not None and y is not None and math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12)  # noqa: E731
    try:
        if name == "elicited_slice":
            from pipeline.derivations import fade_map as F

            r, _ = elicited_slice_result(ctx, evidence_ids, args)
            if not close(b[1], F.INCUMBENT.get(args.get("slice", ""))):
                return f"the protocol's incumbent slice {F.INCUMBENT.get(args.get('slice', ''))} is not the row's value {before[1]}"
        else:
            inc = _incumbent(args)
            if not all(close(x, y) for x, y in zip(b, inc)):
                return f"the stated incumbent {list(inc)} is not the row's values before {before}"
            r = (elicited_pool_result if name == "elicited_pool" else judgement_replacement_result)(ctx, evidence_ids, args)
    except (KeyError, ValueError, TypeError) as e:
        return f"the replacement cannot be checked: {e}"
    return "" if r.qualifies else f"the rule's result does not qualify ({r.label})"


def _self_authored() -> set[str]:
    import csv
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "evidence" / "tables" / "self_authored.csv"
    with open(path, newline="") as fh:
        return {r["evidence_id"] for r in csv.DictReader(fh)}


def call(name: str, ctx: Context, evidence_ids: list[str], args_json: str) -> tuple[str, str, str]:
    """Evaluate the derivation function `name` ("module:function") on the evidence ids and the JSON args."""
    args = json.loads(args_json) if args_json else {}
    args.pop("grade_cap", None)  # read by pipeline.derivations.grades, not by the method (D-HC-26)
    return FUNCTIONS[name](ctx, evidence_ids, args)
