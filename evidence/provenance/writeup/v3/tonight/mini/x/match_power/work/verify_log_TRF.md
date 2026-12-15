
## Verification of claims_TRF.csv (independent verifier, 2026-11-12)
Output: `work/claims_TRF_verified.csv` (50 rows, same header).

**Counts:** accepted 47, corrected 3, rejected 0. No new V-rows were needed.

**Method.**
- I checked every quote against `sources/PW-TRF-NNN.txt` by script. The script strips U+200B/200C/200D/2060/FEFF and soft hyphens, normalises quotes and dashes, and splits on "..." segments. All 50 quotes matched.
- I re-opened 24 claims live, saving to `work/verify/`: 001-006, 009, 010, 014, 015, 017, 019, 020, 021, 022, 028, 035, 036, 037, 040, 041, 043, 044, 045. That covers 21 of 39 A/B claims.
- Every A claim was re-opened or shares a re-opened source:
  - 016 and 047 come from the same CRS PDF as 015.
  - 046 comes from the same DOE PDF as 045.
  - 007 and 008 use the same Comtrade JSON as 001.
- All 18 non-Comtrade live re-fetches returned the quote.
- The Comtrade preview API returned HTTP 403 ("Out of call volume quota").

**Comtrade (001-008), recomputed from the raw JSON.**
- Data sources: the saved `sources/` files and the scratch `ct/8504xx_202[3-5].json` files.
- Structure check: each file has one row per partner (customs C00, mode of transport 0, partner2 0), and the partner rows sum exactly to the World row. No double counting.
- All shares match to 4 decimal places: 8504.23 0.0218 (2024 0.0278, 2023 0.0189); .22 0.0772; .21 0.0154; .34 0.0390; .33 0.0152.
- Five-line composite for 2025: China US$314.9M of US$9,091.8M = 3.46%.
- Unit growth figures 0.068 and 0.041 per quarter are correct.
- Korea share of 8504.23 was 12.0% in 2024 and 18.0% in 2025.

**Corrections.**
- **PW-TRF-014 (HK01, North America -4.35%):**
  - Date corrected from 2025-09 to 2025-10-22, the page's publication date.
  - Grade lowered from B to C. The regional figures sum to 4.28bn yuan, only about 14% of the stated Jan-Aug total of 29.71bn yuan, so the series' scope is unclear. "North America" also includes Canada and Mexico.
  - The +182% claim (013, C) and the -4.35% claim both disagree with US-side data: grid-class imports from China rose 30% by value from 2024 to 2025 (US$241.6M to US$314.9M), and 8504.23 alone rose 9%.
  - Both are now C. Use Comtrade for this question.
- **PW-TRF-040 (POWER, Siemens/Eaton):**
  - The quote gives a 2027 start for both plants. Nothing in the source supports the 2028 value/high.
  - Corrected to value 2027, with low and high cleared.
  - Item changed from sub_end_yr to `west.transformer.sub_start_yr`, which is how notes_TRF.md uses it.
- **PW-TRF-043 (Korea Customs exports):** date corrected from 2025-11 to 2025-12-16, per the article header. The figures are confirmed: Jan-Oct 2025 US$630.38M vs US$299.55M a year earlier (2.10x), and US$403.45M for all of 2024. These agree with US-side Comtrade imports from Korea (US$358M in 2024, US$748M in 2025).

**Other checks.**
- **EO 14420:** web search confirms it was signed on **26 Aug 2026** (White House presidential-actions page dated 2026/08, plus several law-firm alerts).
  - Scope: transmission at 69 kV and above; local distribution excluded.
  - DOE rules are due within 120 days. AJOT (009) gives the rulemaking deadline as 24 Dec 2026, which is exactly 120 days after 26 Aug.
- **Wood Mackenzie shortfall:** I confirmed 30% (power transformers, 2025; distribution 6%), 15% and 8% (power transformers and substations, 2026), 7% (large substation units, 2026 and 2030, via VKTR), and 30% falling to 5% by 2030 (Aug 2025).
- **Lead times:** I confirmed 128 weeks (Q2 2025), more than 160 weeks for GSUs (Q1 2026), and more than 3 years for large substation units.
- **GE Vernova:** the CEO said "about $5B of about $14B" (0.357); the analyst in the same exchange said $13.5B (0.37). 0.36 is fine.
- **Plants:** I confirmed:
  - Hyosung Memphis: 130 → 200 → >250 units/yr, then +50% by 2028.
  - HD Hyundai Montgomery: April 2027, +50%, $200M; Alabama 100 → 150 units/yr.
  - Siemens: early 2027, 24 → 57 units/yr.
  - Eaton (South Carolina): 2027.
  - Hitachi South Boston: around 2029, ground broken 29 Jun 2026.
  - Prolec GE Goldsboro: +200 units/yr, double by 2030.
- **Flag on PW-TRF-010:** the same WoodMac release says China "represents almost all bulk power imports since the beginning of 2025". I read this as almost all imports from the ~24 covered nations; taken literally it would contradict Comtrade's 3%. The collector did not record this sentence.
- **Unsupported side notes** (claim values unaffected):
  - The 018 note "10% for distribution (tdworld/eepower)" was not found in the saved EEPower text.
  - The notes_TRF "Prolec 220 to 420 units/yr" is not in the source, which says "+200" and "double". It should read about 200 → about 400.

**Pre-2025 sources:** 023 (2024), 039 (2024), 045 and 046 (DOE, Jul 2024) and 048 (1970s IEEE surveys) are all flagged by the collector and graded appropriately.

**Do the notes_TRF.md proposed ranges still hold?** Yes.
- china_share 0.01/0.03/0.10 holds. The direct share is recomputed at 3.46% of grid-class imports.
- sub_start_yr 2027 is now better supported by 037 and 040.
- sub_end_yr, supply_own, resp_lag_q and dc_share are unaffected.
- Headline finding 4 should now describe both Chinese-press figures as grade C and cite US-side China grid-class imports at +30% in 2025.
