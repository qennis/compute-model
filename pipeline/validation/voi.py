"""Value of information: decision-based EVPPI, with the sampler's own machinery set apart, groups of parameters for interactions,
and the rankings built on it.

The share of the headline's variance a parameter would explain if known (a first-order sensitivity index) is pipeline.validation.evppi
(`variance_share`). This module adds a decision:

1. **Decisions and losses** (analysis_plan/analysis_plan.yaml, `decisions`; D139):
   - *claim assertion*: state that the bill delays China's AI compute relative to the West's by more than X months at q quarters after
     the cut, for each of the plan's reported pairs and thresholds. Asserting a false claim costs `false_assertion`, withholding a true
     one costs `missed_assertion`; with 9 and 1 a claim is worth asserting at a probability of 0.9 (the robustness rule's
     robust_share). EVPPI = E[min(9 (1 - p(x)), p(x))] against min(9 (1 - p), p), with p(x) = P(claim | parameter = x).
   - *policy choice*: S. 4281 as written against no bill (relative delay 0): enact if the expected relative delay exceeds c months.
     EVPPI = E[max(E[Y | x] - c, 0)] - max(E[Y] - c, 0), in months.
   Each EVPPI is also given as a share of the decision's EVPI, so decisions in different units sit side by side; an estimate above
   EVPI (regression noise) is capped at it. The ranking takes two compound decisions: the claim assertions (losses summed) and the
   policy choice (months summed over the pairs). A parameter's score is the mean over the two of the share of the compound EVPI it
   would remove, each counted only above its own permutation noise floor. (An equal-weight mean over single decisions is dominated by
   decisions with almost nothing at stake.)
2. **Estimators** (Strong, Oakley and Brennan 2014): E[Y | x] and P(claim | x) by penalised cubic splines on the one parameter,
   cross-fitted over 5 folds; a group's by additive splines over its members, with gradient boosting as a check on interactions; a
   noise floor from the same estimator on 40 permutations of the parameter.
3. **Learnable and structural**: a parameter is learnable when it is a fact about the world. The copula machinery (sample.*.factor,
   sample.*.corr), the event draws (fold.u, ...: chance) and scenario definitions are not: their value is reported apart
   (voi_structural.csv), and each copula group's signal is shared out among its members in proportion to their own scores. Rankings
   (the gap list, interview targets, open questions, elicitation targets) use only learnable quantities.
4. **Groups**: the main blocks (BLOCKS) and every copula group's members (voi_groups.csv; the gap list, pipeline.reports.gap_list,
   sets the blocks against the sum of their members' Sobol total-order indices).
5. **A copula group's common factor held fixed** (D186; plan decisions.conditional_on_factor): a member's own EVPPI includes the
   factor's signal. For the groups the plan names, a member is ranked on its conditional EVPPI: the value of learning the member and
   the group's shared component together, less the value of the shared component alone. The shared component is what every member
   receives from the copula (model.core.couple: sqrt(corr) x the factor's normal score), with the correlation beside it. Both values
   come from the same cross-fitted additive splines; the difference is capped at EVPI less the shared component's value and counted
   above its own floor (40 permutations of a member, the shared component kept). The shared component's value is reported as
   structural (voi_conditional.csv, voi_structural.csv); the blocks are also valued with the factor held fixed
   (voi_groups_conditional.csv). `--ranking unconditional` ranks every parameter on its own EVPPI.
6. **Rows no decision depends on** (FIX-047; D201): a parameter no decision pair reads in the run's draws, or whose move to its
   farther bound changes no decision output (pipeline.validation.reads), has a value of information of exactly zero. It scores zero
   in the ranking, the groups' attribution and the ranked lists; worth_learning.csv marks it (moves_decisions False).
7. **Tied rows** (D228): a row drawn at another row's quantile (model.core.tied_rows; e.g. retal.TC.depth.metals and .ree at
   retal.TC.depth's under model.tc_depth_draw comonotonic) is one uncertainty with that anchor. The anchor's EVPPI already conditions
   on the whole group, so the tied rows score zero in the ranking, the groups' attribution and the ranked lists, with the anchor named
   (tied_to); their own estimates stay in voi_decisions.csv.
8. **Unread rows**: a row the run's config draws but does not read (model.core.unread_rows, e.g. etch.M0_rel under
   model.import_rate own) scores zero like a tied row, with why in a column `unread` (voi_decisions.csv, worth_learning.csv); its own
   estimates are kept. voi_conditional.csv's member rows carry the same marks (FIX-076: moves_decisions, unread, and `counted`, the
   share of EVPI above the member's own floor on a read, decision-moving, untied row, else 0); a list read from that file ranks on
   `counted`, never on the raw evppi.
9. **Decisions with nothing at stake**: where a decision's EVPI is exactly +0.0 (a claim every draw makes or none does; a policy
   choice no draw disagrees with), every capped EVPPI estimate of it is +0.0 whatever the fit gives (zero_evpi), so its fits are
   skipped and +0.0 written.
10. **Shards**: every fit of the compute stage is an independent task (fit_tasks). `--stage compute --shard i/K` computes the i-th of
   K deterministic parts (partition) in one process into build/voi_shards/shard_<i>_of_<K>.pkl; `--stage compute --from-shards K`
   then writes every output from the K parts, fitting nothing, the same bytes as without shards (one thread for the linear algebra,
   each task seeded by itself). The pipeline runs the K parts as K one-core jobs.

Data: the per-draw outputs of a run (default: the canonical run, pipeline.runs.roles), lead slice (p central, defect-limited).
Usage: python -m pipeline.validation.voi [--run runs/<id>] [--ranking plan|unconditional] [--no-effect build/no_effect.json]
       (writes validation/results/voi_*.csv and worth_learning.csv)
       python -m pipeline.validation.voi --stage compute --shard 1/4 (... 4/4), then --stage compute --from-shards 4
For results identical from run to run, give the linear algebra one thread (OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1).
"""
from __future__ import annotations

import argparse
import contextlib
import fnmatch
import hashlib
import os
import re
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import norm as NORMAL
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer

from model import ties
from pipeline.runs.roles import current

