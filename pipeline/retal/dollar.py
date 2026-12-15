"""The dollar step of the retaliation build (analysis_plan.yaml retaliation_cost; S4 design A).

run(case, P, spec, opts) -> Result, per draw: the missing supply of each input in each country (depth x China share x (1 - cover)),
drawn down against the chain stock, rationed over the input's users (pro rata, or named buyers first under TAI-n), an industry's
output falling by 1 - prod_i (1 - min(1, k_i x its shortfall share)), valued at 2025 prices (route A). Lines: direct value added
(the headline), gross output, supplier-chain value added and delayed investment in capital goods (own lines, never added), and the
toolmakers' firm lines with the knock-on share of the year's tool deliveries not made.

CLI: python -m pipeline.retal.dollar [--version v1|v2] [--draws 1000] [--seed 1] [--out DIR] [--params DIR] [--cases ...] [--check]
--version (D323): v1 the registered method; v2 the S5 fixes through the frozen v2 spec's s6_mapping. Every table carries the version,
"scenario estimates, bounded but not validated by backtest" and the rerouting note; the pipeline writes v1 and v2 side by side
(validation/results/retal/v1/, v2/; workflow/Snakefile rule retal_dollar).
--check recomputes into a temporary directory and compares every output with DIR byte for byte (the MANIFEST's git_sha excepted).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import magnets, params, stockout, value
from .draws import Draws, draw
from .stockout import F

LINES = ("va_direct", "go", "upstream_va", "capital_delayed")
QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)
POOL = "__magnet_pool__"
FLAG = re.compile(r"FLAG: ([A-Z_]+)")


METHODS = ("registered", "kint", "registered_old")
# D327 (filed at 76d6b3a): kint is the registered method; the old rule (k on the whole output of every user) is the variant
# registered_old. "registered" stays the old rule's internal name (the frozen backtest specs name it); versioned outputs label it
# registered_old. The CLI's default is kint and registered_old side by side.
METHOD_LABEL = {"registered": "registered_old", "registered_old": "registered_old", "kint": "kint"}
OLD_RULE = ("registered", "registered_old")
# The S6 corrections (D326, D328) as switches: "old" the rules as run in S6 before the corrections, "new" the corrected rules.
CORRECTIONS: dict[str, dict] = {"old": dict(services="split", named_rule="spill", narrow_rule="renorm"),
                                "new": dict(services="record", named_rule="scoped", narrow_rule="subset", pline="consensus",
                                            capital="B")}
# D336 / D337 (filed at 42b6ee8; POST HOC, designed after the anchor bar failed): "new" carries product-line scoping with the blind
# assessors' consensus bands (main's 092) and capital rule B. The named variants: without D336, L8's band rule (pline_rule), capital A.
_NEW = CORRECTIONS["new"]
CORRECTIONS["new-without-D336"] = dict(_NEW, pline="off")
CORRECTIONS["new-pline_rule"] = dict(_NEW, pline="pline_rule")
CORRECTIONS["new-capital-A"] = dict(_NEW, capital="A")
CORRECTIONS["new-magnet-value"] = dict(_NEW, magnet_ration="value")      # named variant (S6/magnet_ration/PLAN.md), never the headline
PLINE_RULES = ("off", "consensus", "pline_rule")
POST_HOC_LABEL = "POST HOC corrected (D336, D337: designed after the anchor bar failed); "


def post_hoc(correction: str) -> bool:
    """A correction set carrying D336 or D337 (post hoc, main's 090): its tables say so."""
    sw = CORRECTIONS.get(correction, {})
    return sw.get("pline", "off") != "off" or sw.get("capital", "current") != "current"

CAPITAL_RULES = ("current", "B", "A")
# D337: a capital cell's buyer family -> its VA/K row
VAK_FAMILY = {"info": "rc.vak.info", "construction": "rc.vak.construction", "services": "rc.vak.services"}
SUBSET_OF = {"narrow": "n"}        # D330: TAI-n-narrow's buyers are a subset of TAI-n's
# Buyer-scoped cuts (D325's TAI-dc; D331's Ann. 61 art. 4): scope -> (the share rows' prefix, the hashed spec list of its buyers)
SCOPES = {"dc": ("rc.dc.share", "case_dc_industries.csv"), "art4": ("rc.art4.share", "case_art4_industries.csv")}
KINT_TAU = "rc.kint.tau"
TAU_ENDS = (0.0001, 0.001, 0.01)        # rc.kint.tau's low, central, high: the ends spec/kint_exposure.csv is computed at


class Exposure:
    """kint's exposure table e (spec/kint_exposure.csv, pipeline.retal.build_kint): (input, country, industry) -> e at tau's three
    ends. A drawn tau reads the table at the largest end at or below it (e is a step function of tau, tabulated at the ends only;
    the formula does not say how to read a tau between ends). A cell not in the table reads e = 1 (no reduction)."""

    def __init__(self, cells: dict[tuple[str, str, str], np.ndarray], default: float = 1.0):
        self.cells, self.default = cells, default

    @classmethod
    def load(cls) -> Exposure:
        params.check_spec()
        cells: dict[tuple[str, str, str], np.ndarray] = {}
        idx = {"low": 0, "central": 1, "high": 2}
        for r in csv.DictReader(io.StringIO((params.SPEC / "kint_exposure.csv").read_text())):
            cells.setdefault((r["input"], r["country"], r["industry"]), np.ones(3, dtype=F))[idx[r["tau_end"]]] = float(r["e"])
        return cls(cells)

    @classmethod
    def ones(cls) -> Exposure:
        return cls({}, 1.0)

    @staticmethod
    def end_index(tau) -> np.ndarray:
        t = np.asarray(tau, dtype=np.float64)
        return (t >= TAU_ENDS[1] * (1 - 1e-9)).astype(int) + (t >= TAU_ENDS[2] * (1 - 1e-9)).astype(int)

    def e(self, i: str, c: str, j: str, end: np.ndarray) -> np.ndarray:
        v = self.cells.get((i, c, j))
        return np.full(len(end), F(self.default)) if v is None else v[end]


@dataclass
class Opts:
    route: str = "A"
    cascade: float | None = None          # holds the case's cascade at a value (TAI's sensitivity 1); None: the case's own
    zero_reroute: bool = False            # the zero-rerouting sensitivity
    chunk: int = 250
    weeks: int | None = None              # None: spec cases.yaml weeks
    method: str = "registered"            # registered | kint (pre-registered, main's reply 028)
    exposure: Exposure | None = None      # kint's e table (None: spec/kint_exposure.csv)
    trace: bool = False                   # keep each (input, country)'s weekly shortfall and use-weighted output hit (backtests)
    cells: bool = False                   # attribute each industry's year-1 lost output to its inputs (pipeline.retal.decomp)
    services: str = "split"               # D326: "split" (the rule before) or "record" (shared-row inputs reach only goods producers
    #                                       and the services their record names; the rest is unpriced, labelled)
    named_rule: str = "spill"             # D328: "spill" (the rule before: named-first, the excess on everyone) or "scoped"
    narrow_rule: str = "renorm"           # D330 (under named_rule scoped): "subset" (a subset case's share capped by its parent's,
    #                                       per industry) or "renorm" (D328 as first implemented: re-normalised over its own set)
    pline: str = "off"                    # D336 (post hoc): "off", or the product-line bands "consensus" (headline) / "pline_rule"
    capital: str = "current"              # D337 (post hoc): "current" (the rule before), "B" (VA/K x capital not delivered), "A"
    magnet_ration: str = "pro_rata"       # the magnet pool's all-buyer rationing: "pro_rata" (the rule) or "value" (named variant,
    #                                       S6/magnet_ration/PLAN.md: the shortfall falls first on the users with the least VA per magnet)


@dataclass
class Result:
    case: str
    n: int
    years: list[int]
    industry: dict[tuple, np.ndarray] = field(default_factory=dict)   # (country, table, industry, line) -> (n, 2Y) USD bn 2025
    names: dict[tuple, str] = field(default_factory=dict)             # (country, table, industry) -> name
    flags: dict[tuple, set] = field(default_factory=lambda: defaultdict(set))
    toolmakers: dict[tuple, np.ndarray] = field(default_factory=dict)  # (firm, line) -> (n, 2Y) USD bn
    knockon: np.ndarray | None = None                                  # (n, 2Y) share of tool deliveries not made
    unpriced: list[dict] = field(default_factory=list)
    label: str = ""
    read: set[str] = field(default_factory=set)                       # every parameter row the run read
    method: str = "registered"
    correction: str = ""                                               # the S6 correction set the run used (CORRECTIONS), if named
    cells: dict[tuple, np.ndarray] = field(default_factory=dict)      # Opts.cells: (country, input, industry) -> (n,) year-1 lost GO
    cell_info: dict[tuple, dict] = field(default_factory=dict)        # Opts.cells: (country, input, industry) -> use share, shortfall
    trace: dict[tuple, np.ndarray] = field(default_factory=dict)      # Opts.trace: (input, country, what) -> (n, W); what in missing,
    #                                                                   shortfall, cover, reroute_cover, use_hit

    def columns(self) -> list[tuple[int, str]]:
        return [(y, "in_year") for y in self.years] + [(y, "cumulative") for y in self.years]

    def country(self, cty: str, line: str) -> np.ndarray:
        out = np.zeros((self.n, 2 * len(self.years)))
        for (c, _, _, ln), v in self.industry.items():
            if c == cty and ln == line:
                out += v
        return out

    def total(self, line: str = "va_direct") -> np.ndarray:
        """All countries' sum of one line (n, 2Y). The headline is va_direct."""
        out = np.zeros((self.n, 2 * len(self.years)))
        for (_, _, _, ln), v in self.industry.items():
            if ln == line:
                out += v
        return out

    def headline(self) -> np.ndarray:
        return self.total("va_direct")


# ------------------------------------------------------------------------------------------------------------- rows by family

class Rows:
    """Lookups of the rc.* rows a run reads, with the spec's fallbacks; records every row read."""

    def __init__(self, P: Draws, sp: params.Spec):
        self.P, self.sp = P, sp
        self.read: set[str] = set()
        self.by_prefix: dict[str, list[str]] = defaultdict(list)
        for k in P.centrals:
            parts = k.split(".")
            if len(parts) >= 4:
                self.by_prefix[".".join(parts[:4])].append(k)
        fb = sp.cases.get("fallbacks", {})
        self.fb = {fam: {tuple(k.rsplit(".", 1)): v for k, v in d.items()} for fam, d in fb.items()}

    def has(self, name: str) -> bool:
        return name in self.P

    __contains__ = has

    def __getitem__(self, name: str) -> np.ndarray:
        return self(name)

    def __call__(self, name: str) -> np.ndarray:
        self.read.add(name)
        return self.P[name]

    def opt(self, name: str) -> np.ndarray | None:
        return self(name) if name in self.P else None

    def china_share(self, i: str, c: str) -> np.ndarray | None:
        lc = c.lower()
        if i == "backend":
            return self.opt("rc.backend.dc_chips_china_share")
        if self.has(f"rc.share.{i}.{lc}"):
            return self(f"rc.share.{i}.{lc}")
        a, b = f"rc.import_share.{i}.{lc}", f"rc.imports_supply.{i}.{lc}"
        if self.has(a) and self.has(b):
            return self(a) * self(b)
        return None

    def _fam(self, fam: str, i: str, c: str) -> str | None:
        own = f"rc.{fam}.{i}.{c.lower()}"
        if self.has(own):
            return own
        tok = self.fb.get(fam, {}).get((i, c))
        return f"rc.{fam}.{tok}" if tok and self.has(f"rc.{fam}.{tok}") else None

    def stock(self, i: str, c: str) -> tuple[np.ndarray, str | None]:
        name = self._fam("stock", i, c)
        return (self(name) if name else np.zeros(self.P.n)), name

    def reroute(self, i: str, c: str) -> np.ndarray:
        name = self._fam("reroute", i, c)
        return self(name) if name else np.zeros(self.P.n)

    def clocks(self, i: str, c: str) -> dict[str, np.ndarray]:
        tok = self.fb.get("clock", {}).get((i, c), i)
        return {k: self(f"rc.clock.{k}.{tok}") for k in ("reroute_q", "sub_full_q", "sub_delay")}

    def enduse(self, i: str, c: str) -> list[str]:
        return self.by_prefix.get(f"rc.enduse.{i}.{c.lower()}", [])


# ------------------------------------------------------------------------------------------------------------ the end-use split

def split_shares(R: Rows, names: list[str]) -> dict[str, np.ndarray]:
    """Drawn shares of one split, scaled so that they sum to min(1, the sum of their centrals) in every draw (S4 gap 10)."""
    if not names:
        return {}
    s = {k: np.asarray(R(k), dtype=np.float64) for k in names}
    tot_c = sum(R.P.centrals[k] for k in names)
    tot = sum(s.values())
    f = np.where(tot > 0, min(1.0, tot_c) / np.where(tot > 0, tot, 1.0), 0.0)
    return {k: v * f for k, v in s.items()}


def users_of(R: Rows, i: str, c: str, element: bool, services: str = "split") -> tuple[dict[str, np.ndarray], list[dict]]:
    """{industry (or POOL): use share (n,)} of input i in country c, and the unpriced parts. A category reaches its industries by the
    concordance (spec/concordance.csv); an io_<code> row names its industry; "other" and a category without a concordance are
    unpriced (labelled); an element's re_magnets share goes to the magnet pool.
    services "record" (D326): an io_ user of a shared-row split (shared_row) that is neither goods-producing nor a service the input's
    record names (spec/service_users.csv) is not a user; its share is unpriced, labelled (not reassigned)."""
    if services not in ("split", "record"):
        raise ValueError(f"services {services!r}")
    tbl = params.table_of(c)
    shares = split_shares(R, R.enduse(i, c))
    svc = _spec_lists()[1].get((i, tbl), set()) if services == "record" else set()
    dropped = np.zeros(R.P.n)
    users: dict[str, np.ndarray] = defaultdict(lambda: np.zeros(R.P.n))
    unpriced = []
    for name, s in shares.items():
        cat = name.split(".", 4)[4]
        if cat.startswith("io_"):
            j = params.industry_code(c, cat[3:])
            if services == "record" and shared_row(R.P.notes.get(name, "")) and not goods_producing(tbl, j) and j not in svc:
                dropped = dropped + s
                continue
            users[j] += s
        elif element and cat == "re_magnets":
            users[POOL] += s
        elif cat == "other":
            unpriced.append(dict(input=i, country=c, what="category 'other' (unallocated)", share_central=float(np.mean(s))))
        else:
            eu = cat.replace("_", ":", 1)
            conc = R.sp.concordance.get((eu, tbl))
            if not conc:
                unpriced.append(dict(input=i, country=c, what=f"category {cat}: no concordance row for {tbl}", share_central=float(np.mean(s))))
                continue
            for j, w in conc.items():
                users[j] += s * w
    if float(np.mean(dropped)) > 0:
        unpriced.append(dict(input=i, country=c, what="service or government use of a shared electronics row, not routed (D326)",
                             share_central=float(np.mean(dropped))))
    total = sum(shares.values()) if shares else np.zeros(R.P.n)
    rem = 1 - np.asarray(total)
    if shares and float(np.mean(rem)) > 1e-9:
        unpriced.append(dict(input=i, country=c, what="remainder of the split (truncated at the 95% threshold or below 1)",
                             share_central=float(np.mean(rem))))
    return dict(users), unpriced


def magnet_users(R: Rows, c: str) -> tuple[dict[str, np.ndarray], list[dict]]:
    """The pool's users: the magnet applications (Roskill), 'other NdFeB' spread pro rata x rc.enduse.magnet.all.other_alloc."""
    tbl = params.table_of(c)
    names = [k for k in R.enduse("magnet", c) if k.split(".", 4)[4].startswith("mag_")]
    shares = split_shares(R, names)
    if not shares:
        return {}, []
    tot = sum(shares.values())
    oa = R.opt("rc.enduse.magnet.all.other_alloc")
    oa = np.ones(R.P.n) if oa is None else np.asarray(oa, dtype=np.float64)
    other = np.maximum(0.0, 1 - tot)
    up = 1 + oa * other / np.where(tot > 0, tot, 1.0)
    users: dict[str, np.ndarray] = defaultdict(lambda: np.zeros(R.P.n))
    unpriced = []
    for name, s in shares.items():
        cat = name.split(".", 4)[4]
        conc = R.sp.concordance.get((cat.replace("_", ":", 1), tbl))
        if not conc:
            unpriced.append(dict(input="magnet", country=c, what=f"category {cat}: no concordance row for {tbl}", share_central=float(np.mean(s))))
            continue
        for j, w in conc.items():
            users[j] += s * up * w
    unpriced.append(dict(input="magnet", country=c, what="'other NdFeB' not allocated (1 - other_alloc)",
                         share_central=float(np.mean(other * (1 - oa)))))
    return dict(users), unpriced


# --------------------------------------------------------------------------------------------------------------- the case

def _inputs(sp: params.Spec, R: Rows, which) -> list[str]:
    if which == "all":
        return [i for i in sp.inputs.index if R.has(f"rc.clock.sub_full_q.{i}")]
    if which == "tai":
        return list(sp.cases["tai_inputs"])
    if which == "switch":            # D332's switch: TAI's inputs and C1's that TAI lacks
        return list(sp.cases["tai_inputs"]) + [i for i in sp.cases["switch_extra_inputs"] if i not in sp.cases["tai_inputs"]]
    return list(which)


def case_def(sp: params.Spec, case: str) -> dict:
    """A case of cases.yaml: the registered `cases`, else `extra_cases` (D325's TAI-dc)."""
    c = sp.cases["cases"].get(case)
    return c if c is not None else sp.cases.get("extra_cases", {})[case]


def layers(sp: params.Spec, case: str) -> list[tuple[str, dict]]:
    """A case's layers: [(case, its definition)], or, for a stacked case (D331 C1, D332 C2), each of its `stack` cases in order."""
    cs = case_def(sp, case)
    return [(x, case_def(sp, x)) for x in cs["stack"]] if cs.get("stack") else [(case, cs)]


def case_title(sp: params.Spec, case: str) -> str:
    return str(sp.cases.get("case_titles", {}).get(case, case))


@lru_cache(maxsize=1)
def _spec_lists() -> tuple[dict, dict]:
    """(D325's AI/DC buyer industries {table: set}, D326's named service users {(input, table): set}), from the hashed spec lists."""
    params.check_spec()
    dc: dict[str, set] = defaultdict(set)
    for r in params._csv("case_dc_industries.csv"):
        dc[r["table"]].add(r["industry"])
    svc: dict[tuple, set] = defaultdict(set)
    for r in params._csv("service_users.csv"):
        svc[(r["input"], r["table"])].add(r["industry"])
    return dict(dc), dict(svc)


@lru_cache(maxsize=4)
def scope_sets(scope: str) -> dict[str, set]:
    """A scoped cut's buyer industries {table: set} (D325 dc; D331 art4), from its hashed spec list."""
    params.check_spec()
    out: dict[str, set] = defaultdict(set)
    for r in params._csv(SCOPES[scope][1]):
        out[r["table"]].add(r["industry"])
    return dict(out)


@lru_cache(maxsize=4)
def pline_rows(rule: str) -> dict[tuple[str, str, str], list[str]]:
    """D336: (input, country, industry) -> the product-line rows of its categories (spec/product_lines.csv; the column of the band
    set `rule`). Several categories of one input into one industry are disjoint lines: p = min(1, sum of their rows)."""
    params.check_spec()
    col = {"consensus": "consensus_row", "pline_rule": "pline_rule_row"}[rule]
    out: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for r in params._csv("product_lines.csv"):
        out[(r["input"], r["country"], r["industry"])].append(r[col])
    return dict(out)


@lru_cache(maxsize=1)
def capital_cells() -> dict[tuple[str, str, str], str]:
    """D337: (input, country, industry) -> the buyer's VA/K family, for the capital cells (spec/capital_cells.csv)."""
    params.check_spec()
    return {(r["input"], r["country"], r["industry"]): r["family"] for r in params._csv("capital_cells.csv")}


EQUIPMENT = ("optics_module", "optics", "lasers", "vacuum_pumps", "tool_parts", "turbine_parts")


def is_capital_cell(i: str, c: str, j: str) -> bool:
    """D337's rule: the input is equipment or an equipment part and the buyer is not goods-producing (D326's test)."""
    return i in EQUIPMENT and not goods_producing(params.table_of(c), j)


def goods_producing(tbl: str, j: str) -> bool:
    """D326 (c): agriculture, mining, manufacturing and utilities (BEA 11, 21, 22, 31-33; ICIO A-E; MIC 01-39, 46-47)."""
    if tbl == "BEA2017_detail":
        return j[:2] in ("11", "21", "22", "31", "32", "33")
    if tbl == "ICIO2023":
        return j[:1] in ("A", "B", "C", "D", "E")
    return j[:2].isdigit() and (int(j[:2]) <= 39 or j[:2] in ("46", "47"))


def shared_row(note: str) -> bool:
    """D326 (c): an end-use row from a shared or broad product row (SHARED_ROW; an ICIO row split by the US pattern; a definitional
    mapping onto another input's shared row)."""
    return "SHARED_ROW" in note or "ICIO row split" in note or "DEFINITIONAL MAPPING" in note


def plan(case: str, sp: params.Spec, R: Rows) -> dict[tuple[str, str], dict[str, list[dict]]]:
    """(input, country) -> {channel: [instrument, ...]}: what the case cuts where. TCB's instruments are one channel ("border");
    TAI's loc and own are two (plants in China; Chinese parents' plants abroad), which reach disjoint flows and add."""
    cs = case_def(sp, case)
    out: dict[tuple[str, str], dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    add = cs.get("add_countries", {})          # D331: TW added to the all-destination instruments
    for name in cs["instruments"]:
        ins = sp.cases["instruments"][name]
        for c in list(ins["countries"]) + [x for x in add.get(name, []) if x not in ins["countries"]]:
            if c not in cs["countries"]:
                continue
            for i in _inputs(sp, R, ins["inputs"]):
                out[(i, c)][ins.get("channel", "border")].append(dict(ins, name=name))
    return out


def run(case: str, P: Draws, spec: params.Spec, opts: Opts | None = None) -> Result:
    opts = opts or Opts()
    sp = spec
    cs = case_def(sp, case)
    years = list(sp.cases["years"])
    W = opts.weeks or int(sp.cases["weeks"])
    if opts.method not in METHODS:
        raise ValueError(f"method {opts.method!r}")
    res = Result(case=case, n=P.n, years=years, label=cs.get("label", ""), method=opts.method)
    acc_ind: dict[tuple, np.ndarray] = defaultdict(lambda: np.zeros((P.n, 2 * len(years))))   # (c, table, j) lost GO, table currency
    acc_cap: dict[tuple, np.ndarray] = defaultdict(lambda: np.zeros((P.n, 2 * len(years))))   # (c, good, sector) table currency
    acc_tool: dict[str, np.ndarray] = defaultdict(lambda: np.zeros((P.n, 2 * len(years))))    # firm -> USD mn
    acc_rev = np.zeros((P.n, 2 * len(years)))
    acc_tr: dict[tuple, np.ndarray] = {}
    unpriced: dict[tuple, dict] = {}
    seen: dict[tuple, set] = {}
    reads: set[str] = set()
    for a in range(0, P.n, opts.chunk):
        b = min(P.n, a + opts.chunk)
        Pc = P.rows(a, b)
        R = Rows(Pc, sp)
        out = _chunk(case, cs, Pc, R, sp, opts, W, years)
        for k, v in out["ind"].items():
            acc_ind[k][a:b] = v
        for k, v in out["cap"].items():
            acc_cap[k][a:b] = v
        for k, v in out["tool"].items():
            acc_tool[k][a:b] = v
        acc_rev[a:b] = out["rev"]
        for k, v in out.get("trace", {}).items():
            acc_tr.setdefault(k, np.zeros((P.n, v.shape[1]), dtype=F))[a:b] = v
        for k, v in out.get("cells", {}).items():
            res.cells.setdefault(k, np.zeros(P.n))[a:b] = v
        for k, v in out.get("cell_info", {}).items():
            d = res.cell_info.setdefault(k, dict(use_share=0.0, shortfall=0.0))
            for q in d:
                d[q] += v[q] * (b - a) / P.n
        for u in out["unpriced"]:                 # the share's mean over all draws (each chunk's mean, weighted by its size)
            key = (u["input"], u["country"], u["what"])
            if key not in unpriced:
                unpriced[key] = dict(u, share_central=0.0)
                seen[key] = set()
            if a not in seen[key]:
                seen[key].add(a)
                unpriced[key]["share_central"] += u["share_central"] * (b - a) / P.n
        reads |= R.read
    _value(res, P, sp, opts, acc_ind, acc_cap, acc_tool, acc_rev, reads)
    res.unpriced = list(unpriced.values())
    res.read = reads
    res.trace = acc_tr
    return res


def year_sums(x: np.ndarray, years: list[int]) -> np.ndarray:
    """(n, weeks) weekly amounts -> (n, 2Y): in-year sums for each year, then cumulative sums to the end of each year."""
    cum = np.cumsum(np.asarray(x, dtype=np.float64), axis=1)
    W = x.shape[1]
    at = lambda w: cum[:, min(w, W) - 1] if w > 0 else np.zeros(x.shape[0])   # noqa: E731
    return np.column_stack([at(52 * y) - at(52 * (y - 1)) for y in years] + [at(52 * y) for y in years])


def _stack(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """1 - (1 - a)(1 - b), written a + b - ab so that a zero layer leaves the other exactly (D331, D332)."""
    return (a + b - a * b).astype(F)


def _chunk(case, cs, P, R: Rows, sp, opts: Opts, W, years) -> dict:
    """One chunk of draws. A stacked case (D331 C1, D332 C2) runs each layer's cut on the same draws, each on its own stock-out
    (stated approximation: the stock is not shared between layers), and stacks them per input-buyer cell: the industry's keep factor
    takes every layer's (1 - h) as further factors, so h = 1 - (1 - h_1)(1 - h_2) per cell; the capital goods' shortfall shares and
    the toolmakers' tool-parts missing rates stack the same way."""
    n = P.n
    if opts.named_rule not in ("spill", "scoped"):
        raise ValueError(f"named_rule {opts.named_rule!r}")
    if opts.narrow_rule not in ("renorm", "subset"):
        raise ValueError(f"narrow_rule {opts.narrow_rule!r}")
    if opts.magnet_ration not in ("pro_rata", "value"):
        raise ValueError(f"magnet_ration {opts.magnet_ration!r}")
    if opts.pline not in PLINE_RULES or opts.capital not in CAPITAL_RULES:
        raise ValueError(f"pline {opts.pline!r} / capital {opts.capital!r}")
    plines = pline_rows(opts.pline) if opts.pline != "off" else None
    capcells = capital_cells() if opts.capital != "current" else {}
    b_cells: dict[tuple, np.ndarray] = {}
    cap_cell: dict[tuple, np.ndarray] = {}         # D337: (c, i, j) -> the buyer's shortfall share of its purchases of i, n x W
    head = sp.cases.get("headline", {})
    reroute_zero = {tuple(x.rsplit(".", 1)) for x in head.get("reroute_zero", [])}
    no_stockpile = {tuple(x.rsplit(".", 1)) for x in head.get("stockpile_not_added", [])}
    no_reroute_ch = set(head.get("no_reroute_channels", []))
    cls = sp.inputs["class"].to_dict()
    role = sp.inputs["magnet_pool_role"].to_dict()
    eligible = {i for i, v in sp.inputs["stockpile_eligible"].items() if v == "y"}
    keep: dict[tuple, np.ndarray] = {}            # (c, j) -> prod (1 - min(1, k sh)), n x W
    cap_short: dict[tuple, list[tuple[np.ndarray, dict | None]]] = defaultdict(list)   # (c, good) -> [(shortfall, named) per layer]
    tp_missing: dict[str, np.ndarray] = {}
    unpriced: list[dict] = []
    zeros = np.zeros((n, W), dtype=F)
    trace: dict[tuple, np.ndarray] = {}
    cell_log: dict[tuple, np.ndarray] = {}         # Opts.cells: (c, i, j) -> -log(1 - h_ij) by draw and week
    cell_info: dict[tuple, dict] = {}
    missing_p: set[tuple] = set()
    Y1 = min(W, 52)

    kint = opts.method == "kint"                  # "registered" / "registered_old": the old rule (D327's variant)
    if kint:
        E = opts.exposure if opts.exposure is not None else Exposure.load()
        end = E.end_index(R(KINT_TAU))

    def lose(c, i, j, k, sh):
        if (i, c, j) in capcells:                 # D337: a capital cell delays investment; it does not stop current output
            cap_cell[(c, i, j)] = _stack(cap_cell[(c, i, j)], sh) if (c, i, j) in cap_cell else np.asarray(sh, dtype=F)
            return
        hit = np.minimum(1, np.asarray(k, dtype=F).reshape(-1, 1) * sh)
        if plines is not None:      # D336: the product line's share of the buyer's output, p = min(1, sum over its categories)
            rows = plines.get((i, c, j))
            if rows is None:
                missing_p.add((i, c, j))
            else:
                p = np.minimum(1.0, sum(np.asarray(R(r), dtype=np.float64) for r in rows)).astype(F)
                hit = p.reshape(-1, 1) * hit
        if kint:                    # kint: f_j = 1 - prod_i (1 - e_ij x min(1, k_i x sh_ij))
            hit = E.e(i, c, j, end).reshape(-1, 1) * hit
        x = (1 - hit).astype(F)
        keep[(c, j)] = keep[(c, j)] * x if (c, j) in keep else x
        if opts.cells:
            lg = (-np.log1p(-np.minimum(hit, 1 - 1e-6))).astype(F)
            seen = (c, i, j) in cell_log
            cell_log[(c, i, j)] = cell_log[(c, i, j)] + lg if seen else lg
            info = cell_info.setdefault((c, i, j), dict(use_share=0.0, shortfall=0.0))
            s1 = float(np.mean(np.asarray(sh)[:, :Y1]))
            info["shortfall"] = 1 - (1 - info["shortfall"]) * (1 - s1) if seen else s1   # a stacked cell: the layers' shares stacked

    def not_delivered(i, c, d):
        """Opts.trace (D346a): the share of the input's normal use actually not delivered, by draw and week; a stacked case's layers
        combine as 1 - prod (1 - d). Trace only: no output reads it."""
        if opts.trace:
            key = (i, c, "not_delivered")
            d = np.asarray(d, dtype=F)
            trace[key] = _stack(trace[key], d) if key in trace else d

    def magnet_value(c, j, k) -> np.ndarray:
        """magnet_ration value: user j's VA lost per unit of its magnet use at a full stop, k x e x p x VA_j / u_j (without u_j here:
        value_ration divides), by draw; a user without a gross-output row (its loss is not priced) last (inf)."""
        lc, lj = c.lower(), j.lower()
        if not R.has(f"rc.go.{lc}.{lj}"):
            return np.full(n, np.inf)
        v = np.asarray(k, dtype=np.float64) * np.asarray(R(f"rc.go.{lc}.{lj}"), dtype=np.float64) * np.asarray(R(f"rc.vago.{lc}.{lj}"),
                                                                                                                 dtype=np.float64)
        if kint:
            v = v * np.asarray(E.e("magnet", c, j, end), dtype=np.float64)
        rows = plines.get(("magnet", c, j)) if plines is not None else None
        if rows:
            v = v * np.minimum(1.0, sum(np.asarray(R(r), dtype=np.float64) for r in rows))
        return v * np.ones(n)

    def ration(short, users, nm):
        """Pro rata (no named buyers); the named-first rule before D328 (spill); or the buyer-scoped cut (D325, D328, D331; D330 caps
        a subset case's share by its parent's)."""
        if nm and nm["rule"] == "scoped":
            return stockout.ration_scoped(short, users, nm["n"], nm["set"], nm.get("parent"))
        return stockout.ration(short, users, dict(n=nm["n"], set=nm["set"]) if nm else None)

    def layer(lname: str, lcs: dict) -> None:
        cuts = plan(lname, sp, R)
        named_v = lcs.get("named")
        named_cfg = sp.cases.get("named_industries", {}).get(named_v, {}) if named_v else {}
        scoped_v = lcs.get("scoped")              # D325 TAI-dc / D331 art. 4: the scoped buyers' use only (SCOPES)
        if scoped_v:
            named_cfg = scope_sets(scoped_v)
        cascade_inputs = set(sp.cases.get("cascade_inputs_tcb", [])) if isinstance(lcs.get("cascade", 0), str) else None
        pool_el: dict[str, dict[str, np.ndarray]] = defaultdict(dict)
        pool_imp: dict[str, np.ndarray] = {}

        def scope_row(i, c) -> str | None:
            if scoped_v:
                return f"{SCOPES[scoped_v][0]}.{i}.{c.lower()}"
            return f"rc.named.{named_v}.{i}.{c.lower()}" if named_v else None

        parent_v = SUBSET_OF.get(named_v) if named_v and opts.named_rule == "scoped" and opts.narrow_rule == "subset" else None
        parent_cfg = sp.cases.get("named_industries", {}).get(parent_v, {}) if parent_v else {}

        def named_for(i, c, users_set):
            row = scope_row(i, c)
            if row is None:
                return None
            rule = "scoped" if scoped_v else opts.named_rule
            if not R.has(row):
                return None
            out = dict(n=R(row), set=users_set, rule=rule)
            prow = f"rc.named.{parent_v}.{i}.{c.lower()}" if parent_v else None
            if prow:
                pset = set(parent_cfg.get(params.table_of(c), [])) if users_set is not None else None
                out["parent"] = dict(n=R(prow) if R.has(prow) else np.zeros(R.P.n), set=pset)
            return out

        for (i, c), chans in sorted(cuts.items()):
            share = R.china_share(i, c)
            if share is None:
                unpriced.append(dict(input=i, country=c, what="not computed: no China-share row", share_central=1.0))
                continue
            if scoped_v and not R.has(str(scope_row(i, c))):
                src = "S6/harvest_dc.csv" if scoped_v == "dc" else "S6/harvest_c1.csv"
                unpriced.append(dict(input=i, country=c, what=f"not computed under {lname}: no {scope_row(i, c)} row "
                                     f"({'D325' if scoped_v == 'dc' else 'D331'}; registered from {src})", share_central=1.0))
                continue
            if named_v and not R.has(f"rc.named.{named_v}.{i}.{c.lower()}"):
                # main's decision 020 item 1 (to_mini 057-reply, option (a); D317): an input with no named-buyer row is out of the named
                # case's scope, so the case does not cut it (TAI, untargeted, still does)
                unpriced.append(dict(input=i, country=c, what=f"not cut under {lname}: out of the case's scope (no rc.named.{named_v} row; "
                                     "main's decision 020 item 1)", share_central=1.0))
                continue
            clocks = R.clocks(i, c)
            r = R.reroute(i, c)
            if (i, c) in reroute_zero or opts.zero_reroute:
                r = np.zeros(n)
            cdef = lcs.get("cascade", 0)
            cas: float | np.ndarray
            in_scope = cascade_inputs is None or i in cascade_inputs
            if opts.cascade is not None:
                cas = opts.cascade if in_scope else 0.0
            elif isinstance(cdef, str):
                cas = R(cdef) if in_scope else 0.0
            else:
                cas = float(cdef)
            r = r * (1 - np.asarray(cas, dtype=np.float64))
            m = np.zeros((n, W), dtype=F)
            for ch, ins_list in chans.items():
                keepd = np.ones(n)
                for ins in ins_list:
                    d = R(ins["depth_row"]) * float(ins.get("phase_in", 1))
                    if ins.get("times"):
                        t = f"{ins['times']}.{i}.{c.lower()}"
                        d = d * (R(t) if R.has(t) else 0.0)
                    keepd = keepd * (1 - d)
                depth = 1 - keepd
                if not np.any(depth > 0):
                    continue
                m = m + stockout.missing(depth, share, np.zeros(n) if ch in no_reroute_ch else r, clocks, W)
            m = np.minimum(m, 1).astype(F)
            if i == "tool_parts":
                tp_missing[c] = _stack(tp_missing[c], m) if c in tp_missing else m
            S: np.ndarray = R.stock(i, c)[0]
            if c == "KR" and i in eligible:
                S = S + R("rc.stockpile.kr")
            if c == "JP" and i in eligible and (i, c) not in no_stockpile:
                S = S + R("rc.stockpile.jp")
            short = stockout.drawdown(m, S)
            if opts.trace:
                _trace_supply(trace, i, c, m, short, r, clocks, W)
            if cls.get(i) == "capital":
                cap_short[(c, i)].append((short, named_for(i, c, None)))
                not_delivered(i, c, short)
                continue
            if role.get(i) == "magnet":
                pool_imp[c] = short
                continue
            tbl = params.table_of(c)
            users, up = users_of(R, i, c, element=role.get(i) == "element", services=opts.services)
            unpriced.extend(up)
            nset = set(named_cfg.get(tbl, []))
            sh, unplaced = ration(short, users, named_for(i, c, nset))
            if (named_v or scoped_v) and float(np.mean(unplaced)) > 0:
                what = ("named use outside the subset's rows or the input's user rows (D330; loss not priced)" if parent_v else
                        "named buyers' use outside the input's user rows (loss not priced)")
                unpriced.append(dict(input=i, country=c, what=what, share_central=float(np.mean(unplaced))))
            k = R(f"rc.k.{i}")
            for j, s in sh.items():
                if j == POOL:
                    pool_el[c][i] = s
                else:
                    lose(c, i, j, k, s)
                    if opts.cells:
                        # a D337 capital cell skips lose()'s current-output path, so its info may not exist yet
                        cell_info.setdefault((c, i, j), dict(use_share=0.0, shortfall=0.0))["use_share"] = float(np.mean(users[j]))
            if opts.trace:
                _trace(trace, i, c, short, users, sh, k, E.e if kint else None, end if kint else None)
                # D346a: an all-buyer cut leaves the whole use short; a scoped or named cut only the use it rations (sum_j u_j sh_j)
                not_delivered(i, c, sum((np.asarray(users[j], dtype=np.float64).reshape(-1, 1) * x for j, x in sh.items() if j != POOL),
                                        np.zeros(short.shape)) if (named_v or scoped_v) else short)
            if i == "turbine_parts":
                cap_short[(c, "turbine")].append((np.minimum(1, np.asarray(k, dtype=F).reshape(-1, 1) * short).astype(F),
                                                  named_for(i, c, None)))
        # D346a (trace only): the imported magnets not delivered, the scoped or named cut's rationed use of them
        if opts.trace:
            for c, imp in pool_imp.items():
                nm = named_for("magnet", c, set(named_cfg.get(params.table_of(c), [])))
                if nm:
                    mu, _ = magnet_users(R, c)
                    shm, _ = ration(imp, mu, nm)
                    not_delivered("magnet", c, sum((np.asarray(mu[j], dtype=np.float64).reshape(-1, 1) * x for j, x in shm.items()),
                                                   np.zeros(imp.shape)))
                else:
                    not_delivered("magnet", c, imp)
        # the magnet pool of each country (each layer its own)
        for c in sorted(set(pool_imp) | set(pool_el)):
            imp = pool_imp.get(c, zeros)
            pshort = magnets.pool(R, c, pool_el.get(c, {}), imp)
            if not np.any(pshort > 0):
                continue
            users, up = magnet_users(R, c)
            unpriced.extend(up)
            nset = set(named_cfg.get(params.table_of(c), []))
            nm = named_for("magnet", c, nset)
            k = R("rc.k.magnet")
            if nm is None and opts.magnet_ration == "value":
                sh = stockout.value_ration(pshort, users, {j: magnet_value(c, j, k) for j in users})
            else:
                sh, _ = ration(pshort, users, nm)
            for j, s in sh.items():
                lose(c, "magnet", j, k, s)
                if opts.cells:
                    cell_info.setdefault((c, "magnet", j), dict(use_share=0.0, shortfall=0.0))["use_share"] = float(np.mean(users[j]))

    for lname, lcs in layers(sp, case):
        layer(lname, lcs)
    # toolmakers (RC4): the tool-parts missing rate in the firm's home country, against the firm's own stock
    tool, rev_total = {}, np.zeros((n, W))
    for f, t in sp.cases.get("toolmakers", {}).items():
        rev = R(f"rc.tool.{f}.revenue")
        fx = {"USD": 1.0, "EUR": R("rc.price.fx2025.nl"), "JPY": R("rc.price.fx2025.jp")}[t["currency"]]
        rev_usd = rev / fx
        rev_total = rev_total + np.asarray(rev_usd).reshape(-1, 1) / 52.0
        mtp = tp_missing.get(t["country"])
        if mtp is None:
            tool[f] = np.zeros((n, W))
            continue
        short_f = stockout.drawdown(mtp, R(f"rc.tool.{f}.stock_weeks"))
        tool[f] = value.toolmakers(rev_usd, R("rc.k.tool_parts"), short_f)
    tool_lost = sum(tool.values()) if tool else np.zeros((n, W))
    if np.any(tool_lost > 0):
        knock = (tool_lost / np.where(rev_total > 0, rev_total, 1.0)).astype(F)
        for c in cs["countries"]:
            cap_short[(c, "tool")].append((knock, None))
    # capital goods: delayed investment by purchasing sector (a stacked case: each layer rationed, the sectors' shares stacked)
    cap = {}
    for (c, g), entries in cap_short.items():
        lc = c.lower()
        level = f"rc.capg_level.{g}.{lc}"
        if not R.has(level):
            unpriced.append(dict(input=g, country=c, what="capital goods: not computed (no capital-goods level row)", share_central=1.0))
            continue
        src = lc if R.by_prefix.get(f"rc.capg.{g}.{lc}") else "jp"
        crow = R.by_prefix.get(f"rc.capg.{g}.{src}", [])
        split = {k.split(".", 4)[4]: np.asarray(R(k), dtype=np.float64) for k in crow}
        nset = set(sp.cases.get("named_capital_sectors", {}).get("US" if src == "us" else "JP", []))
        stacked: dict[str, np.ndarray] = {}
        for short, nm in entries:
            if nm and nm.get("parent"):
                nm = dict(nm, parent=dict(nm["parent"], set=nset))     # D330: the capital goods' named sectors are the parent's too
            sh, _ = ration(short, split, dict(nm, set=nset) if nm else None)
            for sec, x in sh.items():
                stacked[sec] = _stack(stacked[sec], x) if sec in stacked else x
        lv = R(level)
        for sec, x in stacked.items():
            cap[(c, g, sec, src)] = year_sums(value.capital(x, lv) * split[sec].reshape(-1, 1), years)
    ind = {}
    for (c, j), kp in keep.items():
        go = f"rc.go.{c.lower()}.{j.lower()}"
        if not R.has(go):
            unpriced.append(dict(input="(industry)", country=c, what=f"industry {j}: no gross-output row (outside the kept industries)",
                                 share_central=float("nan")))
            continue
        ind[(c, params.table_of(c), j)] = year_sums(value.go_lost(R(go), 1 - kp), years)
    # D337: the capital cells. Delayed investment (capital_delayed, both rules): the buyer's shortfall share x its year's purchases of
    # the good I = rc.capin.<i> x GO_j, a week at a time. Rule B adds to the headline the value added the undelivered capacity would
    # have made: VA/K x the cumulative capital not delivered (never made up inside the horizon; an upper bound on the gap), as
    # gross-output equivalent (/ VA/GO), capped at the buyer's output still running.
    for (c, i, j), shc in sorted(cap_cell.items()):
        lc, lj = c.lower(), j.lower()
        go = f"rc.go.{lc}.{lj}"
        if not R.has(go):
            unpriced.append(dict(input=i, country=c, what=f"capital cell {j}: no gross-output row (D337)", share_central=float("nan")))
            continue
        GO = np.asarray(R(go), dtype=np.float64).reshape(-1, 1)
        inv = np.asarray(R(f"rc.capin.{i}"), dtype=np.float64).reshape(-1, 1) * GO
        delayed = np.asarray(shc, dtype=np.float64) * inv / 52.0
        cap[(c, i, j, lc)] = year_sums(delayed, years)
        vrow = VAK_FAMILY[capcells[(i, c, j)]]
        if opts.capital == "B" and not R.has(vrow):
            unpriced.append(dict(input=i, country=c, what=f"capital cell {j}: no VA/K row {vrow} (D337 B; nothing in the headline)",
                                 share_central=float("nan")))
        elif opts.capital == "B":
            vak = np.asarray(R(vrow), dtype=np.float64).reshape(-1, 1)
            vago = np.asarray(R(f"rc.vago.{lc}.{lj}"), dtype=np.float64).reshape(-1, 1)
            va_w = vak / 52.0 * np.cumsum(delayed, axis=1)
            go_eq = va_w / np.where(vago > 0, vago, 1.0)
            run = GO / 52.0 * (np.asarray(keep[(c, j)], dtype=np.float64) if (c, j) in keep else 1.0)
            lostb = np.minimum(go_eq, run)
            Y = year_sums(lostb, years)
            key = (c, params.table_of(c), j)
            ind[key] = ind[key] + Y if key in ind else Y
            if opts.cells:
                b_cells[(c, i, j)] = lostb[:, :Y1].sum(axis=1)
    for (i, c, j) in sorted(missing_p):
        unpriced.append(dict(input=i, country=c, what=f"industry {j}: no D336 product-line row (p = 1)", share_central=float("nan")))
    cells = _cells(keep, cell_log, R, Y1) if opts.cells else {}
    for k, v in b_cells.items():                  # D337 B's loss is the capital cell's own (not split by the log-share rule)
        cells[k] = cells[k] + v if k in cells else v
        cell_info.setdefault(k, dict(use_share=0.0, shortfall=0.0))
    return dict(ind=ind, cap=cap, tool={f: year_sums(v, years) for f, v in tool.items()}, rev=year_sums(rev_total, years),
                unpriced=unpriced, trace=trace, cells=cells, cell_info=cell_info if opts.cells else {})


def _cells(keep: dict, cell_log: dict, R: Rows, Y1: int) -> dict[tuple, np.ndarray]:
    """Opts.cells (pipeline.retal.decomp): industry j's year-1 lost gross output (table currency, millions) split over its inputs by
    the log-share rule: f_j = 1 - prod_i (1 - h_ij) is split week by week in proportion to -log(1 - h_ij), the inputs' additive parts
    of -log(1 - f_j); the split is exact (the cells add up to the industry's loss) and does not depend on the inputs' order."""
    out = {}
    by_cj: dict[tuple, list] = defaultdict(list)
    for (c, i, j) in cell_log:
        by_cj[(c, j)].append(i)
    for (c, j), ins in by_cj.items():
        go = f"rc.go.{c.lower()}.{j.lower()}"
        if not R.has(go) or (c, j) not in keep:
            continue
        f = 1 - np.asarray(keep[(c, j)], dtype=np.float64)[:, :Y1]
        L = sum(np.asarray(cell_log[(c, i, j)], dtype=np.float64)[:, :Y1] for i in ins)
        w = np.where(L > 0, f / np.where(L > 0, L, 1.0), 0.0)
        g = np.asarray(R(go), dtype=np.float64).reshape(-1, 1) / 52.0
        for i in ins:
            out[(c, i, j)] = (g * w * np.asarray(cell_log[(c, i, j)], dtype=np.float64)[:, :Y1]).sum(axis=1)
    return out


def _trace_supply(trace: dict, i, c, m, short, r, clocks, W) -> None:
    """Opts.trace (the backtests): the input's weekly missing rate m (depth x China share x (1 - cover), before the stock), its
    shortfall after the stock, the cover 1 - (1 - r R(w)) (1 - A(w)) and the rerouting part of it, r R(w) (the border channel's)."""
    trace[(i, c, "missing")] = m
    trace[(i, c, "shortfall")] = short
    trace[(i, c, "cover")] = stockout.cover(r, clocks, W)
    trace[(i, c, "reroute_cover")] = (np.asarray(r, dtype=F).reshape(-1, 1) * stockout.ramp_reroute(clocks["reroute_q"], W)).astype(F)


def _trace(trace: dict, i, c, short, users, sh, k, efun, end) -> None:
    """Opts.trace (the backtests): the input's weekly shortfall share after the stock, and its use-weighted output hit over the
    priced users (the magnet pool's share excluded): sum_j u_j h_j / sum_j u_j, h_j = min(1, k sh_j) (kint: x e_ij), i.e. the share
    of the input's normal use whose output is lost. Read only by pipeline.retal.backtest; no output table changes."""
    num = np.zeros(short.shape, dtype=np.float64)
    den = np.zeros(short.shape[0], dtype=np.float64)
    for j, s in sh.items():
        if j == POOL:
            continue
        u = np.asarray(users[j], dtype=np.float64)
        h = np.minimum(1, np.asarray(k, dtype=np.float64).reshape(-1, 1) * s)
        if efun is not None:
            h = efun(i, c, j, end).reshape(-1, 1) * h
        num += u.reshape(-1, 1) * h
        den += u
    trace[(i, c, "use_hit")] = np.where(den.reshape(-1, 1) > 0, num / np.where(den > 0, den, 1.0).reshape(-1, 1), 0.0).astype(F)


def _flags(P: Draws, *names: str) -> set[str]:
    out = set()
    for nm in names:
        out.update(FLAG.findall(P.notes.get(nm, "")))
    return out


def _value(res: Result, P: Draws, sp, opts: Opts, acc_ind, acc_cap, acc_tool, acc_rev, reads: set) -> None:
    """Table-currency year sums -> USD bn at 2025 prices, by line."""
    def rd(name: str) -> np.ndarray:
        reads.add(name)
        return P[name]
    fac = lambda c, kind: value.factor(_Reader(P, reads), c, kind, opts.route).reshape(-1, 1)   # noqa: E731
    for (c, tbl, j), Y in acc_ind.items():
        lc, lj = c.lower(), j.lower()
        vago = rd(f"rc.vago.{lc}.{lj}").reshape(-1, 1)
        res.industry[(c, tbl, j, "go")] = Y * fac(c, "go") / 1000
        res.industry[(c, tbl, j, "va_direct")] = Y * vago * fac(c, "va") / 1000
        if f"rc.upva.{lc}.{lj}" in P:
            res.industry[(c, tbl, j, "upstream_va")] = Y * rd(f"rc.upva.{lc}.{lj}").reshape(-1, 1) * fac(c, "va") / 1000
        else:
            res.flags[(c, tbl, j)].add("NO_UPVA_ROW")
        res.flags[(c, tbl, j)] |= _flags(P, f"rc.go.{lc}.{lj}", f"rc.vago.{lc}.{lj}", f"rc.upva.{lc}.{lj}",
                                          f"rc.price.va_defl.{lc}", f"rc.price.go_defl.{lc}")
    for (c, g, s, src), Y in acc_cap.items():
        key = (c, f"capital:{g}", s)
        res.industry[key + ("capital_delayed",)] = Y * fac(c, "capital") / 1000
        res.flags[key].add("DELAYED_INVESTMENT_OWN_LINE")
        if src != c.lower():
            res.flags[key].add("JP_SPLIT_BORROWED")
        if c not in ("US", "JP"):
            res.flags[key] |= {"ROW_WIDER", "US_PATTERN"}
    for f, Y in acc_tool.items():
        t = sp.cases["toolmakers"][f]
        res.toolmakers[(f, "go")] = Y / 1000
        res.toolmakers[(f, "va_direct")] = Y * rd(t["vago"]).reshape(-1, 1) / 1000
    tot = sum(acc_tool.values()) if acc_tool else np.zeros_like(acc_rev)
    res.knockon = tot / np.where(acc_rev > 0, acc_rev, 1.0)


class _Reader:
    """Draws that record what value.factor reads."""

    def __init__(self, P: Draws, reads: set):
        self.P, self.reads = P, reads

    def __getitem__(self, name: str) -> np.ndarray:
        self.reads.add(name)
        return self.P[name]


# --------------------------------------------------------------------------------------------------------------- outputs

def _q(x: np.ndarray) -> list[float]:
    return [float(v) for v in np.quantile(x, QUANTILES)] + [float(np.mean(x))]


def _fmt(v: float) -> str:
    return f"{v:.6g}"


def _csv_text(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow([_fmt(x) if isinstance(x, float) else x for x in r])
    return buf.getvalue()


QCOLS = ["q05", "q25", "q50", "q75", "q95", "mean"]
BY_INDUSTRY = "dollar_by_industry.csv"


def read_table(folder: Path | str, name: str) -> str:
    """An output table's text from a run folder, whether written plain or gzipped (name.gz; the versioned runs gzip the by-industry
    table, main's 075-reply)."""
    f = Path(folder) / name
    if f.exists():
        return f.read_text()
    return gzip.decompress((Path(folder) / (name + ".gz")).read_bytes()).decode()


def tables(results, sp: params.Spec, stamp: dict, version: str | None = None) -> dict[str, str | bytes]:
    """The output files' contents. `results` may be a generator: each case's Result is let go once its rows are written."""
    st0 = [stamp["retal_id"], stamp["param_version"]]
    # D323: the version, the label and the note (trailing); D325-D328: the correction set and the case's title beside them, and the
    # old rule labelled registered_old (D327)
    by_ind: list[list] = []
    by_cty: list[list] = []
    tools: list[list] = []
    knock: list[list] = []
    unp: list[list] = []
    draws_rows: list[tuple] = []
    n = 0
    for res in results:
        n = res.n
        st = st0 + [METHOD_LABEL[res.method] if version else res.method]
        tail = [version, res.correction, case_title(sp, res.case), (POST_HOC_LABEL if post_hoc(res.correction) else "") + params.LABEL,
                params.NOTE] if version else []
        cols = res.columns()
        for key in sorted(res.industry):
            c, tbl, j, line = key
            v = res.industry[key]
            fl = ";".join(sorted(res.flags.get((c, tbl, j), set()) | ({"LOWER_BOUND"} if res.label == "lower bound" else set())))
            name = sp.names.get(tbl, {}).get(j, "")
            for x, (y, basis) in enumerate(cols):
                by_ind.append(st + [res.case, c, tbl, j, name, line, str(y), basis] + _q(v[:, x]) + [fl] + tail)
        for c in case_def(sp, res.case)["countries"]:
            for line in LINES:
                v = res.country(c, line)
                for x, (y, basis) in enumerate(cols):
                    by_cty.append(st + [res.case, c, line, str(y), basis] + _q(v[:, x]) + ["LOWER_BOUND" if res.label == "lower bound" else ""]
                                  + tail)
                    draws_rows.append((res.case, c, line, y, basis, v[:, x], METHOD_LABEL[res.method] if version else res.method,
                                       res.correction))
        for (f, line), v in sorted(res.toolmakers.items()):
            for x, (y, basis) in enumerate(cols):
                tools.append(st + [res.case, f, sp.cases["toolmakers"][f]["country"], line, str(y), basis] + _q(v[:, x]) + tail)
        if res.knockon is not None:
            for x, (y, basis) in enumerate(cols):
                knock.append(st + [res.case, "share of the year's tool deliveries not made", str(y), basis] + _q(res.knockon[:, x]) + tail)
        for u in sorted(res.unpriced, key=lambda u: (u["country"], u["input"], u["what"])):
            unp.append(st + [res.case, u["country"], u["input"], u["what"], float(u["share_central"])] + tail)
    head = ["retal_id", "param_version", "method"]
    lab = ["version", "correction", "case_title", "label", "note"] if version else []
    out: dict[str, str | bytes] = {
        "dollar_by_industry.csv": _csv_text(head + ["case", "country", "table", "industry", "industry_name", "line", "year", "basis"] + QCOLS + ["flags"] + lab, by_ind),
        "dollar_by_country.csv": _csv_text(head + ["case", "country", "line", "year", "basis"] + QCOLS + ["flags"] + lab, by_cty),
        "dollar_toolmakers.csv": _csv_text(head + ["case", "firm", "home_country", "line", "year", "basis"] + QCOLS + lab, tools),
        "dollar_fab_knockon.csv": _csv_text(head + ["case", "measure", "year", "basis"] + QCOLS + lab, knock),
        "dollar_unpriced.csv": _csv_text(head + ["case", "country", "input", "what", "share_mean"] + lab, unp),
    }
    steps = _steps(draws_rows, n, head, lab, st0, version, sp)
    if steps:
        out["dollar_steps.csv"] = steps
    if version:                     # main's 075-reply (b): the by-industry table (about 100 MB) is written gzipped (deterministic: mtime 0)
        out[BY_INDUSTRY + ".gz"] = gzip.compress(str(out.pop(BY_INDUSTRY)).encode(), compresslevel=9, mtime=0)
    rep = lambda k: np.repeat(np.array([r[k] for r in draws_rows], dtype=object), n)   # noqa: E731
    D = pd.DataFrame({"method": rep(6), "case": rep(0), "country": rep(1), "line": rep(2), "year": rep(3).astype(np.int16), "basis": rep(4),
                      "draw": np.tile(np.arange(n, dtype=np.int32), len(draws_rows)),
                      "usd_bn": np.concatenate([r[5] for r in draws_rows]) if draws_rows else np.zeros(0)})
    if version:
        D["version"] = version
        D["correction"] = rep(7)
    buf = io.BytesIO()
    D.to_parquet(buf, index=False, engine="pyarrow", compression="zstd")
    out["dollar_draws.parquet"] = buf.getvalue()
    return out


# D331, D332 (filed at 5f9a7a4): the steps reported per draw beside the headline pair: (name, case, minus case or None for a level)
STEPS = (("Ann. 61 art. 4 step (C1 - C1-base)", "C1", "C1-base"), ("targeted escalation (C2 - C1)", "C2", "C1"),
         ("case 1 (C1)", "C1", None), ("case 2 (C2)", "C2", None))


def _steps(draws_rows: list[tuple], n: int, head: list[str], lab: list[str], st0: list[str], version: str | None,
           sp: params.Spec) -> str | None:
    """dollar_steps.csv: each STEPS difference per draw (quantiles of the per-draw difference), by country, for all countries and for
    all but TW (TCB's four, so case 1 stays comparable with TCB), each method, correction, line, year and basis. Written only when a
    step's cases were run, so the registered cases' outputs are unchanged."""
    idx = {(r[0], r[1], r[2], r[3], r[4], r[6], r[7]): r[5] for r in draws_rows}
    rows: list[list] = []
    for name, a, b in STEPS:
        keys = sorted({k[1:] for k in idx if k[0] == a})
        if not keys or (b is not None and not any(k[0] == b for k in idx)):
            continue
        groups: dict[tuple, dict[str, np.ndarray]] = defaultdict(dict)
        for (c, line, y, basis, m, corr) in keys:
            va = idx[(a, c, line, y, basis, m, corr)]
            vb = idx.get((b, c, line, y, basis, m, corr), np.zeros(n)) if b is not None else np.zeros(n)
            groups[(line, y, basis, m, corr)][c] = va - vb
        for (line, y, basis, m, corr), byc in sorted(groups.items()):
            tail = [version, corr, name, (POST_HOC_LABEL if post_hoc(corr) else "") + params.LABEL, params.NOTE] if version else []
            agg = dict(byc)
            agg["all"] = np.sum([v for v in byc.values()], axis=0) + np.zeros(n)
            agg["all but TW"] = np.sum([v for c, v in byc.items() if c != "TW"] or [np.zeros(n)], axis=0) + np.zeros(n)
            for c, v in agg.items():
                rows.append(st0 + [m, name, a, b or "", c, line, str(y), basis] + _q(v) + tail)
    if not rows:
        return None
    return _csv_text(head + ["step", "case", "minus_case", "country", "line", "year", "basis"] + QCOLS + lab, rows)


def stamp(params_dir: Path, sp: params.Spec, n: int, seed: int, cases: list[str], route: str, methods: tuple = ("registered",),
          version: str | None = None, corrections: tuple = ()) -> dict:
    pv = hashlib.sha256(b"".join((params_dir / f).read_bytes() for f in sorted(p.name for p in params_dir.glob("*.csv")))).hexdigest()[:12]
    code = hashlib.sha256(b"".join((Path(__file__).parent / f).read_bytes() for f in
                                   ("dollar.py", "stockout.py", "magnets.py", "value.py", "draws.py", "params.py", "build_kint.py"))).hexdigest()
    rid = hashlib.sha256("|".join([pv, code, *sorted(sp.hashes.values()), str(n), str(seed), ",".join(cases), route, *methods,
                                   *([version] if version else []), *corrections]).encode()).hexdigest()[:12]
    return dict(retal_id=f"rt-{rid}", param_version=pv, code_hash=code[:12])


def write(out_dir: Path, files: dict[str, str | bytes], st: dict, meta: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, content in sorted(files.items()):
        b = content.encode() if isinstance(content, str) else content
        (out_dir / name).write_bytes(b)
        rows.append([name, hashlib.sha256(b).hexdigest(), str(len(b))])
    from pipeline.reports.stamp import git_sha
    man = _csv_text(["file", "sha256", "bytes"], rows) + "\n" + _csv_text(
        ["retal_id", "param_version", "code_hash", "git_sha", "params_dir", "draws", "seed", "route", "cases", "methods"]
        + (["version", "corrections", "label", "note"] if meta.get("version") else []),
        [[st["retal_id"], st["param_version"], st["code_hash"], git_sha(), meta["params_dir"], str(meta["draws"]), str(meta["seed"]),
          meta["route"], ";".join(meta["cases"]), ";".join(meta.get("methods", ["registered"]))]
         + ([meta["version"], ";".join(meta.get("corrections", [])), params.LABEL, params.NOTE] if meta.get("version") else [])])
    (out_dir / "MANIFEST.csv").write_text(man)


def compute(params_dir: Path, draws: int, seed: int, cases: list[str], route: str = "A", chunk: int = 250,
            methods: tuple = ("registered",), version: str | None = None, corrections: tuple = ()) -> tuple[dict, dict, set]:
    """(output files, stamp, rows read). One case at a time: each Result is let go once its rows are written (memory). With
    several methods, every table holds each method's rows side by side (the method column). version (D323): None, the tables as
    before; "v1", the registered rows with the version, label and note columns appended; "v2", the frozen v2 spec's S6 mapping
    applied (params.apply_version: each mapped row on its own stream, common random numbers with v1), with the same columns."""
    sp = params.spec()
    full = params.load(params_dir)
    t = params.headline_table(full)
    if version is not None:
        t, _ = params.apply_version(t, full, version)
    P = draw(t, n=draws, seed=seed)
    st = stamp(params_dir, sp, draws, seed, cases, route, tuple(methods), version, tuple(corrections))
    reads: set[str] = set()

    def each():
        for corr in (corrections or ("",)):
            sw = CORRECTIONS[corr] if corr else {}
            for m in methods:
                for c in cases:
                    r = run(c, P, sp, Opts(route=route, chunk=chunk, method=m, **sw))
                    r.correction = corr
                    reads.update(r.read)
                    yield r
    return tables(each(), sp, st, version), st, reads


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="validation/results/retal")
    ap.add_argument("--params", default=None, help="params directory (default: params_retal/, else $MATCH_RETAL_PARAMS)")
    ap.add_argument("--cases", nargs="*", default=None)
    ap.add_argument("--route", default="A")
    ap.add_argument("--chunk", type=int, default=250)
    ap.add_argument("--method", nargs="+", choices=METHODS, default=["kint", "registered_old"],
                    help="kint (the registered method, D327) and registered_old (the old rule; 'registered' is its old name); several "
                         "sit side by side")
    ap.add_argument("--correction", nargs="+", choices=sorted(CORRECTIONS), default=["new", "old"],
                    help="the S6 corrections (D326 routing, D328 scoped rationing; D336, D337 post hoc): new, old, or both side by "
                         "side; the named variants new-without-D336, new-pline_rule, new-capital-A")
    ap.add_argument("--version", choices=params.VERSIONS, default="v1",
                    help="v1 (the registered method) or v2 (the S5 fixes through the frozen v2 spec's s6_mapping; D323)")
    ap.add_argument("--check", action="store_true", help="recompute and compare with --out byte for byte (MANIFEST git_sha excepted)")
    a = ap.parse_args(argv)
    pdir = Path(a.params) if a.params else params.default_dir()
    if pdir is None:
        print("no retaliation params (params_retal/ or $MATCH_RETAL_PARAMS)")
        return 2
    sp = params.spec()
    cases = a.cases or list(sp.cases["cases"]) + list(sp.cases.get("extra_cases", {}))
    files, st, _ = compute(pdir, a.draws, a.seed, cases, a.route, a.chunk, tuple(a.method), a.version, tuple(a.correction))
    meta = dict(params_dir=str(pdir), draws=a.draws, seed=a.seed, route=a.route, cases=cases, methods=a.method, version=a.version,
                corrections=a.correction)
    out = Path(a.out)
    if a.check:
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp), files, st, meta)
            bad = []
            for f in sorted(p.name for p in Path(tmp).iterdir()):
                new, old = (Path(tmp) / f).read_bytes(), (out / f).read_bytes() if (out / f).exists() else None
                if f == "MANIFEST.csv" and old is not None:
                    strip = lambda b: re.sub(rb",[0-9a-f]{7}(\+uncommitted)?,", b",GIT,", b)   # noqa: E731
                    new, old = strip(new), strip(old)
                if new != old:
                    bad.append(f)
            print(f"check: {'OK' if not bad else 'DIFFERS: ' + ', '.join(bad)} ({st['retal_id']})")
            return 1 if bad else 0
    write(out, files, st, meta)
    print(f"dollar: {len(cases)} cases, {a.draws} draws -> {out} ({st['retal_id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
