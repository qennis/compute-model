"""Lane B5 inputs (D-RS-B5-01..03): China's own customs record of the controlled goods, and each v2 state block's China-direct share.

Reads (pinned by sha256 in data/PINS.csv; refuses on a mismatch):
- the retaliation v2 trade panel (notes/retal_v2/TRADE_PANEL/trade_panel.parquet, built by retal_v2 pipeline/retal/trade/build_panel.py;
  every row carries its raw file and that file's sha256);
- the v2 state YAMLs (retal_v2 pipeline/retal/states_v2/<state>.yaml, the files the runs_c_z10 MANIFESTs hash).

Writes:
- data/customs_b5.csv: reporter China, exports, per input (its CN8 lines, below) x partner (US, JP, KR, NL, TW and WLD = the sum over
  country partners) x year 2022-2026: value_usd, kg, unit value, rows, the source details and the raw files' sha256s. One row per
  (line, partner, month) is kept, by source priority (Comtrade tariff line via the spliced China file, then Comtrade tariff line, then
  GACC portal via the spliced file, then the GACC manual pulls; an HS6 Comtrade annual record only for diamond powder 2024, which has no
  CN8 record that year). 2026 runs to the panel's last month (September / October).
- data/class_split.csv: per state x block (country x input): phi (China-direct share, D-RS-B5-02), the class lists, the state sha256.
- with --claims PATH: the B5 claims for the ingest script (CONVENTIONS section 1).

Usage: python -m econ.china_econ.build_customs [--panel PATH] [--states DIR] [--claims PATH]
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import pandas as pd
import yaml
from pipeline.paths import data_dir

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
PANEL = data_dir() / "retal_v2_inputs/notes/retal_v2/TRADE_PANEL/trade_panel.parquet"
STATES_DIR = data_dir() / "retal_v2/pipeline/retal/states_v2"
STATES = ["C0_S1_tolerated", "C0_S1_tolerated_origin", "C0_S4_policed", "S2_tolerated", "S2_policed", "S0q_squeezed", "S4_policed"]
PARTNERS = {"US": "USA", "JP": "JPN", "KR": "KOR", "NL": "NLD", "TW": "TWN"}
YEARS = ["2022", "2023", "2024", "2025", "2026"]

# Input -> China's CN8 export lines. Magnets, Ga, Ge, Dy, Tb, Y: the retal v2 S4 / GACC_FOLD item definitions (S4/scripts/build_exports.py).
# Sb: metal, powder, oxide. Graphite: S4's "natural flake HS250410 + artificial HS380110" at CN8 (plus 25049000 other natural).
# Ann. 57 (Ho, Er, Tm, Eu, Yb): no exclusive line for most; Eu oxide (28469014), Ho metal (28053019, panel concordance) and unlisted RE
# oxides (28469019) bracket the unit value (UV_LINES_SEPARATE: the range spans the lines' unit values, not their pooled one).
# Ann. 58: LFP cathode line 28429040 (>= 2.5 g/cm3, >= 156 mAh/g); S2's ann58_anode_lfp mixes it with artificial graphite 38011000.
# Diamond powder: 71051020 (synthetic) + 71051010 (natural) from 2025; 2024 only as HS6 710510 (Comtrade annual).
LINES: dict[str, list[str]] = {
    "magnets": ["85051110"],
    "heavy_re_dy_tb": ["28053012", "28469015", "28469032", "28469094", "28053013", "28469016", "28469021", "28469031", "28469093"],
    "yttrium": ["28053017", "28469011", "28469026", "28469036", "28469046", "28469096"],
    "gallium": ["81129290", "81129990"],
    "germanium": ["81129210", "81129910"],
    "antimony": ["81101010", "81101020", "28258000"],
    "graphite": ["25041010", "25041091", "25041099", "25049000", "38011000"],
    "ann57": ["28469014", "28053019", "28469019"],
    "lfp_hd": ["28429040"],
    "anode_graphite": ["38011000"],
    "diamond_powder": ["71051010", "71051020", "710510"],
}
UV_LINES_SEPARATE = {"ann57"}
PRIORITY = [
    "Comtrade tariff line CHN via china_monthly_spliced",
    "tariff line",
    "GACC portal (hand download) via china_monthly_spliced",
    "GACC stats.customs.gov.cn manual pull (gacc_manual_20261125)",
    "GACC stats.customs.gov.cn manual pull (gacc_manual_20261125b)",
]

# D-RS-B5-02: extraterritorial classes (foreign-made goods with Chinese content; plants abroad). Everything else is China-direct.
EXTRA_ANYWHERE = {"china_owned_abroad", "china_owned_hub"}
EXTRA_S4_MAGNETS = {"reexport_third", "art4_enduse", "fm_dytb_civilian", "fm_watch", "fm_other_civilian", "assemblies_item4", "military", "listed"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_pins(paths: dict[str, Path]) -> None:
    pins = pd.read_csv(DATA / "PINS.csv").set_index("name")
    for name, p in paths.items():
        got = sha256(p)
        if got != pins.loc[name, "sha256"]:
            raise SystemExit(f"pin mismatch: {name} {p} sha256 {got} != {pins.loc[name, 'sha256']}")


def load_panel(path: Path) -> pd.DataFrame:
    p = pd.read_parquet(path)
    codes = sorted({c for v in LINES.values() for c in v})
    x = p[(p.reporter == "CHN") & (p.flow == "export") & p.hs_code.isin(codes) & (p.partner_type == "country") & (p.partner != "CHN")].copy()
    m = x[(x.period_type == "M") & x.source_detail.isin(PRIORITY)].copy()
    m["prio"] = m.source_detail.map({s: i for i, s in enumerate(PRIORITY)})
    m = m.sort_values("prio").drop_duplicates(["hs_code", "partner", "period"], keep="first")
    m["year"] = m.period.str[:4]
    # diamond powder 2024: Comtrade HS6 annual (preview/final, netWgt as reported, not estimated)
    a = x[(x.period_type == "A") & (x.hs_code == "710510") & (x.period == "2024") & (x.source_detail == "preview/final")].copy()
    a["year"] = a.period
    a = a.drop_duplicates(["partner"], keep="first")
    return pd.concat([m, a], ignore_index=True)


def customs_table(rows: pd.DataFrame) -> pd.DataFrame:
    out = []
    for inp, codes in LINES.items():
        r = rows[rows.hs_code.isin(codes) & rows.year.isin(YEARS)]
        groups = [(c, r[r.hs_code == c]) for c in codes] if inp in UV_LINES_SEPARATE else [("+".join(codes), r)]
        for lines, rr in groups:
            for pname, iso in [*PARTNERS.items(), ("WLD", None)]:
                q = rr if iso is None else rr[rr.partner == iso]
                for y in YEARS:
                    s = q[q.year == y]
                    v, kg = float(s.value_usd.sum()), float(s.qty_kg.sum())
                    out.append(
                        dict(
                            input=inp,
                            lines=lines,
                            partner=pname,
                            year=int(y),
                            value_usd=v,
                            kg=kg,
                            uv_usd_per_kg=v / kg if kg > 0 else float("nan"),
                            months=int(s.period.nunique()),
                            rows=len(s),
                            sources="; ".join(sorted(s.source_detail.unique())),
                            raw_sha256=";".join(sorted({str(h)[:16] for h in s.source_file_sha256.dropna().unique()})),
                        )
                    )
    return pd.DataFrame(out)


def _mid(v) -> float:
    if isinstance(v, dict):
        if "p05" in v:
            return (float(v["p05"]) + float(v["p95"])) / 2
        if "mode" in v:  # PERT (lambda 4) mean
            return (float(v["min"]) + 4 * float(v["mode"]) + float(v["max"])) / 6
        return float(v.get("value", 0))
    if isinstance(v, (list, tuple)):
        return (float(v[0]) + float(v[1])) / 2
    return float(v)


def is_extraterritorial(state: str, inp: str, cls: str) -> bool:
    if cls in EXTRA_ANYWHERE or inp == "magnets_DyTb_SmCo":
        return True
    return state.startswith("S4") and inp.startswith("magnets") and cls in EXTRA_S4_MAGNETS


def class_split(states_dir: Path) -> pd.DataFrame:
    out = []
    for s in STATES:
        f = states_dir / f"{s}.yaml"
        st = yaml.safe_load(f.read_text())
        for cty, ins in st["countries"].items():
            for inp, spec in ins.items():
                d = x = 0.0
                dl, xl = [], []
                for cls, c in spec.get("buyer_classes", {}).items():
                    w = _mid(c.get("O", 0)) * _mid(c.get("reach", 1)) * (1 - _mid(c.get("approval", 0)))
                    if is_extraterritorial(s, inp, cls):
                        x += w
                        xl.append(cls)
                    else:
                        d += w
                        dl.append(cls)
                out.append(
                    dict(
                        state=s,
                        country=cty,
                        input=inp,
                        phi_direct=d / (d + x) if d + x > 0 else 1.0,
                        w_direct=d,
                        w_extra=x,
                        direct_classes=" ".join(dl),
                        extra_classes=" ".join(xl),
                        state_sha256=sha256(f),
                    )
                )
    return pd.DataFrame(out)


def claims(tab: pd.DataFrame, rows: pd.DataFrame, panel_sha: str) -> list[dict]:
    """One grade-A claim per input: China's 2024 exports (world and the five partners) and the world unit value by year; quote = the
    largest 2024 panel record of the input (its raw file and that file's sha256 in page_or_figure)."""
    base = dict(
        uncertainty_type="point",
        as_of="2026-10",
        source_type="customs statistics",
        provenance="official",
        url="local:retal_v2/TRADE_PANEL/trade_panel.parquet",
        date="2026-11-26",
        verifier_status="unverified",
    )
    out = []
    for k, (inp, codes) in enumerate(LINES.items(), start=1):
        t = tab[tab.input == inp]
        w = t[t.partner == "WLD"].groupby("year")[["value_usd", "kg"]].sum()
        p24 = t[t.year == 2024].groupby("partner")[["value_usd", "kg"]].sum()
        r24 = rows[rows.hs_code.isin(codes) & (rows.year == "2024")].sort_values("value_usd", ascending=False)
        top = r24.iloc[0] if len(r24) else None
        quote = (
            ""
            if top is None
            else f"reporter=CHN partner={top.partner} flow=export hs_code={top.hs_code} period={top.period} "
            f"value_usd={top.value_usd:.0f} qty_kg={top.qty_kg:.0f} source={top.source} source_detail={top.source_detail}"
        )
        uv = "; ".join(f"{y} {w.loc[y, 'value_usd'] / w.loc[y, 'kg']:.2f}" for y in w.index if w.loc[y, "kg"] > 0)
        part = "; ".join(f"{pp} USD {p24.loc[pp, 'value_usd'] / 1e6:.2f}m / {p24.loc[pp, 'kg'] / 1e3:.1f} t" for pp in p24.index)
        out.append(
            {
                **base,
                "claim_id": f"XB5-{k:03d}",
                "item": f"customs / CHN exports / {inp} ({'+'.join(codes)})",
                "quantity": f"China's exports of {inp} (CN8 lines {'+'.join(codes)}), 2024 by partner: {part}. World FOB unit value "
                f"USD/kg by year (2026 to the panel's last month): {uv}",
                "value": f"{p24.loc['WLD', 'value_usd'] / 1e6:.3f}" if "WLD" in p24.index else "",
                "unit": "USD million/yr",
                "source_title": "China customs exports (UN Comtrade tariff line, reporter China, 2022-2024; GACC portal 2025-2026), "
                f"retaliation v2 trade panel trade_panel.parquet sha256 {panel_sha}",
                "page_or_figure": "" if top is None else f"panel row_id {int(top.row_id)}; raw file {top.source_file} sha256 {top.source_file_sha256}",
                "quote": quote,
                "grade": "A",
                "derivation": "sums over country partners (partner China and group codes left out) of the panel's monthly records, one "
                "record per line x partner x month by source priority (econ/china_econ/build_customs.py PRIORITY); unit value = value / "
                "kg. Table: econ/china_econ/data/customs_b5.csv.",
                "notes": "Lane B5 (D-RS-B5-01). Values FOB, USD as reported. "
                + ("Ann. 57 elements have no exclusive lines; the three lines bracket the unit value." if inp == "ann57" else ""),
            }
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", type=Path, default=PANEL)
    ap.add_argument("--states", type=Path, default=STATES_DIR)
    ap.add_argument("--claims", type=Path, default=None)
    a = ap.parse_args()
    check_pins({"trade_panel": a.panel, **{f"state:{s}": a.states / f"{s}.yaml" for s in STATES}})
    rows = load_panel(a.panel)
    tab = customs_table(rows)
    tab.to_csv(DATA / "customs_b5.csv", index=False, float_format="%.6g")
    cs = class_split(a.states)
    cs.to_csv(DATA / "class_split.csv", index=False, float_format="%.6g")
    print(f"customs_b5.csv {len(tab)} rows; class_split.csv {len(cs)} rows")
    if a.claims:
        from pipeline.evidence.ingest import TEMPLATE_COLUMNS

        pd.DataFrame(claims(tab, rows, sha256(a.panel))).reindex(columns=TEMPLATE_COLUMNS).to_csv(a.claims, index=False)
        print(f"claims -> {a.claims}")


if __name__ == "__main__":
    main()
