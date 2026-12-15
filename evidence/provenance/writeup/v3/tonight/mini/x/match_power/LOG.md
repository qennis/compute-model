# LOG: power-side research run (2026-11-12/13)

## Process
- **Coordinator.** Split the brief into 8 inputs:
  - TRF: transformers
  - GOES
  - BAT: battery cells
  - PV
  - YTT: yttrium and gas share
  - NEWA: switchgear and HV cable
  - NEWB: gensets, gas-turbine parts, chillers
  - GATE: gate, slack, source mix
- **Researchers (8, one per input, in parallel).** Shared instructions are in `work/RESEARCHER_BRIEF.md`. Each researcher wrote:
  - `work/claims_<CODE>.csv`
  - `work/notes_<CODE>.md`
  - `sources/PW-<CODE>-NNN.txt`, saved with a helper that respects robots.txt and uses a generic user agent.

  Every quote was checked against its saved source by script.
- **Verifiers (8, independent of collection).** Instructions are in `work/VERIFIER_BRIEF.md`. Each verifier:
  - re-checked every quote against `sources/`;
  - re-opened at least 1/3 of the A/B claims live (saved to `work/verify/`, never overwriting `sources/`);
  - recomputed derivations and trade shares;
  - wrote `work/claims_<CODE>_verified.csv` and `work/verify_log_<CODE>.md`.
- **Merge.** The verified files were merged into `claims.csv`: 411 claims, of which 365 accepted, 45 corrected, 1 new (PW-PV-V01), 0 rejected. `sources/` holds 407 files; the four claims without a file are derivations with no URL.
- **Synthesis.** `proposals.csv`, `SUMMARY.md` and `interview_questions.md` were written from the notes. Where a verifier and a researcher conflicted, the verifier's findings were applied.
- **Checker.** Done: 9 issues, 5 proposal-row changes (2 ranges, 3 grades); see the last section.

## Rules followed / access limits (all inputs)
- **Never signed in. No paid scraping.**
  - The US Census international-trade API now requires a key. Registering would count as signing up, so it was not used.
  - USITC DataWeb requires a login, so it was not used.
- **Trade data** came from the UN Comtrade public preview API (no key) and from World Bank WITS pages.
  - Comtrade rate-limited (429) and ran out of daily/hourly quota (403, "Out of call volume quota"). This blocked 2026 monthly pulls and some 2024/2025 lines.
  - Several verifiers waited for the quota to reset and re-pulled.
- **WebFetch fallback.** Where a page could not be fetched raw, the source file is marked "VIA WebFetch (summarised, not raw)" or "VIA WebSearch snippet", and the claim is capped at B (snippets at C).

## Per input

### TRF (transformers)
- **Sources:** 37 distinct URLs behind 50 claims. Opened:
  - UN Comtrade (HS 850421-850434, 2023-25)
  - Wood Mackenzie: 4 items plus the ACP executive summary
  - CRS R48933 and IN12048
  - DOE LPT report (2024)
  - GE Vernova Q2 2026 call
  - arXiv paper
  - Korean press: about 9 items
  - Chinese press: 4 items
  - company releases
  - Reliability Magazine (IEEE 493)
- **Dead ends:**
  - 403 errors: GAO-23-106180 PDF, investing.com (Morgan Stanley), energynow, WEG release, tn.gov Hyosung release, datacentremagazine.
  - barchart returned an empty 202.
  - Comtrade quota blocked the 2026 pulls.
  - The Census Current Industrial Reports for transformers have been discontinued.
- **Verifier:** 47 accepted, 3 corrected, 0 rejected. 24 claims re-opened live.
  - All Comtrade shares recomputed to 4 dp; China is 3.46% of grid-class imports.
  - Corrections:
    - 014 (HK01 Chinese-press figure) downgraded to C and re-dated.
    - 040 (Siemens/Eaton) re-pointed to sub_start_yr 2027.
    - 043 re-dated.
  - EO 14420: signed 26 Aug 2026; DOE rules due 24 Dec 2026.
  - Prolec's expansion is about 200 to about 400 units, not 220 to 420.
  - Ranges hold.

### GOES
- **Sources:** 34 distinct URLs behind 43 claims. Opened:
  - Comtrade: US, Mexico, Korea, Canada, China, Japan
  - Cliffs 2025 10-K
  - NLR PDF
  - CRS
  - BIS 2020 report (old)
  - Breakthrough Institute
  - SteelOrbis, Yieh, AIST, T&D World, Argus, Newswitch (Japanese)
  - MONOist and SMM ×3 (via WebFetch)
  - HK TID copy of MOFCOM Ann. 79
  - CISTEC annex
