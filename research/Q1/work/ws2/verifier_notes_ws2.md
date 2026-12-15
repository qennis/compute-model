# WS2 verifier notes: filings, official statements, regulatory texts

Verifier, 2026-10-14. Output: `claims_ws2.jsonl` (162 rows, W2-001 to W2-162; W2-001..068 = R1, W2-069..130 = R2, W2-131..162 = R3). Helper scripts: `v2_group.py`, `v2_js.py`, `v2_multi.py`, `v2_build.py` (decisions are in `v2_build.py`).

## Method
- Every source was opened by the verifier in its own Chrome tab (closed at the end). HTML sources were read from page text, or fetched same-origin and parsed with DOMParser. Each quote was split at ellipses and brackets, whitespace-normalised, and matched as an exact substring. Every miss was inspected by hand.
- PDFs (ASML Q2/Q3 2026 video transcripts, House Select Committee report) were read with an in-page FlateDecode inflater plus a ToUnicode/literal-string decoder. This replaces three WebFetch-summary rows with verified wording (W2-057, W2-058, W2-161).
- The Q3 2026 results PDF was not machine-read. The same release in HTML was verified instead, and the URL was switched (W2-056).
- SEC rate-limited the shared IP once, at the end. Only two filing-date checks were lost (W2-067, W2-068).
- WebSearch was not used.

## Team decisions (grading and provenance rules applied)
1. **Grade A**: text from an OEM or regulator, opened on the OEM's or regulator's own host. This covers the 20-F, asml.com, cymer.com, investor.asml.com, ourbrand.asml.com transcripts, officielebekendmakingen, eur-lex, eCFR, govinfo, congress.gov and METI. The House Select Committee report (W2-161) is graded A only for its factual finding from BIS licence records. Its inferences are graded C.
2. **ASML words on a third-party host are grade C.** This covers roic.ai call transcripts, Reuters/Yicai/China Daily/The Paper/Register relays, and the HUST job board. Provenance follows the speaker, so these are tagged `official`. When two independent outlets report the same executive figure in separate interviews, the grade is **B** (the ~1,400 installed base: W2-079 + W2-080).
3. **Journalist or analyst assertions** are tagged `independent` and graded C. An analyst premise with no source is graded D (W2-077).
4. **Arithmetic ratios of two grade-A figures from the same table stay A** (China share, IBM share). Bounds or estimates that need an assumption are graded C (W2-013 China headcount bound).
5. **Scope relabels.** 21 rows labelled "China service" or "whole tool" actually carry worldwide figures or text. Their subsystem was relabelled and they are marked `corrected` (W2-020/021/024, 035-044, 048, 085/086/088/090, 097, 099, 108). Reason: the brief asks whether a figure is ASML-wide or China-specific.
6. **Duplicates.** One accepted row per claim. Rejected as duplicates: W2-060 (split into W2-085/086/088 + W2-007), W2-098 (= W2-011), W2-102 (= W2-004/006), W2-103 (= W2-012), W2-104 (= W2-007), W2-105 (= W2-045), W2-106 (= W2-046). Rows repeating the same year's number from a later 20-F (e.g. China 2022 in FY2023 and FY2024 reports) are kept as cross-checks. No restatements were found except the FTE recast (below).

## Counts
| status | A | B | C | D | total |
|---|---|---|---|---|---|
| accepted | 106 | 2 | 18 | 1 | 127 |
| corrected | 26 | 0 | 2 | 0 | 28 |
| rejected (duplicates) | 7 | 0 | 0 | 0 | 7 |
| **total** | 139 | 2 | 20 | 1 | 162 |

No row was rejected for a wrong quote or number. R1's 20-F extraction matched in every fragment.

Substantive corrections:
- **W2-117** (China Daily, 800+ CSEs and 95% resolved locally). The passage is the journalist's ("据悉"), not Shen Bo's speech. The researcher's "我们拥有" is not in the article.
- **W2-078**: word order in the quote fixed.
- **W2-059**: quote rebuilt from page data fields.
- **W2-161**: WebFetch fragments replaced by full verbatim sentences, pp.30-31, grade C→A.
- **W2-056, W2-058**: URL and page fixes.
- **W2-137**: punctuation.

Grade changes:
- W2-083/084 (asml.com job posting): B→A.
- W2-119/120 (Yicai): B→C.
- W2-117: B→C.
- W2-121/122 (HUST): B→C.
- W2-079: C→B.

