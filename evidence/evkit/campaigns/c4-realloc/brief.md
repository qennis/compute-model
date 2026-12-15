# Campaign brief: reallocation (c4-realloc)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information rebuilt under FIX-047 (commit 29cc7ea; canonical run p6-8b51de7f305a).

### `fleet.etch.ai_fab_share`
- current: 0.12 | 0.3 | 0.43 share of fleet
- grade C, method transformation; value of information 0.052 (measure: own); copula group -
- definition: Phase 4. As fleet.logic.ai_fab_share, for etch and deposition. B14, grade C (own reasoning from equipment capital; no tool counts exist). [phase 7, Q3 Q3-P02: range was 0.12|0.25|0.4]
- current derivation: Adopted from the Q3 handoff (Q3-P02, research/Q3/model_handoff.md, section 1. Fleet split; Quinn's decision 10): judgement, bounded above by the equipment-value proxy 0.26 / 0.33 / 0.43 of the etch and deposition value at the AI fabs (Q3-I-107: CXMT machinery A, five assumed inputs: SN's share of SMIC machinery, Huawei-linked, YMTC, Huali and 'other' machinery); the low end kept at 0.12 because SMIC's advanced lines are etch-short relative to scanners (B14/B20/CSIS), so the etch count share can sit below the value share; no etch count exists for any AI fab. Values in the phase-6 canonical run: 0.12|0.25|0.4. Census rule (phase 8, CONVENTIONS.md section 2): reads Q3-I-107-c1, which supersedes Q3-I-107 (CEN7: depends on corrected); B20-004-c1, which supersedes B20-004 (CEN7: page_or_figure '' -> CTS pp). Q3-I-107-c1: the corrected depends_on (Q3-I-093's transfers) leaves every share the ha
- evidence rows now: Q3-P02
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `realloc.parts.reach.etch`
- current: 0.05 | 0.3 | 0.7 share of the donor pool
- grade D, method transformation; value of information 0.029 (measure: own); copula group -
- definition: Phase 4. Etch parts that fit AI-line tools. B15: a guess with no source.
- current derivation: The values of sourcing row B15-010 (realloc.parts.compatible_share.etch: Own reasoning; Lam FY2026 10-K as read in B5 (third-party and domestic spare-part makers in China); CSIS), filed under another name, adopted as they stand (reviewed link, 2026-10-16). Census rule (phase 8, CONVENTIONS.md section 2): reads B15-010-c1, which supersedes B15-010 (CEN7: grade C -> D); Q3-D-018-c1, which supersedes Q3-D-018 (CEN7: unit RMB 10,000 (spares); index -> RMB bn (spares, as in value_text); in...; quote en corrected). Q3-D-018-c1: the correction is to the unit and the English gloss (RMB 1,959.4m, not 195.9m); the values, shares and index the handoff's keep rows read are unchanged; values unchanged.
- evidence rows now: B15-010-c1
- definition card: docs/evkit/cards/realloc.parts.reach.etch.md

