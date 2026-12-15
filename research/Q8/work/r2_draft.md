# R2 draft (revision 2, after A2 objections O1 to O19): the US authority behind the text

Scope: what BIS can reach under the EAR, and what the bill would oblige BIS to add. Read 2026-10-21. Primary texts opened: eCFR as of 2026-10-01 (via the ecfr.gov versioner API in Chrome), Federal Register rule texts and metadata, 50 U.S.C. 4801, 4812, 4817, 4821 and 5 U.S.C. 553 (Cornell LII), and the bill texts in `inputs/`. Claim IDs (Q8-R2-nnn) point to `r2_claims.csv` (quotes verbatim; 056 onward are new). Tags: **[plain text]** the words compel it; **[interpretation]** reasonable reading the words do not compel. Changes from revision 1 are marked **[REV]**; point-by-point answers are in `r2_response.md`.

## 0. Findings in brief
1. In EAR terms servicing is not an export, reexport or in-country transfer. The EAR reaches a foreign servicer through the **items** it uses, through knowledge-based conduct rules (GP10, 764.2(e)), or, for US persons only, through 744.6(c). [plain text] (001, 002, 010, 035, 056)
2. S. 4281 defines servicing by act and licenses it ("countrywide controls" in 3(g)(7); 3(c)(3)(B)) but names no holder of the licence. [plain text] Whether it reaches non-US servicers is **contested** between three readings (section 1.3). **[REV]**
3. The extraterritorial tools exist, but the Japan/Netherlands carve-out is an exclusion from **licence requirements** in 742.4(a)(4)(ii); the items stay subject to the EAR, and 744.23(a)(2)(i) has no such exclusion on its text. **[REV]** [plain text]
4. The allied-origin mandate (c)(3) is "shall" but conditional on a (2)(B) certification and undated; the certification is itself a mandatory act, with only (B)(iv) and "exhausted" as judgments. [plain text] **[REV]**
5. S. 4281 has no ECRA 4821 incorporation clause (the other three texts do), so the APA exemption for MATCH regulations is an interpretation, not plain text. **[REV]** (058 to 061)
6. Executive add-on time in the record: 0 to 124 days to effect, 122 days to compliance for AI Diffusion, about 25 months for one TGL; the bill sets no effective or compliance date. **[REV]**

## 1. (a) Servicing reach

### 1.1 What "servicing" means in EAR terms
- The EAR controls items and four acts on them: export, reexport, in-country transfer, release (734.13 to 734.16, 734.15). Servicing is none of them. [plain text] (010, 011)
- ECRA: the President controls "the export, reexport, and in-country transfer of items ... whether by United States persons or by foreign persons" and "the activities of United States persons, wherever located" for six listed ends, none semiconductors. [plain text] (001) BIS ties its semiconductor US-person notices to those ends by a WMD-application theory ("produce advanced integrated circuits that can be used in the ... 'development,' 'production,' or 'use' of such military items with WMD application"), an untested link. [plain text for the quote; interpretation for its strength] (019, 072) **[REV]**
- "Servicing" is defined in the EAR only inside License Exception RPL ("inspection, testing, calibration or repair, including overhaul and reconditioning"). A string search of 772.1 found no entry (B). (008, 009)
- Act-based rules naming service: 744.6 (US persons; **items not subject to the EAR** only: 015, 016, 063) and GP10 / 764.2(e) ("otherwise service, in whole or in part, any item subject to the EAR ... with knowledge that a violation ... has occurred, is about to occur, or is intended to occur"). [plain text] (035, 056) **[REV]** Revision 1 let 744.6 stand for US-person servicing of all tools; it does not cover US-origin tools, which are EAR items.

### 1.2 Servicer matrix under two frames **[REV: rebuilt]**
Frame 1 = reach under the current EAR. Frame 2 = reach under the EAR as the bill obliges BIS to amend it: unconditional for US-produced covered SME (3(c)(1)(A)); only after a (2)(B) certification for allied-origin items (3(c)(3)). Readings A, B, C are defined in section 1.3.

