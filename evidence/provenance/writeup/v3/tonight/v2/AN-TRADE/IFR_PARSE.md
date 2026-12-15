# IFR parse: RIN 0694-AK50, "Addressing Remote Access to Advanced Semiconductors"

Status of the text: BIS public-inspection version, released 16 Nov 2026. It is **not yet published in the Federal Register**: the docket number is blank and every date is a bracket ("[INSERT DATE OF PUBLICATION ...]"). All deadlines below run from Federal Register (FR) publication, expected within days.
Source: `/tmp/bisrule/ifr.txt`, which is `pdftotext -layout` of `rin-0694-ak50.pdf`, 6,334 lines. Every line number below refers to that file. The BIS press release says nothing substantive beyond the summary, except that the rule was "written by and at the direction of the Department of Treasury and the National Security Council".
Reader: an export-control analyst. This is a legal reading, not legal advice. Model parameters are in section 4.

Grades: **A** the text decides it; **B** strong inference from the text and EAR structure; **C** judgement; **D** guess.

---

## 1. Map of the operative provisions

### 1.1 New § 744.24: the data-centre end-use control (the core of the rule)

| Element | Text (line numbers) | Plain English |
|---|---|---|
| **Items** | L1558-1580. ECCNs 3A001.z; 3A090 except .c; 3D001/3E001 for those; 4A003.z, 4A004.z, 4A005.z; 4A090; 4D001/4D090/4E001 for those; 5A002.z, 5A004.z, 5A992.z, 5D002.z, 5D992.z, 5E002, 5E992 | Every advanced-computing IC (3A090.a/.b), every server or board containing one (4A090 and the .z items), and the related software and technology. **HBM (3A090.c) is excluded.** |
| **Trigger** | L1580-1592: "without a license if you have 'knowledge' at the time of the export, reexport, or transfer (in-country) that the item is destined to a data center to or within any destination worldwide that is providing or will provide access to more than 12,000,000 'aggregate TPP' either at one data center or through 'linked data centers' to or for companies headquartered in, or whose ultimate parent company is headquartered in, Macau or a destination specified in Country Group D:5" | A licence is needed to ship any covered item **to a data centre** (anywhere outside the US) that gives, or will give, D:5- or Macau-headquartered companies, taken together, access to more than 12M TPP. The control attaches to the **shipment into the data centre**, not to the service. |
| **Who is liable** | "you" (L1558): any exporter, reexporter or transferor. Note 1 (L1594-1598): applies "regardless of whether the person in possession ... was a party to the ... original export". | Nvidia/AMD, OEMs and distributors on the way in, and the data-centre owner or operator when it reexports or makes a "transfer (in-country)", including a change of end use. |
| **De minimis bypass closed** | Note 2 (L1603-1617) | Incorporating a US-origin chip into a foreign server does not take it out of scope when the end use is known. |
| **KYC red flag** | Note 3 (L1619-1637): "A foreign data center declining or being unable to provide information sufficient to verify compliance ... shall be considered a red flag that presumptively provides you with 'knowledge'" | Exporters must obtain KYC evidence from the data centre. If the data centre will not or cannot provide it, the exporter is presumed to have knowledge. |
| **Is-informed** | (a)(2), L1639-1672 | BIS can impose case-specific licence requirements by letter or by EAR amendment. State or the NSA can flag destinations, and Commerce acts "within 10 days ... if he deems it appropriate". |
| **No licence exceptions** | (b)(1), L1676-1680: "No license exceptions may overcome the prohibition described in paragraph (a) ..., except as noted by BIS when a destination is designated under paragraphs (3)" | NAC/ACA, ACM and the rest are unavailable. The cross-reference is broken: see 2.10. |
| **Recommender exception** | (b)(2), L1682-1707, and definition (d)(1), L1723-1735 | Exempt only when "the computing power access is only being provided for a 'commercial recommender system'", and only if the operator reports the D:5 company name, the summed TPP and its due diligence to BIS (the report is shared with the ERC). |
| **Legacy service** | (b)(3), L1707-1715: "Any data center providing significant volume of compute power to companies headquartered ... in Macau or Country Group D:5 prior to the publication date of this rule that wishes to continue providing these services must obtain a license with 90 days of the effective date of this IFR or face future export restrictions." | Existing D:5 service must be licensed within 90 days. The stated consequence of not doing so is "future export restrictions", **not** a violation. See 2.4. |
| **Review policy** | (c), L1717-1719: "case-by-case basis" | No factors are stated. |
| **Linked data centre** | (d)(2), L1737-1745 | Sites joined by networking (physical or "digitally-linked") that "share resources, balance workloads, and replicate data as a unified whole". |
| **Change of end use** | (e), L1750-1776 | For items exported or transferred **on or after publication** without a licence, the shipper must tell the recipient that a BIS authorisation is needed if the items will be used to serve D:5 above 12M TPP, and that "the transferor, e.g., the data center operator, must obtain authorization for this change in end-use". Flow-down notice. |
| **Records** | § 762.2(b)(60), L2062-2066 | Five-year retention for § 744.24 records. |
| **Definition** | § 772.1 "Aggregate TPP", L2090-2098 | The sum of the TPP of all 3A090 (not .c), 4A090 and .z items "in the group". |

### 1.2 § 744.23(a)(3)(i): the ownership layer and the foundry layer

- **(A)**, L1506-1520. Licence for 3A090 (not .c), 4A090 and .z items "destined to any destination other than those specified in Country Groups D:1, D:4, or D:5 (excluding ... A:5 or A:6) for an entity that is headquartered in ... Macau or ... D:5 (e.g., a PRC-headquartered cloud or data server provider located outside ...)". Destinations inside D:1/D:4/D:5 are already caught by § 742.6(a)(6)(iii)(A)(2). This moves the existing worldwide ownership licence, enforced since the BIS guidance of 31 May 2026, back into § 744.23 (L549-588).
- **(B)**, L1522-1528. The same for HBM (3A090.c).
- **(C)**, L1530-1538. Licence for any "applicable advanced logic integrated circuit" in 3A090.a designed by a company that is neither approved nor authorised, when "exported, exported from abroad, reexported, or transferred (in-country) by a 'front end fabricator' or 'OSAT' to or within any destination".
- **Preamble "for an entity" clarification**, L590-629. The control "extends to exports ... on behalf of these entities of concern, e.g., if an entity of concern was the purchaser in the transaction (directly or indirectly) or was the exclusive or primary (greater than 50 percent of total compute) remote end user of the data center computing capacity." The preamble adds, "Any entities in violation of this requirement should submit a voluntary self-disclosure" (L629-631). Read with BIS's own statement that this "has never been limited" to ultimate consignees (L606-610), this is a **retroactive reading** of a 2023 control.

