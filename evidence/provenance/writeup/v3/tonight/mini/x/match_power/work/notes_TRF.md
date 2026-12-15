# TRF notes: large power and distribution transformers (`west.transformer.*`)

Researcher code TRF. Claims: `work/claims_TRF.csv` (PW-TRF-001 to 050). Sources: `sources/PW-TRF-NNN.txt`. Every quote was checked by script against the saved text (whitespace and zero-width characters normalised; the Reuters/Kitco text contains invisible U+200B characters inside words). GOES was left to the GOES researcher.

## Headline findings
1. **China's direct share is small and has not risen.** US-reported imports in 2025 (UN Comtrade, HS 6-digit): 8504.23 (>10 MVA) 2.2% China by value (2024: 2.8%); 8504.22 (650 kVA-10 MVA) 7.7% (rising from 4.9% in 2023); 8504.21 1.5%; 8504.33 1.5%; 8504.34 3.9%. Across the five grid-class lines China is **3.5% of US$9.09bn** of imports. AJOT puts China at 3% of US transformer imports in the 12 months to June 2026 (PW-TRF-009). Imports are about 80% of power-transformer supply and 25-50% of distribution supply, so China is **about 2-3% of US supply**.
2. **The Chinese units that do arrive go mainly to data centres.** Wood Mackenzie (Aug 2026) says utilities "have been largely avoiding Chinese suppliers" and that data centres have been buying Chinese 100 MVA+ units to cut lead times (PW-TRF-010). The share facing a DC build is therefore above 3%.
3. **The US is cutting this supply itself.** EO 14420 (26 Aug 2026; DOE rules due within about 120 days) lets DOE ban bulk-power equipment from China and other covered countries. In the TC and R4 cases, part of the Chinese supply may already be gone before any Chinese retaliation. I propose a `pre_cut` row (below).
4. **Chinese-press claims of a US export surge (+182% in 2025) do not show up in US grid-class import data** (PW-TRF-013 vs 001-003). A Hong Kong report citing customs data says exports to North America fell 4.35% in Jan-Aug 2025 (PW-TRF-014). The secondary claim of ">8,000 high-power units from China in 2025, up from <1,500 in 2022" (PW-TRF-012) conflicts with Comtrade: China's unit counts in 8504.22 plus 8504.23 were 10,729 in 2023 and 11,250 in 2025. Use value shares, not unit counts.
5. **Embedded Chinese content:** Mexico (19.4%), Korea (18.0%) and Brazil (12.8%) supply about half of 8504.23 imports (PW-TRF-007). The only documented Chinese core material in allied-made units is Hitachi Energy's Chinese amorphous steel at its Quebec plant (PW-TRF-016, CRS citing DOE). I found no source on Chinese GOES or cores inside Korean or Mexican units; that sits with the GOES researcher.
6. **Supply is short but the gap is closing slowly.** Wood Mackenzie estimates of the shortfall:
   - 30% for power transformers in 2025 (PW-TRF-018)
   - 15% for power transformers and 8% for substations in 2026 (PW-TRF-011)
   - 7% for large substation units in 2026 and still 7% in 2030 (PW-TRF-020, Nov 2026)

   An Aug 2025 forecast had the shortfall falling to 5% by 2030 (PW-TRF-019).

   Lead times:
   - Power transformers: 128 weeks (Q2 2025)
   - GSUs: more than 160 weeks (Q1 2026)
   - Large substation units: over 3 years (late 2026)
   - Distribution units: 30-65 weeks
7. **Non-Chinese supply is growing quickly, led by Korea.**
   - Korea's >10 MVA exports to the US roughly doubled year on year in Jan-Oct 2025 (PW-TRF-043).
   - Korea's share of US 8504.23 imports rose from 12% to 18% between 2024 and 2025.
   - Units of >10 MVA imports grew 6.8% per quarter over 2023-25, slowing to 4.1% per quarter in 2025 (PW-TRF-008).

   Plant dates:
   - Hyosung Memphis: 130 units/yr, rising to 200 in early 2026 and over 250 in 2027, plus another +50% by 2028
   - HD Hyundai Alabama: +50%, April 2027
   - Siemens Charlotte: early 2027, 24 rising to 57 units/yr
   - Eaton Jonesville (South Carolina): 2027
   - Hitachi South Boston: 2028, slipped to about 2029
   - Prolec GE Goldsboro: 220 to 420 medium-power units/yr by 2030
   - WEG Missouri: +50% by 2028 (press-release page blocked; search snippet only, no claim)
8. **Data centres outbid in practice by buying production slots years ahead.** Evidence:
   - "Power First" slot reservations with Korean makers (PW-TRF-032)
   - Premium slot purchases before sites are chosen (PW-TRF-031)
   - HD Hyundai's KRW 1.12tn framework with a big-tech buyer, and Hyosung's hyperscaler orders
   - Small utilities pushed to foreign bids (PW-TRF-034)

   Data centres' share of GE Vernova Electrification orders was about 36% in H1 2026 (PW-TRF-028). Korean makers' current revenue is about 10% DC/AI (PW-TRF-029). Wood Mackenzie puts DCs at under 2% of the power-equipment market in 2020 and 40% by 2030 (PW-TRF-026, 027).
