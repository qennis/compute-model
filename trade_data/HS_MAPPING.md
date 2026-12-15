# HS mapping decisions

Pulled 2026-10-08. All national lines come from the UN Comtrade tariff-line endpoint (`getTariffline`), which returns each reporter's own 8–10 digit codes but **no descriptions**. Descriptions below come from the US HTS REST service (`hts.usitc.gov`, cached in `raw/hts/`, table in `clean/us_hts10_desc.csv`), Japan Customs' 2026 tariff schedule, and the Chinese tariff lookup hsbianma.com. Where a description is from my own reading of the tariff rather than a fetched source, it says so.

## Things that apply to every table

- **Taiwan** is Comtrade partner code 490 ("Other Asia, nes"). The clean files relabel it `TWN`. Taiwan is not available as a reporter in monthly tariff-line data, so there is no Taiwan mirror series.
- **Flow codes differ by reporter in tariff-line data.** The US files exports as `DX` (domestic) + `RX` (re-exports) and has no `X`; Thailand files `FM`/`RM` and `DX`/`RX`. The clean files fold these into `M` and `X`. Where a reporter files `X` and `RX` together (Malaysia), `X` is kept as the total.
- **Value** is Comtrade `primaryValue`: CIF for imports (FOB-type customs value for US imports), FOB for exports.
- **Quantity** is the reporter's first statistical unit. `net_kg` is Comtrade's net weight when the reporter supplies one. Comtrade carries US weight only patchily; kilograms for US lines come from Census (see the last section).
- **China stops at 2024-12 in monthly data on Comtrade** and has an annual 2025 file. China's own portal (stats.customs.gov.cn) returns empty tables to scripted queries, so nine files were exported through a browser and saved in `raw/gacc/` (`gacc_{import|export}_{batch}_{year}.csv`, GB18030, USD). They cover 2024-01 to 2026-08 for: imports of 84862031, 84862039, 84869010/20/91/99, 37079090, 37071000, 84141000, 84818040, 90261000, 90328990, 85044099, 85437099, 69091200, 70200013, 40169310; exports of 85051110, 85051190, 85340010, 85340090, 85322410, 85322490, 81129290 (unwrought gallium). The 2024 months match Comtrade's China data to within 0.01% (0.13% on one small line). The portal splits its database 18 months back; the browser session got full calendar years in one query each. Partner names come from the gallium project's GACC code list, copied to `raw/gacc/trading_partner_codes.csv`.
- **HS2017 → HS2022.** None of the HS6 codes used here was split or merged in HS2022 except chapter 81: gallium, germanium, indium, niobium, vanadium moved out of 8112.92/8112.99 "other" baskets only at the *national* level (see C below). The US series starts in 2023, after the change, so no concordance was needed. China's 2019–2021 lines for the section A codes are the same 8-digit codes as 2022–2025.

## A. China's imports of fab tools, parts and consumables

China publishes 8 digits. Its 10-digit codes (the last two are regulatory suffixes) are **not** in Comtrade or in the public customs portal, and three of them are exactly the lines this project wants:

| 10-digit line (not public) | What it is |
|---|---|
| 8486.2039.40 | ArF immersion (ArFi) lithography machines |
| 8486.9099.10 | Parts and accessories of lithography equipment |
| 3707.9090.10 | Photoresist |

So immersion scanners, litho parts and photoresist proper cannot be isolated from public data. Each sits inside an 8-digit line with other goods.

### 8486.20 and 8486.90 (China 8-digit)

| Code | Description (hsbianma.com) | Used as |
|---|---|---|
| 84862010 | Oxidation, diffusion, annealing, other thermal | context |
| 84862021 / 22 / 29 | CVD / PVD / other deposition | context |
| **84862031** | Step-and-repeat lithography machines (steppers) | litho units |
| **84862039** | Lithography machines not elsewhere specified (holds scanners: i-line, KrF, ArF, ArFi, EUV at 10 digits) | litho units |
| 84862041 / 49 | Plasma dry etch / other etch and strip | context |
| 84862050 | Ion implanters | context |
| 84862090 | Other | context |
| 84869010 | Parts of lifting/handling machines | SME parts |
| 84869020 | Parts of wire bonders | SME parts |
| 84869091 | Sputtering target assemblies with backing plate | SME parts |
| 84869099 | Other parts of 84.86 machines (90–94% of 8486.90 by value; includes litho parts) | SME parts |