### 1.3 § 742.6 Regional Stability (destination licences and review policy)

- **(a)(6)(iii)(A)(1)**, L1279-1281. Licence to or within **Indonesia, Malaysia, Singapore, Brazil and Thailand** for the 3A090/4A090/.z family. The summary adds "any additional country designated by the Secretary" (L50-54), but the regulatory text lists only the five.
  - **Note 1**, L1283-1293. The licence requirement does not apply where the ultimate consignee or end user is headquartered in the US, or has its ultimate parent there, provided the shipper files § 743.10 reports. The note is limited to "The license requirements **in this paragraph (a)(6)(iii)(A)(1)**".
- **(a)(6)(iii)(A)(2)**, L1295-1303. D:1, D:4 and D:5, except destinations also in A:5/A:6, plus the UAE, except approved UAE entities listed in supplement no. 8 to part 740.
- **Review (b)(10)(iii)(A)(1)**, L1316-1324. The five countries are reviewed case by case, "to include the effectiveness of a destination's export control regimes and coordination with BIS".
- **Review (b)(10)(iii)(A)(2)**, L1326-1350. For China and Macau, applications are case by case for chips with TPP < 21,000 and DRAM bandwidth < 6,500 GB/s, with supplement no. 2 to part 748 ¶(dd) information. This is the H200-class channel. "All other applications ... to or within Country Group D:5 and Macau **or for an entity headquartered or with an ultimate parent headquartered in Country Group D:5 or Macau** will be reviewed under a presumption of denial." D:1/D:4 and the UAE get a presumption of approval. Last sentence: "If the license application meets the criteria of more than one licensing policy, then this licensing policy and its requirements will be applied." (L1348-1350; see 2.9.)

### 1.4 § 743.10 reporting for the US-HQ exclusion (L1369-1460)

Each report gives the parties and ultimate parents, the destination, the ECCN at paragraph level, product and SKU, TPP, quantity and date (b). Reports go to bis.gov/ai/exclusionnotesubmission (c). They are **monthly** and due by "the first business day of the month following the transaction" (d), covering transactions on or after publication. The reports cover the **shipment** only. They do not report who later rents the compute.

### 1.5 § 740.2(a)(9)(ii) (L1138-1197)

For 3A090/4A090/.z items going to any § 742.6(a)(6)(iii)(A) destination (except the UAE), or to a D:5- or Macau-HQ entity wherever located, the only licence exceptions left are TMP, NAC/ACA, RPL, GOV, TSU, HBM and ACM. For § 744.24, (b)(1) removes even these.

### 1.6 CCL (3A090, 4A090, .z)

- 3A090 thresholds are unchanged (L3665-3671; L3844-3852). Its RS rows now point to § 742.6(a)(6)(iii)(A)(1) and to UAE/D:1/D:4/D:5 (L3617-3627). The worldwide RS row is gone.
- TPP definition, Tech. Note 2, L3896-3944: "2 × 'MacTOPS' × 'bit length'". "The highest 'TPP' value should be evaluated" across bit lengths (L3934-3938). Dense, not sparse (L3940-3944).
- **Note 1 to 3A090.a**, the foundry and OSAT presumption (L3673-3813). Paths b. and c. (L3732-3781) are now unavailable when the designer is "located in [or has] an ultimate parent headquartered in ... Country Groups D;1, D:4, or D:5 ... or in paragraph (a)(6)(iii)(A)(1) of § 742.6", i.e. the five countries. Path a. (approved or authorised designer) is unchanged. Authorised designers must be HQ in Taiwan, A:1 or A:5 (L3709-3713).
- 4A090 (L4680-4745): "containing integrated circuits, any of which meets or exceeds the limits in 3A090.a/.b".

### 1.7 Rescissions (preamble § IV, L668-809; amendatory instructions L1109-1207, L1788-2031, L2080)

- 4E091 (model weights) removed, with the § 734.9(l) FDP rule, Red Flag 28, § 748.3(f) and the "Model Weights" definition.
- License Exceptions AIA (§ 740.27) and LPP (§ 740.29) removed, with supp. 5 to part 740 (country tiers).
- The Data Center VEU is removed from § 748.15, supp. 8 ¶B and supp. 10 to part 748. The general VEU text is restored.
- The worldwide RS licence (former § 742.6(a)(6)(iii)(A)/(B)) and § 742.6(a)(13) and (b)(14) are removed.
- **Retained:** the worldwide advanced-computing FDP rule, § 734.9(h)(2)(i). The preamble asserts that jurisdiction survives incorporation of a 3A090 IC into a foreign board or server (L750-795). License Exception ACM is also retained (L801-809).

### 1.8 Dates, savings clause, process

- **Effective:** on FR publication (L96-98). **Comments:** 60 days after publication (L100-104).
- **90 days** after publication: the deadline for legacy D:5 service, § 744.24(b)(3).
- **Savings clause**, L888-906: shipments that lose NLR or licence-exception eligibility and are **en route aboard a carrier** on publication day under actual orders may proceed if completed **within 30 days**. This mainly matters for the five-country licence. It does not protect installed equipment and is not grandfathering.
- **No APA notice and comment:** ECRA § 1762(a) (L935-937; L1040-1044).
- **BIS burden estimate:** "an annual increase of approximately **100 licenses**" (L976-982), and about 970 extra submissions a year under OMB 0694-0137 (L1000-1010). BIS evidently expects a small number of licensed data-centre arrangements, not a large licensed channel.

