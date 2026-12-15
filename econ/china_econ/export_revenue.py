"""China's export revenue lost to its own retaliation: SPEC_v1 section 3a line `export_revenue` (D-RS-B5-01..03; first pass,
grade D, status provisional).

    state step draws (tonnes still missing after rerouting, per draw x block)  ->  usd per draw (positive = a cost to China)

Components (reported side by side; net = direct + extraterritorial - price_offset):
  direct            block tonnes x phi (China-direct share, D-RS-B5-02) x China's FOB unit value of the input to that partner
  extraterritorial  block tonnes x (1 - phi) x the same unit value x chi (Chinese-content value share)
  price_offset      China's gain on what still ships (D-RS-B5-03)
Tonnes come from the v2 engine's per-draw step `after_rerouting` (G - L): rerouted tonnes are still sold by China. Tc0 / Tc3 / Tcinf
allocate missing tonnes to users and do not change them, so the line is the same for every Tc.

Draws (SPEC section 2): every random number of this module is a function of the draw id (seed, i) and a key, from a generator seeded
by (seed, crc32("china_econ.export_revenue:<key>")), so the same draw gets the same unit values in every state (common random numbers).

Inputs: data/customs_b5.csv and data/class_split.csv (written by econ.china_econ.build_customs, pinned sources), data/assumptions.csv.
No grid wiring here: callers use export_revenue() / from_step_draws() per state and seed.

CLI: python -m econ.china_econ.export_revenue --root ~/match_data/retal_v2_runs/d438 --out validation/b5/EXPORT_REVENUE_STATES.csv \
    --by-block-out validation/b5/EXPORT_REVENUE_BLOCKS.csv --coverage-out validation/b5/COVERAGE_CHECK.csv --state-coverage-out validation/b5/STATE_COVERAGE.csv
"""

from __future__ import annotations

import argparse
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
MODULE = "china_econ.export_revenue"
WINDOW_YEARS = {"months_0_3": 0.25, "months_0_6": 0.5, "year_1": 1.0, "year_2": 1.0}
COMPONENTS = ["direct_usd", "extraterritorial_usd", "price_offset_usd", "net_usd", "customs_net_usd", "excess_usd"]
BASE_YEAR = 2024
UV_YEARS = (2023, 2024, 2025)
PARTNER_MIN_USD = 1e6  # below this 2024 value the partner's unit value is too thin: the world's is used
EPISODE_FLOOR = 0.1  # D-RS-B5-03: floor on the episode's fall in China's world tonnes

# engine block input -> customs input (data/customs_b5.csv); ann58_anode_lfp is a mix (assumption lfp_share_anode_lfp)
BLOCK_INPUT = {
    "magnets_civil": "magnets",
    "magnets_defence": "magnets",
    "magnets": "magnets",
    "magnets_DyTb_SmCo": "magnets",
    "heavy_re_dy_tb": "heavy_re_dy_tb",
    "yttrium": "yttrium",
    "gallium": "gallium",
    "germanium": "germanium",
    "antimony": "antimony",
    "graphite": "graphite",
    "ann57_HoErTmEuYb": "ann57",
    "diamond_powder_710510": "diamond_powder",
    "ann58_hd_lfp": "lfp_hd",
    "ann58_anode_lfp": "anode_lfp_mix",
}
COVERAGE_YEARS = (2024, 2025)  # D-RS-B5-05: customs base for the coverage flag = the greater of these years (2025 annualised)
# states with reference step draws, and the variants listed without them (STATE_COVERAGE, D-RS-B5-05 (4)): (state, run root under d438)
STATE_LIST = (
    [(s, "runs_c_z10") for s in ("C0_S1_tolerated", "C0_S1_tolerated_origin", "C0_S4_policed", "S2_tolerated", "S2_policed", "S0q_squeezed", "S4_policed")]
    + [(s, "runs_c_c0relabel_z10") for s in ("C0_S4_policed_feed", "C0_S4_policed_relabel")]
    + [("C0_S4_policed_relabel_ev", "runs_c_c0relabel_ev_class_z10")]
    + [
        (s + "_transit_pt", "runs_c_d437pt_z10")
        for s in ("C0_S1_tolerated_origin", "C0_S1_tolerated", "C0_S4_policed", "S0q_squeezed", "S2_policed", "S2_tolerated", "S4_policed")
    ]
    + [
        (s, "")
        for s in ("S4_policed_usmag", "S0q_squeezed_usmag", "S2_policed_assemblies", "S2_tolerated_assemblies", "S2_policed_kr059", "S2_tolerated_kr059")
    ]
)
# D-RS-B5-03: (episode year, year before) per customs input; None = no episode, no offset
EPISODES = {
    "gallium": (2025, 2022),
    "germanium": (2025, 2022),  # D-RS-B5-05
    "antimony": (2025, 2024),
    "magnets": (2025, 2024),
    "heavy_re_dy_tb": (2025, 2024),
    "yttrium": (2025, 2024),
    "ann57": (2025, 2024),
    "graphite": (2025, 2024),
    "anode_graphite": (2025, 2024),
    "diamond_powder": (2026, 2025),
    "lfp_hd": None,
}


