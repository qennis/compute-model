# Pair 1 skeptic: working notes (Round 1)

## Key findings
- The 36kr Jul-2026 parts-localization lead (quartz/showerhead >10%, pumps 5-10%, ESC/valves/O-rings/gauges lower) matches the 2021Q1 table in Minsheng Securities' Sept 2022 report (P1S-002/003). It is recycled data, not a 2026 measurement. Where newer data exist, the rates are higher: RF went from 1-5% (2021Q1) to <12% (2024, Frost & Sullivan via 恒运昌 prospectus).
- Comtrade HS 8486.90 China imports: 7.02 / 5.90 / 4.59 / 4.91 / 5.74 $bn (2021-25). There is no parts-import surge, so the stockpiling story is mainly about tools (record $50-51B in 2025), not 8486.90 spares. Many consumables sit under other HS codes, which still need pulling.
- Naura built ESCs for Lam tools it could no longer have serviced after 2023 (Reuters Dec 2025). This is the cleanest cannibalize/reverse-engineer data point.
- The MATCH text excludes components that a country of concern "produces in high volume with comparable capabilities." That could take quartz, silicon parts and mechanical parts out of scope.

## Leads not yet pursued (search budget ran out mid-round)
- Prospectuses: 中科仪 (dry pumps), 汉钟精机 (pumps), 新莱应材 (valves), 英杰电气 (RF), 富创精密 2024/25 annual report (domestic vs overseas customer split), 江丰 parts business, 华丞电子 (Naura parts platform).
- Comtrade by partner (Japan/US/Korea/Singapore) for 848690, plus other HS codes: 841410 (vacuum pumps), 848180 (valves), 902610/902680 (MFC), 690919 (technical ceramics), 7020 (quartz), 854320/850440 (RF). The API rate-limited and then 403'd; retry later with one call per query.
- SMIC / Hua Hong inventory and prepayment notes (SMIC 20-F-equivalent / HKEX annual report): spare-parts line items.
- Consumption rates (edge-ring RF-hours, ESC lifetime, RF generator MTBF, PM cycles): not found yet. Try Chinese broker notes on 神工 / 珂玛 for "更换周期", and Lam/AMAT investor-day material on spares revenue per installed chamber.
- Lam CSBG China share; AMAT AGS China share (10-K geographic footnotes).
- Japan's Jul 2023 controls (23 items) and whether they cover parts; Japan's 2025 additions.
- Verify whether the Nov 2025 truce suspended the BIS Affiliates Rule, and when that suspension expires.
- Verify the SMIC "idle tools for lack of spares / 2025 yield losses" claim (Tom's, May 2026). If true, it is strong advocate evidence.

## Dead ends
- The SemiWiki article "China's hoard of chip-making tools" (Nov 2023): the body text did not render.
- The Lam 10-K fetch truncated before Note 19, so there is no China CSBG split.
- The ithome article returned 404.

## Round 2
- The WebSearch budget was already exhausted at the start of the round: 0 searches were possible, all work was done with WebFetch of known URLs. Comtrade API and WITS returned 403 or errors, so there is still no by-origin parts data.
- Settled: the category-localization tables all descend from one ~2021 芯谋 dataset (P1S-038). Fab replacement-parts spend is ~$1.9bn/yr in 2026E (P1S-037), against the advocate's derived ~$12bn.
- Still open: ESC lifetime, RF MTBF and PM cycles; SMIC/Hua Hong 备品备件 inventory (need the HKEX/cninfo annual report URL); whether Japan's list covers parts (METI is blocked by robots.txt); domestic CVD-SiC ring supply; TEL China service share; how YMTC's Western tools have been maintained since 2022 (the key mechanism question).

## Round 3 (20 WebSearch calls used)
- How YMTC maintains its Western tools: still no direct mechanism. Indirect evidence:
  - Lam tools still in use in 2024 (TechInsights).
  - Fabs urgently bought spares and used second-hand markets in 2023 (JW Insights).
  - The chairman's 2023 "buy back" speech.
- ESC lifetime and RF MTBF: nothing quantitative found in public sources (patents, Greene Tweed and MKS pages had nothing usable). This is likely a structural gap. Use the advocate's focus-ring days with caveats, and label ESC/RF cadence "unknown".
- SMIC 备品备件: the cninfo PDF fetch truncates at p.34 (risk factors only). The HKEX annual report URL is still needed.
- Japan parts coverage: no evidence that Japan's lists cover parts or servicing (2023 list of 23 items; 2025 additions are litho, chips and cryocoolers).
- Pumps: LeadLeo (Sep 2026) puts domestic penetration in wafer fabs at <10%. This conflicts with 中科仪's 12.7%.

## Round 4 (12 WebSearch calls)
- SMIC 2025 AR on HKEX (2026032601294.pdf): the fetch returns only ~121k characters, ending before the financial notes. 备品备件 is still missing. Try the cninfo A-share AR split files or the smics.com IR pages next.
- TEL: the 2019 compliance statement plus the Dec 2024 CXMT lobbying report; no post-2022 statement on service to Entity-Listed fabs.
- Pump rebuild interval: not public (Edwards cut sheets show charts without values).
- CVD-SiC: 志橙, 德智, 六方, 成都超纯 and 铠欣 all exist. Their evidence is epi/MOCVD parts, not 12in etch rings.