## Verified time series (all grade A, 20-F unless noted)
**Installed Base Management (= net service and field option sales), EUR m, share of total net sales**

| year | IBM | % total | China total net sales | China % total |
|---|---|---|---|---|
| 2017 | 2,538.3 | 28.3 | 919.5 | 10.3 |
| 2018 | 2,684.9 | 24.5 | 1,842.8 | 16.8 |
| 2019 | 2,823.8 | 23.9 | 1,377.7 | 11.7 |
| 2020 | 3,661.9 | 26.2 | 2,324.4 | 16.6 |
| 2021 | 4,958.2 | 26.6 | 2,740.8 | 14.7 |
| 2022 | 5,743.1 | 27.1 | 2,916.0 | 13.8 |
| 2023 | 5,619.9 | 20.4 | 7,251.8 | 26.3 |
| 2024 | 6,494.2 | 23.0 | 10,195.1 | 36.1 |
| 2025 | 8,193.0 | 25.1 | 9,519.7 | 29.1 |

- **2026, quarterly IBM:** Q1 2,488; Q2 2,762; Q3 3,289. Q4 is guided at ~3,700 (verbal, W2-057). That gives about +49% for FY2026, which ASML says is "largely driven by upgrades".
- **China guidance:** ~20% of total net sales in 2026 (W2-058, W2-076). ASML's "China business" definition includes service and field options (W2-093).
- **Regional basis:** China figures are total net sales by customer-facility location. ASML's quoted "33%" (2025) and the "19%" in Q1 2026 press are shares of system sales, not of total net sales.
- **No China IBM disclosure anywhere.** CTS (p.55 fn 80) derives about EUR 1.44bn for 2025 as 9,519.7 − 33% × 24,474.3. That is ~18% of ASML's IBM, a grade-C derivation. Its 33% input was not verified in a 20-F.

**Customer Support FTEs, year-end payroll + temporary, worldwide (no regional split)**
- "Customer Support" series: 4,210 (2016), 5,051, 5,674, 5,953, 6,429, 7,485, 8,901, 9,851 (2023). That is 22.8-26.3% of total FTEs.
- Recast in the FY2024 report to "Customer Support and Sales": 9,643 (2022), 10,790 (2023), 10,344 (2024), 10,235 (2025), or 23-25% of total FTEs.
- The recast adds ~740-940 FTEs. **Do not splice the two series.**
- Narrative "customer support employees" in the 20-F: >5,900 (2019), >6,200 (2020), almost 7,000 (2021), >9,000 (2022), >10,000 (2024), around 10,000 (2025).
- Headcount was flat to down in 2024-25 while IBM rose 26% in 2025. Growth is upgrade-led, not labour-led.

**ASML China staff** (none in 20-F; China is below the 10%-of-employees disclosure threshold, i.e. < ~4,400 in 2025, W2-013)

| date | figure | source | grade |
|---|---|---|---|
| 2017 | <500 | Shen Bo direct quote, China Daily Sep 2023 (in W2-117 notes) | C |
| Jun 2022 | 1,400+ staff; 14 offices, 11 warehouses, 1 training centre, 1 repair centre | The Paper, W2-096 | C |
| Sep 2023 | >1,600 staff (Shen); 800+ CSEs and 95% of problems resolved locally (journalist) | China Daily, W2-117 | C |
| Mar 2025 | 1,900 staff; 16 offices, 12 warehouses, 3 development centres, 1 training centre, 1 repair centre | HUST, W2-122 | C |
| 2026 | 2,000+ employees, "17 office buildings", 1 global training centre | asml.com, W2-059 | A |
| Apr 2026 | ~300 hires planned in 2026, incl. CSEs, technical support and installation engineers | Yicai, W2-119 | C |

**Installed base in China** (ASML executive statements, no NXT split):
- ">1,000" for the whole holistic-litho portfolio (Sep 2023, W2-118).
- "close to 1,400" lithography + metrology by end-2023 (Nov 2023, W2-079/080; grade B).

**Worldwide counts in refurbished families** (FY2025, W2-066): PAS 5500 ~1,800, XT 2,000, NXT:1950-1980 1,000, AT ~200.
- Refurbished systems sold: 27 in 2025; >600 cumulative.
- ASML assumes that 33% of machines no longer serviced by ASML are still active (W2-061). This is an undisclosed-basis assumption, not a measurement, and the indicator will be discontinued (W2-063).

