# A3 objections to R3 draft (Q8): can the Netherlands and Japan meet the S. 4281 certification test?

Adversary A3, 2026-10-21. Strength = how likely the objection changes a verdict or a model parameter: strong / moderate / weak.

## 0. How I checked, and its limits

- curl was blocked by the proxy (403 on eur-lex, wetten.overheid.nl, e-gov, JLT). Everything below was opened with WebFetch, which returns a summariser's output with short quotes, not the page. **Every quote here is therefore grade B (as relayed) until the verifier re-opens the source.** I note where a quote was a fragment under the tool's ~125-character cap.
- Opened this session:
  - Reg. 2021/821: Arts 2(1), 2(2)(d), 2(9), 2(19), 4(1), 8(1), 8(4), 9(1), 9(2), 10, 11.
  - Besluit strategische goederen (BSG), Arts 2-6.
  - Wet strategische diensten (Wss), Arts 1-4, 9, 14.
  - Regeling BWBR0048439 consolidated, plus the 2023 Staatscourant Toelichting.
  - Uitvoeringswet BWBR0046855 (nothing operative).
  - Kamerstuk 36 590 nr 3.
  - Aanhangsel 2251.
  - Sanctiewet 1977 (BWBR0003296) via an accountancy-firm PDF mirror of wetten.nl.
  - CJEU C-70/94 and C-83/94 on EUR-Lex.
  - FEFTA in Japanese via the e-Gov API: Art 10 and Art 48 in full; **Art 25 in Japanese not retrieved**. English JLT (Act 228/1949, as amended by Act 60 of 2019): Arts 10(1) and 25(1)-(6).
  - METI/MOF pages on the Russia measures.
  - The BIS Federal Register notice of 5 Dec 2024 (89 FR, 2024-28270).
  - SIPRI on the China embargo.
- **Not opened by me:** the Export Trade Control Order and its Appended Tables, the Foreign Exchange Order, the METI ordinances, Annex I definitions of "use", and the full text of Reg. 2021/821 Arts 12, 13 and 15. Nothing below relies on them except where flagged.
- The e-Gov API gave Art 48 and Art 10 in Japanese (`.../api/2/law_data/324AC0000000228?law_full_text_format=json[&elm=MainProvision-Chapter_6-Article_48]`). The `elm` call for Art 25 failed.
- Numbering warning: JLT 4412 (2019 text) has Art 25(6) as the resident service-transaction power. R3 used the 2022 text. A CISTEC outline snippet (secondary) appears to put a brokering rule at 25(6). MOF's Russia FAQ puts the services sanctions on "第25条第6項". The verifier should pin the current paragraph numbers.

---

## O1. "Not certifiable today" conflates "cannot truthfully certify (A)" with "cannot lawfully certify (A)" and treats "same practical effect" as formal rather than outcome-based [STRONG]

**R3 says:** "a truthful (A) certification is not available" (§2.3, §3.3). The feasibility CSV asks "can certification lawfully be granted on current law?"

**Objection.**
- (a) §3(c)(2) has the covered agency heads certify to Congress. The bill supplies no standard of review, no private right of action and no findings test for (A). "Lawfully grantable" is therefore a function of how the executive reads "policies that have the same practical effect", not of Dutch or Japanese law. R3's verdict answers a different question: is the ally's regime formally the same as the countrywide control defined in §3(g)(7)? The text is outcome-based, and the phrase appears in both prongs:
  > "(i) countrywide controls, or policies that have the same practical effect, on all semiconductor manufacturing equipment…; and (ii) licensing requirements, with a policy of denying the license, … or other policies with the same practical effect" (S. 4281 §3(c)(2)(A))
- (b) **Agency practice shows BIS's own equivalence test is authority-based, not outcome-based.** Under BIS's 5 Dec 2024 rule, SME foreign-direct-product items need no licence when exported by an entity located in a Supp. No. 4 to Part 742 country, or in a country that "has implemented equivalent controls" (FR 2024-28270, §742.4(a)(4)(ii), per WebFetch). BIS's stated reason is that the governments "are members of multilateral export control regimes" and have authority to control key SME. NL and Japan are carved out on that basis (the notice excerpt does not name them; trade press says they are). R3 never engages this precedent. It makes a lenient (A) certification administratively natural.
- (c) The House committee substitute is looser than S. 4281. `bill_HSUB.txt` line 114 defines countrywide controls as "licensing requirements and a policy of presumption of denial for the export… and licensing requirements for servicing". That requires a presumption of denial (rebuttable) for exports and only a licensing requirement for servicing. R3 notes HSUB only for the servicing prong. Its "no policy of denial" finding is a finding against S. 4281's "policy of denying" and does not transfer to HSUB.

