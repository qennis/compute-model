"""China compute in absolute levels (SPEC_v1 section 3, axes h100e and gw): an output-only post-processor.

`china_levels(P, cfg, grid, base, shocked=None)` reads the per-draw arrays a China block run already keeps (bchina.simulate's
batch output, or china.simulate's per-draw output stacked with model.batch.stack: N_Z, rented, made, nonfab, C, C_used_trend,
C_used_flat, rate0) and returns, per draw (axis 0) and per step (axis 1), in M H100e:

- installed: the counted chip stock (N_Z: what the model's stock_def counts, frontier-usable by default, with compute rented
  abroad), in total and by source: domestic, licensed, smuggled, compliant, stockpile, rented_abroad;
- in_use (compute in use, C_used_trend, the default reading) and in_use_flat (C_used_flat), in total and allocated to the sources in
  proportion to installed (marked allocated: the model computes compute in use for the whole stock only);
- installed_effective: compute installed (C, after power and the efficiency of chips made short of lithography: the level the
  months axis delays), in total;
- added_q: what enters the counted stock in the quarter, by source (domestic output and the non-fab streams at their FU shares
  under stock_def fu; rented_abroad: the leased flow the run carries);

and GW (`gw`): installed_power = installed x the facility watts per H100e row (levels.facility_w_per_h100e, params_levels/), marked
derived.

Nothing here changes a model run: the function reads the run's outputs and the draw's parameters, and the model never imports this
module (tests/test_levels.py checks that importing and calling it leaves every output of a run as it was, byte for byte).

The model keeps one chip stock, not one per source. The split by source is rebuilt from the run's own flows with the run's own
retirement rule (retire_mode split: physical loss and the logistic economic life, stretched under scarcity by the run's own shortfall
N_Z / N_Z(baseline); retire_mode constant: conv.rho), every cohort carrying its sources' shares, so that the sources sum to the run's
own N_Z at every step to rounding where no held response removes chips (`check` returns the largest relative gap). Two pieces are not in the
model and are assumptions of this module, each a decision entry (analysis_plan/decisions.yaml, D-RS-D1-*):
- the starting stock's split between domestic, smuggled and licensed chips at end-2026 (levels.stock0_share.*, params_levels/:
  D-RS-D1-05's judgement on Q4's composition; the ranges were widened on CTS's, IFP's and Epoch's estimates and, the move on two
  sources not being independent, kept Q4's central (D-RS-D1E-02, -04)), each share drawn
  per draw on its own module stream and the three scaled to sum to 1 (D-RS-D1-05), weighted under stock_def fu by each stream's FU
  share as the run draws it. The by-source lines' status follows the split's database grade (split_grade(): the worst of the three
  rows in evidence/tables/parameter_grades.csv) and the range rule on the rows (split_rule_ok(), from each derivation's prior and
  move basis): ok at C or better with the rule held, else provisional (D-RS-D1E-01, -04); in-use by source is always
  provisional (allocated) and gw always derived; the totals are the run's own and stay ok; the compliant cards (compliant_stock0
  in), the IDC upside (stock_idc high) and the leased part are the model's own;
- response_cap held: where a scenario's demand response would lift the stock above its baseline, the model removes the excess from
  the response's chips, youngest first. The response's chips are not kept in the run's outputs, so the excess (exact: the gap
  between the rebuilt stock and N_Z) is taken from the youngest cohorts' licensed and smuggled chips, in proportion within a cohort.
  The total is exact at the step; under retire_mode split the removed chips' ages may differ from the run's, so later steps can
  drift from N_Z by a little (measured: at most 1.4e-6 of the stock, 300 draws x the 24 allied texts; removal happens in at most 2%
  of draws, all of them concession texts, and is at most 0.08% of the stock).

Units: the model counts the stock in quarters of t=0 output times the baseline's chip_rate[0] (rate0, FIX-102); conv.output_mh100e_q
is that quarter's output in M H100e, so x / rate0 x conv.output_mh100e_q is M H100e.
"""

from __future__ import annotations

import math
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from model.core import _from_quantile, judged

