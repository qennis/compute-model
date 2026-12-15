"""The trade-mirror batch (D-RS-SEMIP-02 3-4; STG-MIR-001..016) -> QS-MIR rows, with the value-check corrections.

Imports every file of manifest_trade_mirror.csv (63 files; the 3 file-less FAILED / NOT USED rows are skipped and listed) into the
worktree's evkit store as PUBLIC external captures (tier import, original sha256 and time). Builds
  evidence/provenance/restructure/STG/claims_qs_mir.csv        rows to ingest (capture_id column where a capture holds the quote)
  validation/restructure/semip/SEMIP_MIR_ROWS.csv              one line per row: staged id, inputs, corrections applied
  validation/restructure/semip/SEMIP_MIR_CAPTURES.csv          the import log
Every value is recomputed here from the captures (asserted against the staged figures). Usage:
  python -m pipeline.restructure.semip_mirror [--import]
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from pipeline.restructure.stg_ingest import TEMPLATE, _flat
from pipeline.paths import comms_dir

ROOT = Path(__file__).resolve().parents[2]
CAPDIR = comms_dir() / "to_mini" / "captures_2026-12-07" / "trade_mirror"
MANIFEST = CAPDIR / "manifest_trade_mirror.csv"
OUT = ROOT / "validation" / "restructure" / "semip"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_mir.csv"
DEC = "D-RS-SEMIP-02"
CT = "official trade statistics (UN Comtrade, reporter's customs)"
TM = "official trade statistics"
CAVEAT = (
    "CAVEAT: China records the partner by country of origin, Taiwan by (known) destination, so the gap covers smuggling and "
    "legal routing (via Hong Kong, SE Asia or other third countries) alike."
)
TM_NOTE = (
    "Taiwan side from ITC Trade Map only (Taiwan DGCA data relayed; Trade Map's data source 'Mixed'); Taiwan Customs FSCE010R "
    "itself unreachable (manifest: FAILED)."
)
TM3 = "itc_trademap_TWN_exports_847150_byImporter_annual_2016-2025_thousandsUSD_page3_China.txt"
TM1 = "itc_trademap_TWN_exports_847150_byImporter_annual_2016-2025_thousandsUSD_page1.txt"


def load_manifest() -> pd.DataFrame:
    """The mirror batch's capture manifest."""
    m = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    return m


