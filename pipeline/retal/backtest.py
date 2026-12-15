"""S5 backtests of the dollar step (analysis_plan.yaml retaliation_cost.backtests; D288, D297): phase 1, the replay machinery.

Each episode RB1-RB5 is replayed "with the episode's own depth, dates, countries and duration, on the same 1,000 draws", by both
methods (registered and kint), as written in the frozen replay specification pipeline/retal/spec/backtest_episodes.yaml (built by
pipeline.retal.build_backtest_spec from the frozen records, evidence/provenance/hillclimb/rederive/RT9/episodes_verified.csv, and
the plan). A replay gives, per episode, method and sample, the draws of the episode's observable in the record's unit:

- sample "loo" (the test): the rows that rest on the episode's evidence read their leave-one-out twins (plan out_of_sample);
- sample "in_sample" (a fit check only): the full rows.

The pass bar, as pre-registered (frozen at S1, main's reply 004): an episode passes if the record's central lies inside the method's
5-95% band and the method's median is within a factor of 3 of the central (central > 0); where the record is zero or below a stated
ceiling, it passes if at least 25% of draws lie at or below the ceiling. Each result: over- or under-prediction, the ratio, and the
record's percentile in the draws. The build passes S5 if at least 4 of 5 pass. kint's decision rule (D297) as written.

Only each episode's `observable` counts toward the 4 of 5. Beside it (printed with their own verdicts, never counted): the spec's
beside observables of the same run (e.g. RB3's whole chain, RB4's shortfall, the discriminating tests of rerouting level, net supply
missing and weeks to stock-out, which read the trace's missing rate and cover) and its variants, each a run of its own (e.g. RB2 with
both Japan rules lifted, RB3 at 9 weeks, RB3's stock-unit fix flagged known-informed).

Phase 2 (the replays on the real rows and the verdict) runs only once the spec is frozen: `python -m pipeline.retal.backtest --phase2`
refuses unless the SHA-256 of spec/backtest_episodes.yaml is the one recorded in deviation D315's notes (added by the lead at freeze),
and unless the spec's binding holds: the other spec files, pipeline/retal/*.py and the values of every params_retal row the replays
read are as hashed in the spec, nothing awaits registration, every twin is registered at the spec's values, the builder reproduces
the spec byte for byte, and the params are params_retal/. It writes a MANIFEST of its outputs.
Phase 1 commands that never replay an episode on the real rows:
  --check-spec        the spec against the frozen records (hash and every cited row) and its own hash in SHA256SUMS
  --check-binding     the spec's binding against the tree (lists the rows awaiting registration)
  --loo-report        the leave-one-out rows per episode, with their replacements (no replay)
  --write-loo DIR     per-episode override tables (params format) of the LOO rows (no replay)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import dollar, params
from .draws import Draws, draw, swap

ROOT = Path(__file__).resolve().parents[2]
SPEC_FILE = params.SPEC / "backtest_episodes.yaml"
RT9 = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "RT9"
RECORDS = RT9 / "episodes_verified.csv"
RECORDS_SHA = "2b48751e1b289fcf7dd303a557dd4a57153ad5a853ae20f850240e8cb9e5f342"     # D288's notes (frozen end of S2)
RECORDS_ROWS = 57
RESULTS_MANIFEST = "validation/results/retal/backtest/MANIFEST.csv"      # v1 phase-2 results (D318)


@dataclass(frozen=True)
class Version:
    """One frozen replay spec and its gate: v1 (D315/D316) and v2 (the D319-D321 fixes, frozen by D322)."""
    name: str
    spec_file: Path
    freeze_id: str
    builder: str                       # module that builds the spec (build, render, read_sets)
    manifest: str                      # where its phase-2 results' MANIFEST is committed


V1 = Version("v1", params.SPEC / "backtest_episodes.yaml", "D315", "pipeline.retal.build_backtest_spec", RESULTS_MANIFEST)
V2 = Version("v2", params.SPEC / "backtest_episodes_v2.yaml", "D322", "pipeline.retal.build_backtest_spec_v2",
             "validation/results/retal/backtest_v2/MANIFEST.csv")
VERSIONS = {"v1": V1, "v2": V2}
DEVIATIONS = ROOT / "analysis_plan" / "deviations.yaml"
FREEZE_ID = "D315"                       # the lead's freeze deviation: its notes carry the spec's SHA-256
EPISODES = ("RB1", "RB2", "RB3", "RB4", "RB5")
SAMPLES = ("loo", "in_sample")
LABELS = ("informative", "ceiling check only")

# the frozen bar (plan backtests.pass_bar; D288)
BAND = (0.05, 0.95)
FACTOR = 3.0
CEILING_SHARE = 0.25
BUILD_MIN = 4

EVIDENCE_COMPUTED = {                    # derivation functions whose values are computed from the evidence rows they read
    "adopt_range", "adopt_claim", "table_columns", "table_value", "complement_reversed", "computed", "operating_point_interval",
    "smic_inflow", "headroom_from_utilisation", "adopt_values"}
ID_KEYS = ("measures", "covers", "from", "inputs", "utilisation")     # derivation args that name evidence ids


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------- the records

def records(path: Path = RECORDS, want_sha: str = RECORDS_SHA) -> list[dict]:
    """The frozen episode records, each with its 1-based data row number ("row"). Refuses a file whose SHA-256 is not the frozen one."""
    got = sha256(path)
    if got != want_sha:
        raise ValueError(f"{path.name}: SHA-256 {got[:16]} is not the frozen {want_sha[:16]} (D288's notes)")
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    return [dict(r, row=n) for n, r in enumerate(rows, 1)]


def _num(x) -> float | None:
    return None if x in ("", None) else float(x)


def check_cited(spec: dict, recs: list[dict]) -> list[str]:
    """Every record the spec cites (key "record": {row, id, low, central, high, unit}) against the frozen file. Returns the problems."""
    by = {r["row"]: r for r in recs}
    bad = []

    def walk(x, where):
        if isinstance(x, dict):
            if "record" in x and isinstance(x["record"], dict) and "row" in x["record"]:
                c = x["record"]
                r = by.get(int(c["row"]))
                if r is None:
                    bad.append(f"{where}: row {c['row']} is not in the records")
                else:
                    for k in ("id", "unit", "grade"):
                        if k in c and str(c[k]) != r[k]:
                            bad.append(f"{where}: row {c['row']} {k} {c[k]!r} != {r[k]!r}")
                    for k in ("low", "central", "high"):
                        if k in c and _num(c[k]) != _num(r[k]):
                            bad.append(f"{where}: row {c['row']} {k} {c[k]!r} != {r[k]!r}")
            for k, v in x.items():
                walk(v, f"{where}.{k}")
        elif isinstance(x, list):
            for n, v in enumerate(x):
                walk(v, f"{where}[{n}]")
    walk(spec.get("episodes", {}), "episodes")
    return bad


# ------------------------------------------------------------------------------------------------------------- the spec

def load_spec(path: Path = SPEC_FILE) -> dict:
    return yaml.safe_load(path.read_text())


def frozen_sha(dev_path: Path = DEVIATIONS, dev_id: str = FREEZE_ID, name: str = "backtest_episodes.yaml") -> str | None:
    """The SHA-256 of the spec file `name` recorded in the freeze deviation's notes (or change), or None if there is no such
    deviation or it records no hash for the file."""
    d = yaml.safe_load(dev_path.read_text())
    entries = d.get("deviations", d) if isinstance(d, dict) else d
    for e in entries:
        if str(e.get("id")) == dev_id:
            text = f"{e.get('notes') or ''} {e.get('change') or ''}"
            m = re.search(re.escape(name) + r".{0,240}?\b([0-9a-f]{64})\b", text, re.S)
            return m.group(1) if m else None
    return None


def require_frozen(spec_path: Path = SPEC_FILE, dev_path: Path = DEVIATIONS, dev_id: str = FREEZE_ID) -> str:
    """Refuses (raises) unless the spec's SHA-256 is the one in the freeze deviation's notes. Returns the hash."""
    want = frozen_sha(dev_path, dev_id, spec_path.name)
    got = sha256(spec_path)
    if want is None:
        raise PermissionError(f"refused: no deviation {dev_id} records the SHA-256 of {spec_path.name}; the specs are not frozen "
                              f"(phase 2 runs only after the lead freezes and commits them)")
    if want != got:
        raise PermissionError(f"refused: {spec_path.name} has SHA-256 {got}, deviation {dev_id} records {want}")
    return got


# ------------------------------------------------------------------------------------------------------------- the pass bar

def percentile_of(x: np.ndarray, v: float) -> float:
    """The record's percentile in the draws (mid-rank: ties count half), 0-100."""
    x = np.asarray(x, dtype=np.float64)
    return float(50.0 * (np.mean(x < v) + np.mean(x <= v)))


