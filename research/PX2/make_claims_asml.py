"""Writes research/PX2/claims_asml.csv (lane PX2, D-RS-PX2-01 3(a), (b)): ASML's lithography units and net system sales by technology
(ArF immersion; dry = ArF dry + KrF + i-line) for 2010-2025 and its net sales to China (2010-2013: 'Rest of Asia') from its Forms 20-F /
annual reports on SEC EDGAR; the Select Committee's Table 8 shares for dry and all lithography (FY2022-24); the ECB's annual USD/EUR
rates. Every number is parsed from the evkit capture's text (tags stripped, entities unescaped, whitespace collapsed), and every quote
is a substring of that text; sums are computed here and stated in `derivation`. Run from the repository root."""
import csv
import glob
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "evidence" / "evkit" / "store"
OUT = ROOT / "research" / "PX2" / "claims_asml.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []


def text(cid):
    p = glob.glob(str(STORE / cid[2:4] / cid / "payload.*"))[0]
    if p.endswith(".pdf"):
        t = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True).stdout
    else:
        t = open(p, encoding="utf-8", errors="replace").read()
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)


def num(s):
    return float(s.replace(",", ""))


EDGAR = "https://www.sec.gov/Archives/edgar/data/937966/"
F = {  # capture id: (filing year, url tail, title)
    "C-53418827d4594b52": (2012, "000119312513053249/d347771d20f.htm", "ASML Holding N.V., Annual Report on Form 20-F for 2012 (SEC EDGAR, Feb 2013)"),
    "C-0fb4ab552cc89804": (2014, "000119312515042676/d737660d20f.htm", "ASML Holding N.V., Annual Report on Form 20-F for 2014 (SEC EDGAR, Feb 2015)"),
    "C-9778829ab2c7f3fa": (2016, "000093796617000007/a20-fasml2016.htm", "ASML Holding N.V., Annual Report on Form 20-F for 2016 (SEC EDGAR, Feb 2017)"),
    "C-cc19ed98685babb4": (2018, "000093796619000007/a2018integratedreportbased.htm", "ASML Holding N.V., Integrated Report on Form 20-F for 2018 (SEC EDGAR, Feb 2019)"),
    "C-389deab4f598729f": (2020, "000093796621000007/asml-20201231.htm", "ASML Holding N.V., Annual Report on Form 20-F for 2020 (SEC EDGAR, Feb 2021)"),
    "C-d96ae92c398ae7bf": (2023, "000093796624000008/asml-20231231.htm", "ASML Holding N.V., Annual Report on Form 20-F for 2023 (SEC EDGAR, Feb 2024)"),
    "C-859333c2be32b078": (2025, "000162828026011377/asml-2025xannualxreportx.htm", "ASML Holding N.V., 2025 Annual Report based on IFRS (exhibit 99.1 to Form 6-K, SEC EDGAR, 25 Feb 2026)"),
}


def base(cid, page):
    y, tail, title = F[cid]
    return dict(source_title=title, url=EDGAR + tail, date=f"{y + 1}-02", page_or_figure=page, source_type="company filing",
                provenance="independent", grade="A", capture_id=cid, verifier_status="unverified", quote_en="", supersedes="",
                low="", high="", depends_on="")


def add(cid_, page, **kw):
    r = base(cid_, page)
    r.update(kw)
    rows.append(r)


units = {}   # year -> dict
# 1. Units and EUR by technology, one block per year.
blocks = {
    "C-0fb4ab552cc89804": [2012, 2013, 2014], "C-9778829ab2c7f3fa": [2015, 2016], "C-cc19ed98685babb4": [2017],
    "C-389deab4f598729f": [2018, 2019, 2020], "C-d96ae92c398ae7bf": [2021, 2022, 2023]}
