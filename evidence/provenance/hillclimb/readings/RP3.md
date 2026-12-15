# Block RP3: AR7's findings into the brief and the card (FIX-073)

**Scope.** AR7 (docs/hillclimb/readings/AR7.md) reviewed the brief and card for run p6-be5ef902dc85 and found no wrong number but
four medium, three medium-low and seven low reporting findings. This block checked each finding against the code, configs,
decisions, the bill's text and the run's files before changing anything (AR7 is a different model family; nothing was taken on
trust), logged FIX-073 before regenerating, changed the report generators, and regenerated docs/DECISION_BRIEF.md and
docs/MODEL_CARD.md against p6-be5ef902dc85. No model, config, parameter, plan or gate change; no deviation.

**Method.** Worktree at main's HEAD (98a6efe). The run's gitignored files (outputs/, p6_robustness_draws.parquet) and
evidence/match.duckdb were linked read-only from the main checkout for the regeneration and the report tests, then removed. Scratch
scripts (session scratchpad rp3/, not committed) read the run's robustness draws; one diagnosis ran the model on 200 draws of the
lead slice (SD's construction, pipeline.validation.sb_decomposition.base_cfg), one process, to test AR7's explanation of the US
layer's size (M4). Its default arm reproduces SD's 300-draw default to within sampling (median 10.76 on the first 200 draws).

## Each finding

| Id | Verdict | What was checked | What changed |
|---|---|---|---|
| M1 | **confirmed, fixed** | The opening named China's response and the filing but not the fade-and-parts dependence; validation/results/sb_decomposition.csv (run p6-be5ef902dc85, 300 draws): both off, paired median change -4.99 [-5.26, -4.53] against a default median 10.62, knock-out median 4.78; 4.99 / 10.62 = 47%. | One opening sentence from history_idle.sb_knockouts (no typed number): "About 47% of the first figure runs through the OEM service fade and the depletion of parts stocks ...; with both switched off the model gives about 4.8 months (section 4)." Nothing printed where the file does not name the run. |
| M2 | **confirmed, fixed** | configs/toy.yaml `model.ca_layer: own` and docs/hillclimb/DECISIONS.md D-HC-02: C-A is an ally certified under (A) on the broad reading of "same practical effect" that keeps its present case-by-case licensing with no denial policy (ally.leakage_ca.NL 0.8 / 0.9 / 1.0; JP 0.2 / 0.9 / 1.0 (AR7 gave NL's range for both); no run-off). `cert_CA_mirror` = C-A on the certified mirror rows (a policy of denial), the rule before D-HC-02; spec_classes.csv classes it "superseded on evidence" because D204 replaced it as C-A's definition, not because an ally adopting denial is refuted (D-HC-02 keeps it as "the narrow reading"). Robustness draws, min rule: cert_CA_mirror 9.221 (P(>1) 0.981, P(>3) 0.937); cert_CA 1.333; default 10.526. The old gloss "the allies' own controls only, no US backstop" does read as genuine compliance: confirmed misleading. | CERT_TEXT["C-A"], SPEC_TEXT cert_CA and cert_CA_mirror, CERT_SHORT cert_CA say what each is in the model, citing D-HC-02. The scenario note adds cert_CA_mirror's median with its class and the reading "the delay comes from the allied cut itself, whichever government imposes it". The opening gives both limb (A) readings (9.2; 1.3). The card prints the same glosses and the mirror figure. |
| M3 | **confirmed, fixed; one AR7 date refuted** | No document named the counterfactual, the window or the text. Checked: docs/ODD.md section 3 "the controls in force on 12 October 2026"; params scenario.cut_start_q -0.49 / 2 / 5.49 quarters after 2027Q1, rounded (model.core.cut_step) to 2027Q1-2028Q2, central 2027Q3; horizon 2027Q1-2035Q4; model.bill_text S4281. **S. 4281 was introduced on 13 April 2026, not 8 April as AR7 wrote** (raw/bills/BILLSTATUS-119s4281.xml introducedDate and actions; S4281-is.htm "April 13, 2026"; MANIFEST). H.R. 8170: introduced 2 April 2026, ordered reported amended in the nature of a substitute by HFAC on 22 April 2026 (36-8) (BILLSTATUS-119hr8170.xml), which matches AR7. | New readers in decision_brief.py: bill_status (raw/bills' bill-status XML), baseline_date (ODD.md), _quarter, modelled_text, bill_named. A "What is modelled" line under the opening and in the card's Model section: text and date, the companion's committee date, the counterfactual (controls in force on 12 October 2026, held fixed), the cut window and the calendar (16 quarters = 2031Q1 to 2032Q2; 28 = 2034Q1 to 2035Q2). The card's "Not for" names "S. 4281 as introduced on 13 April 2026" (L7). |
| M4 | **share confirmed and fixed; AR7's explanation refuted** | Per draw, default minus cert_none at 16 q, M TC: median 9.857 (min rule; ces 9.756, yield 10.938); 9.857 / 10.526 = 0.94; positive in every draw. cert_none median 0.885. AR7 says the US layer is small "because US service has been withdrawn since 2022 and is in the baseline" (china_pre_cut: service). **Not supported**: on 200 draws, cert_none 0.84 → cert_none with `china_pre_cut: none` 1.67 (the pre-cut shares explain about 0.8 months of it); cert_none with no service fade 0.72, with `service_reach: broad` 0.93, so the US servicing channel is small whatever its reach; and in the full run `no_pre_cut` moves the default only +0.22 (paired median). The allied layer is the Dutch and Japanese levers together (200 draws: NL with KR/SG only 7.36, JP only 6.46, both 10.76): complementary, consistent with a min-of-tool-groups capacity where either ally's tools can bind. Also, the layer is not only sec. 3(c)(3)(B) servicing: the fade alone carries -2.4 of the default (SD), so the layer spans (c)(3)(A)-(C). | Opening: "nearly all of the first figure is that allied layer: 9.9 of its 10.5 months (the median of the per-draw differences), so the figure is chiefly a statement about the bill's extension of controls to the allies' items; with no allied filing (the US's own sec. 3(c)(1) controls alone) it falls to about 0.9 months." No causal claim about why the US layer is small (none is established by a pipeline product). The card prints the same split. Read from robustness draws by decision_brief.paired_change / allied_layer. |
| ML1 | **confirmed, fixed** | rest_cost6.csv, hold, total, 16 q, lead slice: central $36.1bn-$39.4bn across responses; low_value $19.7bn-$21.5bn, high_value $60.8bn-$66.3bn. AR7's "$20bn to $61bn" is the none row only. | rest_text prints "$36bn to $39bn a year at its central fab-gate value; $20bn to $66bn across that value's own range" (min of low_value to max of high_value across the four responses). |
| ML2 | **confirmed, fixed** | S. 4281 sec. 3(g)(7) countrywide controls cover servicing "to any destination within a country of concern" except existing foreign-owned fabs; 3(g)(9)(B) names Hua Hong, Huawei, toolmakers and affiliates. west.electronics.* (PCBs, MLCCs, power supplies) sit under retaliation lever Z with no tie to Chinese fab output; retal.TC.depth is drawn on its own. | One clause after the rest-of-fleet sentence: the model does not carry the loss's effect on the West's mature-node chip supply nor on the depth of China's retaliation. |
| ML3 | **confirmed, fixed** | Sec. 3(c)(4) (the waiver) names stockpiling. Paired median changes at 16 q, min rule: surge -0.819, pullforward -0.158 (ces -0.80/-0.14, yield -0.80/-0.19). | A "Stockpiling before the cut" paragraph in section 2, read by stockpile_text from the draws (-0.8; -0.2). |
| L1 | **confirmed, fixed** | 37% = cert_none's yield-rule share 0.373 (min 0.471); 74% = mechanisms_all yield 0.744 (min 0.787). | "each at the least favourable bottleneck rule". |
| L2 | **confirmed, fixed** | c4 and c16 do not conflict. | "(the move, not its size)" after c4's sentence. |
| L3 | **confirmed, not fixed here** | docs/hillclimb/PLAN.md and briefs/COMMON.md name older runs. | Not this block's files (the lead's). |
| L4 | **confirmed, fixed** | D-HC-21 forbids a probability, not a statement of what is recorded. | The mix bullet: "(the direction the record shows, at no measured speed or extent)"; the separate sentence it replaced is gone. |
| L5 | **fixed with M2** | | |
| L6 | **confirmed, fixed** | The opening's "does not shift tools" against the table's "No further reprioritisation after the cut". | The opening uses the table's phrase. |
| L7 | **fixed with M3** | | |

Opening length: intro sentence, three bullets, then six sentences and the two-sentence "What is modelled" line (it was the
intro, bullets and eight sentences). The old separate filing paragraph and the c4 sentence were folded in to keep it near eight.

## Values before and after (brief, p6-be5ef902dc85)

No printed number changed. New numbers: allied layer 9.9 of 10.5 (cert_none 0.9, unchanged); cert_CA_mirror 9.2 (opening and
scenario note, against 10.5); fade-and-parts 47%, knock-out 4.8 (already in section 4); rest of fleet $20bn to $66bn; surge -0.8,
pullforward -0.2; dates 13 April 2026, 22 April 2026, 12 October 2026; window 2027Q1-2028Q2 (central 2027Q3); calendar 2031Q1-2032Q2
and 2034Q1-2035Q2. Card: the same "What is modelled" line, the scenario glosses with 9.9 / 0.9 / 9.2, "Not for" names the text.

## For the lead at merge

- FIX-073 is the id used (next after FIX-072 on main); no deviation.
- Tests: tests/test_rp3.py (new). The report tests (test_calibrated, test_canonical_verdicts, test_decision_brief, test_fx7, test_fx8,
  test_mcerror, test_reports_ar4/fx2/fx3/fx6/rp, test_rp2, test_sb_decomposition, test_rp3) pass with the runs' outputs linked
  (p6-6fa8548e7d22, p6-10a81535e424, p6-8b51de7f305a, p6-be5ef902dc85) and no marker filter.
- After the next canonical run, regenerate both documents; the new sentences read the run's files and fall back to the old wording
  (or print nothing) where a file is missing.
- L3 (PLAN.md, COMMON.md two runs behind) is yours.
- Not a pipeline product: the 200-draw US-layer diagnosis (M4 row). If the brief should ever say *why* the US layer is small, it needs
  a registered knock-out step like SD's (cert_none with the US levers' channels off one at a time); the brief says nothing causal now.

## Correction (the lead, after block LD)
Block LD's pipeline step (validation/results/lever_decomposition.csv, 300 draws) shows the Dutch and Japanese layers overlap rather
than complement: each alone with the US lever adds 6.5 and 5.8 months, both together 9.9 (interaction -2.6 [-3.0, -2.2]). Any
reading of "complementary" above is superseded; the brief prints LD's figures.
