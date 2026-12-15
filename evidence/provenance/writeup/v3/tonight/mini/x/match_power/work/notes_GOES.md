# GOES (grain-oriented electrical steel): researcher notes (input 2, `west.goes.*`)

Claims are in `work/claims_GOES.csv` (PW-GOES-001 to -043). Sources are in `sources/PW-GOES-NNN.txt`. Trade data come from the UN Comtrade public preview API, which needs no key. The US Census API now requires a key, and USITC DataWeb requires a login, so I used neither.

## Headline findings

1. **The direct Chinese share is about 1%. The embedded share is what matters.** US direct GOES imports (HS 7225.11 and 7226.11) were only 19.9 kt in 2025, down from 35.2 kt in 2024. China supplied 0.2 kt of that, about 1% (PW-GOES-001/002/003). Japan and Korea supplied 85.5% in 2024, which reproduces the prior note's 86%. That fell to 79% in 2025, as Korea's volume dropped after its quota exemption ended (PW-GOES-004/006).
2. **Mexico is the channel.** Mexico has no GOES mill. It imported 164 kt of wide GOES in 2025, and **61% of that was Chinese** (100 kt; Japan supplied 35%). The share held at 58-62% in 2023, 2024 and 2025 (PW-GOES-008/009/010/011). China's own export data mirror this: 104 kt went to Mexico, which became China's #1 GOES destination in 2025 (PW-GOES-015). Canada imports far less Chinese GOES (9.5%; Japan 39%, US 24%; PW-GOES-012). **Korea imported 50 kt in 2025, 89% of it Chinese** (PW-GOES-013), so Chinese GOES also reaches US-bound Korean transformers. How much is unknown, because POSCO's own GO output was not found.
3. **The stack is roughly 350-470 kt a year.** It is made up of Cliffs at about 181 kt (2022; PW-GOES-022), direct imports of 20 kt, and GOES embedded in cores and transformers. Core imports were worth $524m in 2025 vs $126m in 2018 (PW-GOES-032); in 2019 they held 68 kt of GOES (PW-GOES-034). Between half and three-quarters of the cores in US-assembled distribution transformers are imported (PW-GOES-036).
4. **China now has a ready lever.** MOFCOM/GACC Announcement 2025 No. 79 put GOES (7225110010/0090, 7226110010/0090) under export licensing from 2026-01-01 (PW-GOES-020/021). It rests on the Foreign Trade Law, not the Export Control Law, and MOFCOM says it sets no quantity limits. So far it has not bitten: China's GOES exports rose year on year in every month from January to May 2026 (PW-GOES-018). China has 4.51 Mt of GO capacity, with more than 2 Mt more in the pipeline (PW-GOES-019), so it has every incentive to keep exporting. GOES is not among the "minerals already controlled", so in the TC case this lever would need a new decision. Under R4 it is directly usable.
5. **New non-Chinese supply arrives late and is partly a mismatch.**
   - Cliffs Butler: up to +25% (about +45 kt), with completion in early 2028; DOE timetables say 2029 (PW-GOES-026/027).
   - The Weirton transformer plant was cancelled (PW-GOES-028). Butler GOES tops out at 920 mm wide and has up to 39% higher losses than Japanese grades (PW-GOES-033), so it substitutes only partly for imports.
   - US Steel/Nippon Big River GOES: mass production from 2028 at the earliest, capacity not disclosed (PW-GOES-030).
   - JFE-JSW India: 350 kt by FY2030, mostly for India (PW-GOES-031).
   - The Section 232 50% tariff has applied to the steel content of laminations and cores since 2025-08-18 (PW-GOES-029). That pushes away from the Mexico/Canada route but does not ban it.
   - China levies 37-46% anti-dumping duties on Japanese, Korean and EU GOES (PW-GOES-017 notes), so Japanese and Korean mills already sell outside China. A swap means reallocating within an already tight non-China market.

