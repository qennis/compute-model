# ASML's China service footprint (workstreams 2 and 3)

As of 14 Oct 2026. Sources: accepted/corrected rows of `claims.csv`; each number carries `[grade claim_ids]`. Headcounts are ASML "over/more than" statements: floors, rounded to about ±100.

## 1. Summary

- ASML has 2,000+ staff in mainland China [A W2-059], up from under 500 in 2017 [C W3-066]. About half are customer service engineers (CSEs): 1,000+ in Nov 2025 [C W3-068].
- Service runs in three tiers: local site branches, a national install/upgrade (UIR) organisation, and a Shanghai/Shenzhen DUV escalation tier [A W3-005, W3-017, W3-051].
- **Locally hired share of the service workforce: 0.90-0.98, central 0.95, grade D.** No trend is measured.
- China installed-base-management (IBM) revenue (service plus field options and upgrades), derived: EUR 0.76bn (2022), 0.89bn (2023), 1.27bn (2024), 1.44bn (2025) [C W2-189, W2-165, W2-164].
- No Chinese third party is verifiably servicing NXT immersion scanners.

## 2. Headcount, split, organisation

| Date | Staff, mainland China | Other stated | Claims | Grade |
|---|---|---|---|---|
| 2017 | <500 | | W3-066 | C (the <500 half; the 1,600 half is A, W3-108) |
| Oct 2020 / 2021 | >1,000 | 12 cities | W3-105, W3-106 | A |
| Jun 2022 / Dec 2022 | >1,400 / >1,500 | 14 / 15 offices; volunteer engineers resident at Huali and SMIC (Jun) | W3-064, W3-062 (C); W3-107 (A) | C; A |
| Sep 2023 | >1,600 | 16 cities; CSEs 800+ (ASML said it twice: one source) | W3-108; W3-066, W3-067 | A; C |
| May 2024 | 1,700+ | CSEs >50%; development ~400 | W3-100, W3-101 | C |
| Dec 2024 | >1,800 | | W3-109 (W3-098 repeats it) | A |
| Mar 2025 | 1,900 | 16 offices, 12 warehouses, 3 development, 1 training, 1 repair centre | W3-069, W3-016 | A |
| Nov-Dec 2025 | >2,000 | 17 cities; CSEs 1,000+; development >400 | W3-110; W3-068, W3-099 | A; C |
| Oct 2026 | 2,000+ | 17 office buildings (a different unit from the 17 cities above) | W2-059 | A |

Dates come from dated Wayback snapshots; live campus pages were later edited. Repeats of one ASML statement are one source (C). No change since Nov 2025 is detectable: both figures are "2,000+" floors.

**Growth.** At least 21%/yr in 2017-23 [C W3-092]; net roughly +100 to +200/yr in 2023-25, from rounded floors [C W3-103, W3-092]; nothing detectable since Nov 2025. Gross hiring was 200+ in 2023 [C W3-104], with ~300 planned for 2026 in CSE, technical-support and installation roles [C W3-070, W2-119]. Attrition is not identifiable [D W3-092].

**Functional split.** CSEs are about half of staff throughout: 800+ (2023), >850 (2024), 1,000+ (2025), each a floor over a floor [C W3-067, W3-101, W3-068]. Development (computational lithography in Shenzhen and Wuhan, e-beam metrology in Beijing) is ~400 and flat [C W3-099, W3-101; two ASML statements, one source]. The remaining ~600 ±200 [D, derived] is sales, supply chain, repair, training, corporate and any TSE/UIR staff outside the CSE count; no statement splits CSE / UIR / TSE / applications. **ASML service people in China: 1,000-1,500, central ~1,200 [D W3-093].** The high end adds up to ~300 TSE/UIR/applications staff plus ~100 growth; the centre is a judgement. (WS3 round-2 notes cite a 1,400 ceiling; the claim row keeps 1,500.) ASML-wide there are ~10,000 customer-support employees [A W2-007], so China CSEs are at least 10% of that group [C, derived].

