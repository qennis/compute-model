# Model handoff: HBM back-end rows (Q7)

This file proposes values for `params/china_hbm.csv` and for the HBM rows of `ASSUMPTIONS.md`. **The model itself has not been edited.**

Conventions:
- Each proposed row gives low | central | high, a grade, and the claim_ids behind it.
- Claim_ids point to `claims.csv`. Q3-D-### ids point to Q3's verdict files.
- Grades follow `work/BRIEF.md`:
  - A: primary document.
  - B: two independent secondaries, or one strong secondary.
  - C: a single secondary, or a derivation.
  - D: unsourced.
- "Keep" means Q7 found nothing new.
- Revised 2026-10-16 after `work/CHECK.md`; see `work/CHECK_RESPONSE.md`.

## 0. Structural findings

### 0.1 Under the bill, the facility layer decides reach (Team B; legal readings are grade C)

**Which facilities are covered**
- Any CXMT-owned line (Q7-B-018/021).
- Any China-HQ facility that produces advanced-node ICs. 15 CFR 772.1 measures stacked-DRAM density over the stack footprint, and counts assembly as "production" (Q7-B-022/092/093).
- In the record, the China-HQ HBM stacking sites are Tongfu Nantong (observed; Q7-A-001) and XMC (planned; Q7-A-026). JCET, SJ Semi (has not entered stacking; Q7-A-110) and SwaySure have no stacking evidence, so they are hypothetical cases.

**What happens at a covered facility**
- Every "applicable item" is barred. Servicing needs a licence. There is no sufficiency test (Q7-B-017..020).
- "Applicable item" means anything that is or can be made subject to the EAR: more than 0% US content, or any IC presumptively made with EAR-subject technology.
  - The House texts say "controlled" content, which excludes items licensable only under part 744 (Q7-B-105).

**When it applies to non-US tools**
- US-origin tools: unconditional, regulations due in 150 days (240 days in HouseSub).
- Korean, Japanese, Singaporean and Dutch/Austrian tools: only after the ally trigger. The trigger is either a certification that the ally controls these items itself, or a US extension of jurisdiction (Q7-B-023..026, Q7-B-095).

**Caveats on this reading**
- HR8170's joint-venture limb has a broken cross-reference. Reach to OSATs therefore rests on limb A or the undefined "at the direction of" (Q7-B-020).
- HouseSub's CXMT-entity limb is ambiguous (Q7-B-019).
- A court could read "production" as fab-only (Q7-B-022).
- China-made ACM tools are "ambiguous" in three of the four texts (reach_matrix).

**Countrywide layer (sites that are not covered facilities)**
- TSV etch and TSV deposition are floor items.
- Other back-end tools fall under one of two open readings, both labelled ambiguous:
  - (a) the existential "already licensed to any destination" floor clause, which would make every EAR-subject tool a floor item in S4281, HR8170 and HouseSub (Q7-B-097; SA6691 has no such clause, Q7-B-010);
  - (b) the sufficiency test (Q7-B-013/014/016).

### 0.2 Current law (eCFR 13 Oct 2026): non-TSV back-end tools are not parameter-controlled, but they are reachable, depending on the facts

**Parameter controls**
- Only TSV etch (3B001.c.4, Q7-B-035) and reveal etch (3B001.c.3, Q7-B-036) are controlled by parameter.
- Japan lists TSV etch (Q7-B-054).
- Thinning sits in 3B991.b.1.k.1, which is AT-only (Q7-B-039).
- Bonders are 3B991.b.3.a/b or EAR99, unresolved (Q7-B-040).