- **Dead ends:**
  - thelogisticsworld.com returned 403.
  - inews24 and fnnews pages render with JavaScript, so no text came through.
  - Not found: POSCO GO capacity, Japanese GOES production statistics, Mexico's 2026 tariff line for 7225.11.
  - US core imports by country (HTS 8504.90.9634/9638) need DataWeb or a Census API key.
- **Verifier:** 35 accepted, 8 corrected, 0 rejected. 11 Comtrade queries re-run live, plus the MOFCOM original.
  - GOES-039 derivation: the denominator was mis-added. Corrected to 0.15/0.21/0.33.
  - Weirton claim: the unsupported "30-40%" figure was removed.
  - Grade changes:
    - NLR 181 kt: B to C.
    - 2023-data claims (007, 010): A to B.
    - 029: A to B.
  - Japan-US mirror gap: Japan reports 14 kt more GOES shipped to the US than the US records.
  - The 0.10 china_share low is a deliberate widening below the arithmetic floor.

### BAT (battery cells)
- **Sources:** 32 distinct URLs behind 53 claims. Opened:
  - CPA, Rystad, CRS
  - MOFCOM No. 58 (Xinhua repost) and the 2026 extension
  - Benchmark, CRU, Teneo, IEA GEVO 2026
  - LGES, Samsung SDI and Posco releases and press
  - Chinese ESS press: about 6 items
  - Utility Dive (BNEF), pv magazine (SEIA)
- **Dead ends:**
  - 403 errors: energy-storage.news, spglobal.com (so the S&P 66.5% figure was not re-saved), SEIA, hsfkramer, batterytechonline.
  - Benchmark is paywalled.
  - The Vertiv 10-K was not reached.
- **Verifier:** 49 accepted, 4 corrected, 0 rejected. 22 URLs re-opened live, including every A claim.
  - China's share of 8507.60 re-pulled from Comtrade: 70.5%, 69.0%, 59.3%.
  - No. 58 scope corrected: its technology items are limited, and LFP preparation technology falls under the July 2025 catalogue instead.
  - Checked in the MOFCOM original: the 9 Nov 2026 extension runs to 10 Jan 2027.
  - Ann. 72 lapses 27 Nov 2026. This also restores graphite end-user review.
  - EO 14421's reach to data-centre UPS is unsettled.

### PV
- **Sources:** 36 distinct URLs behind 50 claims. Opened:
  - Solar Power World, ING, PVTIME, Mercom, Rhodium
  - Bloomberg (via EximGuru and Energy Connects)
  - WoodMac
  - pv magazine: about 10 items
  - TaiyangNews
  - CPIA (Chinese press)
  - DOE/NLR, Troutman, Cleanview, Morgan Lewis, IEEFA
- **Dead ends:**
  - 403 or 429 errors: seia.org, spglobal.com (so the Q1 2026 import shares and hyperscaler PPA figures are snippet-only and were not claimed), pv-tech.org, datacenterdynamics, axios, energy-storage.news, streetinsider, novoco.
  - The Hunton page came back as compressed bytes.
  - The EIA-63B module-shipments survey was proposed for discontinuation.
- **Verifier:** 43 accepted, 6 corrected, 0 rejected, 1 new. All 31 URLs re-fetched.
  - AD/CVD figures: the 249/268/219% headline rates are nominal maxima. New row V01 (grade A) gives the final cash-deposit combined rates: India 233%, Indonesia 168%, Laos 147%.
  - BNEF 29.5 GW covers all US corporate deals, not Big Tech only. This lowers the dc_share derivation to about 0.3-0.4.
  - Section 232 is not fully origin-neutral: treaty partners are capped.
  - FEOC does not cap Chinese wafers inside cells made by non-PFE firms.
  - US cell capacity figures reconciled: 3 GW producing, 10.6 GW nameplate.

### YTT (yttrium, gas share)
- **Sources:** 35 distinct URLs behind 63 claims. Opened:
  - USGS MCS 2025 and 2026
  - HK TID copy of Ann. 18
  - Skillings
  - Reuters via Kitco, AJOT, Air Freight News
  - Silverado, Metalnomist, Oregon Group, Benchmark
  - Sina (Chinese), DLRI (Japanese), Börsen-Zeitung (German)
  - Columbia CGEP
  - GE Vernova 10-K
  - GE patent
  - Power Engineering, GEM, Cleanview