SOURCES = ("domestic", "licensed", "smuggled", "compliant", "stockpile", "rented_abroad")
OWNED = SOURCES[:-1]
STOCK0 = ("domestic", "smuggled", "licensed")  # Q4's composition of the in-China stock at end-2026
PARAMS_DIR = Path(__file__).resolve().parents[2] / "params_levels"
GRADES_CSV = Path(__file__).resolve().parents[2] / "evidence" / "tables" / "parameter_grades.csv"
DERIVATIONS_CSV = Path(__file__).resolve().parents[2] / "evidence" / "tables" / "derivations.csv"
EVIDENCE_CSV = Path(__file__).resolve().parents[2] / "evidence" / "tables" / "evidence.csv"
SPLIT_OK = ("A", "B", "C")  # D-RS-D1E-01: the by-source lines are ok when the split is C or better
MODULE = "levels"  # the module name the module-specific draws are seeded on (SPEC section 2)


def load_rows(params_dir: Path | str = PARAMS_DIR) -> dict:
    """The rows of params_levels/ (generated from derivations; the model never reads them): name -> (low, central, high) floats, a
    missing end the central."""
    out = {}
    for f in sorted(Path(params_dir).glob("*.csv")):
        for r in pd.read_csv(f, dtype=str, keep_default_na=False).itertuples():
            c = float(r.value_central)
            out[r.param] = (float(r.value_low) if r.value_low else c, c, float(r.value_high) if r.value_high else c)
    return out


def split_grade(path: Path | str = GRADES_CSV) -> str:
    """The starting split's grade: the worst database grade of the three levels.stock0_share rows (pipeline.derivations.grades writes
    them to parameter_grades.csv; "none" when a row is ungraded or missing). D-RS-D1E-01: by-source lines are ok iff it is A-C."""
    g = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("param_id")["grade"]
    order = {"A": 0, "B": 1, "C": 2, "D": 3}
    gs = [g.get(f"levels.stock0_share.{k}", "none") for k in STOCK0]
    return max(gs, key=lambda x: order.get(x, 4)) if all(x in order for x in gs) else "none"


def range_rule_ok(param: str, derivations: Path | str = DERIVATIONS_CSV, evidence: Path | str = EVIDENCE_CSV, rows: Path | str | None = None) -> bool:
    """CONVENTIONS.md section 2 on one judgement row, read from its derivation (D-RS-D1E-04): its args carry `prior` [low, central,
    high] (the registered values before the re-rating). The rule holds if the central is the prior's and neither end narrows; a moved
    central or a narrowed end holds only on args `move_basis` {evidence_ids, independent}: one grade-A source, or two or more grade-A/B
    sources the derivation records as independent (its reason says why). No `prior` -> False (the rule cannot be shown).
    D-RS-RRFIX-01: an id counts only when it states a quantity on the row's basis (pipeline.derivations.basis: its
    unit is one of the row's basis units, or it is a registered conversion, graded at its worst input); ids sharing a source or a
    conversion input are one source. `rows`: parameter_rows.csv (the row's unit), by default the repository's."""
    import json

    from pipeline.derivations import basis

    d = pd.read_csv(derivations, dtype=str, keep_default_na=False).set_index("param_id")
    if param not in d.index:
        return False
    a = json.loads(d.at[param, "args"] or "{}")
    if "prior" not in a:
        return False
    lo, c, hi = (float(a[k]) for k in ("value_low", "value_central", "value_high"))
    plo, pc, phi = (float(x) for x in a["prior"])
    if abs(c - pc) < 1e-12 and lo <= plo + 1e-12 and hi >= phi - 1e-12:
        return True
    mb = a.get("move_basis") or {}
    ids = [i for i in mb.get("evidence_ids", []) if i]
    recs = basis.assess(
        param, ids, pd.read_csv(evidence, dtype=str, keep_default_na=False, usecols=lambda k: k in basis.COLUMNS), rows, d.at[param, "function"], a
    )
    return basis.qualifies(recs, bool(mb.get("independent")))


def split_rule_ok(derivations: Path | str = DERIVATIONS_CSV, evidence: Path | str = EVIDENCE_CSV) -> bool:
    """The range rule on all three levels.stock0_share rows (range_rule_ok); D-RS-D1E-01's second condition."""
    return all(range_rule_ok(f"levels.stock0_share.{k}", derivations, evidence) for k in STOCK0)


def module_quantiles(draw_ids, name: str) -> np.ndarray:
    """A uniform quantile per draw for a row this module draws itself, seeded on (seed, i, module, row) (SPEC section 2: a module's own
    rows are drawn from a seed derived from draw_id and the module name), so a draw's value does not depend on N or on the model's
    own draws. draw_ids: (N, 2) integers (seed, i)."""
    ids = np.asarray(draw_ids, dtype=np.int64).reshape(-1, 2)
    tag = [zlib.crc32(MODULE.encode()), zlib.crc32(name.encode())]
    return np.array([np.random.default_rng(np.random.SeedSequence([int(s), int(i), *tag])).random() for s, i in ids])


