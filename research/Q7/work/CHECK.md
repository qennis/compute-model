# Q7 independent check (CHECK.md)

Scope: SUMMARY.md, model_handoff.md, process_flow.md, tools_by_fab_step.csv, capacity.csv, reach_matrix.csv, domestic_substitutes.csv, interview_questions.md, against claims.csv (394 rows), Q7_PROMPT.md rules. Arithmetic re-run in python on the device (customs re-pulled from trade_data/clean/comtrade_tl.csv). Ten A-grade claims re-opened in Chrome (section E). Findings are ordered most serious first. Severity: H = changes a model row, a headline conclusion or a stated fact; M = overstatement or missing caveat; L = wording, citation or labelling.

## A. Findings

### H1. Current-law reach of non-TSV back-end tools is stated as "none" when the record says "ambiguous / yes via other hooks"
- Files / places: SUMMARY "Controls in force" and the "Against" list ("Today's rules control almost no back-end tool"); SUMMARY legal point 3 ("reached only after the ally trigger... the gap is timing and enforcement, not legal scope"); model_handoff §0.2 ("nothing controls back-end tools other than TSV etch... any 'current controls' scenario should leave hbm_bond and hbm_thin uncut"); interview Q5.
- Record: Q7-B-053 verifier note: "For Korean TC bonders the live current-law channels are 734.4(a)(9)/734.9(e)(3) at FN5 entities and 744.23 at advanced-node facilities." Q7-B-042 and B-043: the FDP and the zero-de-minimis rule cover 3B991 and other 3B items (a 3B991 thinner or bonder that is a direct product of US technology, or contains a US-origin Cat 3/4/5 IC) when destined to FN5 entities (XMC, SwaySure) or to a China-HQ advanced-node facility. Q7-B-039 and B-040 say so for thinning and bonders by name. Q7-B-045: 744.23(a)(2)(i) licenses ANY EAR-subject item for an advanced-node facility. Q7-B-061: US persons need a licence to service even non-EAR tools (its own example is a Korean bonder). reach_matrix.csv rates current_US "yes" for K&S bonders (row 100), KLA/Onto metrology (132), AMAT/Lam deposition and ECP (28, 44), and "ambiguous" for DISCO/Accretech (68, 116), Hanmi/Hanwha/SEMES (84), ASMPT (92), Besi (108), TEL (36). I re-fetched 734.9(e)(3)(i): product scope includes 3B991 (except b.2.a-b), 3B992, 3B993, 3B994 (Section E, check 4).
- Problem: SUMMARY and handoff collapse "AT-only on the CCL" into "not controlled". The XMC/SwaySure consortium, which is what the brief targets, is exactly the FN5 case. The handoff's own §7 (pre_cut.US 0.3-1.0, 744.6 at HBM lines) contradicts §0.2.
- Fix: replace with "no parameter-based CCL control apart from TSV etch/reveal; bonders, thinners, CMP, dicing and metrology are reachable today through FN5/advanced-node FDP, de minimis and 744.23/744.6 hooks, label ambiguous (C)". Do not tell the model to leave hbm_bond/hbm_thin uncut without that caveat; add an FN5 (XMC, SwaySure) sub-case. Fix reach_matrix/handoff to one story.

### H2. "Korean bonder imports were not capped in 2025" is a non sequitur built on an upper bound
- Files: SUMMARY "Against"; model_handoff §0.3 and §4 (headroom "For >= 1"); process_flow §3 (bonding row); capacity.csv row "Korean-origin TC-bonder-class imports" (notes: "even 30 imported bonders/yr support ~30k wpm... not a physical cap").
- Record: Q7-A-091 is a derived UPPER bound (40-190 units; 68-136 at the $1-2m mid-bracket) that assumes all Korean-origin 84864029 value is bonders; the verifier called the 40 floor "weak". Q7-A-025: 251 Korean-origin customs units on a mixed line, average US$0.54m/unit. Nothing in either claim concerns whether imports were limited. Q7-A-042 (Hana) reports a 2025 Hanmi export-halt "issue"; capacity.csv itself lists a halt rumour (Q7-A-080, D).
- Problem: an upper bound cannot show that imports were sufficient; it also cannot show absence of a cap. The "30 imported bonders" arithmetic needs a lower bound that the record does not have.
- Also: "fewer than 136" (SUMMARY, handoff §8, interview Q4, tools row 24) is the 68-136 mid-bracket top. The claim's own bracket tops at 190. Quote 40-190, with "< 251 customs units".
- Fix: delete the "not capped" sentences, or restate as "imports of at most 40-190 TCB-equivalents; whether that met demand is unknown".

