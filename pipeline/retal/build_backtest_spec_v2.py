"""The v2 replay specification of the S5 backtests, revised to main's decision (to_mini 067-reply) and the blind review
(S5_V2_REVIEW.md): D319 (a) the rerouting level, D320 the stock unit where a local missing rate exists, and rule (ii) the general
default stock (stated inventories, one rule for every episode); pre-registered in ~/match_comms/notes/briefs/S5_v2_PREREG.md before any
rescoring, frozen by D322, scored once.

Builds pipeline/retal/spec/backtest_episodes_v2.yaml (and its line in spec/SHA256SUMS) and the harvest of the v2 rows,
evidence/provenance/hillclimb/rederive/S5/harvest_v2.csv, for the lead to register (python -m pipeline.derivations.register_new).
Usage (repo root): python -m pipeline.retal.build_backtest_spec_v2 [--check]

v2 is v1 (the frozen spec, read as frozen, never rebuilt here) with:
- method_assign: rows that take a v2 row's values in every sample (the S6 rows): the rerouting rows resting on the four
  border-vs-arrival records -> rc.v2.reroute.level (D319 (a)); the default stock family (3|8|26) -> rc.v2.stock.default (rule (ii));
  US magnets -> rc.v2.stock.magnet.us (D320, Ford's local rate). The registered rerouting clock is unchanged.
- leave-one-out entries (status "v2"): on the leave-one-out sample those rows take the episode's twin of the v2 row, built without
  the episode (rc.v2.reroute.level.loo_rbN; rc.v2.stock.default.loo_rbN, which every stock fallback reads, no episode by name).
- draws: each mapped row keeps its own name, so its own random stream (common random numbers with v1); its values are replaced
  before the draw (backtest.v2_draws). No shared draw across rows.
- RB3's beside variant stock_unit_fix dropped (superseded by D320 and rule (ii)); everything else of v1 stands.
The builder's dry runs are structural (every value 0.5), outputs discarded unread; no v2 replay on real rows.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys

import pandas as pd
import yaml

from pipeline.derivations.methods import formula_value

from . import backtest as bt
from . import build_backtest_spec as B
from . import dollar, params

VER = bt.V2
HARVEST_FILE = bt.ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S5" / "harvest_v2.csv"
M = "pipeline.derivations.methods:"
TAG = " [new row, retaliation build S5 v2 (L8), pre-registered before any rescoring (S5_v2_PREREG.md); main's to_mini 063/067-reply]"
EPISODES_WITH_REROUTE_RECORD = ("RB1", "RB2", "RB4", "RB5")
WPM = 52 / 12

# ---------------------------------------------------------------------------------------------------------------- D319 (a)
R_INPUTS = {
    "RB1": {"b1": ["RT9-004", "0.495"], "a1": ["RT9-005", "0.226"]},
    "RB2": {"b2": ["RT9-022", "0.997"], "a2": ["RT9-024", "0.81"]},
    "RB4": {"b4": ["RT9-063", "1.0"], "a4": ["RT9-068", "0.59"]},
    "RB5": {"k1": ["RT9-076", "1062"], "k2": ["RT9-076", "774"], "k3": ["RT9-076", "672"], "kb": ["RT9-076", "3912"],
            "j1": ["RT9-078", "142.8"], "j2": ["RT9-078", "1134"], "j3": ["RT9-078", "1968"], "jb": ["RT9-078", "3686"]},
}
R_EXPR = {"RB1": "(1 - a1 / b1)", "RB2": "(1 - a2 / b2)", "RB4": "(1 - a4 / b4)",
          "RB5": "(1 - (1 - (j1 + j2 + j3) / (3 * jb)) / (1 - (k1 + k2 + k3) / (3 * kb)))"}
R_WHAT = {"RB1": "RB1 (US NdFeB, Apr-Jul 2025): border 0.495 (RT9-004), arrival 0.226 (RT9-005)",
          "RB2": "RB2 (Japan, 2026): border 0.997, Tb oxide (RT9-022); arrival 0.81, Y oxide (RT9-024) -- two oxides, one cut",
          "RB4": "RB4 (US germanium): border 1.0, direct to the US from Aug 2023 (RT9-063); arrival 0.59, 2024 vs 2022 (RT9-068)",
          "RB5": "RB5 (Korea, natural graphite): border Dec 2023-Feb 2024 from the monthly t (RT9-076); arrival Jan-Mar 2024 (RT9-078)"}
REROUTE_MEASURED = ("rc.reroute.magnet.us", "rc.reroute.gallium.us", "rc.reroute.germanium.us", "rc.reroute.hre.jp",
                    "rc.reroute.yttrium.jp")
REROUTE_KEEP = {"rc.reroute.antimony.us": "Thailand's truce-window share of US oxide (RT3b), not an episode record",
                "rc.reroute.memory.*": "the memory swap judgement (D294), not an episode record",
                "rc.reroute.optics_module.*": "copies west.optics_module.reroute (G1), not an episode record",
                "rc.reroute.compound_wafers.*": "copies west.inp.reroute (G1), not an episode record",
                "rc.reroute.turbine_parts.*": "copies west.gtpart.reroute (G1), not an episode record"}

# ---------------------------------------------------------------------------------------------------------------- D320, rule (ii)
STOCK_DEFAULT = ("3", "8", "26")
# Converted stops (D320: stock_use = stop_weeks x m_stop, where a local missing rate exists): (episode, low, central, high, basis)
FORD = ("RB1", "6.4 * 0.495 * 480 / 539.8", "6.4 * 0.495 * 480 / 539.8", "7.3 * 0.495 * 480 / 539.8",
        "Ford Chicago, US magnets: 6.4 weeks (7.3; RT9-010) x border depth 0.495 (RT9-004) x China's share of US NdFeB arrivals "
        "480.0 / 539.8 (RT9-005)")
HONDA = ("RB3", "3.3 * 0.5 * 0.2", "3.3 * 0.7 * 0.4", "3.4 * 0.8 * 0.7",
         "Honda North America, legacy chips: 3.3 weeks (3.4; RT9-039) x Nexperia's shipments halted 0.7 (0.5-0.8; RT9-035) x "
         "Nexperia's share of the users' discretes 0.4 (0.2-0.7; grade D, flagged)")
# Rule (ii)'s pool: stated inventories in time of normal use (claim, episode, low, central, high in weeks, statement)
POOL = [
    ("RNDM-010", "RB1", 2 * WPM, 3 * WPM, 4 * WPM, "automakers' rare-earth material, 2-4 months (SMM, B)"),
    ("RT4-040", "RB1", 40, 52, 56, "Hyundai's magnets, about a year (C)"),
    ("RT4-104", "RB1", 52, 52, 52, "Arnold Magnetic's samarium, more than a year (lower bound, B)"),
    ("RT9-028", "RB2", 4 * WPM, 4.5 * WPM, 5 * WPM, "Mitsubishi Motors' secured rare earths, 4-5 months (B)"),
    ("RT9-056", "RB3", 2 * WPM, 3 * WPM, 6 * WPM, "Toyota's suppliers, several months, 2-6 (B)"),
    ("RT4-016", "RB4", 7.3, 9.3, 9.8, "US gallium consumer stocks (USGS, A)"),
    ("RT4-103", "RB5", 6.5, 6.5, 6.5, "POSCO Future M, 1.5 months (company statement, B)"),
    ("RT9-082", "RB5", 2 * WPM, 2.5 * WPM, 3 * WPM, "POSCO Future M, 2-3 months (KED, B; RT4-020 is the same report, counted once)"),
]
POOL_EXCLUDED = ["RNDM-014 (India: time to expected exhaustion under the cut)", "RT9-087, RT9-036 ('a few weeks': times under the cut)",
                 "RT9-080 (trade-based stock build, measured not stated)", "B11-009 (a lag lower bound; 'no stock figure found')",
                 "RT4-010, RT4-012..015 (government stockpiles and targets)", "every stop record (D320's unit)"]


def _median(xs: list[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def default_values(leave_out: str | None) -> tuple[list, list, tuple[float, float, float]]:
    """Rule (ii) without episode leave_out (None: all evidence): (pool entries used, stops used, (low, central, high))."""
    pool = [p for p in POOL if p[1] != leave_out]
    stops = [s for s in (FORD, HONDA) if s[0] != leave_out]
    central = _median([p[3] for p in pool])
    lows = [formula_value(s[1], {}) for s in stops] or [p[2] for p in pool]
    return pool, stops, (min(lows), central, max(p[4] for p in pool))


def harvest_rows(der: pd.DataFrame, prow: pd.DataFrame) -> list[dict]:
    rows: list[dict] = []

    def add(pid, unit, note, method, function, ids, args, reason):
        rows.append(dict(param_id=pid, name="", context="main", file="params_retal/retal_cost.csv", block="retal_cost", unit=unit,
                         placeholder="n", ledger_id="", note=note, source="direct", method=method, function=M + function,
                         evidence_ids=ids, args=args, reason=reason + TAG))

    # D319 (a): the pooled level (S6) and its leave-one-out twins
    def reroute(eps, pid, note, why):
        inputs = {k: v for e in eps for k, v in R_INPUTS[e].items()}
        r = [R_EXPR[e] for e in eps]
        tot, mx, mn = " + ".join(r), f"max({', '.join(r)})", f"min({', '.join(r)})"
        mid = f"({tot} - {mx} - {mn})" + (" / 2" if len(eps) == 4 else "")
        f = {"low": f"round({mn}, 3)", "central": f"round({mid}, 3)", "high": f"round({mx}, 3)"}
        names = {k: float(v[1]) for k, v in inputs.items()}
        vals = [f"{formula_value(f[k], names):g}" for k in ("low", "central", "high")]
        args = dict(inputs=inputs, formula=f, value_low=vals[0], value_central=vals[1], value_high=vals[2],
                    grade_cap=dict(grade="C", reason="one level pooled across inputs and countries from four episodes' records"))
        add(pid, "share", note, "transformation", "computed", ";".join(sorted({v[0] for v in inputs.values()})), json.dumps(args),
            f"New row; D319 (a) (main's to_mini 063-reply 1, 067-reply): {why} Each record's value is the share of the border cut that "
            "still arrived, 1 - arrival depth / border depth: " + "; ".join(R_WHAT[e] for e in eps) + ". Pooling rule: central = the "
            "median of the records' values, low = their minimum, high = their maximum. One level for every input and country it maps to "
            "(no record supports an input-specific level). The registered rerouting clock (rc.clock.reroute_q.*) is unchanged. "
            "Disclosed: the pooled level fails its own leave-one-out (RB1's 0.543 and RB5's 0.101 fall outside the other three's "
            "bounds; the central misses each left-out record by 2.2-4.1x).")
    reroute(EPISODES_WITH_REROUTE_RECORD, "rc.v2.reroute.level",
            "v2 rerouting level (D319 (a)): pooled over the four border-vs-arrival records (S6 row; RB3's replay). Grade C.",
            "the pooled level over all four records, for S6 and for RB3's replay (none of the four is RB3's).")
    for e in EPISODES_WITH_REROUTE_RECORD:
        others = tuple(x for x in EPISODES_WITH_REROUTE_RECORD if x != e)
        reroute(others, f"rc.v2.reroute.level.loo_{e.lower()}",
                f"leave-one-out twin of rc.v2.reroute.level for the {e} backtest (D319 (a)): the other three records. Grade C.",
                f"leave-one-out twin for {e}'s replay: the same rule over the other three records ({', '.join(others)}).")

    # D320: US magnets (Ford's local rate)
    m = "d * cn / al"
    add("rc.v2.stock.magnet.us", "weeks", "v2 US magnet chain stock in weeks of normal use (D320, Ford's local missing rate). Grade C.",
        "transformation", "stated_rule", "RT4-017;RNDM-010;RT9-010;RT9-004;RT9-005",
        json.dumps(dict(inputs={"lo": 4, "c": 7, "hi": 17, "d": 0.495, "cn": 480.0, "al": 539.8},
                        formula={"low": f"round(lo * {m}, 2)", "central": f"round(c * {m}, 2)", "high": "hi"},
                        grade_cap=dict(grade="C", reason="one stopped line's local missing rate (Ford, US), applied to its stop-weeks (D320)"))),
        "New row; D320 (main's to_mini 063-reply 2, 067-reply): a stop record is an upper bound on stock in weeks of normal use; read in "
        "that unit it is stock_use = stop_weeks x m_stop, applied only where a local missing rate exists. US magnets: Ford's local "
        "rate m = border depth 0.495 (RT9-004) x China's share of US NdFeB arrivals in 2024, 480.0 / 539.8 (RT9-005) = 0.440. "
        "rc.stock.magnet.us (4|7|17): its low 4 and central 7 are the US first stops (RT4-017; Ford Chicago 6.4 weeks, RT9-010) and "
        "convert (x 0.440: 1.76, 3.08); its high 17 is a stated inventory (automakers' 2-4 months, RNDM-010) and is unchanged. "
        "NL and KR magnet rows have no local rate and stay as they are. Basis: border basis, as the stock rows; the method's own rate "
        "would also multiply imports' share of supply (0.8, grade D) and net the rerouting ramp (about 2.25 weeks for Ford): disclosed.")

    # Rule (ii): the general default and its leave-one-out twins
    def default(pid, leave_out, note):
        pool, stops, (lo, c, hi) = default_values(leave_out)
        inputs = {f"p{n}": round(p[3], 6) for n, p in enumerate(pool)}
        inputs |= {f"h{n}": round(p[4], 6) for n, p in enumerate(pool)}
        order = sorted(range(len(pool)), key=lambda n: pool[n][3])
        k = len(order)
        med = f"p{order[k // 2]}" if k % 2 else f"(p{order[k // 2 - 1]} + p{order[k // 2]}) / 2"
        cands = [s[1] for s in stops] or [str(round(p[2], 6)) for p in pool]
        low = f"min({', '.join(cands)})" if len(cands) > 1 else f"({cands[0]})"
        f = {"low": f"round({low}, 2)", "central": f"round({med}, 2)", "high": f"round(max({', '.join(f'h{n}' for n in range(k))}), 2)"}
        ids = sorted({p[0] for p in pool} | ({"RT9-010", "RT9-004", "RT9-005"} if FORD in stops else set())
                     | ({"RT9-039", "RT9-035"} if HONDA in stops else set()))
        add(pid, "weeks", note, "transformation", "stated_rule", ";".join(ids),
            json.dumps(dict(inputs=inputs, formula=f, grade_cap=dict(grade="C", reason="stated inventories (grade C admissible, main's "
                                                                                       "067-reply) of other inputs and chains"))),
            "New row; rule (ii) (main's decision of principle, to_mini 067-reply; S5_v2_PREREG.md): stated inventories are admissible "
            "at grade C as stock in weeks of normal use, and set the default stock everywhere by one rule. Pool: every stated "
            "inventory (a stock held by a chain participant, stated as time of normal use; months x 52/12; duplicates counted once): "
            + "; ".join(f"{p[0]} {p[5]}: {p[2]:.2f}|{p[3]:.2f}|{p[4]:.2f} weeks" for p in pool)
            + ". Converted stops (D320): " + ("; ".join(s[4] for s in stops) or "none") + ". Rule: central = the median of the pool's "
            "centrals; low = the lowest low of the converted stops (else the lowest stated low); high = the highest stated high. "
            + (f"Built without {leave_out}'s own stated inventories and its converted stop (leave-one-out). " if leave_out else
               "Built from all the evidence (the S6 row). ")
            + "Excluded from the pool: " + "; ".join(POOL_EXCLUDED) + ". Disclosed (main's 067-reply): the rule was chosen knowing the "
            "reviewer's arithmetic that it helps RB2.")
    default("rc.v2.stock.default", None, "v2 default stock in weeks of normal use (rule (ii)), replacing 3|8|26 (S6 row). Grade C.")
    for e in bt.EPISODES:
        default(f"rc.v2.stock.default.loo_{e.lower()}", e,
                f"leave-one-out twin of rc.v2.stock.default for the {e} backtest (rule (ii), without {e}'s evidence). Grade C.")
    return rows


# ---------------------------------------------------------------------------------------------------------------- the mapping

def maps(der: pd.DataFrame, full: pd.DataFrame) -> dict[str, str]:
    """The S6 mapping {row: v2 row} (every sample): D319 (a)'s rerouting rows, rule (ii)'s default stock family, D320's US magnets."""
    import fnmatch
    out = {}
    for pid in full.index:
        if ".loo_" in pid or pid not in der.index:
            continue
        a = json.loads(der.loc[pid, "args"] or "{}")
        vals = (a.get("value_low"), a.get("value_central"), a.get("value_high"))
        fn = der.loc[pid, "function"].split(":")[-1]
        if pid.startswith("rc.reroute."):
            if any(fnmatch.fnmatchcase(pid, k) for k in REROUTE_KEEP):
                continue
            if pid in REROUTE_MEASURED or (fn == "judgement" and vals == ("0", "0.15", "0.5")):
                out[pid] = "rc.v2.reroute.level"
        elif pid.startswith("rc.stock."):
            if fn == "judgement" and vals == STOCK_DEFAULT:
                out[pid] = "rc.v2.stock.default"
            elif pid == "rc.stock.magnet.us":
                out[pid] = "rc.v2.stock.magnet.us"
    return out