---

## 2. Scope questions

### 2.1 The 12,000,000 aggregate-TPP threshold

**Unit of aggregation.** The test is measured **per data centre, or per set of linked data centres, summed over all D:5- and Macau-HQ customers**. It is not per customer. Text: "a data center ... that is providing or will provide access to more than 12,000,000 'aggregate TPP' either at one data center or through 'linked data centers' to or for **companies** headquartered in ... D:5" (L1584-1590). The plural "companies", the subject "a data center", and the definition of "aggregate TPP" as the sum over "the group" (L2090-2098) all point the same way. Splitting one site among several Chinese tenants does not reset the count. **Confidence: high (A-).**

**What is counted.** The figure is TPP of chips that D:5 companies have "access to". The text does not say whether this means chips allocated or reserved to D:5 customers, or any chip a D:5 customer could be scheduled onto. On a shared on-demand pool that D:5 customers can reach, the conservative reading counts the whole accessible pool. Any public-cloud region larger than about 760 H100-equivalents that accepts D:5 customers would then be caught, which forces clouds to fence off or exclude D:5 customers. For dedicated leases, which is how Chinese labs mostly rent (bare-metal clusters), the two readings give the same answer. **B.**

**Linked data centres.** Sites aggregate when they use networking infrastructure linking "two or more separate data centers ... through digitally-linked or physically-linked infrastructure, that allows physical and virtual facilities to share resources, balance workloads, and replicate data as a unified whole" (L1737-1745).
- Multi-building campuses and same-operator cloud regions or availability zones aggregate (B).
- Sites with **different operators** that are merely internet-connected probably do not, unless the D:5 customer runs them "as a unified whole", for example federated training or a common scheduler. The test is functional and the line is undefined (C).
- "Through 'linked data centers'" means **cross-border** linking also aggregates: a Johor site and a Batam site run as one pool count together (B).

**Conversion.** TPP = 2 × MacTOPS × bit length = datasheet dense FLOPS × bits. The highest value across precisions is used (Tech. Note 2 ¶2, L3926-3938).

| Chip (dense datasheet) | Arithmetic | TPP per chip | Chips at 12M TPP ("more than" means one more) |
|---|---|---|---|
| H100 SXM | 989.4 TF BF16 × 16 (= 1,979 TF FP8 × 8) | ≈ 15,830 | 758.1, so **759 crosses** |
| H200 | same tensor throughput as H100 | ≈ 15,830 | **759** |
| H20 | 148 TF × 16 = 296 TF FP8 × 8 | ≈ 2,368 | **Not counted.** TPP < 2,400 and performance density ≈ 2.9 < 3.2, so it is not 3A090.a or .b (L3665-3671, L3844-3852) and contributes 0 |
| B200 (HGX) | 9 PF FP4 × 4 = 4.5 PF FP8 × 8 = 2.25 PF BF16 × 16 | ≈ 36,000 | 333.3, so **334** |
| GB200 (per GPU) | 10 PF FP4 × 4 | ≈ 40,000 | **301** |
| B300 (HGX) | ≈ 13.5 PF FP4 × 4 (FP8 4.5 PF × 8 = 36,000 is lower) | ≈ 54,000 | 222.2, so **223** |
| GB300 (NVL72, per GPU) | 15 PF FP4 × 4 (FP8 5 PF × 8 = 40,000) | ≈ 60,000 | 200.0, so **201**. About 2.8 NVL72 racks, roughly 0.4 MW of IT load |
| MI300X | 2.61 PF FP8 × 8 | ≈ 20,900 | **575** |

Caveat on B300 and GB300: the "highest TPP" rule makes FP4 the binding precision. On an FP8 basis the count would be 300. Use 200-223 as the text-correct figure and 300 as a sensitivity.

**Scale.** 12M TPP is about 1-1.4 MW of H100 or roughly 0.4 MW of GB300. Reported Chinese offshore rentals are 100-1,000 times larger. The reported ByteDance and Aolani Malaysia deal of about 36,000 B200 (WSJ, March 2026) comes to ≈ 1.3 × 10⁹ TPP, about **108 times** the threshold. **The threshold exempts only small or fragmented rentals.**

### 2.2 Which chips

- **In:** all of 3A090.a and .b, 4A090.a and .b, and every .z item (3A001.z, 4A003/4/5.z, 5A002/5A004/5A992.z) with the related software and technology (L1558-1580). **A.**
- **3A090.c (HBM) out:** "(except for 3A090.c)" is repeated in (a)(1) and in "aggregate TPP". **A.**
- **H20 and other sub-threshold China-market parts out:** their TPP and performance density fall below 3A090.a/.b. Note 4 says ICs outside 3A090 are also outside the .z and 4A090 classifications (L3878-3894). So an H20 cluster is outside § 744.24 entirely and also adds nothing to the aggregate. The same holds for L20/L2-class parts and RTX Pro "D" variants designed below the thresholds. **A** for the H20 arithmetic; **B** for other parts, depending on their datasheets.
- Consumer GPUs with TPP ≥ 4,800 that are not designed for data centres are still 3A090.a (Note 2, L3854-3862) and so are **in** § 744.24. NAC/ACA does not help them because of (b)(1). **A.**
- Non-US chips such as Huawei Ascend are in scope only if "subject to the EAR", e.g. through § 734.9(h) FDP. That is arguable but not a modelling factor. **C.**

### 2.3 Geography and type of provider

