"""toolmaker_revenue (SPEC_v1 §3a, lane B3): the China revenue a Western toolmaker loses when a policy cuts its tools, spare parts
or servicing to China, gross and net of the tools it re-sells to other customers, by firm, year and draw.

The other direction of dollar.py's toolmaker firm lines (RC4: China's retaliation starves the toolmakers of parts, so tools are not
made). Here the West's own policy stops the sale; the firms are the same five plus the others the evidence allows (FIRMS).

Per firm f (home lever L_f), per draw and grid step t (dt_q quarters long), in USD millions: each firm's latest fiscal year,
nominal, at the 2025 average exchange rates ("2025 prices" below means this; the fiscal years end between Oct 2025 and Jun 2026):
  R      = tm.<f>.china_rev / fx                                  the firm's China revenue a year, no-shock (latest fiscal year)
  R_svc  = R x s x rel        R_sys = R x (1 - s x rel)           s = tm.<f>.svc_share (service share of the firm's revenue),
                                                                  rel = tm.<f>.svc_china_rel (China's share of the service line over
                                                                  China's share of all revenue: ASML 0.18 / 0.29)
  gross_system(t)  = R_sys dt/4 x sum_g w_g x tool(g, L_f, t)     w_g = tm.<f>.w.<g> (g a china-core tool group), other = 1 - sum
  gross_service(t) = R_svc dt/4 x [(1 - p) x svc(L_f, t) + p x part(L_f, t)]     p = tm.svc_parts_share (spares in the service line)
  phase(t) = 1 while tau(t) < B_f, then 1 - (tau(t) - B_f) / B_f down to 0     the backlog binds for B_f years from the cut
                                                                  (B_f = tm.<f>.backlog_years), then drains over as long again (D-B3-02a)
  d(t)   = d_lr + (d_bl - d_lr) x phase(t)                        the share of the lost China tools re-sold elsewhere: d_bl, flat, while
                                                                  the backlog binds, then running off to the long-run d_lr
  uplift(t) = u x phase(t)                                        revenue uplift on the re-sold slots (the 192 expert: a better tool at
                                                                  a higher price, a mix shift; or a premium)
  displaced(t)     = gross_system(t) x d(t) x (1 + uplift(t))     revenue regained (D-B3-02: servicing is not displaced)
  net_system(t)    = gross_system(t) - displaced(t)               negative where d x (1 + uplift) > 1: revenue goes up (192 claim 10)
  net(t)           = net_system(t) + gross_service(t)
  deliveries_not_made_share(t) = gross_system(t) x (1 - d(t)) / (S_f dt/4)   the share of the firm's tool deliveries (all customers) not made;
                                                                  S_f = tm.<f>.sys_rev / fx, the firm's system revenue a year
Lines (never summed across lines): gross_system, gross_service, gross, displaced, net_system, net (USD bn a year),
deliveries_not_made_share (a share; not dollar.py's knock-on share, whose denominator is the five firms' total revenue).

Never summed with dollar.py's toolmaker firm lines (firm_loss, RC4) for the same firm (D-B3-06): in a policy + retaliation combo a
China-bound tool the policy stops and the parts shortfall would not have let the firm build is in both. Pass `buildable` (per firm,
1 - the firm's parts-shortfall share in each step, from dollar.py) and the system lines count only the tools still buildable; without
it the combo's toolmaker_revenue cells are provisional.

The cuts (what A0 hands over from the china core, per draw and step; arrays (n, T) or (T,), values in [0, 1]):
  "tool:<g>:<L>"   the share of lever L's vendors' tool deliveries to China in core group g that the policy stops: the core's
                   cut(L, "tool:<g>:<L>") (china.py), WITHOUT the china_pre_cut factor new_g: the firms' observed China revenue
                   already excludes what the controls in force stop (D-B3-01). Fallbacks: "tool:<g>", then "tool:other:<L>".
  "tool:other:<L>" the same for the firm's tools in no core group (deposition, cleaning, metrology, ...): cut(L, "tool:other"),
                   i.e. the lever's own cut with its timing, leakage and relief.
  "service:<L>"    the share of lever L's OEM servicing of China's installed tools newly denied: the core's servicing bite
                   cut(L, "tool:<g>", "service") x the covered share (service_cover) x rest_of, averaged over groups by fleet,
                   or per group as "service:<g>:<L>" (preferred when given; weighted by w_g like the tools).
  "part:<L>"       the share of lever L's spare-part flow to China stopped (cut(L, "part:<name>", "part")); defaults to service:<L>.
A key missing (and no fallback) is a zero cut. tau(t) = years since the first step with a nonzero tool cut of the firm's lever in
that draw (the backlog clock); B_f = 0 means no backlog phase.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARAMS = ROOT / "params_econ" / "toolmaker_revenue.csv"
FX_ROWS = {"EUR": "rc.price.fx2025.nl", "JPY": "rc.price.fx2025.jp"}
GROUPS = ("litho", "etch", "track", "hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")     # the china core's tool groups
LINES = ("gross_system", "gross_service", "gross", "displaced", "net_system", "net", "deliveries_not_made_share")


@dataclass(frozen=True)
class Firm:
    lever: str          # the china core's lever whose cut reaches the firm's sales (its home country's controls)
    currency: str       # the currency of its filings (tm.<f>.china_rev, tm.<f>.sys_rev)
    country: str        # home country (grid dimension)


# The five of dollar.py's toolmakers (spec/cases.yaml: toolmakers) first, then the others the evidence allows.
FIRMS: dict[str, Firm] = {
    "asml": Firm("NL", "EUR", "NL"),
    "tel": Firm("JP", "JPY", "JP"),
    "amat": Firm("US", "USD", "US"),
    "lam": Firm("US", "USD", "US"),
    "kla": Firm("US", "USD", "US"),
    "screen": Firm("JP", "JPY", "JP"),
    "kokusai": Firm("JP", "JPY", "JP"),
    "canon": Firm("JP", "JPY", "JP"),
    "nikon": Firm("JP", "JPY", "JP"),
    "asmi": Firm("NL", "EUR", "NL"),
}


def _arr(x, n: int, T: int) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.ndim == 0:
        a = np.full(T, float(a))
    return np.broadcast_to(a.reshape(1, T) if a.ndim == 1 else a, (n, T))


def _get(cuts: Mapping[str, np.ndarray], keys: list[str], n: int, T: int) -> np.ndarray:
    for k in keys:
        if k in cuts:
            v = _arr(cuts[k], n, T)
            if np.any((v < -1e-12) | (v > 1 + 1e-12)):
                raise ValueError(f"cut {k} outside [0, 1]")
            return v
    return np.zeros((n, T))


def tool_cut(cuts, g: str, lever: str, n: int, T: int) -> np.ndarray:
    keys = [f"tool:{g}:{lever}", f"tool:{g}", f"tool:other:{lever}"] if g != "other" else [f"tool:other:{lever}"]
    return _get(cuts, keys, n, T)


def weights(P: Mapping[str, np.ndarray], f: str, n: int) -> dict[str, np.ndarray]:
    """The firm's China system sales by core group, the rest under 'other' (never below 0: the group rows are checked to sum <= 1)."""
    w = {g: np.asarray(P[f"tm.{f}.w.{g}"], dtype=np.float64) * np.ones(n) for g in GROUPS if f"tm.{f}.w.{g}" in P}
    tot = np.sum(list(w.values()), axis=0) if w else np.zeros(n)
    if np.any(tot > 1 + 1e-9):
        raise ValueError(f"{f}: group weights sum above 1")
    w["other"] = 1.0 - tot
    return w


