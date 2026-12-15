# Pair 3 skeptic: working notes (R1)

## The tension between 8,000 Chinese units and China's 2.2% share
- Census >100 MVA (8504.23.0080): China had ~50 of 2,268 units in 2025 (P3S-001).
- WoodMac/Bloomberg: >8,000 "high-power" Chinese units through Oct 2025 (P3S-003).
- Working hypothesis: the Chinese flow is concentrated below 100 MVA. That covers 10–100 MVA substation and GSU units, plus dry-type and MV units. This is the class that data-center campus substations use, so the LPT-level share understates DC exposure.
- To settle it, three checks:
  - WoodMac's MVA threshold;
  - USITC DataWeb 8504.22 / 8504.23 / 8504.33–34 by country, in units and value;
  - Goldman's claim that ~40% of US-bound Chinese >10 MVA units are >220 MVA, which contradicts the Census figure.
- CPA's HS 8504 share (27%→10%) is dominated by 8504.40 static converters. Neither side should cite it as a grid-transformer share.

## Leads not yet fetched (search budget hit mid-round)
- USITC DataWeb pulls at the 6-digit level, plus Mexico's GOES and core imports by origin. This tests the Chinese-GOES-via-Mexico channel (P3S-025).
- The primary NLR "LPT Supply Chain Gap Analysis" (May 2026), currently cited only via NextMSC.
- EEI STEP and Grid Assurance spare counts; the utility spare-transformer stock.
- Hyperscaler pre-buys and slot reservations for transformers and switchgear.
- US ESS cell capacity in GWh (LGES Michigan, Tesla, AESC, Fluence), to turn the battery import share into months of buffer.
- Inventory and warehouse data for UPS batteries.
- Whether MOFCOM No. 70 (suspension until Nov 10, 2026) has been extended.
- Whether Chinese OLTCs and bushings (Huaming, Hitachi Hefei) reach US or Mexican transformer plants.
- Copper and aluminum: not China-dependent for the US (Chile, Canada, Peru). Low priority, but log a row for completeness.
- DOE implementing rules for EO 14421, due Dec 24, 2026. Their scope decides how much of the "China cutoff" scenario the US has already imposed on itself.

## Scope flags for other pairs
- MOFCOM No. 61 (0.1% extraterritorial REE rule) is suspended to Nov 10, 2026. This belongs to Pair 4.

## R2 results
- Census API needs a key. The Comtrade public API returns 403. TrendEconomy (Comtrade-derived, data through 2023) works for 6-digit lines by partner.
- Mexico's GOES (7225.11) imports in 2023 were 58% Chinese. This is the strongest sub-tier link found so far (P3S-042/043).
- Direct China shares by 6-digit line (2023) are all small: 850422 4.9%, 850433 2.0%, 850434 4.4%, 850423 <3.3%, 853720 6.5%. The >8,000-unit figure must therefore sit in small lines (850421/850431/850432) or in 2025 dry-type units. It is still unverified.

## Searches wanted in R3 (budget ≤45)
1. "Wood Mackenzie" "8,000" transformers China: the original Bloomberg Apr 1 2026 piece, to find the MVA threshold and HS lines.
2. 2025 Mexico GOES imports by origin. Try SE/DataMexico "acero eléctrico de grano orientado importaciones China 2025", and the Prolec GE / WEG Mexico GOES suppliers.
3. A USITC DataWeb or Census 2025 country breakdown for 850423/850422/850434. Also look for any news citing 2025 China units.
4. Huaming / 华明装备 tap changers in US or Mexico; Hitachi Energy Hefei OLTC/bushing exports to North America; Chinese bushing makers (e.g. 南京智达, 西安西电套管) supplying Prolec or Hyosung.
5. EEI STEP and Grid Assurance unit counts; any hyperscaler transformer frame agreements or prepayments (Microsoft, Google, Meta, OpenAI/Crusoe).
6. MOFCOM Decision 70 extension past Nov 10, 2026 (coordinate with Pair 4).
7. Data-center UPS/BESS battery inventory practice, and the share of DC UPS cells from CATL, EVE or REPT vs LGES/Samsung SDI.
8. Any delay-by-cause survey (Uptime Institute, JLL, CBRE 2026) splitting DC delays into power, equipment and permitting.
9. Korea Customs unit and weight data for 850423 exports to the US.
10. A Chinese source on the 取向硅钢 share of Mexico's transformer cores (墨西哥 取向硅钢 出口 2025).

## R3 (20 searches used)
- Still unlocated: WoodMac's 8,000-unit threshold and a 2025 country split by 6-digit line. Census needs an API key, Comtrade returns 403, and TrendEconomy stops at 2023.
- New skeptic-side evidence:
  - Tesla's Lathrop Megapacks use only CATL cells, with the LGES switch coming in ~2027.
  - Tesla's Nevada LFP line runs on CATL equipment.
  - Chinese-owned transformer plants sit in Texas, Mexico and Thailand (Eaglerise, Jinpan).
  - Jinpan's AIDC orders rose 336%.
- New advocate-side evidence (weak source): hyperscalers reportedly hold priority access to 30–40% of high-capacity transformer supply through 2027–28. Exposure would then concentrate in second-tier developers.
- R4 wishlist:
  - corroborate the hyperscaler frame-agreement claim;
  - DOF tariff-line treatment of 7225.11;
  - Hitachi Alamo scope;
  - the Korea total duty stack;
  - LGES and Tesla realized LFP ESS output;
  - Chinese share of data-center UPS cells;
  - DOE EO 14421 rule drafts.

## R4 (9 searches used)
- 8,000-unit figure: still no primary after three rounds. The pv magazine and WoodMac EO releases don't contain it either. Treat it as unverifiable Bloomberg secondhand (C) and stop spending searches on it.
- Mexico GOES: the 2024 DataMexico primary shows China at ≥28.8%, still the top origin; the 2023 TrendEconomy figure was 58%. I downgraded my rows. The 2025 split is not available.
- Battery buffer: there is no public inventory figure. Proxies are logged in P3S-063/065: safe-harbored stock (Greenflash alone has ≥10 GWh, about 2 months of national installs) and the drawdown of pre-tariff imports. A rough range of months, not years, is a C-grade inference.
- R5 targets:
  - Tesla's Q3 10-Q (Oct 21) for its cell-origin split;
  - the ACP/WoodMac aggregate safe-harbored GWh;
  - the Section 232 power-equipment annex text;
  - draft rules for DOE EO 14421.

## R5 (5 searches used)
- Gap targeted: the battery buffer.
- Found:
  - US cell capacity was ~20 GWh in Mar 2026, about 1/3 of demand (US Energy Storage Coalition).
  - Imports were 2/3 of 2025 cell supply.
  - Benchmark sees demand exceeding North American production until 2028.
- Not found: aggregate safe-harbored GWh, or data-center UPS cell origin.