| Case | Covered? | Text | Confidence |
|---|---|---|---|
| Data centres **in the US** | **No.** A domestic shipment is not an export, reexport or "transfer (in-country)" (§ 734.16 is a within-a-foreign-country concept). The preamble describes "data centers outside of the United States" (L622) and "overseas data centers" (L25, L194). The phrase "any destination worldwide" in (a)(1) cannot create a hook where there is no export. | L25, L194, L622, L1584 | High (B+). C. McGuire (CFR) flags this gap too |
| **US-HQ cloud abroad** (Oracle, Microsoft, AWS, Google in MY, SG and elsewhere) | **Yes.** (a)(1) has no HQ carve-out. The US-HQ exclusion in § 742.6 Note 1 is limited to "this paragraph (a)(6)(iii)(A)(1)" (L1283-1293). § 744.24 applies "In addition to the license requirements set forth elsewhere" (L1556-1558). | as cited | High (A) |
| **Chinese-owned data centres abroad** | **Yes, twice.** § 744.23(a)(3)(i)(A) already requires a licence for any covered item to a PRC-HQ provider ("e.g., a PRC-headquartered cloud or data server provider located outside ...", L1516-1520), with a presumption of denial. § 744.24 also applies if the site serves D:5 above 12M TPP, as it will when serving its own parent. | L1506-1520 | High (A) |
| **Non-Chinese intermediaries** ("for") | **Yes, with knowledge.** The (a)(1) text says "to **or for** companies headquartered in ... D:5". The preamble defines "for an entity" as cases where the data centre has "'knowledge' that a data center is providing remote access to a non-D:5 customer that is in turn training SI models for, or participating in the training of SI models for, or providing SI models to a D:5 company" (L376-386). | L376-386, L1588 | Medium-high (B). The scope sits in the preamble, not the regulatory text, and "providing SI models to a D:5 company" is read literally very broadly (any non-D:5 lab whose models reach a Chinese company) |
| **Inference as well as training** | **Yes.** The trigger is "access to" compute, with no training qualifier. The preamble says "training or running of advanced SI models" (L248, L392). The only use carve-out is recommender systems. | L1584-1590, L248, L392 | High (A) |

### 2.4 Existing leases, the 90 days, and grandfathering

Text: (b)(3), L1707-1715, quoted in 1.1. The preamble repeats it (L202-210).

1. **What must happen within 90 days.** The data centre must "obtain" a licence, not merely apply for one, by day 90 after the effective date (= publication). "With 90 days" is plainly "within 90 days". "Significant volume" is undefined in (b)(3). It should be read as the > 12M TPP test of (a)(1) (B), but a looser reading could pull in smaller legacy arrangements.
2. **Continued service without a licence after day 90: violation or trigger?** On the text, a **trigger**. The stated consequence is "or face future export restrictions". ECRA §§ 1753/1754 reach exports, reexports and transfers of items, not services (see 2.11). Continuing to run chips already installed and already serving D:5 before publication involves no new export or transfer, so there is no new end-use change: the end use existed before the rule. The consequence BIS can impose is is-informed letters, Entity List or temporary denial orders, and loss of future chip supply. For an operator whose business depends on receiving new GPUs, that is an existential threat even though it is not a violation. **B.** Three qualifications:
   - (i) Where a D:5 company was the **purchaser or the > 50% primary user**, BIS's "has never been limited" reading of § 744.23 (L606-618) makes the **original** exports since November 2023 potential violations. Continued servicing then risks General Prohibition 10 (§ 736.2(b)(10): "use ... or otherwise service" with knowledge that a violation has occurred). BIS explicitly invites VSDs (L629-631). For these sites continued service is a real enforcement risk, not just a trigger. **B.**
   - (ii) Any new shipment to the site after publication (expansion, spares, replacement servers) needs a licence immediately, because the site "is providing" D:5 access. **A.**
   - (iii) The BIS guidance of 31 May 2026 said bona fide operators need not stop "using ... or servicing" installed items "until further notice". The IFR does not mention that sentence. § 744.24(b)(3) is the most natural candidate for that "further notice", but BIS has not said so. **C.**
3. **Grandfathering.** There is **none in the sense of a permanent exemption.** There are three transitions:
   - (a) the 90-day licence window for legacy service, (b)(3);
   - (b) the 30-day savings clause, for in-transit shipments only (L888-906);
   - (c) a preamble statement that "Bona fide operators ... providing remote access used for 'commercial recommender systems' ... may continue providing these services for 90 days, but must obtain a license following expiration of this period" (L631-639). That conflicts with the (b)(2) exemption. The best reconciliation is that it concerns the **§ 744.23 primary-user layer**, which has no recommender exception (C).
4. **§ 744.24(e) and chips installed before publication.**
   - The (e) notification duty covers only exports "made on or after [publication]" (L1752). It **does not** reach the installed base.
   - The preamble's deeming sentence, "Changes in end-use from a non-prohibited end-use to a prohibited end-use under paragraphs (a)(1) are considered a 'transfer (in-country)'" (L541-545), **does not appear in the regulatory text of (e)** (L1750-1776). The same result follows from the general EAR definition: "transfer (in-country)" includes a change in end use or end user within a country (§ 734.16).
   - So chips installed before publication that **start** serving D:5 above the threshold after publication need a licence immediately (B+).
   - Chips that were **already** serving D:5 before publication fall under (b)(3) only (B).
5. **Drafting errors and ambiguities.**
   - "with 90 days" (L208, L1713).
   - "in-county" (L350, L358, L1559).
   - (b)(1)'s reference to "paragraphs (3) of this section" for "when a destination is designated": (b)(3) is the legacy clause, and designations are in (a)(2). The preamble also says exceptions cannot overcome "(a)(2)" (L477-482), whereas the regulation says "(a)".
   - (b)(3) sits under "Exceptions" but imposes an obligation.
   - (b)(3) mixes "publication date" and "effective date" (they are the same day under DATES).
   - "significant volume" is undefined.
   - The deeming sentence on change of end use appears in the preamble only.
   - The preamble's recommender 90-day sentence contradicts (b)(2).
   - Preamble § VI.A cites "§ 742.6(a)(6)(iii)(1)" (L842).
   - "D;1" (L826, L3734, L3758).
   - "exported from aboard" (L659).
   - The § 762.2 instruction says "paragraph (58)" for (b)(58) (L2046).
   - The OMB number 0694-0096 is used for two collections, plus "0694-XXXX" (L965-984).
   - The 742.6 review-policy amendment is printed under "(iii)(A)(1)" without the (b)(10) prefix (L1312-1316).
   - The Note 1 transistor-count tiers name 2027 and "2029 or thereafter" but not 2028 (L3748-3752). This is an apparent gap; check against the current CFR text, which this IFR may simply be repeating.