def assess(x, central: float, low: float | None = None, high: float | None = None, ceiling: float | None = None,
           branch: str = "two_sided", floor: float | None = None) -> dict:
    """One observable against the frozen bar. branch "two_sided": central inside [q05, q95] and the median within a factor of 3 of the
    central (central > 0). branch "ceiling" (the record is zero or below a stated ceiling): at least 25% of draws at or below the
    ceiling. branch "floor" (beside only: a record that is a lower bound, e.g. a stock not exhausted): at least 25% of draws at or
    above the floor, the ceiling rule mirrored. Always: the direction (over / under / equal: the median against the central, or
    against the ceiling / floor when that branch fails), the ratio median / central (None at a zero central), and the record's
    percentile in the draws. Disclosure fields (FINAL): the share of draws exactly zero, and for a ceiling the median and the 95th
    percentile over the ceiling."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1 or not len(x) or not np.all(np.isfinite(x)):
        raise ValueError("draws must be a finite 1-d array")
    q05, q50, q95 = (float(v) for v in np.quantile(x, (BAND[0], 0.5, BAND[1])))
    out = dict(branch=branch, low=low, central=central, high=high, ceiling=ceiling, floor=floor, n=len(x), q05=q05, q50=q50, q95=q95,
               ratio=(q50 / central) if central else None, ratio_to_ceiling=(q50 / ceiling) if ceiling else None,
               q95_to_ceiling=(q95 / ceiling) if ceiling else None, share_zero=float(np.mean(x == 0.0)),
               percentile=percentile_of(x, central), inside=None, within=None, share_at_or_below=None, share_at_or_above=None)
    if branch == "two_sided":
        if not central > 0:
            raise ValueError("the two-sided branch needs a central above 0 (a zero record takes the ceiling branch)")
        out["inside"] = bool(q05 <= central <= q95)
        out["within"] = bool(central / FACTOR <= q50 <= central * FACTOR)
        out["passed"] = bool(out["inside"] and out["within"])
        out["direction"] = "over" if q50 > central else "under" if q50 < central else "equal"
    elif branch == "ceiling":
        if ceiling is None:
            raise ValueError("the ceiling branch needs a ceiling")
        share = float(np.mean(x <= ceiling))
        out["share_at_or_below"] = share
        out["passed"] = bool(share >= CEILING_SHARE)
        if not out["passed"]:
            out["direction"] = "over"                     # under 25% of draws at or below the ceiling: the median is above it
        else:
            out["direction"] = "over" if q50 > central else "under" if q50 < central else "equal"
    elif branch == "floor":
        if floor is None:
            raise ValueError("the floor branch needs a floor")
        share = float(np.mean(x >= floor))
        out["share_at_or_above"] = share
        out["passed"] = bool(share >= CEILING_SHARE)
        out["direction"] = "under" if not out["passed"] else ("over" if q50 > central else "under" if q50 < central else "equal")
    else:
        raise ValueError(f"branch {branch!r}")
    return out


def assess_with(x, a: dict) -> dict:
    """assess() with a spec's assessment block {branch, central, low, high, ceiling, floor}."""
    return assess(x, float(a["central"]), _num(a.get("low")), _num(a.get("high")), _num(a.get("ceiling")), a["branch"],
                  _num(a.get("floor")))