## What ASML says about service and software (grade A unless noted)
**Service contracts (W2-020)**
- Types: full-service, limited-manpower, other labour, parts-availability or parts-usage agreements.
- Terms: for "a specified period", "typically" fixed price; where not fixed, a "variable component ... based on the performance of the system".
- Not disclosed: duration, uptime terms, or share of tools under contract.
- Billable parts and labour outside contracts include "optical components" (W2-021).

**Diagnostics, monitoring and remote support**
- "Deterministic diagnostics and other predictive methods" schedule maintenance (W2-085).
- Performance-monitoring software flags productivity deficiencies in the customer fab (W2-088).
- >99% of parts requests are filled within 24 h, worldwide (W2-086).
- Remote support: BRES lets engineers check error logs and diagnostic reports and "see" a machine screen "in certain locations" (W2-043). HoloLens remote experts (W2-044).
- Neither text says China is among the locations.

**Software and licences**
- CustomerNet delivers "downloads of ASML-specific software tools", release bulletins and spare-parts lists (W2-087, W2-126).
- Time-based software licences with bundled support exist (W2-023). The text does not link them to scanner control software. **No evidence of time-limited scanner licences or remote disable** in any opened ASML text.
- Q2 2026: "a lot of the upgrade business is software led" (W2-075).

**Field options and upgrades**
- System Node Enhancement Packages: "any NXT system can be upgraded" (W2-124).
- Field upgrade packages (W2-101).
- IBM growth in 2025-26 is driven by productivity upgrades (W2-056/057).

**Refurbishment and parts supply**
- Refurbished XT/NXT are restored "to an agreed performance baseline" with validated parts (W2-127). Relocation service restores "original performance" (W2-089).
- More than 2,000 service parts are managed for PAS/XT/NXT, through redesign, harvesting, form-fit-function alternatives and last-time buys (W2-065).
- PAS service roadmap guaranteed to at least 2035 (2030 in FY2021). Guarantees for other platforms are "subject to export control limitations" (W2-064, W2-067).

**Automatic vs OEM-run corrections**
- Class (a), automatic in-tool:
  - SpotLess 2 automatic wafer-table cleaning (W2-128).
  - Cymer: calibrations and gas refreshes are automated.
- Class (c), OEM-run:
  - Cymer ArFi service intervals are counter-based: 30 Bp (~7-8 months) before 2017, then 40 Bp. XLR 900ix/1000ix/960ix: "a single touch per year" / ~1 year (W2-112..114).
  - Cymer remote health monitoring and logistics (W2-110/111).
- Implied class (c), wafer stage: the NXT:2150i page says it needs no "regular wafer-table maintenance actions or metrology control updates" (W2-123). That earlier NXTs need them is an inference, with no interval given.

**Risk factors**
- Installed-base revenue may fall because customers self-service, use third parties, or "we may be limited by export control restrictions" (W2-097).
- US-person and US-origin licence requirements "have restricted ... our ability to supply specific products and services" (W2-011, FY2025).

## China-specific statements (chronological)
- **Oct 2022 call (C):**
  - "We can ship most US origin spare parts to most customers in China that are working on mature nodes without the US export license" (W2-069).
  - The installed-base effect at advanced fabs is "relatively small" (W2-070).
- **Apr 2024 Q1 call (C):** "there's nothing that stops us servicing the installed base in China today" (W2-071).
- **AGM, 24 Apr 2024 (C):** "We can service them, but not with U.S. content, with spare parts that come out of the U.S. that are under export control"; "a limited number of systems" (W2-091).
- **Jul 2024 call (C):**
  - ASML still has eyes on the tools.
  - Limits in some fabs are "particularly related to parts being sent either from the United States or from Europe or when it comes to the use of technology. So manuals, et cetera." (W2-072/073)
  - The restricted channels are parts and technology, not ASML field labour.
- **Sep 2024:**
  - ASML's own release covers shipments only (W2-074).
  - The servicing scope comes from the Dutch ministry: Reuters relay (W2-092, C) and the parliamentary answers (W2-140, A).
- **Repair centre:**
  - FY2024 20-F: a planned Beijing Reuse & Repair Center (W2-107).
  - ASML told The Register this is "an upgrade to our existing repair center" (W2-081).
  - FY2025 20-F lists Beijing among current repair centres working with "local suppliers and specialized repair partners" (W2-100).
  - House Select Committee: none of ASML's US licence applications for items to its China repair subsidiaries, SiEn or SwaySure had been approved by BIS (W2-161).