### H3. The Hanmi example (confirmed) and its relatives
- SUMMARY "Against": "Hanmi delivered to Chinese memory makers". Record: Q7-A-032 and Q7-C-090: "multiple" (>=2) TC bonders to ONE unnamed Chinese company (Seoul Economic Daily calls it a memory chip company), 2024; customer still testing, no 2025 reorder; "not large-scale". Q7-A-090: CXMT attribution disputed (grade C): SemiAnalysis via Ajunews versus Hanmi's "CXMT is not a customer".
- Additional slips in the same area: (a) SUMMARY C bullet says "SemiAnalysis, relayed by Ajunews, says..." but the verifier could not open the SemiAnalysis paywalled section; the free section has NO Hanmi statement (Q7-A-090 notes). (b) Hanmi's denial is from The Bell, 2025-06-23 (body paywalled), a year BEFORE the SemiAnalysis claim, so it is not a response to it. (c) Delivery (2024), still testing, and no installation on an HBM line are not "delivered... [and so Chinese supply is not constrained]". (d) The same single-company story appears as Q7-A-032 / Q7-C-090 / Q7-A-090 / B-117 / B-126 / C-130 / C-131 (one story).
- Fix: "Hanmi reportedly delivered 2+ TC bonders to one unnamed Chinese memory-chip firm in 2024 (testing; no reorder; CXMT attribution disputed)". Move it from "Against" to a neutral line.

### H4. "Every identified line is foreign-tooled: 76% foreign brand by planned value at Tongfu" (SUMMARY "For")
- Record: Q7-A-086/087/089: the 76% is the planned equipment of FOUR 2026 Tongfu placement projects (memory packaging, automotive, wafer-level, HPC/comms); "not HBM-specific: no project or tool in the reply is HBM/TSV" (Q7-A-086). It is a share of an implied total that includes 6.08% with no country; foreign share of the allocated 93.92% is 80.9% (I recomputed: 239,710.86 / 296,455.48). SUMMARY itself says the Tongfu Nantong HBM table has "no vendor or origin column".
- Problem: no identified HBM line has an observed vendor mix. XMC (tool types unstated), SJ Semi (not stacking) and the Pudong plant (no tools) have none either. "Every identified line is foreign-tooled" is unsupported; the brand-country split is a generic-packaging bound (handoff §2 says so, SUMMARY drops it).
- Fix: "Tongfu's planned generic packaging spend is >= 76% foreign brand (four non-HBM projects); no HBM line has an observed vendor mix."

### H5. Ascend price rise used as evidence for a back-end chokepoint
- SUMMARY "For" (Ascend +20-50% on HBM scarcity); handoff §4 headroom "For < 1: HBM scarcity shows in Ascend prices (Q7-A-081)".
- Record Q7-A-081 notes: "says nothing about whether front-end DRAM or the stacking back end binds, so it does not inform hbm.headroom directly". capacity.csv carries the same warning. 20-50% is the 950DT only (950PR ~30%). Reuters' phrase is "worldwide shortage of HBM".
- Fix: drop from "For" or relabel "HBM scarcity, cause unattributed"; remove from the headroom row's evidence.

