"""Writes research/PX2/claims_asml2026.csv (lane PX2, D-RS-PX2-05): ASML's 2026 quarterly results (Form 6-K, SEC EDGAR) and the ECB's
quarterly USD/EUR, for 2026's immersion and dry prices; and the lane's derived rows re-stated with the single-year method error
(+/-25%), quoted from research/PX2/fleet_derivation.csv. Run from the repository root after derive_fleet.py."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
E = "https://www.sec.gov/Archives/edgar/data/937966/"
PR = {"2026Q1": (E + "000162828026048235/pressreleasefinancialresul.htm", "C-dfa79674b2bb36d7", "Q2 2026 (15 Jul 2026)",
                 "Total net sales 8,767 9,326 ...of which Installed Base Management sales 1 2,488 2,762", 8767, 2488),
      "2026Q2": (E + "000162828026065813/pressreleasefinancialresul.htm", "C-ff0e4ae533a82ab6", "Q3 2026 (14 Oct 2026)",
                 "Total net sales 9,326 11,662 ...of which Installed Base Management sales 1 2,762 3,289", 9326, 2762),
      "2026Q3": (E + "000162828026065813/pressreleasefinancialresul.htm", "C-ff0e4ae533a82ab6", "Q3 2026 (14 Oct 2026)",
                 "Total net sales 9,326 11,662 ...of which Installed Base Management sales 1 2,762 3,289", 11662, 3289)}
FX = {"2026Q1": "1.1702619047619043", "2026Q2": "1.162883870967742", "2026Q3": "1.1505272727272717"}
JPG = {"2026Q1": ("C-dc67ff73f44a00d9", E + "000162828026025147/presentationinvestorrela009.jpg"),
       "2026Q2": ("C-bac8ee8131189f98", E + "000162828026065813/a2026_10x14xpresentation009.jpg"),
       "2026Q3": ("C-bac8ee8131189f98", E + "000162828026065813/a2026_10x14xpresentation009.jpg")}
rows = []


def add(**k):
    rows.append({c: k.get(c, "") for c in COLS})


for q, (url, cap, rel, quote, ts, ib) in PR.items():
    for kind, v, what in (("TS", ts, "total net sales"), ("IB", ib, "Installed Base Management sales")):
        add(claim_id=f"PX2-A26-{kind}-{q}", quantity=f"ASML {what}, {q} (EUR m)", item=f"asml.{'total_net_sales' if kind == 'TS' else 'ibm_sales'}_eur_m.{q}",
            value=v, unit="EUR m", uncertainty_type="point", as_of=q, source_title=f"ASML Holding N.V., {rel} financial results press release (exhibit to Form 6-K, SEC EDGAR)",
            url=url, date="2026", page_or_figure="Key figures table", quote=quote, source_type="company filing", provenance="independent", grade="A",
            verifier_status="unverified", notes="Net system sales = total net sales - Installed Base Management sales. Lane PX2, D-RS-PX2-05.", capture_id=cap)
    add(claim_id=f"PX2-FX-{q}", quantity=f"ECB euro reference rate, US dollar per euro, quarterly average {q}", item=f"fx.usd_per_eur.quarterly.{q}",
        value=FX[q], unit="USD per EUR", uncertainty_type="point", as_of=q, source_title="European Central Bank, Data Portal, EXR.Q.USD.EUR.SP00.A (CSV)",
        url="https://data-api.ecb.europa.eu/service/data/EXR/Q.USD.EUR.SP00.A?format=csvdata&startPeriod=2025-Q1&endPeriod=2026-Q3", date="2026",
        page_or_figure=f"row {q[:4]}-{q[4:]}", quote=f"EXR.Q.USD.EUR.SP00.A,Q,USD,EUR,SP00,A,{q[:4]}-{q[4:]},{FX[q]}", source_type="official statistics",
        provenance="independent", grade="A", verifier_status="unverified", notes="Lane PX2, D-RS-PX2-05.", capture_id="C-9b0697438df91508")
lines = (ROOT / "research/PX2/data/asml_2026q_slides.csv").read_text().splitlines()
hdr = lines[0].split(",")
for ln in lines[1:]:
    r = dict(zip(hdr, ln.split(",")))
    q = r["quarter"]
    if q not in JPG:
        continue
    cap, url = JPG[q]
    for cid, what, v, unit in (("AIS", "ArF immersion share of net system sales", r["share_arfi_pct"], "%"),
                               ("DS", "ArF dry + KrF + i-line share of net system sales", int(r["share_arfdry_pct"]) + int(r["share_krf_pct"]) + int(r["share_iline_pct"]), "%"),
                               ("AIU", "ArF immersion systems sold (units)", r["units_arfi"], "systems"),
                               ("DU", "ArF dry + KrF + i-line systems sold (units)", int(r["units_arfdry"]) + int(r["units_krf"]) + int(r["units_iline"]), "systems"),
                               ("CN", "China share of net system sales (ship-to location)", r["share_china_pct"], "%")):
        add(claim_id=f"PX2-A26-{cid}-{q}", quantity=f"ASML {what}, {q}", item=f"asml.slide.{cid.lower()}.{q}", value=v, unit=unit,
            uncertainty_type="point", as_of=q, source_title="ASML quarterly results presentation, 'Net system sales breakdown (quarterly)' slide (exhibit 99.2 to Form 6-K, SEC EDGAR), transcribed by lane PX2",
            url="local:research/PX2/data/asml_2026q_slides.csv", date="2026-12", page_or_figure=f"row {q}", quote=ln,
            source_type="company filing (slide image, transcribed)", provenance="independent", grade="B", verifier_status="unverified",
            notes=f"The slide is an image ({url}, fetched by plain http as capture {cap}); its printed labels are transcribed in the local file, so B, not A "
                  f"(a manual reading of an image has no mechanically located quote). Units by technology sum to the statements' totals (79 / 91 / 121). Shares are whole percent (+/-0.5 pp). Lane PX2, D-RS-PX2-05.")
fl = (ROOT / "research/PX2/fleet_derivation.csv").read_text().splitlines()
fh_ = fl[0].split(",")
SPEC = {("2025", "C_v05"): ("PX2-D-2025-C2", "PX2-D-2025-C", "ASML ArF immersion scanners imported to China (all fabs), 2025, customs route calibrated, with the single-year method error +/-25%"),
        ("2026", "FY_v05"): ("PX2-D-2026-FY2", "PX2-D-2026-FY", "ASML ArF immersion scanners imported to China (all fabs), 2026: Q1-Q3 by the customs route at ASML's 2026 quarterly prices, Q4 at the Q1-Q3 mean; low / high: Q4 at the min / max quarter, then -/+25% method error"),
        ("2026Q2-Q4", "FY_v05"): ("PX2-D-2026Q2Q4-2", "PX2-D-2026Q2Q4", "ASML ArF immersion scanners imported to China (all fabs), 2026Q2-Q4, as PX2-D-2026-FY2 less 2026Q1"),
        ("2026Q1", "C_v05"): ("PX2-D-2026Q1-P", "", "ASML ArF immersion scanners imported to China (all fabs), 2026Q1, customs route at ASML's 2026Q1 prices (+/-25%)"),
        ("2026Q2", "C_v05"): ("PX2-D-2026Q2-P", "", "ASML ArF immersion scanners imported to China (all fabs), 2026Q2, customs route at ASML's 2026Q2 prices (+/-25%)"),
        ("2026Q3", "C_v05"): ("PX2-D-2026Q3-P", "", "ASML ArF immersion scanners imported to China (all fabs), 2026Q3, customs route at ASML's 2026Q3 prices (+/-25%)"),
        ("N_W0", "chinese_owned_v05"): ("PX2-D-NW0-2", "PX2-D-NW0", "ASML immersion scanners acquired by Chinese-owned fabs by end-2026, assembled from primaries x own shares (widened: pre-2019 0.25-0.65, 2022 0.77-1.00), 2026 at ASML's 2026 prices")}
P26 = ";".join(f"PX2-A26-{x}-{q}" for q in JPG for x in ("TS", "IB", "AIS", "DS", "AIU", "DU")) + ";" + ";".join(f"PX2-FX-{q}" for q in JPG)
Q26 = ";".join(f"PX2-CU-NL-2026Q{i}-{x}" for i in (1, 2, 3) for x in "UV")
K = "PT-P-102;PT-P-110;PT-P-111;PX2-A-AI-2022;PX2-A-AI-2023;PX2-A-AI-2024"
for ln in fl[1:]:
    r = dict(zip(fh_, ln.split(",")))
    key = (r["period"], r["route"])
    if key not in SPEC:
        continue
    cid, sup, qty = SPEC[key]
    dep = (f"PX2-A-AI-2025;PX2-A-AE-2025;PX2-A-DU-2025;PX2-A-DE-2025;PX2-FX-2025;PX2-CU-NL-2025-U;PX2-CU-NL-2025-V;{K}" if cid == "PX2-D-2025-C2"
           else f"PX2-D-2025-C2;PX2-D-2026-FY2;PX2-F-001;PX2-F-002;{K}" if cid == "PX2-D-NW0-2" else f"{P26};{Q26};{K}")
    rnd = (lambda x: f"{float(x):.1f}") if cid.endswith("-P") else (lambda x: x)
    add(claim_id=cid, quantity=qty, item=f"china.asml_arfi_imports.{r['period'].lower()}.v05", value=rnd(r["value"]), low=rnd(r["low"]), high=rnd(r["high"]),
        unit="systems", uncertainty_type="range stated", as_of=r["period"], source_title="Lane PX2, research/PX2/fleet_derivation.csv (derive_fleet.py)",
        url="local:research/PX2/fleet_derivation.csv", date="2026-12", page_or_figure=f"row {r['period']},{r['route']}", quote=ln,
        source_type="computed from primaries", provenance="independent", grade="B",
        derivation="n = k (V - N Pd) / (Pi - Pd) by quarter; single-year method error +/-25% (the customs route's yearly ratio to the Select Committee route was 1.435 / 0.850 / 1.064 in 2022-24)",
        depends_on=dep, verifier_status="unverified", supersedes=sup,
        notes="Lane PX2, D-RS-PX2-05 (Fable's check of PX2, FAIL 1): the range carries the method error." + (" Values shown to 0.1." if cid.endswith("-P") else ""))
with open(ROOT / "research/PX2/claims_asml2026.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows))
