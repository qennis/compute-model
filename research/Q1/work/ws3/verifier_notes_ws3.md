# WS3 verifier notes: ASML China service staffing, postings, third-party firms

Verifier pass 2026-10-14. Output: `claims_ws3.jsonl` (93 rows, W3-001..W3-093 = W3R1-001..029, W3R2-001..034, W3R3-001..030). Helper files: `v3_build_claims.py` (all verdicts), `v3_asml_live_check.txt` (re-fetch of all 63 ASML China postings), `v3_liepin_asml_details.txt` (Liepin department labels and opening counts).

## How I checked
- Own Chrome tabs only (closed at the end). Read only: no login, apply or message. LinkedIn: company People page counts and the school filter only; no individual profiles opened, no names recorded.
- **ASML careers**: re-ran the China search (63) and re-fetched all 63 postings: datePosted, export-control clause, citizenship terms. Read key postings' text (Hefei FSE, Regional TSE, Beijing UIR, Wuxi UIR, Cymer FSE) against the quotes.
- **ASML campus microsite** (campus.51job.com/asml2021..2026): staff and city sentences for all six years; job.html for 2024, 2025, 2026.
- **News**: China Daily 2023-09-27, Global Times/Tencent (CIIE Nov 2023), The Paper 2022, Yicai Global 2026-04-27, itiger/Deep News (CIIE Nov 2025), Tom's Hardware (FT relay), Asia Financial (Reuters relay), Xataka, Power Electronics News and Techzine, all opened in Chrome and checked verbatim. JW Insights 832260 would not load in Chrome, so it was checked by WebFetch summary only.
- **20-F 2025** (sec.gov) and asml.com customer-support page: verbatim.
- **Liepin**: all 25 detail pages behind R2's candidates re-fetched. All quote fragments matched, apart from 2 colons the researcher inserted. The 88-card ASML company search was re-counted, and its card text was compared with 41 CSV rows. 24 ASML detail pages were read for openings (招N人) and department label. Liepin then started returning empty pages, so I stopped.
- **Blocked**: qcc.com (redirects non-mainland IPs), so W3R2-003 is unverified.
- **LinkedIn**: re-ran 7 counts (566, customer support 36, customer service 48, field service 18, application engineer 87, university 424, eindhoven 0); all matched exactly. I also ran a validity test, which failed (see Decision 1).

## Status and grade counts
- Status: **accepted 57, corrected 36, rejected 0.** Nothing was fabricated, and every quote I could open was verbatim or near-verbatim. The corrections are interpretation, counting, grade, subsystem labels, and two invalid derivations.
- Grades: **A 27, B 3, C 54, D 9.**
  - A: ASML-authored text (careers postings, campus microsite, HUST notice, asml.com, 20-F).
  - B: 800+ CSEs and 1,600 staff. Each figure appears in two separate ASML statements (China Daily Sep 2023 and Global Times/CIIE Nov 2023), and the ASML campus page also gives 1,600.
  - C: single relays, Liepin postings, LinkedIn counts, derivations from A/B inputs.
  - D: anonymised employers, aggregator pieces, and derivations that rest on assumptions (local share, service headcount, attrition).
- By researcher: R1 13 accepted / 16 corrected (11 of the 16 only to fix subsystem 'regulation' to 'China service'); R2 27/7; R3 17/13.

## Key decisions
1. **The LinkedIn keyword method for education is invalid (affects W3R3-019, -020, -028).**
   - The People-page keyword box does not search education. On the global ASML page, keyword 'eindhoven' returns 215 profiles, while the school facet shows 3,870 TU/e alumni.
   - Using the school facet instead (China filter): TU/e alone = 10; TU/e or Fontys or Delft = **18 of 566 (3.2%)**. The researcher had 2 (keyword).
   - The local-share derivation was rebuilt and downgraded to **D**.