**Organisation.**
- *Local site branches* (17 cities [A W3-110]): CSEs/FSEs install, maintain and repair, spend >50% of their time in the cleanroom, and hand harder problems to a 2nd line [A W3-025, W3-017]. The team is said to resolve 95% of problems locally (journalist's wording) [C W2-117].
- *Regional Technical Support* (Shanghai, Shenzhen): takes DUV escalations "from Local sited CS branches over the country", largely by remote data analysis. It prefers a Master's and 4-15 years' experience [A W3-005, W3-017, W3-016].
- *National UIR organisation* (upgrade, install, relocation, swaps): nine live postings [A W3-006].
- *Facilities*: a DUV training centre in Shanghai [A W3-022]; a repair centre in Beijing [A W2-100]; 12 warehouses (Mar 2025) [A W3-016]. No source says whether escalations go beyond China [A W3-017 note].

## 3. Postings snapshot (asml.com, 14 Oct 2026)

63 live China postings [A W3-001]; **25 are core scanner and light-source service** [C W3-002], excluding one HMI e-beam posting. The other 38 are applications/FAE 13, repair and assembly 4, other CS-organisation 7, R&D/software 4, non-service 10 (tally from `r1_postings.csv`).

| City | UIR | CSE/FSE | TSE | Cymer | Core | Fab cluster (inference; ASML names no customers) |
|---|---|---|---|---|---|---|
| Shanghai | 1 | 2 | 1 | 1 | 5 | Zhangjiang, Jiading, Lingang; escalation tier |
| Wuxi | 2 | 2 | | | 4 | Hua Hong, SK hynix |
| Hefei | 1 | 3 | | | 4 | CXMT, Nexchip |
| Dalian | 1 | 2 | | | 3 | NAND fab |
| Beijing | 1 | 1 | | | 2 | SMIC Beijing / SMNC; repair centre |
| Shenzhen | | 2 | | | 2 | SMIC Shenzhen, Pengxinxu |
| Wuhan | 1 | 1 | | | 2 | YMTC, XMC |
| Tianjin, Guangzhou, Qingdao | 2 | | 1 | | 3 | |

City counts C W3-003; UIR total A W3-006; HMI reclassification per WS3 verifier. 

**Skills, seniority.** BS in engineering, pneumatics, hydraulics, electronics, semiconductor processes [A W3-025, W3-089]; TSE adds remote diagnosis, UIR hardware install and system recovery [A W3-005, W3-051]. Field roles ask for 0-1 to 4-9 years, some UIR postings up to 10-15 (`r1_postings.csv`, not a claim row); pay is RMB 8-19k a month [C W3-063]. New engineers need 6-12 months of training plus an exam before working on tools [C W3-102].

**Language and nationality.** English is stated in 7 of the 25 core postings (tally of `r1_postings.csv`, not a claim row) and in the 2025 campus notice [A W3-016]. **No posting among the 63 has a nationality, citizenship, hukou or visa term.** Ten carry the US-EAR clause: the role "requires access to controlled technology, as defined in the United States Export Administration Regulations ... Qualified candidates must be legally authorized to access such controlled technology" [A W3-004]. It is a licensing signal, not a nationality bar.

**Volume over time.**
- Campus service (role, city) slots: 2018: 8; 2019: 6; 2020: 2 [A W3-111 to W3-113]; 2021: 6; 2022: 3; 2023: 4; 2024: 13; 2025: 12; 2026: 13 [C W3-015]. These are application slots, not hires; counting conventions differ across the two groups, and 2026 role definitions add TSE, UiR, Cymer and Repair. The 2026 list drops six cities present in 2025 (Shenzhen, Wuhan, Wuxi, Dalian, Tianjin, Guangzhou), cause unknown [W3-015 note].
- 60 of 63 live postings were created after Aug 2025, and 36 are dated Aug-Sep 2026, though `datePosted` may be a refresh date [C W3-028, W3-029]. Each of 24 Liepin pages read states 招1人 (one opening) [C W3-063].
- No China-only posting series exists before 2026 (ASML-wide job URLs: 1,580 in Sep 2022 to 442 in Aug 2025, 681 in Oct 2026 [C W3-027]).

## 4. Locally hired share and trend (derived, grade D)

**Estimate: 0.90-0.98 of the service workforce, central 0.95 [D W3-091].**

Derivation:
1. LinkedIn shows 566 China-located ASML profiles, ~28% of the 2,000+ floor [C W3-071]. It over-represents office and managerial staff (its "Customer Success and Support" facet is 62 versus 1,000+ CSEs).
2. Of the 566, 41 (7.2%) list one of 12 foreign schools, a union that already includes TU/e, Delft and Twente (verifier re-ran it) [C W3-095]; 18 (3.2%) list TU/e, Fontys or Delft [C W3-083]. The two overlap and are not additive; 119 (21%) list nine major Chinese universities [C W3-096]. Only 127 of 22,534 Netherlands-located ASML profiles list those schools, 3-6 with a service keyword, so seconded Chinese field staff are single digits [C W3-097].
3. Foreign-educated is not expatriate: many are Chinese nationals with overseas degrees. Only 30 foreign schools were tested, and expats with no school or a non-China location are invisible. If all 7-8% were expats and LinkedIn were representative, the visible-staff local share would be at least ~0.92. The field force is mostly absent from LinkedIn, so its foreign share is likely lower.
4. Field signals point to local hiring: annual campus recruiting at Chinese universities 2018-2026 [A W3-105 to W3-113; C W3-015]; RMB pay bands, Chinese-language postings [C W3-063]; no nationality terms [A W3-004]; 大专 hiring [C W3-102].

Grade D, because the step from education, language and pay to hire origin is assumed. Any non-local capability in the Netherlands/Taiwan back office is unmeasured.

**Trend: not measured.** Every recorded hiring channel is local. Campus slots fell from 8 (2018) to 2 (2020), recovered to 13 by 2024 and have been flat since (13, 12, 13), with changing role definitions and a shrinking city list in 2026 [A W3-111 to W3-113; C W3-015]. That is consistent with continued local hiring but shows no localisation trend, and cannot be separated from an unknown expatriate headcount.

## 5. Ex-ASML movement and Chinese third parties

**Ex-ASML staff: no count exists.**
- Reuters (Dec 2025, anonymous sources): former ASML engineers built China's EUV prototype; ASML "cannot control or restrict where former employees work" [C W3-085]. Huawei and SiCarrier are described as hiring ASML veterans [D W3-086, W3-087]; LinkedIn cannot see this flow [D W3-084].
- Postings ask for OEM experience: Xinyidong, 2+ years on Cymer or Gigaphoton sources [C W3-043]; CXMT's parts centre, 5+ years of OEM litho maintenance [C W3-053].
- FT (Dec 2025, via Tom's Hardware): "independent engineers, including former lithography specialists" upgrade NXT tools at "several leading-edge Chinese fabs" with parts "from dismantled tools outside China". No firms, no counts, no corroboration [C W3-061, W4-069].

| Firm | Verifiably does | Does not (as far as verified) | Grade |
|---|---|---|---|
| Xinyidong / BNE, Beijing | Refurbishes, retrofits, installs used litho and track tools; catalogue is Nikon g/i/KrF/ArF, Canon i/KrF, TEL (W3-115). Hires excimer-laser repair FAEs; reverse-engineers discharge chambers (W3-043, W3-044) | Name ASML, Cymer or any immersion scanner | C; D (self-reported scale, W3-114) |
| Dongwei, Henan / Shanghai | Parts, incl. a litho linear motor said to be used in ASML-made ancillaries; one litho refurbish/install posting, brand unnamed (W3-116, W3-048) | Service ASML scanners | D |
| Tanyue / TYRON, Shanghai | Nikon-only stepper remanufacture, repair, own spares (W3-034, W3-118) | Anything ASML | C |
| Jiangsu Fengyue, Wuxi | Advertises refurbishment of Cymer ELS-5000/6000/7000, XLA and (generically) the ArFi-family XLR chambers and optics; spares; diagnostics (W2-187) | Name an XLR model, customers or scanners; capability unverified | C |
| Fab in-house: CXMT, SMIC, Jita, Pengxinxu | Maintenance and fault analysis; CXMT and SMIC modify tools and co-develop parts with domestic suppliers (W3-036 to W3-040, W3-053 to W3-059) | State which scanners they run | C |

Eulitha China (own tools) and TSFC (fab operator) are excluded (W3-041, W3-117; C). **No independent firm advertising NXT immersion service was found.**

## 6. Cymer in China

- One China office, in Shanghai Pudong [A W2-186]; field-service offices including China already appear in the 2012 10-K [A W2-052]. No staff count is published.
- ASML's postings include one light-source role, "Field Service Engineer - Cymer", Shanghai, with the EAR clause [A W3-007, W3-120, W3-049], and the 2026 campus list has one Cymer CSE slot [C W3-015]. The Cymer LinkedIn page shows 28 China profiles of 823, 7 with "field service" [C W3-119]; many list ASML, so the implied 25-70 field staff is D.
- Cymer says it maintains fleets up to 20 years old with remote monitoring [A W2-185, W2-110]. Source service is counter-based: 30 Bp (~7-8 months) before 2017, about a year on the XLR 960ix [A W2-112, W2-114]. Chamber refurbishment is in South Korea [A W4-020], not China.
- Not shown: whether general ASML CSEs do first-line source work.

## 7. ASML China installed-base revenue (derived, grade C)

**Method.** IBM_China = China total net sales (20-F, customer-facility basis, A) minus China ship-to share of net system sales (results-deck pies, A) times net system sales (A). It reproduces CTS's EUR 1.44bn for 2025 [C W2-164].

| Year | China total net sales, EUR m | China share of system sales | China IBM, EUR m (rounding range) | % of ASML IBM | ASML IBM, EUR m | Claims |
|---|---|---|---|---|---|---|
| 2022 | 2,916.0 | 14% | 756 (679-833) | 13.2% | 5,743.1 | W2-189, W2-014, W2-029, W2-188 |
| 2023 | 7,251.8 | 29% | 890 (780-999) | 15.8% | 5,619.9 | W2-189, W2-014, W2-004, W2-188 |
| 2024 | 10,195.1 | 41% | 1,270 (1,161-1,379) | 19.6% | 6,494.2 | W2-165, W2-002, W2-163 |
| 2025 | 9,519.7 | 33% | 1,443 (1,321-1,566) | 17.6% | 8,193.0 | W2-164, W2-001, W2-163 |

**Error.** The ranges cover rounding of the integer share only. The larger error is the mismatch between ship-to location (systems) and customer-facility location (total sales); the verifier reads it as about ±EUR 0.3bn a year. IBM includes upgrades, and ASML calls its 2025-26 growth upgrade-led [A W2-057]; no service-versus-upgrade split exists. China IBM roughly doubled in 2022-25; ASML-wide IBM rose 43%. No 2026 China IBM can be derived, because the "~20%" guidance is a share of total sales [A W2-058].

## 8. Regulatory position

**What ASML may do in China today (Dutch rules).**
- NXT:2000i and above (DCO ≤1.50 nm): Dutch licence since 1 Sep 2023 [A W2-137]. NXT:1970i/1980i (DCO 1.50-2.40 nm): since 7 Sep 2024 [A W2-138, W4-094]. Older immersion tools are uncontrolled (CTS, secondary; WS2 verifier note).
- Servicing is controlled as export of specially designed parts, software and technology. The licence duty does not mean licences stop [A W2-140]; policy is case by case, "not an export ban" [A W4-094].
- The EU technology and software notes exempt the **minimum necessary** technology and object code for installation, operation, maintenance (checking) or repair of goods that are uncontrolled or whose export was authorised [A W2-133, W2-162, W2-136]. "Required" technology is only the part "peculiarly responsible" for controlled performance [A W2-134]. "Use" also covers overhaul and refurbishing, which the exemption omits [A W2-135]. Throughput kits of ≥1% need a licence [A W2-141]; remote transmission counts as export [A W2-139].
- Reading (mine, not in any text; applies to today's Dutch rules, not MATCH, under which servicing faces a policy of denial): most class-(c) maintenance, repair and object-code patches stay available for authorised tools. Overhaul, refurbishment, performance upgrades and US-content parts need licences. Recalibration to spec is a grey zone, since no text defines "maintenance (checking)". Whether NXT:2000i+ tools exported before Sep 2023 count as "authorised" is unanswered.
- US layer: US persons need a licence to service advanced-node fabs [A W2-142], except a US person employed by a company headquartered in the US or Country Group A:5/A:6 (the Netherlands is A:5) and not majority-owned from D:5/Macau [A W2-143]. On its face that exclusion covers US-person ASML staff, which sits uneasily with ASML reportedly telling them to stop China servicing in Oct 2022 (headline-level, not in `claims.csv`); for counsel. US-origin parts need licences [A W2-011]. Of the 2023-24 licence-application data the House Select Committee reviewed that named an ASML China repair subsidiary, SiEn or SwaySure as end user, none had been approved by BIS at the time of review; the Committee adds that this "does not mean ASML has been entirely prevented" from providing repair and maintenance services [A W2-161].
- No count of Dutch service licences granted or denied, or any lapse, was found [A W4-074].

**What S.4281 would stop** (introduced 13 Apr 2026).
- "Servicing" covers installation, calibration, repair, overhauling, refurbishing, diagnosing, updating software or firmware, training and field services, "whether in-person or remote" [A W2-147].
- Countrywide controls with a "policy of denying" export, reexport, in-country transfer or servicing. The only carve-out is fabs that existed at enactment and are owned outside countries of concern [A W2-148]. All DUV immersion machines are covered [A W2-150]. The verifier found no minimum-necessary or safety exemption.
- Allies that do not certify within 150 days (one waiver of up to 90) see the US extend its controls to servicing [A W2-149]. The NDAA Sec. 6040 text (14 Jul 2026) says "presumption of denial" with a 30-day deferral [A W2-160]; its final status is unknown.
- Whether either text reaches in-tool loops (class a), fab-run process control (class b) or spares already in China is not settled by the wording and needs counsel. "In-country transfer" [W2-148] and "process adjustments, troubleshooting, and transfer of industry best practices for maintenance" [W2-147] could reach some of it.

**Dutch government's reading** (12 May, 15 Jun 2026). MATCH "could mean" a licence for maintenance at certain end users, also for machines already delivered, with a "presumption of denial"; the impact depends on implementing rules and exceptions [A W2-177, W2-181]. The cabinet objects to the extraterritoriality [A W2-178], stresses that it is only a proposal [A W2-179], and did not answer the contract-breach question [A W2-181]. "Presumption of denial" is the NDAA wording, not the introduced bill's.

## 9. What ASML management has said

| Date | Statement | Claims | Grade |
|---|---|---|---|
| Oct 2022 call | "We can ship most US origin spare parts to most customers in China that are working on mature nodes without the US export license" | W2-069 | C |
| Apr-Jul 2024 | "nothing that stops us servicing the installed base in China today"; AGM: "We can service them, but not with U.S. content ... a limited number of systems"; Jul: limits relate to parts "from the United States or from Europe or ... the use of technology. So manuals" | W2-071, W2-091, W2-073 | C |
| 23 Apr 2025 AGM (board chair) | Without service, EUV tools would "with high probability" stop working; EUV only | W2-175 | C |
| 22 Apr 2026 AGM (CFO) | Only MATCH mention: "we don't write the rules"; "cannot definitively tell you" whether controls expand | W2-166 | C |
| Q3 2025 to Q3 2026 calls | No MATCH or licence content; Q1 2026 guidance "accommodates potential outcomes of ongoing discussions around export control" | W2-168, W2-172 to W2-174 | C |
| 20-F FY2025 | Support guarantees "subject to export control limitations"; IBM revenue can be lost to self-service or third parties; ASML assumes 33% of tools it no longer services stay active | W2-064, W2-097, W2-061 | A |

Third-party transcripts are C. No China-servicing statement by ASML was found after Jul 2024.

## 10. Unknowns

1. A measured local share. This needs mainland social-insurance headcounts (参保人数 via 企查查/天眼查), blocked from non-mainland IPs.
2. The CSE / UIR / TSE / applications split, and the share of incidents escalated outside China.
3. Hires and attrition per year; any pre-2026 posting series.
4. The service-versus-upgrade split of China IBM, contract coverage, and the ship-to versus facility basis error.
5. Dutch service-licence counts or lapses; the meaning of "maintenance (checking)"; the "authorised" status of pre-Sep-2023 NXT:2000i+ exports; the NDAA Sec. 6040 outcome.
6. Whether any Chinese firm services NXT immersion tools (the FT story is uncorroborated); Cymer China field headcount and who does first-line source work.
7. Any measured drift rate for an unserviced scanner; ASML's only figure is a 33% "still active" assumption [A W2-061].