def facility_w(rows: dict, draw_ids=None, dist: str = "pert") -> np.ndarray | float:
    """Facility watts per H100e by draw: the row drawn per draw on its module quantile (its family as core.judged gives it under
    `dist`), or its central where no draw ids are given."""
    name = "levels.facility_w_per_h100e"
    lo, mid, hi = rows[name]
    if draw_ids is None or lo == hi:
        return mid
    return _from_quantile(module_quantiles(draw_ids, name), lo, mid, hi, judged(dist, name, lo, mid, hi))


def stock0_split(rows, draw_ids=None, dist: str = "pert", N: int | None = None) -> dict:
    """The in-China base stock's split between domestic, smuggled and licensed chips by draw (D-RS-D1-02, D-RS-D1-05): each
    levels.stock0_share.<k> row drawn on its own module quantile (its family as core.judged gives it), then the three scaled to sum to
    1; without draw ids, the centrals (N draws alike). {k: (N,)}."""
    if draw_ids is None:
        n = 1 if N is None else N
        return {k: np.full(n, rows[f"levels.stock0_share.{k}"][1]) for k in STOCK0}
    raw = {}
    for k in STOCK0:
        name = f"levels.stock0_share.{k}"
        lo, mid, hi = rows[name]
        raw[k] = (
            np.full(len(np.asarray(draw_ids).reshape(-1, 2)), mid)
            if lo == hi
            else _from_quantile(module_quantiles(draw_ids, name), lo, mid, hi, judged(dist, name, lo, mid, hi))
        )
    tot = sum(raw.values())
    return {k: v / tot for k, v in raw.items()}


def _n(x, N):
    return np.broadcast_to(np.asarray(x, dtype=float), (N,)).astype(float)


def _survival(L, ages, dt, rho_phys, life_max):
    """china.simulate's survival(L) under retire_mode split, for one draw: survival over one step by age bin, the oldest bin leaves."""
    L = min(L, life_max)
    s = L / 4 * math.sqrt(3) / math.pi
    log_s = lambda a: -np.logaddexp(0.0, (a - L) / s)  # noqa: E731
    f = (1 - rho_phys) ** dt * np.exp(log_s(ages + dt) - log_s(ages))
    f[-1] = 0.0
    return f


def _weights(p, cfg, N):
    """The run's weights `w` on what enters the counted stock (china.simulate: 1 under stock_def all; FU shares under fu)."""
    m = cfg["model"]
    tier = m.get("fu_threshold", "T2k")
    if m.get("stock_def", "all") not in ("fu", "fu_pen"):
        return {k: np.ones(N) for k in ("made", "licensed", "smuggled", "stockpile", "rented", "compliant")}, False, tier
    from model.china import pen_w, stock_pen  # stock_def fu_pen (D-PILZ-ALLCOMPUTE-02): the FU weights at w + d x (1 - w)

    pen = stock_pen(m, p)
    w = dict(
        made=p[f"conv.fu.share_new.{tier}"],
        licensed=p[f"nonfab.licensed.fu_share.{tier}"],
        smuggled=p[f"nonfab.smuggled.fu_share.{tier}"],
        stockpile=p[f"conv.fu.share_new.{tier}"],
        rented=p["nonfab.rented.fu_share"],
        compliant=p.get(f"nonfab.compliant.fu_share.{tier}", 1.0),
    )
    return {k: _n(pen_w(v, pen), N) for k, v in w.items()}, True, tier


