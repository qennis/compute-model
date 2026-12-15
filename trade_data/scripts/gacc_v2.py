"""China-reported monthly series from the hand-downloaded GACC files, spliced onto Comtrade at 2025-01 (corpus agent TR).

Inputs (both read-only):
- raw/trade/gacc/gacc_{import|export}_{batch}_{year}.csv  (v1, downloaded 2026-10-08; GB18030; 2024-01..2026-08)
- raw/trade_v2/gacc/gacc_Qnn_<imp|exp>_<group>_items<rows>_<year>[_<months>].csv  (Quinn, 2026-10-26, for the request
  table docs/data_requests/gacc_pull_2026-10-26.csv; UTF-8 with BOM or GB18030, detected per file; 2025-01..2026-09)

Steps:
  manifest   add each v2 GACC file to raw/manifests/trade_v2.csv once (hand-downloaded; retrieved time = file mtime)
  build      clean_v2/gacc_monthly_v2.parquet (deduped at flow x month x 8-digit line x partner; where the two downloads
             disagree, the newer one is kept and the disagreement listed in clean_v2/gacc_disagreements.csv),
             clean_v2/china_monthly_spliced.parquet (Comtrade China-reported monthly to 2024-12, GACC from 2025-01),
             clean_v2/gacc_splice_check.csv (Comtrade annual 2024/2025 vs GACC monthly sums, by flow x 8-digit line)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys

import codes_v2
import pandas as pd
from common import CLEAN_V2, MANIFEST_V2, PROJECT, RAW, RAW_V2, _manifest_append

V1_DIR, V2_DIR = RAW / "gacc", RAW_V2 / "gacc"
ORIGIN = "China customs (GACC) statistics portal, downloaded by hand by Quinn"
COLS = ["period", "hs_code", "desc_cn", "partner_code", "partner_cn", "qty", "unit_cn", "qty2", "unit2_cn", "value_usd"]
UNIT = {"千克": "kg", "台": "u", "个": "u", "块": "u", "套": "set", "千个": "1000u"}
CAP = 10_000


def read_file(f) -> pd.DataFrame:
    """One GACC export: encoding by BOM (UTF-8-SIG) else GB18030; numbers with thousands commas."""
    enc = "utf-8-sig" if f.read_bytes()[:3] == b"\xef\xbb\xbf" else "gb18030"
    d = pd.read_csv(f, dtype=str, encoding=enc, index_col=False).iloc[:, :10]
    d.columns = COLS
    for c in ("qty", "qty2", "value_usd"):
        d[c] = pd.to_numeric(d[c].str.replace(",", ""), errors="coerce")
    d["flow"] = "M" if re.search(r"_(imp|import)_", f.name) else "X"
    d["file"] = str(f.relative_to(PROJECT))
    d["layer"] = "v1" if f.parent == V1_DIR else "v2"
    d["downloaded"] = dt.datetime.fromtimestamp(f.stat().st_mtime, dt.UTC).strftime("%Y-%m-%d")
    d["capped"] = len(d) >= CAP
    return d


def v2_files():
    return sorted(V2_DIR.glob("gacc_Q*.csv"))


def v1_files():
    return sorted(V1_DIR.glob("gacc_*port_*.csv"))


# ------------------------------------------------------------------------------------------------ manifest
def manifest() -> int:
    have = set()
    if MANIFEST_V2.exists():
        have = set(pd.read_csv(MANIFEST_V2, usecols=["path"], dtype=str).path)
    n = 0
    for f in v2_files():
        rel = str(f.relative_to(PROJECT))
        if rel in have:
            continue
        b = f.read_bytes()
        d = read_file(f)
        h = hashlib.sha256(b).hexdigest()
        _manifest_append({
            "path": rel, "sha256": h, "size": len(b), "body_sha256": h, "body_size": len(b), "url": "", "final_url": "",
            "http_status": "", "content_type": "text/csv", "api": "gacc", "source": "gacc", "origin": ORIGIN,
            "kind": "hand-downloaded file",
            "retrieved_utc": dt.datetime.fromtimestamp(f.stat().st_mtime, dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "retrieved_at_basis": "file modification time (when the browser download was written)",
            "reporter": "CHN", "flow": d.flow.iloc[0] if len(d) else "", "doc_type": "GACC portal export (8-digit x partner x month, USD)",
            "period": f"{d.period.min()}..{d.period.max()}" if len(d) else "", "query": f.name, "language": "zh",
            "verified_id": f"rows={len(d)}"})
        n += 1
    return n


# ------------------------------------------------------------------------------------------------ build
def partner_names() -> dict[str, str]:
    names = {}
    for line in (V1_DIR / "trading_partner_codes.csv").read_text(encoding="latin-1").splitlines()[1:]:
        code, _, rest = line.partition(",")
        names[code.strip().strip('"')] = rest.split("\xa3")[0].strip().strip(",").strip('"').strip()
    return names


def _norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", str(s).lower())


def iso_map(names: dict[str, str]) -> dict[str, str]:
    """GACC partner code -> ISO3, via Comtrade's partner descriptions in one stored v1 China file (exact normalised
    name match), plus the v1 loader's hand list. Unmatched codes keep the English name."""
    import json

    import gacc
    f = next((RAW / "comtrade_tl").glob("tl_A-HS_156_2024_8486*_M_*.json"), None)
    desc = {}
    if f is not None:
        for r in json.loads(f.read_text())["data"]:
            desc[_norm(r["partnerDesc"])] = r["partnerISO"]
    out = {}
    for code, name in names.items():
        iso = gacc.ISO.get(name) or desc.get(_norm(name))
        out[code] = iso or name
    return out