def build_passes(results: list[dict], need: int = BUILD_MIN) -> dict:
    """The S5 build bar: at least `need` (4) of the episodes pass."""
    n = sum(bool(r["passed"]) for r in results)
    return dict(passed=n, of=len(results), need=need, build_passes=n >= need)


def kint_rule(registered: list[dict], kint: list[dict]) -> dict:
    """D297's decision rule, as written: if the registered method fails the 4-of-5 bar and more of its failing episodes over-predict
    than under-predict, and kint passes the bar, kint becomes the headline (both printed, the switch disclosed). If both fail, both
    are reported, with no further tuning. If the registered method passes, it stays the headline. (Applied to the leave-one-out
    results, the test.)"""
    reg, kin = build_passes(registered), build_passes(kint)
    fails = [r for r in registered if not r["passed"]]
    over = sum(r["direction"] == "over" for r in fails)
    under = sum(r["direction"] == "under" for r in fails)
    if reg["build_passes"]:
        head, why = "registered", "the registered method passes the 4-of-5 bar: it stays the headline"
    elif over > under and kin["build_passes"]:
        head, why = "kint", (f"the registered method fails ({reg['passed']} of {reg['of']}), its failures mostly over-predict "
                             f"({over} over, {under} under) and kint passes ({kin['passed']} of {kin['of']}): kint becomes the "
                             "headline; both are printed and the switch disclosed")
    elif not kin["build_passes"]:
        head, why = "registered", "both methods fail the bar: both are reported, with no further tuning"
    else:
        head, why = "registered", (f"the registered method fails but its failures do not mostly over-predict ({over} over, {under} "
                                   "under): the rule does not fire; both are reported")
    return dict(headline=head, switch=head == "kint", registered=reg, kint=kin, failing_over=over, failing_under=under, reason=why)


def label(branch: str) -> str:
    """Reporting label (D288's notes): a zero or below-ceiling record is a ceiling check only; a two-sided record is informative."""
    return "ceiling check only" if branch == "ceiling" else "informative"


# ------------------------------------------------------------------------------------------------------------- leave one out

def episode_evidence(ep: str, recs: list[dict], claims: pd.DataFrame, same_event: list | None = None) -> set[str]:
    """The episode's evidence: the ids its records cite, the RT9 claims tagged with the episode, closed over the claims' depends_on;
    plus the same-event ids the spec lists (other blocks' records of the same events; a choice for the lead)."""
    s: set[str] = set()
    for r in recs:
        if r["id"] == ep:
            s |= {i.strip() for i in r["evidence_ids"].split(";") if i.strip()}
    s |= set(claims.index[claims["item"].str.startswith(ep + " ")])
    dep = {k: [x.strip() for x in v.split(";") if x.strip()] for k, v in claims["depends_on"].items()}
    todo = list(s)
    while todo:
        for y in dep.get(todo.pop(), []):
            if y not in s:
                s.add(y)
                todo.append(y)
    for x in same_event or []:
        s.add(x["id"] if isinstance(x, dict) else x)
    return s


def claims_table(path: Path = RT9 / "claims_verified.csv") -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False).set_index("claim_id")


def cited(evidence_ids: str) -> list[str]:
    return [i.strip() for i in str(evidence_ids).split(";") if i.strip()]


def hits(evidence: set[str], der: pd.DataFrame, prefix: str = "rc.") -> list[str]:
    """Rows (param ids starting with prefix; twins excluded) whose derivation cites any of the evidence ids."""
    out = []
    for pid, ids in der["evidence_ids"].items():
        if str(pid).startswith(prefix) and ".loo_" not in str(pid) and set(cited(ids)) & evidence:
            out.append(str(pid))
    return out


def _drop_ids(args: dict, drop: set[str]) -> dict:
    a = dict(args)
    for k in ID_KEYS:
        v = a.get(k)
        if isinstance(v, list):
            a[k] = [x for x in v if x not in drop]
        elif isinstance(v, dict):
            a[k] = {n: x for n, x in v.items() if not (n in drop or (isinstance(x, list) and x and x[0] in drop))}
    return a


@dataclass
class Rederived:
    row: str
    status: str            # twin | family | own_depth | unchanged | fallback | no_judgement_range | lead
    values: tuple[str, ...] | None
    twin: str | None
    note: str


def _fn(function: str) -> str:
    return function.split(":")[-1]


def rederive(pid: str, der: pd.DataFrame, drop: set[str], ctx, episode: str, family_rules: list[dict] | None = None,
             judgement_ranges: list[dict] | None = None, own_depth: tuple = ()) -> Rederived:
    """Re-derive one row without the episode's evidence (`drop`), with the same derivation code (pipeline.derivations.methods):
    1. the episode's own depth rows are not re-derived (the replay uses the episode's own depth);
    2. a registered twin <row>.loo_<episode> is evaluated by its own derivation (the lead's re-derivation);
    3. a family rule of the spec for this episode (e.g. the grade-D stock default re-derived from the other episodes' records);
    4. a row computed from evidence (adopt_*, computed, ...) is re-run on the cited ids without `drop`: the same values mean the
       dropped ids were context only (unchanged); a failure means the computation reads the episode;
    5. a row that rests on the episode alone (every cited id dropped, or its computation reads the episode with nothing else cited)
       falls back to its judgement range (the spec's judgement_ranges), or is flagged no_judgement_range;
    6. otherwise (mixed evidence under a judgement or bounding derivation) the lead must re-derive it."""
    from pipeline.derivations.methods import call
    if pid in own_depth:
        return Rederived(pid, "own_depth", None, None, "the episode's own depth: used as recorded in its replay, not re-derived")
    r = der.loc[pid]
    ids = cited(r["evidence_ids"])
    keep = [i for i in ids if i not in drop]
    twin = f"{pid}.loo_{episode.lower()}"
    if twin in der.index:
        t = der.loc[twin]
        return Rederived(pid, "twin", call(t["function"], ctx, cited(t["evidence_ids"]), t["args"]), twin,
                         f"registered twin ({_fn(t['function'])}); evaluated by its own derivation")
    args = json.loads(r["args"] or "{}")
    vals = (args.get("value_low"), args.get("value_central"), args.get("value_high"))
    for rule in family_rules or []:
        if re.fullmatch(rule["match"]["param"], pid) and _fn(r["function"]) == rule["match"]["function"] \
                and [str(v) for v in vals] == [str(v) for v in rule["match"]["values"]]:
            by = rule.get("by_episode", {}).get(episode)
            if by:
                return Rederived(pid, "family", tuple(str(v) for v in by["values"]), twin, f"family rule {rule['id']}: {by['reason']}")
            return Rederived(pid, "lead", None, twin, f"family rule {rule['id']} has no value for {episode}")
    rests = not keep
    if _fn(r["function"]) in EVIDENCE_COMPUTED:
        full = call(r["function"], ctx, ids, r["args"])
        try:
            got = call(r["function"], ctx, keep, json.dumps(_drop_ids(args, drop))) if keep else None
        except (ValueError, KeyError, IndexError, TypeError):
            got = None
        if got is not None and tuple(got) == tuple(full):
            return Rederived(pid, "unchanged", tuple(full), None, "re-run without the episode's ids: same values (cited as context)")
        rests = rests or got is None
    if rests and not (keep and _fn(r["function"]) not in EVIDENCE_COMPUTED):
        for jr in judgement_ranges or []:
            if re.fullmatch(jr["param"], pid):
                v = jr.get("by_episode", {}).get(episode, jr.get("values"))
                if v is None:
                    break
                return Rederived(pid, "fallback", tuple(str(x) for x in v), twin, f"rests on {episode} alone: judgement range ({jr['source']})")
        return Rederived(pid, "no_judgement_range", None, twin, f"rests on {episode} alone and no judgement range is recorded: a proposal for the lead")
    return Rederived(pid, "lead", None, twin, f"mixed evidence ({len(ids) - len(keep)} of {len(ids)} cited ids are {episode}'s) under a "
                     f"{_fn(r['function'])} derivation: the lead re-derives it")