6. **Japan is the swap source, Korea less so.** Japan exported 398 kt of GOES in 2025, and 21% of it (83 kt) went to Mexico (PW-GOES-040). Replacing China's ~105 kt into Mexico would mean redirecting about 26% of Japan's exports. Korea exported 83 kt while importing 44 kt of Chinese GOES (PW-GOES-013, PW-GOES-042), so Chinese steel probably backfills Korea's domestic transformer use. The US exported 46 kt of GOES in 2025, mostly to Canada and Mexico, which leaves Cliffs net at about 135 kt (PW-GOES-043). **The mirror data disagree:** Japan reports 21.8 kt shipped to the US, but the US records only 3.7 kt of 7225.11 imports from Japan (PW-GOES-041). So US direct-import tonnage may be understated, though the direct Chinese share stays near 0 either way.

## Proposed values per row

| param | low | central | high | grade | claims | method | reason |
|---|---|---|---|---|---|---|---|
| west.goes.china_share | 0.10 | 0.20 | 0.32 | C (A inputs, D weights) | 001,002,003,008,011,012,013,015,022,032,036,039 | transformation | The Chinese share of Mexico's GOES (61%) and Korea's (89%), weighted by assumed US-bound shares. The direct share is only 0.01. Excludes GOES in Chinese-built transformers, which sit in the transformer row. The old note's 28% Mexico weighting is consistent with this. |
| west.goes.stock_months | 0.5 | 2 | 6 | D | 025 | judgement | No inventory data. The DLA stockpile is 53 kst over 5 years (about 2-3% of annual use) and is strategic, not commercial. Mexico's 2025 import jump (+36%) may include some pre-buying. Cut the high end from 12 to 6: the market is tight and Cliffs runs at capacity. |
| west.goes.lever | Z | | | A (existence) | 020,021,018 | n/a | Keep Z. The instrument is the Ann. 79 steel export licence (Foreign Trade Law), in force since 2026-01 and so far non-binding. |
| west.goes.q / e | unchanged | | | | | | No evidence. |
| west.goes.supply_ratio0 | 0.7 | 1.0 | 1.4 | D | 019,022,024,028 | judgement | Non-China supply is tight: the Cliffs 10-K says "Transformers are in short supply", shipments were flat in 2025, and lead times are long. China holds nearly all spare capacity. |
| west.goes.supply_growth | 0.01 | 0.025 | 0.05 | C | 026,027,030,031 | bounding | Little new non-China GOES before 2028. Butler's +25% around 2028 is about 1-1.5% a quarter if spread over 2026-28. Big River and JFE India come 2028-30. |
| west.goes.sub_cover | 0.2 | 0.5 | 0.8 | C | 004,006,008,026,031,033,040,042 | judgement | Japan already supplies 35% of Mexico's GOES and 79-86% of US direct imports, so the swap path exists. Width and loss gaps limit Cliffs as a substitute, and JP/KR capacity is not expanding much (China holds the pipeline). |
| west.goes.sub_start_yr | 2027 (keep; low 2026) | | | C | 030,027 | judgement | JP/KR reallocation can start within a year. New lines come 2028+. |
| west.goes.sub_end_yr | 2028 | 2030 | 2033 | B/C | 027,030,031 | bounding | Butler early 2028 (DOE says 2029). Big River "28年以降" (2028 or later). JFE India by FY2030. Central moved from 2029 to 2030. |
| west.goes.dc_share | 0.05 | 0.15 | 0.4 | D | none | judgement | No GOES-specific DC share found. Follow the transformer researcher's dc_share. GOES also serves distribution transformers for all users. |
| west.goes.outbid | 0 | 0.3 | 1.0 | D | none | keep | No evidence. |
| west.goes.alpha | 0 | 0.3 | 0.8 | D | 026,030 | judgement | New capacity is small relative to the Chinese 100-120 kt embedded flow. |
| west.goes.resp_lag_q | 3 | 8 | 14 | C | 027,030 | bounding | Mill expansions take 8-12+ quarters (Butler announced 2024, done 2028). Lowered the bound for JP/KR reallocation. Was 2/6/12. |
| west.goes.supply_own | 0.65 | 0.9 | 1.3 | C/D | 019,022,024,029 | judgement | Cut the high end from 1.5. Evidence of a tight non-China market: tariff wall, Cliffs at capacity, Weirton cancelled. China's own capacity is far above demand, but it is the Chinese side. |
| west.goes.reroute | 0.1 | 0.4 | 0.7 | D | 018,029,015 | judgement | The exposure already flows through third countries. A Chinese cut aimed at US-bound use would need end-use policing of Mexican, Korean and Indian core makers, which is hard; India (66.5 kt from China in Jan-May 2026) is an obvious leak path. The US 232 derivative tariff and Mexico's planned monitoring work the other way. |