def years_of(quarters: np.ndarray) -> np.ndarray:
    return np.floor(np.asarray(quarters, dtype=np.float64) + 1e-9).astype(int)


def lost_revenue(cuts: Mapping[str, np.ndarray], quarters, P: Mapping[str, np.ndarray], firms=None, dt_q: float | None = None,
                 buildable: Mapping[str, np.ndarray] | None = None
                 ) -> tuple[dict[tuple[str, str], np.ndarray], list[int]]:
    """{(firm, line): (n, Y)} and the years Y. quarters: the grid's calendar time of each step in years (2026.0, 2026.25, ...);
    P: parameter draws by name (arrays (n,) or scalars); cuts: see the module docstring. USD bn a year at 2025 prices, except
    deliveries_not_made_share (a share of the year's tool deliveries). buildable: {firm: (n, T) or (T,) in [0, 1]} (D-B3-06)."""
    q = np.asarray(quarters, dtype=np.float64)
    T = q.size
    dt = float(dt_q) if dt_q is not None else (float(np.median(np.diff(q))) * 4 if T > 1 else 1.0)
    n = max([np.size(v) for v in P.values() if np.ndim(v) > 0] + [max((np.shape(c)[0] for c in cuts.values() if np.ndim(c) == 2), default=1)])
    yr = years_of(q)
    years = sorted(set(yr.tolist()))
    def by_year(x: np.ndarray) -> np.ndarray:
        return np.stack([x[:, yr == y].sum(axis=1) for y in years], axis=1)
    rd = lambda name: np.asarray(P[name], dtype=np.float64) * np.ones(n)     # noqa: E731
    out: dict[tuple[str, str], np.ndarray] = {}
    for f in (firms or [k for k in FIRMS if f"tm.{k}.china_rev" in P]):
        fm = FIRMS[f]
        fx = rd(FX_ROWS[fm.currency]) if fm.currency in FX_ROWS else np.ones(n)
        R = rd(f"tm.{f}.china_rev") / fx
        s, rel = rd(f"tm.{f}.svc_share"), rd(f"tm.{f}.svc_china_rel")
        if np.any(s * rel > 1):
            raise ValueError(f"{f}: China's service revenue above its revenue (svc_share x svc_china_rel > 1)")
        step = dt / 4.0
        R_sys = (R * (1 - s * rel) * step).reshape(-1, 1)
        R_svc = (R * s * rel * step).reshape(-1, 1)
        L = fm.lever
        w = weights(P, f, n)
        tool = sum(w[g].reshape(-1, 1) * tool_cut(cuts, g, L, n, T) for g in w)
        if any(f"service:{g}:{L}" in cuts for g in GROUPS + ("other",)):
            svc = sum(w[g].reshape(-1, 1) * _get(cuts, [f"service:{g}:{L}", f"service:{L}"], n, T) for g in w)
        else:
            svc = _get(cuts, [f"service:{L}"], n, T)
        part = _get(cuts, [f"part:{L}"], n, T) if f"part:{L}" in cuts else svc
        p = rd("tm.svc_parts_share").reshape(-1, 1)
        g_sys = R_sys * tool
        if buildable is not None and f in buildable:
            g_sys = g_sys * _get({"b": buildable[f]}, ["b"], n, T)
        g_svc = R_svc * ((1 - p) * svc + p * part)
        # the backlog clock: years since the lever's first nonzero tool cut in the draw
        lever_cut = tool_cut(cuts, "other", L, n, T) + sum(_get(cuts, [f"tool:{g}:{L}", f"tool:{g}"], n, T) for g in GROUPS)
        on = lever_cut > 0
        first = np.where(on.any(axis=1), on.argmax(axis=1), T)
        tau = np.maximum(0.0, (np.arange(T).reshape(1, -1) - first.reshape(-1, 1)) * dt / 4.0)
        B = rd(f"tm.{f}.backlog_years").reshape(-1, 1)
        Bs = np.where(B > 0, B, 1.0)
        phase = np.where(B > 0, np.where(tau < B, 1.0, np.clip(1.0 - (tau - B) / Bs, 0.0, 1.0)), 0.0)
        d_bl, d_lr = rd(f"tm.{f}.displace_bl").reshape(-1, 1), rd("tm.displace_lr").reshape(-1, 1)
        d = d_lr + (d_bl - d_lr) * phase
        up = rd("tm.price_uplift").reshape(-1, 1) * phase
        disp = g_sys * d * (1 + up)
        S = (rd(f"tm.{f}.sys_rev") / fx * step).reshape(-1, 1)
        knock = by_year(g_sys * (1 - d)) / np.maximum(by_year(np.broadcast_to(S, (n, T))), 1e-12)
        lines = {"gross_system": g_sys, "gross_service": g_svc, "gross": g_sys + g_svc, "displaced": disp,
                 "net_system": g_sys - disp, "net": g_sys - disp + g_svc}
        for k, v in lines.items():
            out[(f, k)] = by_year(v) / 1000.0
        out[(f, "deliveries_not_made_share")] = knock
    return out, years