@lru_cache(maxsize=1)
def tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(customs_b5, class_split, assumptions) from data/, read once."""
    return (pd.read_csv(DATA / "customs_b5.csv"), pd.read_csv(DATA / "class_split.csv"), pd.read_csv(DATA / "assumptions.csv").set_index("name"))


def uniforms(key: str, seed: np.ndarray, i: np.ndarray) -> np.ndarray:
    """U(0, 1) per draw id (seed, i) for this module and key; independent of how many draws are asked for or in what order."""
    seed, i = np.asarray(seed, dtype=np.int64), np.asarray(i, dtype=np.int64)
    out = np.empty(seed.shape, dtype=np.float64)
    k = zlib.crc32(f"{MODULE}:{key}".encode())
    for s in np.unique(seed):
        m = seed == s
        out[m] = np.random.default_rng([int(s), k]).random(int(i[m].max()) + 1)[i[m]]
    return out


def _annual(c: pd.DataFrame, inp: str, partner: str) -> pd.DataFrame:
    """Rows of one input and partner by year, kg and value annualised (a part year x 12 / months; an annual record counts as 12)."""
    r = c[(c.input == inp) & (c.partner == partner)].groupby("year")[["value_usd", "kg", "months"]].agg({"value_usd": "sum", "kg": "sum", "months": "max"})
    f = 12 / r.months.where(r.months > 1, 12).clip(lower=1)
    return pd.DataFrame({"value_usd": r.value_usd * f, "kg": r.kg * f})


def uv_range(inp: str, partner: str) -> tuple[float, float, str]:
    """China's FOB unit value (USD/kg) range for one input and partner: the least and greatest annual unit value of 2023-2025; the
    world's when the partner bought < USD 1m in 2024. ann57: the range spans its three lines' 2024 world unit values."""
    c = tables()[0]
    if inp == "ann57":
        w = c[(c.input == inp) & (c.partner == "WLD") & (c.year == BASE_YEAR) & (c.kg > 0)]
        return float(w.uv_usd_per_kg.min()), float(w.uv_usd_per_kg.max()), "WLD lines " + "/".join(w.lines.astype(str))
    a = _annual(c, inp, partner)
    who = partner
    if a.value_usd.get(BASE_YEAR, 0.0) < PARTNER_MIN_USD:
        a, who = _annual(c, inp, "WLD"), "WLD"
    a = a[a.index.isin(UV_YEARS) & (a.kg > 0)]
    uv = a.value_usd / a.kg
    return float(uv.min()), float(uv.max()), who


def premium_params(inp: str) -> tuple[float, float, float, float]:
    """(max(0, r - 1), f_episode, China's 2024 world export value USD, 2024 world kg) for one customs input (D-RS-B5-03)."""
    w = (
        _annual(tables()[0], inp, "WLD")
        if inp != "ann57"
        else tables()[0][(tables()[0].input == inp) & (tables()[0].partner == "WLD")].groupby("year")[["value_usd", "kg"]].sum()
    )
    v0, k0 = float(w.value_usd.get(BASE_YEAR, 0.0)), float(w.kg.get(BASE_YEAR, 0.0))
    ep = EPISODES.get(inp)
    if ep is None or ep[0] not in w.index or ep[1] not in w.index or w.kg[ep[0]] <= 0 or w.kg[ep[1]] <= 0:
        return 0.0, 1.0, v0, k0
    r = (w.value_usd[ep[0]] / w.kg[ep[0]]) / (w.value_usd[ep[1]] / w.kg[ep[1]])
    f_ep = max(EPISODE_FLOOR, 1 - w.kg[ep[0]] / w.kg[ep[1]])
    return max(0.0, float(r) - 1), float(f_ep), v0, k0


def customs_base_kg(inp: str, partner: str) -> float:
    """China's own recorded exports of a customs input to a partner, kg a year: the greater of 2024 and 2025 (annualised); D-RS-B5-05."""
    a = _annual(tables()[0], inp, partner)
    return float(max([a.kg.get(y, 0.0) for y in COVERAGE_YEARS] + [0.0]))


def _assume(name: str, seed, i) -> np.ndarray:
    """Per-draw uniform draw of an assumptions.csv row between its low and high."""
    a = tables()[2].loc[name]
    return a.low + (a.high - a.low) * uniforms(name, seed, i)


def phi_for(state: str, country: str, inp: str) -> float:
    """The China-direct share phi of one state block (data/class_split.csv; D-RS-B5-02)."""
    cs = tables()[1]
    r = cs[(cs.state == state) & (cs.country == country) & (cs.input == inp)]
    if r.empty:
        raise KeyError(f"no class split for {state} {country}.{inp} (data/class_split.csv)")
    return float(r.phi_direct.iloc[0])


def export_revenue(
    state: str, missing_t: np.ndarray, block_country, block_input, seed, i, window: str = "year_1", phi: np.ndarray | None = None, by_block: bool = False
) -> pd.DataFrame:
    """usd per draw for one state.

    missing_t: [draws x blocks] tonnes still missing after rerouting in `window` (the engine's step/after_rerouting/<window>);
    block_country / block_input: the blocks' labels in column order; seed, i: the draw ids (arrays of length draws);
    phi: optional [draws x blocks] China-direct share per draw (else the state's expected class mix, data/class_split.csv).
    Returns one row per draw (seed, i, the four components), or with by_block=True one row per draw x block (country, input, sector =
    the customs input) without the price offset, which is per input (its rows have country blank)."""
    missing_t = np.asarray(missing_t, dtype=np.float64)
    n, b = missing_t.shape
    seed, i = np.broadcast_to(np.asarray(seed), (n,)), np.broadcast_to(np.asarray(i), (n,))
    if window not in WINDOW_YEARS:
        raise ValueError(f"window {window} not in {list(WINDOW_YEARS)}")
    if np.any(missing_t < -1e-9):
        raise ValueError("negative missing tonnes")
    t = np.clip(missing_t, 0, None) * 1000.0  # kg
    ph = np.column_stack([np.full(n, phi_for(state, c, k)) for c, k in zip(block_country, block_input)]) if phi is None else np.asarray(phi)
    direct, extra, dkg = np.zeros((n, b)), np.zeros((n, b)), np.zeros((n, b))
    base = np.zeros(b)
    direct_kg_by_input: dict[str, np.ndarray] = {}
    direct_usd_by_input: dict[str, np.ndarray] = {}
    sector = []
    for j, (cty, blk) in enumerate(zip(block_country, block_input)):
        ci = BLOCK_INPUT[blk]
        sector.append(ci)
        if ci == "anode_lfp_mix":  # S2 Ann. 58: anode graphite and HD-LFP cathode
            w = _assume("lfp_share_anode_lfp", seed, i)
            parts = [("anode_graphite", 1 - w), ("lfp_hd", w)]
        else:
            parts = [(ci, np.ones(n))]
        for pin, share in parts:
            lo, hi, _ = uv_range(pin, cty)
            uv = lo + (hi - lo) * uniforms(f"uv:{pin}:{cty}", seed, i)
            chi = _assume("chi_magnets" if pin == "magnets" else "chi_other", seed, i)
            kg_d = t[:, j] * ph[:, j] * share
            direct[:, j] += kg_d * uv
            dkg[:, j] += kg_d
            base[j] += customs_base_kg(pin, cty) * (share.mean() if ci == "anode_lfp_mix" else 1.0)
            extra[:, j] += t[:, j] * (1 - ph[:, j]) * share * uv * chi
            direct_kg_by_input[pin] = direct_kg_by_input.get(pin, 0) + kg_d
            direct_usd_by_input[pin] = direct_usd_by_input.get(pin, 0) + kg_d * uv
    yrs = WINDOW_YEARS[window]
    offset = {}
    for pin, kg_d in direct_kg_by_input.items():
        prem, f_ep, v0, k0 = premium_params(pin)
        f_state = np.minimum(1.0, (kg_d / yrs) / max(k0, 1.0) / f_ep)
        p = uniforms(f"premium:{pin}", seed, i) * prem * f_state
        offset[pin] = p * np.clip(v0 * yrs - direct_usd_by_input[pin], 0, None)
    off_total = sum(offset.values()) if offset else np.zeros(n)
    yrs_kg = dkg / WINDOW_YEARS[window]  # annualised direct kg
    with np.errstate(divide="ignore", invalid="ignore"):
        over = np.where(yrs_kg > 0, np.clip(1 - base[None, :] / yrs_kg, 0, None), 0.0)
    excess = direct * over  # usd on direct tonnes above China's own recorded exports
    if by_block:
        rows = [
            pd.DataFrame(
                dict(
                    seed=seed,
                    i=i,
                    country=c,
                    input=k,
                    sector=s,
                    direct_usd=direct[:, j],
                    extraterritorial_usd=extra[:, j],
                    price_offset_usd=0.0,
                    excess_usd=excess[:, j],
                    direct_t=yrs_kg[:, j] / 1000,
                    customs_base_t=base[j] / 1000,
                )
            )
            for j, (c, k, s) in enumerate(zip(block_country, block_input, sector))
        ]
        rows += [
            pd.DataFrame(
                dict(
                    seed=seed,
                    i=i,
                    country="",
                    input="",
                    sector=pin,
                    direct_usd=0.0,
                    extraterritorial_usd=0.0,
                    price_offset_usd=v,
                    excess_usd=0.0,
                    direct_t=0.0,
                    customs_base_t=np.nan,
                )
            )
            for pin, v in offset.items()
        ]
        out = pd.concat(rows, ignore_index=True)
        out["net_usd"] = out.direct_usd + out.extraterritorial_usd - out.price_offset_usd
        out["customs_net_usd"] = out.direct_usd - out.price_offset_usd
        return out
    d, x = direct.sum(axis=1), extra.sum(axis=1)
    return pd.DataFrame(
        dict(
            seed=seed,
            i=i,
            direct_usd=d,
            extraterritorial_usd=x,
            price_offset_usd=off_total,
            net_usd=d + x - off_total,
            customs_net_usd=d - off_total,
            excess_usd=excess.sum(axis=1),
        )
    )


def from_step_draws(npz: Path, state: str, seed: int, window: str = "year_1", by_block: bool = False) -> pd.DataFrame:
    """export_revenue() on one V2_STEP_DRAWS_*.npz (the engine's per-draw steps for one state and seed; draw i = row i)."""
    z = np.load(npz)
    m = z[f"step/after_rerouting/{window}"]
    return export_revenue(state, m, z["block_country"], z["block_input"], np.full(m.shape[0], seed), np.arange(m.shape[0]), window, by_block=by_block)


def summarise(df: pd.DataFrame) -> dict:
    """p05 / p50 / p95 / mean of each component over the draws, in million USD."""
    out = {}
    for c in COMPONENTS:
        x = df[c].to_numpy() / 1e6
        out |= {
            f"{c[:-4]}_p05_musd": np.percentile(x, 5),
            f"{c[:-4]}_p50_musd": np.percentile(x, 50),
            f"{c[:-4]}_p95_musd": np.percentile(x, 95),
            f"{c[:-4]}_mean_musd": x.mean(),
        }
    return out


def _cover_note(state: str, country: str, inp: str) -> str:
    """The coverage check's note for a block whose customs base is known to be thin (blank otherwise)."""
    if state.startswith("S4") and country == "US" and inp == "ann58_hd_lfp":
        return "state input not supported by China's own customs (CN8 28429040: 45 t to the US in 2024); passed to A2; flagged, not capped"
    if inp == "diamond_powder_710510":
        return "2024 is an HS6 annual record; CN8 lines start 2025, so the base is the greater of 2024 and 2025"
    if inp in ("gallium", "germanium", "antimony"):
        return "via_third / feedstock_third classes ship to third countries, so China-to-partner customs understates the base"
    return ""


def _q(x, p):
    """The p-th percentile of x as a float."""
    return float(np.percentile(np.asarray(x, dtype=float), p))


def main() -> None:
    """Command line: export_revenue per state from the run roots' step draws, with the by-block and coverage tables."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True, help="the d438 directory holding the run roots (runs_c_z10/seed<k>/<state>/...)")
    ap.add_argument("--states", nargs="+", default=None, help="default: every state of STATE_LIST with step draws")
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    ap.add_argument("--windows", nargs="+", default=["year_1", "year_2"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--by-block-out", type=Path, default=None)
    ap.add_argument("--coverage-out", type=Path, default=None, help="block x window: direct tonnes vs China's own recorded exports")
    ap.add_argument("--state-coverage-out", type=Path, default=None, help="every state of STATE_LIST: computed or not_built, and why")
    a = ap.parse_args()
    npz = "V2_STEP_DRAWS_LINESUB-sub.npz"
    has = {s: bool(r) and all((a.root / r / f"seed{k}" / s / npz).exists() for k in a.seeds) for s, r in STATE_LIST}
    roots = dict(STATE_LIST)
    states = a.states or [s for s, _ in STATE_LIST if has[s]]
    rows, blocks, cover = [], [], []
    for s in states:
        for w in a.windows:
            parts, bparts = [], []
            for k in a.seeds:
                f = a.root / roots[s] / f"seed{k}" / s / npz
                parts.append(from_step_draws(f, s, k, w))
                bparts.append(from_step_draws(f, s, k, w, by_block=True))
            df = pd.concat(parts, ignore_index=True)
            bb = pd.concat(bparts, ignore_index=True)
            blk = bb[bb.country != ""]
            ratio = blk.direct_t / blk.customs_base_t.where(blk.customs_base_t > 0)
            g = blk.assign(ratio=ratio.fillna(np.inf)).groupby(["country", "input"])
            med, dt = g.ratio.median(), g.direct_t.median()
            flagged = [
                f"{c}.{k} x{v:.1f}" if np.isfinite(v) else f"{c}.{k} (no {'/'.join(map(str, COVERAGE_YEARS))} record to this partner)"
                for (c, k), v in med.items()
                if dt[(c, k)] > 0 and v > 1
            ]
            rows.append(
                dict(
                    state=s,
                    window=w,
                    draws=len(df),
                    share_net_negative=float((df.net_usd < 0).mean()),
                    **summarise(df),
                    blocks_over_customs=len(flagged),
                    flagged_blocks="; ".join(flagged),
                    excess_share_of_direct_p50=float(np.nanpercentile((df.excess_usd / df.direct_usd.where(df.direct_usd > 0)).to_numpy(), 50))
                    if (df.direct_usd > 0).any()
                    else 0.0,
                    line="export_revenue",
                    side="china",
                    grade="D",
                    status="provisional",
                    run_root=str(a.root / roots[s]),
                    tc="Tc0=Tc3=Tcinf (tonnes do not depend on Tc)",
                    lines_note="net = direct + extraterritorial - price_offset; customs_net = direct - price_offset (China's customs "
                    "revenue); extraterritorial = Chinese content in foreign-made goods (its own line); excess = usd on "
                    "direct tonnes above China's own recorded exports (a flag, not a cap)",
                )
            )
            for (c, k, sec), q in bb.groupby(["country", "input", "sector"], dropna=False):
                rec = dict(state=s, window=w, country=c, input=k, sector=sec, **summarise(q))
                if c != "":
                    b0, d50 = float(q.customs_base_t.iloc[0]), _q(q.direct_t, 50)
                    r50 = _q(q.direct_t / b0, 50) if b0 > 0 else float("nan")  # blank: no recorded exports to this partner
                    rec |= dict(direct_t_p50=d50, customs_base_t=b0, customs_ratio_p50=r50, over_customs=bool(d50 > 0 and (b0 <= 0 or r50 > 1)))
                    cover.append(
                        {
                            kk: rec[kk]
                            for kk in (
                                "state",
                                "window",
                                "country",
                                "input",
                                "sector",
                                "direct_t_p50",
                                "customs_base_t",
                                "customs_ratio_p50",
                                "over_customs",
                                "excess_p50_musd",
                                "direct_p50_musd",
                            )
                        }
                        | dict(note=_cover_note(s, c, k))
                    )
                blocks.append(rec)
    pd.DataFrame(rows).to_csv(a.out, index=False, float_format="%.6g")
    if a.by_block_out:
        pd.DataFrame(blocks).to_csv(a.by_block_out, index=False, float_format="%.6g")
    if a.coverage_out:
        pd.DataFrame(cover).to_csv(a.coverage_out, index=False, float_format="%.6g")
    if a.state_coverage_out:
        pd.DataFrame(
            [
                dict(
                    state=s,
                    run_root=r,
                    per_draw_step_draws="yes" if has[s] else "no",
                    status="provisional" if s in states else "not_built",
                    note=f"computed (seeds {a.seeds[0]}-{a.seeds[-1]})"
                    if s in states
                    else (
                        "no per-draw step arrays in the run (V2_STEPS quantiles / class draws only); computable when A2 / econ-west "
                        "re-run it with D435_STEP_DRAWS=1"
                        if r
                        else "no reference run on this machine; class_split.csv also needs the variant YAML"
                    ),
                )
                for s, r in STATE_LIST
            ]
        ).to_csv(a.state_coverage_out, index=False)
    print(
        pd.DataFrame(rows)[
            [
                "state",
                "window",
                "net_p05_musd",
                "net_p50_musd",
                "net_p95_musd",
                "customs_net_p50_musd",
                "direct_p50_musd",
                "extraterritorial_p50_musd",
                "price_offset_p50_musd",
                "excess_p50_musd",
                "blocks_over_customs",
            ]
        ]
        .round(1)
        .to_string()
    )


if __name__ == "__main__":
    main()