def load_all() -> pd.DataFrame:
    frames = [read_file(f) for f in v1_files() + v2_files()]
    d = pd.concat(frames, ignore_index=True)
    # a v1 file at the 10,000-row cap has an incomplete last month: drop that month from that file
    last = d[d.capped].groupby("file").period.max()
    for f, p in last.items():
        d = d[~((d.file == f) & (d.period == p))]
    return d.drop_duplicates(subset=["flow", "period", "hs_code", "partner_code", "value_usd", "qty", "file"])


def dedupe(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Keep one row per (flow, month, line, partner), newest download first; list the cells where downloads disagree."""
    key = ["flow", "period", "hs_code", "partner_code"]
    d = d.sort_values(["downloaded", "layer", "file"], ascending=[False, False, True])
    multi = d[d.duplicated(key, keep=False)]
    g = multi.groupby(key)
    dis = g.agg(n=("file", "size"), files=("file", lambda s: " | ".join(sorted(set(s)))),
                value_min=("value_usd", "min"), value_max=("value_usd", "max"),
                qty_min=("qty", "min"), qty_max=("qty", "max")).reset_index()
    dis = dis[(dis.value_min != dis.value_max) | (dis.qty_min != dis.qty_max)]
    # cells present in an older file but missing from a newer file that covers the same line and month
    return d.drop_duplicates(key, keep="first"), dis


def missing_in_newer(d: pd.DataFrame) -> pd.DataFrame:
    """(flow, month, line) cells where an older download has partners a newer download of the same line-month lacks."""
    span = d.groupby(["flow", "period", "hs_code", "file", "downloaded"]).partner_code.apply(set).reset_index()
    rows = []
    for (fl, p, c), g in span.groupby(["flow", "period", "hs_code"]):
        if g.file.nunique() < 2:
            continue
        g = g.sort_values("downloaded")
        old, new = g.iloc[0], g.iloc[-1]
        lost = old.partner_code - new.partner_code
        if lost and old.downloaded != new.downloaded:
            rows.append({"flow": fl, "period": p, "hs_code": c, "old_file": old.file, "new_file": new.file,
                         "partners_only_in_old": len(lost)})
    return pd.DataFrame(rows)


def build() -> dict:
    CLEAN_V2.mkdir(exist_ok=True)
    names = partner_names()
    iso = iso_map(names)
    raw = load_all()
    g, dis = dedupe(raw)
    lost = missing_in_newer(raw)
    fams = codes_v2.families()
    kg_first = g.unit_cn.eq("千克")
    out = pd.DataFrame({
        "reporter": "CHN", "partner": g.partner_code.map(iso).fillna(g.partner_cn), "partner_code_gacc": g.partner_code,
        "flow": g.flow, "hs_code": g.hs_code, "hs_level": 8, "description_cn": g.desc_cn, "period": g.period, "freq": "M",
        "value_usd": g.value_usd, "qty": g.qty, "qty_unit": g.unit_cn.map(UNIT).fillna(g.unit_cn),
        "net_kg": g.qty.where(kg_first, g.qty2.where(g.unit2_cn.eq("千克"))), "source": "gacc_portal",
        "raw_layer": g.layer, "raw_file": g.file})
    out["family"] = out.hs_code.map(lambda c: codes_v2.family_of(c, fams))
    out.to_parquet(CLEAN_V2 / "gacc_monthly_v2.parquet", index=False)
    dis.to_csv(CLEAN_V2 / "gacc_disagreements.csv", index=False)
    lost.to_csv(CLEAN_V2 / "gacc_partners_missing_in_newer.csv", index=False)

    # splice onto Comtrade China-reported monthly at 2025-01
    ct = pd.read_parquet(CLEAN_V2 / "comtrade_tl_v2.parquet")
    ct = ct[ct.reporter.eq("CHN")]
    ctm = ct[ct.freq.eq("M") & (ct.period <= "202412")].copy()
    ctm["source"] = "comtrade_tariffline"
    gm = out[out.period >= "202501"].copy()
    keep = ["reporter", "partner", "flow", "hs_code", "period", "freq", "value_usd", "qty", "qty_unit", "net_kg", "family",
            "source", "raw_layer"]
    sp = pd.concat([ctm[keep], gm[keep]], ignore_index=True)
    sp.to_parquet(CLEAN_V2 / "china_monthly_spliced.parquet", index=False)

    # splice check: Comtrade annual (and monthly sums) vs GACC monthly sums, by flow x 8-digit line, for 2024 and 2025
    rows = []
    for year in ("2024", "2025"):
        gy = out[out.period.str[:4].eq(year)]
        months = gy.groupby(["flow", "hs_code"]).period.nunique()
        gs = gy.groupby(["flow", "hs_code"]).value_usd.sum()
        ca = ct[ct.freq.eq("A") & ct.period.eq(year)].groupby(["flow", "hs_code"]).value_usd.sum()
        cm = ct[ct.freq.eq("M") & ct.period.str[:4].eq(year)].groupby(["flow", "hs_code"]).value_usd.sum()
        v = pd.DataFrame({"gacc_months": months, "gacc_usd": gs, "comtrade_annual_usd": ca, "comtrade_monthly_sum_usd": cm})
        v = v[v.gacc_usd.notna()].reset_index()
        v.insert(0, "year", year)
        rows.append(v)
    chk = pd.concat(rows, ignore_index=True)
    chk["diff_vs_annual_pct"] = 100 * (chk.gacc_usd / chk.comtrade_annual_usd - 1)
    chk["diff_vs_monthly_pct"] = 100 * (chk.gacc_usd / chk.comtrade_monthly_sum_usd - 1)
    chk.to_csv(CLEAN_V2 / "gacc_splice_check.csv", index=False)
    return {"rows": len(out), "disagreements": len(dis), "lost_cells": len(lost), "spliced_rows": len(sp), "check": chk}


def main(argv: list[str]) -> None:
    cmd = argv[0] if argv else "build"
    if cmd == "manifest":
        print(manifest(), "GACC files added to", MANIFEST_V2.relative_to(PROJECT))
    else:
        r = build()
        chk = r.pop("check")
        print(r)
        full = chk[chk.gacc_months.eq(12)]
        print(full.groupby(["year", "flow"]).agg(lines=("hs_code", "size"), gacc=("gacc_usd", "sum"),
                                               annual=("comtrade_annual_usd", "sum"),
                                               med_abs_diff_pct=("diff_vs_annual_pct", lambda s: s.abs().median())).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