def stock0(p, cfg, rows, N, split=None):
    """The owned starting stock by source, in quarters of t=0 output (N,) each, and the leased share rent0 (N,): china.simulate's n0,
    idc, cs0 and rent0, with the in-China base stock split by levels.stock0_share.* (FU-weighted under stock_def fu)."""
    m = cfg["model"]
    w, fu, tier = _weights(p, cfg, N)
    in_china = m.get("stock_scope", "with_offshore") == "in_china"
    n0 = _n(p[f"conv.fu.N_Z0_quarters.{tier}"] if fu else p["conv.N_Z0_quarters"], N)
    if in_china:
        n0 = _n(p["conv.fu.N_Z0_quarters.T2k.in_china"] if fu else p["conv.N_Z0_quarters.in_china"], N)
    if fu and m.get("stock_def", "all") == "fu_pen":  # china.simulate: the starting stock's scattered part at the discount
        n_all = _n(p["conv.N_Z0_quarters.in_china"] if in_china else p["conv.N_Z0_quarters"], N)
        from model.china import stock_pen  # the per-draw d of model.small_cluster_d (D-PILZ-MERGE-ALLCOMPUTE-01)
        n0 = n0 + _n(stock_pen(m, p), N) * (n_all - n0)
    out = p["conv.output_mh100e_q"]
    idc = _n(p["conv.idc_extra"], N) / _n(out, N) if m.get("stock_idc", "none") == "high" else np.zeros(N)
    idc_in = idc * w["licensed"]
    cs0 = _n(p["conv.compliant_stock0"], N) / _n(out, N) if m.get("compliant_stock0", "none") == "in" else np.zeros(N)
    cs0_in = cs0 * (w["compliant"] if fu else 1.0)
    total = n0 + idc_in + cs0_in
    rent0 = np.zeros(N)
    if not in_china:  # components: the run carries a leased pool (china.simulate's rental)
        rent0 = _n(p["conv.rent_stock0"], N)
        if fu or idc.any() or cs0.any():
            top = _n(p[f"conv.fu.rent_share_max.{tier}"], N) if fu and m.get("rent_fu_bound", "one") == "record" else np.ones(N)
            rent0 = np.minimum(top, rent0 * (_n(p["conv.N_Z0_quarters"], N) * w["rented"] / total))
    owned = (1 - rent0) * total
    base = np.maximum(owned - idc_in - cs0_in, 0.0)  # the in-China base stock (the leased part is offshore)
    split = stock0_split(rows, N=N) if split is None else split
    share = {k: _n(split[k], N) * (w["made"] if k == "domestic" else w[k]) for k in STOCK0}
    tot = sum(share.values())
    by = {k: np.zeros(N) for k in OWNED}
    for k in STOCK0:
        by[k] = base * share[k] / tot
    by["licensed"] = by["licensed"] + idc_in
    by["compliant"] = by["compliant"] + cs0_in
    scale = np.where(by_sum(by) > 0, owned / np.maximum(by_sum(by), 1e-300), 0.0)  # the parts sum to the owned stock exactly
    return {k: v * scale for k, v in by.items()}, rent0


def by_sum(d):
    """The sum of a dict's values."""
    return sum(d[k] for k in d)


def _entries(z, w, N, T):
    """What enters the counted owned stock each step, by source (china.simulate: made_in = w_made x made; inflow_in = sum of w_k x
    nonfab_k over the owned streams), (N, T) each."""
    nf = z["nonfab"]
    e = {k: np.zeros((N, T)) for k in OWNED}
    e["domestic"] = w["made"][:, None] * np.asarray(z["made"], dtype=float)
    for k in ("licensed", "smuggled", "stockpile", "compliant"):
        if k in nf:
            e[k] = w[k][:, None] * np.asarray(nf[k], dtype=float)
    return e