9. **Stocks are thin for new build.** Large transformers are built to order. Utility LPT spares (116% of "most crucial" units, +10% since 2016; PW-TRF-045) are reliability reserves, not a buffer for new DC capacity. Distribution stocks exist for storm restoration (e.g. a co-op pool of about 10,000 units, PW-TRF-047). I found no data on merchant or developer inventory.

## Proposed ranges (low / central / high)

| param | current | proposed | claims | method | reason |
|---|---|---|---|---|---|
| west.transformer.china_share | 0.015/0.04/0.2 | **0.01/0.03/0.10** | 001-006, 009, 010, 017, 015 | transformation + bounding | China is 3.5% of grid-class imports (2025, value) times an import share of 0.5-0.8, giving 0.02-0.03 of supply. The high end covers DC-weighting: if most Chinese units go to DCs and DCs are about 20% of the market, China could be about 10-15% of DC-bound supply. The 0.2 high is not supported for the direct share. |
| west.transformer.stock_months | 1/3/12 | **0.5/2/6** | 045, 047, 046 | judgement | Units are built to order. LPT spares are reliability stock. Developers' pre-ordered units in transit or in yards are the only buffer. |
| west.transformer.stock_own | 0/0.5/3 | **0/0.5/2** | 045, 047, 031, 032 | judgement | Same evidence. Pre-ordered slots are a queue, not a stock. |
| west.transformer.supply_own | 0.65/0.8/1.05 | **0.70/0.85/0.95** | 018, 011, 020, 019, 017 | pooling (WoodMac deficits) | 2025 PT 0.70; 2026 PT 0.85; substations 0.92-0.93; distribution 0.94. No source supports above 1. |
| west.transformer.supply_ratio0 | 0.6/1.2/1.8 | **0.6/0.9/1.3** | as above | judgement | The input is in deficit, so a central below 1 relative to demand is more defensible; this is a multiplier on supply_slack, so it is left wide. |
| west.transformer.supply_growth | 0.02/0.05/0.07 | **0.02/0.04/0.07** | 008, 019, 035, 037 | transformation + bounding | Import units grew 4.1%/q (2025) to 6.8%/q (2023-25). WoodMac's deficit closing from 30% to 5% while PT demand grows about 10%/yr implies supply growth of about 16%/yr (3.8%/q). Single plants grow 8.5%/q (Hyosung), but that is not the aggregate. |
| west.transformer.sub_cover | 0/0.5/1 | **0.3/0.7/1.0** | 043, 044, 007, 001 | bounding | The Chinese direct supply to replace (about US$90M in 8504.23 plus US$165M in 8504.22) is small next to the yearly growth in Korean exports alone (+US$390M in 8504.23, 2024 to 2025). Cover is limited by the overall deficit, not by capability. |
| west.transformer.sub_start_yr | 2027 | **2027 (keep)** | 040, 037, 039 | primary dates | Siemens (early 2027), Eaton (2027), HD Hyundai 2nd plant (April 2027). |
| west.transformer.sub_end_yr | 2028/2029/2033 | **2028/2029.5/2031** | 036, 038, 041, 019, 020 | primary dates + judgement | Hyosung +50% by 2028; Hitachi about 2029; Prolec 2030; WoodMac shortfall persisting to 2030 (7%) argues against 2028 as central. |
| west.transformer.dc_share | 0.05/0.15/0.4 | **0.08/0.18/0.35** | 026, 027, 028, 029 | pooling + judgement | 10% of Korean makers' revenue (lagging); 36% of GEV electrification orders (leading, all equipment); WoodMac 2% (2020) rising to 40% (2030) of all power equipment. DCs weigh less on LPTs than on MV units and switchgear. |
| west.transformer.outbid | 0/0.3/1 | **0.2/0.4/0.7** | 030, 031, 032, 033, 034 | judgement | Strong qualitative evidence of premium slot buying. Utilities also hold multi-year frameworks, and outbidding works through queue position over years, so full takeover (1.0) is unlikely within a quarter. |
| west.transformer.alpha | 0/0.3/1 | **0.1/0.3/0.6** | 042, 050, 021 | judgement | OEMs are wary of adding capacity because of demand uncertainty and labour limits. A cut that a deal ends within months would bring little extra response. The model (050) shows trade disruption nearly doubling unmet demand. |
| west.transformer.resp_lag_q | 4/8/20 | **4/9/14** | 021, 022, 020, 024, 049, 037 | transformation | Large-unit lead times are 128-160+ weeks (10-12 q, rising to 12+). Distribution lead times are 30-65 weeks (3-5 q). New plants take about 4-6 q after groundbreaking (HD Hyundai Mar 2026 to Apr 2027) up to about 12 q (Hitachi). |
| west.transformer.upkeep | 0.0005/0.002/0.006 | **0.0008/0.0015/0.003** | 048 | transformation | IEEE 493 failure rates of 0.0041-0.0062 per unit-year are 0.0010-0.0016 per quarter; the high end allows about 1%/yr including retirements. |
| lever, q, e | Z / 1 / 0 | keep | - | - | No evidence. |