# ------------------------------------------------------------------------------------------------------------- the replay

def episode_case(sp: params.Spec, ep_id: str, ep: dict, sample: str, variant: dict | None = None) -> tuple[params.Spec, str]:
    """The episode as a case of the dollar step: one instrument per depth source, the episode's countries, no cascade, the replay's
    weeks, and the spec's headline overrides for the sample (a variant's overrides on top)."""
    if sample not in SAMPLES:
        raise ValueError(f"sample {sample!r}")
    v = variant if variant and sample in variant.get("samples", SAMPLES) else {}
    case = f"BT-{ep_id}"
    ins = {}
    for n, x in enumerate(ep["instruments"]):
        ins[f"bt_{ep_id.lower()}_{n}"] = dict(depth_row=x["depth_row"], inputs=list(x["inputs"]), countries=list(ep["countries"]),
                                              phase_in=1)
    c = dict(sp.cases)
    c["instruments"] = {**sp.cases.get("instruments", {}), **ins}
    c["cases"] = {**sp.cases.get("cases", {}), case: dict(countries=list(ep["countries"]), instruments=list(ins), cascade=0)}
    c["weeks"] = int(v.get("weeks", ep["weeks"]))
    head = dict(sp.cases.get("headline", {}))
    for src in (ep.get("headline_overrides", {}) or {}, v.get("headline_overrides", {}) or {}):
        for k, val in src.get(sample, {}).items():
            head[k] = list(val)
    c["headline"] = head
    return replace(sp, cases=c), case


def _assign(P: Draws, mapping: dict[str, str]) -> Draws:
    return swap(P, mapping) if mapping else P


def _set(P: Draws, values: dict[str, np.ndarray | float]) -> Draws:
    """A copy of P in which each named row reads the given draws (an array of n) or value (a scalar)."""
    X, names, fixed = P.X.copy(), list(P.names), dict(P.fixed)
    extra = []
    for k, v in values.items():
        a = np.asarray(v, dtype=np.float64)
        if k in P.col:
            X[:, P.col[k]] = np.broadcast_to(a, (P.n,))
        elif a.ndim == 0:
            fixed[k] = float(a)
        else:
            fixed.pop(k, None)
            extra.append((k, a))
    if extra:
        X = np.column_stack([X] + [np.broadcast_to(a, (P.n,)) for _, a in extra])
        names += [k for k, _ in extra]
    cen = dict(P.centrals) | {k: float(np.mean(np.asarray(v, dtype=np.float64))) for k, v in values.items() if k not in P.centrals}
    return Draws(names, X, fixed, P.n, cen, P.notes)


VALUE_COLS = ("value_low", "value_central", "value_high")


def v2_substitute(table: pd.DataFrame, ep: dict, sample: str, sources: pd.DataFrame | None = None) -> pd.DataFrame:
    """v2 (D319, D320, rule (ii); independent draws per row, main's 067-reply): each mapped row keeps its own name, so its own random
    stream (common random numbers with v1), and takes the values of its v2 row (method_assign, every sample) or, on the leave-one-out
    sample, of its v2 twin (loo entries with status "v2"). A mapped row missing from the table (a SENSITIVITY ONLY row) is added
    with the source's values. `sources`: where the v2 rows' values are read (default the table)."""
    src_t = table if sources is None else sources
    m = dict(ep.get("method_assign", {}) or {})
    if sample == "loo":
        m.update({x["row"]: x["twin"] for x in ep.get("loo", {}).get("read", []) if x["status"] == "v2"})
    t = table.copy()
    add = []
    for row, src in m.items():
        if src not in src_t.index:
            raise KeyError(f"v2 row {src} is not in the params: register it before phase 2")
        if row in t.index:
            t.loc[row, list(VALUE_COLS)] = [src_t.loc[src, c] for c in VALUE_COLS]
        else:
            r = src_t.loc[src].copy()
            r.name = row
            add.append(r)
    if add:
        t = pd.concat([t, pd.DataFrame(add)])
    return t


def v2_strip(ep: dict) -> dict:
    """The episode as replay_draws runs it once v2_substitute has prepared its draws: no method_assign, no "v2" loo entries."""
    e = dict(ep)
    e.pop("method_assign", None)
    e["loo"] = dict(ep.get("loo", {}), read=[x for x in ep.get("loo", {}).get("read", []) if x["status"] != "v2"])
    return e