from .evppi import ALPHAS, SLICE, _cv_predict, spline_model

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"
OUT = RESULTS                  # where the outputs go (--out)
RANK_INPUTS = ROOT / "build" / "voi_rank_inputs.pkl"      # --stage compute -> --stage rank
SHARDS = ROOT / "build" / "voi_shards"                    # --shard i/K -> --from-shards K (--shards-dir)
PLAN = ROOT / "analysis_plan" / "analysis_plan.yaml"
TIE_TOL = ties.tol(yaml.safe_load(open(ROOT / "configs" / "toy.yaml")))   # FIX-025: a claim's months compared with the model's tie tolerance
EVENT = re.compile(r"(^|\.)(u|\w+_u)$")
PERMUTATIONS = 40
CHANNELS = "channels: reallocation (realloc.*)"     # a sub-group of the reallocation block
BLOCKS = [  # name, parameter-name patterns (first match wins): the main blocks
    ("scanner service", ["svc.scanner*", "service.scanner.*", "curve.*", "service.local_*", "litho.*"]),
    ("reallocation", ["realloc.*", "idle.*", "fleet.*"]),
    ("chip stock", ["conv.*"]),
    ("non-fab compute", ["nonfab.*"]),
    ("fold", ["fold.*", "allyfold.*", "concession.*"]),
    ("HBM back end", ["hbm*", "svc.tsv.*", "svc.bond.*", "svc.hbm_other.*", "service.hbm.*", "mem.*"]),
    ("allies (leakage, certification)", ["ally.*", "scenario.*"]),
    ("process tools (etch, track)", ["etch.*", "track.*", "svc.etch.*", "service.etch.*"]),
    ("West", ["west.*", "node.*", "retal.*"]),
]


def decisions() -> dict:
    return yaml.safe_load(PLAN.read_text())["decisions"]


def kind(name: str) -> str:
    """learnable (a fact about the world) | structural (the sampler's copula machinery) | aleatory (an event draw)."""
    if name.startswith("sample."):
        return "structural"
    if EVENT.search(name):
        return "aleatory"
    return "learnable"


def block_of(name: str) -> str:
    for b, pats in BLOCKS:
        if any(fnmatch.fnmatchcase(name, p) for p in pats):
            return b
    return "other"


def _expected_loss(p: np.ndarray, fa: float, ma: float) -> np.ndarray:
    """Expected loss of the best call at probability p: assert (loss fa x (1 - p)) or withhold (loss ma x p)."""
    return np.minimum(fa * (1 - p), ma * p)


def evppi_claim(x: np.ndarray, ind: np.ndarray, fa: float, ma: float) -> float:
    p = np.clip(_cv_predict(x.reshape(len(x), -1), ind.astype(float), lambda: spline_model(1)), 0, 1)
    return float(max(_expected_loss(np.array([ind.mean()]), fa, ma)[0] - np.mean(_expected_loss(p, fa, ma)), 0.0))


def evppi_policy(x: np.ndarray, y: np.ndarray, c: float) -> float:
    g = _cv_predict(x.reshape(len(x), -1), y, lambda: spline_model(1))
    return float(max(np.mean(np.maximum(g - c, 0.0)) - max(float(np.mean(y)) - c, 0.0), 0.0))


def evpi(d: dict, y: np.ndarray) -> float:
    if d["kind"] == "claim":
        return float(_expected_loss(np.array([ties.gt(y, d["months"], TIE_TOL).mean()]), d["fa"], d["ma"])[0])
    return float(np.mean(np.maximum(y - d["c"], 0.0)) - max(float(np.mean(y)) - d["c"], 0.0))


def zero_evpi(d: dict, y: np.ndarray) -> bool:
    """Whether every capped EVPPI estimate of decision d on y is +0.0 whatever its fit gives, so the fit can be skipped.
    When d's EVPI is exactly +0.0, each estimate v (value, one) is +0.0 or positive, and every use caps it at EVPI (min, np.minimum;
    conditional_value at max(EVPI - vz, 0)), giving +0.0. A claim: EVPI +0.0 means P(claim) is 0 or 1, the expected loss of the call
    now is +0.0, and v = max(0.0 - mean loss, 0.0) with the mean loss >= 0 or -0.0: +0.0. A policy choice: v = max(A - B, 0.0),
    A = mean(max(g - c, 0)) over the fitted g, B = max(mean(y) - c, 0); v is -0.0 only if A is -0.0 (every g - c = -0.0, possible
    only with c = 0) and B is +0.0, so a policy decision qualifies when c != 0 or mean(y) > c. (The fits' outputs are finite.)"""
    e = evpi(d, y)
    if e != 0 or np.signbit(e):
        return False
    if d["kind"] == "claim":
        return d["fa"] > 0 and d["ma"] > 0
    return d["c"] != 0 or float(np.mean(y)) - d["c"] > 0


def zero_decisions(decs: list[dict], Y: dict) -> set[str]:
    """The decisions whose fits zero_evpi lets us skip."""
    return {d["name"] for d in decs if zero_evpi(d, Y[d["allied"], d["retaliation"], d["q"]])}


def one(d: dict, x: np.ndarray, y: np.ndarray) -> float:
    return evppi_claim(x, ties.gt(y, d["months"], TIE_TOL), d["fa"], d["ma"]) if d["kind"] == "claim" else evppi_policy(x, y, d["c"])


def value(d: dict, X: np.ndarray, y: np.ndarray, fit=None) -> float:
    """EVPPI of the columns of X for decision d (cross-fitted regression; additive splines by default, as for one parameter)."""
    X = X.reshape(len(X), -1)
    fit = fit or (lambda: spline_model(X.shape[1]))
    if d["kind"] == "claim":
        p = np.clip(_cv_predict(X, ties.gt(y, d["months"], TIE_TOL).astype(float), fit), 0, 1)
        return float(max(_expected_loss(np.array([ties.gt(y, d["months"], TIE_TOL).mean()]), d["fa"], d["ma"])[0] - np.mean(_expected_loss(p, d["fa"], d["ma"])), 0.0))
    g = _cv_predict(X, y, fit)
    return float(max(np.mean(np.maximum(g - d["c"], 0.0)) - max(float(np.mean(y)) - d["c"], 0.0), 0.0))


def group_fit(model: str):
    return (lambda: make_pipeline(SplineTransformer(n_knots=4, degree=3, include_bias=False), RidgeCV(alphas=ALPHAS))) if model == "additive" else \
           (lambda: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, random_state=1))


def group_value(d: dict, X: np.ndarray, y: np.ndarray, model: str) -> float:
    return value(d, X, y, group_fit(model))


def shared_component(factor: np.ndarray, corr: np.ndarray) -> np.ndarray:
    """A copula group's shared component as its members receive it (model.core.couple: sqrt(corr) x the factor's normal score), with
    the correlation beside it: given both, the members are drawn independently of one another. Two columns."""
    g = NORMAL.ppf(np.clip(factor, 1e-9, 1 - 1e-9))
    return np.c_[np.sqrt(corr) * g, corr]


def conditional_value(d: dict, X: np.ndarray, Z: np.ndarray, y: np.ndarray, vz: float, evpi_d: float, fit=None) -> float:
    """The value of learning X once Z is known (conditional EVPPI): EVPPI(X, Z) - EVPPI(Z), both by the same cross-fitted regression,
    floored at 0 and capped at EVPI - EVPPI(Z) (vz: EVPPI(Z), already capped at EVPI)."""
    joint = value(d, np.c_[X.reshape(len(X), -1), Z], y, fit)
    return float(min(max(joint - vz, 0.0), max(evpi_d - vz, 0.0)))