- **From Q3 2024 on**, ASML gives no servicing statements on calls (per R2). The Q3 2026 call (today) was not available.

## Regulatory picture (all grade A texts unless noted)

### What ASML may do for which tools in China today
| tool class | export | servicing |
|---|---|---|
| NXT:2000i and up (DCO ≤1.50 nm) | Dutch licence since 1 Sep 2023 (W2-137). Now EU 3B501.f.1.b: wavelength ≥193 nm, MRF ≤45 nm, DCO ≤1,50 nm. The verifier read this wording in the consolidated Annex I; it fills R3's gap. | see below |
| NXT:1970i/1980i (DCO 1.50-2.40 nm) | Dutch 3B801.f.6 since 7 Sep 2024 (W2-138), kept in the Nov 2025 annex (W2-131/132) | see below |
| Older DUVi (NXT:1965i and below, XT:1900i) | uncontrolled (CTS p.37, secondary) | freely serviceable (CTS p.33, secondary) |

**Servicing of the controlled classes**
- Servicing is controlled as export of specially designed parts, software and technology. Since 7 Sep 2024 that explicitly includes "specifieke reserveonderdelen" for the older controlled types.
- Licences are still issued case by case (W2-140).
- Software for "use" (3D806) and technology "necessary" for "use" (3E806) are controlled (W2-131/132).

**Exemptions and their limits**
- The EU General Technology Note and General Software Note, imported into the Dutch annex (W2-138), exempt the **minimum necessary** technology and object code for installation, operation, maintenance (checking) or repair. The condition is that the goods are uncontrolled or their export was authorised (W2-133, W2-162, Art. 8(3)(f) W2-136).
- "Required" technology is only the part "peculiarly responsible" for controlled performance (W2-134).
- "Use" also covers overhaul and refurbishing, which the exemption omits (W2-135). Those need a licence.
- Throughput kits that raise wafers per hour by ≥1% are licence-controlled (3B801.f.7, W2-141).
- Electronic or oral transmission of technology counts as export, so remote support is in scope (W2-139).

**United States**
- US persons may not service advanced-node fabs (744.6(c)(2)/(c)(3)(i)(C), W2-142). Persons employed by A:5/A:6-headquartered companies such as ASML are excluded (W2-143).
- US-origin parts need licences: ASML statements and risk factors.
- RFF: exported items may not be used to maintain listed SME, including 3B993, at "restricted fabrication facilities" (W2-151). Whether 3B993 covers the 1980i is per CTS and was not verified.
- Red Flags 22-25 require suppliers to stop servicing tools altered for advanced use until the concern is resolved (W2-153).
- No 2025-26 Federal Register rule specific to SME servicing was found (W2-155, C).

**Japan**: the same minimum-necessary logic applies. Object code is allowed. Like-for-like repair returned to the original counterparty is allowed (W2-156..158).

**Net**
- Classes (a) and (b) are untouched by any regime.
- Most class (c) maintenance and repair, and object-code patches, remain legally available to ASML for **authorised** tools.
- Overhaul and refurbishment, performance upgrades, and US-content parts need licences.
- Recalibration to spec is the grey zone. No text or regulator defines "maintenance (checking)".

### What S.4281 would stop (introduced 13 Apr 2026 per congress.gov)
- **"Servicing" covers** "installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance", "whether in-person or remote" (W2-147).
- **So yes:** software updates, remote diagnosis and calibration are all named explicitly.
- **Policy:** "countrywide controls" mean licences "with a policy of denying" for export, reexport, in-country transfer or servicing anywhere in a country of concern (W2-148).
  - The only carve-out is fabs that existed at enactment and are owned outside countries of concern.
  - The bill text has no minimum-necessary or safety exemption. Verifier text search: "safety" is absent, and "minimum" appears only in the equipment-scope clause.
- **Scope:** "covered equipment" includes "all deep ultraviolet immersion photolithography machines" (W2-150).
- **Allies:** they are asked for licence-with-denial for servicing at covered facilities. Failing certification within 150 days (one-time waiver of at most 90 days), the US extends its own controls to servicing of "applicable items" (W2-149).
- **NDAA Sec. 6040 version** (Congressional Record, 14 Jul 2026): the same definition but **"presumption of denial"**, plus a one-time 30-day deferral (W2-160). This is softer, and licences stay possible. Its post-conference status is unknown.
- **Not reached by either text:** class (a) in-tool loops, class (b) fab-run control, and spares already in China.

