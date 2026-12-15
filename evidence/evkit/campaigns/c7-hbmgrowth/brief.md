# Campaign brief: HBM back end (c7-hbmgrowth)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-6fa8548e7d22, hill-climb round 1).

### `hbm.growth_q`
- current: 0 | 0.16 | 0.22 per quarter
- grade C, method transformation; value of information 0.060 (measure: own); copula group -
- definition: Used only with model.baseline_growth. Growth per quarter of the HBM chain's total capacity (yield, DRAM wafers moved to HBM, new lines: CXMT's HBM wafer starts), the same under a cut; under model.growth_basis total (default, FIX-050) the per-tool gain is this path over the baseline fleet's own growth (imports from hbm_*.M0_rel, domestic deliveries), never below 1; under per_tool (variant growth_per_tool, the rule before) it is a per-tool gain on top of the fleet's growth. 0 reproduces the model without it. Placeholder, wide. Leads (secondary, not independent: Epoch AI 'Huawei's roadmap to 2031', Sep 2026, citing SemiAnalysis): CXMT HBM wafer starts 30k/month 2026, 55k 2027, 100k 2028 = 0.16 a quarter; 10x to 18x end-2026 capacity by 2030 = 0.155-0.20. [phase 7, Q7 Q7-P27: range was 0|0.12|0.22]
- current derivation: Adopted from the Q7 handoff (Q7-P27, research/Q7/model_handoff.md, section 4 (hbm.headroom, step multipliers, growth); Quinn's decision 10): on the SemiAnalysis path of CXMT's HBM wafer starts (Q7-A-094: 30k, 55k and 100k a month at end-2026, 2027 and 2028), (55/30)^(1/4) - 1 = 0.164 and (100/55)^(1/4) - 1 = 0.161 a quarter for 2027-28, points that assume government pressure; the 2026 step, 0.565, is a ramp from a small base before t = 0 and is not used; the central moves from 0.12 to 0.16, low and high kept (the proposal, not the handoff's alternative of keeping 0.12 with a note); grade C. Values in the phase-6 canonical run: 0|0.12|0.22. Range rule (phase 8, question 1, CONVENTIONS.md section 2): unchanged: the handoff's range already holds the prior range at the ends that take the union; values 0 | 0.16 | 0.22.
- evidence rows now: Q7-P27
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm.bond.share_us`
- current: 0 | 0.1 | 0.3 share of group
- grade D, method transformation; value of information 0.033 (measure: own); copula group -
- definition: Phase 6 (Quinn's decision 7: re-centre on B21, grade C). model.hbm_vendors b21: share of the die bonding group's installed tools (domestic and other vendors included) cut with the US lever; tools from vendors on no lever (domestic, Korean, Israeli, Singaporean, European) are never cut. B21 (sourcing/B21.csv, K&S (US-listed, APAMA TCB, Singapore-made); customs 84864029 USA 5-8%), grade C. Small. A US-only cut barely reaches this group. [phase 7, Q7 Q7-P12: range was 0|0.03|0.1]
- current derivation: Adopted from the Q7 handoff (Q7-P12, research/Q7/model_handoff.md, section 2 (vendor / lever shares); Quinn's decision 10): K&S, with no China HBM-line observation: K&S is among Tongfu's bonder examples (Q7-A-088), with ASM and Shinkawa; if Chinese lines use flux/reflow or TC-CUF (Tongfu, Q7-A-104) the generic flip-chip vendors gain share; grade D. Values in the phase-6 canonical run: 0|0.03|0.1. Census rule (phase 8, CONVENTIONS.md section 2): reads B21-019-c1, which supersedes B21-019 (CEN7: source title corrected). Range rule (phase 8, question 1, CONVENTIONS.md section 2): unchanged: the handoff's range already holds the prior range at the ends that take the union; values 0 | 0.1 | 0.3. Census rule (phase 8, CONVENTIONS.md section 2): reads EVK32-Q7-A-032, which supersedes Q7-A-032 (EVK32: declares the derivation of low = 2 (the coding of '복수', multiple, as at least 2); quote, value 
- evidence rows now: Q7-P12
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `mem.alt_inference_value`
- current: 0.3 | 0.6 | 0.85 share
- grade C, method transformation; value of information 0.021 (measure: own); copula group -
- definition: Used with model.memory_tiers. Share of HBM's role that conventional capacity-tier memory covers in inference (B6, grade C: bandwidth 0.3-0.4 of the HBM variant; prefill and recommendation run on it, decode on HBM; no benchmark of a non-HBM chip against its HBM twin).
- current derivation: The values of sourcing row B6-015 (mem.cap.cover_inference: Huawei keynote (primary, opened): prefill and recommendation have 'lower demand for memory access bandwidth', decode nee), filed under another name, adopted as they stand (reviewed link, 2026-10-16).
- evidence rows now: B6-015
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
