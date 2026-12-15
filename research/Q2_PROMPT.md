# Research brief Q2: how sensitive advanced-node yield is to scanner drift

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281), which would cut off allied servicing of chipmaking tools in China. The project lives in `~/Projects/MATCH`. A Monte Carlo model there estimates how far China's AI compute falls behind under the bill.

The companion brief Q1 (`research/Q1/`) measures how each scanner subsystem drifts without ASML service.

**Your question is the next link: how much yield does that drift cost, and how much worse is it at advanced nodes than at mature ones?** The model currently uses a graded-C "node factor" that scales yield loss by node. You'll replace it with sourced **yield-versus-drift curves**.

The policy stakes: if China's AI fabs (SMIC N+2/N+3, CXMT advanced DRAM) run close to their overlay and focus limits, even modest drift could collapse yield. If they have margin, drift barely matters. Find out which, and how confident we can be.

**Read first (read only):**
- `research/Q1_PROMPT.md` and everything in `research/Q1/`, especially `claims.csv`, `subsystems.csv` and `drift_estimates.csv`. **Reuse Q1's verified claims; don't re-pull them.** Cite them by `claim_id`.
- `sourcing/CTS_DUV_2026.pdf`, Appendix C (pp. 69–79): CTS's frontend yield model, including the patterning-yield term driven by overlay, and Appendix D (pp. 80–86).
- `sourcing/B13b*`, `sourcing/B14*`, `sourcing/B15*`, and `ASSUMPTIONS.md` section "Phase 4": the current node factor and AI-subfleet definitions.

## What you may touch
- **Write only inside `~/Projects/MATCH/research/Q2/`.**
- Everything else is read-only, including `research/Q1/`. Don't modify model code, configs, params, runs, RUNLOG or ASSUMPTIONS.
- Don't open, print or copy any `*apikey.txt` file.
- You may use Chrome and the web freely, and write and run Python inside `research/Q2/`.

## Team structure
**One Opus 5.5 verifier supervising three Sonnet 5.5 researchers.** The same protocol as Q1:
- Researchers push every notable claim to the verifier.
- The verifier opens the source, checks the quote and number, grades the claim, and accepts, corrects or rejects it.
- A search snippet is not a source.

The grades (A primary/measured; B two or more independent secondaries; C single secondary or a derivation; D forum or rumour) and the provenance tags (official / independent / third-party commercial / unclear or leaked) are the same as Q1.

A suggested split for the three researchers:
- **R1: edge-placement error and overlay budgets**, by node.
- **R2: process structure.** Critical layers, multipatterning schemes, design-rule margins by node; SMIC and CXMT specifics.
- **R3: tool performance and reported yields.** NXT:1980i/2050i/2100i overlay, focus and CDU specs; matched-machine performance; reported SMIC, Huawei and CXMT yields.

The verifier also owns the computational model (below), or delegates its coding to one researcher and reviews it.

## What to source
**Nodes:**
- 28nm (mature comparison);
- 14/16nm;
- SMIC N+2 (7nm-class, the Ascend 910-series node);
- SMIC N+3 (5nm-class);
- CXMT's advanced DRAM node used for HBM (1y/1z-class).

**Per node, gather:**
1. **The EPE budget and its components:**
   - overlay;
   - CD uniformity (CDU);
   - line-edge and line-width roughness;
   - residual OPC and mask errors;
   - focus-induced CD error.

   Record the total allowed EPE and how it splits. Sources: SPIE Advanced Lithography (holistic EPE and overlay-budget papers, ASML/imec/TSMC/Samsung authors), IRDS roadmaps (overlay requirements by node), textbooks.
2. **Process structure:**
   - the number of critical layers, and how many are multipatterned (LELE, SAQP, LELELE);
   - which layers set the yield (fins, gates, contacts, M0–M2, vias).

   Give **ranges**. Public process descriptions, teardown reports (TechInsights and similar), and CTS Appendix C's layer assumptions are starting points.
3. **Tool capability:** NXT:1980i, 2050i and 2100i specs for single-machine and matched-machine overlay, focus control, CDU and dose control; how these compare with what each node needs.
4. **SMIC's and CXMT's operating point:** infer **a range** from tool specs plus reported yields (Ascend die yields, SMIC N+2/N+3 yield reports, CTS's estimates) plus process structure. State the inference chain explicitly.

   This is the margin: how much of the EPE budget is left at today's operating point. Flag it as a candidate for narrowing by interview.
5. **Drift-to-error mapping:** for each Q1 subsystem whose drift acts on yield, how a unit of drift maps to overlay, focus or CD error. Use Q1's claims where they exist, and source the gaps.

## The curve: build it
Write a small, documented Python model in `research/Q2/model/` that computes **yield versus drift** per node.
- **Structure:** EPE per critical layer as a combination of its components, at minimum a root-sum-square of roughly Gaussian terms.
  - Layer yield = probability that EPE stays within the design-rule margin, accounting for the number of features at risk per die.
  - Die yield = the product over critical layers, times a non-patterning yield term (take this from CTS or the literature).
- **Inputs:** every input is a sourced range (low / central / high) with a `claim_id`. Run a Monte Carlo over the input ranges.
- **Outputs:** per node:
  - yield versus added overlay error (nm);
  - yield versus added focus error (nm);
  - yield versus added CD error;
  - the combined curve against "quarters without service", using Q1's `drift_estimates.csv`;

  each with bands (P10 / P50 / P90).
- **Report the cliff:** at each node, how much added error halves yield, and how close today's operating point sits to that.
- **Validate:** reproduce CTS Appendix C's yields at their stated inputs as a check, and explain any disagreement.
- Keep the code simple and readable. Assumptions go at the top of the file, with `claim_id`s.

## Outputs (in `research/Q2/`)
- **`claims.csv`**, same schema as Q1. New claims only; cite Q1's by `claim_id` in derivations.
- **`node_parameters.csv`**: per node, every model input with low/central/high, unit, `claim_id`s and grade.
- **`model/`**: the Python model, a README, and the run script.
- **`curves/`**: per-node yield curves (CSV and PNG) with bands, and the combined yield-versus-quarters-without-service curve.
- **`operating_point.md`**: the inferred SMIC and CXMT operating points and margins, the inference chain, grades, and what an interview would need to confirm.
- **`model_handoff.md`**: how the curves should replace the main model's node factor. Give the functional form and the parameter values with ranges. Don't edit the main model.
- **`interview_questions.md`**: questions for litho process engineers that would narrow the operating point and the critical-layer count.
- **`SUMMARY.md`**, under two pages: what's known by grade, the cliff at each node, and the biggest remaining uncertainty.
- **`LOG.md`**: the running log.

## Rules
- **No prior.** Don't steer toward "advanced nodes are fragile" or "drift doesn't matter". Report what the sources and the model support.
- **Every number is traceable** to a quote and an opened source, or derived with its steps shown.
- **Ranges over points.** Where sources conflict, keep both.
- **Checkpoint** outputs incrementally.