def summary(res: dict[tuple[str, str], np.ndarray], years: list[int], q=(0.05, 0.5, 0.95)) -> pd.DataFrame:
    """Per-draw results to the grid's summary columns (p05, p50, p95, mean) by firm, line and year."""
    rows = []
    for (f, line), v in sorted(res.items()):
        for j, y in enumerate(years):
            x = v[:, j]
            rows.append(dict(firm=f, country=FIRMS[f].country, line=line, year=y, **{f"p{int(round(k * 100)):02d}": float(np.quantile(x, k)) for k in q},
                             mean=float(x.mean())))
    return pd.DataFrame(rows)


def load_table(path: Path | str = PARAMS) -> pd.DataFrame:
    """The B3 rows plus the two 2025 exchange rates they read from params_retal (one table, drawn together)."""
    from model.core import load_params
    t = load_params(Path(path).parent)
    retal = load_params(ROOT / "params_retal")
    return pd.concat([t, retal.loc[list(FX_ROWS.values())]])


def draws(n: int = 1000, seed: int = 1, table: pd.DataFrame | None = None):
    """Draws of the B3 rows (pipeline.retal.draws.draw: configs/toy.yaml's families; one stream per row keyed by its name, so the
    shared draw index of SPEC §2 can hand the same rows over by name). Returns a mapping name -> (n,)."""
    from .draws import draw
    P = draw(load_table() if table is None else table, n=n, seed=seed)
    return {k: P[k] for k in P.centrals}


def share_negative(res: dict[tuple[str, str], np.ndarray], years: list[int], line: str = "net_system") -> dict[tuple[str, int], float]:
    """The share of draws in which a line is below zero (revenue goes up), by firm and year (checker f6ab9ec, item 3)."""
    return {(f, y): float(np.mean(v[:, j] < 0)) for (f, ln), v in res.items() if ln == line for j, y in enumerate(years)}
