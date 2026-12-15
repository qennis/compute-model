# Pair 4 advocate: working notes (Round 1)

## Constraint hit
The shared WebSearch budget (200 per turn, all agents) ran out partway through Round 1. After that, only WebFetch on URLs already known (USGS MCS PDFs, company releases) was possible. The gaps below are partly a result of this.

## Rough calcs (not in ledger as standalone rows)
- Direct China-to-US magnet flow: ~500-600 t/mo, so ~6-7 kt/yr (P4A-020). Compare US nameplate: MP Independence 3 kt (from 2026-27), eVAC 2 kt (running), MP 10X 7 kt (2028+).
- US Ga use is ~19 t/yr (P4A-004). Alcoa Wagerup alone (100 t/yr) would be ~5x that. A one-year US stockpile is ~19 t, or ~$11M at $580/kg.

## Gaps / next-round targets
1. **Embedded magnets.** DC fans, CDU pumps and chiller motors, by tonnage and by origin (Nidec, Delta, EBM-Papst plants). HDD unit shipments for 2025-26 and per-drive magnet mass.
2. **Components.**
   - MLCC: Murata, Samsung, Yageo plant locations and China share; BaTiO3 and Ni inputs.
   - ABF substrates: Ajinomoto film is Japan-made; Ibiden and Unimicron plant locations.
   - CCL, copper foil and glass cloth: China share, and the Nittobo T-glass shortage.
   - Server PSUs: Delta and Lite-On Thailand vs China output.
   - Connectors: Amphenol and Luxshare.
3. **USITC DataWeb.** 8471.50/.80, 8473.30, 8504.40 (PSUs), 8532.24 (MLCC), 8534 (PCB) by origin, 2023-2026.
4. **Status of the Nov 10 / Nov 27 2026 expiry.** Was an extension announced at the Sept 24 2026 Trump-Xi meeting?
5. **Other minerals.**
   - Almonty Sangdong tungsten output 2026.
   - Perpetua and US Antimony ramp.
   - Umicore and Teck germanium volumes.
   - DLA actual holdings (vs AMP authorizations).
   - Fluorspar, high-purity quartz (Spruce Pine) and silicon metal are not yet covered.
6. **Absence-of-evidence check.** Search for any reported 2025 data-center or server line disruption from magnet or Ga/Ge shortages.

## Round 2 (WebFetch only): resolved
- **Truce.** Extended to 2027-01-10 per MOFCOM, 2026-09-28 (P4A-036). Primary source URL is in the ledger. Tell other pairs.
- **New China levers found** in MOFCOM's 2026 announcement index (https://www.mofcom.gov.cn/zcfb/blgg/gg/2026/index.html):
  - Ann. 1: Japan military end-use ban.
  - Ann. 11 and 27: 40 Japanese entities added to the control list.
  - Ann. 23: MP Materials and USA Rare Earth added to the control list.
  - Ann. 26: whistleblower regime.
  - Ann. 29: helium export ban, Jul 2026. Relevant to Pairs 1 and 2.
  - Ann. 34: dual-use controls on drones to the US.

## Searches wanted in Round 3 (~45 budget)
1. Does the extension cover the Ann. 46 Art. 2 Ga/Ge/Sb ban to the US (Nov 27)?
   - MOFCOM 公告 镓 锗 锑 暂停 延至2027
   - "gallium germanium suspension extended 2027"
2. USITC DataWeb by origin, 2023 to H1 2026, for:
   - 8471.50 / 8471.80 / 8473.30 (servers and boards)
   - 8504.40 (PSUs)
   - 8532.24 (MLCC)
   - 8534 (PCB)
   - 8505.11 (magnets)
3. MLCCs:
   - Murata production by country (integrated report)
   - Samsung Electro-Mechanics Tianjin share
   - Yageo China plants
   - 风华高科 / 三环 share
   - MLCC count per GB300 NVL72 rack
4. Server PSUs:
   - Delta Electronics annual report, production by region; 台达 泰国 产能 AI 电源
   - Lite-On server power plants
5. Cooling:
   - GB300 CDU suppliers (Vertiv, CoolIT, Boyd, Envicool 英维克, Auras)
   - EC fan makers Nidec, ebm-papst, Delta: plant locations and magnet type (ferrite vs NdFeB)
6. Magnet tonnage:
   - Western Digital FY2026 10-K rare-earth language
   - HDD unit shipments 2025 (TrendFocus)
   - grams of NdFeB per nearline HDD
   - NdFeB per MW of data center (fans, pumps, chillers)
7. DLA:
   - "Annual Materials Plan FY2026" PDF
   - "2025 Report on Stockpile Requirements"
   - NDS acquisitions under the OBBBA $2B
8. Japan MOF Dy import statistics, 2024 vs 2026 (to settle challenge #2).
9. Ramps:
   - Almonty Sangdong first concentrate
   - Perpetua first antimony date
   - Umicore germanium 2026 volumes
   - Teck Trail germanium
   - USA Rare Earth Stillwater output
   - Vulcan Elements start
   - Alcoa Q3 2026 gallium timeline
10. IEA sintered-magnet share (to settle challenge #4); TPCA China-location share of Taiwanese PCB output (to settle challenge #5).

## Round 3 (22 searches used)
- **Ga/Ge/Sb coverage of the extension.** Still unconfirmed. MOFCOM's announcement index has no implementing announcement as of Oct 3 (P4A-045). Watch for one before Nov 10 and Nov 27.
- **Magnet tonnage.** ORNL measures 22 g per enterprise HDD. At ~150M HDDs/yr, that is at most ~3.3 kt, about 1.3% of global NdFeB. Rare-earth-free EC fans exist (ebm-papst).
- **DLA.** Holdings remain unfindable. Project Vault ($12B) is the commercial-user stockpile, with volumes undisclosed.
- **Components.**
  - Delta Thailand AI power supplies: ~$5.8B/yr run-rate, made in Thailand, India and Slovakia.
  - Murata production by country: not found.
  - HS 8473 imports: China 20% in 2023 (stale).

## Searches wanted in Round 4
1. MOFCOM 公告 暂停实施 2027年1月10日 (implementing announcement).
2. Murata, Samsung Electro-Mechanics and Yageo: MLCC capacity by country.
3. TPCA 2025 split of Taiwanese-owned PCB output: mainland China vs Taiwan vs SEA.
4. USITC/Census 2025 imports for 847330, 850440 and 853224 by origin; try dataweb.usitc.gov or census.gov/foreign-trade.
5. MP Q3 2026: magnet tonnage and Dy/Tb output (early Nov).
6. Lynas Malaysia Dy/Tb nameplate.
7. Nidec / Delta / Sanyo Denki server-fan magnet type.
8. Chiller compressor magnets (Danfoss Turbocor, NdFeB?).
9. Amphenol 10-K long-lived assets by country, 2023–25.
10. IEA GCMO 2026 sintered-magnet share.

## Round 4 (13 searches used)
- **Ga/Ge/Sb extension.** Still no MOFCOM implementing announcement as of Oct 8. English and Chinese searches found only Nov 2025 items.
- **DLA holdings.** Not public. Propose closing as "unknown".
- **New, against my prior:** gallium, Dy, Tb and Y exports to Japan were zero in June 2026 (P4A-060).
- **New, for my prior:** VAC moved its procurement to non-China oxide suppliers (P4A-061).

## Remaining for final round
- MP Q3 2026 results (early Nov): magnet tonnage and Dy/Tb output.
- Alcoa Q3 call: gallium date.
- Any MOFCOM implementing announcement before Nov 10.