| Servicer | Frame 1: current EAR | Frame 2: US-produced tool (compelled) | Frame 2: allied-origin tool (after (2)(B)) |
|---|---|---|---|
| US persons: US-organized firms | Yes for foreign-made (non-EAR) SME at advanced-node fabs (744.6(c)(2)(iii), (d)(5): 015, 017). For US-origin (EAR) tools: no act rule; parts, software and technology need licences (032, 033, 034) | Yes: servicing licence requirement; carve-out only for exports to pre-existing foreign-owned fabs (038, 074). Any reading | Yes if an "applicable item" and a licence holder is named (A, C); under B via 744.6 only for non-EAR items at advanced-node fabs |
| US persons: natural persons | Exempt if employed by a US/A:5/A:6 firm not majority-owned from D:5 (018); mixed employment not exempt (070); Japan and the Netherlands are A:5 | Only if BIS chooses to drop (d)(4); the bill does not mention it | Same |
| Non-US staff of US firms | No as persons (772.1: 007). Items supplied by the parent are licensed (032 to 034); parent's authorization reached by 744.6(c)(3)(i)(A) for non-EAR items | Yes under A and C (tool is an EAR item, licence binds any servicer); under B only via parent and items | As ASML row |
| Dutch/Japanese staff of ASML/TEL | Only if tool or parts are EAR-subject (FDP nexus or de minimis; not public: D). Then: items (032, 033); 744.23(a)(2)(i) has no Supp. 4 exclusion on its text (032); GP10 needs a violation (035). 742.4(a)(4)(ii)(B) removes the NS licence requirement for Supp. 4 entities (022) but jurisdiction stays (064, 065) | n/a, except US-origin tools they service: A, C yes; B no | A: yes if the licence binds any servicer; C: yes where the tool is EAR-subject (including the ">0%" class, 3(g)(3)(C)); B: items and Entity List only |
| Chinese-national staff of foreign toolmakers' China subsidiaries | As above. Technology reaches them by transmission/release to China (734.14(a)(1); 734.15(a)(2)); deemed reexport applies to a release in a third country (069), not in China (010) **[REV: cite fixed]**. "Use" technology for 3B tools likely not under 3E001 (unverified) | As ASML row | As ASML row |
| Chinese third-party servicers | Not as persons. Reached via EAR-subject parts and software they obtain (734.16 in-country transfer: 010; 744.23(a)(2)(i): 032), Entity List, and GP10 / 764.2(e) after a violation (035, 056) | A, C: yes for EAR tools; B: items and listing | A, C: yes if the tool is EAR-subject; for a tool with no jurisdiction hook, only if BIS "establish[es] jurisdiction" (3(c)(3)(A), (C)) by FDP or zero de minimis (030, 046) |
| Remote servicing, software and firmware updates **[REV: new]** | US-origin software/firmware is subject to the EAR everywhere and not de minimis-eligible; transmission into China needs a licence if listed or if 744.23(a)(2)(i) knowledge applies. Non-US software: no | Yes (A, B, C) for US-origin software | Yes for US-origin software; otherwise as above |
| Servicing using US-origin or FDP-captured parts or software | Yes (012, 032, 034) | Yes | Yes |
| Neither input; EAR-subject tool | GP10 / 764.2(e) only after a violation; otherwise no | A, C: yes (act licence on an EAR item). B: no | A, C: yes |
| Neither input; tool with no EAR hook | No | n/a | No, unless BIS establishes jurisdiction (zero de minimis or FDP) in the (3)(A)/(C) rule; method is BIS's choice and the indirect route reaches only US-origin components. Two readings (046) |

Frame-2 notes: (i) 3(d)(5) requires an annual certification that servicing of any such item in a country of concern "requires a license issued by the United States or an allied supplier country" (062); (ii) the 3(g)(7) carve-out reads "excluding exports where the destination is a fabrication facility that existed ...", so servicing at pre-existing foreign-owned fabs is inside the definition on S. 4281's literal text; SA 6691 carves out servicing as well (038, 074); (iii) the certification test 3(c)(2)(A)(ii) omits servicing (042).