## Disagreements and cautions
1. **China installed base:** ">1,000" (Sep 2023, holistic portfolio) vs "close to 1,400" (Nov 2023, litho + metrology). Probably definitional.
2. **Year ASML entered China:** 1988 (China Daily) vs 1998 (Yicai).
3. **China share of 2021 revenue:** The Paper 14.5% vs 20-F 14.7%.
4. **System-sales vs total-sales shares of China:** "33%" (2025) and "19%" (Q1 2026) are system-sales shares in ASML and press usage. The 20-F total-sales share is 29.1% (2025).
5. **Reuters, "about 20% of revenue from servicing":** IBM includes field options and upgrades. The 20.4% (2023) is not servicing alone.
6. **MATCH timing:** Bits&Chips reported the bill on 7 Apr 2026, R2 notes give 2 Apr, and congress.gov shows S.4281 introduced 13 Apr. Possibly an announcement or companion bill. Unresolved.
7. **Apr 2024:** "nothing stops us servicing" (17 Apr call) vs "not with U.S. content ... limited number of systems" (24 Apr AGM). Consistent in substance, with different scope.
8. **The 95% "still in use" figure** depends on ASML's 33% assumption for unserviced tools (W2-009/061/063).
9. **Office counts:** 14 (2022), 16 cities (2023), 16 (2025), and "17 office buildings" (2026). The units differ.
10. **Cymer "100% light source coverage of ArF immersion systems"** is undated (~2019) and its meaning is ambiguous (W2-109).
11. **Authorised-export condition for NXT:2050i/2100i in China:** imported 2021-23. Shipments before 1 Sep 2023 needed no Dutch licence (no licence requirement then). Whether such tools count as "authorised" or "not controlled" under the GTN exemption today is not answered by any text. This matters for which of the ~28 NXT:2050i/2100i (CTS) ASML can legally keep servicing.

## Gap list for round 2
1. **China IBM revenue.**
   - Verify ASML's China share of 2023-2025 *system* sales from Q4 releases or 20-F text.
   - Rebuild the CTS €1.44bn (2025) estimate as a 2023-2025 series, with a range.
   - Look for any ASML split of service vs field options (Capital Markets Day Nov 2024 slides).
2. **Earnings-call Q&A after Q2 2025:** Q3 2025, Q1 2026 (first call after S.4281), and Q3 2026 (14 Oct 2026). Look for MATCH and servicing statements. Also ASML AGM 2025/2026 Q&A.
3. **Dutch practice.**
   - Kamerbrieven 2025-2026 on servicing licences.
   - Any count of service licences granted or denied.
   - Whether the Wet strategische diensten (now a legal basis of the Regeling, W2-141) creates a licence duty for services performed by ASML staff in China.
   - Whether technology already in China (ASML China subsidiary) counts as "export".
4. **Legal status of pre-Sep-2023 NXT:2000i+ exports** under the GTN "authorised" condition (disagreement 11). Ask a Dutch export-control lawyer, or look for ministry guidance.
5. **Meaning of "maintenance (checking)"** for recalibration and reference-wafer requalification. Look for EU, Dutch or Japanese guidance and the EU Commission's dual-use FAQ.
6. **BIS:**
   - Open 2025-19001 (Affiliates rule) and 2026-16078 (DPAS directive) for servicing effects.
   - Verify that ECCN 3B993 covers the NXT:1970i/1980i.
   - Find the Hua Hong "is-informed" letters (Reuters 28 Apr 2026).
   - Open BIS guidance on General Prohibition 10.
7. **NDAA Sec. 6040:** conference outcome, and which version (S.4281 or 6040) would govern.
8. **Service contract terms:** share of the China fleet under contract, contract length, uptime guarantees. Not in any filing. Look at customer-side filings (SMIC/Hua Hong prospectuses, A-share annual reports listing ASML service fees) and Chinese tenders (中国国际招标网) for ASML service contracts.
9. **Cymer in China:** current OnPulse coverage, any Beijing/Shanghai light-source service centre, and Cymer China service staff.
10. **Housekeeping:**
    - Remaining three ASML export-control statements (Mar 2023, Oct 2023, Jan 2024) not re-opened by the verifier.
    - Q3 2026 prepared-remarks PDF not read.
    - Filing dates for FY2020/FY2021 20-F rows (W2-067/068) unconfirmed (SEC rate limit).
11. **No source anywhere** gives a measured drift or failure rate for an unserviced immersion scanner. The only ASML number on unserviced tools is the 33% "still active" assumption (W2-061).