- **Dead ends:**
  - 403 errors: mining.com, fourweekmba, miningweekly, spglobal.com (S&P yttrium report is snippet-only, so those claims are C), enverus.
  - bizpacreview blocked by robots.txt.
  - The MOFCOM Ann. 18 URL returned 404.
  - No source for the brief's "US -45%" or "Japan -99%" figures. The -45% matches USGS 2025e total imports.
  - No 2026 statements on yttrium from Siemens Energy or MHI.
- **Verifier:** 60 accepted, 3 corrected, 0 rejected. All 28 A/B URLs re-fetched.
  - PW-YTT-062: the "second-highest" month was July, not September, and no August or September tonnage exists. The range becomes 0.4-0.75 and the central 0.6 holds.
  - PW-YTT-039: reroute corrected to 0.45 (0.35-0.6).
  - PW-YTT-063: intensity arithmetic corrected.

### NEWA (switchgear, HV cable)
- **Sources:** 39 distinct URLs behind 55 claims. Opened:
  - Comtrade and WITS (8535, 8537, 8538.90, 8544.60)
  - WoodMac "Making the connection"
  - Reuters via AJOT, Foley, NLR, USGS copper, CRU
  - Utility Dive ×3
  - Korean press
  - company releases: Hitachi, GE Vernova, Prysmian, Eaton, Siemens Energy, Southwire, LS, Hellenic
- **Dead ends:**
  - SEC EDGAR (Eaton 10-K) returned 403: it wants a contact UA, so the page was skipped.
  - McKinsey timed out.
  - Van Meter is JavaScript-only, so its MV cable lead times are not claimed.
  - 403 errors: Counterpoint, Data Centre Magazine.
  - DataMexico is JavaScript-only.
  - Comtrade quota blocked 8537.20 (2025), 8535.29 and the Mexico-reporter pulls. WITS covered some of these.
  - Not found: vacuum-interrupter country shares and SF6 imports by country.
- **Verifier:** 46 accepted, 9 corrected, 0 rejected. 24 claims re-opened live.
  - WoodMac "surplus" headline is a typo: the same document describes a deficit.
  - Eaton's H1 2027 date is confirmed by Plant Services.
  - Siemens Energy Pearl MS has no stated date, so the claim drops to C.
  - GE Vernova's 2028 is a hiring horizon, not a capacity date, so the claim drops to B.
  - NLR's 25-75% import share is an assumption, so it drops to C.
  - 8537.20 for 2025 is 1.85% China.
  - LSCUS's $50M appears in two claims (043 and 044) and is counted once.
- **Incident:** the coordinator mistakenly launched a duplicate switchgear/cable researcher.
  - It wrote to PW-NEWA files for a few minutes, then stopped.
  - The original researcher rebuilt every `sources/PW-NEWA-*.txt` from its own scratch copies and re-checked URL headers and quotes by script (55/55 pass).
  - The verifier independently confirmed that every URL header matches its claim URL and every quote is present. No leftovers from the duplicate were found.

### NEWB (gensets, gas-turbine parts, chillers)
- **Sources:** 40 distinct URLs behind 50 claims. Opened:
  - Comtrade: about 36 calls
  - Hunterbrook (Stargate permits)
  - CBP ruling N351449
  - Cummins, Howmet, Trane and Carrier transcripts
  - Rolls-Royce, Caterpillar and Generac sources
  - Jereh: CLS, Jiemian, and Guojin/Soochow broker PDFs
  - USGS MCS (Re, Co, W, Ni)
  - Vertiv, ACHR (JCI), POWER, BNEF, Bisnow
- **Dead ends:**
  - 403 errors: caterpillar.com, marketbeat, SCMP, gurufocus, alphaspread, roic.
  - insidermonkey is paywalled.
  - The USGS hafnium 2026 PDF returned 404.
  - The Comtrade quota was exhausted.
  - Not found: Weichai US shipment volumes, PCC IGT capacity, the data-centre share of the genset market (vendor reports only).
- **Verifier:** 44 accepted, 6 corrected, 0 rejected. All 15 Comtrade calls re-run, plus 27 of 34 non-Comtrade claims live; the CBP ruling was checked against the primary CBP CROSS API.
  - 011 (Cummins): the AI-summary quote was replaced with the CEO's verbatim words.
  - 018 (Jereh): $1.72bn is the total with one cloud customer. Jereh's total across five North American customers is about $2.2bn or more.
  - 016 is measured in engines, not gensets.
  - 023 (Howmet >50%) recast as a lower bound.
  - Grade changes:
    - genset china_share, supply_own, supply_growth: to C.
    - genset spare_china: to D.
    - gtpart stock_months: to C.
    - chiller supply_growth: to B.
    - chiller dc_share: to B.