**Alternative reading.** (A) is certifiable on current Dutch/Japanese law whenever BIS decides that listed-tool licensing plus parts, software and technology licensing is "the same practical effect". The binding constraint is BIS discretion (§(B) is also open to it), not ally law.

**Steelman for R3.**
- The text says "policy of denying", not "presumption of denial". The Dutch cabinet says "exportcontrole geen exportverbod" (Aanhangsel 2251, per R3 and my WebFetch). An agency head who certifies (A) for a regime that licenses ASML's China sales risks Congress reading the false certification as a breach.
- §3(e)(2) reimposition and §3(d)(5) annual certification make a sloppy (A) costly.

**Net.** R3's table is right on legal form for S. 4281. The CSV verdict should read "formally not met under S. 4281; (A) certification available at BIS's discretion via 'same practical effect'". It should not read "not lawfully certifiable".

---

## O2. Dutch servicing: "needs new legislation" is too broad. Remote, software and technology servicing, and spare parts, are reachable on existing authority [STRONG]

**R3 says:** P1d = "Needs new legislation (or an EU act) for labour servicing; partly achieved for parts, software, technology" (§2.2), and the joint verdict says on-site servicing needs a new law.

**Objection.** The bill's "servicing" is defined as "any servicing of equipment or components, whether in-person or remote, including … updating software or firmware, … technical assistance, … troubleshooting, and transfer of industry best practices for maintenance" (S. 4281 §3(g)(13)). Much of that is data and technology transfer, which the Dutch regime already licenses:

1. Regeling Annex: technology entries cover **use**.
   > 3E806: "‘Technologie’ die ‘noodzakelijk’ is voor de ‘ontwikkeling’, ‘productie’ of het ‘gebruik’" (same triad for 3E807 and 3E808; software 3D806-3D808: "speciaal ontworpen voor de ‘ontwikkeling’, de ‘productie’ of het ‘gebruik’")
   > Bijlage preamble: Annex I general notes and definitions "zijn van overeenkomstige toepassing op deze bijlage" (they apply by analogy).
   Annex I defines "use" as operation, installation, **maintenance (checking), repair, overhaul and refurbishing**. That definition is from my memory and not opened this session, so the verifier must confirm it. If correct, maintenance and repair know-how for the listed tools is already controlled technology.
2. Transfer by phone or electronic means counts as export:
   > Reg. 2021/821 Art 2(2)(d): "it also includes the oral transmission of technology when the technology is described over a voice transmission medium" (R3 claim 017 quotes the electronic limb).
   Since 1 April 2025 the Regeling rests expressly on Wss Art 2(5): "Deze regeling berust mede op artikel 2, vijfde lid, van de Wet strategische diensten" (Stcrt. 2025, 1894 Art 5a, per R3 and my WebFetch of the consolidated text). Remote diagnostics, firmware updates and phone support that carry listed technology or software are therefore already licensable "export", and a "policy of denying" them needs no new law.