### H6. Pudong plant: two separate claims merged into "planned... and reported to exist"
- SUMMARY "Against" ("A 30k-wafer Pudong packaging plant was planned for 2026 and is reported to exist (C)"); handoff §4 ("Reuters calls it existing").
- Record: Q7-A-098 (Reuters, anonymous): "existing Shanghai facility focused on HBM packaging"; "no capacity, owner entity or start date", conflicts with the prospectuses unless held outside the issuer. Q7-A-100: plan of 2024-07 via a relay of Bloomberg; 30k wafers/month is "estimated" with unknown origin; RMB 17.1bn is a fixed-asset investment FLOOR, not a cost or spend; "no evidence of completion". Q7-A-103/106: the entity is outside the issuer group; the only link is a shared legal-representative NAME (赵纶), same person not verified.
- Problem: nothing links Reuters' "existing facility" to the 30k Pudong plot. SUMMARY also gives "RMB 17.1bn" without "floor".
- Fix: list as two unlinked items; state "status unknown"; keep the Pudong plant out of the "Against" list or add "unverified link". It changes the 3k-vs-30k comparison (see L-level note on Tongfu 3k below).

### H7. `hbm_bond` KR share 0.4 | 0.6 | 0.85 has no traceable derivation and the record points lower
- model_handoff §2 (also interview Q4; SUMMARY "model consequence"; drives the new KR lever in §3).
- Record: Tongfu's planned Korean brands (Hanmi, Vision Semicon) are 4.09% of planned value, <= 9-18 TCB-equivalents over three years (Q7-A-089; "Hanmi also sells non-TCB tools"). Tongfu's bonder examples are K&S/ASM/Shinkawa with no Hanmi in that row (Q7-A-088). Korean-origin share of China's 84864029 imports: 13.3% by value (my re-run), 18.1% excluding China re-imports, 6.3% / 9.0% by units; line is mixed. The only point for a high KR share is the global Hanmi 71-90% of HBM TC bonders (ASSUMPTIONS.md, not a Q7 claim, and not China).
- Problem: central 0.6 sums to 1.00 with the other centrals, but no step shows how 0.6 was reached. Low 0.4 is 3x the most favourable China datum. This is the row that turns the bill "on" for bonders, so it leans toward "chokepoint".
- Fix: show the derivation or label D; keep the global 71-90% and the China-observed 6-18% side by side; widen low to include ~0.1-0.2.

### H8. Covered-facility roster names sites with no HBM stacking line in the record
- SUMMARY legal point 1 ("any China-HQ HBM stacking line (Tongfu, JCET, XMC, SJ Semi, SwaySure)"); handoff §0.1; reach_matrix "yes" everywhere.
- Record: SJ Semi "has not entered" HBM-type stacking (Q7-A-110; capacity.csv central 0). JCET: AR2025 has zero HBM mentions (Q7-B-124); no claim documents a JCET HBM line. SwaySure: no stacking claim. Tongfu's own FY2025 and H1-2026 reports disclose no HBM line (Q7-A-108, Q7-B-131); only the Nantong EIA does. XMC is a planned wafer-to-wafer retrofit (Q7-A-026, B).
- Also unstated in SUMMARY's "Yes... under all four texts, on their face": Q7-B-020 (HR8170 JV limb has a broken cross-reference; OSAT reach rests on an undefined "at the direction of" or limb A); Q7-B-019 (HouseSub: CXMT-entity limb ambiguous); Q7-B-022 residual risk that a court reads "production" as fab-only; Q7-B-093 (stack-density derivation, C); ACM Shanghai is "ambiguous" in three of four texts (reach_matrix rows 48-51).
- Fix: restrict the roster to "Tongfu Nantong (observed), XMC (planned)" and say others are hypothetical; add the three caveats.