def decision_list(spec: dict) -> list[dict]:
    out = []
    ca, pc = spec["claim_assertion"], spec["policy_choice"]
    for a, r in ca["pairs"]:
        for q in ca["quarters"]:
            for m in ca["thresholds_months"]:
                out.append(dict(kind="claim", allied=a, retaliation=r, q=q, months=m, fa=ca["loss"]["false_assertion"], ma=ca["loss"]["missed_assertion"],
                                name=f"assert 'relative delay > {m} months at {q}q' ({a}, {r})"))
    for a, r in pc["pairs"]:
        for q in pc["quarters"]:
            for c in pc["c_months"]:
                out.append(dict(kind="policy", allied=a, retaliation=r, q=q, c=c, name=f"enact S. 4281 if E[relative delay at {q}q] > {c} months ({a}, {r})"))
    return out


_D: dict = {}
WORKERS = 8


def _group_task(task: tuple) -> float:
    name, ms, j, model, perm = task
    P, Y, decs = _D["P"], _D["Y"], _D["decs"]
    X = P[ms].to_numpy()
    if perm:
        X = X[_perm_rng(name).permutation(len(X))]
    d = decs[j]
    if d["name"] in _D["zero"]:
        return 0.0
    return group_value(d, X, Y[d["allied"], d["retaliation"], d["q"]], model)


def _perm_rng(name: str) -> np.random.Generator:
    """A stable seed from the name (hash() of a string changes with the process's hash seed; FIX-033)."""
    return np.random.default_rng(zlib.crc32(name.encode()))


def _init(P: pd.DataFrame, Y: dict, decs: list[dict], cond: dict | None = None) -> None:
    _D.update(P=P, Y=Y, decs=decs, cond=cond or {}, zero=zero_decisions(decs, Y))


def _cv(d: dict, *args) -> float:
    """conditional_value(d, *args), +0.0 without the fit for a decision zero_evpi names (its capped value whatever the fit)."""
    return 0.0 if d["name"] in _D["zero"] else conditional_value(d, *args)


def _one(d: dict, x: np.ndarray, y: np.ndarray) -> float:
    """one(d, x, y), +0.0 without the fit for a decision zero_evpi names (every use caps it at that decision's EVPI, +0.0)."""
    return 0.0 if d["name"] in _D["zero"] else one(d, x, y)


def _y(d: dict) -> np.ndarray:
    return _D["Y"][d["allied"], d["retaliation"], d["q"]]


def _cond_row(task: tuple) -> list[dict]:
    """A member's conditional EVPPI for every decision, its group's shared component held fixed."""
    g, name = task
    c = _D["cond"][g]
    x = _D["P"][name].to_numpy()
    return [dict(copula_group=g, param=name, decision=d["name"], evppi=_cv(d, x, c["Z"], _y(d), c["vz"][d["name"]], c["evpi"][d["name"]]))
            for d in _D["decs"]]


def _cond_floor(task: tuple) -> list[float]:
    """The conditional estimator on a permuted member (its link to the outcome broken, the shared component kept): the noise floor."""
    g, i = task
    c = _D["cond"][g]
    x = np.random.default_rng(2000 + i).permutation(_D["P"][c["members"][0]].to_numpy())
    return [_cv(d, x, c["Z"], _y(d), c["vz"][d["name"]], c["evpi"][d["name"]]) for d in _D["decs"]]


def _cond_group_task(task: tuple) -> float:
    """A block's value with a copula group's shared component held fixed (additive splines, as the blocks' own); perm: the block's rows
    permuted together, the shared component kept (the floor)."""
    name, ms, g, j, perm = task
    c = _D["cond"][g]
    X = _D["P"][ms].to_numpy()
    if perm:
        X = X[_perm_rng(name).permutation(len(X))]
    d = _D["decs"][j]
    return _cv(d, X, c["Z"], _y(d), c["vz_add"][d["name"]], c["evpi"][d["name"]], group_fit("additive"))


_PRE: dict | None = None      # --from-shards: every fit task's result, by _key (None: fit them here)


def _key(fn, task) -> tuple[str, str]:
    """A fit task's name: its function and the task's repr (str, int, bool and lists of str only: the same from process to process)."""
    return (fn if isinstance(fn, str) else fn.__name__, repr(task))


@contextlib.contextmanager
def _pool(initargs: tuple):
    """The worker pool for _pmap; none when the results come from the shards (--from-shards)."""
    if _PRE is not None:
        yield None
        return
    with ProcessPoolExecutor(WORKERS, initializer=_init, initargs=initargs) as ex:
        yield ex


def _pmap(ex, fn, tasks, chunksize: int = 1) -> list:
    """[fn(t) for t in tasks]: in the pool ex, or from the shards' results (ex None, --from-shards)."""
    if ex is None:
        assert _PRE is not None
        return [_PRE[_key(fn, t)] for t in tasks]
    return list(ex.map(fn, tasks, chunksize=chunksize))


def _longest_first(fn, tasks: list, cost, initargs: tuple) -> list:
    """[fn(t) for t in tasks] in the pool, the costliest tasks submitted first (so none is left running alone at the end), the
    results in the tasks' order. Each task is the same computation wherever it runs (one thread for the linear algebra)."""
    if _PRE is not None:
        return _pmap(None, fn, tasks)
    order = sorted(range(len(tasks)), key=lambda i: -cost(tasks[i]))
    with ProcessPoolExecutor(WORKERS, initializer=_init, initargs=initargs) as ex:
        done = list(ex.map(fn, [tasks[i] for i in order]))
    out: list = [None] * len(tasks)
    for i, v in zip(order, done):
        out[i] = v
    return out


def _param_row(name: str) -> list[dict]:
    P, Y, decs = _D["P"], _D["Y"], _D["decs"]
    x = P[name].to_numpy()
    return [dict(param=name, decision=d["name"], evppi=_one(d, x, Y[d["allied"], d["retaliation"], d["q"]])) for d in decs]


def _floor(i: int) -> list[float]:
    P, Y, decs = _D["P"], _D["Y"], _D["decs"]
    rng = np.random.default_rng(1000 + i)
    x = rng.permutation(P[P.columns[0]].to_numpy())
    return [_one(d, x, Y[d["allied"], d["retaliation"], d["q"]]) for d in decs]


COMPOUND = {"claims": "claim", "policy": "policy"}


def compound(R: pd.DataFrame, decs: list[dict], EVPI: dict, value: str) -> pd.DataFrame:
    """Per row key (all columns of R but decision and values), each compound decision's EVPPI (capped values summed over its single
    decisions) as a share of its EVPI (summed likewise)."""
    kinds = {d["name"]: d["kind"] for d in decs}
    R = R.assign(kind_d=R.decision.map(kinds))
    out = []
    for c, k in COMPOUND.items():
        tot = sum(EVPI[d["name"]] for d in decs if d["kind"] == k)
        s = R[R.kind_d == k].groupby([x for x in R.columns if x not in ("decision", value, "kind_d", "share_of_evpi", "evpi")], sort=False)[value].sum()
        out.append(pd.DataFrame(dict(compound=c, evppi=s, evpi=tot, share=s / tot if tot > 0 else 0.0)).reset_index())
    return pd.concat(out, ignore_index=True)