2. **One of the 26 "core" postings is not scanner service.** J-00337544 'Filed service engineer' (Shanghai) is HMI e-beam (Liepin department 'CS CV China HMI Fab Team1'). Scanner plus light-source core = **25**.
3. **The export-control clause is in 10 of 63 postings, not 9.** J-00339529 (Beijing campus repair-centre hire) also has it. It is not Cymer-specific, which corrects R2's reading of W3R2-020. No posting in any of the 63 has a nationality, citizenship, hukou or visa term.
4. **Xinyidong '200' is a campus hiring target, not company headcount.** The text is "招聘人数：200人" (number to be recruited) in the Feb 2026 campus notice.
5. **Gross hires are not net growth.**
   - "About 300" (Yicai, 2026) is a hiring plan.
   - On ASML's own floors, net growth from Mar 2025 to Oct 2026 is only about +100 (1,900 to 2,000+; the careers counter still says 2,000+).
   - The attrition figure in W3R3-029 is not identified: its inputs are ±100 rounded floors taken from different periods. Treat it as D.
6. **Several sources are duplicates of one statement.**
   - W3R2-033 = W3R3-001 (The Paper, 2022).
   - W3R1-021 = W3R3-007 (Yicai).
   - W3R1-016 overlaps W3R3-006 (HUST).
   - W3R1-020 overlaps W3R3-003/-004 (China Daily).
   - None of these counts twice toward B.
7. **News relays of ASML executive statements are tagged provenance `official`** (the speaker is the OEM) but graded **C** when only one outlet carries them.

## Verified footprint

### Headcount series (mainland China, all functions; every figure is an ASML statement and a floor)
| Point | Value | Source | Grade |
|---|---|---|---|
| 2017 | <500 | China Daily 2023-09-27 (Shen Bo quote) | C |
| campus page asml2021 (text c. 2020-21) | >1,000; 12 cities | ASML campus page | A |
| asml2022 (c. 2021-22) | >1,300; 14 cities | ASML campus page | A |
| Jun 2022 | 1,400+; 14 offices, 11 warehouses, 2 R&D, 1 training, 1 repair | The Paper (ASML statement) | C |
| end-Aug 2022 | >1,500; 15 offices | JW Insights (WebFetch); campus page asml2023 also says >1,500 | C/A |
| Sep 2023 | >1,600 (campus asml2024 also >1,600); **CSE 800+**; 16 offices | China Daily + Global Times + campus page | B (A for 1,600) |
| Mar 2025 | 1,900; 16 offices, 12 warehouses, 3 dev centres, 1 training, 1 repair | HUST notice (ASML-authored) + campus asml2025 | A |
| Nov 2025 | >2,000; **CSE 1,000+**; 17 cities, 15 logistics centres | CIIE via Deep News (CSE: C); campus asml2026 and careers counter (staff: A) | A/C |
| Oct 2026 | 2,000+, 17 offices (careers counter, live) | asml.com | A |
| 2026 plan | ~300 gross hires: customer service, technical support, installation engineers | Yicai 2026-04-27 | C |

- **Growth**: at least 21%/yr from 2017 to 2023; about +160 to +200/yr from 2022 to 2025; slower since Mar 2025 (about +100 to Oct 2026 on the floors).
- **CSE share of staff**: about 50% in both 2023 and 2025.
- **ASML worldwide**: ~10,000 customer-support employees (20-F and asml.com, A), so China CSEs are at least ~10% of ASML's customer-support workforce (C). Group FTEs 44,000; attrition 4.1% (2024: 3.8%).

### Service structure (official postings, Liepin department labels)
- **Local site branches**: CSE/FSE install, maintain and repair, with more than 50% of time in the cleanroom. They hand problems to a "2nd line".
- **Country Regional Technical Support**: department 'CS CV China DUV/YS CTS DUV RTS', Shanghai and Shenzhen. Handles DUV escalations from local branches "over the country", Master+ preferred, 4-15 years, solves problems "by remotely analyzing data".
- **National UIR organisation**: 'CS CV China WW UIR'. Teams seen: Shanghai Team 6, North Team 4 and Team 5, East & South, West Team 11. UIR = install / upgrade packages / relocation / field swaps.
- **Scanner and YieldStar clusters**: 'DUV/YS North Cluster DL', 'North Cluster QD Fab', 'North Cluster DL OTS', 'SH Cluster Zhangjiang'.
- **Separate HMI e-beam field teams** (for example 'HMI Fab Team1').
- **Facilities**: 1 training centre (Shanghai, DUV, which also trains customer engineers) and 1 repair centre (Beijing; campus repair-engineer posting).