def owned_by_source(p, cfg, grid, z, base_z, rows, policy: bool, split=None):
    """The owned stock by source by step, (N, T) each, in the run's units, rebuilt with the run's retirement (module docstring), and
    the excess removed under response_cap held (N, T)."""
    m = cfg["model"]
    N, T = np.asarray(z["N_Z"]).shape
    dt = grid.dt_q
    retire = m.get("retire_mode", "constant")
    if retire not in ("split", "constant"):
        raise NotImplementedError(f"levels: retire_mode {retire} (the kept pool of old chips is not in the outputs); split and constant only")
    if m.get("nonfab", "merged") != "components" or not m.get("chip_imports", False):
        raise NotImplementedError("levels: nonfab components only (the canonical run)")
    w, _, _ = _weights(p, cfg, N)
    s0, rent0 = stock0(p, cfg, rows, N, split)
    rate0 = _n(z["rate0"] if "rate0" in z else base_z["rate0"], N)
    ent = _entries(z, w, N, T)
    NZ, rented = np.asarray(z["N_Z"], dtype=float), np.asarray(z["rented"], dtype=float)
    NZb = np.asarray(base_z["N_Z"], dtype=float) if base_z is not None else NZ
    out = {k: np.zeros((N, T)) for k in OWNED}
    removed = np.zeros((N, T))
    lam_on = m.get("scarce_life", "none") != "none"
    P1 = lambda k, i: float(np.asarray(p[k]).reshape(-1)[i]) if np.ndim(p[k]) else float(p[k])  # noqa: E731
    for i in range(N):
        if retire == "split":
            life = max(1, int(round(P1("conv.life_max_q", i) / dt)))
            built = min(life, max(1, int(round(P1("conv.N_Z0_quarters", i) / dt))))
            life = min(life, built + T)
            prof = np.zeros(life)
            if m.get("stock_age", "even") == "young":
                y = (1 + P1("conv.stock_growth_q", i) * dt) ** -np.arange(built, dtype=float)
                prof[:built] = y / y.sum()
            else:
                prof[:built] = 1.0 / built
            ages = np.arange(life) * dt
            k_keep = P1("conv.keep_share", i)
            lam = (k_keep / (1 - k_keep) if k_keep < 1 else np.inf) if lam_on else 0.0
            rp, lm, le = P1("conv.rho_phys", i), P1("conv.life_max_q", i), P1("conv.life_econ_q", i)
            surv0 = _survival(le, ages, dt, rp, lm)
            B = np.stack([s0[k][i] * rate0[i] * prof for k in OWNED])  # sources x age bins
        else:
            keep = (1 - P1("conv.rho", i)) ** dt
            B = np.array([[s0[k][i] * rate0[i]] for k in OWNED])
        E = np.stack([ent[k][i] for k in OWNED])  # sources x steps
        lic_smug = [OWNED.index("licensed"), OWNED.index("smuggled")]
        for t in range(T):
            owned_t = B.sum()
            excess = owned_t + rented[i, t] - NZ[i, t]
            if not policy and excess > 1e-12 * max(1.0, abs(NZ[i, t])):
                removed[i, t] = excess
                rem = excess
                for c in range(B.shape[1]):  # youngest cohort first, from its licensed and smuggled chips
                    if rem <= 0:
                        break
                    have = B[lic_smug, c].sum()
                    take = min(have, rem)
                    if have > 0:
                        B[lic_smug, c] -= take * B[lic_smug, c] / have
                    rem -= take
            for j, k in enumerate(OWNED):
                out[k][i, t] = B[j].sum()
            if retire == "split":
                s_t = 0.0 if policy or not lam or NZb[i, t] <= 0 else max(0.0, 1.0 - NZ[i, t] / NZb[i, t])
                f = _survival(le * (1 + lam * s_t), ages, dt, rp, lm) if s_t > 0 else surv0
                B = np.concatenate((E[:, t : t + 1] * dt, (B * f)[:, :-1]), axis=1)
            else:
                B = keep * B + E[:, t : t + 1] * dt
    return out, removed


def _to_mh(x, z, base_z, p, N):
    rate0 = _n(z["rate0"] if "rate0" in z else base_z["rate0"], N)
    return np.asarray(x, dtype=float) / rate0[:, None] * _n(p["conv.output_mh100e_q"], N)[:, None]


def run_levels(p, cfg, grid, z, base_z, rows, w_fac, policy: bool, split=None) -> dict:
    """One run's levels: {line: {source or 'total': (N, T) array}} in M H100e (gw: GW)."""
    N, T = np.asarray(z["N_Z"]).shape
    owned, removed = owned_by_source(p, cfg, grid, z, base_z, rows, policy, split)
    inst = {k: _to_mh(v, z, base_z, p, N) for k, v in owned.items()}
    inst["rented_abroad"] = _to_mh(z["rented"], z, base_z, p, N)
    inst_total = _to_mh(z["N_Z"], z, base_z, p, N)
    w, _, _ = _weights(p, cfg, N)
    ent = _entries(z, w, N, T)
    ent["rented_abroad"] = w["rented"][:, None] * np.asarray(z["nonfab"]["rented"], dtype=float)
    q = grid.quarter_steps
    added = {k: np.add.reduceat(_to_mh(v, z, base_z, p, N) * grid.dt_q, q, axis=1) for k, v in ent.items()}
    out = {"installed": {"total": inst_total, **inst}, "added_q": {"total": sum(added[k] for k in SOURCES), **added}}
    share = {k: np.divide(inst[k], inst_total, out=np.zeros_like(inst_total), where=inst_total > 0) for k in SOURCES}
    for line, key in (("in_use", "C_used_trend"), ("in_use_flat", "C_used_flat")):
        if key in z:
            tot = _to_mh(z[key], z, base_z, p, N)
            out[line] = {"total": tot, **{k: tot * share[k] for k in SOURCES}}
    out["installed_effective"] = {"total": _to_mh(z["C"], z, base_z, p, N)}
    wf = np.broadcast_to(np.asarray(w_fac, dtype=float), (N,))[:, None]
    out["gw_installed_power"] = {k: v * wf / 1e3 for k, v in out["installed"].items()}  # M H100e x W / 1e3 = GW
    out["_removed"] = {"total": _to_mh(removed, z, base_z, p, N)}
    return out