**Hooks that reach these tools today**
- (i) The FN5 foreign-direct-product rule (734.9(e)(3), whose product scope includes 3B991) and the zero de minimis rule (734.4(a)(9)). These apply at XMC and SwaySure, both FN5 (Q7-B-046/047), and at China-HQ advanced-node facilities where the exporter has knowledge. The tool must be a direct product of US technology or contain a US-origin Cat 3/4/5 IC (Q7-B-042/043/053; Q7-B-039/040 for thinners and bonders by name).
- (ii) 744.23(a)(2)(i): any EAR-subject item going to an advanced-node facility (Q7-B-045).
- (iii) 744.6(c)(2): US persons need a licence to service any item, even one not subject to the EAR, at such a facility (Q7-B-061).

**How the reach matrix rates current US reach**
- "Yes" for K&S bonders, KLA/Onto metrology, and AMAT/Lam deposition and ECP.
- "Ambiguous" for Hanmi/Hanwha/SEMES, ASMPT, Besi, DISCO/Accretech and TEL.
- No public source states whether non-US tools contain US content. Only K&S self-declares (Q7-B-063). The others' filings are silent (Hanmi Q7-B-069, ASMPT Q7-B-087, Besi Q7-B-076, SUSS Q7-B-074): that shows an absence of statements, not an absence of content.

**Foreign lists**
- No back-end entry was found in the Korean (Sept 2026), EU or NL lists, in the sources that were opened (Q7-B-098..104, Q7-B-109, Q7-B-057; C).
- The Korean annex text was not opened.
- NL 3B802.c covers patterned-wafer inspection on the front end.

**Implication for "current controls" scenarios**
- Do not hard-code `hbm_bond` and `hbm_thin` as uncut. Use two cases:
  - (a) Fully uncut: no US content, no knowledge.
  - (b) An FN5/advanced-node sub-case. US-content tools at XMC/SwaySure, and US-person service at advanced-node HBM facilities, are already cut. This case is consistent with §7's `hbm.pre_cut.US`.
- Grade C; ambiguous.

### 0.3 What binds CXMT's HBM output is not measured

- Both yield stories put most of the loss at front-end die acceptance: SemiAnalysis 35% vs 70% (Q7-A-095); ChosunBiz 30% vs 70% (Q7-A-092).
- ChosunBiz also blames TSV and stacking know-how. TSV etch, deposition and CMP are part of the brief's "back end". The front/back split is the verifier's reading (C), and it is not a statement that the back end is slack.
- Wafer allocation to HBM is a choice that grows under government pressure (Q7-A-094).
- Stacking capacity is poorly documented (Q7-A-054, D), and HBM UPH is unsourced.

## 1. Installed base at t = 0 (2027Q1): `hbm_*.N_W0`

All placeholders are currently 100. Each count is N = W × r.

**W: China's HBM DRAM wafer starts, in units of 10k wafers per month: 1 | 3 | 6.**
- Low (1): below the SemiAnalysis path's 30k at end-2026. That path is one analyst's, and starts from 5k at end-2025 (Q7-A-094).
- Central (3): 30k at end-2026 (Q7-A-094, C).
- High (6): CGSI's 60k for all Chinese players at end-2026 (Q7-A-046, C). This is a national scope, which matches a national fleet, with Q7-A-043's 50k for CXMT alone.

**r: tools per 10k wafers per month.** The full recomputation is in `tools_by_fab_step.csv`.