### 1.3 Three readings of whether the bill reaches non-US servicers (kept side by side) **[REV]**
- **Reading A, the bill is the authority [interpretation].** A later, specific statute is not capped by ECRA 4812(a). "establish jurisdiction over" (3(c)(3)(A), (C)); "any item that is or can be made subject to the Export Administration Regulations" (3(g)(3)); servicing is defined as a free-standing act (037) while 3(g)(11) borrows ECRA definitions only for export, reexport and in-country transfer; "servicing" in 3(g)(7) is surplusage if reachable only with an item transfer; 3(d)(5) forces a certification that servicing "requires a license". 4813(a)(16) is weak support ("to carry out this subchapter": 005). (037, 038, 041, 062)
- **Reading B, ECRA limits [interpretation].** 4812(a) controls items, and activities only of US persons for six ends (001); 3(f) preserves ECRA authority and adds none (045); no clause says "any person" or "wherever located"; presumption against extraterritoriality (not opened); a licence requirement with no named holder can be met by item controls plus 744.6, which BIS keeps limited by (d)(4), (d)(5). The earlier "no actor named" point is withdrawn as a stand-alone argument: export licences name no actor either, and "any applicable item" works like "all".
- **Reading C, tool-keyed act licence [interpretation].** The tool is an EAR item wherever it sits (012); GP10 and 764.2(e) already regulate "otherwise service ... any item subject to the EAR" for anyone, with the knowledge-of-violation predicate (035, 056); BIS drops the predicate and adds a licence; 764.2(a) enforces against "any person". Needs 4812(a)(1) read as allowing a licence on an act touching an EAR item, or the bill as authority.
- Cross-text: the House substitute names "section 764.2 or General Prohibition 10" as the route (036); S. 4281 does not. A weak drafting inference; not decisive.

### 1.4 CSET hypothesis 3 (nothing makes BIS cut off servicing by non-US individuals; "all" absent in places)
**Contested; downgraded from "largely supported". [REV]**
- Supported: no sentence names non-US individuals. "All" is absent from 3(c)(1)(A) and (c)(3)(A) to (C), but "any applicable item" in (c)(3)(B) is equally universal. The real gaps: 3(g)(7) "specified items" (undefined; H.R. 8170 and HSUB say "all specified items": 075) and 3(c)(2)(A)(ii) omitting servicing. [plain text]
- Against: Reading A (bill as authority), Reading C (tool-keyed), 3(d)(5). [interpretation]
- Net: the bill compels a servicing licence requirement (US-produced covered SME now; allied-origin after (2)(B)) but not an identified holder. Whether non-US servicers are reached turns on A, B, C; no clause excludes any.

## 2. (b) Extraterritorial controls if allied certification fails

### 2.1 Tools and reach
| Tool | Reach today | China-wide? | Limits |
|---|---|---|---|
| SME FDP 734.9(k) | Foreign-produced 3B001.a.4, c, d, f.1, f.5, f.6, k to n, p.2, p.4, r, 3B002.c that are direct products of 3D992/3E992 US technology/software, or of a plant or major component that is itself such a direct product; destination D:5/Macau, knowledge (021) | Yes by destination | **[REV]** 742.4(a)(4)(ii)(B), (C) exclude the **licence requirement** for items exported by entities located in Supp. 4 countries (Japan, Netherlands listed: 023) unless headquartered/owned from D:5; the item stays subject to the EAR ("BIS retains jurisdiction": 064; "do not require a license": 065); (k) itself has no Supp. 4 text. Factory nexus not public (D) |
| FN5 FDP 734.9(e)(3), 744.11(a)(2)(v) | FN5 entities and D:5 advanced-node facilities (026) | No, facility-based | JP/NL-headquartered exporters: 3B993 only (025) |
| De minimis 734.4 | 25% default for China (029); zero for SME-FDP classes with US ICs (030) and 3B993.f.1 (031) | Partly | 734.4(a)(3) defers where the exporting country lists the item (Japan 2023-07-23, Netherlands 2024-09-09) |
| 744.23 | **[REV]** "Any items subject to the EAR" to advanced-node fabs (032); CCL items for SME production (033). No Supp. 4 exclusion on its text, so an FDP-captured JP/NL tool for an advanced-node fab is licensable under (a)(2)(i) although 742.4(a)(4) requires no licence. BIS practice not found | By end use | Tool must be subject to the EAR; BIS rationale (024) points to ally authority; 744.23 does not reach non-EAR items (063) |
| 744.6(c)(2)(iii) | US persons, non-EAR SME (015) | Yes for the item class | Servicing: advanced-node fabs only (017) |
| Is-informed notices | 734.9(a)(3), 744.23(b), 744.6(c)(1); 4817(b)(1) for emerging-technology items (027, 073) | Named persons | |