### 2.5 Knowledge and the Note 3 red flag

- **"Knowledge"** (§ 772.1) includes "awareness of a high probability" and can be inferred from "conscious disregard" or willful avoidance.
- **Note 3** goes further. To show it lacks knowledge, the exporter "will be expected to obtain and be able to provide sufficient information from the foreign data center regarding that data center's 'know your customer' due diligence checks", including indirect ownership or control by D:5 persons. A refusal or inability is "a red flag that presumptively provides you with 'knowledge'" (L1619-1637). In practice this is a **burden shift** onto the exporter: no KYC file means a presumption of knowledge.
- **Who bears it.** The **exporter, reexporter or transferor** bears it: Nvidia, Dell/SMCI/HPE, distributors, and the data centre itself when it reexports, transfers or changes end use. The preamble says foreign data centres "will be expected to perform robust due diligence" (L455-461). The data centre is liable directly only through its own transfers, or through change of end use once it knows. Its exposure in practice is to the Entity List and TDOs, not civil penalties.
- **Strength.** **Strong on new shipments by large, compliance-conscious sellers.** No major OEM will ship to a data centre without a KYC certification that covers D:5 customers. **Weak on what happens after delivery**: resale of compute through brokers, short-term spot rental, and front companies, because the duty is to collect the data centre's KYC, not to audit its customers' customers.
- **Ownership test.** The operative test is **HQ or ultimate-parent HQ** (L1588-1590). "Control" appears only in Note 3's diligence list. A genuinely Singapore-HQ company with Chinese founders or investors and no D:5 parent is **outside**, unless the "for" prong (training for, or providing models to, a D:5 company) is met with knowledge. This is the biggest scope gap (see 3).

### 2.6 How § 744.23 ("for an entity", > 50%) and § 744.24 (12M TPP) fit together

- **§ 744.23(a)(3)(i)(A)** is an ownership layer. It applies where a D:5-HQ entity is the purchaser (directly or indirectly) or "the exclusive or primary (greater than 50 percent of total compute) remote end user" (L612-618). The test is a **share of the site**: there is no absolute floor, no recommender exception, and the D:5 **presumption of denial** applies (§ 742.6(b)(10)(iii)(A)(2) by its "for an entity headquartered ..." words; § 744.23(d) is not amended here and should be checked).
- **§ 744.24** is an **absolute** threshold (> 12M TPP to D:5 in aggregate), whatever the D:5 share. It has a recommender exception and a stated **case-by-case** policy.
- **Result:**
  - A site where D:5 tenants are a minority but above 12M TPP falls under § 744.24 only, with case-by-case review. A 5% Chinese share of a 100,000-GPU campus is far above 12M TPP.
  - A site that is majority D:5 falls under both, and § 744.23's presumption of denial is the binding one.
  - A small site that is majority D:5 but below 12M TPP is still caught by § 744.23.
- The two layers together leave **no size or share at which serving D:5 is free**, except a minority D:5 share **and** less than 12M TPP. **B+.**

### 2.7 The five-country licence and the US-HQ exclusion

- The exclusion does **not** exempt shipments from § 744.24. Note 1's words limit it to "the license requirements in this paragraph (a)(6)(iii)(A)(1)" (L1285-1286). § 744.24 is "In addition to the license requirements set forth elsewhere" (L1556-1558). **A. Confirmed.**
- Microsoft, Oracle or AWS in Malaysia need no five-country licence (with monthly reports), but they still need a § 744.24 licence to supply any site that serves D:5 above 12M TPP. They must also settle legacy D:5 service within 90 days.
- Non-US, non-Chinese operators in the five countries (YTL, DayOne, Bridge, Singtel and local neoclouds) need **both** a five-country licence for every new shipment and § 744.24 clearance. The five-country application gives BIS a natural point at which to impose customer conditions.
- Operators in other countries (Japan, Korea, India, Europe, Australia) face no destination licence. Only the § 744.24 and § 744.23 knowledge-based controls apply to them. They are covered in law but watched less.
- The **monthly** § 743.10 reports cover chip shipments, not tenants. They help BIS track installed bases; they are not tenant monitoring.

### 2.8 How narrow is the recommender-system exception

It is very narrow. The definition is an "SI tool **exclusively designed and exclusively used** to rank, filter, or suggest commercial products, services, or content ..."; it "does not include any SI system designed or used to generate novel text, image, audio, video, software, or other content ... or any system that incorporates such model, regardless of whether the system also performs recommendation functions" (L1723-1735). The exemption applies only "when the computing power access is **only** being provided for" such a system, and requires a report naming the D:5 company and the TPP, which goes to the ERC (L1682-1707).

So a dedicated TikTok, Douyin or Taobao recommendation cluster qualifies. A cluster that also trains or serves an LLM (including LLM-based ranking, or generative ads) does not, and neither does mixed use. The report goes to the Entity List committee, which is a deterrent in itself. **A.** For a model of Chinese **lab** compute, the exception removes almost nothing (0-5%). It matters for ByteDance's offshore estate as a whole.

### 2.9 Licence review policy

- **§ 744.24(c): "case-by-case basis"** (L1717-1719). No factors are given. The preamble adds only that the control exists to "undermine" D:5 entities' ability to access significant compute (L222-226) and that "providing computer power access at this level or greater will allow for training or running of advanced SI models" (L390-392). Those statements of purpose lean towards denial.
- **Contrast with § 742.6(b)(10)(iii)(A)(2)**: presumption of denial for D:5 and Macau "or for an entity headquartered or with an ultimate parent headquartered" there. The one exception is case-by-case for H200-class chips (TPP < 21,000, bandwidth < 6,500 GB/s) going to China.
- **The overlap sentence:** "If the license application meets the criteria of more than one licensing policy, then this licensing policy and its requirements will be applied" (L1348-1350). A § 744.24 application to supply a site that serves D:5 "for" D:5 companies arguably also meets the (A)(2) criterion of "for an entity headquartered ... in D:5", which would import the presumption of denial. The point is open. **C, and consequential.**
- **Policy coherence:** BIS licenses physical H200 exports to China case by case. A coherent outcome would license **Hopper-class remote access** (H100/H200 TPP ≈ 15,830 < 21,000) on similar conditions and deny Blackwell and later parts. This is a plausible approval pattern (C).
- **BIS's own estimate of about 100 new licences a year** (L976) points to very few approved remote-access arrangements.