## Biggest unknowns
- **US imports of cores and laminations by country and tonnage** (HTS 8504.90.9634/9638) for 2024-2 This needs USITC DataWeb (login) or a Census API key, and is the single best check on the Mexican channel.
- **Mexico's split between US-bound and domestic uses.** What share of the 164 kt goes into cores and transformers for the US, and what share goes to CFE/domestic demand?
- **POSCO's GO capacity and output,** and how much Chinese GOES Hyosung, HD Hyundai and LS use in US-bound LPTs.
- **Cliffs Butler's actual 2025 GOES tonnage** (the 10-K does not split it out) and its order book.
- **Chinese GOES embedded in transformers from Thailand, India and Vietnam** (and in Chinese-built units, which belong to the transformer row).
- **Mexico's 2026 tariff decree:** whether it raises duties on Chinese GOES (fraction 7225.11.xx).

## Interview questions (documents can't settle)
1. For Mexican core and transformer makers (Prolec GE, WEG Mexico, Siemens Energy Mexico): what share of your GOES is Chinese for US-bound units vs Mexican units? How fast could you requalify Japanese or Korean grades, and at what premium?
2. For Hyosung, HD Hyundai Electric and LS Electric: what share of the GOES in your US-bound LPTs is Chinese (Baowu/Shougang) vs POSCO or Japanese?
3. For Cliffs: Butler's GOES output in 2025 and 2026, how much is sold forward, and could the DLA stockpile be released commercially?
4. Do core makers hold GOES inventory in weeks or months? What is the normal mill lead time for HGO/domain-refined grades from Nippon Steel, JFE and POSCO in 2026?
5. Could Nippon Steel, JFE and POSCO add US/Mexico allocations within 2-4 quarters, or are they sold out under long-term contracts?
 Does MOFCOM's licence process for 7225.11 ask about end use or destination country? Have any licences been delayed?

## LOG
- Census API (api.census.gov intltrade): requires a key now (redirects to "Missing Key"). Not used.
- UN Comtrade public preview API: worked. It is rate-limited (429) and has a quota (403, "Out of call volume quota"), so I paced the calls. Japan and Korea export queries returned no rows (possibly a reporting lag or confidentiality). I queried them again after the quota reset and got data (PW-GOES-040 to -042).
- Opened: Cliffs 2025 10-K (clevelandcliffs.com PDF; the highlights pages are font-garbled, the 10-K body is fine); NLR 98874 PDF; CRS R48933; BIS 2020 GOES 232 report (old); Breakthrough Institute (Aug 2026); SteelOrbis and GMK on the Butler expansion; Yieh and AIST on the DLA contract (the AIST page body had no article text, so I cited Yieh); T&D World on Weirton; Cliffs Aug 2025 232 press release; Argus and TalkBusiness on Big River; Newswitch (Japanese) on Big River timing; MONOist (via WebFetch) on JFE-JSW India; SMM ×3 (JS-rendered, via WebFetch); HK TID copy of MOFCOM Ann. 79; CISTEC PDF with the annex code list (Japanese).
- Dead ends: thelogisticsworld.com (403) on the 2026 Mexico GOES tariff exemption (that story may be the 2020 deal, so it is unverified); inews24 and fnnews Korean articles (JS bodies, no text); POSCO GO capacity (not found in English or Korean); Japanese GOES production statistics (not found); Mexico 2026 tariff decree line for 7225.11 (not found); USITC DataWeb (login, not used).
