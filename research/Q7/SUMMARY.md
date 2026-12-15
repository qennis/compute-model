# Q7 summary: China's HBM back end

**The record.** 394 claims in `claims.csv`:
- Team A: A 45, B 7, C 58, D 5.
- Team B: A 85, B 7, C 51, D 1.
- Team C: A 85, B 13, C 37.

**Limits.**
- 16-26 claims were accepted on excerpts or behind paywalls.
- Round 2 stopped at search-budget and site-access limits.
- Back-end consumables were not examined.
- Q3-D-### claims cited here are in Q3's verdict files.

Proposed model rows are in `model_handoff.md`.

## Known, by grade

**A (primary documents)**
- **Tongfu Nantong 高带宽存储芯粒 line** (EIA, Nov 2024; reposted June 2025). This is the only Chinese HBM back-end tool table.
  - Capacity and tools: 36,000 wafers/yr; 100 tools, incl. 5 热压键合机, 1 temp bonder, 1 grinder, 29 metrology/inspection (Q7-A-001..009, Q7-A-105).
  - Reading the capacity as ~3k DRAM wafers/month is a derivation (C).
  - No vendor or origin column. The dry etch, PECVD and plating steps have no tool row.
  - No NCF in the materials list, so the line is not TC-NCF; reflow vs TC-CUF is undetermined (Q7-A-104, C).
  - Customer and current status: unknown.
- **CXMT.** Two prospectus drafts and Q3's check of later filings say packaging is outsourced and contain no HBM text (Q7-A-010, Q7-A-101/102; Q3-D-017). The Pudong entity 芯浦天英 has an EIA registry entry, is not a listed subsidiary, and its legal representative shares a *name* with CXMT's Shanghai subsidiary's (Q7-A-103/106).
- **Tongfu's other plans.** Its 2026 planned equipment for four non-HBM projects is ≥76% foreign brand by value: JP 42%, US 12%, SG 12%, KR 4%, CN 18% (Q7-A-086). It reports no HBM line in its own filings (Q7-A-107/108). **No HBM line in the record has an observed vendor mix.**
- **SJ Semi** has not entered HBM-type stacking (Q7-A-110).
- **Controls in force (13 Oct 2026).**
  - Only TSV etch/reveal has a parameter control, in the US (Q7-B-035/036) and Japan (Q7-B-054).
  - Bonders and thinners (3B991, or EAR99 for bonders) are still reachable today, fact-dependently:
    - foreign-direct-product and zero de minimis rules at FN5 XMC/SwaySure and at advanced-node facilities (Q7-B-039..043, Q7-B-046/047);
    - 744.23 (Q7-B-045);
    - US-person servicing (Q7-B-061).
  - In the reach matrix, current US reach is "yes" for K&S/KLA/AMAT/Lam tools and "ambiguous" for Hanmi, ASMPT, Besi, DISCO and TEL.
  - The Korean, EU and Dutch lists showed no back-end entry in the sources opened. The Korean annex text was not opened (C).
  - CXMT, Tongfu and JCET are not Entity-Listed (Q7-B-049/050).
- **Domestic vendors.**
  - Hwatsing CMP is a baseline tool on "some domestic HBM and other advanced-packaging lines" (Q7-C-027).
  - KingSemi's temporary bonder is starting a volume ramp (Q7-C-038).
  - Hwatsing thinning: ~72/yr capacity against a 39-unit backlog plus >60 intent orders, which by its own account no longer covers orders; in validation at XMC (Q7-C-096/098).
  - Quick's TC bonder is sampling (Q7-C-016). PrecixioNext claims volume TCB for CoWoS, not HBM (Q7-C-086, C).
  - No filing names CXMT's HBM back end as a buyer.

**B**
- XMC: a planned retrofit of ~16 tools for ≥3k stacked wafers/month by wafer-to-wafer stacking (Q7-A-026).
- YMTC: ~45% domestic "adoption rate" ~3.3 years after its Entity Listing, base unstated (Q7-C-134).

**C**
- **CXMT HBM wafer starts.** One SemiAnalysis path: 5k / 30k / 55k / 100k per month at end-2025 / 2026 / 2027 / 2028 (Q7-A-094). Separate stories: 50k (Q7-A-043) and a 60k target (D).
- **Yields.** 35% × 70% ≈ 25% (SemiAnalysis); 30% × 70% = 21% under a 25% headline (ChosunBiz) (Q7-A-095/092).
- **Hanmi.** Reportedly delivered ≥2 TC bonders in 2024 to one unnamed Chinese memory firm, which was still testing with no reorder (Q7-A-032). The CXMT attribution rests on Ajunews's reading of paywalled SemiAnalysis. Hanmi said in June 2025 that CXMT is not a customer (Q7-A-090).
- **Korean-origin imports into China, 2025:** at most 40-190 TC-bonder-equivalents within 251 units on a mixed line (Q7-A-091, A-025). Adequacy unknown.
- **Shanghai, two unlinked items.** A 2024 plan for Pudong (RMB 17.1bn investment floor, "estimated" 30k wafers/month, deadline July 2026, no evidence of completion; Q7-A-100). Reuters' "existing" HBM packaging facility, with no capacity or entity named (Q7-A-098).
- Every bill-reach reading.