def _shared_floor(task: tuple) -> list[float]:
    """The shared component's own value with its rows permuted (their link to the outcome broken): its noise floor."""
    g, i = task
    c = _D["cond"][g]
    Z = c["Z"][np.random.default_rng(3000 + i).permutation(len(c["Z"]))]
    return [0.0 if d["name"] in _D["zero"] else min(value(d, Z, _y(d)), c["evpi"][d["name"]]) for d in _D["decs"]]


def compound_score(R: pd.DataFrame, decs: list[dict], EVPI: dict, cfloor: dict) -> pd.DataFrame:
    """The ranking measure (plan: decisions.ranking) per row key of R: each compound decision's share of its EVPI, counted only above
    its permutation noise floor (cfloor: compound -> floor)."""
    C = compound(R, decs, EVPI, "evppi")
    C["noise_floor_95"] = C.compound.map(cfloor)
    C["above_noise"] = C.evppi > C.noise_floor_95
    C["counted"] = np.where(C.above_noise, C.share, 0.0)
    return C


def compound_floor(floors: np.ndarray, decs: list[dict]) -> dict:
    """95th percentile, over the permutations (rows), of the floors summed over each compound decision's single decisions."""
    return {c: float(np.quantile(floors[:, [j for j, d in enumerate(decs) if d["kind"] == k]].sum(axis=1), 0.95)) for c, k in COMPOUND.items()}


def setup_conditional(P: pd.DataFrame, Y: dict, decs: list[dict], EVPI: dict, names: list[str], common: dict, members: dict) -> dict:
    """For each copula group to hold fixed: its members among the drawn parameters, its shared component Z, and Z's own value per
    decision (by the per-parameter estimator, vz, and by the blocks' additive one, vz_add), capped at EVPI."""
    out = {}
    for g in names:
        spec = common[g]
        ms = [p for p, (gg, _) in members.items() if gg == g and p in P.columns]
        if not ms or spec.get("factor") not in P.columns or spec.get("corr") not in P.columns:
            continue
        Z = shared_component(P[spec["factor"]].to_numpy(), P[spec["corr"]].to_numpy())
        ys = {d["name"]: Y[d["allied"], d["retaliation"], d["q"]] for d in decs}
        zero = zero_decisions(decs, Y)                  # +0.0 without the fit (the capped value whatever the fit)
        out[g] = dict(members=ms, Z=Z, evpi={d["name"]: EVPI[d["name"]] for d in decs},
                      vz={d["name"]: 0.0 if d["name"] in zero else min(value(d, Z, ys[d["name"]]), EVPI[d["name"]]) for d in decs},
                      vz_add={d["name"]: 0.0 if d["name"] in zero else min(value(d, Z, ys[d["name"]], group_fit("additive")), EVPI[d["name"]])
                              for d in decs})
    return out