def loo_target(ep_id: str, row: str, src: str) -> str | None:
    """The v2 leave-one-out row for a mapped row in episode ep_id's replay (None: the S6 row is out of sample for this episode)."""
    if src == "rc.v2.reroute.level" and ep_id in EPISODES_WITH_REROUTE_RECORD:
        return f"rc.v2.reroute.level.loo_{ep_id.lower()}"
    if src == "rc.v2.stock.default" or (src == "rc.v2.stock.magnet.us" and ep_id == "RB1"):
        return f"rc.v2.stock.default.loo_{ep_id.lower()}"           # US magnets' conversion rests on Ford's stop (RB1)
    return None


DROP_VARIANTS = {"RB3": {"stock_unit_fix": "superseded by D320 and rule (ii)"}}


# ---------------------------------------------------------------------------------------------------------------- building

def pending_names() -> list[str]:
    have = set(params.load(params.PARAMS_DIR).index)
    out = list(B.pending_names())
    if HARVEST_FILE.exists():
        out += [r for r in B._rd(HARVEST_FILE)["param_id"] if r not in have]
    return out


def dry_reads(sp: params.Spec, table: pd.DataFrame, episodes: dict, extra: list[str] | tuple = ()) -> dict:
    """As build_backtest_spec.dry_reads, through v2's path: each episode's draws prepared by backtest.v2_draws (synthetic: every
    row 0.5, then the substitution), then bt.structural_run on the stripped episode."""
    from model.core import PARAM_COLUMNS
    names = list(table.index) + [x for x in extra if x not in table.index]
    syn = pd.DataFrame([[k, "t", "", "0.5", "", "u", "n", "", ""] for k in names], columns=PARAM_COLUMNS).set_index("param")
    out = {}
    for ep_id, ep in episodes.items():
        for sample in bt.SAMPLES:
            P, ex = bt.v2_draws(syn, ep, sample, synthetic=True)
            for method in dollar.METHODS:
                for v in [None] + list(ep.get("variants", [])):
                    if v is not None and sample not in v.get("samples", bt.SAMPLES):
                        continue
                    res, _ = bt.structural_run(ep_id, ex, P, sp, method, sample, dollar.Exposure.ones(), v)
                    out[(ep_id, method, sample, (v or {}).get("name", ""))] = set(res.read)
                    del res
    return out