def china_levels(P, cfg, grid, base, shocked=None, draw_ids=None, rows=None) -> dict:
    """Baseline, shocked and diff levels of one entry: {level: {line: {source: (N, T)}}}, level in baseline | shocked | diff (shocked -
    baseline, per draw). added_q is by quarter (N, quarters); every other line by step. Without `shocked`, the baseline only."""
    rows = load_rows() if rows is None else rows
    dist = cfg.get("stochastic", {}).get("distribution", "pert")
    w_fac = facility_w(rows, draw_ids, dist)
    split = stock0_split(rows, draw_ids, dist, N=np.asarray(base["N_Z"]).shape[0])  # one split per draw, the same in both arms
    out = {"baseline": run_levels(P, cfg, grid, base, base, rows, w_fac, policy=True, split=split)}
    if shocked is not None:
        out["shocked"] = run_levels(P, cfg, grid, shocked, base, rows, w_fac, policy=False, split=split)
        out["diff"] = {line: {k: out["shocked"][line][k] - v for k, v in d.items()} for line, d in out["baseline"].items()}
    return out


def check(levels: dict) -> float:
    """The largest relative gap, over draws, steps and levels, between the sum of the sources and the run's own installed total."""
    gap = 0.0
    for lev in ("baseline", "shocked"):
        if lev not in levels:
            continue
        d = levels[lev]["installed"]
        tot = d["total"]
        s = sum(d[k] for k in SOURCES)
        gap = max(gap, float(np.max(np.abs(s - tot) / np.maximum(np.abs(tot), 1e-300))))
    return gap


def long_table(levels: dict, grid, draw_ids, entry: str, split_grade_: str | None = None, split_rule_ok_: bool | None = None) -> pd.DataFrame:
    """The levels as a long per-draw table for the grid writer: entry, side, axis, level, line, source, seed, i, quarter,
    q_index, value, status, grade (on every by-source row the starting split's grade, split_grade()), derived, allocated. Status: totals
    ok; gw provisional (derived); in-use by source provisional (allocated); installed and added_q by source ok iff the split's grade is
    A-C and its rows satisfy the range rule (split_rule_ok; D-RS-D1E-01, D-RS-D1E-04). One row per draw x quarter (the first step of
    each quarter) x line x source."""
    sg = split_grade() if split_grade_ is None else split_grade_
    sok = (split_rule_ok() if split_rule_ok_ is None else split_rule_ok_) and sg in SPLIT_OK
    ids = np.asarray(draw_ids, dtype=np.int64).reshape(-1, 2)
    qs = grid.quarter_steps
    labels = [grid.labels[s] for s in qs]
    frames = []
    for lev, lines in levels.items():
        for line, d in lines.items():
            if line.startswith("_"):
                continue
            axis = "gw" if line.startswith("gw_") else "h100e"
            name = line[3:] if axis == "gw" else line
            for src, a in d.items():
                a = np.asarray(a)
                a = a if a.shape[1] == len(qs) else a[:, qs]
                N, K = a.shape
                frames.append(
                    pd.DataFrame(
                        {
                            "entry": entry,
                            "side": "china",
                            "axis": axis,
                            "level": lev,
                            "line": name,
                            "source": "" if src == "total" else src,
                            "seed": np.repeat(ids[:, 0], K),
                            "i": np.repeat(ids[:, 1], K),
                            "quarter": np.tile(labels, N),
                            "q_index": np.tile(np.arange(K), N),
                            "value": a.reshape(-1),
                            "status": "provisional" if axis == "gw" or (src != "total" and (line.startswith("in_use") or not sok)) else "ok",
                            "grade": sg if src != "total" else "",
                            "derived": axis == "gw",
                            "allocated": line.startswith("in_use") and src != "total",
                        }
                    )
                )
    return pd.concat(frames, ignore_index=True)
