# Team C verified checkpoint (round 2, 2026-10-16)

Round 2: `work/teamC/verdicts_r2.jsonl` covers 41 candidates. 28 were accepted, 12 corrected and 1 rejected as a duplicate, giving claims Q7-C-096..135 (31 A, 4 B, 5 C). Finalised tables: `work/teamC/readiness.csv` (43 rows) and `work/teamC/projection.csv` (12 steps). The round-1 checkpoint follows below; its numbers still stand except where corrected here.

## Round-2 verified additions
- **First filings naming consortium or CXMT sites.**
  - Hwatsing thinning is "under validation" at XMC (新芯股份) (Q7-C-098, A).
  - CXMT and XMC are named among Hwatsing's high-share CMP customers. This is front-end CMP and the share is not quantified (Q7-C-101).
  - CXMT's parent 睿力 bought 2 Hwatsing CMP tools in 2020 (Q7-C-112).
  - CXMT buys U-Precision silicide laser anneal in small batches. This is a front-end tool, not a bonder (Q7-C-105).
  - Tongfu, JCET and Huatian are named as Skyverse customers, for general packaging as of end-2022 (Q7-C-114).
  - Tongfu's reply on CXMT HBM is a non-answer: "据了解，相关产品目前仍是国际Memory IDM大厂主导封测" (Q7-C-115).
- **Thinning (Hwatsing, A):**
  - Validation from 2023, batch orders from 2025, more than 20 units shipped.
  - Backlog of 39 units plus over 60 intent orders, against capacity of about 72 per year (+30 per year planned).
  - Line revenue: RMB 30.7m (2024), 121.0m (2025), 92.3m (Q1-26).
  - Derived value share of China thinning: at most 4.0% (2025) to at most 7.4% (2026 run-rate) (Q7-C-096..099, Q7-C-102 C).
- **D2W hybrid bonding.**
  - U-Precision: in validation with zero revenue at 2026-06-30 (Q7-C-103).
  - The vendor's own table puts U-Precision and NAURA's Qomola HPD30 at BESI-class paper specs: <100 nm alignment, 2,000 UPH dry cycle (Q7-C-104, B).
  - China wafer-bonding market 2025: Piotech's bonding unit 8.28% plus U-Precision 3.39% (QY, revenue; not TC bonders; Q7-C-106).
- **TC bonders.**
  - SemiAnalysis (via Ajunews) says Hanmi supplied several TC bonders to CXMT in 2024 (Q7-C-130, C).
  - Hanmi said in 2025 that CXMT is not a customer (Q7-C-131).
  - Still no domestic TC bonder is shown on an HBM line.
- **ACM.** ACM Shanghai and ACM Korea have been on the Entity List since 2 Dec 2024, according to both the 10-K and the A-share report (Q7-C-120/122). This corrects my round-1 note on Q7-C-036. ACM also reports 2,000 ECP chambers delivered and a 9.6% global plating share (Q7-C-123).
- **AMEC** keeps strategic stocks of overseas core parts (Q7-C-119): a domestic TSV-etch output exposure if parts are cut.
- **Ramp analogues (A).** These replace B21's "15-24 vs 3-6 months" lags.
  - Piotech qualification: first tool 6-24+ months, repeat tool 3-24 months (Q7-C-107).
  - Hwatsing CMP: China share 1.05% (2018), 6.12% (2019), 12.64% (2020); fab validation 2015, first sale 2017, batch orders 2018 (Q7-C-109/110).
  - Skyverse metrology: 0.35% (2018) to 1.74% (2020) (Q7-C-113).
  - YMTC: about 45% domestic about 3.3 years after its Entity Listing (Reuters; Q7-C-134, B).

## Projection summary (projection.csv; derived, grade C)
Fill rate of no-cut new-tool demand by qualified domestic tools, central values at +1 / +2 / +4 years:

| Step | +1 yr | +2 yr | +4 yr |
|---|---|---|---|
| CMP | 0.85 | 0.95 | 1.0 |
| Temp bond/debond | 0.7 | 0.85 | 0.95 |
| TSV fill | 0.7 | 0.9 | 0.95 |
| TSV etch | 0.6 | 0.8 | 0.95 |
| Deposition | 0.6 | 0.8 | 0.9 |
| Thinning | 0.5 | 0.75 | 0.9 |
| Dicing | 0.5 | 0.7 | 0.85 |
| Hybrid D2W | 0.3 | 0.55 | 0.8 |
| Metrology | 0.25 | 0.4 | 0.6 |
| Test | 0.2 | 0.4 | 0.7 |
| TC bonder | 0.1 | 0.35 | 0.6 |
| MR-MUF | 0.05 | 0.2 | 0.5 |

Low and high bands, and the steps behind them, are in the file. TC bonders and metrology are the binding back-end groups.

---

## Round-1 checkpoint (2026-10-16)

Verdicts: `work/teamC/verdicts_r1.jsonl` (95 candidates + 8 verifier-found; 95 claims Q7-C-001..095 accepted or corrected, 8 rejected). Draft table: `work/teamC/readiness_r1.csv` (38 step x vendor rows). Every source below was re-opened in Chrome on 2026-10-15/16.