def v2_draws(table: pd.DataFrame, ep: dict, sample: str, n: int = 1000, seed: int = 1, synthetic: bool = False) -> tuple[Draws, dict]:
    """(draws, episode to run) for one episode and sample of a v2 spec: the table with its mapped rows substituted, drawn on the same
    streams as v1 (or, synthetic, at the centrals: the builder's structural dry run)."""
    from .draws import central
    t = v2_substitute(table, ep, sample)
    return (central(t) if synthetic else draw(t, n=n, seed=seed)), v2_strip(ep)


def replay_draws(P: Draws, ep: dict, sample: str, variant: dict | None = None) -> Draws:
    """The draws the replay reads: on the leave-one-out sample each LOO row reads its twin's draws (draws.swap; the twins are tied to
    their rows' quantiles, so the replay keeps common random numbers); then the spec's row assignments (e.g. RB3's Nexperia share
    standing in for the China share); then a variant's own operations (beside only): row_assign, scale_rows (a row times the product
    of other rows, draw by draw), fix (rows held at a value). A twin missing from the draws is refused: it must be registered first."""
    v = variant if variant and sample in variant.get("samples", SAMPLES) else {}
    if ep.get("method_assign") or any(x["status"] == "v2" for x in ep.get("loo", {}).get("read", [])):
        raise ValueError("a v2 episode's mapped rows are drawn on their own streams: prepare its draws with v2_draws (v2_strip)")
    m = {}
    if sample == "loo":
        for x in ep.get("loo", {}).get("read", []):
            if x["status"] in ("twin", "family", "fallback", "proposal"):
                if x["twin"] not in P:
                    raise KeyError(f"leave-one-out twin {x['twin']} is not in the params: register it before phase 2")
                m[x["row"]] = x["twin"]
            elif x["status"] not in ("own_depth", "unchanged"):
                raise ValueError(f"LOO row {x['row']} has status {x['status']!r}: the lead must settle it before phase 2")
    P = _assign(P, m)
    ra = dict(ep.get("row_assign", {}) or {}) | dict(v.get("row_assign", {}) or {})
    for src in ra.values():
        if src not in P:
            raise KeyError(f"row {src} is not in the params: register it before phase 2")
    P = _assign(P, ra)
    if v.get("scale_rows"):
        P = _set(P, {t: P[t] * np.prod([P[s] for s in srcs], axis=0) for t, srcs in v["scale_rows"].items()})
    if v.get("fix"):
        P = _set(P, {k: float(x) for k, x in v["fix"].items()})
    return P


def _first_short_week(short: np.ndarray, W: int) -> np.ndarray:
    """The first week (from the cut, 0-based: the weeks elapsed at its start) with a shortfall; W (the replay's length, censored) if
    none."""
    has = short > 0
    return np.where(has.any(axis=1), has.argmax(axis=1), W).astype(np.float64)


def observe(res: dollar.Result, ob: dict, weeks: int | None = None) -> np.ndarray:
    """An observable from the method's output, per draw, in the record's unit (times ob["scale"], default 1).
    - va: the sum of `line` (or `lines`) over the countries' industries (codes, prefixes, or all), cumulative over the replay (a replay
      lasts 52 weeks or less, so year 1's cumulative column holds it all). An industry selection that matches nothing is refused.
    - use_hit / shortfall: the input's use-weighted output hit / its shortfall after the stock, summed over the weeks / 52 (a share of
      one year's use). Need Opts.trace, as do the next three.
    - reroute_level: the mean over the replay's weeks of the rerouting cover r R(w).
    - missing_at: the missing rate (before the stock) at week `week`, the mean over `inputs`.
    - stockout_week: the first week with a shortfall, the earliest over `inputs` (censored at the replay's length).
    - none: the method has no output for it (refused)."""
    kind = ob["kind"]
    scale = float(ob.get("scale", 1.0))
    if kind == "none":
        raise ValueError(f"the method has no output for this observable: {ob.get('why', '')}")
    if kind in ("use_hit", "shortfall"):
        return np.asarray(res.trace[(ob["input"], ob["country"], kind)], dtype=np.float64).sum(axis=1) / 52.0 * scale
    if kind == "reroute_level":
        return np.asarray(res.trace[(ob["input"], ob["country"], "reroute_cover")], dtype=np.float64).mean(axis=1) * scale
    if kind == "missing_at":
        xs = [np.asarray(res.trace[(i, ob["country"], "missing")], dtype=np.float64)[:, int(ob["week"])] for i in ob["inputs"]]
        return np.mean(xs, axis=0) * scale
    if kind == "stockout_week":
        W = int(weeks if weeks is not None else res.trace[(ob["inputs"][0], ob["country"], "shortfall")].shape[1])
        xs = [_first_short_week(np.asarray(res.trace[(i, ob["country"], "shortfall")]), W) for i in ob["inputs"]]
        return np.min(xs, axis=0) * scale
    if kind != "va":
        raise ValueError(f"observable kind {kind!r}")
    col = len(res.years)                      # cumulative to the end of year 1
    lines = ob["lines"] if "lines" in ob else [ob["line"]]
    sel = ob.get("industries", "all")
    out = np.zeros(res.n)
    matched = 0
    for (c, tbl, j, ln), v in res.industry.items():
        if c not in ob["countries"] or ln not in lines or tbl.startswith("capital:"):
            continue
        if sel != "all":
            codes, prefixes = set(sel.get("codes", [])), tuple(sel.get("prefixes", []))
            if not (j in codes or (prefixes and j.startswith(prefixes))):
                continue
        out += v[:, col]
        matched += 1
    if not matched:
        raise ValueError(f"the industry selection {sel!r} matches no industry the replay priced in {ob['countries']}: refused (an empty "
                         "selection would pass a ceiling check on zeros)")
    return out * scale


