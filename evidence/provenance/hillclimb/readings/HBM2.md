# Block HBM2: HBM supply as a constraint on Ascend output (Dan Kim: "One question you didn't ask was about memory capacity")

As of 2026-10-28. Brief: docs/hillclimb/briefs/DAN.md, REDERIVE_COMMON.md. Files: `docs/hillclimb/rederive/HBM2/claims.csv`
(32 claims RHBM2-001 to -032: 6 grade A, 21 B, 5 C; dry run 32 valid, 0 errors, warnings only for text units) and
`proposals.csv` (9 rows: 2 widen, 4 keep, 2 flag, 1 keep of an unread row). 15 plain evkit captures, no unblock tier, no sign-ins.

## 1. Answer in one paragraph

Every record dated 2025-2026 says HBM, not logic, is what limits Ascend output, and the model agrees. hbm.backend_headroom is
0.12 | 0.44 | 1.6, so HBM binds at t=0 in about 93% of draws. A computed check of the row's own quantity at 2027Q1 gives 0.16-0.40
on Epoch and SemiAnalysis inputs, and 0.28-0.6 on Hana's 2027 forecast. Both lie inside the range, at or below the central. The
records are secondary and trace to one firm (SemiAnalysis), so nothing narrows. On the record's numbers the imported stockpile is
nearly gone by 2027Q1, which matches the row's central. But the stock row and the smuggled-flow row were built against the wrong
denominator: total accelerator output, where the model multiplies them by the output the domestic HBM chain allows. Both high ends
are therefore too low, and I widen them. When HBM stops binding, the model's centrals put the HBM chain catching logic 5-7 quarters
after 2027Q1, so in 2028. Epoch says the constraint "starts to move ... by 2028". The two agree. One structural finding has a
grade-A record behind it: Huawei's roadmap doubles memory with compute (950 to 960), so HBM-bound compute should not also grow with
chip compute growth (`chip_growth_hbm`).

## 2. What the model does with memory (code read)

- **Domestic HBM.** Five back-end groups (`hbm_tsv`, `hbm_depo`, `hbm_bond`, `hbm_thin`, `hbm_metro`; configs/toy.yaml lines
  964-969). Under `hbm_headroom: binding` each group's t=0 capacity is `hbm.backend_headroom x <step>.headroom / min step`, in
  chips' worth (`model.core.headroom_scale`). HBM per chip is `conv.h / conv.y_H` = 1 (china.py line 897). The chain grows by
  hbm.growth_q, its total capacity (growth_basis total).
- **Combination.** `_chain_output` (china.py lines 886-910). Output is the minimum over the logic groups and the HBM groups (`min`
  mode). Under `memory_tiers` (default), three things fill the shortfall `short = logic - min(hbm)`, in this order:
  1. imported HBM: a stock `mem.import_stock_q x output0` drawn down, plus a flow `mem.import_flow x output0 x (1 - chips_cut)`;
  2. capacity-tier memory, up to `mem.alt_share_max x logic`;
  3. that tier's chips count at `alt_value`, the inference share times the inference value plus the training share times the
     training value: about 0.5 at the centrals.
- **output0** is `_chain_output(...)` at t=0 called **without** `mem` (china.py line 1305). It is therefore the output the domestic
  HBM chain allows, min(logic, B x logic), and not total accelerator output. That fixes the units of both mem.import rows (section 3).
- **Binding in 2027-2028 at the centrals:**
  - B = 0.44 at 2027Q1 (median 0.55). hbm.growth_q is 0.16 a quarter. The logic chain grows with the litho fleet: litho.M0 16 /
    litho.N_W0 390 = 4.1% a quarter, etch.rate_q 3.3%. compute-per-chip growth multiplies both chains alike.
  - So the HBM/logic ratio rises about 12% a quarter. HBM catches logic in ln(1/0.44)/ln(1.121) = 7.2 quarters (2028Q4); from the
    median, 5.2 quarters (2028Q2).
  - At B's 5th percentile (0.22) it takes 13 quarters (2030Q2). With hbm.growth_q = 0 it never catches up.
  - Memory tiers soften the bind: at the centrals the baseline's t=0 output is about 0.44L + 0.5 x 0.56L = 0.72L, not 0.44L, where
    L is logic capacity.

## 3. Changes (each with its evidence in one line)

- **mem.import_stock_q 0 | 0.1 | 0.7 -> 0 | 0.1 | 2, widen.**
  - Size: about 13M stacks before the control (RHBM2-004/005/010/020/032).
  - Composition: mostly HBM2E that fits the 910C, not the 950DT (TechInsights via Bloomberg, RHBM2-030).
  - Use: Epoch has 280k 910C left entering 2026, all spent in 2026 (RHBM2-011/012). SemiAnalysis expected it gone by end-2025
    (RHBM2-006). The 910C was still sold in 2026 (RHBM2-025).
  - So the low end and the central stand.
  - High end: B6-007 put its high case (the 20% of stacks held outside Huawei, 325k 910C-equivalents, unused) in quarters of total
    output. In units of output0 that case is 2.0-3.0 quarters.
  - Value of information is 0. This is a definition-fit correction.