### H9. Countrywide section omits the record's alternative reading and cites a non-claim
- SUMMARY point 4: bonders etc. "reached only through the sufficiency test"; "No back-end function is near 75% domestic today".
- Record: Q7-B-097 (also appended to B-001/005/007/011/012): if "require a licence to any destination" means at least one destination, EVERY EAR-subject back-end tool is a floor item today and escapes the sufficiency test (S4281, HR8170, HouseSub; not SA6691, Q7-B-010). Verifier calls the universal reading "more natural" but "both are textually open"; label stays ambiguous.
- "No function near 75%": no claim_id (the handoff cites "Team C, THREAD"). Q7-B-013 consequence (2): legacy classes (blade dicing, wire bonding, CMP) can clear the volume prong. domestic_substitutes.csv row 8 records Hwatsing CMP "up to 90%+ of CMP purchase quantity at so[me fabs]" (Q7-C-101), and Q7-C-082 has CMP at ~39% of China WFE. Also unmentioned: the 75% is of "all countries of concern" demand, a second prong (customer indifference) applies, and SA6691 anchors "as of enactment".
- Fix: show both readings side by side; replace the unsourced sentence with Q7-C-082/C-101 figures and say CMP may clear the volume prong.

### M10. "Desk research is saturated on every strand" and "394 verified claims"
- SUMMARY line 1. LOG: WebSearch budgets ran out; Naver blocked; Baidu/DDG CAPTCHAs not solved; DART rate-limited. interview_questions §E: consumables "not pursued in round 2". Claims with "not re-opened / batch-accepted / paywalled / DART blocked" in verifier_notes: at least 26 (e.g. Q7-A-075..078, A-084, A-112; B-058, B-126; C-017, C-130 body paywalled). The SemiAnalysis, Bell and Hana-adjacent inputs were never opened in full.
- Fix: "round 2 stopped at tool-budget and access limits; consumables unexamined; N claims accepted on excerpt only".

### M11. Foreign-list wording stronger than the evidence
- SUMMARY: "Korea's Sept 2026 list and the EU/NL lists add nothing for bonders, thinning, CMP, dicing or metrology"; "Korea controls none of these tools today".
- Record: Korean annex text unopened (Q7-B-099, B-104, reach_matrix col "annex text unopened"); BKL list is non-exhaustive ("特히"/"in particular", Q7-B-100); no-bonder reading rests on an HSK row and EU mirror (B-109, C). NL national list 3B802.c includes patterned-wafer defect inspection and overlay metrology (Q7-B-057), so "metrology" needs "back-end". Member-state lists other than NL not checked (B-101).
- Fix: "no back-end entry found in the sources opened (C)" and name what was not opened.

### M12. Servicing statements in handoff §3 overstate
- "DISCO, TEL, ASMPT, SUSS, Besi and K&S service through their own PRC subsidiaries, non-US persons (Q7-B-121/129/111/116/123/130)". Only DISCO (B-121, 'sales and maintenance') and TEL (B-129, 'some products') state a service role. ASMPT's subsidiaries are trading/manufacture (B-111: "service capacity not stated"); SUSS (B-116): function undescribed; Besi (B-123): service staffing not split; K&S (B-130): Suzhou is "manufacturing, technology and shared support", and K&S is US-incorporated so its own staff may be US persons.
- "Hanmi has no China entity and services by dispatching Korean engineers (Q7-B-110/127)": B-110 says unnamed local partners or flying Korean/Taiwan/Singapore staff; B-127 is a single-source inference from the SK hynix withdrawal.
- Fix: restate per vendor with the claim's own words; mark K&S as US-person.