def structural_run(ep_id: str, ep: dict, P: Draws, sp: params.Spec, method: str, sample: str,
                   exposure: dollar.Exposure | None = None, variant: dict | None = None) -> tuple[dollar.Result, int]:
    """The one code path every replay takes (phase 2) and the builder's dry run takes (build_backtest_spec.dry_reads): the episode's
    case with the sample's and the variant's overrides, the draws after the LOO swap, the row assignments and the variant's operations,
    then dollar.run with the trace on. Returns (result, weeks)."""
    v = variant if variant and sample in variant.get("samples", SAMPLES) else None
    weeks = int((v or {}).get("weeks", ep["weeks"]))
    if weeks > 52:
        raise ValueError("a replay lasts at most 52 weeks (the observable reads year 1's cumulative column)")
    S, case = episode_case(sp, ep_id, ep, sample, v)
    Pr = replay_draws(P, ep, sample, v)
    return dollar.run(case, Pr, S, dollar.Opts(method=method, exposure=exposure, trace=True, weeks=weeks)), weeks


def replay(ep_id: str, ep: dict, P: Draws, sp: params.Spec, method: str, sample: str,
           exposure: dollar.Exposure | None = None, variant: dict | None = None) -> dict[str, np.ndarray]:
    """One replay: {observable name: draws}, and "__read__" (the rows the run read). Without a variant: "bar" (the counted
    observable) and every beside observable of the same run. With a variant (beside, uncounted): {variant name: draws of the
    variant's observable (default the bar's)}."""
    res, weeks = structural_run(ep_id, ep, P, sp, method, sample, exposure, variant)
    if variant is not None:
        return {variant["name"]: observe(res, variant.get("method_output", ep["observable"]["method_output"]), weeks),
                "__read__": res.read}                             # type: ignore[dict-item]
    out = {"bar": observe(res, ep["observable"]["method_output"], weeks)}
    for b in ep.get("beside", []) or []:
        mo = b.get("method_output", {"kind": "none"})
        if mo["kind"] != "none":
            out[b["name"]] = observe(res, mo, weeks)
    out["__read__"] = res.read                                    # type: ignore[assignment]
    return out


def bar_assessment(ep: dict) -> dict:
    o = ep["observable"]
    rec = o["record"]
    return dict(branch=o["branch"], central=rec["central"], low=rec.get("low"), high=rec.get("high"), ceiling=o.get("ceiling"))


def assess_episode(ep_id: str, ep: dict, x: np.ndarray) -> dict:
    return dict(assess_with(x, bar_assessment(ep)), episode=ep_id, label=ep["label"])


def run_episode(ep_id: str, ep: dict, P: Draws, sp: params.Spec, method: str, sample: str,
                exposure: dollar.Exposure | None = None) -> tuple[list[dict], dict[str, np.ndarray], set[str]]:
    """Every result of one episode for one method and sample: the counted bar, each beside observable with its own verdict, and each
    variant (beside, uncounted) against its own assessment (default the bar's). Returns (result rows, draws by name, rows read by
    every run, the variants' included)."""
    got = replay(ep_id, ep, P, sp, method, sample, exposure)
    read = set(got.pop("__read__"))                              # type: ignore[arg-type]
    base = dict(episode=ep_id, method=method, sample=sample, label=ep["label"])
    rows = [dict(assess_episode(ep_id, ep, got["bar"]), **base, observable="bar", counted=True, known_informed=False)]
    for b in ep.get("beside", []) or []:
        if b["name"] in got and b.get("assess"):
            rows.append(dict(assess_with(got[b["name"]], b["assess"]), **base, observable=b["name"], counted=False,
                             known_informed=bool(b.get("known_informed", False))))
    for v in ep.get("variants", []) or []:
        if sample not in v.get("samples", SAMPLES):
            continue
        rv = replay(ep_id, ep, P, sp, method, sample, exposure, variant=v)
        read |= set(rv.pop("__read__"))                          # type: ignore[arg-type]
        x = rv[v["name"]]
        got[v["name"]] = x
        rows.append(dict(assess_with(x, v.get("assess") or bar_assessment(ep)), **base, observable=v["name"], counted=False,
                         known_informed=bool(v.get("known_informed", False))))
    return rows, got, read


# ------------------------------------------------------------------------------------------------------------- the binding

def code_hashes() -> dict[str, str]:
    d = Path(__file__).resolve().parent
    have = sorted(p.name for p in d.glob("*.py"))
    return {f: sha256(d / f) for f in have}


def rows_values_sha(table: pd.DataFrame, names) -> tuple[str, int]:
    """SHA-256 of "name,low,central,high,note-is-sensitivity" over the named rows present in the table (sorted), and their count."""
    lines = []
    for n in sorted(set(names)):
        if n in table.index:
            r = table.loc[n]
            lines.append(f"{n},{r['value_low']},{r['value_central']},{r['value_high']},{str(r['note']).startswith(params.SENS)}")
    return hashlib.sha256("\n".join(lines).encode()).hexdigest(), len(lines)


def names_sha(names) -> str:
    return hashlib.sha256("\n".join(sorted(set(names))).encode()).hexdigest()


class WorkingTree:
    """The files a binding is checked against: the working tree."""

    commit: str | None = None

    def spec_file(self, name: str) -> bytes:
        return (params.SPEC / name).read_bytes()

    def spec_names(self) -> set[str]:
        return set(params.spec_hashes())

    def code(self) -> dict[str, str]:
        return code_hashes()

    def params_table(self) -> pd.DataFrame:
        return params.load(params.PARAMS_DIR)


class AtCommit(WorkingTree):
    """The same files as they are at a git commit (git show <commit>:<path>), e.g. the commit holding a spec's phase-2 results."""

    def __init__(self, commit: str):
        self.commit = commit
        self.rev: str = commit

    def _show(self, rel: str) -> bytes:
        return git_show(self.rev, rel)

    def spec_file(self, name: str) -> bytes:
        return self._show(f"pipeline/retal/spec/{name}")

    def spec_names(self) -> set[str]:
        return {ln.split(maxsplit=1)[1].strip() for ln in self._show("pipeline/retal/spec/SHA256SUMS").decode().splitlines() if ln.strip()}

    def code(self) -> dict[str, str]:
        names = [n.rsplit("/", 1)[-1] for n in git_ls(self.rev, "pipeline/retal/") if n.endswith(".py") and n.count("/") == 2]
        return {f: hashlib.sha256(self._show(f"pipeline/retal/{f}")).hexdigest() for f in sorted(names)}

    def params_table(self) -> pd.DataFrame:
        import tempfile

        from model.core import load_params
        with tempfile.TemporaryDirectory() as tmp:
            for rel in git_ls(self.rev, "params_retal/"):
                if rel.endswith(".csv") and rel.count("/") == 1:
                    (Path(tmp) / rel.split("/", 1)[1]).write_bytes(self._show(rel))
            return load_params(Path(tmp))