3. Spare parts: Regeling Art 1 includes "speciaal ontworpen onderdelen en toebehoren daarvoor" (specially designed parts and accessories). Parts shipped from the Netherlands to a Chinese fab for servicing need a licence today. The Dutch ministry has said as much (Reuters via AJOT, C-grade, in R3's notes).
4. Hands-on labour by a Dutch engineer carrying nothing is the true gap. R3 is right about that gap, but it is a subset of "servicing". The R3 heading P1d should be split into (i) remote/software/technology: existing authority, not done; (ii) parts: existing authority, partly done; (iii) pure on-site labour: needs new legislation.

**Steelman for R3 (what survives).**
- The legislative history supports R3's negative finding. Kamerstuk 36 590 nr 3 (Wijziging Wss en WED, 2023-24) says: "was het noodzakelijk een wettelijke basis te creëren voor alle vormen van strategische diensten", because the Algemene douanewet "covers only goods". Parliament then gave the Minister only Wss Art 2(5), for "de overdracht van programmatuur of technologie", and nothing on technical assistance generally. R3 had no pin-cite for this and should add it.
- Wss Art 3(1) and Art 9(1) bind technical assistance only to CBRN or embargoed military end-use. Reg. 2021/821 Art 8 is likewise tied to Art 4(1) uses.
- The Dutch cabinet's own answer (Aanhangsel 2251, 15 Jun 2026) says servicing "kan ertoe leiden dat bedrijven, ook voor reeds geleverde machines, geen onderhoud … zonder vergunning". It does not say a statute change is needed, and it does not say the Netherlands has the basis. The answer is silent on legal basis (my WebFetch).

**Net.** The "servicing needs a new law" verdict holds for physical on-site labour only. For the share of servicing that is remote or data-borne, the verdict should be "possible under existing authority; not done". This moves the model's "servicing reached" parameter.

---

## O3. Dutch end-use controls on goods (P2): R3's "arguably possible" blurs the literal reading and the practical-effect reading [MODERATE]

**R3 says:** goods = "arguably possible under existing authority (ministerial regulation)"; CSET's third claim is "not supported" for Dutch goods.

**Objection.** P2 literally demands "licensing requirements, with a policy of denying the license, for the export of **all applicable items** to any covered facility" (§3(c)(2)(A)(ii)). "Applicable item" = "any item that is or can be made subject to the Export Administration Regulations" (§3(g)(3)). That includes non-dual-use goods and EAR99 consumables.
- BSG Art 4 covers only "goederen voor tweeërlei gebruik die niet zijn genoemd in bijlage I" (non-listed dual-use goods). Reg. 2021/821 Art 9(1) covers only "dual-use items", defined in Art 2(1) as "items, including software and technology, which can be used for both civil and military purposes".
- A ban on all goods to named Chinese facilities would be a sanctions-style measure outside dual-use export control. EU goods trade is Union competence, and national action then needs a Union act or an Art 346/347 TFEU argument. R3 raises the dual-use limit in its "risks" but still classes P2-goods as "arguably possible". A ministerial regulation cannot meet the literal text.
- For the tools that matter (SME, components, software), dual-use status is easily argued, so the practical-effect reading is reachable (see O1).

**Separate uncertainty R3 does flag but doesn't resolve:** Art 9 notification. Art 9(2) says notify "any measures adopted pursuant to paragraph 1 … and indicate the precise reasons". The Commission has published compilations of national lists (OJ C/2024/5880, 27 Sep 2024; a July 2026 update). I could not open the contents and cannot confirm that the Dutch SME list is in them.

**Alternative reading.** "Same practical effect" means listed SME plus components plus parts. On that reading a Dutch regulation naming covered facilities as prohibited end-users of listed tools suffices.

**Steelman.** The 2023 Toelichting (Stcrt 2023, 18212) bases the power on "openbare veiligheid" and "internationale vrede en stabiliteit" (per my WebFetch) and says nothing on servicing. The Dutch government says its policy is "landenneutraal"; a facility-named denial list is not country-neutral.

---

## O4. R3's D-grade CJEU worry (Werner, Leifer) points the wrong way; the real risk is proportionality and the Art 9 ground [MODERATE]

**R3 says:** "CCP exclusivity (Werner, Leifer; D grade, not opened)" is a risk to a Dutch end-user rule.

**Objection.** I opened both judgments on EUR-Lex (WebFetch; paragraph numbers are the tool's and need verifying; its attribution of paragraphs between the two cases was inconsistent).
- C-70/94 Werner: national export restrictions on dual-use goods fall within the common commercial policy and are "permissible only if they are specifically authorized by the Community" (para 12); a measure with foreign-policy or security aims "cannot be treated as falling outside the scope of the common commercial policy" (para 10); but "public security … covers both a Member State's internal security and its external security" (para 25), the risk of "a serious disturbance to foreign relations" may affect security (para 27), and Art 113 does not preclude national licence rules in that case (para 29).
- C-83/94 Leifer: Member States may "exceptionally, adopt national measures restricting the export of dual-use goods" (para 30); the exception "does not extend its effects beyond what is necessary" (para 33); a licence refusal for objectively military-capable goods "can be consistent with the principle of proportionality" if there is a threat to public security (para 36).
- Reg. 2021/821 Art 9(1) is now the Union's specific authorisation. The Werner "must be specifically authorised" hurdle is met by the legislation itself. The open question is whether protecting against a Chinese advanced-node military-civil-fusion buildup, at the request of a third state, is "public security". The cases say external security and foreign relations count. That favours R3's conclusion on goods, but the grounds R3 cites (CCP exclusivity) are the wrong ones. The live risks are:
  - (i) proportionality, since the cases treat the exception narrowly;
  - (ii) whether the stated reason is the Dutch state's security or the US's request;
  - (iii) the Dutch cabinet's own "country-neutral, case-by-case" self-description, which sits badly with a facility-specific denial.

**Strength rationale.** This changes how counsel should phrase the question (item 1 in R3 §5). It doesn't change the verdict.

---

## O5. Dutch licence conditions and revocation are an unexamined route for servicing and end-use [MODERATE]

**Omitted text.**
- Regeling Art 4(1): "Aan een vergunning als bedoeld in artikel 2 kunnen voorwaarden en voorschriften worden verbonden." (conditions and requirements can be attached to licences.)
- Wss Art 14 gives the Minister power to attach "voorschriften en voorwaarden" to licences (per WebFetch).
- Art 5(c): licence revocable where "overwegingen van nationaal buitenlands- en veiligheidsbeleid daartoe aanleiding geven" (R3 cites this, for denial policy only).

**Alternative reading.** A condition can be attached to every future tool or part licence: no servicing, upgrade or technology transfer for listed tools without a further licence, and no transfer to named end-users. That is servicing control via licence terms on the tools and parts themselves, not via a servicing licence. It is the cleanest route for new shipments and spare-parts flows.

**Limits (steelman for R3).**
- It reaches only items exported after the condition is imposed. For the installed base the condition bites only as far as parts, software and technology still flow from the Netherlands.
- A condition must serve the purpose of the licence and be proportionate (Awb principles, untested here).
- It does not reach Chinese third-party servicers using stocked parts.

---

## O6. Reg. 2021/821 Art 8 national extension: R3 checks out; one more supporting text and a pin-cite gap [WEAK]

R3's reading is confirmed.
- Art 8(4): "A Member State may extend the application of paragraph 1 to non-listed dual-use items." That extends the item scope. The trigger in Art 8(1) stays: provider "informed … that the items … are or may be intended" for Art 4(1) uses, namely CBRN/missiles, embargoed military end-use, or unauthorised military parts. Art 8(5) national legislation is also tied to "grounds for suspecting" those uses.
- Not noted by R3: Art 8(3)(f) (R3 claim 015) exempts "the minimum necessary for the installation, operation, maintenance (checking) or repair of those items for which an export authorisation has been issued". Union law therefore presumptively does not want maintenance of lawfully exported items licensed as technical assistance. A national servicing licence on already-authorised tools would cut against that carve-out.
- Wss Art 1 defines technical assistance by pointing to "artikel 1, negende lid" of the Verordening (per WebFetch); in 2021/821 the definition is Art 2(9). R3's notes flagged this stale numbering. It is a drafting defect in the Dutch criminal-law-backed definition, and a possible Dutch legality problem for enforcing technical-assistance bans. It is mostly a point for counsel.
- Route via Art 4(1)(a) ("informing" ASML that the tools may serve WMD/missile programmes): possible in form, not credible for advanced-node logic and memory. Weak.

---

## O7. Sanctiewet 1977: R3 dismissed it from a secondary explainer [WEAK]

R3 used only a DNB page. I opened a PDF mirror of wetten.nl (BWBR0003296, version 1 Jul 2023, via an accountancy firm site; the verifier should re-open wetten.overheid.nl).
- Art 1: sanctieregeling = "een regeling als bedoeld in artikel 2, tweede lid, of artikel 7".
- Art 2(1) allows rules **by general administrative order (AMvB), not by Act**, implementing treaties, decisions, recommendations or agreements of international organisations, for purposes that include "de handhaving of het herstel van de internationale vrede en veiligheid" and "de bevordering van de internationale rechtsorde".
- Art 3: the rules may cover "het goederen-, diensten- en financieel verkeer" (goods, services and financial traffic). So services are within the Act's reach.

**Alternative reading.** A cabinet decree (Council of State advice, no parliamentary bill) could impose a servicing licence if the Netherlands can point to an international instrument or agreement. A US-Dutch "afspraak" or a G7-style understanding is the obvious candidate, and the Sanctiewet text I saw does not obviously limit "afspraken" to UN/EU acts. The bill's sense of Congress (§2(9)) wants "a diplomatic agreement".

**Limits.**
- The Netherlands has never used the Act for a unilateral China measure. EU-law constraints on national sanctions in a CFSP/CCP field, and the cabinet's stated opposition to US extraterritoriality, make it politically and legally fraught.
- I did not read Art 2(1) in full. The summary may omit qualifiers.
- R3 treated this as a dead end; it is an unexamined and arguably open route. It does not change the "new legislation" verdict unless counsel confirms "afspraken" extends to bilateral deals.

---

## O8. "A ministerial regulation suffices under Dutch law": untested points [WEAK]

R3 asserts that a Minister, "not Parliament", can act. The delegation is real (BSG Art 4, quoted in full at §0 of R3's draft and confirmed by me). Two Dutch-law issues R3 does not address, both for counsel:
- (a) **Dynamic reference to foreign designations.** S. 4281's "covered facility" is fixed by US agency heads' lists and by US-law definitions (§3(g)(9)). A Dutch criminal-law-backed prohibition (via the WED) in a Regeling must be self-contained and foreseeable. A rule that names entities, or incorporates a list that BIS can change, raises legality-principle and delegation questions. Facility-by-facility naming in the Regeling itself is the safe form, but then the Regeling must be amended each time the US adds a facility.
- (b) The legal basis in the BSG is old: its "Gelet op" cites Reg. 1334/2000 (repealed) and Algemene douanewet Arts 1:4 and 3:1. The 2023 Regeling nevertheless rests on it and has been in force since 1 Sep 2023, and 2.5 years of practice, plus the 2025 Wss Art 2(5) add-on, support its validity. I found no challenge. This is a negative search and I did not run a case-law search.

---

## O9. EU arms-embargo recollection: verified, R3 is right (upgrade claims 051 from D) [WEAK; confirms R3]

- Reg. 2021/821 Art 2(19), verbatim (EUR-Lex via WebFetch): "‘arms embargo’ means an arms embargo imposed by a decision or a common position adopted by the Council or a decision of the Organisation for Security and Cooperation in Europe (OSCE) or an arms embargo imposed by a binding resolution of the Security Council of the United Nations".
- Wss Art 1 imports that definition for Dutch purposes ("een wapenembargo als bedoeld in artikel 2, negentiende lid, van de Verordening").
- The China embargo: SIPRI's EU arms-embargo database calls the instrument an "EC declaration" ("EU Council of Ministers Declaration on China (1989)"), with no Council decision or common position (secondary source; the Council text itself is unopened).
- Also, even for an embargoed destination Art 4(1)(b) needs a "military end-use" tied to "military items listed in the military list of Member States". It is not a fab-type civilian end-user rule.
- Not checked: whether a later Council instrument has transposed the China restrictions into a Decision. The verifier should confirm with the Council's sanctions map.

---

## O10. Japan "without the Diet": true on the evidence, but R3 under-specifies which limb carries the measure and where the Diet re-enters [MODERATE]

**Verified Japanese text** (e-Gov API, FEFTA as in force on the API; WebFetch quotes).

Art 48(1):
> 「国際的な平和及び安全の維持を妨げることとなると認められるものとして政令で定める特定の地域を仕向地とする特定の種類の貨物の輸出をしようとする者は、政令で定めるところにより、経済産業大臣の許可を受けなければならない。」
"A person intending to export specified types of goods to specific regions designated by Cabinet Order as found to hinder the maintenance of international peace and security must, as provided by Cabinet Order, obtain the permission of the Minister of Economy, Trade and Industry."

Art 48(3), segments:
> 「…特定の種類の若しくは特定の地域を仕向地とする貨物を輸出しようとする者又は特定の取引により貨物を輸出しようとする者に対し、」 / 「…我が国が締結した条約その他の国際約束を誠実に履行するため、国際平和のための国際的な努力に我が国として寄与するため、又は第十条第一項の閣議決定を実施するために必要な範囲内で、政令で定めるところにより、承認を受ける義務を課することができる。」
"The Minister may, to the extent necessary to faithfully perform treaties or other international commitments Japan has concluded, to contribute as Japan to international efforts for international peace, or to implement a Cabinet decision under Art 10(1), impose by Cabinet Order an obligation to obtain **approval (承認)** on persons exporting goods of specified types, or to specified regions, or by specified transactions."

Art 10(2) and (3):
> 「当該対応措置を講じた日から二十日以内に国会に付議して」 / 「不承認の議決があつたときは、速やかに、当該対応措置を終了させなければならない」
"Within 20 days of taking the responsive measure it must be submitted to the Diet [for approval]… If a vote of non-approval is passed, the measure must promptly be terminated."

**Objections.**
- (a) R3 writes "Cabinet Order, not Diet" and that the Art 10 route sits in the executive. Art 10 is the one route with a Diet step: a Cabinet decision under Art 10(1) must go to the Diet within 20 days, and disapproval ends the measure. The other two limbs of 48(3), "international commitments" and "contribute as Japan to international efforts for international peace", have no Diet step. Whether a China-focused MATCH-alignment measure fits those limbs is the real question. The "international commitments" limb could be satisfied by a US-Japan arrangement; the "international efforts" limb leans on coordinated G7 or UN action.
- (b) R3 calls Art 48(3) a "permission" (許可) requirement (claim 043 flags its own doubt). The text says **承認 (approval)**. Art 48(1) is 許可. This matters for the "policy of denying a license" language and for how METI would draft the denial policy.
- (c) R3 describes the weapons-linked catch-all as the P2 route ("ordinance-level change to catch-all triggers"). That is the wrong lever (see O11).

**Net.** The conclusion "Cabinet Order/notification, no Diet legislation" is supported, but it is a political-legal choice among three limbs, one of which re-engages the Diet. R3 should state that and drop the claim that the Diet is out of the picture.

---

## O11. Japan P2: precedent shows the right tool is Art 48(3) approval plus a METI notification (告示), not the catch-all; the precedent strengthens R3's verdict [MODERATE]

**Evidence (METI page on Russia, WebFetch; originals not opened).**
- Since 18 Mar 2022, exports to Russia of non-listed goods (Export Order Appended Table 2-3, item 2: goods other than Table 1 items 1-15) need METI approval under FEFTA Art 48(3). Exports "with persons designated by METI notification" (経済産業大臣が告示で指定する者との取引) also need approval, with Russian specific entities listed as (5) and third-country entities as (6).
- The measures were enacted by Cabinet Order amendments (decided 11 Mar 2022) after four 閣議了解 (Cabinet understandings, on 26 Feb, 1, 3 and 8 Mar 2022) (METI press release 20220311, WebFetch). A second wave in April 2024 used the same form (Cabinet Order amendment after a 閣議了解 of 1 Mar 2024). The pages mention no Diet approval.

**Why it matters.**
- This is a worked example of an end-user-specific, non-listed-goods control by Cabinet Order plus a ministerial notification. It rebuts R3's caution that Art 48(3)'s entity-specificity is unconfirmed. "特定の取引により貨物を輸出しようとする者" covers transaction-defined regimes. P2 for goods is therefore "possible under existing authority; not done" for Japan, with a stronger basis than R3 gave.
- Caveat for the CSET direction: in 2022 Japan acted within a G7 sanctions coalition, so the "international efforts" limb had an obvious hook. A bilateral MATCH-driven control on China, which Japan has avoided treating as a sanctions target, lacks that hook. This is a political and legal-justification risk, not a missing power.

---

## O12. Japan servicing: Art 25(6) reaches only residents; "Cabinet Order can do all prongs" overstates reach to the servicers that matter [MODERATE]

**Verified text** (JLT English, 2019 text; numbering may differ in the 2022 text):
> Art 25(6): "On finding that, if residents were to unrestrictedly conduct service transactions … with non-residents, it would prevent Japan from faithfully performing its obligations under a treaty or other international agreement … or would prevent Japan from contributing to international efforts towards international peace … or if a cabinet decision as referred to in Article 10, paragraph (1) has been reached, the competent minister, pursuant to Cabinet Order, may make it obligatory for **a resident** seeking to conduct a service transaction … to get permission to conduct it."

MOF's Russia sanctions FAQ confirms practice: the duty falls on 「居住者」 and the regime is run by a MOF/METI notification (役務取引等告示). The Russia service controls (since 18 Mar 2022) rest on 「外為法第25条第6項」 (METI page and MOF FAQ, WebFetch).

**Objection.**
- Servicing done by a **non-resident** (a Chinese-national technician employed by TEL's Chinese subsidiary, or by a Chinese third party) is outside Art 25(6). A control on the parent's staff or on parts and technology flowing from Japan reaches the supply chain, not the servicer. Japan's own FEFTA technology limb (Art 25(1)-(3), "specified technology" and listed items) covers technology provision by residents to non-residents in Japanese-origin items.
- The bill's definition ("any servicing … whether in-person or remote", §3(g)(13)) has no residency element. So Japan can match the bill on Japanese-resident servicers and on technology and parts. It cannot reach local-staff servicing by Cabinet Order. R3's "possible but not done" for P1d needs the same three-way split as the Netherlands (resident staff / parts and technology / local non-resident staff).
- The Art 25(6) triggers need the same finding as O10(a).

**Steelman for R3.** What matters in practice is licensing of parts, software and know-how from Japan; local staff without Japanese parts or software cannot repair much. Practical effect may then be adequate even without reach to non-residents.

---

## O13. "Policy of denial": country-neutral case-by-case regimes and "same practical effect" [MODERATE]

**R3 says:** NL has no "policy of denying" (Aanhangsel 2251: "landenneutraal … case-by-case … exportcontrole geen exportverbod"), so P1 and P2 fail on their words.

**Objection.**
- (a) These are policy statements by a minister answering parliamentary questions on a US bill. They describe the stated framework, not licensing outcomes. "Policy of denying" is a licensing-practice concept. Nothing in Dutch or EU law prevents a case-by-case regime from producing denial for a named class. Reg. 2021/821 Art 15(1) lets Member States weigh "considerations of national foreign and security policy" (R3 claim 019, grade B; I did not re-open Art 15). The Regeling Art 5(c) also keys revocation to that ground. A denial policy for covered facilities can therefore be adopted as licensing practice by the Minister without any new law (Awb policy rule).
- (b) Because the bill compares against a benchmark that does not yet exist (the US countrywide controls to be issued under §3(c)(1)), "same practical effect as" is circular until BIS writes its rule. Today's US regime itself uses "presumption of denial" for China SME under the EAR (HSUB uses that term; S. 4281 uses "policy of denying"). BIS can lawfully treat a presumption-of-denial regime as equivalent.
- (c) Facts R3 relies on and leaves unverified: that Dutch licences to Chinese fabs are in fact being granted. R3 cites no licensing-outcome data. ASML's continued China sales are common knowledge (I did not verify them this session).

**Steelman for R3.**
- If outcomes are not denials, "same practical effect" is not met on either reading. The cabinet statement is strong evidence of present non-denial.
- Reg. 2021/821 licensing practice is national but monitored by the EU no-undercut mechanism and the Commission. A formal denial policy aimed at one third country risks EU friction (not opened by me).

**Net.** R3's finding "no denial policy today" is supported. Its implied finding "a country-neutral case-by-case regime cannot have the same practical effect" is not; it can, if outcomes match. Keep the two readings side by side.

---

## O14. Bill-text points R3 raises or misses that move the certification test [MODERATE]

1. **"Specified items" (§3(g)(7)):** R3 flags it as undefined. It is also undefined in the House text I grepped (HSUB uses "all specified items"), so the gap carries across. Counsel question stands.
2. **The fab carve-out in the definition.** R3 quotes it but never applies it. P1's countrywide control excludes "exports where the destination is a fabrication facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and the ultimate parent company of which is headquartered, outside of any country of concern". Two consequences:
   - (i) Allies need not deny supply to existing foreign-owned fabs (TSMC Nanjing, Samsung Xi'an, SK hynix Wuxi and Dalian).
   - (ii) The carve-out says "exports" while the definition lists "export, reexport, in-country transfer, or servicing". Read literally, servicing of those foreign-owned fabs is **not** carved out, and an ally would have to deny it. That result is absurd, so the narrower reading likely wins, but it is a real ambiguity R3 could have flagged. It affects the servicing share, not the Dutch or Japanese legal reach.
3. **(B)(i) is disjunctive:** "the country has not adopted the controls described in subparagraph (A) or (B) of subsection (b)(1)". An ally with (b)(1)(A) controls but no (b)(1)(B) servicing/end-user denial licence "has not adopted" (B), so (B)(i) is met even when (A)(i)-(ii) are literally met. R3's point 4 ("branch (B) not conditioned on branch (A) failing") should say this explicitly. Both branches can be true at once, and BIS picks.
4. **The (A)/(B) structure has no "neither" outcome.** §3(c)(2) says the heads "shall jointly certify… that either (A) … or (B)". Certification is mandatory, not optional. A "no certification" scenario does not exist on the text; a (B) certification is the failure path. This matters for the model's scenario design (R1 domain), and R3's "certification very unlikely" language should say "(A) unlikely".
5. **H.R. 8170 and the House substitute separate servicing and apply "all servicing".** R3 mentions these only in passing. Under H.R. 8170 §3(b) servicing is its own diplomatic ask (lines 108, 170), which supports the CSET three-prong framing for the House texts. Not analysed.

---

## O15. Timing claims: R3 measures from signature or promulgation, not from announcement or mandate [MODERATE]

- **Japan 2023 SME ordinance:** R3 writes "Japan's 2023 ordinance took 2 months" (claim 049, C-grade, CSIS-based). The AMT bulletin (17 May 2023) says METI released the amendment on **31 March 2023** with a public comment period to 29 April and a July implementation. METI's English release gives 23 July 2023 as effective (via Hogan Lovells). Announcement to effect is about 16 weeks (3.7 months), not 2. The 2 months runs from the ordinance's 23 May promulgation.
- **Netherlands 2023 Regeling:** R3 counts 2.3 months from signature to effect (1 Sept 2023). The government announced the plan on 8 March 2023 by letter to Parliament (**from my memory; not opened this session; verify**), about 5.8 months before effect. Publication was 30 June 2023 per Bird & Bird.
- **Netherlands Sept 2024 "1 day":** this was an extension of an existing instrument, signalled to industry in advance (not checked). It is not a template for a new, politically contested measure.
- **Japan 2025 catch-all:** R3's 6 months (9 Apr to 9 Oct 2025) is consistent with METI.
- **Primary legislation:** R3 says it "is not realistic in 150 days" without a source. Supporting data I found: the Wss amendment adding Art 2(5) is Kamerstuk 36 590 (session 2023-24) and the consolidated Wss is "valid from 19-12-2024", so well over six months. Japanese statutory amendment timing was not checked.
- **Japan Art 10 route:** adds a Diet vote within 20 days after the measure is taken (O10). Cabinet Order amendments also normally run a public-comment period (not checked this session).

**Net.** For a measure announced at enactment day 0: Dutch regulation about 5-6 months from announcement for a new instrument, as little as days for an extension; Japan about 4-6 months. That straddles the 150-day + 90-day (240-day) window, so the timing parameter for "ally acts inside the statutory dates" should centre near the edge, not comfortably inside it.

---

## O16. H5 (partial world): factual gaps in R3's characterisation [WEAK]

- R3's "gaps" list (immersion tools outside the DCO/MRF windows, non-"speciaal ontworpen" parts, shipments from other EU Member States, installed-base labour) is partly unverified. R3's own text says "whether ASML sells a tool in the gap: not verified". I did not verify it either; the DCO/MRF threshold numbers (3B801.f.6, 3B501) were not re-opened by me.
- R3's (iv), that shipments from non-Dutch EU entities are reachable via Art 11(2) but unused, is correct on the text (Art 11(2) verified). It also means the "partial world" for the Netherlands is not only a Dutch-law question. EU-wide Annex I migration (Delegated Reg. 2025/2003; Dutch BWBR0051818) shows the EU can broaden coverage by delegated act without Dutch parliamentary action. R3 treats it as a footnote. It is a path to P1c ("all SME") that does not touch Dutch statute.
- H5's decisive point is on the bill side: whether BIS treats a partial regime as (A) or (B) is BIS's choice (O1, O14).

---

## Unverified claims and omissions in R3's package (for the verifier)

1. All Japanese pin-cites to the Export Trade Control Order, Foreign Exchange Order and METI ordinances remain unverified, by R3 and by me. FEFTA Arts 10 and 48 are now verified in Japanese. Art 25 is verified only in the 2019 English translation.
2. "Group A includes the Netherlands" and "Table 1 item 6" were not checked by me.
3. R3's quote of Reg. 2021/821 Art 15(1)(c)-(d) rests on a summarizer, and I did not re-open Art 15.
4. R3's negative finding "no Dutch provision authorises servicing licence" is now backed by Kamerstuk 36 590 nr 3 (an A-grade source for the verifier to open) but R3 did not cite it.
5. R3's claim that "no 2026 amendment in force" rests on a legend ("t/m heden"); I did not re-check.
6. R3 did not examine Wss Art 14 or Regeling Art 4(1) (conditions), the Sanctiewet text, or BIS's FDP equivalence practice (O1, O5, O7).
7. R3's H5 and CSET-hypothesis tests treat the CSET three-prong claim as testable on legal capacity alone. The text's two-prong structure plus the executive's "same practical effect" discretion means that a pure legal-capacity answer cannot settle "very unlikely".
8. For the Netherlands, R3 does not distinguish what the Minister can do by ministerial regulation alone, what needs an AMvB (the Sanctiewet route, if any), what needs an Act, and what needs a Union act. A four-way split would remove ambiguity in "new legislation".

## Where the objections leave R3's verdicts

- **Survives:** (A) is not formally met on S. 4281's words in either country. The Dutch on-site-labour gap exists. Dutch goods-side authority exists by ministerial regulation for dual-use items. Japan can use Cabinet Order and notification for goods (stronger than R3 shows). The EU-embargo recollection is right.
- **Needs revision:** "not lawfully certifiable" (O1); "servicing needs new legislation" (split by remote/parts/labour, O2 and O12); Japan "without the Diet" (O10); Art 48(3) is approval (O10); the Japan P2 lever (O11); CJEU risk characterisation (O4); the timing lags (O15).
- **Kept as two readings:** whether a country-neutral case-by-case regime can have the same practical effect (O13); whether the Sanctiewet offers an AMvB route for servicing (O7).