Can they reach foreign-made tools and parts countrywide? In form yes for the specified SME classes (destination-based FDP), subject to the product-scope nexus and de minimis, and BIS can delete the Supp. 4 exclusion by rule. For a tool with no US-technology nexus and at most 25% US content, no existing rule captures it; 3(c)(3)(A)'s component route reaches only US-origin components. BIS's "equivalent" test (742.4(a)(4)(ii)(C): "listed on the country's export control list and the country applies the same license review policy") is narrower than the bill's "same practical effect" (R3 to weigh). [plain text; interpretation for nexus]

### 2.2 What the bill compels versus leaves to BIS (S. 4281 sec. 3)
| Step | Compelled? | Date | Gate | Claims |
|---|---|---|---|---|
| (c)(1) US-produced covered SME: countrywide controls (incl. servicing licence); comprehensive end-use on all covered facilities | Yes | 150 d, annually; waiver does not reach it | "Covered" fixed by agency determinations | 039, 044 |
| (c)(2) certification per ally | Yes, a mandatory act "(A) ... or (B)"; certifying (A) when untrue is a false statement | 150 d (+ one 90 d waiver) | (B)(iv) and "exhausted" are judgments; the rest factual | 042, 043, 044 |
| (c)(3) allied extension | Yes, only for countries with a (2)(B) certification | None | (2)(B) findings; method choice | 040, 041 |
| (d)(5) annual certification that servicing is licensed | Yes (report) | Annual | No sanction | 062 |
| (e) termination | No ("may") | | | |

### 2.3 CSET hypothesis 2 **[REV]**
- If a (2)(B) certification is made, (c)(3) is mandatory; extraterritorial in form; "not item by item" is not a term of the bill, and the method may be limited to US-origin components. [plain text / interpretation]
- The certification itself is mandatory, so declining both (A) and (B) breaches a duty; reviewability depends on the APA question (3.3). [interpretation]
- Default structure differs by text: in H.R. 8170 (c)(3) and HSUB (f)(3) the extension runs "Unless the covered agency heads provide the certification" in (A) (the default for any uncertified ally); S. 4281 moved the trigger to a (2)(B) certification; SA 6691 ties allied regulations to the certification date (047, 042).
- Verdict: "wording may not oblige BIS" survives because of (B)(iv), the undated (c)(3) duty and the choice of method, not because of a gap between failed (A) and (B). "Almost certainly have to" is not a statutory compulsion. Whether (B) is the default in fact is empirical (R3).

## 3. (c) Timing

### 3.1 Table (day counts derived by me from FR dates)
| Action | Released | FR pub | Effective | Compliance / delay layers | Release to effect | First enforcement |
|---|---|---|---|---|---|---|
| Oct 2022 IFR, 87 FR 62186 | 2022-10-07 (PI 15:15 UTC) | 2022-10-13 | 2022-10-07 (740.2, 740.10, 742.6, first 744.23 change); 2022-10-12 (744.6); 2022-10-21 (734.9, 744.11, 772.1) | comments to 2023-01-31 | 0 / 5 / 14 d (048) | Not located under these provisions |
| Oct 2023 SME IFR, 88 FR 73424 | 2023-10-17 (brief; PI 10-18) | 2023-10-25 | 2023-11-17 | Instruction 5: 2026-01-01; **TGL for US/A:5/A:6 SME producers valid 2023-11-17 to 2025-12-31 (~25 months)** (067) | 31 d (049) | Not located |
| Dec 2024 IFR, 89 FR 96790 | 2024-12-02 | 2024-12-05 | 2024-12-02 | compliance 12-02 and 12-31 | 0 d; 29 d to compliance (050) | Not located |
| AI Diffusion, 90 FR 4544 (not SME) | 2025-01-13 | 2025-01-15 | 2025-01-13 | **compliance 2025-05-15** (066) | 0 d; 122 d to compliance | n/a |
| VEU revocation, 90 FR 42321 | **2025-08-29 filed 08:45 EDT** (068) | 2025-09-02 | 2025-12-31 | | **124 d** (120 from pub) (051) | n/a |
| Affiliates rule, 90 FR 47201 | n/a | 2025-09-30 | 2025-09-29 | stayed 2025-11-10 to 2026-11-09 | in force 42 d (052) | n/a |
| ECRA 4817 process | enacted 2018-08-13 | ANPRM 2018-11-19 (+98 d) | n/a | no statutory rule date | n/a | n/a |