def read_sets(spec: dict | None = None) -> dict:
    spec = spec if spec is not None else bt.load_spec(VER.spec_file)
    return dry_reads(B._spec_unchecked(), params.headline_table(params.load(params.PARAMS_DIR)), spec["episodes"], pending_names())


def build() -> dict:
    der = B._rd(B.DER).set_index("param_id")
    prow = B._rd(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv").set_index("param_id")
    full = params.load(params.PARAMS_DIR)
    table = params.headline_table(full)
    sp = B._spec_unchecked()
    from pipeline.retal.devparams import context
    ctx = context()
    harvest = harvest_rows(der, prow)
    hvals = {pid: v for pid, v in B.check_harvest(harvest, ctx)}
    pending = [r["param_id"] for r in harvest if r["param_id"] not in full.index] + list(B.pending_names())
    m = maps(der, full)

    def vals(name):
        if name in full.index:
            return [str(full.loc[name, c]) for c in ("value_low", "value_central", "value_high")]
        return list(hvals[name]) if name in hvals else None

    v1 = bt.load_spec(bt.V1.spec_file)
    episodes = copy.deepcopy(v1["episodes"])
    for ep_id, ep in episodes.items():
        drop = DROP_VARIANTS.get(ep_id, {})
        ep["variants"] = [v for v in ep.get("variants", []) if v["name"] not in drop]
        ep["v2_dropped_variants"] = dict(drop)
        ep["method_assign"] = {}

    def settle(reads):
        bound: set[str] = set()
        for ep_id, ep in episodes.items():
            read_any = set().union(*(v for k, v in reads.items() if k[0] == ep_id))
            ep["method_assign"] = {r: m[r] for r in sorted(read_any) if r in m}
            keep, v2_loo = [], []
            for x in v1["episodes"][ep_id]["loo"]["read"]:
                if x["row"] in ep["method_assign"]:
                    continue                        # the mapped row's v2 entry replaces it
                if x["row"].startswith("rc.stock.") and x["status"] in ("twin", "family", "fallback", "proposal"):
                    t = f"rc.v2.stock.default.loo_{ep_id.lower()}"     # rule (ii): every stock fallback reads the general default
                    v2_loo.append(dict(row=x["row"], status="v2", twin=t, values=vals(t), registered=t in full.index,
                                       note=f"rule (ii): v1's fallback twin {x['twin']} was a default; {t} stands in"))
                    continue
                keep.append(x)
            for row, src in ep["method_assign"].items():
                t = loo_target(ep_id, row, src)
                if t:
                    v2_loo.append(dict(row=row, status="v2", twin=t, values=vals(t), registered=t in full.index,
                                       note=f"v2: {row} takes {src}'s values in every sample; on the leave-one-out sample {t}'s"))
            ep["loo"] = dict(read=keep + sorted(v2_loo, key=lambda x: x["row"]), not_read=v1["episodes"][ep_id]["loo"]["not_read"])
            ep["rows_read"] = dict(count=len(read_any))
            bound |= read_any | set(ep["method_assign"].values()) | {x["twin"] for x in ep["loo"]["read"] if x.get("twin")}
            bound |= set(ep.get("row_assign", {}).values()) | {x["depth_row"] for x in ep["instruments"]}
        return bound

    reads = dry_reads(sp, table, episodes, pending)
    settle(reads)
    reads = dry_reads(sp, table, episodes, pending)
    bound = settle(reads)
    assert dry_reads(sp, table, episodes, pending) == reads, "the v2 dry run's read sets are not at a fixed point"
    vsha, present = bt.rows_values_sha(full, bound)
    rule_ii = {("S6" if e is None else e): dict(zip(("low", "central", "high"), [round(x, 2) for x in default_values(e)[2]]),
                                                 without=[p[0] for p in POOL if p[1] == e] + [s[4].split(":")[0] for s in (FORD, HONDA)
                                                                                              if s[0] == e])
               for e in (None, *bt.EPISODES)}
    return dict(
        version="v2",
        plan="analysis_plan.yaml retaliation_cost.backtests (on_fail); main's to_mini 063-reply and 067-reply (decision of principle, "
             "rule (ii)); the blind review S5_V2_REVIEW.md; ~/match_comms/notes/briefs/S5_v2_PREREG.md; deviations D319 (a), D320, "
             "rule (ii) (replacing D321); frozen by D322, scored once, no further fixes",
        v1=dict(spec=bt.V1.spec_file.name, sha256=bt.sha256(bt.V1.spec_file), results=bt.RESULTS_MANIFEST,
                result="both methods fail the frozen bar, 3 of 5 under leave-one-out (kept as the registered result)"),
        records=v1["records"],
        freeze=dict(deviation=VER.freeze_id, rule="phase 2 of v2 (python -m pipeline.retal.backtest --phase2 --version v2) runs only if "
                    "this file's SHA-256 is in the deviation's notes, directly after the file name, and after harvest_v2.csv is "
                    "registered and this file rebuilt (binding.params.pending empty); scored once"),
        harvest=dict(file=str(HARVEST_FILE.relative_to(bt.ROOT)), rows=[r["param_id"] for r in harvest]),
        draws=dict(v1["draws"], v2="each mapped row keeps its own random stream (its name), common random numbers with v1; its values "
                                   "are the v2 row's (or its leave-one-out twin's) before the draw; no shared draw across rows"),
        methods=v1["methods"], samples=v1["samples"], pass_bar=v1["pass_bar"], kint_rule=v1["kint_rule"],
        rule_ii=dict(rule="central = median of the pool's centrals; low = the lowest converted stop's low (else the lowest stated low); "
                          "high = the highest stated high; leave-one-out without the episode's own stated inventories and stop",
                     pool=[dict(claim=p[0], episode=p[1], weeks=[round(p[2], 2), round(p[3], 2), round(p[4], 2)], statement=p[5])
                           for p in POOL],
                     stops=[dict(episode=s[0], weeks=[round(formula_value(x, {}), 2) for x in s[1:4]], basis=s[4]) for s in (FORD, HONDA)],
                     excluded=POOL_EXCLUDED, values=rule_ii),
        reporting=[
            "Whatever v2 scores, the dollars are 'scenario estimates, bounded but not validated by backtest' (main's 067-reply).",
            "FINAL says: the registered method failed (3 of 5); v2 was built after seeing the failures; RB3 fails in both versions "
            "(known by arithmetic before the freeze); any v2 pass rests on ceiling checks that a zero prediction passes; RB2's fallback "
            "rule (rule (ii)) was chosen with its effect known.",
            "Also stated: D319 (a)'s pooled level fails its own leave-one-out (2 of 4 outside bounds; central off by 2.2-4.1x); a "
            "residual pipeline overlap in the first weeks (stock border basis, rerouting r x R(w) on the registered ramp); v2 stands "
            "outside D297's 'no further tuning', under on_fail and main's 063/067 replies.",
            "v1's dollars beside v2's in every table; v1's final_disclosure list applies."],
        final_disclosure=v1["final_disclosure"],
        s6_mapping=dict(rule="the rows the dollar step reads with v2 values in S6 (method_assign, every sample); rows not listed keep "
                             "their values", rows=m, kept_rerouting=REROUTE_KEEP,
                        not_converted=["rc.stock.magnet.nl, rc.stock.magnet.kr (no local missing rate)", "rc.stock.hre.jp (low = "
                                       "Suzuki's stop, no Japanese rate)", "rc.stock.yttrium.jp, rc.stock.gallium.us, "
                                       "rc.stock.graphite_natural.kr, rc.stock.ree.tw (not the default; unchanged)"]),
        evidence_by_episode=v1["evidence_by_episode"],
        binding=dict(rule=v1["binding"]["rule"],
                     spec_files={k: v for k, v in sorted(params.spec_hashes().items()) if k != VER.spec_file.name},
                     code=bt.code_hashes(),
                     params=dict(dir="params_retal", names=sorted(bound), names_sha256=bt.names_sha(bound), values_sha256=vsha,
                                 present=present, pending=pending)),
        episodes=episodes, choices=v1["choices"])


HEADER = """# The S5 backtests' v2 replay specification (D319 (a), D320, rule (ii); pre-registered before any rescoring; frozen by D322).
# GENERATED by python -m pipeline.retal.build_backtest_spec_v2 from the frozen v1 spec, the v2 rows (harvest_v2.csv) and the
# derivations; do not edit by hand. Hashed in spec/SHA256SUMS. Phase 2 of v2 refuses until D322 records this file's SHA-256.
"""


def render(spec: dict) -> str:
    return HEADER + yaml.safe_dump(json.loads(json.dumps(spec)), sort_keys=False, width=140, allow_unicode=True)


def write(text: str) -> str:
    VER.spec_file.write_text(text)
    h = hashlib.sha256(text.encode()).hexdigest()
    sums = params.SPEC / "SHA256SUMS"
    name = VER.spec_file.name
    lines = [ln for ln in sums.read_text().splitlines() if ln.strip() and not ln.endswith(" " + name)]
    lines.append(f"{h} {name}")
    sums.write_text("\n".join(sorted(lines, key=lambda x: x.split(maxsplit=1)[1])) + "\n")
    return h


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    der = B._rd(B.DER).set_index("param_id")
    prow = B._rd(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv").set_index("param_id")
    htext = B.harvest_text(harvest_rows(der, prow))
    if not a.check:
        HARVEST_FILE.parent.mkdir(parents=True, exist_ok=True)
        HARVEST_FILE.write_text(htext)
    text = render(build())
    if a.check:
        same = VER.spec_file.exists() and VER.spec_file.read_text() == text
        same_h = HARVEST_FILE.exists() and HARVEST_FILE.read_text() == htext
        print(f"{VER.spec_file.name}: {'same' if same else 'DIFFERS'}; harvest_v2.csv: {'same' if same_h else 'DIFFERS'}")
        return 0 if same and same_h else 1
    h = write(text)
    print(f"{VER.spec_file.name}: SHA-256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