- **mem.import_flow 0 | 0.05 | 0.15 -> 0 | 0.05 | 0.25, widen.**
  - The flow continues: the rule exempts co-packaged logic and HBM (RHBM2-002), the dummy-processor channel (RHBM2-021), and
    Reuters, September 2026: "increasingly relied on grey-market channels" at several times world prices (RHBM2-022).
  - The only size is Epoch's 78k 950DTs a year (B6-009, RHBM2-013). B6-009 divided it by 1.5M total Ascends. Over output0 it is
    0.12-0.18 at the 2027Q1 rate and 0.24 on 2026 averages.
  - Central kept under the range rule. Re-expressed by the same source it would be about 0.15; that is the lead's call, and it needs
    a second record of the flow's size.
- **hbm.backend_headroom 0.12 | 0.44 | 1.6, keep, with 13 more evidence ids.**
  - The computed check is in proposals.csv definition_fit.
  - Numerator: Epoch's 240k domestic-HBM 950DTs in 2026, divided by Huawei's 0.75 share and scaled to the 2027Q1 exit rate: about
    107-160k chips a quarter.
  - Denominator: SemiAnalysis's 1.5M Ascend dies a year in 2025, scaled by SMIC's 45k -> 60-80k wspm: about 400-670k a quarter.
  - Result: B = 0.16-0.40.
  - A central near 0.3 would need CXMT's own figures (RHB-016/017: it declines to give them).
- **hbm.growth_q, mem.alt_share_max, hbm.pre_cut.US: keep,** with the new ids:
  - hbm.growth_q: Epoch's allocation path of 8.6%, 13.1% and 20% of CXMT wafers is the same SemiAnalysis path.
  - mem.alt_share_max: 750k 950PR, half of 2026 units, on the 950DT's die.
  - hbm.pre_cut.US: TSV etch is a controlled item (3B001.c.3/c.4); the rule says nothing on service.
- **Flags: conv.h and model.chip_growth_hbm** (section 4).

## 4. Mechanism findings

1. **The mem.* units scale with B.**
   - `mem.import_stock_q` and `mem.import_flow` multiply output0, which is proportional to B when HBM binds. A draw with a small
     domestic chain therefore also gets a small absolute import stock and flow. Nothing in the record links the two: the stock was
     bought from Samsung in 2024, and the flow is grey-market.
   - The previous derivations (B6-007, B6-009) used total output as the denominator, which made the rows about 3x too small at the
     centrals.
   - Suggested fix (lead): express both in quarters of logic output, or in absolute chips (stacks / stacks per chip).
2. **Chip compute growth on HBM-bound output** (`chip_growth_hbm: all`, FE9 mechanism 2).
   - The Huawei Connect 2025 keynote (grade A, RHBM2-019): "the Ascend 960 will have twice the computing power, memory access
     bandwidth, memory capacity". The 970: compute 2x, bandwidth at least 1.5x.
   - Compute per GB of HBM is therefore about flat across generations. While HBM binds (2027-2028), output should track HBM capacity,
     not HBM capacity x conv.chip_growth_q.
   - The variant `chip_growth_hbm_logic` exists. The record supports making it the default.
3. **HBM per package rises at 2027Q1.** The 960DT ships 2027Q1 (Huawei Connect 2026, RHBM2-026) with about twice the 950DT's 144 GB.
   conv.h is constant, which is right only if (2) is fixed: otherwise the model gains compute where the record says memory per chip
   doubles.
4. **HiBL 1.0's nature is unresolved.**
   - Huawei calls it "our proprietary, low-cost HBM" (RHBM2-018). Epoch reads it as LPDDR-class. Reuters: Huawei does not say where
     or how either memory is made (RHBM2-024).
   - If HiBL is TSV-stacked on the domestic HBM chain, the 950PR draws on the HBM chain and the capacity tier is smaller than
     mem.alt_share_max assumes.
   - A teardown of a 950PR would settle it.
5. **No front end in the HBM chain.** Restated from HB/HH with new support: ChosunBiz and SemiAnalysis put CXMT HBM3 at about 30-35%
   front-end and about 70% back-end yield (evidence Q7-A-092/095). If the front end binds, a back-end tool cut bites earlier in the
   model than in reality.

## 5. Sources: what each is and whether it was already in the record

Status columns: whether the source was already in evidence/tables/evidence.csv and in docs/history/SOURCING_LEADS.md.

