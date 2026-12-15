# Q8 R1 draft: close reading of S. 4281 (MATCH Act), certification, consequences, servicing, timing

Researcher R1. Headline text: S. 4281 as introduced (IS), `inputs/bill_S4281.txt`, re-keyed from govinfo. All section cites are to S. 4281 sec. 3 unless a different text is named. Every reading is tagged **[PT]** (plain text: the words compel it) or **[INT]** (interpretation: a reasonable reading the words do not compel). Quotes are verbatim and are machine-matched against the input files in `r1_claims.csv` (claim IDs in brackets, e.g. [Q8-R1-001]).

**Limits of this draft.**
- I read only the introduced version. I could not open congress.gov (robots block) or govinfo for S. 4281 from this session, so I cannot confirm that no reported or amended S. 4281 text exists. The adversary or verifier should check.
- ECRA definitions (50 USC 4801) and 10 USC 4872(f) were read through WebFetch extractions of Cornell LII, not a raw page. Those claims are graded B and the verifier should re-open them.
- Status (per A1's audit, not independently confirmed by me): govinfo lists one version of S. 4281 only (introduced, referred to Senate Banking); I also have no official as-amended print of the House substitute, and press reports HFAC reported H.R. 8170 44-0 on 22 Apr 2026 without saying whether the substitute was adopted. The verifier should check.
- I do not assess Dutch or Japanese law (R3) or the reach of the EAR (R2). Where a reading turns on those, I say so and stop.

---

## 1. Architecture of sec. 3 in one table

| Subsec. | Obligation | Class | Actor | Date from enactment |
|---|---|---|---|---|
| 3(a) | Review; list of covered SME and covered facilities to committees; Federal Register notice | shall | covered agency heads | 60 days, annually |
| 3(b)(1) | Diplomatic engagement ("immediately", "prioritize") | shall | covered agency heads | day 0 |
| 3(b)(2) | Briefing to committees | shall | covered agency heads | 90 days (once) |
| 3(c)(1) | Regulations: countrywide controls on US-produced covered SME; end-user/end-use restrictions on covered facilities in countries of concern | shall | Commerce, consulting State | 150 days, annually |
| 3(c)(2) | Per-ally certification, limb (A) or limb (B) | shall (choose one) | covered agency heads, jointly | 150 days (+ up to 90 by waiver) |
| 3(c)(3) | Regulations extending controls to the ally's exports/servicing/items | shall, **certification-conditional** | Commerce, consulting State | **none stated** |
| 3(c)(4) | One-time waiver of the certification deadline | may | covered agency heads + DoD and DOE concurrence | up to 90 days |
| 3(d) | Report incl. 3(d)(5) licence-requirement certification | shall | covered agency heads | 180 days, annually |
| 3(e)(1) | Terminate or modify 3(c)(3) controls | may | Commerce, consulting State | none |
| 3(e)(2) | Reimpose after "materially weakened" determination | shall, determination-conditional | Commerce, consulting State | 60 days from the determination |
| 3(f) | ECRA authority not diminished | rule of construction | | |

[PT] for every cell above (quotes in claims Q8-R1-001 to -042).

---

## 2. What must be certified, by whom

### 2.1 Actor and audience
- "the covered agency heads shall jointly certify ... to the appropriate congressional committees" (3)(c)(2) [Q8-R1-001]. [PT]
- "Covered agency heads" = "the Secretary of Commerce, acting through the Under Secretary of Commerce for Industry and Security, and the Secretary of State" (g)(8) [Q8-R1-002]. [PT]
- So the certifier is Commerce (through BIS's Under Secretary) **and** State jointly. It is not BIS alone. The regulation-writer in 3(c)(3) is "the Secretary of Commerce, in consultation with the Secretary of State". The actor changes between the certification and the rule. [PT]
- Recipients: Senate Banking, Senate Foreign Relations, House Foreign Affairs (g)(4) [Q8-R1-003]. [PT]
- The certification has no public-notice requirement. The only Federal Register notice in sec. 3 attaches to the 3(a) list submission (3(a)(2)(B)) [PT]. S. 4281 has no confidentiality clause (contrast HSUB Amdt. 1 new 3(j) and SA 6691 6040(e)).

### 2.2 The certification is a binary choice that must be made per ally
- "for each allied supplier country, the covered agency heads shall jointly certify ... that either-- (A) ... or (B) ..." (c)(2) [Q8-R1-001]. [PT]
- "Allied supplier country" = "any country that-- (A) is not a country of concern; and (B) is engaged in the production of covered semiconductor manufacturing equipment" (g)(2) [Q8-R1-031]. [PT] Not named; the Netherlands and Japan are inferences. [REV after A1 O19] Read literally the definition also includes the United States (not a country of concern; produces covered SME), Korea, Taiwan, Germany, Switzerland, the UK, Israel, Singapore and any other producer of a covered "component" (list illustrative, not verified). Certification of the US itself is absurd and is a drafting artefact; the practical point for the model is a country list longer than NL and JP and a 150-day workload of many certifications.
- [REV after A1 O3] The certification is "joint". If Commerce and State disagree, no joint certification exists: a State objection blocks (B) and so (c)(3); a Commerce objection blocks (A). Neither filed is branch B3. The text does not say the limbs are exclusive; on facts an ally lacking only servicing at covered facilities could fit both (A) (prong (ii) has no servicing) and (B)(i) [INT]. The inter-agency veto is a separate discretion parameter.
- The text offers only (A) or (B). There is no third box ("partially aligned"; "not assessed"). [PT]
- "Except as provided in paragraph (4)" is the only exception to the date. [PT]

### 2.3 Limb (A): the alignment certification, quoted

> "(A) the country has implemented-- (i) countrywide controls, or policies that have the same practical effect, on all semiconductor manufacturing equipment that is subject to the jurisdiction of the allied supplier country; and (ii) licensing requirements, with a policy of denying the license, for the export of all applicable items to any covered facility, or other policies with the same practical effect" (c)(2)(A) [Q8-R1-004][Q8-R1-005]

Observations, each tagged.

1. **Two enumerated subparagraphs joined by "and".** [PT] If either (i) or (ii) is not met, limb (A) cannot be certified on its words. [REV after A1 O1/O26] "Two prongs, not three" counts subparagraphs, not obligations: through (g)(7), (i) imports several licensing duties and (ii) adds a facility-keyed one. A CSET-style decomposition (countrywide / servicing / end-user) is a fair functional description of the same words. I no longer treat the count as a finding against the CSET claim; the one substantive question is item 2.
2. **Servicing is not a stand-alone subparagraph. It enters prong (i) through a definition.** "Countrywide controls" means "licensing requirements, with a policy of denying any such license, for the export, reexport, in-country transfer, or servicing of specified items to any destination within a country of concern" (g)(7) [Q8-R1-012]. [PT] that the list includes servicing and that (i) uses the defined term. [INT, REV after A1 O1] that (i) therefore *requires* servicing controls. Two readings: (a) distributive (each listed act must be licensed), which I think better because a definition satisfied by licensing exports alone would make "servicing" idle in the list and in (c)(1)(A)/(c)(3)(A); (b) disjunctive (an ally has "countrywide controls" if it licenses any one listed act), which the bare "or" permits. The words do not choose. Prong (ii) says only "export".
3. **The text of prong (ii) omits servicing, reexport and in-country transfer** ("for the export of all applicable items to any covered facility"), while the diplomatic ask in (b)(1)(B) includes "the servicing of all applicable items at any covered facility" [Q8-R1-034]. [PT] Whether that gap matters is [INT]: servicing is picked up through (g)(7) in prong (i), but only for "specified items" going "to any destination within a country of concern", and subject to the existing-fab carve-out in 2.3(7).
4. **Prong (i) says "all semiconductor manufacturing equipment", not "covered".** [PT] "Covered semiconductor manufacturing equipment" is the term used in (b)(1)(A), (c)(1)(A), (c)(3)(A) and (d). "Semiconductor manufacturing equipment" is not itself defined. On the literal words an ally would need countrywide controls on all SME, a larger set than the covered list, which the executive narrows by determination ((g)(10)(A)(ii)). [REV after A1 O2] Two readings, not settled. Literal: "all semiconductor manufacturing equipment" means what it says and is a deliberate tightening (S. 4281 shows it can say "covered" elsewhere). Structural: (A) certifies adoption of what (b)(1)(A) asked for ("covered"); (B)(i)-(iii) test failure to secure the (b)(1) controls, so (A) and (B) are meant as complements; the US's own duty in (c)(1)(A) reaches only "covered" SME, so a literal (A)(i) would demand more of allies than of the US; (d)(3) and (d)(5) speak of covered SME; H.R. 8170 and the House substitute say "covered"/"key chokepoint" in this slot. The literal reading is the words; the structural reading is the whole-act fit. Either way it matters: literal "all SME" with a denial policy would reach tools the US itself does not ban. I withdraw "the words favour literal" as a tie-breaker. HR8170 and HSUB say "covered" / "key chokepoint" in the same slot; S. 4281 is the only text with "all semiconductor manufacturing equipment" in the alignment limb.
5. **Prong (ii)'s object is "all applicable items", defined as "any item that is or can be made subject to the Export Administration Regulations"** (g)(3) [Q8-R1-032]. [PT] This is the CSET claim's "any item the US could control". The destination limit is "any covered facility" (g)(9), so it is a facility/end-user-keyed licensing requirement. [REV after A1 O21, O12] Read literally, an ally must deny exports of every such item (including foreign-produced items with more than zero percent US content under (g)(3)(C)) to any covered facility, which (with the location-free definition of covered facility, O12) is satisfiable only by an end-user-based prohibition on all items, not by an item-based licensing list; list-based Dutch or Japanese regimes would map only through the "other policies with the same practical effect" alternative. [INT]
6. **Each prong has an equivalence alternative:** "or policies that have the same practical effect" and "or other policies with the same practical effect". [PT] "Same practical effect" is not defined anywhere in sec. 3(g) (checked (g)(1)-(13)). [PT] No criterion, benchmark, consultation or evidence is prescribed. That the standard gives the certifiers latitude is [INT]; that nothing constrains it is [PT].
7. **Existing-fab carve-out worded for "exports" only. [REV after A1 O7: two readings]** [PT] (g)(7): "excluding exports where the destination is a fabrication facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and the ultimate parent company of which is headquartered, outside of any country of concern" [Q8-R1-013]. The defined list is "export, reexport, in-country transfer, or servicing" but the exclusion names only "exports".
   - *Reading 1 (narrow noun).* [INT] Servicing, reexport and in-country transfer at existing foreign-owned fabs are not excluded and so are inside "countrywide controls". Support: the noun is "exports"; SA 6691 (i)(7) later lists all four acts ("excluding exports, reexports, in-country transfers or servicing") [Q8-R1-085], which at most shows the point was seen as worth fixing (see the method caveat in section 7).
   - *Reading 2 (loose noun).* [INT] "Exports" is shorthand for all four acts. Support (A1): ECRA "export" means shipment "out of the United States" [Q8-R1-046], so a tool shipped from the Netherlands or Japan to a Xi'an fab is a "reexport"; read strictly the carve-out would not cover a single ally-origin shipment, which cannot be intended; the bill already uses "exported from the allied supplier country" loosely in (c)(3)(A). Purpose: a carve-out that allows a tool to be shipped but forbids its repair would be pointless.
   - *My reply to Reading 2.* The strict ECRA meaning is not absurd for the object of (c)(1)(A), US-produced equipment: a shipment from the US to Xi'an is an "export". It is absurd mainly for ally-origin goods under (c)(3)(A). So the loose-noun reading is strongest for (c)(3)(A) and weaker for (c)(1)(A). I keep both readings. The point is parameter-moving (servicing at the largest installed base of non-Chinese-owned fabs in China) and goes to counsel.
8. **Tense: "has implemented".** [PT] The state tested is the ally's law at the certification date. A pledge or a pending bill does not satisfy limb (A) on its words. The waiver (c)(4)(B)(ii) is the text's place for "taking concrete, verifiable steps".
9. **Nothing in the text says how the certifiers decide.** No evidence standard, no consultation with industry, no ally-attestation, no public rationale. [PT]
10. **ECRA's definitions are imported.** "export", "reexport", "in-country transfer" have the meanings in ECRA sec. 1742 (g)(11) [Q8-R1-039]. In ECRA, "export" is a shipment "out of the United States" and "reexport" is "from a foreign country to another foreign country", and "in-country transfer" is "a change in the end-use or end user of the item within the same foreign country" [Q8-R1-046..048] (WebFetch extraction, grade B). Applying those US-law terms to an ally's own licensing regime is awkward. Whether an ally "has implemented ... licensing requirements ... for the export" is judged against the ally's own export concept is [INT]; the words do not say.

### 2.4 Limb (B): the non-alignment certification (four conjunctive findings)

> "(B)(i) the country has not adopted the controls described in subparagraph (A) or (B) of subsection (b)(1); (ii) the covered agency heads have prioritized and exhausted available diplomatic channels; (iii) such channels have failed to secure export controls from the allied supplier country that have the same practical effect as those described in subparagraphs (A) and (B) of subsection (b)(1); and (iv) continued delay would materially undermine the national security of the United States." (c)(2)(B) [Q8-R1-007..010]

- All four are conjunctive ("and" after (iii)). [PT]
- All four are findings the certifiers make about the ally or about their own diplomacy or about national security. None is checkable by anyone outside the executive in the text. [PT]
- **Mismatch between the two limbs.** Limb (A) tests (c)(2)(A)(i)-(ii) (all SME; all applicable items to covered facilities). Limb (B) tests the (b)(1) controls ("covered" SME; export **and servicing** at covered facilities). [PT] The two limbs are not mirror images, so an ally can be (A)-certifiable on one reading and (B)-certifiable on another.
- **Partial adopter gap.** [INT] (B)(i) "has not adopted the controls described in subparagraph (A) or (B)". Reading 1 (logic: not-(A or B)): the ally has adopted neither; then an ally with only some controls fits neither (A) nor (B)(i). Reading 2 (each): the ally has not adopted either one of them; then a partial adopter fits (B)(i). The words do not choose. [REV after A1 O16] Sec. 3(b)(2)(C)(i)-(ii) lists the countries lacking (A)-type and (B)-type controls **separately** [Q8-R1-101], and reading 1 would leave a partial adopter outside both limbs although (c)(2) says the heads "shall" certify one or the other for every ally. Gap-avoidance favours reading 2. I now treat reading 2 as the better-supported interpretation; it is still not compelled by the words.
- (B)(iii) says "as those described in subparagraphs (A) and (B)" jointly. Same two-way ambiguity: failure to secure the combined package vs failure on either.
- (B)(iv) "continued delay would materially undermine the national security" is a finding with no standard. [PT]

### 2.5 The waiver (c)(4)

> "The covered agency heads may jointly grant a one-time waiver to extend the 150-day deadline for certification under paragraph (2) by not more than 90 days, if the covered agency heads, with concurrence from the Secretary of Defense and the Secretary of Energy, jointly-- (A) submit a report ... (B) determine and certify ..." (c)(4) [Q8-R1-019]

- Scope: only "the 150-day deadline for certification under paragraph (2)". [PT] It does not name (c)(1)'s 150-day rule date and does not name (c)(3). Reading it to reach (c)(1) would need [INT] and is against the words.
- Conditions: a report on "justification for why the deadline could not be met" and "interim steps ... to prevent stockpiling"; certification that the extension is "in the national security interest ... despite the risk that countries of concern may take advantage of the delay to further stockpile"; and that the ally's government "is taking concrete, verifiable steps, pursuant to their domestic laws and regulations and as expeditiously as possible, to adopt and implement controls that have the same practical effect as, or are more stringent than, the controls that would otherwise be imposed under paragraph (3)" [Q8-R1-020]. [PT]
- "One-time": single waiver in total, or one per ally? [INT] The text says "a one-time waiver" and (B)(ii) speaks of "the government of the allied supplier country" in the singular, but paragraph (4) is not inside the "for each allied supplier country" clause. HR8170 (d)(1)(B) says "an allied supplier country or countries", which reads as one waiver for several countries; S. 4281 has no such plural. Two readings kept: (a) one waiver covering the whole 150-day deadline for all allies; (b) one per country. Neither compelled.
- Timing of the grant: "extend the 150-day deadline" implies before it lapses. The text does not say so. [INT]
- What happens at day 240? Nothing is stated. The certification is simply due. [PT]
- [REV after A1 O14] (a) The waiver does not extend (c)(1): US-side rules proceed on day 150 while allies may get up to 90 more days; its recital of stockpiling ((c)(4)(A)(ii), (B)(i)) [Q8-R1-100] shows what the delay costs. (b) Under the per-country reading the 240-day outer date is per ally; under the global reading it applies to all; under both, no time is added for an ally the waiver does not cover. (c) "extend the 150-day deadline" supports grant before lapse (a retroactive grant would not "extend" a lapsed date): moderate [INT].

### 2.6 What a CSET-style "three prongs" maps to in these words

| CSET prong | S. 4281 words | Map |
|---|---|---|
| Countrywide controls on the specified items | (c)(2)(A)(i) | direct [PT] |
| Servicing controls on all those items | (g)(7) inside (A)(i): "export, reexport, in-country transfer, or servicing of specified items"; not in (A)(ii) | via definition [PT]; "all" comes from (A)(i) "all semiconductor manufacturing equipment" [INT: "specified items" = the "all SME" of (A)(i)] |
| End-use and end-user controls on any item the US could control | (c)(2)(A)(ii) "licensing requirements, with a policy of denying the license, for the export of all applicable items to any covered facility" with "applicable item" = "any item that is or can be made subject to" the EAR | direct for items [PT]; the term in (A)(ii) is "licensing requirements", not "end-user or end-use controls". That label appears in (c)(1)(B), (c)(3)(C). A destination-keyed licence requirement with denial policy is an end-user control in effect [INT] |

---

## 3. What follows if certification is not made under (A)

The text does not use the word "fail". What follows depends on what the covered agency heads file. Branches:

| Branch | What the text says | Class | Exec-finding dependence | Date |
|---|---|---|---|---|
| **B1. Heads file (B) for the ally** | (c)(3): "For each allied supplier country for which the covered agency heads submitted a certification described in paragraph (2)(B), the Secretary of Commerce, in consultation with the Secretary of State, shall issue regulations that--" [Q8-R1-014] | **shall; certification-conditional** | Triggered by the executive's own (B) filing, which needs four findings (2.4). Scope also turns on "covered" SME (exec determination) | **none** |
| B1(A) content | "establish jurisdiction over and apply countrywide controls, by directly controlling the equipment, indirectly restricting the end-use of essential components of such equipment, or both, to covered semiconductor manufacturing equipment exported from the allied supplier country" [Q8-R1-015] | shall (end fixed; means choice: direct, indirect, or both) | "covered" SME fixed by exec determination (g)(10)(A)(ii), (B)(iii) | none |
| B1(B) content | "require a license for the servicing of any applicable item that is also subject to the jurisdiction of the allied supplier country in any covered facility located in a country of concern and implement a policy of denying the license for such servicing" [Q8-R1-016] | shall | "applicable item" breadth; no "establish jurisdiction" verb | none |
| B1(C) content | "establish jurisdiction over applicable items from the allied supplier country and apply end-user or end-use controls prohibiting the export of such items to any covered facility" [Q8-R1-017] | shall | none beyond "covered facility" definition | none |
| **B2. Heads file (A)** | (c)(3) is not triggered, since no (B) certification was submitted [PT] | n/a | Executive decides (A) is true; "same practical effect" is undefined | n/a |
| **B3. Heads file nothing by day 150** | No consequence stated. (c)(3) is not triggered on its words, since nothing was "submitted" under (2)(B). | none stated | | no remedy [PT] |
| **B4. Waiver granted** | Certification deadline moves up to 90 days | may | needs the report, two certifications, DoD and DOE concurrence | +90 max |
| **B5. Later "same practical effect" action by the ally** | (e)(1): "The Secretary of Commerce, in consultation with the Secretary of State, may terminate or modify any control imposed under subsection (c)(3) ... if the country has established controls, including licensing policies, that have the same practical effect as those described in subsection (b)(1)" [Q8-R1-028] | **may** | executive judges "same practical effect"; no notice-to-Congress duty | none |
| **B6. Ally later weakens** | (e)(2): "If, after terminating or modifying a control ... the covered agency heads determine that the allied supplier country has materially weakened, suspended, or revoked the control ..., the Secretary of Commerce shall ... not later than 60 days after making such determination-- (A) notify ... and (B) reimpose the control under subsection (c)(3)" [Q8-R1-029] | **shall, determination-conditional** | the "determine" step is the executive's, and has no date | 60 days after the determination |
| **B7. Independent of certification** | (c)(1): US-produced covered SME countrywide controls and covered-facility restrictions, 150 days and annually [Q8-R1-021][Q8-R1-022] | shall | scope via exec determinations | 150 days |
| **B8. Annual cert** | (d)(5): certification that exports of covered SME to a country of concern, exports of applicable items to covered facilities, "or servicing of any such item located in a country of concern, requires a license issued by the United States or an allied supplier country, with a policy of denying such license" [Q8-R1-027] | shall (self-certification) | executive attests | 180 days, annually |

### 3.1 What S. 4281 does not provide
All [PT] (absence from the text):
- No date for 3(c)(3) regulations.
- No effective date for any regulation in sec. 3 (see 6).
- No remedy, penalty or default if a date is missed.
- No consequence for filing nothing under (c)(2).
- No penalty or review mechanism for a certification that is wrong.
- No provision for committee disapproval or any other congressional check on a certification.
- No section incorporating ECRA sec. 1762 (contrast HR8170 (g), HSUB (l), SA 6691 (h)). Whether 50 USC 4821(a)'s exemption of "the functions exercised under this subchapter" from APA ss. 551, 553-559, 701-706 reaches MATCH rules written under this Act is [INT]; the rule of construction (f) preserves ECRA authority but does not say the new rules are ECRA rules.
- No sunset. Obligations in (a), (c)(1), (d) recur "annually thereafter" with no end date. HR8170 (h) and HSUB sec. 5 sunset at 5 years.
- [REV after A1 O25] No compliance or penalty clause: HSUB (j) and SA 6691 (f) refer to ECRA section 1760 penalties; S. 4281 is silent. Rules issued under the ECRA authority preserved by 3(f) presumably carry those penalties; the bill does not say so [INT].
- [REV after A1 O22] 3(c)(2) has no "annually thereafter", and 3(e)(2) reimposition applies only "after terminating or modifying a control" [Q8-R1-099]. An ally certified (A) at day 150 that later weakens, or a country that starts producing covered SME later, is not reached by (c)(3) or (e)(2) on their words; the annual (d)(3)/(d)(5) report is a self-certification only. Strong-bill counter: the annual (a) list and (c)(1) rules update the covered list [INT].
- [REV after A1 O23] S. 4281 neither requires public notice of the certification nor imposes a non-publication duty, so whether it becomes public is not fixed by the text.
- [REV after A1 O24] "Licensing requirements, with a policy of denying" sets a review standard; it is not a ban. ECRA 4813(a)(14) lets the Secretary "create, as warranted, exceptions to licensing requirements" [Q8-R1-045] and 3(f) preserves ECRA authority. Reading P: exceptions or case-by-case approvals under a "policy of denying" remain available. Reading Q: a general exceptions power cannot undo a specific statutory mandate. Not settled; carried to the BIS-discretion analysis.
- Under ECRA 4821(c), proposed EAR amendments need advance notice to Senate Banking and House Foreign Affairs with an explanation. The excerpt states no waiting period [Q8-R1-043].

### 3.2 What the text compels, permits and leaves (revised after A1 O4, O5, O15)
A1 is right that "Reading X / Reading Y" mixed two questions: what is legally compelled and what the executive will do. Separated:

**Compelled [PT].** For each allied supplier country, a joint certification of (A) or (B) by day 150 (or 240 with the waiver). If (B) is filed for a country, regulations with the (A)-(C) content "shall" issue.

**Permitted [PT/INT].** The heads may file (A) if they find the ally "has implemented" the prongs, including through the undefined "same practical effect" alternatives [PT: undefined; INT: breadth]. They choose the means in (c)(3)(A) (direct, indirect, or both). They may grant one waiver. After (B), they may later terminate or modify under (e)(1).

**Left unpoliced [PT].** Whether a filed certification is true; what "same practical effect" means; which limb fits a partial adopter; when (c)(3) rules issue and take effect; any consequence of filing nothing.

**One live legal question, how far a filed (A) may stretch; two readings kept side by side:**
- *Broad-equivalence reading (X).* [INT] "Same practical effect" lets (A) be truthfully certified for a regime that denies in practice without matching the statutory form, so a loose regime can lawfully be certified and (c)(3) never triggers.
- *Narrow-equivalence reading (Y).* [INT] "Same practical effect" is measured against the stated controls (licensing with denial for the same items and destinations). An ally lacking those cannot truthfully be certified (A); the duty to file one of the two then leaves (B); and (B) triggers the "shall" in (c)(3). Supports for Y added after A1 O4: (c)(2) is a "shall" with exhaustive options; the waiver machinery presupposes that "the controls that would otherwise be imposed under paragraph (3)" follow a non-alignment outcome ((c)(4)(B)(ii)), and the stockpiling recitals make sense only if (c)(3) follows.
- *Separate from both:* an unperformed "shall" is a breach even where no remedy is stated, and the executive may breach it. That concerns behaviour and review, not what the words permit. S. 4281 has no clause applying ECRA 1762, so whether APA review of a withheld filing or rule is available is [INT] and complicated by 4821(a); the bill provides no plaintiff or cause of action.

**On incentives (A1 O15).** (c)(3) is mandatory in form but reachable only through a self-certified finding that includes "continued delay would materially undermine the national security". In BIS-discretion terms the practical gate is discretionary; in legal terms the "shall" binds once the gate is passed and the filing must be true. I record both and do not equate the mandate with a "may".

---

## 4. Where "all", "any" and "each" appear and do not

Inventory of S. 4281 sec. 3 operative text (full word search of the input; "every" does not occur):

| Provision | Words | Quantifier |
|---|---|---|
| 3(a)(1)-(2) | "identify all covered semiconductor manufacturing equipment and all covered facilities"; "a list of all such equipment" | all |
| 3(b)(1)(B) | "license requirements for the export of all applicable items to any covered facility and the servicing of all applicable items at any covered facility" | all, any; **servicing has "all"** |
| 3(c)(1)(A) | "covered semiconductor manufacturing equipment produced in the United States" | none (the defined term carries the scope) |
| 3(c)(1)(B) | "all covered facilities located in countries of concern" | all |
| 3(c)(2) | "for each allied supplier country" | each |
| 3(c)(2)(A)(i) | "on all semiconductor manufacturing equipment" | all; **no "covered"** |
| 3(c)(2)(A)(ii) | "the export of all applicable items to any covered facility"; **no servicing** | all, any |
| 3(c)(3) | "For each allied supplier country for which" | each |
| 3(c)(3)(A) | "covered semiconductor manufacturing equipment exported from the allied supplier country" | **none** |
| 3(c)(3)(B) | "the servicing of any applicable item ... in any covered facility located in a country of concern" | **any, not "all"**; compare HR8170 (c)(3)(B) "all servicing of any applicable item" |
| 3(c)(3)(C) | "applicable items from the allied supplier country"; "to any covered facility" | any (facility); **none on items** |
| 3(d)(1)-(2) | "a list of all covered ... equipment"; "all entities" | all |
| 3(d)(3) | "on each covered semiconductor manufacturing equipment" | each |
| 3(d)(5) | "export of any covered ... equipment"; "export of any applicable items to any covered facility, or servicing of any such item" | any |
| 3(e)(1) | "any control imposed under subsection (c)(3)" | any |
| 3(g)(7) | "servicing of specified items to any destination within a country of concern" | **no "all" on items** (HR8170 (i)(6): "all specified items") |
| 3(g)(10)(B) | "all semiconductor manufacturing equipment, materials, and software that ..."; "all deep ultraviolet immersion photolithography machines ..."; "all semiconductor manufacturing equipment or components specified in ... 3B993" | all (floor of the definition) |
| 3(g)(13) | "any servicing of equipment or components" | any |

Implications.
1. "All" is present where the diplomatic ask is stated ((b)(1)(B)) and where the cert limb (A) names equipment and items. It is **absent** in the three places that govern the US extension of controls over servicing: (c)(3)(B) ("any"), (g)(7) ("specified items"), and (c)(2)(A)(ii) (no servicing). [PT]
2. [REV after A1 O11, A0.3] The quantifier point is weak and I demote it. "Any" in a mandate is ordinarily read broadly (United States v. Gonzales, 520 U.S. 1, 5 (1997): "the word 'any' has an expansive meaning", confirmed by A1; Ali v. Federal Bureau of Prisons, 552 U.S. 214 (2008), pin cite withdrawn as unconfirmed). Contrary canon omitted from my first draft: Small v. United States, 544 U.S. 385 (2005), where "any court" was held to reach only domestic convictions and "the word 'any' considered alone cannot answer this question" (as reported by A1, who opened it; I have not opened it, grade C). Small also applied the presumption against extraterritoriality to an "any" phrase, which bears on whether "any servicing" reaches foreign servicers abroad (section 5.3). Net: "any" does not settle reach in either direction. The better-grounded limits are the qualifiers, below.
3. The limits on 3(c)(3)(B) are not quantifiers but qualifiers: the item must be "also subject to the jurisdiction of the allied supplier country" and must be "in any covered facility located in a country of concern". Servicing at a facility that is not a covered facility (for example a foreign-owned fab) is outside (c)(3)(B). It may still be inside (c)(3)(A) through (g)(7), subject to the carve-out. [PT]
4. The item scope of (c)(3)(A) and (c)(1)(A) is set by the executive in part. "Covered" SME includes only items for which "the covered agency heads determine no country of concern produces in sufficient volumes and with capabilities comparable to" the market leader (g)(10)(A)(ii) [Q8-R1-035], where "in sufficient volumes" means "volumes sufficient to meet 75 percent of current demand from all countries of concern" (g)(12) [Q8-R1-037]. [PT] [REV after A1 O13] The exception "except any item the covered agency heads determine do not meet the requirements of subparagraph (A)" appears only in (g)(10)(B)(iii) [Q8-R1-036], not in (B)(i) (everything requiring a licence to China at enactment, including "materials, and software") or (B)(ii) (DUV immersion, TSV, cryogenic etch, cobalt deposition) [Q8-R1-097, -098]. [PT] Two readings of what that means: (a) expressio unius plus "at a minimum": floor items (B)(i)-(ii) are covered regardless of the (A)(ii) determination and only 3B993 is narrowable, so executive narrowing is smaller than I first implied; (b) (B) only "includes" what (A) already defines, so (A)(ii) governs every item. The words lean modestly to (a); not compelled. It moves the size of the covered list.
5. "Each" appears only in "for each allied supplier country" (per-country certification and per-country consequence) and in (d)(3). The per-country structure means a failure with one ally does not by the words affect another. [PT]

---

## 5. "Servicing": definition and reach

### 5.1 Definition (g)(13) [Q8-R1-033]
> "The term ``servicing'' means any servicing of equipment or components, whether in-person or remote, including installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance."

- Act-based wording: no nationality, residence or employer qualifier appears in the definition. [PT] [REV after A1 O10] Whether that makes the mandate actor-neutral or leaves actor questions to the EAR (ECRA 4812(a) and the EAR carry actor rules) is [INT].
- Covers "remote" servicing (remote diagnostics, software or firmware updates). [PT]
- "including" makes the list illustrative. "Training", "technical assistance" and "transfer of industry best practices" shade into technology release. [INT]
- The definition circularly uses "servicing". [PT]

### 5.2 Where servicing is operative in S. 4281

| Provision | Servicing wording | Item scope | Place scope | Policy |
|---|---|---|---|---|
| (b)(1)(B) (diplomatic ask) | "the servicing of all applicable items at any covered facility" | all applicable items | covered facilities | "policy of denying such license" |
| (c)(1)(A) via (g)(7) | "servicing of specified items to any destination within a country of concern" | US-produced covered SME | any destination in China etc.; carve-out for existing foreign-owned fabs (worded for "exports") | "policy of denying any such license" |
| (c)(2)(A)(i) via (g)(7) | same, as an ally-law test | "all semiconductor manufacturing equipment" | same | same |
| (c)(2)(A)(ii) | **none** | | | |
| (c)(3)(A) via (g)(7) | same, for covered SME "exported from the allied supplier country" | covered SME exported from ally | any destination in a country of concern (subject to carve-out) | denial |
| (c)(3)(B) | "require a license for the servicing of any applicable item that is also subject to the jurisdiction of the allied supplier country in any covered facility located in a country of concern" | any applicable item also under ally jurisdiction | covered facility in country of concern | "implement a policy of denying the license for such servicing" |
| (d)(5) | "or servicing of any such item located in a country of concern" | "such item" (antecedent ambiguous: covered SME and applicable items) | located in a country of concern | "policy of denying such license"; "license issued by the United States or an allied supplier country" |

[PT] for the wording in each cell. "Specified items" has no definition; reading it as "the items to which the countrywide controls are being applied in that clause" is [INT] but necessary for sense.

### 5.3 Who must be licensed?
- S. 4281 contains no occurrence of "United States person", "foreign person", "citizen", "employee" or "national" used of people. The only hit for "person" is "in-person" in (g)(13); "national" appears only in "national security" and the Inhofe NDAA title. [PT] (word search of the full input, Q8-R1-041).
- The operative verb is "require a license for the servicing". The words attach the licence requirement to the activity and the item, not to a class of servicer. [PT]
- Nothing in the words limits the servicing rule to US persons. Nothing in the words names non-US persons either. [PT]
- What ECRA already provides: 50 USC 4812(a)(1) directs control of "the export, reexport, and in-country transfer of items subject to the jurisdiction of the United States, whether by United States persons or by foreign persons" [Q8-R1-044]. 4812(a)(2) separately controls "the activities of United States persons, wherever located" but only for listed purposes (nuclear explosive devices, missiles, chemical or biological weapons, whole plants for chemical weapons precursors, foreign maritime nuclear projects, foreign military, security or intelligence services) [WebFetch, grade B]. ECRA does not list "servicing" as a controlled act. [PT on text; reach is R2]
- Two readings.
  - **Reading S1 (activity-wide).** [INT] "Require a license for the servicing" binds whoever services a covered item, including non-US individuals employed by foreign toolmakers or Chinese third parties, because the rule is about the act. BIS has to find jurisdictional hooks (items subject to the EAR; releases of technology and software are reexports under ECRA 1742(9)(B); General Prohibition 10 in the House substitute's text) and then the rule reaches them.
  - **Reading S2 (item-hook only).** [INT] The licence requirement operates only through the items already subject to US jurisdiction (parts, software, technology) that servicing uses or releases. In (c)(3)(B), unlike (c)(3)(A) and (c)(3)(C), there is no instruction to "establish jurisdiction over". So a non-US servicer working without any US-controlled item is not made subject to a licence by these words alone.
- The difference in drafting between (c)(3)(A)/(C) ("establish jurisdiction over") and (c)(3)(B) (no such verb) is a modest pointer toward S2 within S. 4281 itself. [REV after A1 O17] Comparisons with H.R. 8170, the House substitute and SA 6691 are scenario contrasts, not evidence of what S. 4281 means (section 7).
- [REV after A1 O9] Added for S1: (i) the servicing definition lists technology-release acts ("updating software or firmware, training, ... technical assistance, process adjustments, ... transfer of industry best practices for maintenance"), and ECRA 1742(9)(B) makes release of technology or source code to a foreign person outside the US a reexport, so some servicing is already a controlled reexport; (ii) "applicable item" includes "a foreign-produced item with more than zero percent de minimis United States-origin content" ((g)(3)(C)); whether that departs from current EAR de minimis thresholds is R2's question and I do not assert it. Added for S2: the presumption against extraterritoriality and Small (section 4, item 2); ECRA 4812(a)(2) limits activity-based control of persons to US persons and six listed purposes.
- The reach question (which servicers BIS can lawfully bind, and through what) is R2's.

### 5.4 Items and facilities
- "Applicable item" (g)(3) [Q8-R1-032]: "any item that is or can be made subject to the Export Administration Regulations, including-- (A) a United States-origin item; (B) a foreign-produced item that is the direct product of ..., (C) a foreign-produced item with more than zero percent de minimis United States-origin content; and (D) ...". "Or can be made" invites rulemaking that expands jurisdiction. [PT]
- The licensing requirement in (c)(3)(B) applies only in a "covered facility located in a country of concern" (g)(9). Servicing at non-covered facilities falls to the countrywide controls route ((c)(3)(A) via (g)(7)). [PT]
- "Policy of denying": S. 4281 uses "policy of denying"; SA 6691 uses "presumption of denial". [PT] [REV after A1 O24] That the former is stricter and non-rebuttable is [INT]; both are review policies, not bans.

### 5.5 "also subject to the jurisdiction of the allied supplier country" in (c)(3)(B) [new, after A1 O8]
Text: "require a license for the servicing of any applicable item that is also subject to the jurisdiction of the allied supplier country in any covered facility located in a country of concern" [Q8-R1-016].
- *Reading J1 (ally-law reach).* [INT] "Subject to the jurisdiction of" the ally means within the reach of the ally's own export-control law. The same phrase is used for the ally's own law in (b)(1)(A) and (c)(2)(A)(i) ("equipment that is subject to the jurisdiction of the allied supplier country"). If ally controls attach at export from the ally's territory, an installed tool in China may no longer be "subject to" ally jurisdiction, and (c)(3)(B) would reach few items (for example ally-origin parts or software still being supplied). Whether Dutch or Japanese law follows items abroad is R3's question.
- *Reading J2 (origin or nationality based).* [INT] Parallel to how the EAR treats US-origin items wherever located; (c)(3)(B) then reaches installed ally-origin tools.
- *Which the words favour.* Weakly J1: the phrase is used elsewhere in the section for the ally's own regime, and "also" adds ally jurisdiction to the US jurisdiction already built into "applicable item". The words do not compel it and J2 remains open. Parameter-moving: it sets how much of (c)(3)(B) is non-empty.
- *Limit on the effect.* (c)(3)(B) is not the only servicing route. (c)(3)(A), read with (g)(7), applies countrywide controls including servicing to covered SME "exported from the allied supplier country" to any destination in a country of concern, with no "also subject" qualifier, subject to the carve-out (section 2.3, item 7) and the "specified items" and distributive-"or" points. The qualifier narrows one route, not both.

---

## 6. Dates, deadlines and waivers

### 6.1 Calendar (days from enactment)
| Day | Event | Source |
|---|---|---|
| 0 | Engage allies "immediately" | 3(b)(1) |
| 60 | Review and list to committees; Federal Register notice; annually | 3(a) |
| 90 | Briefing to committees (once) | 3(b)(2) |
| 150 | US-side regulations 3(c)(1) (annually thereafter); per-ally certifications 3(c)(2) | 3(c)(1), (2) |
| 180 | First report incl. (d)(5) certification; annually | 3(d) |
| up to 240 | Certification deadline if the one-time waiver is used | 3(c)(4) |
| none | 3(c)(3) allied-item regulations | |
| 60 days after the executive's "materially weakened" determination | reimposition | 3(e)(2) |

[PT] for every date and for the absence of a date.

### 6.2 Do the dates fix an effective date?
- The dates are deadlines to **issue** regulations or to **submit** certifications. The words say "shall issue regulations that-- (A) apply countrywide controls" within 150 days (c)(1). They do not say when the controls must take effect. [PT]
- A reading that issuance on day 150 with a later effective date or a phase-in satisfies the text: [INT]. A reading that the controls must bite by day 150: [INT]. The words do not say.
- [REV after A1 O6, O17] SA 6691 (14 Jul 2026) provides a separate 30-day deferral of "the effective date of the regulations" (c)(2)(B). It post-dates S. 4281 (13 Apr 2026), so it is not evidence of what S. 4281's drafters chose; it is a contrast showing that one vehicle distinguishes issuance from effect. Two readings of S. 4281 stay open: regulations bite when issued unless a stated effective date says otherwise (SA 6691's deferral power presupposes this), or BIS's ordinary practice of stated effective dates and phase-ins applies (R2). The text does not choose.
- No remedy exists for a missed date in any sec. 3 provision. [PT]
- 50 USC 4821(c) advance notice to committees applies to EAR amendments; no waiting period in the excerpt. [PT]
- "Annually thereafter" attaches to (a), (c)(1), (d). It does **not** attach to (c)(2). [PT] The certification is a one-time act at day 150 (or 240). Later changes run through (e). Whether "annually" means each anniversary of day 150 or each year after enactment is [INT].

### 6.3 Waiver room and who can add time
1. **Textual:** one waiver, up to 90 days, certification deadline only, with two reports/certifications and DoD and DOE concurrence. [PT]
2. **By omission:** no date for (c)(3); no effective date anywhere in sec. 3. [PT]
3. **By definition:** the covered list and the facilities list are executive determinations updated annually; the first list is due at day 60 and the 150-day rules rest on it. [PT]
4. **Not in the text:** nothing authorizes the executive to extend the 150-day rule date in (c)(1). The waiver does not name it. [PT]
- Does the executive add time on top of statutory dates? **Yes, in a bounded way (90 days, certification) and an unbounded way (no date on (c)(3), no effective date).**

---

### 6.4 Is "no date" on (c)(3) unbounded? (added after A1 O5)
- *Plain text.* No date. [PT]
- *Prompt-issuance reading.* [INT] (a) "for which the covered agency heads submitted a certification" is past tense, so the rule follows an existing filing; (b) the waiver, which delays only the certification, requires findings about "interim steps ... to prevent stockpiling" and the risk "that countries of concern may take advantage of the delay to further stockpile" [Q8-R1-100], which make sense only if (c)(3) controls follow the certification promptly. That puts issuance near the certification date, day 150 to 240.
- *No-date reading.* [INT] Courts do not read an absent date into "shall issue"; the sponsors could have used SA 6691's "not later than the date of the submission" phrase; "as expeditiously as possible" in (c)(4)(B)(ii) describes the ally, not US rulemaking; past tense fixes the order of events, not the gap. EAR rulemaking lags (R2) then apply.
- Kept as two readings. For timing, the first narrows the high end; the second leaves it open.

## 7. Differences in the other texts (these points only)

**Method caveat [REV after A1 O17].** Differences between separately introduced bills, or between a bill and a later floor amendment, are facts about those texts, not evidence of what S. 4281 means (the Russello inference is for the same Act). H.R. 8170 (2 Apr) pre-dates S. 4281 (13 Apr); the House substitute (20 Apr) and SA 6691 (14 Jul) post-date it. A1 reports that S. 4281 is verbatim identical to a Ricketts discussion draft on several clauses (from a WebFetch summary, not a source); if so, differences may be drafting accident. This section serves vehicle-specific scenario parameters, not interpretation of S. 4281.

### 7.1 H.R. 8170 (introduced 2 Apr 2026)
| Point | H.R. 8170 | S. 4281 |
|---|---|---|
| Certification structure | single certification covering **all** allied supplier countries: "certify ... that all allied supplier countries have implemented" or "(B) provide a list ... of any allied supplier countries that have not implemented all controls" (c)(2) | per-country; (B) is a four-finding certification |
| Findings for non-alignment | none: (B) is a list | four conjunctive findings |
| Trigger for extension | "Unless the covered agency heads provide the certification in subparagraph (A), the covered agency heads shall issue regulations" (c)(3): default-on | triggered only by a (2)(B) certification: opt-in |
| Scope of countries | "countries identified by the covered agency heads under subsection (c)(2)(B)" | countries for which a (2)(B) certification was submitted |
| Servicing in the regulation | "require a license for all servicing of any applicable item located in any covered facility, and implement a policy of denial for such servicing" (c)(3)(B): **"all servicing"** | "the servicing of any applicable item that is also subject to the jurisdiction of the allied supplier country in any covered facility" |
| Prong (ii) text | "license requirements for all applicable items, with a licensing policy of denial" (c)(2)(A)(ii): **no covered-facility destination** | "for the export of all applicable items to any covered facility" |
| Prong (i) | "all covered semiconductor manufacturing equipment" | "all semiconductor manufacturing equipment" |
| Equivalence | "or other controls and licensing policies having the same practical effect" (both prongs) | same, differing wording |
| Waiver | "extend the 150-day deadline under subsection (c)" (whole of (c), including (c)(1)); 90 days; DoD/DOE concurrence; findings: allies' steps toward controls "fully aligned with, or more stringent than" | only the deadline "for certification under paragraph (2)"; "same practical effect as, or are more stringent than" |
| "One-time" scope | "an allied supplier country or countries": plural | singular |
| Countrywide controls definition | "export, reexport, transfer or servicing of **all** specified items to any destination within any country of concern" (i)(6) | no "all" before "specified items" |
| Carve-out | "excluding exports where the destination is a fabrication facility" | same |
| Termination | requires the heads to determine ally "has implemented all the controls in (c)(2)(A)(i) and (ii)" and notify committees (f)(1); "may" | "may", if "same practical effect as" (b)(1); no notice duty |
| Reimposition | "shall, not later than 60 days"; but cites "the control under subsection (c)(2)" (cross-reference error: (c)(2) is the certification) | cites (c)(3) correctly |
| ECRA sec. 1762 | applied expressly (g) | not mentioned |
| Sunset | 5 years (h) | none |
| Actors | "Under Secretary ... and the Secretary of State, in coordination with the Secretary of Energy and the Secretary of Defense, or their designees" (i)(7) | Commerce Secretary acting through Under Secretary, and State |
| Annual certification | (e)(5) "all applicable items" | (d)(5) "any" |
| Covered facility, location [REV A1 O12] | (i)(8)(A) requires "located in a country of concern" and excludes existing foreign-owned fabs; (B) ("is or ever has been owned or controlled by ...") has no location element | (g)(9)(A) has no location element [Q8-R1-094]; location appears only in (c)(1)(B), (c)(3)(B); (B)(v) tail reaches collaboration-agreement counterparties [Q8-R1-095] |

### 7.2 House substitute (ANS to H.R. 8170, 20 Apr 2026, as modified by Amendment 1 of 21 Apr 2026)
Application of Amendment 1 is mine (no official as-amended print); line numbers are not shown in the input, so each mapping below is [INT].
| Point | House substitute | S. 4281 |
|---|---|---|
| Dates | review 90 days, diplomatic report 120 days, rules and certification **240 days** (f)(1)-(2); waiver +60 days (g) | 60/90/150; waiver +90 |
| Certification | all allies (A) or list (B) (f)(2); default-on "Unless ... (2)(A)" (f)(3) | per-ally, opt-in |
| Licensing standard | "presumption of denial" for exports; **servicing needs only "licensing requirements"** in the countrywide controls definition: "licensing requirements and a policy of presumption of denial for the export, reexport, or in-country transfer, and licensing requirements for servicing" (6)(6) | "policy of denying" including servicing |
| Servicing in the extension regs | "require a license for all servicing of any applicable item located in any key semiconductor manufacturing facility, including by clarifying the application of section 764.2 or General Prohibition 10" (f)(3)(B) | (c)(3)(B), no §764.2/GP10 language |
| Means | "directly or indirectly, such as by restricting the end-uses of essential components ..., clarifying applications of section 764.2 or General Prohibition 10 ..., removing existing license exemptions ..., or other methods" | "directly controlling the equipment, indirectly restricting the end-use of essential components of such equipment, or both" |
| Prong (ii) after Amdt 1 | [REV A1 A0.2: this is my splice of Amdt 1 into the base text, not a quotation] base text "license requirements for all applicable items, with a licensing policy of presumption of denial" with "all applicable items" replaced by Amdt 1's "the exports, reexports, or transfers for all applicable items to any key semiconductor manufacturing facility" [INT: the struck words are the ones in (f)(2)(A)(ii), by page] | "export of all applicable items to any covered facility" |
| Waiver | "the Secretary" grants; original text required "with concurrence of the Secretary of State, the Secretary of Defense, and the Secretary of Energy, jointly"; **Amendment 1 ("Page 10 ... strike 'Secretary,' and all that follows through line 21 and insert 'Secretary--'") appears to remove the concurrence wording** [INT] | joint heads + DoD/DOE concurrence |
| Waiver limit | (h): "The Secretary may not exercise the waiver authority ... in a manner that would result in or allow allied supplier countries' controls ... to not have the same practical effect as United States controls" | no equivalent |
| Rule of construction | Sec. 4: "Nothing in this Act may be construed to direct the covered agency heads to enact unilateral controls or licensing policies in which any allied supplier country's controls or licensing policies do not have the same practical effect as United States controls." | none (only ECRA-preserving (f)) |
| Compliance letters | (j) "shall also send is-informed letters" at the time of imposing controls | none |
| Confidential certifications | Amdt 1 new (j): may elect to submit certifications confidentially | none |
| Termination/reimposition | (k)(1) "may, upon notifying ... including ... evidence ... and ... monitoring"; (k)(2) reimposition "including through licensing administration policies or practices", 60 days; cross-reference to "(f)(2)" for the control (error: control is (f)(3)) | see 3 |
| ECRA sec. 1762 | applied (l) | not mentioned |
| Sunset | 5 years (sec. 5) | none |
| Covered-equipment comparator [REV A1 O13] | Amdt 1 replaces "the global market leader" with "the United States and allied supplier countries" (page 3 line 19; page 20 line 18) [Q8-R1-102] | "the product sold by the global market leader" |
| Covered facility, location [REV A1 O12] | (8)(A)(i) located in a country of concern; (B) and (C) have no location element | (g)(9)(A) has none |

Sec. 4 of the House substitute is the only text with a clause that arguably cuts against the mandate in (f)(3) ("not ... direct ... unilateral controls"). Two readings: (a) a limit that bars the (f)(3) rules wherever an ally's controls lack the same practical effect (which would swallow (f)(3)); (b) a disclaimer that the Act itself does not authorize controls beyond (f)(3)'s terms. The words do not choose. [INT]

### 7.3 SA 6691 sec. 6040 (NDAA amendment, 14 Jul 2026)
| Point | SA 6691 sec. 6040 | S. 4281 |
|---|---|---|
| Diplomacy | "should continue to prioritize and encourage" (b)(1): hortatory | "shall prioritize and, upon the date of the enactment ... immediately engage" |
| Actors | Under Secretary for BIS and Secretary of State (no Secretary of Commerce-through language); no DoD/DOE | covered agency heads; DoD/DOE only on the waiver |
| Alignment limb | "the country has implemented the controls described in subparagraphs (A) and (B) of paragraph (1)" (b)(3)(A); (1)(A) has a "same practical effect" alternative, **(1)(B) does not** | alternatives in both prongs |
| Non-alignment limb | three findings: not adopted; "prioritized and exhausted available diplomatic channels"; "continued delay would materially undermine the national security" (b)(3)(B). No "such channels have failed" finding | four findings |
| Standard | "presumption of denial" | "policy of denying" |
| Servicing in the alignment test | (b)(1)(B): "for the servicing of all applicable items at any covered facility" is inside the controls the ally must have | servicing only via (g)(7) in prong (i) |
| Extension regs | (c)(2)(A): "shall issue regulations, not later than the date of the submission of such certification" (**dated**, same day as the certification); "(i) establish United States jurisdiction over covered semiconductor manufacturing equipment and applicable items exported, reexported, or in-country transferred from, or produced in, such country" | undated |
| Servicing in the extension regs | "(II) a license requirement, subject to a presumption of denial, for the servicing of any applicable item located in a covered facility" | (c)(3)(B) |
| Effective-date deferral | (c)(2)(B): "may issue a one-time deferral of the effective date of the regulations ... not longer than 30 days" if heads certify the ally "has committed to adopt, or is otherwise expected to adopt" aligned controls | none |
| Waiver | (c)(3): heads "may jointly grant a one-time waiver to extend the 150-day deadline for the issuing of controls pursuant to paragraph (1) or paragraph (2) by not more than 90 days"; no DoD/DOE concurrence; "if applicable" ally steps; (b)(3) opens "Except as provided in subsection (c)(3)". Reaches **rule issuance** (US and allied), and, via the cross-reference, the certification | certification deadline only |
| Max time | 150 + 90 (waiver) + 30 (deferral from the (c)(2)(A) date) = up to 270 days [INT: deferral measured from the certification date] | 150 + 90 for certification; (c)(3) undated |
| Carve-out | "excluding exports, reexports, in-country transfers or servicing where the destination is a fabrication facility that existed ..." (i)(7): servicing named | "excluding exports" |
| Confidential filing | (e): may elect to submit certifications and reports confidentially | none |
| Termination | (g)(1) "if the country has established controls, including licensing policies, that have the same practical effect as the regulation to be terminated or modified" | "as those described in subsection (b)(1)" |
| Reimposition | (g)(2): Under Secretary "determines"; "shall ... not later than 60 days"; correct cross-reference | same structure |
| Sunset | none in sec. 6040 | none |
| ECRA sec. 1762 | (h) applied | not mentioned |
| "Applicable item" | includes "(A) a United States-origin item" | same lead-in and (A) |

---

## 8. Test of the five CSET hypotheses

### H1. "Certification is very unlikely": three conjunctive prongs
Verdict: **Partly supported (structure); contested on the "all SME", distributive-"or" and equivalence-breadth points (O1, O2, O20); the probability claim is outside the text.**
- Supported [PT]: limb (A) joins two enumerated prongs with "and" ("(i) ... ; and (ii) ..."); each uses "all"/"any" breadth ("all semiconductor manufacturing equipment", "all applicable items to any covered facility"); "applicable item" = "any item that is or can be made subject to the Export Administration Regulations", which matches "any item the US could control"; servicing is part of "countrywide controls" via (g)(7) ("export, reexport, in-country transfer, or servicing of specified items to any destination within a country of concern"). So on the words, (A) is demanding. [REV after A1 O1/O2/O26] On the literal reading prong (i) reaches "all semiconductor manufacturing equipment"; on the structural reading, the "covered" set. Both are kept and I do not claim it is broader than the CSET summary.
- Not supported or qualified [PT]: (1) there are two enumerated prongs, and servicing is not a third one; (2) each prong has "or ... the same practical effect" (undefined, executive-judged), which the CSET summary omits; (3) "fails" is not a state the text defines: the heads certify (A) **or** (B), and (B) is a route to a "certification" as well; (4) the test is the executive's own certification: nobody but the certifiers decides whether a prong is met; (5) the words require "licensing requirements" (destination-keyed), not necessarily "end-use and end-user controls", though that is the effect [INT].
- Not testable from text: "likely lack authority without new legislation from their parliaments" and "very unlikely" (R3 and probability). The text only fixes the standard, and the standard has an undefined equivalence clause.
- **If any prong fails, certification fails**: true only for limb (A) as a literal matter [PT]; false as a statement about the sec. 3(c)(2) certification as a whole.

### H2. "If certification fails, BIS almost certainly has to impose extraterritorial controls, not item by item. But the wording may not actually oblige BIS"
Verdict: **Partly supported; the "may not oblige" half is right about the trigger, wrong if read as no obligation after (B).**
- [PT] After a (B) certification: "shall issue regulations that-- (A) establish jurisdiction over and apply countrywide controls ... (B) require a license for the servicing ... (C) establish jurisdiction over applicable items ... and apply end-user or end-use controls prohibiting the export". That is mandatory, with category-level controls (countrywide, covered SME, applicable items to covered facilities). It is not case-by-case.
- [PT] The obligation is **conditional on the executive's own filing**: "for which the covered agency heads submitted a certification described in paragraph (2)(B)". No filing of (B), no (c)(3).
- [PT] No date, no effective date, no remedy.
- [REV after A1 O18] "Category-level, not case-by-case" is the label; the substance is discretionary because "essential components" is undefined: BIS can satisfy "apply countrywide controls" through a narrow component list, which is item-by-item in substance under a countrywide label. Whether the indirect route needs jurisdiction over foreign equipment at all is unclear. [INT]
- [INT] means flexibility: "directly controlling the equipment, indirectly restricting the end-use of essential components of such equipment, or both". The indirect route works through components (H.R. 8170 (c)(3)(A) and the House substitute add "that are already subject to U.S. jurisdiction"; S. 4281 does not), so a rule need not assert jurisdiction over foreign-made equipment itself. "Extraterritorial" is not compelled in the strong sense.
- [INT] Reading X vs Reading Y (3.2) are kept as two readings.
- "Failure" itself is not a trigger. The text has no event "ally failed". The trigger is a filing.

### H3. "Nothing in the wording makes BIS cut off servicing by non-US individuals. 'All' doesn't appear in every place a reader assumes it does."
Verdict: **[REV after A1 O27] Not decided by the words (neutral).** Only the "all" sub-claim is partly supported.
- Supported [PT]: no "foreign person", "United States person", "citizen" or "employee" in S. 4281 (the only "person" is "in-person" in (g)(13)). "All" is missing before "servicing" in (c)(3)(B) ("any applicable item"), in (g)(7) ("specified items"), and servicing is missing altogether from (c)(2)(A)(ii). (b)(1)(B) does say "servicing of all applicable items".
- Qualified [PT]: the definition of servicing is act-wide ("any servicing ... whether in-person or remote"); the mandates ((c)(1)(A) via (g)(7), (c)(3)(A) via (g)(7), (c)(3)(B)) speak of licence requirements for servicing without any carve-out for non-US servicers. The words compel a rule requiring a licence for the activity; they do not name or exclude any class of servicer.
- [INT] "Any" in (c)(3)(B) probably works as "every". The absent "all" is weak evidence of narrower scope. The better-grounded limits are the qualifiers: "also subject to the jurisdiction of the allied supplier country"; "in any covered facility located in a country of concern"; the existing-fab carve-out (for exports only, so servicing at those fabs is arguably not carved out); and the absence of an "establish jurisdiction over" verb in (c)(3)(B).
- Whether the resulting rule can bind non-US individuals is R2's question.

### H4. "Timing: when does each obligation take effect; does the executive add time on top?"
Verdict: **[REV after A1 O28] Split, not one word.** (1) Textual time [PT]: one waiver, up to 90 days, certification deadline only, two reports/certifications and DoD and DOE concurrence. (2) Presumptive time (interpretation / R2): any gap between issuance and effect from ordinary BIS practice. (3) Disputed: the (c)(3) date (section 6.4), two readings.
- Dates: see 6.1. Executive-added time: textual (90-day waiver of the certification deadline, once, with reports and DoD/DOE concurrence); by omission ((c)(3) undated; no effective date; no remedy). [PT]
- The waiver does not name (c)(1)'s 150 days. [PT]
- Whether regulations issued by day 150 must be effective on day 150 is open. [INT]

### H5. "A partial world is plausible: the Netherlands imposes controls that exist but aren't tight."
Verdict: **Supported as to textual room; plausibility is not a textual matter.** [REV after A1 O16/O29] Two lawful paths for a partial Dutch regime: (a) certified (A) through "same practical effect"; (b) filed (B) (reading 2 of (B)(i)) with (c)(3) controls and later scaled back through (e)(1) "terminate or modify". Under reading 1 of (B)(i) only path (a) exists, or no category.
- [PT] The text has no category for partial alignment. The only inputs are (A) and (B).
- [PT] Both (A) prongs admit "same practical effect" alternatives that are undefined and executive-judged, so a loosely-tight regime can be certified under (A) if the heads so find.
- [INT] A loose regime could also be the object of a (B) filing: (B)(iii) "failed to secure ... same practical effect". Where an ally has adopted some controls, (B)(i) is ambiguous (2.4).
- [PT] (e)(1) allows later modification for "same practical effect" controls, and (e)(2) requires reimposition within 60 days of a "materially weakened" determination, but the determination is the executive's and undated.
- [PT] The annual report must state "the scope of the countrywide controls imposed by the United States and allied supplier countries on each covered semiconductor manufacturing equipment" (d)(3), which records a partial state but does not act on it.

---

## 9. Points for the adversary: where I expect attack, and my answer in outline

1. "(c)(2) says 'shall certify either (A) or (B)'; the text therefore compels (B) when (A) is false." I accept this as Reading Y and keep both readings; I cannot find a provision that polices truthfulness or provides any remedy.
2. "'Any' equals 'all' so H3's 'all' point is empty." I accept that for (c)(3)(B) as [INT] and say the limits that matter are the qualifiers.
3. "Servicing is in (A)(i) via (g)(7), so (A) does include servicing." Accepted, and reflected in 2.3(2).
4. "S. 4281 implicitly adopts ECRA sec. 1762." Not in the text; flagged [INT].
5. "The existing-fab carve-out says 'exports' as shorthand." Possible; [INT] kept, with SA 6691's explicit list as the contrast.
6. "Quoted ECRA definitions come from a summarizer." True for the 4801 and 4812(a)(2) wording; graded B.
7. See r1_response.md for the written answer to each A1 objection (O1-O30). Items kept as two readings: carve-out "exports" (O7), "also subject to the jurisdiction" (O8), distributive "or" (O1), "all SME" vs "covered" (O2), floor-item exception (O13), (c)(3) timing (O5), equivalence breadth (O20), exceptions vs mandate (O24).
8. [REV after A1 O30] Further points: (i) the (a) list is due at day 60 and "covered" is fixed "as of the date of the enactment", so slippage in (a) compresses (c)(1); no consequence for a late list is stated. (ii) ECRA 4813(a)(6) already contains a comparability-and-sufficient-quantities "process" that (g)(10)(A)(ii) and (g)(12) turn into a threshold; BIS may argue its existing practice informs "capabilities comparable" [INT, weak]. (iii) If the text rides on a larger vehicle (as SA 6691 rides on S. 4784), "enactment" is that vehicle's date. (iv) ECRA 4812(b)(3) (seek cooperation of other governments) is a pre-existing diplomacy-first mandate that supports reading "exhausted" in (c)(2)(B)(ii) as a real condition [INT, weak]. (v) S. 4281's opt-in structure is the reverse of H.R. 8170's default-on structure, so any parameter treating the bills alike is wrong.
9. Open: current status of S. 4281; whether any manager's amendment or reported text changes these clauses.