def conditional(P: pd.DataFrame, Y: dict, decs: list[dict], EVPI: dict, cond: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Every member of each held-fixed group on its conditional EVPPI (per decision: R; per compound decision, against its own
    floor: C), and the shared component's own value (S: per compound decision, against its floor)."""
    if not cond:
        return pd.DataFrame(columns=["copula_group", "param", "decision", "evppi", "share_of_evpi", "above_noise"]), pd.DataFrame(), pd.DataFrame()
    tasks = cond_row_tasks(cond)
    with _pool((P, Y, decs, cond)) as ex:
        rows = [r for rs in _pmap(ex, _cond_row, tasks, chunksize=4) for r in rs]
        floors = {g: np.array(_pmap(ex, _cond_floor, [(g, i) for i in range(PERMUTATIONS)])) for g in cond}
        sfloors = {g: np.array(_pmap(ex, _shared_floor, [(g, i) for i in range(PERMUTATIONS)])) for g in cond}
    R = pd.DataFrame(rows)
    R["evpi"] = R.decision.map(EVPI)
    R["factor_evppi"] = [cond[g]["vz"][d] for g, d in zip(R.copula_group, R.decision)]
    R["share_of_evpi"] = np.where(R.evpi > 0, R.evppi / R.evpi.where(R.evpi > 0, 1), 0.0)
    j = {d["name"]: i for i, d in enumerate(decs)}
    R["noise_floor_95"] = [float(np.quantile(floors[g][:, j[d]], 0.95)) for g, d in zip(R.copula_group, R.decision)]
    R["above_noise"] = R.evppi > R.noise_floor_95
    C = pd.concat([compound_score(R[R.copula_group == g][["copula_group", "param", "decision", "evppi", "evpi", "share_of_evpi"]], decs, EVPI,
                                  compound_floor(floors[g], decs)) for g in cond], ignore_index=True)
    S = []
    for g, c in cond.items():
        sr = pd.DataFrame(dict(copula_group=g, param=f"sample.{g} (shared component)", decision=list(c["vz"]), evppi=list(c["vz"].values())))
        sr["evpi"] = sr.decision.map(EVPI)
        sr["share_of_evpi"] = np.where(sr.evpi > 0, sr.evppi / sr.evpi.where(sr.evpi > 0, 1), 0.0)
        S.append(compound_score(sr, decs, EVPI, compound_floor(sfloors[g], decs)))
    return R, C, pd.concat(S, ignore_index=True)


def group_sets(P: pd.DataFrame, members: dict) -> dict[str, list[str]]:
    """The parameter groups valued together: the main blocks of learnable parameters, each copula group's members, the reallocation
    channels."""
    sets: dict[str, list[str]] = {}
    for p in P.columns:
        if kind(p) == "learnable":
            sets.setdefault(f"block: {block_of(p)}", []).append(p)
    for p, (g, _) in members.items():
        if p in P.columns:
            sets.setdefault(f"copula group: {g} (members)", []).append(p)
    # the reallocation channels alone (realloc.*), without the fleet split and the idle pools of their block
    ch = [p for p in P.columns if p.startswith("realloc.") and kind(p) == "learnable"]
    if ch:
        sets[CHANNELS] = ch
    return sets


def group_tasks(sets: dict, decs: list[dict]) -> list[tuple]:
    """groups()'s fits: per group, decision, model, and the group's value or its floor (perm)."""
    return [(name, ms, j, model, perm) for name, ms in sets.items() for j in range(len(decs)) for model in ("additive", "boosting")
            for perm in (False, True)]


def cond_group_tasks(sets: dict, cond: dict, decs: list[dict]) -> list[tuple]:
    """conditional_groups()'s fits: per held-fixed group, main block (and the channels), decision, value or floor."""
    blocks = {n: ms for n, ms in sets.items() if n.startswith("block: ") or n == CHANNELS}
    return [(name, ms, g, j, perm) for g in cond for name, ms in blocks.items() for j in range(len(decs)) for perm in (False, True)]


def cond_row_tasks(cond: dict) -> list[tuple]:
    return [(g, p) for g, c in cond.items() for p in c["members"]]


def fit_tasks(P: pd.DataFrame, decs: list[dict], cond: dict, members: dict) -> list[tuple[str, object]]:
    """Every fit of the compute stage, as (function name, task), in the order the stage asks for them: per parameter, the floors, the
    conditional values, their floors and the shared components' floors, the groups, the groups with a factor held fixed. Each is
    independent of the others (the shards' unit)."""
    perms = range(PERMUTATIONS)
    sets = group_sets(P, members)
    return ([("_param_row", p) for p in P.columns] + [("_floor", i) for i in perms]
            + [("_cond_row", t) for t in cond_row_tasks(cond)]
            + [("_cond_floor", (g, i)) for g in cond for i in perms] + [("_shared_floor", (g, i)) for g in cond for i in perms]
            + [("_group_task", t) for t in group_tasks(sets, decs)] + [("_cond_group_task", t) for t in cond_group_tasks(sets, cond, decs)])


def task_cost(fn: str, task, decs: list[dict], zero: set[str]) -> float:
    """A fit task's expected seconds on one core, for the shards' partition only (no result depends on it): a model of a sample of the
    tasks timed on the 2026-10-29 canonical run (1,000 draws; M2 Pro). One-column splines per decision fitted; the groups' additive
    splines in their columns (steep, then flat once the columns outnumber the draws); the boosting check linear in them."""
    fitted = sum(d["name"] not in zero for d in decs)
    if fn in ("_param_row", "_floor"):
        return 0.0064 * fitted
    if fn in ("_cond_row", "_cond_floor"):
        return 0.0088 * fitted
    if fn == "_shared_floor":
        return 0.0077 * fitted
    if decs[task[2] if fn == "_group_task" else task[3]]["name"] in zero:
        return 0.0
    if fn == "_group_task" and task[3] == "boosting":
        return 0.25 + 0.021 * len(task[1])
    cols = len(task[1]) + (2 if fn == "_cond_group_task" else 0)      # a block with a shared component: its two columns beside
    return 0.01 + min(0.000346 * cols ** 1.5, 0.35 + 0.0007 * cols)


def partition(costs: list[float], k: int) -> list[int]:
    """Each task's part (0..k-1): the costliest first (ties by position), each to the part with the least cost so far (ties: the lowest
    part). Deterministic: the same costs give the same parts."""
    load = [0.0] * k
    part = [0] * len(costs)
    for i in sorted(range(len(costs)), key=lambda i: (-costs[i], i)):
        s = min(range(k), key=lambda s: (load[s], s))
        part[i] = s
        load[s] += costs[i]
    return part


def fingerprint(P: pd.DataFrame, Y: dict, decs: list[dict], cond: dict, tasks: list) -> str:
    """What the fits read (the draws, the outcomes, the decisions, the shared components, the task list) and the code that fits them:
    a shard file made from anything else is refused."""
    h = hashlib.sha256()
    h.update(repr(list(P.columns)).encode() + pd.util.hash_pandas_object(P, index=True).to_numpy().tobytes())
    for key in sorted(Y, key=repr):
        h.update(repr(key).encode() + np.ascontiguousarray(Y[key]).tobytes())
    h.update(repr(decs).encode() + repr(tasks).encode() + repr(PERMUTATIONS).encode())
    for g, c in cond.items():
        h.update(repr((g, c["members"], c["evpi"], c["vz"], c["vz_add"])).encode() + np.ascontiguousarray(c["Z"]).tobytes())
    for f in (Path(__file__), Path(__file__).with_name("evppi.py")):
        h.update(f.read_bytes())
    return h.hexdigest()


def shard_file(folder: Path, i: int, k: int) -> Path:
    return Path(folder) / f"shard_{i}_of_{k}.pkl"


def shard_tasks(tasks: list, decs: list[dict], zero: set[str], i: int, k: int) -> list[int]:
    """The positions in tasks of shard i (1..k)."""
    if not 1 <= i <= k:
        raise ValueError(f"shard {i}/{k}: i must be 1..{k}")
    part = partition([task_cost(fn, t, decs, zero) for fn, t in tasks], k)
    return [n for n, s in enumerate(part) if s == i - 1]


def run_shard(P: pd.DataFrame, Y: dict, decs: list[dict], cond: dict, members: dict, i: int, k: int, folder: Path) -> Path:
    """Shard i of k: its fit tasks in this process (one thread for the linear algebra, as the pool's workers), their results by _key
    into folder/shard_<i>_of_<k>.pkl, with each task's seconds."""
    tasks = fit_tasks(P, decs, cond, members)
    _init(P, Y, decs, cond)
    mine = shard_tasks(tasks, decs, _D["zero"], i, k)
    results, seconds = {}, {}
    for n in mine:
        fn, t = tasks[n]
        t0 = time.perf_counter()
        results[_key(fn, t)] = globals()[fn](t)
        seconds[_key(fn, t)] = time.perf_counter() - t0
    out = shard_file(folder, i, k)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    pd.to_pickle(dict(fingerprint=fingerprint(P, Y, decs, cond, tasks), shard=i, shards=k, tasks=len(tasks), results=results,
                      seconds=seconds), tmp)
    os.replace(tmp, out)
    _tick(f"shard {i}/{k}", f"{len(mine)} of {len(tasks)} fit tasks, {sum(seconds.values()):.1f} s fitting")
    return out


def load_shards(folder: Path, k: int, expected: str) -> dict:
    """The k shard files' results, merged: each must come from the same draws, tasks and code (fingerprint), and together they must
    hold every task exactly once."""
    out: dict = {}
    for i in range(1, k + 1):
        f = shard_file(folder, i, k)
        s = pd.read_pickle(f)
        if s["fingerprint"] != expected or s["shards"] != k or s["shard"] != i:
            raise SystemExit(f"{f} was made from other draws, tasks or code (or for another split): rerun the shards")
        dup = out.keys() & s["results"].keys()
        if dup:
            raise SystemExit(f"{f}: {len(dup)} tasks already in another shard")
        out.update(s["results"])
    if len(out) != s["tasks"]:
        raise SystemExit(f"the {k} shards hold {len(out)} of {s['tasks']} fit tasks")
    return out


def load_draws(run_dir: Path) -> tuple[pd.DataFrame, list[str], list[dict], dict, dict]:
    """The run's lead slice: the drawn parameters (P, one column per parameter that varies), the decisions, their outcomes per draw
    (Y, by allied text, retaliation and quarter) and their EVPI."""
    run = Path(run_dir) / "outputs"
    # the lead slice's relative series only, filtered as it is read (the whole table is 8.7 million rows, 1.9 GB per shard)
    o = pd.read_parquet(run / "draws.parquet", columns=["draw", "allied", "retaliation", "q_since_cut", "value"],
                        filters=[("slice", "==", SLICE), ("series", "==", "relative_installed")])
    P = pd.read_parquet(run / "draw_parameters.parquet")
    P = P[P.slice == SLICE].sort_values("draw").reset_index(drop=True)
    params = [c for c in P.columns if c not in ("draw", "run_id", "slice") and P[c].nunique() > 2]
    P = P[params]
    decs = decision_list(decisions())
    Y = {}
    for d in decs:
        key = (d["allied"], d["retaliation"], d["q"])
        if key not in Y:
            g = o[(o.allied == key[0]) & (o.retaliation == key[1]) & (o.q_since_cut == key[2])].sort_values("draw")
            Y[key] = g.value.to_numpy()
    EVPI = {d["name"]: evpi(d, Y[d["allied"], d["retaliation"], d["q"]]) for d in decs}
    return P, params, decs, Y, EVPI


def held_fixed(P: pd.DataFrame, Y: dict, decs: list[dict], EVPI: dict, ranking: str) -> tuple[dict, dict, dict]:
    """The copula groups (common), their members, and the groups the ranking holds fixed with their shared components (cond)."""
    common = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))["stochastic"].get("common") or {}
    from model.core import common_groups, load_params
    members = common_groups(load_params(ROOT / "params"), common)
    held = [] if ranking == "unconditional" else list(decisions().get("conditional_on_factor") or [])
    return common, members, setup_conditional(P, Y, decs, EVPI, held, common, members)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / current("canonical")))
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 8)
    ap.add_argument("--out", default=str(RESULTS), help="folder for the outputs (default validation/results)")
    ap.add_argument("--ranking", choices=["plan", "unconditional"], default="plan",
                    help="plan: the copula groups in the plan's decisions.conditional_on_factor ranked with their factor held fixed (Q96); "
                         "unconditional: every parameter on its own EVPPI (phase 7)")
    ap.add_argument("--no-effect", help="the rows no decision depends on from this file (pipeline.validation.reads --out; the pipeline's "
                                         "build/no_effect.json), not computed here")
    ap.add_argument("--stage", choices=["all", "compute", "rank"], default="all",
                    help="compute: every output but worth_learning.csv, and the ranking's inputs (build/voi_rank_inputs.pkl); rank: "
                         "worth_learning.csv from them and the variance shares (the pipeline runs the two as two jobs, so the computation "
                         "need not wait for variance_share: docs/perf); all: both")
    ap.add_argument("--shard", help="i/K: fit only the i-th (1..K) of K parts of the compute stage's fit tasks, in this process, into "
                                    "--shards-dir/shard_<i>_of_<K>.pkl, and write nothing else")
    ap.add_argument("--from-shards", type=int, metavar="K", help="take every fit's result from the K shard files in --shards-dir "
                                                                  "instead of fitting (the outputs are the same bytes)")
    ap.add_argument("--shards-dir", default=str(SHARDS), help="the shard files' folder (default build/voi_shards)")
    a = ap.parse_args()
    global OUT, WORKERS, _PRE
    OUT, WORKERS = Path(a.out), a.workers
    if a.stage == "rank":
        rank(*pd.read_pickle(RANK_INPUTS))
        _tick("rank")
        return
    if a.shard and a.from_shards:
        ap.error("--shard and --from-shards are two separate jobs")
    if (a.shard or a.from_shards) and a.stage != "compute":
        ap.error("--shard and --from-shards go with --stage compute")
    P, params, decs, Y, EVPI = load_draws(Path(a.run))
    _tick("load", f"{len(params)} parameters, {len(decs)} decisions, {len(zero_decisions(decs, Y))} with EVPI +0.0 (fits skipped)")
    if a.shard:
        i, k = (int(x) for x in a.shard.split("/"))
        common, members, cond = held_fixed(P, Y, decs, EVPI, a.ranking)
        run_shard(P, Y, decs, cond, members, i, k, Path(a.shards_dir))
        return
    if a.from_shards:
        common, members, cond = held_fixed(P, Y, decs, EVPI, a.ranking)
        _PRE = load_shards(Path(a.shards_dir), a.from_shards, fingerprint(P, Y, decs, cond, fit_tasks(P, decs, cond, members)))
        _tick("shards read", f"{len(_PRE)} fit results from {a.from_shards} shards")
    with _pool((P, Y, decs)) as ex:
        rows = [r for rs in _pmap(ex, _param_row, params, chunksize=8) for r in rs]
        _tick("per-parameter EVPPI")
        floors = np.array(_pmap(ex, _floor, range(PERMUTATIONS)))
        _tick("noise floors")
    floors = np.minimum(floors, np.array([EVPI[d["name"]] for d in decs]))
    floor = {d["name"]: float(np.quantile(floors[:, j], 0.95)) for j, d in enumerate(decs)}
    cfloor = compound_floor(floors, decs)
    R = pd.DataFrame(rows)
    R["evpi"] = R.decision.map(EVPI)
    R["evppi"] = np.minimum(R.evppi, R.evpi)                     # EVPPI <= EVPI; an estimate above it is regression noise
    R["share_of_evpi"] = np.where(R.evpi > 0, R.evppi / R.evpi.where(R.evpi > 0, 1), 0.0)
    R["noise_floor_95"] = R.decision.map(floor)
    R["above_noise"] = R.evppi > R.noise_floor_95
    R["kind"] = R.param.map(kind)
    R["block"] = R.param.map(block_of)
    # the members of the copula groups the plan names, with the group's shared component held fixed
    if not a.from_shards:
        common, members, cond = held_fixed(P, Y, decs, EVPI, a.ranking)
    _tick("shared components")
    RC, CC, SC = conditional(P, Y, decs, EVPI, cond)
    _tick("conditional EVPPI")
    # the ranking's own per-decision values beside the unconditional ones (the gap list's decisions table reads them)
    rk = {(r.param, r.decision): r for r in RC.itertuples()}
    pk = list(zip(R.param, R.decision))
    if rk:
        R["measure"] = [f"given the factor of {rk[k].copula_group}" if k in rk else "own" for k in pk]
        R["share_ranked"] = [rk[k].share_of_evpi if k in rk else s for k, s in zip(pk, R.share_of_evpi)]
        R["above_noise_ranked"] = [bool(rk[k].above_noise) if k in rk else b for k, b in zip(pk, R.above_noise)]
    # a row no decision depends on has a value of information of exactly zero: its estimates kept and marked, its ranked
    # per-decision values (which the gap list reads) zero (FIX-047)
    from .reads import from_file, no_effect
    unread = sorted(set().union(*(from_file(a.no_effect, params) if a.no_effect else no_effect(params, workers=a.workers))))
    _tick("rows no decision depends on", a.no_effect or "computed here")
    R["moves_decisions"] = ~R.param.isin(unread)
    if "share_ranked" not in R:
        R["share_ranked"], R["above_noise_ranked"] = R.share_of_evpi, R.above_noise
    R.loc[~R.moves_decisions, ["share_ranked", "above_noise_ranked"]] = [0.0, False]
    # a tied row is scored with its anchor: its own estimates kept, its ranked values zero (D228)
    from pipeline.reports.unread import tied_to
    tied = tied_to(run_config(Path(a.run)), params)
    R["tied_to"] = R.param.map(tied).fillna("")
    R.loc[R.tied_to != "", ["share_ranked", "above_noise_ranked"]] = [0.0, False]
    # a row the run's config does not read scores zero, with why (unread_rows); its own estimates kept
    from pipeline.reports.unread import unread_rows
    not_read = unread_rows(run_config(Path(a.run)), params)
    R["unread"] = R.param.map(not_read).fillna("")
    R.loc[R.unread != "", ["share_ranked", "above_noise_ranked"]] = [0.0, False]
    OUT.mkdir(parents=True, exist_ok=True)
    R.to_csv(OUT / "voi_decisions.csv", index=False)
    RC = mark_conditional(RC, unread, not_read, tied)
    parts = [RC.assign(role="member")] + ([SC.rename(columns={"compound": "decision", "share": "share_of_evpi"}).assign(role="shared component")] if len(SC) else [])
    pd.concat(parts, ignore_index=True).to_csv(OUT / "voi_conditional.csv", index=False)
    # the ranking measure (plan: decisions.ranking): the mean over the two compound decisions of the share of their EVPI, each counted
    # only above its permutation noise floor; a held-fixed group's member by its conditional EVPPI, against that estimator's own floor
    C = compound_score(R[["param", "decision", "evppi", "evpi", "share_of_evpi"]], decs, EVPI, cfloor)
    score_own = C.groupby("param").counted.mean().rename("voi_score")
    measure = pd.Series("own", index=score_own.index)
    if len(CC):
        C = pd.concat([C[~C.param.isin(CC.param)], CC.drop(columns="copula_group")], ignore_index=True)
        first = CC.drop_duplicates("param")
        measure[first.param.to_numpy()] = [f"given the factor of {g}" for g in first.copula_group]
    W = C.pivot(index="param", columns="compound", values=["share", "above_noise"])
    W.columns = [f"{c}_{v}" for v, c in W.columns]
    score = C.groupby("param").counted.mean().rename("voi_score").reindex(score_own.index)
    score[score.index.isin(unread)], score_own[score_own.index.isin(unread)] = 0.0, 0.0      # FIX-047
    score[score.index.isin(list(tied))], score_own[score_own.index.isin(list(tied))] = 0.0, 0.0      # D228
    score[score.index.isin(list(not_read))], score_own[score_own.index.isin(list(not_read))] = 0.0, 0.0      # unread rows
    groups(P, Y, decs, EVPI, score_own, cond, common, members, SC)
    if a.stage == "all":
        rank(score, W, score_own, measure, unread, tied, not_read)
    else:
        RANK_INPUTS.parent.mkdir(parents=True, exist_ok=True)
        pd.to_pickle((score, W, score_own, measure, unread, tied, not_read), RANK_INPUTS)
    rank_lists(score)
    _tick("rank" if a.stage == "all" else "rank inputs", "and the ranked lists")
    print(R.groupby("decision").agg(evpi=("evpi", "first"), above=("above_noise", "sum")).to_string())