| Row | Placeholder | Proposed | Grade | Derivation (r at each end) |
|---|---|---|---|---|
| `hbm_bond.N_W0` | 100 | **6 \| 25 \| 90** | C | Attaches per 10k wafers = 10k × 575 dies × die yield. Bonders = attaches ÷ (UPH × 600 h). **Low:** r = 5.6 (yield 35%, 600 UPH) × W 1. **Central:** r = 8.4 (35%, 400 UPH) × W 3 = 25. The 35% is the HBM-specific front-end yield (Q7-A-095); at 45% (CTS) r = 7.2-10.8. **High:** r = 14.4 (45%, 300 UPH; UCLA demonstrator >300 UPH, Q7-A-111) × W 6 = 86, rounded to 90. The Tongfu-implied rate is 400-600 attaches/h (Q7-A-007). TC-CUF can exceed 1,000 UPH (Q7-A-115), which would lower r. At 100 UPH (unsourced) the high end would be 259. Tongfu's raw ratio is 16.7 per 10k (Q7-A-053). **UPH is the unsourced driver (Q7-A-052, D).** |
| `hbm_thin.N_W0` | 100 | **1 \| 5 \| 20** | C | r = 0.83 (20 WPH, Accretech, Q7-A-056) / 1.67 (10 WPH) / 3.33 (Tongfu: 1 grinder per 3k wpm, Q7-A-004). Multiplied by W 1 / 3 / 6. |
| `hbm_metro.N_W0` | 100 | **20 \| 90 \| 580** | C (high end D) | Tongfu has 29 inspection/metrology tools for 3k = 96.7 per 10k (Q7-A-006, A). Assumed scale economies give 20 / 30 per 10k for low / central. Multiplied by W 1 / 3 / 6. TSV-side metrology is excluded. |
| `hbm_tsv.N_W0` | 100 | **2 \| 5 \| 15** | D | No sourced TSV-etch WPH (Q7-A-076). This is B21's own 2-10, widened. |
| `hbm_depo.N_W0` | 100 | **3 \| 8 \| 20** | D | No sourced WPH. ECP takes up to 8 chambers (Q7-A-058, A). B21 gives 2-15 per sub-step. |

The ratio between groups is the most robust result. On Tongfu's evidence: metro ≫ bond > thin.

## 2. Vendor / lever shares (Quinn decision 7, from B21: TSV etch US 0.5 / JP 0.1; deposition US 0.5 / JP 0.12; metrology US 0.45 / JP 0.1; thinning JP 0.85; bonders JP 0.15 / US 0.03)

**Tongfu's brand-country split (Q7-A-086/087, A).** This is the "preferred" equipment planned for four 2026 Tongfu projects: memory packaging, automotive, wafer-level and HPC/comms. **None of them is HBM.**

By planned value:

| Brand country | Share | Named brands |
|---|---|---|
| JP | 42.4% | Advantest, DISCO, TOWA, Fasford |
| US | 11.6% | Lam, K&S, Teradyne, KLA |
| SG | 11.6% | Besi, ASM. Tongfu files Besi under Singapore; Besi is NL-HQ with Asian and Austrian sites |
| TW | 6.2% | |
| KR | 4.1% | Hanmi, Vision Semicon |
| CN | 18.0% | |

- Foreign brands are 75.95% of the implied total, or 80.9% of the value that has a country; 6.08% has no country.

What it supports:
- A bound on generic packaging tools: dicing, molding, test, AOI, die attach.

What it does not support:
- Anything about HBM lines. Tongfu's HBM line has no vendor column.
- TSV tools.
- Installed (as opposed to planned) tools.
- Counts.