## 1. Readiness by step x vendor (HBM named? / CXMT-XMC named?)
No filing names CXMT, XMC, Tongfu or the Huawei consortium as a buyer of any domestic back-end tool. "HBM named" means the vendor names HBM as an application or line, not as a named customer.
- **TSV etch.** AMEC Primo TSV: production on WLP/2.5D/MEMS, "verified" on 12-inch 3D-chip TSV, FY25 (Q7-C-033, A; HBM not named). NAURA deep-Si ICP: in its list of main volume-sold tools (Q7-C-011, A). No public etch-rate or uniformity spec (Q7-C-095).
- **Liner/barrier/seed.** NAURA PVD is in volume for UBM/RDL/TSV (Q7-C-009, A); NAURA D-ALD lists liner as a use (Q7-C-012). Piotech PE-ALD for TSV liner is at sampling (Q7-C-001). Leadmicro is validating, with LTP PECVD in development (Q7-C-041).
- **Cu fill.** ACM Ultra ECP 3d: TSV plating in batch sales (Q7-C-034, A). It is also used abroad: a Samsung order (possibly NAND) and SAPS clean tools in SK hynix and Micron HBM lines (Q7-C-067, C). NAURA ECP is TSV-capable, and NAURA released a "high-end TSV plating" tool in H1 2026 (Q7-C-010, Q7-C-015).
- **CMP.** Hwatsing CMP is the "baseline tool" on an unnamed head memory maker's HBM line (FY25 AR) and on "some domestic HBM lines" (Sept 2026 prospectus) (Q7-C-019/027, A). Over 1,000 CMP units shipped cumulatively (Q7-C-030).
- **Temp bond/debond.** KingSemi/NAURA: passed multi-customer validation, in "full volume production" with batch supply on multiple domestic lines, H1 2026; HBM named (Q7-C-038/013, A). Piotech has no temp-bond tool (Q7-C-005).
- **Thinning.** Hwatsing GP300 first unit accepted Sept 2024; more than 20 thinning-polishing all-in-one units shipped by end-2025, with repeat orders (Q7-C-022/031, A). The GH300 for advanced memory shipped its first unit in H1 2026 (sampling; Q7-C-023). Hwatsing's thinning share is "second only to DISCO and Tokyo Seimitsu", with no number given (Q7-C-025). GL Tech: 3230 at sampling, 3330 in development (Q7-C-043).
- **Dicing.** GL Tech mechanical dicers: production in advanced packaging (Q7-C-042). Hwatsing dicing: pre-scale (Q7-C-024).
- **TC bonders (the HBM3/3E stacking mode).** Quick: still sampling at 2026-06-30, HBM named as a target, no customer named (Q7-C-016, A). PrecixioNext: press-release claim of volume TCB for CoWoS/CPO, with HBM stacking not shown (Q7-C-086, C). Xinyichang's ±3 µm die bonder has no thermocompression (Q7-C-044). Lianded has nothing for HBM (Q7-C-018). **No domestic TC bonder is shown to be qualified for HBM.**
- **D2W hybrid.** Piotech Pleione: in customer validation at 2025-12-31 (Q7-C-002, A). NAURA D2W: released H1 2026, described as "industrialised", with batch orders for the hybrid line as a whole (Q7-C-014, A). Qinghe claims line acceptance in memory, Micro-LED and CIS, ±100 nm accuracy and 1,000 C2W/h per head (Q7-C-088, C). W2W hybrid (Piotech Dione) is in production but is not the HBM stacking mode (Q7-C-003).
- **Metrology.** Skyverse says its volume tools "cover all needs" of head domestic customers in HBM and 2.5D/3D. Its flatness and TSV-void tools are only in line validation (Q7-C-048/047, A). Jingce: front-end tools have been introduced to packaging lines, and CXMT is named as a general customer (Q7-C-055).
- **Test.** HBM test is at development (Jingzhida, and Jingce's JH5520) (Q7-C-052/053). Memory test is in production, including a RMB 1.576bn contract (Q7-C-093).

## 2. Localisation shares: each kept with its base, never averaged
- **HBM-chain "key equipment" <5%** (ICViews Dec 2025; unsourced and undefined; Q7-C-056, C).
- **China front-end wafer-fab equipment (WFE), national:**
  - Bernstein: 16% (2024) to 21% (2025). By step in 2025: etch 31%, deposition 27%, CMP 39%, clean 29%, coat/develop 6%, metrology ~10%, litho <1% (Q7-C-085 B, Q7-C-082 C).
  - Yole: 8% (2021), 23.2% (2025), 39% projected for 2030 (Q7-C-084, B).
  - Jiemian/SCMP: 25% to 35%, base undefined (Q7-C-081, C).
  - "Chinese fabs 15-30%" (Q7-C-076, C).
- **Fab level (front end):**
  - YMTC: about 45% across the fleet; Fab 3 above 50% of procurement (Q7-C-075/076, C).
  - CXMT existing lines: 40-50%. CXMT's 4th-generation platform was below 20%; the next platform is expected above 40% (Q7-C-077, C).
- **Global vendor revenue by headquarters (CSET/TechInsights, 2024):**
  - China-HQ vendors hold 7% of advanced-packaging fab tools (US 65%, Japan 15%).
  - China **lost** share in bonding/packaging tools after 2019.
  - CMP: 1.5% (2022) to ~11% (2023).
  - Burn-in test: 2% (2021) to 9% (2024).
  - (Q7-C-071..074, B)
- **Vendor-level:** Hwatsing is up to 90%+ of CMP purchase quantity at some fabs and over 90% of domestic-brand CMP (Q7-C-028/020, A).
- **Policy:** new capacity must be at least 50% domestic (Reuters, Q7-C-080, B).

## 3. Back end vs front end
The packaging-adjacent steps are where domestic supply is furthest along: CMP, temp bond/debond, PVD/plating for UBM/RDL/TSV, coat/develop, and dicing. The HBM-specific die-stacking bonder is behind the front-end etch and deposition tools, and CSET shows China losing bonding-tool share. The deciding variable is the step, not where it sits in the flow.