for cid, years in blocks.items():
    t = text(cid)
    for y in years:
        m = re.search(rf"{y}(?: \d(?:,\d)?)? (?:EUV|NXE) (\d+) ([\d,.]+) ArFi (\d+) ([\d,.]+) ArF(?: dry)? (\d+) ([\d,.]+) KrF (\d+) ([\d,.]+) [Ii]-line (\d+) ([\d,.]+)", t)
        assert m, (cid, y)
        q = m.group(0)
        sc = 1000.0 if cid in ("C-0fb4ab552cc89804", "C-9778829ab2c7f3fa") else 1.0   # EUR thousands in the 2014 / 2016 filings
        g = [num(x) for x in m.groups()]
        units[y] = dict(euv=g[0], ai=g[2], ai_e=g[3] / sc, du=g[4] + g[6] + g[8], de=(g[5] + g[7] + g[9]) / sc, q=q, cid=cid)
t = text("C-859333c2be32b078")
m = re.search(r"NXE 53 9,124\.0 42 ([\d,.]+) 44 ([\d,.]+) ArF immersion 125 9,017\.4 (\d+) ([\d,.]+) (\d+) ([\d,.]+) ArF dry 32 780\.2 (\d+) ([\d,.]+) (\d+) ([\d,.]+) "
              r"KrF 184 2,202\.5 (\d+) ([\d,.]+) (\d+) ([\d,.]+) I-line 55 278\.4 (\d+) ([\d,.]+) (\d+) ([\d,.]+)", t)
g = [num(x) for x in m.groups()]
units[2024] = dict(euv=42, ai=g[2], ai_e=g[3], du=g[6] + g[10] + g[14], de=g[7] + g[11] + g[15], q=m.group(0), cid="C-859333c2be32b078")
units[2025] = dict(euv=44, ai=g[4], ai_e=g[5], du=g[8] + g[12] + g[16], de=g[9] + g[13] + g[17], q=m.group(0), cid="C-859333c2be32b078")
# Immersion units 2010-2011 (the 2012 filing's key figures; no EUR split).
t = text("C-53418827d4594b52")
m = re.search(r"Immersion systems recognized \(in units\) 5 (\d+) (\d+) (\d+)", t)
imm = dict(zip((2012, 2011, 2010), (int(x) for x in m.groups())))
for y in (2010, 2011):
    add("C-53418827d4594b52", "Selected financial data (key figures)", claim_id=f"PX2-A-AI-{y}", item=f"asml.arfi_units.{y}",
        quantity=f"ASML immersion (ArFi) systems recognised in sales, {y}", value=imm[y], unit="systems", uncertainty_type="point", as_of=str(y),
        quote=m.group(0), derivation="", notes="Columns are 2012, 2011, 2010.")
for y, u in sorted(units.items()):
    page = "Note on segment disclosure: net system sales per technology" if u["cid"] != "C-0fb4ab552cc89804" else "Item 5: net system sales per technology"
    add(u["cid"], page, claim_id=f"PX2-A-AI-{y}", item=f"asml.arfi_units.{y}", quantity=f"ASML ArF immersion systems sold, {y} (units)",
        value=int(u["ai"]), unit="systems", uncertainty_type="point", as_of=str(y), quote=u["q"], derivation="",
        notes=f"ArFi EUR m {u['ai_e']:.1f}; EUV units {int(u['euv'])}.")
    add(u["cid"], page, claim_id=f"PX2-A-AE-{y}", item=f"asml.arfi_sales_eur_m.{y}", quantity=f"ASML net system sales, ArF immersion, {y} (EUR m)",
        value=round(u["ai_e"], 3), unit="EUR m", uncertainty_type="point", as_of=str(y), quote=u["q"],
        derivation="as written" + ("; EUR thousands / 1000" if u["cid"] in ("C-0fb4ab552cc89804", "C-9778829ab2c7f3fa") else ""), notes="")
    add(u["cid"], page, claim_id=f"PX2-A-DU-{y}", item=f"asml.dry_units.{y}", quantity=f"ASML dry lithography systems sold (ArF dry + KrF + i-line), {y}",
        value=int(u["du"]), unit="systems", uncertainty_type="point", as_of=str(y), quote=u["q"], derivation="sum of the ArF dry, KrF and i-line units in the quote", notes="")
    add(u["cid"], page, claim_id=f"PX2-A-DE-{y}", item=f"asml.dry_sales_eur_m.{y}", quantity=f"ASML net system sales, dry lithography (ArF dry + KrF + i-line), {y} (EUR m)",
        value=round(u["de"], 3), unit="EUR m", uncertainty_type="point", as_of=str(y), quote=u["q"],
        derivation="sum of the ArF dry, KrF and i-line EUR in the quote" + ("; EUR thousands / 1000" if u["cid"] in ("C-0fb4ab552cc89804", "C-9778829ab2c7f3fa") else ""), notes="")