| Row | Current | Proposed | Grade | Evidence |
|---|---|---|---|---|
| `hbm_thin` JP | 0.85 | **0.7 \| 0.85 \| 0.95** | C | 84861020 grinding imports: 72% JP by value in 2025 (Q7-A-012). That line's tariff text is for boule/wafer manufacture, so its mapping to HBM thinners is C (Q7-A-021). Tongfu names DISCO/TSK as foreign grinder makers (Q7-A-088). Hwatsing holds ≤4.0-7.4% of the China thinning market by value, as an upper bound (Q7-C-102). |
| `hbm_bond` shares | JP 0.15, US 0.03, rest none | **KR 0.1 \| 0.4 \| 0.85; JP 0.05 \| 0.15 \| 0.3; SG/NL (ASMPT, Besi; lever follows exporting site) 0.05 \| 0.25 \| 0.5; US (K&S) 0 \| 0.1 \| 0.3; domestic 0 \| 0.02 \| 0.1; remainder unassigned** | **D** | **There is no China HBM-line observation.** The two extremes sit side by side. **KR high:** global Hanmi share of HBM TCBs 71-90% (secondary, ASSUMPTIONS.md; not a Q7 claim; not China). **KR low:** China-observed Korean share of the mixed assembly line 84864029 is 13% of value, or 18% excluding China re-imports (Q7-A-019). Tongfu's planned Korean brands are 4.1% of value (Q7-A-089), and its bonder examples are K&S, ASM and Shinkawa, with no Hanmi (Q7-A-088). **Central 0.4:** no derivation; it is set below the midpoint because the only China data are low. Hanmi's 2024 China delivery was ≥2 tools to one firm (Q7-A-032), and its CXMT link is disputed (Q7-A-090). If Chinese lines use flux/reflow or TC-CUF (Tongfu, Q7-A-104), the generic flip-chip vendors gain share. |
| `hbm_tsv` | US 0.5, JP 0.1 | **US 0.3 \| 0.5 \| 0.8; JP 0.05 \| 0.1 \| 0.2; remainder domestic** | C (D for HBM) | No vendor is observed at any Chinese TSV line. Domestic deep-Si etch is in production elsewhere (Q7-C-033, Q7-C-011). CXMT's front-end domestic share is 40-50% (Q7-C-077, C). Customs data give the country of shipment (Q7-A-015), not the brand. |
| `hbm_depo` | US 0.5, JP 0.12 | **keep**; treat ACM Shanghai as domestic with exposure to US parts | C | ACM is Entity-Listed (Q7-C-120/122, Q7-B-118). Its China-made tools are reached directly only in HouseSub (Q7-B-144). |
| `hbm_metro` | US 0.45, JP 0.1 | **US 0.3 \| 0.45 \| 0.6; JP 0.05 \| 0.1 \| 0.2; IL 0.1 \| 0.2 \| 0.3 (on no lever)** | C | Tongfu's AOI examples are Camtek and KLA (Q7-A-088). Camtek takes 49% of its revenue from China (Q7-B-066). |

## 3. A KR/SG lever at covered facilities

**Proposal.** Add KR and SG levers. They act only at covered facilities, and their timing is set by the ally trigger (§0.1). This turns `hbm_bond` from "never cut" into "cut after the trigger".

**Three things that weaken it**
- (a) The KR share in §2 is grade D.
- (b) Korea's own lists show no bonder entry in the sources opened (C).
- (c) There is no public evidence of US content in Korean tools. The US-extension route therefore rests on the IC limb or on the "can be made subject" chapeau.

**New rows**
- `ally.cert_q.KR` and `ally.cert_q.SG`, in the same form as NL and JP.
- `ally.leakage.KR` = **0.45 | 0.7 | 0.9** (grade D).
  - The B17 reference points are 0.45 (the run-off under a ban) and 0.88-0.9 (case-by-case licensing).
  - The central sits between them because enforcing the EAR extraterritorially against non-US firms has no precedent in B17.
  - (This corrects an earlier 0.4 central, which was below both reference points.)

**Servicing, in each claim's own words**
- DISCO HI-TEC CHINA does "sales and maintenance" (Q7-B-121).
- Tokyo Electron (Shanghai) provides maintenance for "some products" (Q7-B-129).
- ASMPT's PRC entities are trading and manufacturing companies; their service role is not stated (Q7-B-111).
- SUSS has one Shanghai entity whose function is not described (Q7-B-116).
- Besi's China headcount is not split out (Q7-B-123).
- K&S Suzhou is a manufacturing, technology and shared-support centre. K&S is US-incorporated, so its staff may be US persons (Q7-B-130).
- Hanmi supports customers through local subsidiaries in other countries, local agents and 16 partner firms, and has no China entity (Q7-B-110). Dispatched engineers are a single-source inference from the SK hynix withdrawal (Q7-B-127, C).