def git_show(commit: str, rel: str) -> bytes:
    import subprocess
    return subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout


def git_ls(commit: str, rel: str) -> list[str]:
    import subprocess
    out = subprocess.run(["git", "ls-tree", "--name-only", commit, rel], cwd=ROOT, capture_output=True, check=True).stdout.decode()
    return [x for x in out.splitlines() if x]


def results_commit(manifest_rel: str) -> str | None:
    """The latest commit touching a phase-2 MANIFEST (None if no committed results exist)."""
    import subprocess
    r = subprocess.run(["git", "log", "-1", "--format=%H", "--", manifest_rel], cwd=ROOT, capture_output=True)
    c = r.stdout.decode().strip() if r.returncode == 0 else ""
    return c or None


def manifest_spec_sha(commit: str, manifest_rel: str, spec_name: str) -> str | None:
    for ln in git_show(commit, manifest_rel).decode().splitlines():
        if ln.startswith(spec_name + ","):
            return ln.split(",", 1)[1].strip()
    return None


def check_binding(spec: dict, tree: WorkingTree | None = None, self_name: str = "backtest_episodes.yaml") -> list[str]:
    """The spec's binding against a tree (default the working tree; AtCommit(c) for the files at commit c): the other spec files
    (cases.yaml among them), every pipeline/retal/*.py, and the values of every params_retal row the replays read (the dry run's
    names, the twins and the assigned rows)."""
    tree = tree or WorkingTree()
    b = spec.get("binding") or {}
    bad = []
    want = b.get("spec_files", {})
    for name, h in want.items():
        if hashlib.sha256(tree.spec_file(name)).hexdigest() != h:
            bad.append(f"spec/{name} differs from the binding")
    if set(want) != tree.spec_names() - {self_name}:
        bad.append("the set of spec files differs from the binding")
    code = tree.code()
    if code != b.get("code", {}):
        bad.append("pipeline/retal/*.py differ from the binding: " + ", ".join(sorted(k for k in set(code) | set(b.get("code", {}))
                                                                                if code.get(k) != b.get("code", {}).get(k))))
    p = b.get("params", {})
    got = rows_values_sha(tree.params_table(), p.get("names", []))
    if [got[0], got[1]] != [p.get("values_sha256"), p.get("present")]:
        bad.append("the params_retal rows the replays read differ from the binding")
    if names_sha(p.get("names", [])) != p.get("names_sha256"):
        bad.append("the list of rows read is not the one hashed")
    if p.get("pending"):
        bad.append(f"rows not yet registered: {', '.join(p['pending'])}")
    return bad


def check_results_binding(spec_path: Path, manifest_rel: str, self_name: str) -> tuple[str | None, list[str]]:
    """Once phase-2 results are committed (D318): the frozen spec's SHA-256 must be the one the MANIFEST records at the latest commit
    touching it, the spec must be byte-identical at that commit, and its binding must hold against the files at that commit (not the
    working tree). Returns (commit or None if no results exist, problems)."""
    c = results_commit(manifest_rel)
    if c is None:
        return None, []
    bad = []
    have = sha256(spec_path)
    m = manifest_spec_sha(c, manifest_rel, self_name)
    if m != have:
        bad.append(f"the results MANIFEST at {c[:8]} records {self_name} as {m}, the frozen spec is {have}")
    try:
        at = hashlib.sha256(git_show(c, f"pipeline/retal/spec/{self_name}")).hexdigest()
    except Exception:  # noqa: BLE001
        at = None
    if at != have:
        bad.append(f"{self_name} at {c[:8]} is not the frozen spec")
    spec = yaml.safe_load(spec_path.read_text())
    bad += [f"at {c[:8]}: {x}" for x in check_binding(spec, AtCommit(c), self_name)]
    return c, bad


# ------------------------------------------------------------------------------------------------------------- phase 2