### 2.10 The § 744.24(b)(1) cross-reference

"Except as noted by BIS when a destination is designated under paragraphs (3)" (L1678-1680) points at the legacy clause. The intended target is (a)(2), the is-informed or destination designation. In effect, **no licence exception is available** unless BIS later says otherwise. **B.**

### 2.11 Legal basis and exposure to challenge

- **Hook:** ECRA § 1753 (50 U.S.C. 4812) and § 1754(a)(1)-(16) (50 U.S.C. 4813) on "exports, reexports, and transfers (in-country)" (L921-934). The rule never claims to control the **service**. It controls shipments into data centres, and changes of end use deemed to be transfers. This fits the view in the export-control bar that remote access as such needs new legislation; the Remote Access Security Act passed the House 369-22 in January 2026 and is pending in the Senate.
- **Procedure:** IFR with no notice and comment under ECRA § 1762(a) (50 U.S.C. 4821(a)) (L935-937; L1040-1044). § 4821(a) also exempts ECRA functions from APA §§ 551, 553-559 **and 701-706**, which closes most APA judicial review. A challenge would have to be ultra vires or constitutional. Comments are due 60 days after publication.
- **Vulnerable points:**
  - (i) Any attempt to treat **continued service with pre-rule chips** as a violation. There is no export or transfer, so this is ultra vires risk. BIS seems to have avoided it with the "face future export restrictions" wording.
  - (ii) The retroactive reading of § 744.23 "for an entity" (> 50% user) for conduct since 2023. This is a fair-notice and due-process argument in enforcement, not a facial challenge.
  - (iii) The "providing SI models to a D:5 company" prong is in the preamble only. It is a vagueness and notice problem if enforced.
  - (iv) The press release says the rule was "written by and at the direction of" Treasury and the NSC. A delegation argument is conceivable but weak, because the Secretary of Commerce makes the determination (L392-396). The reasoning "I have never seen a BIS rule that was not written by BIS" (McGuire) is political, not legal.
- **Overall: low risk of being enjoined** (B).

### 2.12 Foundry and OSAT changes

- Note 1 to 3A090.a paths b./c. let a fab or OSAT certify an "applicable advanced logic IC" as not 3A090.a by transistor count: < 30B, or < 35B/40B without HBM. These paths are **now closed** to designers located in, or whose ultimate parent is HQ in, D:1, D:4 or D:5 **or the five countries** (L815-832; L3732-3781). Such designers can only use path a.: approved designers (supp. 6 to part 740) or authorised designers (HQ in Taiwan, A:1 or A:5 and not D:5-linked; after 31 Dec 2026, also an approved-designer application). Designers in Malaysia, Singapore, Thailand, Indonesia, Brazil and the D:1/D:4 countries are not A:1 or A:5, so in practice they must become **approved designers or get a licence**.
- New § 744.23(a)(3)(i)(C) (L1530-1538) makes this a standalone **worldwide licence requirement on the fab or OSAT** for chips from non-approved, non-authorised designers.
- **For Chinese designers:** mainland designers were already excluded from b./c. as D:5. What changes is that **Chinese-linked design shells in Singapore or Malaysia** lose the transistor-count route. Their ≤ 16/14 nm logic dies at TSMC, Samsung or SE Asian OSATs are presumed 3A090.a and need a licence. **B+.**
- **Side effect:** D:4 includes Gulf states and, on my reading of supp. 1 to part 740, Israel. Note 1 b./c. has no A:5/A:6 carve-out, so designers there may also lose the path. Medium confidence; check the country-group tables.

### 2.13 What the rescissions loosen

- **AI Diffusion rule** (country tiers, worldwide RS licence, AIA, LPP, Data Center VEU, 4E091): BIS had not enforced it since May 2025 (L84-90). **In practice nothing changes**; this mostly formalises the status quo.
- **Model weights (4E091 and the § 734.9(l) FDP):** controls on exporting closed frontier-model weights to China are **formally gone**. BIS says destination and end-use controls will cover the concern instead (L672-681). **This is the one rescission that loosens something relevant to China**: transfers of weights, not compute. It was unenforced anyway.
- **LPP and AIA removal** tightens the five countries, where no small-quantity exception remains. VEU removal takes away a trusted-data-centre fast lane but adds no China access.
- **Worldwide RS licence removal:** the D:5-HQ ownership licence is preserved by moving it to § 744.23(a)(3) (L549-588). It is neutral for China. Countries outside D:1/D:4/D:5 and the five (Japan, Korea, India, Europe and others) now face **no destination licence**. That is a de jure loosening for third-country neoclouds relative to the paper AI Diffusion rule, offset by § 744.24's worldwide end-use control.

---

## 3. Loopholes and evasion routes, ranked by rented compute that could flow through them