**Other vendors**
- ASMPT is not headquartered in a country of concern (Singapore; Q7-B-089). Its China-made tools are reached directly only via HouseSub.
- Keep the `hbm_lever` variant.

## 4. `hbm.headroom`, step multipliers, growth

**`hbm.headroom`**
- Current: 0.15 | 0.6 | 1.6. Proposed: **keep**. Grade C.
- Bearing on the level:
  - The HBM share of CXMT's DRAM wafers is shown side by side, by story: 1.9% (end-2025), 8.6% (end-2026) and 13.1% (end-2027) on the SemiAnalysis path; 14% (TechNews 50k/350k); 20% (MK 60k/300k, D) (Q7-A-055).
  - Yields are 21-25% (Q7-A-092/095).
  - Tongfu has a ~3k wpm line (Q7-A-001).
  - Two unlinked Shanghai items:
    - a 2024 plan for a Pudong plant with an "estimated" 30k/month and an investment floor (Q7-A-100);
    - a Reuters "existing" facility, with no capacity (Q7-A-098).
- None of this measures headroom.
- HBM scarcity in Chinese AI-chip prices (Q7-A-081) is not attributed to front end or back end, so it is not used here.
- The variable that looks binding (DRAM-wafer allocation and front-end yield) is not one of the five back-end tool groups (§0.3, C).

**`hbm_*.headroom` multipliers**
- Current: 0.6 | 1 | 1.8 each. Proposed: **keep**. Grade D.
- No source says which step is tightest.

**`hbm.growth_q`**
- Current: 0 | **0.12** | 0.22.
- Proposed: **0 | 0.16 | 0.22 (central changed)**, or keep 0.12 with a note that the source path implies 0.16. Grade C.
- On the SemiAnalysis path: (55/30)^(1/4) − 1 = 0.164 and (100/55)^(1/4) − 1 = 0.161 per quarter for 2027-28. The 2027-28 points assume government pressure.
- The 2026 step, (30/5)^(1/4) − 1 = 0.565, is a ramp from a small base. It falls before t = 0 and is not used.

## 5. Domestic substitution

The verifier's bands are in `domestic_substitutes.csv` (VA_* columns). A = s / (1 − s), where s is the domestic share of new tools.

| Group | `A_rel_start` | `A_rel_end` | `alpha_tool` | `delta_tool_q` | `qual_lag_q` | Grade | Basis |
|---|---|---|---|---|---|---|---|
| `hbm_bond` | **0 \| 0.02 \| 0.1** | 0.05 \| 0.3 \| 1.0 | **0.3 \| 0.6 \| 0.9** | **4 \| 8 \| 16** | **2 \| 6 \| 10** | C | No domestic TC bonder on any HBM line: Quick is sampling (Q7-C-016). PrecixioNext claims volume production for CoWoS/EMIB, not HBM (Q7-C-086, C). China lost bonding-tool share (Q7-C-072). Lags 6-24+ months (Q7-C-107), a front-end deposition analogue. |
| `hbm_thin` | **0.03 \| 0.05 \| 0.08**: s = Hwatsing's 4.0-7.4% upper bound for its whole grinding/dicing line in China (Q7-C-102), not a share at HBM lines | 0.1 \| 0.4 \| 1.5 | **0.6 \| 0.85 \| 1.0** | **3 \| 6 \| 12** | **2 \| 6 \| 10** | C | GH300 shipped its first unit in H1-26 (Q7-C-023); first-unit acceptance takes 9-21 months (Q7-C-022). **Hwatsing says its thinning delivery capacity "no longer supports existing orders"**: about 72/yr against 39 on order plus >60 intended (Q7-C-096, A). That limits early `alpha_tool`. |
| `hbm_tsv` | **0.1 \| 0.4 \| 1.0** | 0.3 \| 1.0 \| 3.0 | **0.6 \| 0.9 \| 1.0** | **2 \| 4 \| 10** | **1 \| 3 \| 8** | C | Tools are in production elsewhere (Q7-C-033, Q7-C-011). National etch share is 31% (Q7-C-082, C). There is no HBM/CXMT qualification. AMEC stocks overseas parts (Q7-C-119). |
| `hbm_depo` | **0.1 \| 0.35 \| 0.8** | 0.3 \| 1.0 \| 3.0 | **0.6 \| 0.9 \| 1.0** | **2 \| 5 \| 10** | **1 \| 4 \| 8** | C | Q7-C-009, Q7-C-001, Q7-C-034, Q7-C-120. National deposition share is 27% (Q7-C-082). |
| `hbm_metro` | **0.05 \| 0.1 \| 0.2** | 0.1 \| 0.3 \| 0.9 | **0.35 \| 0.6 \| 0.85** | **4 \| 8 \| 16** | **2 \| 6 \| 12** | C | Q7-C-113 (A), Q7-C-085 (B), Q7-C-047. |