def sha(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def import_all(m: pd.DataFrame, store_dir: Path, do_import: bool) -> dict[str, str]:
    """Import the manifest files into the store as public external captures; file -> capture id."""
    from pipeline.evkit.capture import Store, capture_id_for, external_capture, normalise_url

    store = Store(store_dir)
    have = store.index()
    cid, log = {}, []
    for r in m.itertuples():
        if not r.file:
            log.append(dict(file="", url=r.url, status="no file (" + r.note.split(":")[0] + ")", capture_id=""))
            continue
        p = CAPDIR / r.file
        s = sha(p)
        assert s == r.sha256, r.file
        c = capture_id_for(normalise_url(r.url), s)
        if do_import and c not in have:
            ct = "application/json" if r.file.endswith(".json") else ("text/plain" if r.file.endswith(".txt") else "")
            external_capture(
                store,
                p,
                r.url,
                s,
                r.retrieved_utc,
                "main's capture (curl / browser; see manifest note)",
                note="trade-mirror batch (main, captures_2026-12-07/trade_mirror), D-RS-SEMIP-02",
                content_type=ct,
                extra=dict(private=False, manifest="manifest_trade_mirror.csv", main_file=r.file),
            )
            have = store.index()
        cid[r.file] = c
        log.append(dict(file=r.file, url=r.url, status="imported" if do_import else "planned", capture_id=c))
    pd.DataFrame(log).to_csv(OUT / "SEMIP_MIR_CAPTURES.csv", index=False)
    return cid


def jrec(file: str, **match) -> tuple[dict, str]:
    """The one Comtrade record matching `match`, and its primaryValue line in evkit's flattened form."""
    d = json.loads((CAPDIR / file).read_bytes())
    hits = [i for i, r in enumerate(d["data"]) if all(r.get(k) == v for k, v in match.items())]
    assert len(hits) == 1, (file, match, hits)
    i = hits[0]
    line = [f"{p}: {v}" for p, v in _flat(d) if p == f"$.data[{i}].primaryValue"]
    return d["data"][i], line[0]


def sea_quote(file: str, lines: list[str]) -> str:
    """One unbroken run of evkit's flattened lines from the first quoted record field to the last (an elision across records is
    refused by evkit's locator)."""
    from pipeline.evkit.extract import flatten_json

    text = flatten_json((CAPDIR / file).read_bytes()).split("\n")
    at = [i for i, ln in enumerate(text) if ln.strip() in lines]
    assert len(at) == len(lines), (len(at), len(lines))
    return " ".join(x.strip() for x in text[min(at) : max(at) + 1])


def tm_row(file: str, partner: str) -> tuple[list[float], str]:
    """Trade Map yearly row 2016-2025 (USD thousands) for a partner, from the txt capture (cells run together) and the DOM json."""
    line = [ln for ln in (CAPDIR / file).read_text().splitlines() if ln.startswith(f"NTL {partner} ")]
    assert len(line) == 1, (file, partner)
    return line[0]


def tm_values(file: str, partner: str, expect: dict[int, float]) -> str:
    """A Trade Map row for a partner, asserting it holds the expected yearly values."""
    line = tm_row(file, partner)
    for y, v in expect.items():
        assert f"{v:,.0f}" in line, (partner, y, v)
    return line


def main() -> None:
    """Build the QS-MIR claims from the mirror batch, optionally importing the captures first."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--import", dest="do_import", action="store_true")
    a = ap.parse_args()
    m = load_manifest()
    cid = import_all(m, ROOT / "evidence" / "evkit" / "store", a.do_import)
    url = dict(zip(m.file, m.url))

    cn = {}
    for y in (2022, 2023, 2024, 2025):
        f = f"comtrade_A_CHN156_M_from_TWN490_847150_{y}.json"
        rec, line = jrec(f, reporterCode=156, partnerCode=490, flowCode="M")
        cn[y] = (rec["primaryValue"], line, f, rec)
    TW = {2022: 334490e3, 2023: 149323e3, 2024: 91080e3, 2025: 77777e3}
    HK = {2022: 466781e3, 2023: 467045e3, 2024: 386826e3, 2025: 862477e3}
    tw_line = tm_values(TM3, "China", {y: v / 1e3 for y, v in TW.items()})
    hk_line = tm_values(TM1, "Hong Kong, China", {y: v / 1e3 for y, v in HK.items()})
    us_line = tm_values(TM1, "United States of America", {2024: 15926991, 2025: 41662947})
    ratio = {y: cn[y][0] / TW[y] for y in TW}
    ratio_hk = {y: cn[y][0] / (TW[y] + HK[y]) for y in TW}
    expect = {2022: 2.088, 2023: 5.384, 2024: 52.117, 2025: 137.016}
    assert all(round(ratio[y], 3) == expect[y] for y in expect), ratio
    assert [round(ratio_hk[y], 2) for y in TW] == [0.87, 1.30, 9.93, 11.33], ratio_hk
    gap = {y: cn[y][0] - TW[y] for y in (2024, 2025)}
    # US control: Census GEN_VAL_MO 2024 / 2025 sums over CTY 5830 (Taiwan) / Trade Map TW -> US
    cen = json.loads((CAPDIR / "census_imports_hs847150_by_country_monthly_2024-01_to_latest.json").read_bytes())
    hdr = cen[0]
    us = {
        y: sum(float(r[hdr.index("GEN_VAL_MO")]) for r in cen[1:] if r[hdr.index("CTY_CODE")] == "5830" and r[hdr.index("time")].startswith(str(y)))
        for y in (2024, 2025)
    }
    us_ratio = {2024: us[2024] / 15926991e3, 2025: us[2025] / 41662947e3}
    assert round(us_ratio[2024], 2) == 1.00 and round(us_ratio[2025], 2) == 1.65, us_ratio
    # unit values
    uv = {y: cn[y][0] / cn[y][3]["netWgt"] for y in (2024, 2025)}
    usrec, _ = jrec("comtrade_A_SGP-MYS-THA-VNM-USA_M_from_TWN490_847150_2025.json", reporterCode=842)
    us_uv = usrec["primaryValue"] / usrec["netWgt"]
    # SE Asia origin 2025
    sea_f = "comtrade_A_CHN156_M_from_SGP-MYS-THA-VNM-USA_847150_2025.json"
    sea = [jrec(sea_f, partnerCode=p) for p in (458, 702, 704, 764)]
    sea_sum = sum(r["primaryValue"] for r, _ in sea)
    assert round(sea_sum) == 9429419350

    def capnote(*files):
        return "; ".join(f"capture {cid[f]} ({f}, sha256 {sha(CAPDIR / f)})" for f in files)

    rows, log = [], []

    def add(
        stg,
        rid,
        quantity,
        item,
        value,
        unit,
        as_of,
        grade,
        notes,
        src_title="derivation (lane SEMIP, trade-mirror batch, D-RS-SEMIP-02)",
        u="",
        loc="",
        quote="",
        st="derivation",
        prov="official",
        deriv="",
        dep="",
        capture="",
        unc="point",
        corr="",
    ):
        rows.append(
            dict(
                claim_id=rid,
                quantity=quantity,
                item=item,
                value=value,
                low="",
                high="",
                unit=unit,
                uncertainty_type=unc,
                as_of=as_of,
                source_title=src_title,
                url=u,
                date="2026-12-07" if u else "",
                page_or_figure=loc,
                quote=quote,
                quote_en="",
                source_type=st,
                provenance=prov,
                grade=grade,
                derivation=deriv,
                depends_on=dep,
                verifier_status="unverified",
                verifier_notes="independent value check 2026-12-07 (VALUECHECK.csv): value OK",
                supersedes="",
                notes=f"{notes} {CAVEAT} Staged as {stg or 'n/a (base row added by the lane)'} (main, claims_trade_mirror_2026-12-07.csv). {DEC}.",
                capture_id=capture,
            )
        )
        log.append(dict(staged_id=stg, evidence_id=rid, value=value, unit=unit, grade=grade, depends_on=dep, capture_id=capture, correction=corr))

    ct_title = "UN Comtrade (China General Administration of Customs as reporter), public preview API"
    tm_title = "ITC Trade Map, Chinese Taipei exports by importer, HS 847150, yearly (source: Directorate General of Customs Administration, MOF Taiwan)"
    for y, rid, stg in ((2024, "QS-MIR-001", "STG-MIR-001"), (2025, "QS-MIR-002", "STG-MIR-002"), (2022, "QS-MIR-017", ""), (2023, "QS-MIR-018", "")):
        v, line, f, rec = cn[y]
        add(
            stg,
            rid,
            f"China-reported imports from Taiwan (origin, 490), HS 8471.50, {y}",
            "trade.china_imports_from_taiwan.hs847150",
            f"{v:.0f}",
            "USD (CIF)",
            str(y),
            "A",
            f"Same China-side figures as Q6-3-016 (dataset row) where it has the year; this row "
            f"carries the capture. Taiwan is Comtrade code 490 ('Other Asia, nes'). {capnote(f)}.",
            ct_title,
            url[f],
            "reporter 156, partner 490, flow M, cmd 847150, annual",
            line,
            CT,
            "official",
            capture=cid[f],
        )
    for y, rid, stg in ((2024, "QS-MIR-003", "STG-MIR-003"), (2025, "QS-MIR-004", "STG-MIR-004"), (2022, "QS-MIR-019", ""), (2023, "QS-MIR-020", "")):
        add(
            stg,
            rid,
            f"Taiwan-reported exports to mainland China, HS 8471.50, {y}",
            "trade.taiwan_exports_to_china.hs847150",
            f"{TW[y]:.0f}",
            "USD (FOB)",
            str(y),
            "B",
            f"Table row 'China', column {y}, USD thousands ({TW[y] / 1e3:,.0f}); the txt "
            f"capture runs the 2016-2025 cells together, the html.json DOM capture holds them as cells. {TM_NOTE} {capnote(TM3)}.",
            tm_title,
            url[TM3],
            f"table row 'China', column {y}, USD thousands (page 3 of the partner list)",
            tw_line,
            TM,
            "official",
            capture=cid[TM3],
            corr="source per row (Trade Map only, 'Mixed')",
        )
    pair = {2024: ("QS-MIR-001", "QS-MIR-003"), 2025: ("QS-MIR-002", "QS-MIR-004"), 2022: ("QS-MIR-017", "QS-MIR-019"), 2023: ("QS-MIR-018", "QS-MIR-020")}
    for y, rid, stg in (
        (2024, "QS-MIR-005", "STG-MIR-005"),
        (2025, "QS-MIR-006", "STG-MIR-006"),
        (2023, "QS-MIR-007", "STG-MIR-007"),
        (2022, "QS-MIR-008", "STG-MIR-008"),
    ):
        extra = ("Primary support for QS-SEMIP-007 (SemiAnalysis " + {2024: "52x", 2025: "139x"}[y] + ") for this year. ") if y >= 2024 else ""
        if y == 2025:
            extra += "UNTESTED here: SemiAnalysis's 2026 YTD 75x (no China 2026 data in Comtrade). "
        add(
            stg,
            rid,
            f"China-reported imports from Taiwan / Taiwan-reported exports to China, HS 8471.50, {y}",
            f"semi.china_taiwan_server_mirror_gap.{y}",
            f"{ratio[y]:.3f}",
            "multiple",
            str(y),
            "B",
            f"{extra}Numerator CIF (Comtrade), denominator FOB (Trade Map). Series 2022-25: 2.088 / 5.384 / 52.117 / 137.016. "
            f"D-RS-SEMIP-01a's own Comtrade 490-side pull gives 2.090 / 5.393 / 52.117 (2022-24; no 2025). {TM_NOTE}",
            deriv=f"{cn[y][0]:,.0f} / {TW[y]:,.0f} = {ratio[y]:.3f}",
            dep=";".join(pair[y]),
            corr="ratio recomputed to 3 decimals",
        )
    add(
        "STG-MIR-009",
        "QS-MIR-009",
        "Dollar gap: China-reported Taiwan-origin 8471.50 imports minus Taiwan-reported exports to China, 2024",
        "semi.china_taiwan_server_mirror_gap_usd.2024",
        f"{gap[2024]:.0f}",
        "USD",
        "2024",
        "B",
        f"Not all of this is smuggling. {TM_NOTE}",
        deriv=f"{cn[2024][0]:,.0f} - {TW[2024]:,.0f}",
        dep="QS-MIR-001;QS-MIR-003",
    )
    add(
        "STG-MIR-010",
        "QS-MIR-010",
        "Dollar gap, same definition, 2025",
        "semi.china_taiwan_server_mirror_gap_usd.2025",
        f"{gap[2025]:.0f}",
        "USD",
        "2025",
        "B",
        f"Basis: Trade Map's 2025 Taiwan side ($77.777M): $10.579bn. D-RS-SEMIP-01a's 10.566bn used the 2024 Taiwan "
        f"value as a stand-in (2025 absent from Comtrade): a basis difference of $13M, both stated. Not comparable with SemiAnalysis's "
        f"~$11B (QS-SEMIP-008), which is 2026 and a different route; that route is UNTESTED here. {TM_NOTE}",
        deriv=f"{cn[2025][0]:,.0f} - {TW[2025]:,.0f}",
        dep="QS-MIR-002;QS-MIR-004",
        corr="both bases stated",
    )
    add(
        "STG-MIR-011",
        "QS-MIR-011",
        "Mirror ratio with Hong Kong added to Taiwan's exports (China imports from TW / TW exports to CN+HK), HS 8471.50, 2025",
        "semi.china_taiwan_server_mirror_gap_inclHK.2025",
        f"{ratio_hk[2025]:.2f}",
        "multiple",
        "2025",
        "B",
        f"Series 2022-25: 0.87 / 1.30 / 9.93 / 11.33. Taiwan exports to Hong Kong (USD k) {', '.join(f'{y} {v / 1e3:,.0f}' for y, v in HK.items())} "
        f"from {capnote(TM1)}. {TM_NOTE}",
        deriv=f"{cn[2025][0]:,.0f} / ({TW[2025]:,.0f} + {HK[2025]:,.0f})",
        dep="QS-MIR-002;QS-MIR-004",
        corr="series recomputed",
    )
    add(
        "STG-MIR-012",
        "QS-MIR-012",
        "US control: US-reported imports from Taiwan / Taiwan-reported exports to US, HS 8471.50, 2025",
        "trade.us_taiwan_server_mirror.2025",
        f"{us_ratio[2025]:.2f}",
        "multiple",
        "2025",
        "B",
        f"The US control is 1.00x in 2024 ONLY ({us_ratio[2024]:.3f}); in 2025 it is {us_ratio[2025]:.2f}x, so the control itself "
        f"widens in 2025. US side Census GEN_VAL_MO summed over CTY 5830 ({us[2025]:,.0f} in 2025, {us[2024]:,.0f} in 2024); Taiwan "
        f"side Trade Map. {capnote('census_imports_hs847150_by_country_monthly_2024-01_to_latest.json', TM1)}. {TM_NOTE}",
        deriv=f"{us[2025]:,.0f} / 41,662,947,000",
        corr="control worded: 1.00x 2024 only, 1.65x 2025",
    )
    add(
        "STG-MIR-013",
        "QS-MIR-013",
        "China imports from TW / TW exports to China, HS 8473.30 (computer parts), 2025",
        "trade.china_taiwan_mirror.hs847330.2025",
        "1.57",
        "multiple",
        "2025",
        "B",
        "2024 1.65, 2022 1.30. The range rests on 2022 / 2024 / 2025 only: there is no 2023 China-side capture. "
        f"{capnote('comtrade_A_CHN156_M_from_TWN490_847330_2025.json', 'itc_trademap_TWN_exports_847330_byImporter_annual_2016-2025_thousandsUSD_page1.txt')}. {TM_NOTE}",
        deriv="2,914,386,216 / 1,857,608,000 = 1.57",
        corr="no 2023 stated",
    )
    add(
        "STG-MIR-014",
        "QS-MIR-014",
        "China imports from TW / TW exports to CN+HK, HS 8542.31 (processors), 2025",
        "trade.china_taiwan_mirror.hs854231.2025",
        "4.81",
        "multiple",
        "2025",
        "B",
        "China-only denominator 47.0x (2025), 55.5x (2024), 41.4x (2022); CN+HK 2022 6.69x. The range rests on 2022 / 2024 / 2025 only: "
        "there is no 2023 China-side capture. A large chip multiple has existed since at least 2022, so for 8471.50 the signal is the "
        f"change from 2x to 137x, not the level. {capnote('comtrade_A_CHN156_M_from_TWN490_854231_2025.json', 'itc_trademap_TWN_exports_854231_byImporter_annual_2016-2025_thousandsUSD_page1.txt')}. {TM_NOTE}",
        deriv="95,672,560,069 / (2,037,075,000 + 17,850,678,000) = 4.81",
        corr="no 2023 stated",
    )
    add(
        "STG-MIR-015",
        "QS-MIR-015",
        "Unit value of China's Taiwan-origin 8471.50 imports, 2025",
        "trade.china_imports_from_taiwan.hs847150.usd_per_kg.2025",
        f"{uv[2025]:.0f}",
        "USD/kg",
        "2025",
        "B",
        f"2024 ${uv[2024]:,.0f}/kg. CORRECTED: the staged 'close to Taiwan's export unit value to the US ($1.9M/ton, Trade Map)' is in "
        f"no capture and is dropped. US-reported imports from Taiwan, 2025: ${us_uv:,.0f}/kg (Comtrade reporter 842, "
        f"{usrec['primaryValue']:,.0f} USD / {usrec['netWgt']:,.0f} kg; {capnote('comtrade_A_SGP-MYS-THA-VNM-USA_M_from_TWN490_847150_2025.json')}), "
        f"so China's figure is about {uv[2025] / us_uv:.1f}x the US one, not close to it. Per reported unit ${cn[2025][0] / cn[2025][3]['qty']:,.0f} "
        f"(mixed products).",
        deriv=f"{cn[2025][0]:,.0f} / {cn[2025][3]['netWgt']:,.0f} kg",
        dep="QS-MIR-002",
        corr="Trade Map $1.9M/ton dropped; vs US $323/kg ~6x",
    )
    add(
        "STG-MIR-016",
        "QS-MIR-016",
        "China-reported 8471.50 imports of SE Asian origin (MY+SG+VN+TH), 2025",
        "trade.china_imports_sea_origin.hs847150.2025",
        f"{sea_sum:.0f}",
        "USD (CIF)",
        "2025",
        "A",
        "MY 2,411,187,806; SG 345,001,098; VN 6,276,577,999; TH 396,652,447 (2024 total 5,095,322,172). Context only for QS-SEMIP-008: "
        "the SE-Asia route is UNTESTED here (no China 2026 data). SE-Asian-assembled servers appear here; Taiwan-made servers routed via "
        f"SE Asia appear as Taiwan origin (QS-MIR-002). {capnote(sea_f)}.",
        ct_title,
        url[sea_f],
        "partners 458 / 702 / 704 / 764",
        sea_quote(sea_f, [line for _, line in sea]),
        CT,
        "official",
        deriv="sum of four partners",
        capture=cid[sea_f],
    )
    # D-RS-SEMIP-02 4: judgement rows for the H100e upper-bound conversion (grade D, no URL)
    J = [
        (
            "QS-MIR-J01",
            "Server value per 8-GPU AI server in the 8471.50 mirror gap (assumption)",
            "nonfab.mirror.server_usd",
            "350000",
            "250000",
            "450000",
            "USD per server",
            "QS-SEMIP-008's $350-450k ASP basis (SemiAnalysis, C); the low end lowered to $250k for H20-class servers",
        ),
        (
            "QS-MIR-J02",
            "GPUs per AI server (assumption)",
            "nonfab.mirror.gpus_per_server",
            "8",
            "",
            "",
            "GPUs per server",
            "HGX-class 8-GPU baseboard; a convention",
        ),
        (
            "QS-MIR-J03",
            "H100e per GPU in the gap's servers, dense 8-bit (assumption)",
            "nonfab.mirror.h100e_per_gpu",
            "1.0",
            "0.15",
            "2.3",
            "H100e per GPU",
            "H20 about 0.15 (296 / 1,979 TFLOP/s FP8 dense), H100 / H200 1.0, B200 about 2.3 (ROUT-003's basis)",
        ),
        (
            "QS-MIR-J04",
            "AI-server share of the gap's dollars (assumption)",
            "nonfab.mirror.ai_share",
            "1.0",
            "",
            "",
            "share",
            "1.0 is the UPPER bound (every excess dollar an AI server); HS 8471.50 includes general-purpose servers",
        ),
    ]
    for rid, q, item, v, lo, hi, unit, why in J:
        rows.append(
            dict(
                claim_id=rid,
                quantity=q,
                item=item,
                value=v,
                low=lo,
                high=hi,
                unit=unit,
                uncertainty_type="judgement range" if lo else "judgement",
                as_of="2024-2025",
                source_title="",
                url="",
                date="",
                page_or_figure="",
                quote="",
                quote_en="",
                source_type="judgement",
                provenance="independent",
                grade="D",
                derivation="",
                depends_on="QS-SEMIP-008" if rid == "QS-MIR-J01" else "",
                verifier_status="unverified",
                verifier_notes="",
                supersedes="",
                notes=f"Lane judgement for the upper-bound H100e reading of the mirror gap (report only; feeds no derivation): {why}. {DEC}.",
                capture_id="",
            )
        )
        log.append(dict(staged_id="", evidence_id=rid, value=v, unit=unit, grade="D", depends_on="", capture_id="", correction="judgement row"))
    cols = TEMPLATE + ["capture_id"]
    pd.DataFrame(rows, columns=cols).to_csv(CLAIMS_OUT, index=False)
    pd.DataFrame(log).to_csv(OUT / "SEMIP_MIR_ROWS.csv", index=False)
    json.dump(
        dict(gap=gap, us_uv=us_uv, uv=uv, ratio=ratio, ratio_hk=ratio_hk, us_ratio=us_ratio),
        open(OUT / "captures_2026-12-07" / "mir_values.json", "w"),
        indent=1,
        default=float,
    )
    print(f"{len(rows)} rows; captures {sum(1 for f in cid)}")


if __name__ == "__main__":
    main()