**Litho classification changed in mid-2023.** Until about July 2023, high-value Dutch machines (monthly average unit values of $40–75M in several months) appear under 84862031; from August 2023 they appear under 84862039, and 84862031 from the Netherlands drops to ~$6–7M per unit. The two lines are therefore always summed. Units are machines (`u`).

The Netherlands has a single CN8 line, 84862000, for all wafer-fab machines. It has **no machine count**: Comtrade's `qty` for it repeats kilograms and Comext has no supplementary unit. Dutch mirror data therefore gives value and weight only.

### Subsystems and consumables outside 8486

None of these lines is semiconductor-specific except one quartz subline. They are whole-economy lines, so they can show a surge but cannot size fab demand.

| Item | HS6 | China 8-digit lines present | Note |
|---|---|---|---|
| Vacuum pumps | 8414.10 | 84141000 (single line) | All vacuum pumps, incl. non-fab |
| Valves | 8481.80 | 84818021, 29, 31, 39, 40, 90 | 84818040 (other valves) is the largest; no fab line |
| Mass-flow controllers | 9026.10, 9032.89 | 90261000; 90328911, 12, 19, 90 | MFCs are a small part of 90328990 ($4.1B) |
| RF generators | 8504.40 and 8543.70 | 85044013, 14, 15, 19, 20, 30, 91, 99; 85437091, 92, 93, 99; also pulled 85432010, 90 | See below |
| Technical ceramics | 6903, 6909, 6914 | 69031000, 69032000, 69039000; 69091100, 69091200, 69091900, 69099000; 69141000, 69149000 | 69091200 = Mohs ≥9 (alumina, SiC) is the closest to chamber parts |
| Quartz parts | 7020.00 | 70200011, 12, **13**, 19, 91, 99 | **70200013 includes "quartz reaction tubes and holders for semiconductor wafer production"** (10-digit 7020.0013.01) plus other fused-quartz industrial articles |
| O-rings and seals | 4016.93 | 40169310, 40169390 | All rubber seals |
| Photoresist | 3707.90 **and 3707.10** | 37079010 (film/photo processing), 37079020 (copier chemicals), 37079090 (other); 37071000 | See below |

**RF generators: no clean line.** Chinese declarations of 射频电源 (RF power supply) go to 8504.4019 and 8504.4099 (static converters, other) and 8504.4015; RF matching networks go to 8543.7099. RF generators shipped as part of a tool kit go to 8486.9099. I pulled all of 8504.40, 8543.70 and 8543.20 and report them as two groups ("static converters" and "RF/other electrical machines"). Both groups are dominated by non-fab goods. Treat them as a noise-limited check, not a measure.

**Photoresist: two headings, and a 2020 reclassification.** Chinese declarations put photoresist under both 3707.9090 (10-digit 3707.9090.10 "photoresist") and 3707.1000 (sensitising emulsions; examples on hsbianma include "photoresist for semiconductor lithography"). The data show a reclassification between them: China's 3707.10 imports fell from $1,245M (2019) to $621M (2020) to $58M (2025), while 3707.90 rose from $0.56B to $1.36B to $2.61B. Any series starting before 2021 must add the two. From 2021 on, 3707.90 carries 97–98% of the combined value. No semiconductor-specific 8-digit line exists in China, and Japan has a single line each (3707.10-000, 3707.90-000). Korea has a 10-digit semiconductor-photoresist line in its national tariff, but Korea files only 6 digits to Comtrade for chapter 37, so that benchmark was not obtainable.

### Mirror exporters

Japan (9-digit), Netherlands and Germany (CN8), US (Schedule B 10-digit), Korea, Singapore, Malaysia. Grouping is by HS6 prefix, so national suffixes do not matter. Last month available: Japan, Netherlands, Germany, US 2026-07; Malaysia 2026-08; Singapore 2026-03; Korea 2025-12. The stockpiling test uses the six exporters that reach 2026-03 (all but Korea).

## B. US grid equipment (HTS 10-digit)

