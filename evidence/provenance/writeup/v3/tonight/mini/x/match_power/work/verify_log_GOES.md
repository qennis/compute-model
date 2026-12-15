# Verify log: GOES (claims_GOES.csv -> claims_GOES_verified.csv), 2026-11-12

## Counts
43 claims: 35 accepted, 8 corrected, 0 rejected. No new V-rows (no claim was wrong enough to supersede).
Quote check: all 42 quotes with a source file appear verbatim in sources/ (PW-GOES-039 is a derivation with no source file).

## Comtrade figures (special point 1)
Re-fetched live from the Comtrade public preview API (raw JSON in work/verify/goes_raw/). I hit the 429 rate limit a few times but completed every query on retry.
- US 7225.11+7226.11 M: 2025 = 19,910 t, 2024 = 35,168 t. Matches.
- JP+KR share: 2024 = 0.855, 2025 = 0.793. Matches.
- Mexico 7225.11 M 2025: 163.9 kt, China 61.0%. Korea: 50.0 kt, China 88.6%. Canada: China 9.5%. China X 2025: 720.25 kt, 103.9 kt to Mexico. Japan X 2025: 398.2 kt. US X 2025: 36.3 + 9.9 = 46.2 kt. All match exactly.
- Recomputed from the saved tables only (no live re-fetch): 2023/2024 Mexico, Korea 2024, China 2024, Korea X, and US 8504.90. All arithmetic is correct.
- US cores $524m: re-fetched Breakthrough Institute and confirmed (B).
- Error found: PW-GOES-040 said Mexico is Japan's largest GOES destination. That holds by value only; by weight India is larger (86.8 vs 83.5 kt). Corrected.

## Mirror discrepancy (special point 6)
I also pulled Japan's 7226.11 exports. Japan reports **26.3 kt** of GOES to the US in 2025 (21.8 kt of 7225.11 + 4.5 kt of 7226.11), while the US records **11.9 kt** from Japan (3.7 + 8.2 kt).
- Part of the gap is wide vs narrow classification, but 14.4 kt remains unexplained.
- Korea's mirror agrees with the US figure (4.15 vs 3.9 kt), so the gap is specific to Japan.
- The same gap appears on Japan to Mexico (83.5 vs 58.1 kt).
- Likely causes: Japan records shipments to US FTZs, bonded warehouses or in transit to Mexico as US-bound; timing.
- If Japan's figures are right, US direct imports would be about 34 kt and the 2025 JP+KR share about 0.88 (vs 0.79).
- Effect on china_share is negligible (-0.005 to -0.01).

## MOFCOM/GACC Ann. 2025 No. 79 (special point 2)
I checked the Chinese original on wms.mofcom.gov.cn (work/verify/PW-GOES-021.txt).
- It matches the HK TID copy: Foreign Trade Law basis, contract plus quality certificate required, in force from 2026-01-01, dated 2025-12-09, posted 12-12.
- The annex .xls download from MOFCOM came back empty, so the HS10 codes (7225110010/0090, 7226110010/0090; items 181/182/194/195) rest on CISTEC's translation of the annex.
- The "no quantity limits" statement is not in the saved sources. It is supported by press reports of spokesman He Yadong (2025-12-18): 不涉及出口数量和企业经营资格限制.

## PW-GOES-039 derivation (special point 3): corrected
- The numerator is right (75-121 kt).
- The denominator is mis-added: the stated components sum to 325-455 kt, not 350-470.
- The denominator is also inconsistent with the numerator. It applies smaller US-bound fractions to Mexican and Canadian GOES (110-180 kt) than the numerator does. With the same fractions it is 156-240 kt.
- Consistent scenarios give 0.18-0.27 (mid 0.22). Unconstrained extremes are 0.15-0.37.
- The claim moves from 0.10/0.20/0.30 to 0.15/0.21/0.33. It stays D.
- Omitted upside: Chinese GOES embedded in Indian, Thai and Vietnamese transformers (China exported 99.7, 19 and 27 kt to them in 2025).

## Cliffs (special point 4)
All four were re-fetched:
- NLR 181 kt (2022) confirmed. Downgraded to C because it is 2022 data and current output is undisclosed.
- Butler +25% with early-2028 completion confirmed (SteelOrbis).
- DLA ceiling of 53,000 short tons, FY2025-29, contract to 2030-09-08, confirmed (Yieh).
- Weirton cancellation confirmed (T&D World, 2025-05-12). However, the item text "would have raised GOES tonnage 30-40%" is not in the source, so I removed it (corrected).

## WebFetch-summary sources (special point 5)
I re-fetched all four via WebFetch. All stay at B, the ceiling for a summary-only source.
- SMM PW-GOES-017/018/019: quotes confirmed verbatim.
  - The 018 article does not mention the export licence; linking it to Ann. 79 is the researcher's inference.
  - The 019 article has a labelling ambiguity.
- MONOist PW-GOES-031: still garbled. The 350 ktpa figure is corroborated by JSW/JFE announcement coverage.

## Other corrections
- Grade changes:
  - 007 and 010 (2023 data): A to B.
  - 022 and 023 (old NLR figures): B to C.
  - 029 (company press release about a federal action): A to B.
- Unchecked (not in saved files): the 2023 US total of 31.6 kt, Canada 7226.11, Korea's 2024 exports, and GMK's "DOE 2029".

## Sources re-opened
- Comtrade, 11 live queries.
- MOFCOM original.
- Yieh, SteelOrbis, T&D World, NLR PDF, Breakthrough, CRS R48933, Cliffs press release, newswitch.
- SMM ×3 and MONOist via WebFetch.
- Web search for the MOFCOM press conference and JSW/JFE.

That covers more than 1/3 of A/B claims and every A claim from live trade data or official text.

## Do the notes_GOES.md proposed ranges still hold?
- **china_share 0.10/0.20/0.32: yes.**
  - The central 0.20 sits within the corrected 0.21 mid (0.18-0.27 consistent).
  - The high of 0.32 is close to the corrected upper value.
  - The low of 0.10 is a deliberate widening below the arithmetic floor (~0.15); acceptable for robustness, but it should be labelled as widening.
  - The note's "stack 350-470 kt" should read about 325-455 kt (stated components), or 370-515 kt with consistent fractions.
- **sub_cover 0.2/0.5/0.8: holds.** The mirror data suggest Japan ships more to North America than the US records, which mildly supports the swap path.
- **Other rows: unaffected.** stock_months, supply_ratio0, supply_growth, sub_end_yr (2028/2030/2033), resp_lag_q, supply_own and reroute are all D/C judgements and no input claim changed materially. The NLR 181 kt downgrade to C slightly weakens supply_own.
- The notes' "Japan ... 21% (83 kt) went to Mexico" is right. Mexico is #2 by weight after India.