1. **Non-D:5-HQ fronts and relocated labs (largest).** The operative test is HQ or ultimate-parent HQ. A Singapore- or Malaysia-HQ company, Chinese-founded or Chinese-funded but with no PRC parent, is outside unless BIS proves knowledge of "training for / providing models to" a D:5 company, a test that sits in the preamble. Note 3 asks for diligence on "control", but a pure control link without HQ or parent does not trigger (a)(1). Relocations of the Manus kind, and brokers such as Megaspeed, can carry frontier-scale clusters. Megaspeed alone reportedly procured billions of dollars of Nvidia chips. Volume: potentially large. Friction: Entity List exposure, and US-HQ clouds refusing them. Expect BIS to use is-informed letters and the Entity List rather than rule text.
2. **Brokers, resellers and spot markets.** The data centre's KYC sees the reseller, not the end user. The "for" prong needs the data centre's knowledge. Short-term, multi-tenant GPU marketplaces are hard to police. This suits inference and fine-tuning; it is costly for pretraining. Volume: moderate.
3. **The installed base at Chinese-owned or Chinese-majority offshore sites (legacy, de facto grandfathering).** For sites that already serve D:5, (b)(3)'s consequence is "future export restrictions". Chinese-owned sites already face a presumption of denial on new chips, so the threat costs them little. Running installed Hopper and Blackwell fleets to end of life (3-5 years) is not, on the text, a new violation, subject to the GP10 risk for sites bought in violation of § 744.23. Volume: depends on how much capacity Chinese operators **own** offshore. J.P. Morgan counts about 3.8 GW of Malaysian pipeline tied to Chinese operators (by operator, not tenant). Much of the **rented** pool, however, is third-party owned (DayOne, Bridge, Aolani, Oracle), and those owners do care about future supply. Moderate to large for the owned slice, small for third-party sites.
4. **US-located data centres.** These are entirely outside the rule (2.3). A Chinese tenant in a US neocloud or colocation site needs no licence. Alibaba is reportedly a tenant at an Atlanta project. Friction: political and reputational, CFIUS/ICTS, and possible IaaS KYC rules. Volume: small today, but it is the legally cleanest route.
5. **Splitting below 12M TPP across unlinked, separately operated sites.** Each site holds fewer than about 759 H100 or 201 GB300 for all D:5 tenants together. This works for inference and fragmented RL or eval workloads. Pretraining needs co-located clusters, and federated cross-site training would be "unified whole" linking. § 744.23 still catches sites where the D:5 share exceeds 50%. Volume: small to moderate, mostly inference.
6. **Sub-threshold chips (H20 and similar)** are outside both controls. Combined with the H200 case-by-case channel into China, this is a **substitution** route rather than evasion. Its volume belongs in the model's alternatives, not in leakage.
7. **Weakly monitored jurisdictions** (Japan, Korea, India, Middle East, Europe, Australia). § 744.24 applies, but there is no five-country licence or § 743.10 visibility. Moonshot reportedly used a European neocloud. Volume: moderate. Enforcement depends on exporter KYC.
8. **Recommender-system labelling.** Narrow and reported to the ERC, so small for lab compute. Its main risk is mislabelling mixed clusters.
9. **Licence approvals** (case-by-case, especially Hopper-class). This is a legal channel, not evasion; it is in the parameter table.

---

## 4. Parameter table

Pool definition assumed: compute that Chinese AI labs (D:5-HQ) **rent outside China**, measured in capacity terms, at 2026 contract levels.

| Quantity | Low | Central | High | Text basis | Grade |
|---|---|---|---|---|---|
| **Share of the rented offshore pool in scope** (§ 744.24 ∪ § 744.23) | 0.70 | **0.85** | 0.95 | Aggregate over all D:5 tenants per site (L1584-1590); threshold ≈ 759 H100 / 201 GB300; worldwide outside the US; inference included. Out of scope: US-sited capacity, sub-threshold sites, H20-class chips, true non-D:5-HQ fronts, exclusive recommender clusters | B (share split is C) |
| — of which outside because the site is **US-located** | 0.02 | 0.05 | 0.12 | No export hook (L622) | B (law) / C (size) |
| — of which outside because of **recommender** use (lab compute) | 0.00 | 0.02 | 0.05 | "exclusively ... exclusively" (L1723-1735) | A (law) / C (size) |
| **Formal grandfathering** (lawful continued D:5 service with no licence) | 0 | **0** | 0 | (b)(3) requires a licence within 90 days; savings clause covers in-transit only (L888-906) | A |
| **De facto continuation of existing leases past day 90 without a licence** (share of in-scope legacy capacity) | 0.10 | **0.25** | 0.45 | The consequence is "future export restrictions", not a violation (L1713-1715). The share is high at Chinese-owned sites and low at US-HQ and third-party sites that depend on future chip supply. The 31 May "until further notice" relief has not been expressly withdrawn | C |
| **Time to cut, existing leases** | 1 month | **3 months** (≈ day 90 after FR publication, about mid to late Feb 2027) | 9-12 months | (b)(3) deadline; US-HQ providers likely terminate or fence early; litigation-free | A for the deadline / C for behaviour |
| **Time to cut, new deals** (new shipments, new tenants on existing chips) | 0 | **0-0.5 month** | 3 months | (a)(1) in force on publication; change of end use = transfer under § 734.16 and the preamble (L541-545); the (e) flow-down applies to shipments on or after publication. The high case is parties reading (b)(3) as a general 90-day window | A- / B |
| **Licence approval share** (compute-weighted, D:5 service above 12M TPP) | 0.00 | **0.10** | 0.35 | Case-by-case with no factors (L1717-1719). The overlap clause may import the D:5 presumption of denial (L1342-1350). § 744.23 majority-D:5 sites face a presumption of denial. BIS expects about 100 licences a year (L976). The high case is Hopper-class remote access licensed on H200 policy (TPP < 21,000) | C |
| **Enforcement leakage** (share of in-scope compute still reaching D:5 via fronts, brokers, splitting and weakly monitored jurisdictions, years 1-2) | 0.10 | **0.25** | 0.45 | Knowledge standard plus the Note 3 burden shift (L1619-1637), which is strong at the point of sale and weak after delivery; HQ test not control test (L1588-1590); is-informed and Entity List tools ((a)(2)); BIS evasion warning to host countries (L60-70) | C/D |
| **Net share of the pool removed by year-end 2027** (derived: scope × (1 − approval) × (1 − leakage), legacy tail phasing in) | 0.35 | **0.55-0.60** | 0.80 | Combination of the rows above | C |

Notes for the modeller:
- If the model's rented pool includes **H20-class** rentals, they are 100% out of scope.
- The B300/GB300 conversion is FP4-based (60,000 TPP). Use 40,000 as a sensitivity.
- Re-anchor every date to the actual FR publication date.

---

## 5. Commentary and press, checked 16 Nov 2026 (rule day)

No client alerts from Akin, Wiley, Covington, Mayer Brown, Sidley or Baker McKenzie on this IFR were indexed yet, and no CSIS, IFP, CNAS or SemiAnalysis piece on the rule itself. What was available:

| Source | Claim | Agrees with this reading? |
|---|---|---|
| TechCrunch, 16 Nov — https://techcrunch.com/2026/11/16/us-tightens-ai-chip-export-controls-to-deter-chinese-companies-from-accessing-compute-remotely/ | Applies to "data centers or networks that can supply more than 12 million TPP", about 750 H100/H200; covers intermediaries | **Partly wrong.** The test is TPP **provided to D:5 companies**, not the site's capacity. The 750 figure is right (758-759) |
| The Next Web — https://thenextweb.com/news/us-remote-access-ai-chips-rule-china-singapore-malaysia | Effective on publication; 60-day comments; 90 days for existing service; "US-headquartered companies are exempt if they file monthly reports"; quotes C. McGuire (CFR) that loopholes remain "including some covering activity inside the US" | Mostly agrees. **Misleading** on the US-HQ exemption, which covers only the five-country licence, not § 744.24 (2.7). Agrees on the US loophole (2.3) |
| The Hill — https://thehill.com/policy/technology/6222897-bis-limits-remote-computing-exports/amp/ | The rule "takes effect in 90 days" | **Wrong.** Effective on FR publication; 90 days is only the legacy-service licence deadline |
| Bloomberg, 16 Nov — https://www.bloomberg.com/news/articles/2026-11-16/us-moves-to-limit-remote-access-to-advanced-ai-chips (paywalled; seen only through a search summary) | "Data center operators in Singapore, Malaysia, Thailand, Indonesia and Brazil will need a US license before receiving" chips | **Incomplete and possibly misleading.** The five-country licence falls on the exporter, reexporter or transferor; US-HQ consignees are excluded; and the § 744.24 data-centre control is **worldwide**, not five-country. Unverified, because of the paywall |
| IBTimes — https://www.ibtimes.com/us-restricts-china-remote-access-ai-chips-3809815 | Linked and digitally linked sites aggregate; 90 days; change of end use after export is covered; recommender exception with reporting | Agrees |
| 456x Research (Substack) — https://456xresearch.substack.com/p/us-rules-put-remote-compute-under | Site-level test; about 760 H100; a 50-100 MW contract is 30-60 times the limit; "applies globally ... US and Europe"; the two 90-day clauses are unreconciled | Agrees on the site-level test and the 90-day conflict. **Wrong that US facilities are covered.** Its multiple understates: GB300 counts against an H100-based threshold |
| BERI — https://www.beri.net/article/bis-remote-access-rule-ai-chips-12-million-tpp-data-center-license-singapore-malaysia-indonesia-thailand-brazil-monthly-reporting-gpu-capacity-contracts | Aggregated across all restricted tenants; 333 B200 / 222 B300; recommender timing "inconsistent"; the 31 May guidance lets installed chips run "until further notice", so existing deployments are a gap | Agrees on aggregation, conversions and the inconsistency. On the installed base it is **less hawkish** than this reading: I read (b)(3) as BIS's likely "further notice", though BIS has not said so (2.4(iii)) |
| BIS guidance, 31 May 2026 — https://www.bis.gov/media/documents/bis-guidance-may-31-2026.pdf (via Holland & Knight https://www.hklaw.com/en/insights/publications/2026/06/bis-publishes-guidance-license-requirements-advanced-computing-items, Greenberg Traurig, Baker McKenzie https://sanctionsnews.bakermckenzie.com/bis-clarifies-that-license-requirements-for-advanced-computing-items-to-country-group-d5-and-macau-headquartered-entities-remain-in-force-despite-ai-diffusion-rule-non-enforcement/) | The worldwide D:5-HQ licence has stayed in force since November 2023; bona fide data-centre operators need not stop using or servicing installed items "until further notice" | Consistent with the IFR's § 744.23 conforming change (L580-588) |
| AI Weekly / Baker McKenzie view, as reported — https://aiweekly.co/alerts/commerce-drafts-rule-to-shut-chinas-remote-ai-chip-access | BIS lacks statutory authority over remote access as such | Consistent: the IFR avoids this by hooking on transfers, which is why the legacy clause threatens "future restrictions" rather than penalties |
| Carnegie (May 2026) — https://carnegieendowment.org/research/2026/05/the-geopolitical-debates-over-controlling-cloud-compute | US-sited cloud leases to Chinese firms are not exports | Agrees (2.3) |

### Chinese offshore capacity against the threshold

Every reported arrangement is **far above** the 12M TPP threshold.
- **ByteDance:** about 36,000 B200 through Aolani Cloud in Malaysia (WSJ, March 2026, secondary reports, e.g. https://theonlinecitizen.com/2026/03/13/byte-dance-deploying-36-000-nvidia-b200-chips-in-malaysia-for-us-2-5-billion-ai-push-wsj-reports). That is about 1.3 × 10⁹ TPP, ≈ 108 times the threshold. ByteDance is also the anchor tenant at Bridge Data Centres in Johor (https://the-decoder.com/bytedance-secures-access-to-nvidia-blackwell-cluster-in-malaysia-circumventing-us-export-ban-on-china/). The WSJ reportedly identified ByteDance as the client behind about 70% of DayOne's revenue. SemiAnalysis (via 456x) puts its overseas Nvidia clusters in Singapore, Johor and Batam at "more than 100 MW".
- **Alibaba:** reported to route LLM training to SG and MY sites (FT, via secondary reports) and to lease from Megaspeed. No GPU count was found, but at any reported scale it is above the threshold.
- **Tencent:** no Southeast Asian figure found. A reported Oracle lease of about 100,000 chips, worth about $7B, was cancelled (location unspecified).
- **Aggregate:** SemiAnalysis projects Chinese hyperscalers' overseas leased capacity at about 4 GW by 2029. J.P. Morgan counts about 3.8 GW of Malaysian pipeline tied to Chinese operators. 4 GW is roughly 3 million H100-equivalents, or about 4,000 times the threshold.

The figures are from secondary or aggregator sources and should be treated as order-of-magnitude. The conclusion, that Chinese offshore lab compute is overwhelmingly in scope, does not depend on their precision.