| HTS10 | Description | Unit |
|---|---|---|
| 8504.21.0020 / 40 / 60 / 80 | Liquid-dielectric transformers ≤50 kVA / 50–100 / 100–500 / 500–650 kVA | No. |
| 8504.22.0040 / 80 | 650–2,500 kVA / **2,500–10,000 kVA** | No. |
| 8504.23.0041 / 45 / 80 | 10–60 MVA / 60–100 MVA / **>100 MVA** | No. |
| 8504.31.2000, .4035, .4065, .6000 | Other transformers ≤1 kVA (unrated; <40 VA; ≥40 VA; 1 kVA) | No. |
| 8504.32.0000 | 1–16 kVA | No. |
| 8504.33.0020 / 40 | 16–50 kVA / 50–500 kVA | No. |
| 8504.34.0000 | Other (dry-type etc.) >500 kVA | No. |
| 8504.40.4000 | Speed drive controllers for electric motors | No. |
| 8504.40.6001 / 07 / 12 / 18 | Power supplies for ADP machines, suitable for physical incorporation: ≤50 W / 50–150 / 150–500 / >500 W | No. |
| 8504.40.7001 / 07 / 12 / 18 | Power supplies for ADP machines, other (external): same wattage bands | No. |
| 8504.40.8500 | For telecommunication apparatus | No. |
| 8504.40.9510 / 20 / 30 / 40 | Rectifiers and rectifying apparatus, power supplies: ≤50 W / 50–150 / 150–500 / >500 W | No. |
| 8504.40.9550 | Other rectifiers | No. |
| 8504.40.9570 | Inverters (through 2025) | No. |
| 8504.40.9571–9579 | Inverters by capacity, new in 2026: ≤200 W / 200–650 W / 650 W–20 kW / 20–125 kW / 125 kW–1 MW / other | No. |
| 8504.40.9580 | Other static converters | No. |
| 8507.60.0010 | Li-ion batteries for electric vehicles | No. |
| 8507.60.0020 | Li-ion, other (through 2025) | No. |
| 8507.60.0030 / 0090 | New in 2026: battery energy storage systems fully encased in a housing / other | No. |

- **The HTS REST service omits header rows**, so `clean/us_hts10_desc.csv` mislabels the parents of some 8504.40 lines. The headers above ("Power supplies for ADP machines", "Rectifiers… power supplies", "Inverters") are from my reading of the HTS. The wattage bands and suffixes are from the fetched data.
- **UPS has no line of its own.** IT-type UPS units are generally entered under 8504.40.70 (ADP power supplies, other), larger or non-IT UPS under 8504.40.9580 or the rectifier lines. Server power supply units are 8504.40.6018 (>500 W, built in). The report gives every line so the reader can choose.
- **The 2026 splits** (8504.40.9570 → 9571–9579; 8507.60.0020 → 0030 + 0090) break 10-digit series at January 2026. A few January 2026 entries still use the old codes.
- **Mexico:** 7225.11 (grain-oriented electrical steel, width ≥600 mm), plus 7226.11 (GOES <600 mm) and 7225.19 (non-oriented) for context; 8504.23.
- **Korea:** 8504.23 exports to the US. Korea's quantity for this line is kilograms, not units.

## C. Minerals and components

| Item | Line | Note |
|---|---|---|
| Sintered NdFeB magnets | US 8505.11.0070 | Other 8505.11 lines: .0010 alnico, .0030 ceramic, .0050 SmCo, .0090 other. China export side: 85051110 (rare-earth permanent magnets), 85051190 (other metal magnets) |
| Rare-earth metals | US 2805.30.0005–0090 (La, Ce, Pr, Nd, other); Japan 2805.30-000 (single line) | **Dy and Tb metal have no line of their own in either country** |
| Rare-earth compounds | US 2846.90.xx; Japan 2846.90-210 (yttrium oxide), -220 (lanthanum oxide), -290 (other) | Dy/Tb oxides sit in Japan's -290 with everything else |
| Gallium | US **8112.92.1000** (unwrought gallium, waste, powder) | Wrought gallium falls in 8112.99.9100 (other) |
| Germanium | US 8112.92.6000 and 8112.92.6500 (unwrought germanium; the header row is missing from the fetched HTS data, so this is my reading), **8112.99.1000** (wrought/other) | |
| PCBs | 8534.00 (US: .0020 multilayer ≥3 layers, .0040, .0050, .0070, .0080 flexible, .0085, .0095) | Bare boards only. Populated boards are 8473.30.11 |
| MLCCs | 8532.24 (US .0020 chips, .0040 axial, .0060 radial) | |
| Computer parts | 8473.30 (US .1140 memory modules, .1180 other printed circuit assemblies, .2000, .5100, .9100) | .1180 is the bulk and includes GPU/accelerator boards |
| Servers | 8471.50 (processing units), 8471.80 (other units) | |
| Connectors, fans, pumps | 8536.69, 8414.59, 8413.70 | Whole-economy lines |