def phase2(out: Path, params_dir: Path | None = None, n: int = 1000, seed: int = 1, version: Version | None = None) -> dict:
    """The replays and the verdict on the real rows. Refuses unless the version's spec is frozen (v1: D315/D316; v2: D322), the records
    and the binding match, the builder reproduces the spec byte for byte, every twin is registered at the spec's values, and the
    params are params_retal/."""
    import importlib
    ver = version or V1
    spec_sha = require_frozen(ver.spec_file, DEVIATIONS, ver.freeze_id)
    spec = load_spec(ver.spec_file)
    bad = check_cited(spec, records())
    if params_dir is not None and Path(params_dir).resolve() != params.PARAMS_DIR.resolve():
        bad.append("phase 2 reads params_retal/ only")
    if params.default_dir() != params.PARAMS_DIR:
        bad.append("params_retal/ is not registered")
    bad += check_binding(spec, None, ver.spec_file.name)
    mod = importlib.import_module(ver.builder)
    if not bad and mod.render(mod.build()) != ver.spec_file.read_text():
        bad.append(f"the builder does not reproduce {ver.spec_file.name} byte for byte")
    full = params.load(params.PARAMS_DIR)
    for ep_id in EPISODES:
        for x in loo_rows(spec, ep_id):
            if x.get("twin") and x.get("values") and x["status"] != "unchanged":
                if x["twin"] not in full.index:
                    bad.append(f"twin {x['twin']} is not registered")
                elif [_num(full.loc[x["twin"], c]) for c in ("value_low", "value_central", "value_high")] != [_num(v) for v in x["values"]]:
                    bad.append(f"twin {x['twin']}'s registered values differ from the spec's")
    if bad:
        raise PermissionError("refused: " + "; ".join(bad[:8]))
    sp = params.spec()
    allowed = set().union(*mod.read_sets(spec).values())
    v2 = any(spec["episodes"][e].get("method_assign") for e in EPISODES)
    P = None if v2 else draw(params.headline_table(full), n=n, seed=seed)
    rows, draws_rows, read = [], [], set()
    prepared = {(e, s): v2_draws(params.headline_table(full), spec["episodes"][e], s, n, seed) for e in EPISODES for s in SAMPLES} \
        if v2 else {}
    for method in dollar.METHODS:
        for sample in SAMPLES:
            for ep_id in EPISODES:
                Pe, ep = prepared[(ep_id, sample)] if v2 else (P, spec["episodes"][ep_id])
                assert Pe is not None
                r, got, rd = run_episode(ep_id, ep, Pe, sp, method, sample)
                rows += r
                read |= rd
                draws_rows += [(method, sample, ep_id, nm, x) for nm, x in got.items()]
    extra = read - allowed
    if extra:
        raise RuntimeError(f"phase 2 read rows the dry run did not list: {sorted(extra)[:5]}")
    counted = [r for r in rows if r["counted"]]
    verdict = {(m, s): build_passes([r for r in counted if r["method"] == m and r["sample"] == s]) for m in dollar.METHODS for s in SAMPLES}
    rule = kint_rule([r for r in counted if r["method"] == "registered" and r["sample"] == "loo"],
                     [r for r in counted if r["method"] == "kint" and r["sample"] == "loo"])
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False)
    files["backtest_results.csv"] = buf.getvalue().encode()
    buf = io.StringIO()
    pd.DataFrame([dict(method=m, sample=s, **v, role="test" if s == "loo" else "fit check only") for (m, s), v in verdict.items()]
                 ).to_csv(buf, index=False)
    files["backtest_verdict.csv"] = buf.getvalue().encode()
    files["backtest_kint_rule.json"] = (json.dumps(dict(rule, spec_sha256=spec_sha), indent=1) + "\n").encode()
    D = pd.DataFrame([dict(method=m, sample=s, episode=e, observable=nm, draw=k, value=float(v))
                      for m, s, e, nm, x in draws_rows for k, v in enumerate(x)])
    pb = io.BytesIO()
    D.to_parquet(pb, index=False)
    files["backtest_draws.parquet"] = pb.getvalue()
    man = ["file,sha256"]
    for name, b in sorted(files.items()):
        (out / name).write_bytes(b)
        man.append(f"{name},{hashlib.sha256(b).hexdigest()}")
    man.append(f"{ver.spec_file.name},{spec_sha}")
    (out / "MANIFEST.csv").write_text("\n".join(man) + "\n")
    return rule


# ------------------------------------------------------------------------------------------------------------- phase 1 tools

def loo_rows(spec: dict, ep_id: str) -> list[dict]:
    return list(spec["episodes"][ep_id].get("loo", {}).get("read", []))


def write_loo(spec: dict, out: Path) -> list[Path]:
    """Per-episode override tables (params format: the twin rows with their frozen values) for the leave-one-out replays."""
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for ep_id in EPISODES:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["param", "block", "value_low", "value_central", "value_high", "unit", "placeholder", "ledger_id", "note"])
        for x in loo_rows(spec, ep_id):
            if x.get("values") and x.get("twin"):
                lo, c, hi = x["values"]
                w.writerow([x["twin"], "retal_backtest", lo, c, hi, "", "n", "", f"LOO {ep_id} for {x['row']} ({x['status']})"])
        p = out / f"loo_{ep_id.lower()}.csv"
        p.write_text(buf.getvalue())
        paths.append(p)
    return paths


@lru_cache(maxsize=1)
def _spec_listed() -> bool:
    return "backtest_episodes.yaml" in params.spec_hashes()


def check_spec() -> list[str]:
    bad = []
    if not _spec_listed():
        bad.append("backtest_episodes.yaml is not in spec/SHA256SUMS")
    elif params.spec_hashes()["backtest_episodes.yaml"] != sha256(SPEC_FILE):
        bad.append("backtest_episodes.yaml does not match its SHA-256 in spec/SHA256SUMS")
    spec = load_spec()
    if spec["records"]["sha256"] != RECORDS_SHA:
        bad.append("the spec cites another records file hash")
    bad += check_cited(spec, records())
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--phase2", action="store_true", help="run the replays and the verdict (refused unless frozen by D315)")
    ap.add_argument("--out", default="validation/results/retal_backtest")
    ap.add_argument("--params", default=None)
    ap.add_argument("--check-spec", action="store_true")
    ap.add_argument("--check-binding", action="store_true", help="the spec's binding (spec files, code, params rows read)")
    ap.add_argument("--loo-report", action="store_true")
    ap.add_argument("--version", choices=sorted(VERSIONS), default="v1", help="v1 (frozen D315/D316) or v2 (D319-D321, frozen by D322)")
    ap.add_argument("--write-loo", default=None, metavar="DIR")
    a = ap.parse_args(argv)
    if a.phase2:
        try:
            rule = phase2(Path(a.out), Path(a.params) if a.params else None, version=VERSIONS[a.version])
        except PermissionError as e:
            print(e)
            return 3
        print(f"backtests: headline {rule['headline']} ({rule['reason']})")
        return 0
    ver = VERSIONS[a.version]
    if a.check_binding:
        bad = check_binding(load_spec(ver.spec_file), None, ver.spec_file.name)
        print("binding: OK" if not bad else "binding: " + "; ".join(bad))
        return 1 if bad else 0
    if a.check_spec:
        bad = check_spec()
        print("spec: OK" if not bad else "spec: " + "; ".join(bad))
        return 1 if bad else 0
    spec = load_spec(ver.spec_file)
    if a.loo_report:
        for ep_id in EPISODES:
            print(ep_id)
            for x in loo_rows(spec, ep_id):
                print(f"  {x['row']:40s} {x['status']:20s} {x.get('twin') or '':45s} {x.get('values')}")
        return 0
    if a.write_loo:
        for p in write_loo(spec, Path(a.write_loo)):
            print(p)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