_T = [time.perf_counter()]


def _tick(stage: str, note: str = "") -> None:
    """The time a stage took, on stderr."""
    t = time.perf_counter()
    print(f"voi: {stage}: {t - _T[0]:.1f} s" + (f" ({note})" if note else ""), file=sys.stderr, flush=True)
    _T[0] = t


def mark_conditional(RC: pd.DataFrame, no_effect_rows: list[str], not_read: dict[str, str], tied: dict[str, str] | None = None) -> pd.DataFrame:
    """voi_conditional.csv's member rows marked as voi_decisions.csv is (FIX-076). moves_decisions: False for a row no decision
    depends on (FIX-047, pipeline.validation.reads); unread: why the run's config does not read the row (model.core.unread_rows; ''
    where it does); counted: the member's share of the decision's EVPI where it is above its own permutation noise floor
    (above_noise) and the row moves decisions, is read and is not tied, else 0. Any list read from this file ranks on counted, never
    on the raw evppi or share_of_evpi (those estimates are kept)."""
    RC = RC.copy()
    if not len(RC):
        return RC.assign(moves_decisions=pd.Series(dtype=bool), unread=pd.Series(dtype=str), counted=pd.Series(dtype=float))
    tied = tied or {}
    RC["moves_decisions"] = ~RC.param.isin(list(no_effect_rows))
    RC["unread"] = RC.param.map(not_read).fillna("")
    ok = RC.above_noise.astype(bool) & RC.moves_decisions & (RC.unread == "") & ~RC.param.isin(list(tied))
    RC["counted"] = np.where(ok, RC.share_of_evpi, 0.0)
    return RC