| Source (capture) | Grade | In evidence.csv | In SOURCING_LEADS | New here |
|---|---|---|---|---|
| BIS IFR 89 FR 96790, FR Doc 2024-28270 (C-62342ad4e00480ef) | A | yes (W2-151..153; Q7-B-041 via eCFR) | no | the 3A090.c threshold sentence, the co-packaged exemption, 3B001.c.3/c.4 TSV etch |
| Huawei Connect 2025 keynote, huawei.com (C-94c386ee74b7607b) | A | yes (Q4-4-004; B6-010/012/024) | yes (line 313, "not opened"; it was, in evidence) | 960 doubles compute and memory; HiBL 1.0 "low-cost HBM" |
| SemiAnalysis, Huawei Ascend Production Ramp, 2025-09-08, free part (C-931439ac1f5a3e17) | B | yes as a URL (B14-004/021/028, Q3-D-011) | yes (via The Decoder) | first direct capture: 11.4M / 13M stacks, 1M 910C + 0.5M 910B dies, SMIC 45/60/80k wspm |
| Epoch AI, Huawei's roadmap to 2031, 2026-09-04 (C-e3975ec3dd4636fb) | B | yes (B6-*, B9b-005, Q4-4-011, Q7-A-038/039) | yes | stock accounting footnote, 950DT four stacks, "binding through 2028" assumption |
| Reuters wire, 2026-09-10, as carried by Kuwait Times (C-f2526a0a151483cf) | B | no | yes (TrendForce/TechCentral relays, line 309) | the grey-market sentence; maker of HiBL/HiZQ undisclosed; 910C still sold |
| Quartz relay of the same Reuters story (C-bc2aa1d2e0b6dd19) | B | no | no | captured, superseded by the wire text |
| AI Frontiers (Grunewald), HBM gaps in US export controls (C-b7eeab6e3a9678d6) | B | yes (B6-007/008/022, "AI Frontiers (opened)") | no | the dummy-processor loophole passage |
| TechNode, Huawei Connect 2026, 2026-09-17 (C-f432849f4d9c91e4) | B | no | no | 960DT in 2027Q1; 1 PB HBM over 4,096 chips |
| Tom's Hardware, Huawei $12B AI chip revenue, 2026-05-05 (C-85143576c131c5da) | C | no | no | 750k 950PR target for 2026; HiBL/HiZQ "in partnership with CXMT" (unsourced) |
| Tech Times, 2026-09-17 (C-a94a047a55efb109) | C | no (another Tech Times article is) | no | "SMIC can produce die for more chips than CXMT can supply with memory" |
| Traders Agency relay of Reuters/The Edge, 2026-09-17 (C-7f032f63d2207921) | C | no | no | Xu: "we don't have enough capacity to even satisfy the demand in China" |
| Notebookcheck relay of TechInsights/Bloomberg 910C teardown, 2025-10-03 (C-40f4a68173c254c1) | C | no (the finding is cited inside Epoch) | no (line 887 lists a TechInsights 910C die size as not found) | Samsung/SK hynix HBM in 910C |
| Tom's Hardware relay of Reuters, 2024-08-06 (C-0252062ddddb297f) | B | partly (B6-007 cites "Reuters Aug 2024 (snippet)") | yes (line 40, Reuters via AOL) | the 30% of Samsung HBM revenue, now captured |
| Tom's Hardware relay of SemiAnalysis, 2025-09 (C-20f6387d180ff5fb) | C | no | no | 11.7M stacks; CXMT about 2.2M in 2026 |
| DigiTimes, CXMT and Huawei align on HBM3, 2025-10-26 (C-d4adeaada6189fca) | - | no | no | paywalled: no usable text, no claim |
| SwaySure (Shenzhen DRAM fab tied to Huawei; Blocks & Files, XenoSpectrum, 2026-07) | - | yes (B14_fabs-006, as a DRAM fab) | yes (as an ASML-licence fab) | not captured: no HBM output figure exists; reports conflict on the 140k wpm figure |

**Answering Quinn's point about public sources we missed.**
- **Missed:** the 2026 Huawei Connect statements (960DT pulled into 2027Q1; Xu's "not enough capacity"), the Reuters grey-market
  sentence, and the 750k 950PR target. None was in evidence.
- **Present only as secondary relays or URLs:** the stockpile figures and the 910C teardown. They are now captured directly.

## 6. What the record does not state (and what would settle it)

- **CXMT's HBM wafer starts, stacks or yield at any date.** CXMT declines to give them (RHB-016/017). What would settle it: CXMT's
  2026 annual report, or a dated Tongfu or JCET HBM packaging volume.
- **Who makes HiZQ 2.0 and HiBL 1.0** (CXMT, XMC or SwaySure), **and the 950DT's stack count from Huawei itself.** Epoch's "four
  stacks" cites Huawei documentation I did not open. What would settle it: a teardown of the 950DT or 950PR (TechInsights).
- **The stockpile's remainder at 2027Q1.** Only Epoch's model covers it. What would settle it: Korean customs 8542.32 exports to
  China by month in 2024 (FE1), and 2026 910C shipments.
- **The size of the 2026-27 grey-market flow.** Only Epoch's distributor-revenue method gives one. What would settle it: CoAsia and
  Faraday monthly revenue (public filings).
- **Logic capacity for Ascend at 2027Q1 from a primary source.** SMIC gives none (see the SMIC blocks).

## 7. Not done

- **No narrowing.** No grade-A record states B, the stock, the flow or HBM growth in the model's units.
- **No unblock fetches.** SemiAnalysis's paid section (CXMT tool counts) and DigiTimes stayed unread.
- **The mem.alt_* value rows, mem.inference_share and the HBM tool groups' rows** were not re-examined (block HB covered the tool
  rows on 2026-10-27).