### GATE (gate, slack, source mix)
- **Sources:** 28 distinct URLs behind 47 claims. Opened:
  - Goldman Sachs Insights
  - DCF/CBRE
  - Grid Strategies
  - BNEF summary, Tom's Hardware
  - Utility Dive
  - Epoch AI, EPRI/Epoch
  - ERCOT PDFs ×6
  - Amazon transcript
  - Hargreaves Lansdown
  - Cleanview ×3
  - APPA, Latitude (Sightline), SemiAnalysis (public part), EIA, GE Vernova, WoodMac, PJM
  - Nadella coverage, pv magazine, CleanTechnica
- **Dead ends:**
  - LBNL 2024 PDF returned 403.
  - S&P/451: the 64.4 GW and 183 GW figures are snippet-only and not claimed.
  - SEC EDGAR (GE Vernova 8-K) returned 403.
  - CoreWeave IR returned 403, so the WebFetch summary was used (B).
  - TechSpot returned 403.
  - The Register is blocked by robots.txt.
  - No official US AI-only installed-base figure exists.
- **Verifier:** 41 accepted, 6 corrected, 0 rejected. 35 of 39 A/B claims re-opened live.
  - Goldman figures: Goldman's 2026/2027 additions are already risk-adjusted. The researcher's further halving double-counted the haircut, so the two-phase early-rate high goes to about 0.25, with Goldman flagged as the optimistic end.
  - BNEF grid-connection record: the 7.1 GW and 10 GW figures are both genuine BNEF figures, so 017 moves to B.
  - Sightline figures are global, not US.
  - ERCOT's 6,608 MW is the 5-year peak of the paused loads.
  - src.gas.share high: about 0.5 is better supported.

## Synthesis notes
- `proposals.csv` has 186 rows: the 101 brief rows plus 85 new rows. Every evidence id exists in `claims.csv` with status accepted, corrected or new (checked by script).
- **Judgement calls** made in synthesis:
  - src.solar_storage.share: set to 0.02/0.08/0.3 to reconcile GATE (0.01/0.05/0.2) with PV (0.05/0.2/0.33).
  - src.gas.share: central 0.3 pools GATE (0.25) and YTT (0.35); high 0.5 follows the verifier.
  - src.grid.share: central 0.62, so the three weights sum to about 1.
  - west.gate_growth_early (new row): carries the two-phase early rate, with central 0.08.
  - switchgear.china_share: lowered to 0.008/0.025/0.12 following the verifier's 8537.20 figure.
  - yttrium.reroute: central raised to 0.4, following the verifier's TC derivation.
  - chip_margin: kept for the other machine.
- `SUMMARY.md` is 1,955 words (`wc -w`).

## Checker findings
Independent checker, 2026-11-12/13. Did not collect or verify claims. Backups of the pre-check files: work/check/proposals_before_checker.csv, SUMMARY_before_checker.md, LOG_before_checker.md.

**Rows traced.** All 31 A/B rows, plus 58 C rows (every china_share, supply_own, supply_growth, stock_months, sub_cover, sub_end_yr, dc_share, outbid and src.* row graded C, and gate0, gate_growth, gate_growth_early, gate_ceiling, yttrium.pre_cut, upkeep, spare_china, q_site, site_alt), and a skim of the D stock/slack rows (supply_slack, *.stock_months, *.stock_own). All 368 cited claim ids exist in claims.csv. Arithmetic re-done for transformer.china_share, transformer.supply_growth (WoodMac 0.70 -> 0.95 with ~10%/yr demand = ~4.0%/q), TRF-008 (6.8%/q, 4.1%/q), gate0, gate_growth, battery.dc_share (2.4%, 10.4%), yttrium.pre_cut (YTT-012 17/333 t; Jan-Jul 2026 ~113 t = ~194 t/yr vs ~500), gtpart.dc_share, upkeep rows, src.gas.input_dep (Enverus 0.60) and src weights (sum 1.00). Most ranges follow from their claims via the stated method.