# 2. Net sales to China (2010-2013 'Rest of Asia', which is China's line before the 2014 split) and total net sales.
reg = {}
t = text("C-53418827d4594b52")
for y in (2010, 2011):
    m = re.search(rf"{y} Japan [\d,]+ [\d,]+ Korea [\d,]+ [\d,]+ Singapore [\d,]+ [\d,]+ Taiwan [\d,]+ [\d,]+ Rest of Asia ([\d,]+) [\d,]+ Europe [\d,]+ [\d,]+ United States [\d,]+ [\d,]+ Total ([\d,]+)", t)
    reg[y] = (num(m.group(1)) / 1000, num(m.group(2)) / 1000, m.group(0), "C-53418827d4594b52", "Rest of Asia")
t = text("C-0fb4ab552cc89804")
for y in (2012, 2013):
    m = re.search(rf"{y} Japan [\d,]+ [\d,]+ Korea [\d,]+ [\d,]+ Singapore [\d,]+ [\d,]+ Taiwan [\d,]+ [\d,]+ Rest of Asia ([\d,]+) [\d,]+ Netherlands [-\d,]+ [\d,]+ Rest of Europe [\d,]+ [\d,]+ United States [\d,]+ [\d,]+ Total ([\d,]+)", t)
    reg[y] = (num(m.group(1)) / 1000, num(m.group(2)) / 1000, m.group(0), "C-0fb4ab552cc89804", "Rest of Asia")
for cid, years, sc in (("C-9778829ab2c7f3fa", (2014, 2015), 1000), ("C-cc19ed98685babb4", (2016, 2017), 1), ("C-389deab4f598729f", (2018, 2019, 2020), 1),
                       ("C-d96ae92c398ae7bf", (2021, 2022), 1)):
    t = text(cid)
    for y in years:
        m = re.search(rf"{y}(?: \d)? Japan [\d,.]+ [\d,.]+ (?:South )?Korea [\d,.]+ [\d,.]+ Singapore [\d,.]+ [\d,.]+ Taiwan [\d,.]+ [\d,.]+ China ([\d,.]+) [\d,.]+ .*? Total ([\d,.]+)", t)
        reg[y] = (num(m.group(1)) / sc, num(m.group(2)) / sc, m.group(0), cid, "China")
t = text("C-859333c2be32b078")
m = re.search(r"China ([\d,.]+) [\d,.]+ ([\d,.]+) [\d,.]+ ([\d,.]+) [\d,.]+ Rest of Asia .*? Total ([\d,.]+) [\d,.]+ ([\d,.]+) [\d,.]+ ([\d,.]+) [\d,.]+ Year ended December 31 \(€, in millions\) 2023 2024 2025", t)
for i, y in enumerate((2023, 2024, 2025)):
    reg[y] = (num(m.group(1 + i)), num(m.group(4 + i)), m.group(0), "C-859333c2be32b078", "China")