Context for these rows:
- Policy: new capacity must be at least 50% domestic (Q7-C-080; one Reuters report).
- YMTC reached a ~45% "adoption rate" of domestic tools, base unstated (Q7-C-134).
- Hwatsing's CMP share went from 1% to 13% by revenue in 2018-20, before the cut-off (Q7-C-109).
- The Piotech lags (Q7-C-107) are for front-end deposition and are applied here with caution.

## 6. Donor reach (B15: common HBM 0 | 0.1 | 0.4)

| Group | Proposed | Grade | Why |
|---|---|---|---|
| `hbm_bond` | **0 \| 0.15 \| 0.5** | C | On flux/reflow or TC-CUF flows (Q7-A-104), generic placers could donate. China imports ~4,000 units a year on the mixed line 84864029 (Q7-A-019). TC-NCF lines cannot use them. |
| `hbm_thin` | **0.05 \| 0.2 \| 0.5** | C | Grinders are common at OSATs. The ~500 a year imported on 84861020 (Q7-A-012) map to HBM thinners only at C, because the line's text covers boule/wafer grinding. |
| `hbm_metro` | **0.05 \| 0.2 \| 0.5** | C | Tongfu's metrology is mostly generic AOI and X-ray (Q7-A-006). |
| `hbm_tsv`, `hbm_depo` | **keep 0 \| 0.1 \| 0.4** | C | Q7-C-033, Q7-C-009. |

## 7. `hbm.pre_cut.US`

**`hbm.pre_cut.US`**
- Current: 0 | 0.5 | 1. Proposed: **0.3 | 0.7 | 1.0**. Grade C.
- KLA says items and services to Chinese facilities producing advanced DRAM are restricted (Q7-B-114, A). Lam and AMAT state only generic China restrictions (Q7-B-113/115).
- Under 744.6(c)(2), US-person service at advanced-node CoC-HQ facilities needs a licence (Q7-B-061, A). HBM stacking lines are such facilities (Q7-B-022, C).
- CXMT is not listed (Q7-B-049).
- It is unknown whether knowledge is applied at OSATs; that sets the low end.

**Pre-cut for JP, KR, SG and NL tools**
- Proposed: **0**. Grade C (an absence of vendor statements).
- Non-US servicers are outside 744.6 (Q7-B-061).

**`hbm_*.service_loss`, `service_tau_q`**
- Proposed: **keep**. There is no HBM-specific evidence.

## 8. Rows to leave unchanged

- `M0_rel`. The only new datum is a bound: Korean TCB-equivalents into China in 2025 were at most 40-190 (Q7-A-091).
- The `mem.*` rows.
- Part lifetimes and stocks.
- The AI-subfleet share. The identified lines' customers are unnamed (Tongfu, XMC). Epoch models Huawei taking 75% of CXMT HBM (Q7-A-037, C). Keep 0.5 | 0.85 | 1.0 as a judgement.