### Locations mapped to fab clusters
The cities are verified; the fab mapping is inference, since ASML names no customers.

| City | Core scanner/light-source postings | Fab cluster (inference) |
|---|---|---|
| Shanghai | 5 (+1 HMI) | Zhangjiang, Jiading, Lingang; also the escalation tier |
| Wuxi | 4 | Hua Hong / SK hynix |
| Hefei | 4 | CXMT / Nexchip |
| Dalian | 3 | NAND fab |
| Beijing | 2 | SMIC Beijing / SMNC |
| Shenzhen | 2 | SMIC Shenzhen / Pengxinxu |
| Wuhan | 2 | YMTC / XMC |
| Tianjin | 1 | — |
| Guangzhou | 1 | — |
| Qingdao | 1 | — |

- Liepin cards add CSE postings in Chengdu and Xiamen.
- The 2026 campus list dropped CSE slots for Shenzhen, Wuhan, Wuxi, Dalian, Tianjin and Guangzhou (all present in 2025). It added Hangzhou, Chengdu, Shanghai Lingang, UIR, Cymer and Repair. The cause is unknown.

### Skills, language, nationality, seniority, pay
- **Skills**: BS engineering; pneumatics, hydraulics, electronics; "Off line analysis". TSE: data analysis and remote diagnosis. UIR: hardware install and system setup/recovery for upgrade packages.
- **Language**: English stated in 7 of 26 core postings and in the 2025 campus notice ("良好的英文书面和口语表达能力"). Shift work and travel are expected.
- **Nationality**: no nationality term in any of the 63 postings. The EAR controlled-technology clause appears in 10 of 63.
- **Seniority**: field roles 0-1 to 4-9 years (Liepin: 1-5 years; education bachelor's, some 大专); TSE 4-15 years; managers 10+ years.
- **Pay** (Liepin, 41 cards verified): CSE/FSE/UIR 8-19k RMB/month, 13-15 months a year. Applications engineers 18-35k. Senior Operations Support Manager 55-85k.

### Posting volume over time
- **Today**: 63 live ASML China jobs on asml.com (10.2% of ASML's 615 jobs worldwide) and 88 on Liepin.
- Every ASML Liepin detail page read (24) states **招1人**, so a posting is roughly one opening.
- 60 of 63 live postings were created after Aug 2025. 36 of 63 are dated Aug-Sep 2026. datePosted may be a refresh date.
- **Campus role-city slots**: 2021: 6; 2022: 3; 2023: 4; 2024: 13; 2025: 12; 2026: 13 (2024-26 verified).
- **Gross hiring**: 200+ planned (2022); >200 hired (2023; IT之家, not re-opened); ~300 planned (2026).
- No China-only posting series exists before 2026 (JS-rendered pages; the Wayback snapshots are empty).

### Estimated locally hired share and trend (derived, **grade D**)
- **Estimate**: 0.90-0.98 of the service workforce, central 0.95.
- **Derivation**:
  1. Dutch-school share of LinkedIn-visible China profiles is 18/566 = 3.2%. This is an upper bound for Dutch-trained staff and includes Chinese nationals.
  2. LinkedIn over-represents office and managerial staff ('Customer Success and Support' facet = 62 vs 1,000+ CSEs), so the share among field staff is likely lower.
  3. Field-force signals are uniformly local: campus recruiting at Chinese universities 2021-2026, Chinese-language postings, local pay bands, and no nationality terms. B18 also records that the field force kept operating after the Oct 2022 US-person withdrawal.
- It is D because it assumes that education, language and pay indicate hire origin.
- **Trend**: no measured series. Qualitatively steady or rising localisation: "成倍增长", "强大的本土化能力", the campus pipeline every year, and the 2026 plan focused on CSE/TSE/installation hires.
- This supports B18's `service.local_staff_share` upper two-thirds (0.9-0.98). It does not measure the escalation tier (Regional TSE in China is local; NL/Taiwan back office is not).

### Estimated ASML service people in China (derived, **grade D**)
- 1,000-1,500, central ~1,200.
- Low end: ASML's own floor of 1,000+ CSEs (Nov 2025).
- High end: allows for TSE/UIR/applications staff possibly outside the CSE count, plus growth toward 2026. The original 1,300 used LinkedIn role shares, which are unrepresentative of field staff.

## Third-party and fab-side firms: what each verifiably claims (own postings and directory text)
- **Xinyidong 新毅东 (BNE)**, Beijing Tongzhou; founded March 2014.
  - SEMI directory: "二手设备翻新、改造及安装调试" (used-equipment refurbishment, modification, installation and commissioning).
  - Campus notice: "专注于光刻机设备的零部件国产化，光刻系统研发及应用" (localising litho-machine components; developing litho systems). It aims to recruit 200 graduates (2026) and has a control-engineer duty covering "光刻机整机各系统模块的控制逻辑分析".
  - Liepin postings:
    - Litho-machine remanufacture/refurbish/retrofit: teardown inspection, hardware repair, module replacement, precision restoration; optics, vacuum, air-bearing, motion control (招2人).
    - Second-hand litho-parts procurement.
    - Excimer-laser fault diagnosis and repair, asking for 2+ years of Cymer or Gigaphoton FAE/R&D experience (**招10人**).
    - Reverse engineering of core excimer-laser components (discharge chamber).
  - Scanner brand never named; no named customers. Registration details (qcc) unverified.
- **Dongwei 河南东微 (Shanghai Jinshan / Beijing Yizhuang)**: refurbishes, upgrades, installs and commissions litho machines, 12-inch experience preferred. Lists SMIC, TSMC, GlobalFoundries and Seagate as customers (self-description, D). Brand not named.
- **Tanyue 探跃 (TYRON, Shanghai)**: "专注尼康光刻机"; remanufacture, repair and upgrade; makes custom spare parts. Nikon only.
- **Eulitha China (优利赛尔)**: services its own PHABLE tools. Not a third party.
- **SiCarrier**: a generic equipment-engineer role with no lithography. Irrelevant.
- **Unnamed 8-inch litho after-sales employer** (via headhunter): OEM-type role with TSE escalation and Japanese preferred (D).
- **Fab in-house litho equipment staffing** (own postings):
  - **CXMT**:
    - Maintenance and fault analysis (招5人).
    - Expert role with ASML equipment preferred.
    - Parts Development Centre: "5年以上原厂光刻设备维保" (5+ years of OEM litho maintenance) and "联合国产厂商开发零部件" (develop parts with domestic suppliers).
    - Scanner R&D expert: alignment and stage parts, modification of existing tools.
    - Fab manager: failure-case library, spare-parts supplier development.
  - **SMIC**: install and preventive maintenance; Lingang scanner role with I-line/KrF preferred (招10人); "自主改造现有设备" (self-modification of existing tools).
  - **Jita**: stepper calibration in-house.
  - **Pengxinxu**: new-line litho tool evaluation.
- **Not found**: any independent firm advertising NXT immersion scanner service.
- **FT via Tom's Hardware** (verified verbatim): upgrades of NXT tools at "several leading-edge Chinese fabs" by "independent engineers, including former lithography specialists", using parts from "dismantled tools outside China". No firms named.

## Postings CSV error rates
- **`r1_postings.csv`**: all 63 rows checked for date_posted and the export-control flag; spot-checked for city counts and core-role text.
  - 1 field error: J-00339529 export_control_text should be "yes".
  - 1 classification issue: J-00337544 is HMI, not scanner.
  - **2/63 rows with an issue (3%); field-level error ~1/126 (<1%).**
- **`r2_postings.csv`**: 41 ASML Liepin rows checked against live cards (title, city, salary, experience/education): **0 errors**. 4 Xinyidong card rows also matched.
  - 1 classification error: row 2, Xinyidong '光刻机设备工程师', is tagged "fab litho equipment engineer / fab-side", but Xinyidong is a refurbisher/toolmaker.
  - **1/46 checked (~2%).**

## Disagreements and loose ends
- **China training centre**: ASML's China pages, HUST and China Daily say 1 (Shanghai, DUV). asml.com/customer-support says training centres are in NL and Taiwan.
- **China installed base**: China Daily Sep 2023 says ">1,000" (litho solutions since 1988). Global Times Nov 2023 says "近1400台" (litho + metrology).
- **Yuliangsheng 2026 output**: 12 DUV tools (Techzine/FT) vs ~5 (B18, Bloomberg).
- **Posting counts**: Liepin 88 vs asml.com 63. Liepin includes HMI R&D and corporate roles and possibly stale ones; asml.com is authoritative for current openings.
- **Careers counter**: showed 1,000+/12 until 2026-03 while campus pages said 1,600-2,000. It is a stale marketing figure.
- **Housekeeping (from R1's notes, not fixed by me)**: `ws2/r3_candidates.jsonl` still contains 18 W3R1 lines plus a W3R1-TEST line. That file's owner should remove them.

## Gap list for round 2
1. **Local share, measured**:
   - Use the LinkedIn school facet for more foreign schools (US, UK, German, Taiwan, Korea universities; Fontys and Delft separately).
   - Use the "Where they live" and "What they do" facets on Netherlands-located ASML profiles that list Chinese universities (seconded Chinese staff).
   - Use 企查查/天眼查 social-insurance headcount (参保人数) for 阿斯麦(上海)光刻设备科技有限公司 and its branches. This needs a mainland IP or a login.
2. **Service headcount by function**: an ASML China statement splitting CSE / UIR / TSE / applications. Check CIIE 2024 and 2025 Chinese originals (第一财经, 环球时报, 中国日报), and ASML China's WeChat account (阿斯麦光刻) campus posts.
3. **Hires per year**:
   - Find the Chinese original of the IT之家 2023 ">200 hired" figure.
   - Get 2024 and 2025 hiring numbers (not found).
   - Use Liepin "招N人" for the remaining ASML postings, at a slower rate than this pass (Liepin throttled after ~25 fetches).
4. **Posting time series**: archive.org snapshots of Liepin/51job ASML company pages. Also try the Wayback CDX API again when it is back, filtered to `find-your-job/*-j00*` URLs with China slugs.
5. **Escalation dependence**: what share of China incidents go to the NL or Taiwan back office; whether the Regional TSE tier has offline access to diagnostic tools. Interview question material (B5).
6. **Xinyidong**:
   - qcc/CNIPA records: 24 招投标 records, patents (excimer chamber, litho retrofit), customers.
   - Liepin J10357 光源设备工程师 JD (not opened).
   - Whether its excimer FAE/repair work covers installed Cymer/Gigaphoton sources in fabs.
7. **Dongwei, Tanyue, 天盛方储**: client lists, tool brands, staff size; whether any advertises ASML PAS/XT/NXT work.
8. **Fab-side**: Hua Hong, YMTC, Jinhua and XMC Liepin JDs (hrefs found, not opened). Count of in-house litho equipment openings per fab (sum of 招N人) as a capacity proxy.
9. **FT original** (Dec 2025, NXT upgrades by independent engineers): another agent had the FT page open in the shared browser. The WS1/WS2 verifier should check whether it names firms or counts.
10. **Cymer in China**: Cymer FSE headcount (only 1 posting; LinkedIn 'cymer' keyword = 10). Is light-source service done by ASML CSEs generally?