**Issues found (9) and changes made.**
1. gate0 high 0.18 -> **0.20**: derivation paired the high additions with a 19 GW base although its own base range is 15-25 GW (3.8 x 0.9 / 15 = 0.23). Tighter than the evidence.
2. yttrium.stock_months low 3 -> **1**: YTT-025 gives 1-12 months and the row's reason says pure stock is lower than survival implies.
3. gtpart.supply_own grade B -> **C** (judgement on qualitative claims, one of them C).
4. gtpart.supply_growth grade B -> **C** (one firm's revenue growth, partly price).
5. chiller.supply_own grade B -> **C** (ratio is judgement on two firms' qualitative remarks).
6. transformer.china_share: reason used an import-share-of-supply multiplier of 0.5-0.8, but CRS (TRF-015, A) puts imports at 25-30% of distribution supply; corrected to 0.25-0.8 in the reason and SUMMARY (direct share 1-3%). Range unchanged (0.01 low covers it).
7. gate_growth: central 0.04/q is inconsistent with gate_ceiling. With gate0 0.12, 0.04/q over 40 quarters gives ~12x P_W0 by 2035Q4, above the ceiling high (10); the ceiling central 6.5 needs ~0.01/q. Noted in the reason and SUMMARY, not changed (S&P 451 ~4%/q to 2030 supports it; a modelling choice).
8. battery.china_share: the row is a share of US cell SUPPLY but the central 0.55 is an all-8507.60 IMPORT share (incl. EV packs); it implicitly assumes the BESS/LFP skew offsets the domestic share. Noted in the reason; no claim measures imports' share of ESS cell supply.
9. Minor: transformer.supply_own cites TRF-017 (imports' share), irrelevant to the supply/demand ratio; harmless, left.
SUMMARY.md edits: transformer import share (item 6), gate0 high, yttrium stock low, gate_growth caveat; trimmed three sentences to stay under 2,000 words (now 1,979).

**SUMMARY figures checked (22), all match claims/proposals except the three changed above:** 411/365/45/1 claim counts; 186 rows; 3.46% / US$315M of US$9.09bn; 8504.23 2.2%, 8504.22 7.7%; AJOT 3%; WoodMac 30%/15%/7%; lead times 128-160 weeks; GOES 0.2 kt of 19.9 kt (GOES-001/002: 58 t + 146 t of 19.9 kt); Mexico 61%, Korea 89%; GOES-039 0.18-0.27; Butler +25% by 2028; battery 70.5/69.0/59.3% and 50%; LGES 50 GWh, SDI 30 GWh, 140 GWh backlog; DC storage ~10%; Laos+Indonesia 3% -> 40%; yttrium 70-93% and 95%; -95% Apr-Dec 2025; 80 t / 29 t; reroute 0.35-0.6 (YTT-039 corrected 0.35-0.61); switchgear 44 and 125 weeks; HV cable 23% -> 11%; Stargate 28 of 62 Baudouin; turbine parts 4.3%; all bold ranges vs proposals.csv. Small imprecision left: chillers "China is 11-20% of imported components" omits copper tube (0.6%).

**Sources re-opened.** Quote presence checked programmatically for all 368 cited claims against sources/<id>.txt (NFKC + whitespace/quote normalisation): 365 verbatim; 3 match only after removing zero-width spaces / PDF spacing (TRF-022, BAT-035, NEWB-026), content confirmed by hand. Values checked against quotes by hand for 18 high-weight claims (GATE-003/004/014, NEWB-015/025, TRF-008/011/018/019/020/028, YTT-001/002/003/012, GOES-030, PV-027, NEWA-013, BAT-041). Re-fetched live to work/check/ (11): TRF-001, NEWA-009 and GOES-008 (Comtrade API; China shares recomputed: 2.18%, 10.72% by value / 16.22% by weight, 61.0% by weight, all match), YTT-001 (USGS MCS 2026 PDF), GATE-003 and GATE-014 (Goldman, BNEF), NEWB-015, TRF-018 (WoodMac), BAT-001 (CPA), YTT-012 (Reuters/Kitco), TRF-028 (GE Vernova transcript PDF): all quotes present live.

**Residual concerns.**
- The gate block rests on the P_W0 = AI-only base judgement (15-25 GW); on an all-DC base gate0 and gate_ceiling roughly halve. gate_growth vs gate_ceiling inconsistency above.
- Several "B" rows are single-firm proxies (chiller.supply_growth, chiller.dc_share, gtpart.sub_start_yr); defensible but thin.
- Proposal reasons cite verifier re-pulls (8537.20 1.85%, Comtrade composite US$9.09bn, battery 70.5/69.0%) that are not separate claims; they are recorded in work/verify_log_*.md only.
- pv.china_share mixes direct (TC) and embedded (R4) exposure in one 0.03-0.85 range; splitting it remains the main structural fix.
- No checker re-fetch of Chinese/Korean/Japanese-language sources; those rest on the verifiers' re-opens.

