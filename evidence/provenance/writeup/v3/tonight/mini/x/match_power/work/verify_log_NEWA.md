## Verification of claims_NEWA.csv (independent verifier, 2026-11-12)
Output: `work/claims_NEWA_verified.csv` (55 rows, same header).

**Counts:** accepted 46, corrected 9 (023, 026, 027, 029, 030, 034, 035, 036, 045), rejected 0. No V-rows were added.

**Integrity of sources/.** For all 55 `sources/PW-NEWA-*.txt` files, the `URL:` header matches the claim URL. Every quote appears verbatim in its file. The check normalises whitespace, quotes, dashes and soft hyphens, and splits quotes on "...". I found no leftovers from the duplicate researcher.

**Live re-fetches** were saved to `work/verify/` and never overwrite `sources/`. I re-opened 24 claims: 013, 014, 019, 020, 022, 023, 025, 028, 029, 031, 032, 034, 037, 039, 040, 041, 042, 043, 044, 045, 048, 051, 053, 054. That covers 21 of the 48 A/B claims, and every quote was found live.

I also re-fetched these pages:
- WITS 2025 pages for 853529, 854460 and 853720.
- Plant Services Eaton article: `PW-NEWA-027-alt.txt`.
- Siemens Energy releases from 3 Feb 2026 and 17 Jul 2026: `PW-NEWA-030-se-feb.txt` and `PW-NEWA-030-alt.txt`.

The A claims not re-opened live are the Comtrade claims 001-012 (see below) and 049/050, which use the same USGS PDF as 048.

**Comtrade/WITS shares were recomputed from the raw JSON embedded in the source files.** The Comtrade API is over quota and returns 403.
- In each file, partner rows (C00/MoT 0/partner2 0) sum exactly to the single World row.
- Every share reproduces to 4 decimal places:

| HS line | Year | China share |
|---|---|---|
| 8535 | 2025 | 0.0510 (Mexico 0.4145) |
| 8535.21 | 2025 | 0.0154 |
| 8535.30 | 2025 | 0.0068 |
| 8537.20 | 2024 | 0.0394 |
| 8537 | 2025 | 0.0559 (Mexico 0.4081) |
| 8537 | 2024 | 0.0652 |
| 8544.60 | 2025 | 0.1072 |
| 8544.60 | 2024 | 0.1896 |
| 8544.60 | 2023 | 0.2331 |

- Korea's 8544.60 share in 2025 is 0.1900.
- WITS gives these 2025 shares: 8535.29 0.0087, 8535.90 0.0831, 8538.90 0.1166 (Mexico 0.312).
- The 8544.60 weight share is 0.1622. Comtrade netWgt gives the same figure (46.59 / 287.19 kt). In 2024 the weight share was 0.262.
- **New figure (fills notes gap 6):** WITS 8537.20 for 2025 gives China US$26.93M of US$1,457.39M = **0.0185**, down from 0.0394 in 2024. It is recorded in the verifier notes on 005 and not added as a V-row, because 005 is correct for 2024.

**Wood Mackenzie surplus vs deficit (026): resolved as deficit.** Only the p.6 headline ("Despite breakers and switchgear being in a significant market surplus") says surplus. Everything else in the same document says deficit:
- p.2: "pushed equipment markets into a deficit".
- p.4: the 2025 Market Deficit chart lists HV switchgear, MV and HV breakers, and MV switchgear with positive deficits, where deficit means demand above supply.
- p.6, the same page as the headline: the commentary says "ongoing market deficit".

WoodMac's analyst Boucher, quoted by Reuters on 2026-07-09 (015), says breakers and switchgear "are set to face larger market deficits". The headline is a typo.

I also extended 026's quote to include the "+35%" and "+50%" chart labels, because the claimed values were not in the original quote.

**Plant dates.**
- **027 Eaton Nebraska.** The saved Energy Tech article does not give the date: its "2027" sentence is about the Richmond VA campus. Plant Services (work/verify/PW-NEWA-027-alt.txt) gives the date verbatim: production of AIS/GIS switchgear "would start in the first half of 2027". Grade B is kept.
- **030 Siemens Energy MS.** No source gives 2028 or any other operating date. I checked Siemens Energy's own Feb and Jul 2026 releases and searched. The grade drops from B to C and the date is now judgement: groundbreaking on 2026-07-17 plus 18-24 months.
  - The site is **Pearl, MS**, a US$300M share of the US$1B plan. Richland is Siemens Energy's existing HV switchgear plant, which NLR claim 033 lists as "Jackson, MS".
- **029 GE Vernova.** 2028 is the end of the hiring horizon (more hiring is planned through 2030), not a stated capacity-completion date. Grade drops from A to B as a proxy.

**Item 4 checks.**
- **CRU (034-036)**, live and verbatim:
  - Imports met 23% of US insulated wire and cable demand (465 kt).
  - China was 21% of imports in 2015 and 12% of imported insulated cable in 2024.
  - Imports from Korea rose from 19 kt to 77 kt.
  - Page date is 2025-08-08, and I set it on all three claims.
  - Caveat: CRU says Mexico's share is "skewed heavily by ... vehicle harnesses", so the 23% is not an MV/HV figure.
- **Southwire (037).** The full sentence "The biggest constraint today is medium voltage cable." is present. The speaker is Ellis, Southwire's Director of Strategic Verticals - Data Centers.
- **Schneider 30% (019).** Present verbatim. It is the global "data centers and networks" vertical as a share of 2025 orders, across all products.
- **Prysmian US$1B (040).** Confirmed as fibre and glass at Claremont NC (new glass plant, doubled fibre-optic capacity). It is not power cable.

**Other findings.**
- **023 (NLR):** grade drops from B to C. The 25-75% import share is NLR's own assumption, and NLR says no public data exist.
- **045 (IIR):** the page says "Released Thursday, October 29, 2026". The date is set to 2026-10-29, which confirms "next year" means 2027.
- **043 and 044** may be the same US$50M LSCUS (Tarboro NC) investment, reported in Feb 2026 and again in Sep 2026. Do not count them twice in supply_growth.
- **025:** the value is Canada's share, not China's (context only).
- **018:** 0.4 is a future accelerated-scenario figure. Use it as a bound only.

**Item 5: D-graded stock rows.** The claims file has no D-graded rows (A 23, B 25, C 7 before verification). The only stock claim is 049, graded A, so depends_on is not required. The D grades appear only in notes_NEWA.md's proposed rows (stock_months, stock_own, lever, reroute, upkeep). Those rows cite no claim or only indirect ones (049; 013-017). They should be carried into params with depends_on/judgement flags when they are coded.

**Do the notes_NEWA.md ranges still hold?** Yes, with small adjustments:
- **switchgear.china_share 0.01/0.03/0.12:** still holds. The 2025 figure for 8537.20 (1.85%) supports a lower direct share. The R4 high stays anchored on 8538.90 (11.7%).
- **switchgear.sub_end_yr 2027/2028/2030:** still holds, but the 2028 central now rests on C-grade judgement (030) and a B proxy (029). Only the Eaton H1 2027 and Hitachi 2026 dates are firmly sourced. sub_end_yr and resp_lag_q should be graded C, not B.
- **supply_own (switchgear):** the "deficit" reading is confirmed, which supports a central value below 1.
- **hvcable.china_share 0.01/0.03/0.08:** holds. CRU's 12% all-cable figure (2024) and Comtrade's 10.7% by value / 16.2% by weight (2025) are consistent with a direct share of supply of about 0.03-0.05.
- **hvcable.supply_growth:** count the LS/Gaon US$50M once (043/044).