Sub-tier: imports of 8534, 8532.24 and 8505.11 by Mexico, Thailand, Malaysia and Vietnam, by origin, and their exports of the same lines by destination. Vietnam's tariff-line data ends at 2023-12; for 2024–2025 the tables use China-reported exports to Vietnam and US-reported imports from Vietnam (marked `mirror`).

## Census and e-Stat (added after the first pull)

- **US Census** (`scripts/census.py`): general imports, customs value, HTS10, monthly 2022-01 to 2026-08, first and second quantity. Used for kilograms on lines whose first unit is "No." (8505.11 magnets, 8507.60 Li-ion) and for 2022 unit counts, which Comtrade's tariff-line files lack. Census values are customs value; Comtrade's US import values are CIF, about 5–8% higher.
- **The 2026 quantity errors are in Census itself.** 8504.22.0080 shows 580,879 units from all origins in January–August 2026 against 26,157 in 2025, and 8504.23.0080 shows 68 Chinese units in March 2026 weighing 9.6 t each. Kilograms for transformer lines are only populated from 2026.
- **Japan e-Stat** (`scripts/estat.py`): Japan Customs 9-digit data, tables 0003425293/94 (2021–2025) and 0004049306/26 (2026). Quantity used is "Quantity2" (kg for the chemical and metal lines). Values are thousand yen, converted with ECB monthly average rates.
- **Japan 8112.92 / 8112.99:** -100 indium, -200 vanadium, -910 germanium, -990 other (unwrought); 8112.99: -100 niobium-titanium alloys, -200 germanium, -910 vanadium, -990 other. **Gallium has no line**; unwrought gallium is in 8112.92-990.

## v2 pull (corpus agent TR, 2026-10-26)

The v2 pull (`scripts/codes_v2.py`, `pull_v2.py`, `run_v2.py`) takes its code families from two places: every HS family in `docs/data_requests/gacc_pull_2026-10-26.csv` (column 3) and every code above. That gives 68 families, or 54 query prefixes once nested codes are dropped. Each family is pulled at the national-line level: China 8-digit, US 10-digit, Japan 9-digit, EU CN8, Korea 10-digit, Singapore and Malaysia 8-digit. Families new in v2: 8486.10/.40 (inside 8486), 9031.41, 9031.49, 9030.82, 8456.11, 6804.21, 6804.22, 8202.39, 8207.90, 8542.31/.32/.33/.39 and 2846.10.

- **Japan 9-digit lines for the classification questions** (export statistical schedule, 2026-01-01, stored in `raw/trade_v2/customs_jp/`):
  - 6804.21-100 is diamond wheels for cutting, 6804.21-200 for grinding, 6804.21-900 other; all in kg.
  - 8202.39-000 is circular saw blades, other (including parts), counted in units and kg.
  - 8207.90-200 is interchangeable tools with a diamond working part (units and kg); 8207.90-900 is other.
  - 8486.90-000 is a single parts line; 6909.12-000 is technical ceramics of Mohs hardness 9 or more.
- **China 8-digit lines for the same questions:** 6804.2110 is agglomerated-diamond wheels; 8202.3910 is diamond or CBN circular saw blades and parts; 8207.9010 is interchangeable tools with a superhard working part. `docs/data_requests/classification_notes.md` explains where dicing blades and SiC rings are declared.
- **8547.90 is not in the families.** It holds insulating quartz and ceramic chamber rings (CBP N034941). It was pulled once, as China's annual imports 2019–2025, for the classification note only.