### Proposed new rows
- `west.transformer.pre_cut`, 0 / 0.3 / 0.9, share. This is the part of Chinese transformer supply already removed by US policy (EO 14420 rules due late 2026; OBBB FEOC rules). The scope for DC loads is unclear (PW-TRF-010, 011). Grade D, judgement.
- `west.transformer.reroute`, 0 / 0.2 / 0.5, share. This is the part of a Chinese cut that still arrives as Chinese cores or steel inside Mexican or Canadian units (PW-TRF-016, 015). Grade D; co-ordinate with the GOES researcher.

## Biggest unknowns
- How much Chinese core material or GOES is inside Mexican, Korean and Brazilian units (about 50% of >10 MVA imports). No source found.
- China's share of **data-centre-bound** transformer supply specifically. WoodMac says it is disproportionate but gives no number.
- Whether DOE's EO 14420 rules cover DC-side substations (69 kV+ only; distribution excluded).
- US domestic unit output by size class. I found no official production statistic. Census Current Industrial Reports for transformers were discontinued, and the Census API now needs a key.
- 2026 monthly trade data. The Comtrade preview quota ran out and the Census API needs a key, so I could not pull 2026 data. Only the AJOT 12-months-to-June-2026 figure covers 2026.

## Interview questions
1. For a hyperscaler procurement lead: what share of your 2025-26 substation and MV transformer units were Chinese-built, and how many months of units are sitting ordered-but-uninstalled in yards?
2. For Korean or Mexican OEMs: what share of core steel or finished cores in US-bound units came from China in 2025-26?
3. For a utility procurement head: when a DC customer and your own capex compete for the same OEM slot, who wins, and at what premium?
4. For OEMs (Hitachi, Siemens Energy, GEV/Prolec): how many incremental >100 MVA units per year will US plants add in 2027, 2028 and 2029?
5. For DOE: does the EO 14420 implementing rule cover customer-owned 69 kV+ substations at data centres?

## LOG
Sources opened (saved in scratch `raw/`, copied to `sources/` when cited):
- UN Comtrade public preview API: US imports HS 850421-850434, 2023-2025, all partners.
- Wood Mackenzie: "Transformer troubles" (Aug 2025), "Mind the gap" (Oct 2025), lead-times opinion (Apr 2024), EO 14420 press release (Aug 2026), ACP "Making the connection" exec summary PDF (charts not extractable).
- POWER Magazine (Jan 2026); Reuters via Kitco (Jul 2026); Foley (Sep 2026); EEPower (Aug 2025); T&D World (2025); VKTR (Nov 2026); pv magazine (May 2026); AJOT (Oct 2026); E&E News (Apr 2026); TheNextWeb.
- CRS R48933 (Apr 2026); CRS IN12048; DOE LPT Resilience Report (Jul 2024); NLR hydropower LPT news (no numbers used).
- GE Vernova Q2 2026 transcript; arXiv 2604.18411 (Yao & Dvorkin).
- Korean press: Herald, NewDaily, MTN, Economist.co.kr, Daum (2 articles), Korea Times (2), KED Global, MT English.
- Chinese press: Huxiu, HK01, CCTV via ifeng, 36Kr (EN); Caixin Global (summary only).
- Company pages: Hitachi Energy press release (Sep 2025), mGrid (Hitachi groundbreaking), Carolina Public Press (Siemens), Prolec GE press release, T&D World (Eaton).
- Reliability Magazine (IEEE 493 failure rates).

Dead ends:
- Census API (api.census.gov) rejects requests without a key; I did not register.
- USITC DataWeb needs a login, so not used.
- Comtrade preview hit rate limits, then the daily quota, before 2026 monthly pulls.
- GAO-23-106180 PDF returned 403.
- investing.com (Morgan Stanley note) returned 403.
- energynow (Reuters, Siemens 2027) returned 403.
- WEG press release returned 403; tn.gov Hyosung release returned 403; datacentremagazine returned 403; barchart (HD Hyundai) returned an empty 202.
- No WebFetch fallbacks were used, so every claim's source text is the raw fetch.

Not used: Caixin's "Chinese 60% of global capacity" and "20-30% cheaper" (summary text only); 36Kr's "$4bn of transformers and parts from China in 2024" (covers all of HS 8504, mostly power supplies, so not grid-relevant).