def _group_table(acc: dict, decs: list[dict], EVPI: dict, keys: list[str]) -> pd.DataFrame:
    """Per-decision group values and floors (acc), with their compound decisions and the compounds' mean ('all ...') appended."""
    G = pd.DataFrame(list(acc.values()))
    G["share_of_evpi"] = [r.evppi / EVPI[r.decision] if EVPI[r.decision] else 0.0 for r in G.itertuples()]
    G["floor_share"] = [r.floor / EVPI[r.decision] if EVPI[r.decision] else 0.0 for r in G.itertuples()]
    C = compound(G.drop(columns=["floor", "floor_share"]), decs, EVPI, "evppi")
    F = compound(G.drop(columns=["evppi", "share_of_evpi"]).rename(columns={"floor": "evppi", "floor_share": "share_of_evpi"}), decs, EVPI, "evppi")
    C["floor_share"] = F.share.to_numpy()
    A = C.groupby(keys, sort=False)[["share", "floor_share"]].mean().reset_index().assign(compound="all (mean of claims and policy)")
    G = pd.concat([G, C.rename(columns={"compound": "decision", "share": "share_of_evpi"}),
                   A.rename(columns={"compound": "decision", "share": "share_of_evpi"})], ignore_index=True)
    G["above_noise"] = G.share_of_evpi > G.floor_share
    return G


def conditional_groups(P: pd.DataFrame, Y: dict, decs: list[dict], EVPI: dict, sets: dict, cond: dict) -> None:
    """voi_groups_conditional.csv: each main block's value with each held-fixed copula group's shared component known (EVPPI(block, Z)
    - EVPPI(Z), additive splines as the blocks' own), beside its floor (the block's rows permuted together, Z kept)."""
    tasks = cond_group_tasks(sets, cond, decs)
    if not tasks:
        return
    with _pool((P, Y, decs, cond)) as ex:
        vals = _pmap(ex, _cond_group_task, tasks, chunksize=4)
    acc: dict[tuple, dict] = {}
    for (name, ms, g, j, perm), v in zip(tasks, vals):
        d = decs[j]
        r = acc.setdefault((name, g, d["name"]), dict(group=name, members=len(ms), given=f"the factor of {g}", decision=d["name"]))
        r["floor" if perm else "evppi"] = v
    _group_table(acc, decs, EVPI, ["group", "members", "given"]).to_csv(OUT / "voi_groups_conditional.csv", index=False)