Enforcement **[REV]**: the AMAT/AMK penalty (bis.gov and media.bis.gov, both dated 2026-02-11 when opened) measures violation-to-penalty, 3 to 5 years, for 2021-22 Entity List conduct; it is not rule-to-first-enforcement. Behaviour changes at the effective date and enforcement trails by years; no action under the three SME rules found (absence unproven). Seagate/Cadence proxies not opened.

### 3.2 CSET hypothesis 4
- Statutory dates (S. 4281): 60 d list (a); 90 d briefing (b)(2); 150 d regulations (c)(1) and certification (c)(2); 180 d report (d); waiver only for the certification (+90 d, Defense and Energy concurrence); none for (c)(3). Other texts: H.R. 8170 150 d + 90 d waiver; HSUB 240 d + 60 d; SA 6691 allied regulations by the certification date, 30-day deferral. [plain text]
- No effective or compliance date in S. 4281. "Issue regulations that ... apply" (3(c)(1)) is not "publish"; SA 6691's 30-day deferral "of the effective date" implies effect on issuance as the drafters' baseline; H.R. 8170 and HSUB say "publish". **Two readings: effect on issuance vs publication with a stated future date.**
- Executive add-on in the record: 0 to 124 d to effect for rule text; up to 122 d to compliance; about 25 months for one TGL class; reversal by stay in 42 d. Central estimate is my inference (C).
- Verdict: supported. The executive can add time; on the publication reading nothing in S. 4281 bounds it; the effect-on-issuance reading narrows it.

### 3.3 APA and ECRA 4821 **[REV, new]**
- 4821(a): "the functions exercised under this subchapter shall not be subject to sections 551, 553 through 559, and 701 through 706 of title 5" (058). H.R. 8170 (g), HSUB (l), SA 6691 (h) each apply 4821 to the Act "in the same manner and to the same extent"; S. 4281 has no such clause (059 to 061).
- Readings: (i) the APA applies to S. 4281 regulations (553 notice, 553(d) 30-day delay, 706(1) review of action "unreasonably delayed", which would reach undated (c)(3) and the certification duty); (ii) the regulations are functions "under this subchapter" because they amend the EAR (4801(4)(B)), so 4821 applies; (iii) in either case BIS may invoke 553(a)(1) ("a military or foreign affairs function") and 553(d)(3) good cause (057). Not resolved; case law not opened.
- Timing effect: under (i) without exceptions, comment and a 30-day delay precede effect; with exceptions or IFRs, little change. 4821(c) advance notice to two committees (no day count) likely applies either way. Q5 `legal_ceiling.csv` assumes (ii); that is interpretation for S. 4281.

## 4. Open points for counsel and the verifier
1. Which of Readings A, B, C governs foreign-person servicing licences.
2. Whether ASML and TEL factories meet the FDP "direct product of a plant or major component" test (D).
3. Whether BIS applies 744.23(a)(2)(i) to JP/NL FDP-captured tools despite 742.4(a)(4)(ii) (no practice found).
4. Whether "use" technology for 3B001/3B993 is controlled (likely not under 3E001; unverified).
5. "specified items" in 3(g)(7) (undefined); carve-out limited to exports.
6. "issue regulations" meaning; APA applicability to S. 4281 regulations.
7. Whether 3(c)(2)(A)(ii)'s omission of servicing is deliberate (R1).
8. Gaps: Oct 2023 announcement date from the brief; Korea/Taiwan A:5/A:6 status unopened; no press timeline; effect of 3(d)(5).

## 5. Sources opened
eCFR 15 CFR 734.3, 734.4, 734.9, 734.13 to 734.16, 736.2, 740.2, 740.10, 742.4, 744.6, 744.11, 744.23, 764.2, 772.1, Supp. 1 to part 740; FR 87 FR 62186, 88 FR 73424, 88 FR 73458, 89 FR 96790, 90 FR 4544, 90 FR 42321 (and PI record), 90 FR 47201, 90 FR 50857, 83 FR 58201; 50 U.S.C. 4801, 4812, 4817, 4821; 5 U.S.C. 553; BIS AMAT releases; bill texts in `inputs/`.
