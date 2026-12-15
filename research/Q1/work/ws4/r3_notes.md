# R3 notes (WS4: fleets of litho tools cut off from OEM support)
Started 2026-10-14. Prior passes B13/B5 already have: Mikron 'dry PAS 5500, 7 quarters, no loss' (litho_service.md, not in repo), Habr snippet on Mikron replacing equipment, Jinhua = TechNews/FT materials depletion (not tool service), YMTC chairman 'paralysed', SMIC 2025 maintenance incident. Extending, not repeating.


## Method note
All pages were read through WebFetch, which returns a model-written summary with quoted fragments, not raw text. Every candidate carries that caveat in researcher_notes. curl to arbitrary hosts is blocked by the proxy (403), so no raw-page checks were possible. Roughly 28 searches and 45 fetches used. Nothing here is a measured drift rate for an unserviced scanner; none exists in what I found.

## Search log (query -> result)
1. "Микрон литограф ASML обслуживание санкции сканер" -> hits: Habr 703458, 854564, The Insider; Habr 703458 BLOCKED (proxy 429, told not to refetch); 854564 opened: nothing on Russia.
2. "Mikron Zelenograd lithography ASML scanner service..." -> Kyiv Post 32614 (opened, useful), The Insider 273488 (opened via theins.press after redirect; useful).
3. "Микрон Зеленоград литография ... ремонт запчасти" -> Tom's Hardware/Trouw relays (opened), Pravda UA (opened), Moscow Times (opened).
4. "Микрон степпер PAS 5500 обслуживание ..." -> only moov.co dealer listings; dead end.
5. Trouw/PAS 5500 customs query -> Tom's, bits-chips (opened; paywall note), Euromaidan (opened), NL Times (opened), AOL (fetch error).
6. "Микрон Гаврилов оборудование ... китайским" -> Habr news 739420 (opened: Ranchin quote), Kommersant doc 6411251 (opened), Habr 778296 (opened).
7. "Ангстрем литография сканер обслуживание ..." -> generic ASML news; dead end.
8. Kommersant Ranchin query -> rozetked, Habr; no new.
9. Mikron annual report query -> Swiss Mikron Holding (unrelated company); dead end.
10. "Красников Микрон ..." -> hh.ru vacancies; dead end. (Hint for later: Mikron vacancy listings for "litho equipment engineer" could show in-house service staffing; not pursued.)
11. Integral Minsk (EN) -> OCCRP (opened: output only), BHRRC (fetch error), isans.org, razomua.media, exovera Baikal PDF (not opened; leads).
12. Интеграл Минск ... (RU) -> Zerkalo 94349 (opened: about Planar, not Integral tools), currenttime.tv 33291753 (not opened; lead).
13-14. Jinhua EN/CN -> SCMP/Bloomberg text (opened, useful), Wikipedia (opened), HTX translations (empty page), 36Kr 1722936066049 (not opened; lead).
15-16. Jinhua status 2022-25 -> 36Kr 3922118567816837 and Huxiu 4894436 (opened, useful), TrendForce 20230504 (no Jinhua mention).
17-18. SMIC/ASML service (EN/CN) -> policy articles only (Reuters/Yahoo CEO says US restricts servicing; SCMP; TrendForce 2024-08-30). Not tool behaviour; not opened. B13 covers the SMIC 2025 incident.
19-20. HSMC / Qimonda -> Semiwiki Addison 2023-11-20 (body not returned; lead), laoyaoba 874819 (opened: AMS bankruptcy; second-hand ASML 1950Hi priced $28.68m, auctioned valuation RMB143m). Qimonda: Tagesspiegel/EETimes/computerwoche hits not opened (lead).
21-22. "ASML 停止维保 ... 第三方" / third-party China -> Cryptopolitan (FT relay, opened), Wccftech (National Interest relay, opened), TrendForce 2024-08-30 (not opened).
23. SCL Mohali -> Carnegie, Machine Maker (opened).
24. Third-party servicing of legacy ASML -> MIT labnetwork thread 2023-01 (opened: Moneck says EO Technical Solutions services their ASML 5500/80; no uptime data); Nikon Precision pages (not opened).
25. "Why controls on semiconductor tool maintenance matter" -> unjobs.org copy BLOCKED by robots.txt; real title likely a CSET/IFP/CNAS piece; lead.
26-27. YMTC prospectus (EN/CN) -> SupplyChainBrain WSJ relay (opened), LTN (opened), Everhem (opened; nothing on maintenance). No prospectus text located again.
28-31. Mikron/Angstrem equipment service queries -> Skillbox (opened), Habr 658531 (opened; nothing), ruspoj paper (paywalled abstract: "Chinese equipment is almost the only available option for import"), ru.themoscowtimes pieces (opened: equipment prices +40-50% in 2022 per APRE via Kommersant; Mikron's main difficulty for 65 nm will be buying and delivering litho tools). Habr 655203 BLOCKED (429).
32. Baikal defects (Vedomosti, March 2024) -> about packaging, back-end; out of scope.
33. Iran fabs -> only SMIC-to-Iran export stories; no Iranian fab fleet found. Dead end.
34. East German microelectronics -> general history only; dead end.
35-36. Nikon/Canon/ASML Russia statements -> Canon stopped deliveries to Russia (March 2022; consumer-focused hits); no Nikon/Canon litho-service statement found. B5's "Nikon/Canon 2025 service suspension" rumour remains unconfirmed.
37. Sistema/Mikron revenue -> only Swiss Mikron Holding; cnews 634736 (net assets RUB 11.2bn end-2024; 146 items of equipment pledged Feb 2025).
38. Trouw Dutch -> NOS and DutchITChannel opened; neither contains the "breaks down after a year" claim.

## What each assigned case produced
1. Russian fabs after 2022: no downtime, yield or uptime numbers anywhere in the public sources I could open. What exists: (a) Trouw customs data, >=170 PAS 5500 parts shipments Feb 2022-Dec 2023, via Chinese intermediaries (W4R3-005); (b) Ekonomichna Pravda, 16 used ASML items $1.8m imported Aug 2023 on, "assembled as a construction set" (007); (c) ASML says it does not service and parts trade on a secondary market (008); (d) Mikron deputy CEO: replaced Western tools with Chinese/Belarusian ones, 90-180 nm output planned 3k to 6k wafers/month by 2025 (010); (e) Kommersant Dec 2023: Mikron buying used tools, NM-Tech restoring equipment (011); (f) Kremniy EL buying Planar steppers 2022-25 (013). The PAS 5500 is dry, 1990s-2000s class, so tolerances and drift behaviour differ from NXT immersion; it is also a tool ASML says it will still support to 2035 elsewhere. Mikron output: >4bn chips in 2022 (Skillbox and The Insider both state it) and "overloaded with orders" in 2023, i.e. no visible collapse, but chips/year is not wafers/month and the fab also changed tools.
   Disagreement: Mikron's 90 nm litho is variously "STMicroelectronics equipment" (The Insider, 2024-07-30), "a Japanese Screen SOKUDO plus an unspecified ASML scanner" (Kyiv Post, 2024-05-14), and "Western-made equipment" (BFM). No source names the Mikron scanner model or count.
2. Belarus Integral: output and profit grew (W4R3-014); no tool-service report found. Iran: nothing.
3. Jinhua: vendors' staff left within days in Oct-Nov 2018 (001, 002); fab was a ramp, so the cutoff was mostly installation, not running-fleet service. By 2026 Chinese features say it runs about 40k wafers/month on a rebuilt line with a much-reduced US-technology share (003, 004). Time to stable output about 7 years. No lithography detail; scanner source after 2018 unknown.
4. SMIC/Huawei/YMTC: FT (Dec 2025 via relay) says third-party teams fit secondary-market stage, lens and alignment-sensor parts to NXT:1980i tools (015). YMTC: nothing litho-specific beyond W4R3-017.
5. Others: Angstrem-T went bankrupt 2019, plant effectively stopped; certification resumed 2021; "debugging and restoration of equipment" still under way in 2023 (012, 011). SCL Mohali spends INR 127 crore/yr on maintenance of old tools (018). Qimonda and East-German cases: no usable sources opened.

## Leads not opened (snippet or blocked) for a later round
- Habr 703458 and 655203 (429 rate limit). Possibly Mikron/Zelenograd commentary.
- 36Kr https://www.36kr.com/p/1722936066049 (appeared under Jinhua query).
- Semiwiki 338218 (Craig Addison, 2023-11-20): body beyond 100,000 characters not read; may discuss stockpiled tools as spare parts.
- currenttime.tv/a/33291753 (Belarus/Integral, Russian-language).
- exovera.com Baikal_Chipmaker.pdf and isans.org Belarus microelectronics piece.
- Trouw original (paywalled) for the "breaks down after a year" claim and for named importers (AK Mikrotekh, Ostec-EC, Krafftek, VLK-Logistika).
- FT Dec 2025 original on China retrofits; National Interest original on the broken tool.
- Mikron/Angstrem hh.ru job listings for lithography service engineers (indicates in-house service staffing).
- Dutch/ASML statement on PAS 5500 support through 2035 (ASML page not opened; Tom's relay only).
- Kommersant 6267068 (appeared under NM-Tech query) and cnews 539309/660628.

## Interview leads (publicly identifiable, on the record)
- Sergey Ranchin, deputy CEO for operations, Mikron: stated on the record (via Kommersant, 2023) that Mikron replaced restricted Western equipment with Chinese and Belarusian equipment. Natural person to ask about orphaned PAS 5500 fleet handling.
- Ivan Pokrovsky, executive director of APRE (Association of Electronics Developers and Manufacturers): quoted by Kommersant 2021 and Dec 2023 on Angstrem-T/NM-Tech equipment state, equipment price rises (+40-50% in 2022) and rebuilt supply of spares.
- Igor Lapko, engineer quoted by Trouw (Sept 2024) on Russian missile chips from Angstrem.
- Dan Kim, chief strategy officer, TechInsights: quoted in FT/relay (Dec 2025) on Chinese fabs achieving results "without full access".
- Matthew Moneck, executive director, Claire & John Bertucci Nanotechnology Laboratory, Carnegie Mellon: on a public mailing list (labnetwork, 2023-01-31) vouches for EO Technical Solutions as third-party service for an ASML 5500/80. A Western lab that runs a PAS 5500 off-OEM; a practical source for what third-party service of an orphaned stepper costs and how uptime compares.
- Demis D. John, process group manager, UCSB Nanofabrication Facility: asked the same list for third-party ASML servicers (2023-01-31); knows the market for end-of-life ASML service.
- Monique Mols, ASML spokeswoman (2018): declined comment on Jinhua. Low value.
- Chris Miller (Tufts), quoted by NL Times on Russia and second-hand markets. Low value.

## End summary
Found: no measured degradation for any unserviced advanced scanner. Qualitative and process evidence only. The best-documented orphaning events (Russia 2022, Jinhua 2018) show fabs responding with parts-market purchases, tool replacement, domestic substitution and reverse engineering, not with reported fleet failure; but neither source set reports tool uptime or overlay, so absence of reported decay is not evidence of absence. The Russian tools are 20-30-year-old dry steppers/scanners, a poor proxy for NXT immersion. Could not find: any Mikron/Angstrem downtime or yield number, any Integral tool detail, Iranian fabs, Soviet/East German tool decay, or Jinhua's litho situation after 2018. Biggest unopened leads: Trouw original, Semiwiki hoard article, FT retrofit piece, Mikron job ads.