def groups(P: pd.DataFrame, Y: dict, decs: list[dict], EVPI: dict, score: pd.Series, cond: dict, common: dict, members: dict,
           shared: pd.DataFrame) -> None:
    """Group EVPPI: the main blocks of learnable parameters (also with each held-fixed group's factor known), and each copula group's
    members (attributed to them); the structural rows, with each held-fixed group's shared component (shared: its compound values)."""
    sets = group_sets(P, members)
    # each group's value, and its noise floor: the same estimator with the group's rows permuted together (their joint distribution
    # kept, their link to the outcome broken); the boosting check on interactions is biased upward when a group is large
    tasks = group_tasks(sets, decs)
    vals = _longest_first(_group_task, tasks, lambda t: len(t[1]) * (10 if t[3] == "boosting" else 1), (P, Y, decs))
    acc: dict[tuple, dict] = {}
    for (name, ms, j, model, perm), v in zip(tasks, vals):
        d = decs[j]
        r = acc.setdefault((name, d["name"], model), dict(group=name, members=len(ms), decision=d["name"], model=model))
        r["floor" if perm else "evppi"] = min(v, EVPI[d["name"]])
    G = _group_table(acc, decs, EVPI, ["group", "members", "model"])
    G.to_csv(OUT / "voi_groups.csv", index=False)
    _tick("groups")
    conditional_groups(P, Y, decs, EVPI, sets, cond)
    _tick("groups, factor held fixed")
    # structural rows apart, and each copula group's signal attributed to its members in proportion to their own scores
    S = []
    for g, spec in common.items():
        for k in ("factor", "corr"):
            if spec.get(k) in P.columns:
                S.append(dict(row=spec[k], copula_group=g, role=k, voi_score=float(score.get(spec[k], 0.0))))
        if len(shared) and g in set(shared.copula_group):      # what the ranking holds fixed, valued on its own
            sh = shared[shared.copula_group == g]
            S.append(dict(row=sh.param.iloc[0], copula_group=g, role="shared component (held fixed in the ranking)", voi_score=float(sh.counted.mean())))
        ms = [p for p, (gg, _) in members.items() if gg == g and p in P.columns]
        grp = float(G[(G.group == f"copula group: {g} (members)") & (G.model == "additive") & (G.decision == "all (mean of claims and policy)")].share_of_evpi.sum()) if ms else 0.0
        own = score.reindex(ms).fillna(0.0)
        for p in ms:
            S.append(dict(row=p, copula_group=g, role="member", voi_score=float(own[p]),
                          attributed_group_score=float(grp * own[p] / own.sum()) if own.sum() > 0 else 0.0))
    pd.DataFrame(S).to_csv(OUT / "voi_structural.csv", index=False)


def run_config(run: Path) -> dict:
    """The run's own config (runs/<id>/config.yaml), else the current configs/toy.yaml."""
    p = Path(run) / "config.yaml"
    return yaml.safe_load(open(p if p.exists() else ROOT / "configs" / "toy.yaml"))


def rank(score: pd.Series, compound_cols: pd.DataFrame, score_own: pd.Series | None = None, measure: pd.Series | None = None,
         unread: list[str] | None = None, tied: dict[str, str] | None = None, not_read: dict[str, str] | None = None) -> None:
    """worth_learning.csv: every learnable parameter ranked by the decision measure (with each compound decision's share and whether it
    is above noise), with the variance share beside it; where the measure is conditional, which measure ranks it and its own
    unconditional score; whether any decision depends on it (FIX-047: a row none depends on scores zero); the anchor a tied row is
    scored with (tied_to; D228: the tied row scores zero); and why the run's config does not read a row (unread: such a row scores
    zero, marked, not dropped)."""
    par = pd.read_csv(ROOT / "build" / "parameters.csv", dtype=str, keep_default_na=False)
    par = par[par.context == "main"].set_index("name")
    der = pd.read_csv(ROOT / "build" / "derivations_evaluated.csv", dtype=str, keep_default_na=False).set_index("param_id")
    vs = pd.read_csv(RESULTS / "variance_share.csv").set_index("param") if (RESULTS / "variance_share.csv").exists() else pd.DataFrame()
    W = pd.DataFrame(dict(voi_score=score)).join(compound_cols)
    W["kind"] = [kind(p) for p in W.index]
    W = W[W.kind == "learnable"]
    W["variance_share"] = vs.variance_share.reindex(W.index) if "variance_share" in vs else np.nan
    W["grade"] = [par.loc[p, "grade"] if p in par.index else "" for p in W.index]
    W["method"] = [der.loc[p, "method"] if p in der.index else "" for p in W.index]
    W["traceable"] = [der.loc[p, "traceable"] if p in der.index else "" for p in W.index]
    W["block"] = [block_of(p) for p in W.index]
    if measure is not None and score_own is not None and (measure != "own").any():
        W["measure"] = measure.reindex(W.index).fillna("own")
        W["voi_score_unconditional"] = score_own.reindex(W.index)
    if unread is not None:
        W["moves_decisions"] = ~W.index.isin(unread)
    if tied is not None:
        W["tied_to"] = [tied.get(p, "") for p in W.index]
    if not_read is not None:
        W["unread"] = [not_read.get(p, "") for p in W.index]
        W.loc[W.unread != "", "voi_score"] = 0.0
    W = W.sort_values("voi_score", ascending=False, kind="stable")
    W["rank_voi"] = np.arange(1, len(W) + 1)
    W.index.name = "param"
    W.to_csv(OUT / "worth_learning.csv")
    print(W.head(15)[["voi_score", "variance_share", "grade", "method", "block"]].to_string())


def rank_lists(score: pd.Series) -> None:
    """The open questions and interview targets, ranked: a row's score is the highest value of information among the learnable
    parameters it would narrow (name patterns expanded; quantities the model lacks, in brackets, count nothing). Written beside the
    source tables (validation/results/*_by_voi.csv), which stay unranked."""
    learn = score[[kind(p) == "learnable" for p in score.index]]
    for name in ("open_questions", "interview_targets"):
        T = pd.read_csv(ROOT / "evidence" / "tables" / f"{name}.csv", dtype=str, keep_default_na=False)
        best = []
        for ps in T.params:
            names = [x.strip() for x in ps.split(";") if x.strip() and not x.strip().startswith("[")]
            hits = [v for n in names for k, v in learn.items() if fnmatch.fnmatchcase(k, n)]
            best.append(max(hits) if hits else 0.0)
        T["voi_score"] = best
        T["voi_rank"] = T.voi_score.rank(ascending=False, method="min").astype(int)
        T.sort_values(["voi_rank", T.columns[0]]).to_csv(OUT / f"{name}_by_voi.csv", index=False)


if __name__ == "__main__":
    main()