### `fleet.logic.ai_fab_share`
- current: 0.18 | 0.33 | 0.53 share of fleet
- grade C, method judgement; value of information 0.022 (measure: own); copula group -
- definition: Phase 4. model.fleet_split. Share of a logic-chain group's tools (scanners, tracks; etch has its own row) at AI-relevant fabs: SMIC's advanced lines, the Huawei-linked fabs, CXMT. B14, grade C: documented floor 0.21 (SMIC Shanghai 31 + CXMT 42 of 343, B), CTS's allocation 0.36 (0.27-0.53 for NXT:1980i).
- current derivation: Explicit judgement by Phase 4. Cited without a row-level link: B14, CTS, SMIC. Kept by the Q3 handoff with this evidence (Q3-P01, research/Q3/model_handoff.md, section 1. Fleet split; Quinn's decision 10): the documented floor, SMIC Shanghai + CXMT = 73 of 343 immersion scanners = 0.21 (P10-P90 of the floor 0.16-0.26, CTS via B14); CTS's full allocation 0.36; 48% of the scanners have no fab; Team I's low end of 0.20 is not supported by the floor's own P10 (0.16), so 0.18 stays. Informed by evidence rows B14-002, B14-003, B14_fabs-020.1. Census rule (phase 8, CONVENTIONS.md section 2): reads B14-003-c1, which supersedes B14-003 (CEN7: low 0.26 -> 0.27; high 0.5 -> 0.48). B14-003-c1: the corrected ends (0.27 and 0.48 for CTS's three scanner types, against 0.26 and 0.5) are not numbers the derivation used: fleet.logic.ai_fab_share is the Q3 handoff's kept judgement (0.18 | 0.33 | 0.53), and
- evidence rows now: B14-002;B14-003-c1;B14_fabs-020.1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `realloc.parts.reach.b21.hbm_bond`
- current: 0 | 0.1 | 0.3 share of the donor pool
- grade D, method transformation; value of information 0.013 (measure: own); copula group -
- definition: Phase 6 (Quinn's decision 7). model.hbm_vendors b21: in place of realloc.parts.reach.hbm (0|0.1|0.4, B15) for hbm_bond. B21, grade C: Bond heads are model-specific.
- current derivation: The values of sourcing row B21-036 (realloc.parts.reach.hbm_bond: own reasoning), filed under another name, adopted as they stand (reviewed link, 2026-10-16). Census C.1 (phase 7): reads B21-036-c1, which supersedes B21-036 (grade C -> D); values unchanged. Census rule (phase 8, CONVENTIONS.md section 2): reads B21-036-c1, which supersedes B21-036 (CEN7: grade C -> D).
- evidence rows now: B21-036-c1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `realloc.tools.derate`
- current: 0.1 | 0.9 | 1 ratio
- grade C, method bounding; value of information 0.013 (measure: own); copula group -
- definition: Phase 4. Output of a relocated tool on an AI line relative to a native one. B15, grade C: 0.7/0.95/1.0 for the same scanner model, 0-0.9 for older immersion tools, 0.5/0.85/1.0 for etch. [2026-10-14 phase 5 A2 range rule: range was 0.5|0.9|1.0; width rule for grade-C/unsourced ranges (high/low >= 3 or width >= central), flagged by the phase-4 audit; widened, central kept]
- current derivation: B15-021 puts a relocated scanner of the same model at 0.7|0.95|1.0 of a native one's output, and B15-024 a relocated etch tool at 0.5|0.85|1.0. The range covers both; the central, 0.9, lies between their centrals, and the low was widened to 0.1 by the phase-5 width rule. Older immersion tools (B15-022, 0|0.5|0.9) reach below the low (phase-7 review, 2026-10-16).
- evidence rows now: B15-021;B15-024
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `realloc.consumables.ceiling`
- current: 0 | 1 | 1 share of the gap
- grade C, method judgement; value of information 0.011 (measure: own); copula group -
- definition: Phase 4. Reallocation, consumables: the most of the AI subfleet's shortfall this channel can fill. Placeholder; 1 is no ceiling. [2026-10-14 phase 5 A2 range rule: range was 0.5|1|1; width rule for grade-C/unsourced ranges (high/low >= 3 or width >= central), flagged by the phase-4 audit; widened, central kept]
- current derivation: Explicit judgement by the session that last changed it (2026-10-14 phase 5 A2 range rule). The row calls itself a placeholder or an assumption. Kept by the Q3 handoff with this evidence (Q3-P29, research/Q3/model_handoff.md, section 3. Reallocation; Quinn's decision 10): an ArF resist shelf life of 3-6 months caps any stockpile at 1-2 quarters (Q3-D-032, C); the value itself stays unsourced. Informed by evidence rows Q3-D-032. Census rule (phase 8, CONVENTIONS.md section 2): reads EVK32-Q3-D-032, which supersedes Q3-D-032 (EVK32: declares that 3-6 are the quote's number words 'three to six months', and quotes the passage whole (the old ellipsis dropped the sentence with 'Without'); values, grade unchanged). EVK32-Q3-D-032: EVKIT 3.2 (numbers not in their own quote): EVK32-Q3-D-032 declares that 3-6 are the quote's number words 'three to six months', and quotes the passage whole (the old 
- evidence rows now: EVK32-Q3-D-032
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `realloc.tools.reach.b21.hbm_metro`
- current: 0.05 | 0.2 | 0.5 share of the donor pool
- grade D, method transformation; value of information 0.009 (measure: own); copula group -
- definition: Phase 6 (Quinn's decision 7). model.hbm_vendors b21: in place of realloc.tools.reach.hbm (0|0.1|0.4, B15) for hbm_metro. B21, grade C: Back-end inspection and 3D metrology tools (Camtek, Onto, KLA) are widely installed at Chinese OSATs; TSV-depth and IR-stack metrology are more HBM-specific. A US cut hits KLA/Onto donors as well. [phase 7, Q7 Q7-P55: range was 0.1|0.35|0.6]
- current derivation: Adopted from the Q7 handoff (Q7-P55, research/Q7/model_handoff.md, section 6 (donor reach); Quinn's decision 10): Tongfu's metrology is mostly generic AOI and X-ray (Q7-A-006); grade C. The handoff compares with B15's common row (0 | 0.1 | 0.4, B15-035) and presents this as a rise; on this row, B21's, it lowers all three ends. Values in the phase-6 canonical run: 0.1|0.35|0.6. Census rule (phase 8, CONVENTIONS.md section 2): reads B15-035-c1, which supersedes B15-035 (CEN7: grade C -> D). Takes B15-035-c1 among its evidence (the correction regrades B15-035 from C to D), so the regrade reaches the parameter's grade (point 4). Range rule (phase 8, question 1, CONVENTIONS.md section 2): kept: Quinn's answer to question 4 keeps Q7's reach values on the B21 rows; values 0.05 | 0.2 | 0.5.
- evidence rows now: Q7-P55;B15-035-c1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `fleet.logic.ai_hbm_share`
- current: 0.3 | 0.5 | 0.65 share
- grade C, method transformation; value of information 0.007 (measure: own); copula group -
- definition: Phase 6 (R1). Share of the AI subfleet's scanners at CXMT (HBM DRAM front end, the CXMT G4 curve); the rest are SMIC's advanced lines and the Huawei-linked fabs (the SMIC N+2 curve). B14 (CTS Appendix E): CXMT 42 (29-53) immersion scanners against SMIC Shanghai 31 (25-36) plus allocations of 0-49 to other advanced fabs: 0.58 of the documented floor, about 0.34 of CTS's broad allocation. Grade C (counts B, allocation C). [phase 7, Q3 Q3-P04: range was 0.3|0.45|0.65] [phase 8 range rule (question 1): range was 0.33|0.5|0.65; widen-only union with the phase-6 range 0.3|0.45|0.65]
- current derivation: Adopted from the Q3 handoff (Q3-P04, research/Q3/model_handoff.md, section 1. Fleet split; Quinn's decision 10): CTS's immersion counts, CXMT 29/42/53 against SMIC Shanghai 25/31/36 plus Guangdong 3/6/22 (B14-002, B14-003); 0.33 and 0.65 are cross-case bounds (CXMT low against SMIC and Guangdong high, and the reverse); the counts' own central is 42/79 = 0.53, the handoff's 0.50 ('the documented counts put CXMT at about half'). The handoff's widen-only alternative (0.30|0.50|0.65) is not taken: decision 10 adopts the proposed values. Values in the phase-6 canonical run: 0.3|0.45|0.65. Census rule (phase 8, CONVENTIONS.md section 2): reads B14-003-c1, which supersedes B14-003 (CEN7: low 0.26 -> 0.27; high 0.5 -> 0.48). B14-003-c1: the corrected ends (0.27 and 0.48 for CTS's three scanner types, against 0.26 and 0.5) are not numbers the derivation used: fleet.logic.ai_fab_share is the Q3 ha
- evidence rows now: Q3-P04
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