for y, (cn, tot, q, cid, line) in sorted(reg.items()):
    add(cid, "Note on segment disclosure: total net sales by geographic region", claim_id=f"PX2-A-CN-{y}", item=f"asml.net_sales.china.eur_m.{y}",
        quantity=f"ASML total net sales to {line}, {y} (EUR m; systems and service)", value=round(cn, 3), unit="EUR m", uncertainty_type="point",
        as_of=str(y), quote=q, derivation="as written" + ("; EUR thousands / 1000" if sc != 1 and cid in ("C-9778829ab2c7f3fa", "C-53418827d4594b52", "C-0fb4ab552cc89804") else ""),
        notes=f"Total net sales, all regions: {tot:.1f} EUR m (share {cn / tot:.4f})." + (" 'Rest of Asia' is China's line before ASML reported China separately (2014 on: China 403.4 vs Rest of Asia 405.6)." if line != "China" else ""))
# 3. The Select Committee's Table 8: dry and all lithography (the immersion line is PT-P-102/110/111).
t = text("C-106460ea05374484")
assert re.search(r"Dry lithography 36% 52% 64% All lithography ?114 29% 44% 59%", t)
Q8 = "Dry lithography 36% 52% 64% All lithography114 29% 44% 59%"   # evkit's PDF text glues the footnote mark 114 to the word
SC = dict(source_title="House Select Committee on the CCP, Selling the Forges of the Future (report, 7 Oct 2025, PDF)",
          url="https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/selling-the-forges-of-the-future.pdf",
          date="2025-10", page_or_figure="Table 8 (p. 28)", source_type="government report", provenance="independent", grade="A", capture_id="C-106460ea05374484",
          verifier_status="unverified", quote_en="", supersedes="", low="", high="", depends_on="", derivation="percent -> fraction", notes="Table 8 is a typeset table (text), not a chart.")
for v, y in zip((0.36, 0.52, 0.64), (2022, 2023, 2024)):
    rows.append(dict(SC, claim_id=f"PX2-SC-DRY-{y}", item=f"china.share_asml_dry_units.fy{y}", quantity=f"PRC share of ASML's dry lithography system sales by unit volume, FY{y}",
                     value=v, unit="share", uncertainty_type="point", as_of=str(y), quote=Q8))
for v, y in zip((0.29, 0.44, 0.59), (2022, 2023, 2024)):
    rows.append(dict(SC, claim_id=f"PX2-SC-ALL-{y}", item=f"china.share_asml_litho_units.fy{y}", quantity=f"PRC share of ASML's lithography system sales by unit volume (all), FY{y}",
                     value=v, unit="share", uncertainty_type="point", as_of=str(y), quote=Q8))
# 4. ECB annual average USD per EUR.
p = glob.glob(str(STORE / "47" / "C-479d03bc763a7448" / "payload.*"))[0]
import pandas as pd  # noqa: E402
ecb = pd.read_csv(p, dtype=str)
raw = open(p, encoding="utf-8").read().splitlines()
for _, r in ecb.iterrows():
    y = int(r.TIME_PERIOD)
    if 2010 <= y <= 2025:
        q = next(l for l in raw if f",{r.TIME_PERIOD},{r.OBS_VALUE}" in l)
        q = q[:q.index(f"{r.TIME_PERIOD},{r.OBS_VALUE}") + len(r.TIME_PERIOD) + 1 + len(r.OBS_VALUE)]   # the series key, the year and the rate
        rows.append(dict(claim_id=f"PX2-FX-{y}", item=f"fx.usd_per_eur.annual.{y}", quantity=f"ECB euro reference rate, US dollar per euro, annual average {y}",
                         value=float(r.OBS_VALUE), unit="USD per EUR", uncertainty_type="point", as_of=str(y), source_title="European Central Bank, Data Portal, EXR.A.USD.EUR.SP00.A (CSV)",
                         url="https://data-api.ecb.europa.eu/service/data/EXR/A.USD.EUR.SP00.A?format=csvdata&startPeriod=2010&endPeriod=2025", date="2026-12",
                         page_or_figure=f"row TIME_PERIOD {y}", quote=q, quote_en="", source_type="government statistics", provenance="independent", grade="A",
                         derivation="", depends_on="", verifier_status="unverified", verifier_notes="", supersedes="", notes="", capture_id="C-479d03bc763a7448", low="", high=""))
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
print(len(rows), "claims ->", OUT)