**D**
- HBM bonder UPH.
- TSV etch and deposition tool counts.

## Does the bill reach bonders and thinning tools?

**Facility layer: yes on the face of all four texts, with conditions.**
- **Where.** CXMT-owned lines (Q7-B-018/021). China-HQ facilities producing advanced-node ICs, where 772.1 counts stack density and assembly (Q7-B-022/092/093). In the record that means Tongfu Nantong (observed) and XMC (planned); JCET, SJ Semi and SwaySure lack stacking evidence.
- **What.** Every "applicable item" is barred and servicing needs a licence, with no sufficiency test (Q7-B-017..020). "Applicable" means >0% US content or any IC presumptively made with EAR-subject technology. The House texts say "controlled" content, which excludes part-744-only items (Q7-B-105).
- **When, for non-US tools.** Korean, Japanese, Singapore and Dutch tools are reached only after the ally trigger: ally certification, or a US extension (Q7-B-023..026, Q7-B-095).
- **Caveats.**
  - HR8170's joint-venture cross-reference is broken (Q7-B-020).
  - HouseSub's CXMT-entity limb is ambiguous (Q7-B-019).
  - A fab-only reading of "production" is possible (Q7-B-022).
  - ACM's China-made tools are ambiguous in three texts.

**Countrywide layer.**
- TSV etch and deposition are floor items in S4281, SA6691 and HR8170.
- Other back-end tools are ambiguous under two open readings:
  - **(a) Floor clause.** Every EAR-subject tool is a floor item if "any destination" means one (S4281, HR8170, HouseSub; not SA6691) (Q7-B-097, Q7-B-010).
  - **(b) Sufficiency test.** 75% of country-of-concern demand plus customer indifference (Senate), or an undefined "high volume" (House) (Q7-B-013/014/016). CMP comes closest: ~39% national localisation (Q7-C-082, C), and up to 90%+ of purchases at some fabs (Q7-C-101). No source puts bonders or grinders near 75%.

## Readiness of substitutes
+1-year central fill rate, verifier-adjusted (`domestic_substitutes.csv`):

| Step | +1 yr |
|---|---|
| CMP | 0.85 |
| Temp bond | 0.7 |
| TSV fill | 0.6 (ACM is Entity-Listed) |
| Deposition | 0.5 |
| TSV etch | 0.4 (no HBM qualification on record) |
| Thinning | 0.3 |
| Dicing | 0.3 |
| Metrology | 0.25 |
| Test | 0.15 |
| TC bonders | 0.1 |
| MR-MUF molding | 0.05 |

Qualification lags: 6-24+ months for a first tool, 3-24 for a repeat (Piotech, front-end deposition, A; apply with caution).

## Chokepoint? Evidence both ways

**For:**
- No domestic TC bonder or HBM-grade grinder is qualified on an HBM line, and domestic thinning delivery capacity is short.
- Generic packaging tools are ≥76% foreign.
- Documented stacking capacity (~3k) is far below the 30k path (D).
- Under the bills, covered HBM facilities lose foreign tools once triggered.

**Against:**
- Current rules reach non-TSV back-end tools only fact-dependently.
- Tongfu's line is not TC-NCF, so other bonding tools may serve (unevidenced at HBM).
- CMP, temporary-bond, plating and deposition substitutes are in production.
- Both yield stories put most loss at front-end die acceptance. ChosunBiz also cites TSV and stacking know-how (C).

**Neutral:**
- HBM scarcity in China (Ascend +20-50%, cause unattributed; Q7-A-081).
- The two Shanghai items.
- The Hanmi dispute.

## Biggest uncertainties
1. HBM bonder UPH.
2. Who stacks CXMT's HBM, on what tools. Hana and SemiAnalysis name Tongfu (Q7-A-042/096); Tongfu's filings show nothing (Q7-A-107/108).
3. US content in non-US tools, and the timing of the ally trigger.
4. Which constraint binds CXMT's HBM output.
5. Qualification of domestic TC bonders and HBM-grade thinning tools.