### M13. hbm.pre_cut.US evidence (handoff §7)
- "Lam, KLA and AMAT 10-Ks say parts and service sales to China's advanced-DRAM facilities are restricted (Q7-B-113..115)". Only KLA (B-114) ties it to advanced-DRAM facilities; Lam (B-113) and AMAT (B-115) are generic ("generic" in AMAT's note). "pre-cut for JP/KR/SG/NL tools: 0, grade B" rests on absence of vendor statements (reading C, not two secondaries).
- Fix: cite only B-114 for the DRAM-specific part; regrade the 0 as C.

### M14. N_W0 derivations: untraced inputs
- model_handoff §1 / tools row 26: high = "6 x 25 = 150" but r = 25 appears nowhere (r = 14.4 at 300 UPH, 43.1 at 100 UPH; 6 x 14.4 = 86, 6 x 43.1 = 259). Low "1 x ~8 = ~10 (rounded up, 5.3 at P10)". Central uses 45% die yield while the two HBM-specific front-end yields in the record are 35% (SemiAnalysis, Q7-A-095) and 30% (Chosun, Q7-A-092): at 35% r = 5.6-8.4 for 400-600 UPH (I recomputed). High W = 6 uses CGSI's 60k for ALL Chinese players (Q7-A-046), mixing scopes; low W = 1 cites Q3-D-023, which is not in claims.csv. Recomputed correct: 7.2-10.8, 14.4, 43.1, 16.7 (Tongfu ratio), 0.83/1.67/3.33 (thin), 96.7/580 (metro).
- Fix: show the r behind each end; quote the 35%/30% sensitivity.

### M15. Handoff §4 headroom row and growth_q
- Share "~2-9% in 2025-26" cites Q7-A-055, whose range is 1.9-20% (14% and 20% are other stories, 8.6% is end-2026 on one path). Rule: conflicts side by side.
- "growth_q keep; central 0.16 is reproduced": params/china_hbm.csv has 0 | 0.12 | 0.22, so the central is 0.12. Either change the central or say it differs. (55/30)^(1/4)-1 = 0.164 and (100/55)^(1/4)-1 = 0.161 reproduce; (30/5)^(1/4)-1 = 0.565 is omitted.
- "Tongfu's sizing suggests bond and thin are sized to need and metrology has slack": nothing in the record shows "need" or "slack" (headroom multipliers are D).

### M16. process_flow.md throughput misattribution
- §3 bonding row: "Flux/reflow or TC-CUF flows run at 1,000-3,500 UPH (Q7-A-115)". Q7-A-115: TC-CUF "UPH >1000"; 1,700-3,500 is NCF with a separate gang tacking process (2017-18 K&S talk, single relay). The 1,000+ figure also sits below the handoff's 400-600 UPH range and is not shown alongside it.

### M17. Tongfu line facts graded A that are partly derived or stale
- SUMMARY: "about 3,000 DRAM wafers a month" graded A. The EIA says 36,000 wafers/yr, 2.0M units; "DRAM wafers" is the verifier's derivation (444-500 dies/wafer; C, Q7-A-001 notes). "In trial production since late 2024": the only status datum is the Nov-2024 report (reposted unchanged 2025-06, Q7-A-105); status in Oct 2026 is unknown. Q7-A-009: the step text is generic (Au/PbSn flip-chip, 0.05 mm underfill gap), so bonding-mode inferences are fragile.
- Omitted: Hana says Tongfu has cooperated with CXMT on HBM since 2024 and SemiAnalysis names Tongfu as a back-end partner (Q7-A-042, A-090 notes); the tension with Tongfu's related-party note (CXMT entities ~RMB 1.5m each) is also unmentioned. SUMMARY uncertainty 2 should cite it.

### M18. "Three prospectus versions" double counts
- Q7-A-101 and Q7-A-102 are the same 372-page 2026-05-27 draft; Q7-A-010 is the 365-page Dec-2025 draft. The third version (final prospectus / 1H26) is Q3 D1-105..109, not in Q7 claims. Say "two Q7-opened drafts plus Q3's check".

### M19. Substitute-readiness wording
- "Hwatsing CMP is a 'baseline tool' on domestic HBM lines": Q7-C-027 (re-opened) reads "部分国内HBM等先进封装工艺产线" = some domestic HBM and other advanced-packaging lines; lines and count unnamed. The table repeats "baseline tool on HBM lines (A)" for the 0.85.
- KingSemi "in volume": quote_en says "starting to ramp gradually" (Q7-C-038); the verifier's stronger p.15 wording ("全面量产") is unnamed-customer; 长鑫 and 华为 do not appear in the filing. SUMMARY's "No filing names CXMT's HBM back end as a buyer" is correct and should sit next to it.
- Hwatsing thinning: SUMMARY gives capacity 72/yr, backlog 39 + >60, but omits the filing's own sentence that delivery capacity "no longer supports" existing orders and the shortfall will widen (verified, Section E). That is a domestic-supply constraint relevant to A_rel and alpha_tool.
- Conflict not shown: PrecixioNext claims the "only domestic TCB in volume" (Q7-C-086; vendor PR, CoWoS/EMIB, C) versus Quick sampling; SUMMARY gives only Quick; handoff §5 cites Q7-C-086 as support for "no domestic TC bonder on any HBM line" though it asserts volume production for non-HBM uses.
- Table row "MR-MUF 0.05" corresponds to domestic_substitutes row 30 (Nextec generic transfer/compression molders); no domestic MR-MUF claim exists. "TC bonders and metrology are the binding groups" while the same table has MR-MUF 0.05 and Test 0.15 below metrology 0.25 (true only among the five modelled groups; say so).

### M20. Internal consistency: s ranges and grade rules
- handoff §5 hbm_thin A_rel_start "s = 3-8%" vs SUMMARY and domestic_substitutes "<= 4-7%": Q7-C-102 values are 4.0% (2025) and 7.4% (Q1-26 annualised) and are UPPER bounds for Hwatsing's whole grinding/dicing line as a share of the China market, not a share at HBM lines.
- Grade B: handoff defines B as "two independent secondaries"; BRIEF.md adds "or one strong secondary". Claims used as B: Q7-A-026 (single aggregator republication of one Hubei filing, 3k wpm and ~16 tools), Q7-C-072 (CSET relaying TechInsights), Q7-C-134 (one Reuters exclusive via Tom's Hardware; base of "45%" count vs value unstated). SUMMARY says "YMTC reached about 45% domestic tools"; the claim says "adoption rate", base unstated.
- Q7-C-107 (6-24+ months first tool, 3-24 repeat) is stated by Piotech for front-end deposition; the claim says "apply to back-end tools with caution". Q7-C-109's CMP ramp (1.05 -> 12.64%) occurred before cut-off pressure and is revenue-based.

### M21. Yield / "not back-end tools" framing (leaning, see C)
- SUMMARY "Against": "The biggest losses are front-end die yield and DRAM-wafer allocation, which are not back-end tools". Q7-A-092: Chosun attributes the shortfall to HBM-grade die acceptance AND TSV and stacking know-how; the brief defines TSV etch, deposition and CMP as the HBM back end; Q7-A-092/095 notes say the front/back definitions are the verifier's reading, and "NOT a statement that the back end is slack". handoff §0.3 repeats without those caveats.

### L22. Arithmetic / logic slips
- handoff §3: ally.leakage.KR central 0.4 "sits between the 0.45 run-off of a ban and the 0.88-0.9 of case-by-case licensing". 0.4 is below both.
- tools_by_fab_step rows 7 and 8: count 0 with status "installed" for steps the EIA text says are performed (dry etch, PECVD, plating). Should read "not listed / >= 0".
- Row 22 cites Q7-A-065 for US$1-2m/TCB price; Q7-A-089 cites A1-022 for the same. Check they are one claim.
- tools row 24 (Korean TCBs < 136 and < 251 units) mixes a value-derived and a unit-count bound.
- capacity.csv uses low/central/high columns for different DATES (hbm_share_of_dram 0.019 / 0.086 / 0.131 = end-2025/26/27; dram_total; CN_ALL 60k-127k). A reader will take these as ranges.

### L23. Citation and scope slips
- handoff §0.2 "3B001.c.3/c.4 (Q7-B-035)": B-035 is c.4; c.3 is Q7-B-036.
- handoff §6 `hbm_thin` donor reach: "Grinders are common across packaging: ~500/yr imported on 84861020 (Q7-A-012)". Q7-A-012 corrected that line to boule/wafer-substrate grinding; HBM backgrinders may not be declared there. The share row (§2) carries "mapping C"; the donor row does not.
- handoff §8: "every identified HBM line serves AI customers": Tongfu's customer is not named (Q7-A-001, capacity.csv); XMC unknown.
- handoff "No public evidence on US content in Hanmi, ASMPT, Besi or DISCO tools (Q7-B-069/074/076)": 069 = Hanmi, 074 = SUSS, 076 = Besi; ASMPT is B-087; no DISCO claim is cited. The claims show absence of statement, not absence of content.
- Besi: Tongfu's table puts Besi under Singapore (Q7-A-086 quote); reach_matrix and handoff §3 put Besi in NL/AT; handoff §2 writes "Singapore (Besi/ASM)". Pick one and note Tongfu's classification.
- Q3-D-017 / Q3-D-023 are cited in SUMMARY-adjacent files but are not in claims.csv; LOG says "0 missing" because Q3's verdicts were also searched. Say so in the file header.
- SUMMARY claims "CXMT, Tongfu and JCET are not Entity-Listed" without an id (Q7-B-049, B-050).
- Q7-B-142 / B-119: Hwatsing subsidiaries ARE on the Entity List (as "Hwa Tsing"); the SUMMARY table's CMP row ("furthest along") does not say so (the CSV flag does).

## B. Arithmetic re-run (item 2)
Reproduced exactly: Tongfu 36,000/12/5 = 600 wafers/month per bonder; 400-600 UPH implied (2.88-4.32M attaches per bonder per year at 7,200 h); Q7-A-052 grid (e.g. 575 x 0.45 at 600 / 400 / 300 / 100 UPH = 7.2 / 10.8 / 14.4 / 43.1); Q7-A-085 (16-24, 22-32, 28-42 bonders at 30k wpm); Q7-A-053 (16.7 / 50 / 91.7); Q7-A-091 (39.9 / 135.6 / 189.9 at $3.4m / $1m / $0.714m); Q7-A-089 (128.98/7.15 = $18.0m, 9-18); Tongfu shares (sum 296,455.48; foreign 239,710.86 = 75.95% of the implied 315,617; 6.07% unallocated); thin 0.83 / 1.67 / 3.33 per 10k; metro 96.7 and 580; yields 24.5% and 21%; Hwatsing 72 = 6 x 12, 121.0/3,000 = 4.0%, 369/5,000 = 7.4%; CGSI 58.9bn/2bn = 29, 164.6bn/2bn = 82; YMTC Dec 2022 to Apr 2026 = 3.3 yr; capacity ratios 0.2 / 0.1 / 0.4 and 1.9 / 8.6 / 13.1%; bond-share centrals sum to 1.00. Customs re-pulled: 84864029 total 4,008 u / $1,019.7m, KOR 251 u / $135.6m (13.3%); 84861020 JPN 72.4%; 84861030 JPN 88.9%; 84862041 MYS 39.1% / JPN 30.0% / USA 5.1%. All match the claims. Not reproduced / wrong: ally.leakage "between" statement (L22), N_W0 high 150 (M14), growth_q central (M15).

## C. Leaning (item 4)
Toward "chokepoint": H4 (76% foreign, "every line"), H5 (Ascend price), H7 (KR 0.6), H8 (roster of lines that do not exist in the record), "every foreign tool at HBM lines becomes barred" (SUMMARY "For": the record has ambiguous cases: ACM, China-made ASMPT, the broken HR8170 limb) and "the donor pool is small" (no claim; handoff §6 raises donor reach above B15's 0 | 0.1 | 0.4). Toward "not a chokepoint": H1 ("nothing controls"), H2 (imports not capped), H3 (Hanmi delivered to "makers"), H6 (plant "reported to exist"), "generic placers can serve" Tongfu's line (SUMMARY "Against"; SUMMARY itself later says "unevidenced at HBM"; the Tongfu tools are named 热压键合机 and the mode is a C reading), M21 (yield losses "not back-end tools"), "Thinning: not a capacity bottleneck" (process_flow; Hwatsing says domestic delivery capacity is short). The two lists are roughly balanced in count but several items in each are unsupported, so the net impression depends on which are removed. Neither list says "no prior" is respected: the rule is "don't steer"; fix by removing unsupported items rather than adding balancing ones.

## D. Items checked and found fine
reach_matrix legal columns agree with SUMMARY on TSV etch / deposition as floor items in S4281, SA6691 and HR8170 (HouseSub only 3B001 parameter-met TSV etch, Q7-B-006); all bill rows are grade C as SUMMARY says; domestic_substitutes VA_y1 centrals equal the SUMMARY table (0.85 / 0.7 / 0.6 / 0.5 / 0.4 / 0.3 / 0.3 / 0.25 / 0.15 / 0.1); alpha_tool in handoff §5 equals VA_y4 ranges; interview questions map to the right rows and numbers; claim-count line in SUMMARY matches claims.csv by team and grade (A 45/7/58/5, B 85/7/51/1, C 85/13/37); every Q7 claim_id cited exists.

## E. Spot-check of A-grade claims in Chrome (own tab, closed at end; nothing downloaded, no login)
1. Q7-A-056 accretech.com PG3000RMII: "Enables high throughput (20 WPH @ 25 um)" present. Confirmed.
2. Q7-A-058 acmr.com Ultra ECP 3d: "Up to 3 load ports / 8 plating chambers / 2 cleaning / 2 pre-wet"; no WPH on page. Confirmed.
3. Q7-B-035 eCFR 15 CFR 774 (2026-10-13): 3B001.c.4 text and parameters (>7 um/min, <=2%, >=10:1). Confirmed.
4. Q7-B-045 eCFR 772.1 (2026-10-13): DRAM (i)-(iii) thresholds (0.0026 um2, 0.20 Gb/mm2, >3000 TSVs). Confirmed. Also re-read 734.9(e)(3)(i): product scope includes 3B991 (except b.2.a-b), 3B992-3B994 (basis of H1). 3B991.b.3.b search on the concatenated text returned nothing (string-match miss, not a contradiction; not re-checked further).
5. Q7-B-105 eCFR 734 Supp. 2: "Part 744... should not be used to identify controlled U.S. content" and the NLR sentence. Confirmed.
6. Q7-B-013 / B-017 S4281 govinfo XML: 3(g)(12) 75 percent; customer-indifference text; TSV deposition and etch in the floor list; 3(c)(3)(C). Confirmed; "policy of denying" language present (S4281 only).
7. Q7-B-054 e-Gov 403M50000400049: TSV etch item with the 7 um/min, 2%, 10:1 parameters. Confirmed (JSON text; reveal item not re-read).
8. Q7-C-096 Hwatsing reply (cninfo 1225388764), p.18: 39 units, >60 intent, 6/month = 72/yr, XMC validation, and the sentence that delivery capacity cannot support existing orders. Confirmed (the last is omitted in SUMMARY, M19).
9. Q7-C-027 Hwatsing prospectus (pdf.dfcfw H2_AN202609071829100080), p.29: "部分国内HBM等先进封装工艺产线上作为基准设备". Confirmed; wording is "some... HBM and other advanced packaging lines" (M19).
10. Q7-C-109 Hwatsing 2022 prospectus (cninfo 1213572777), p.4: 1.05% / 6.12% / 12.64%. Confirmed.
Partial: Q7-A-001 tfme.com/news/1380.html: page title, date 2025-01-24 and the attachment name confirmed; the PDF is behind a download control, which I did not use, so the p.5 quote was not re-read (verifier notes say it was via the PDF viewer). Not attempted (paywalled / heavy): SemiAnalysis, The Bell, ChosunBiz, CXMT prospectuses.
