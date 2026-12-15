# Research brief Q1: how DUV immersion scanners behave without OEM service

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281), which would cut off allied servicing of chipmaking tools in China.

The project lives in `~/Projects/MATCH`. A Monte Carlo model there estimates how far China's AI compute falls behind under the bill. Its single most important unmeasured input is **what happens to an ASML DUV immersion scanner (NXT:1980i class, and NXT:2050i/2100i) when ASML stops servicing it.**
- Today the model treats this as drift per subsystem, with rates graded C (reasoning, no measurement).
- No measured drift rate for an unserviced immersion scanner has been found anywhere.

Your job is to build the best publicly sourced picture of how these machines degrade without OEM service.

**Read first (read only):**
- `sourcing/B13.md`, `sourcing/B13b*` and `sourcing/B5.md`: earlier passes on service fade.
- `sourcing/B5_interview_questions.md`
- `sourcing/B18*`: ASML China staffing; espionage cases.
- `sourcing/CTS_DUV_2026.pdf`: the CTS report. pp. 38 and 53 cover servicing; Appendix E covers the installed base.
- `ASSUMPTIONS.md`, section "Phase 4": how the model currently represents subsystems.

## What you may touch
- **Write only inside `~/Projects/MATCH/research/Q1/`.** Create it if needed.
- Everything else in `~/Projects/MATCH` is read-only. Don't modify model code, configs, params, runs, RUNLOG or ASSUMPTIONS.
- Don't open, print or copy any `*apikey.txt` file.
- You may use Chrome and the web freely.

## Team structure
Run **four workstreams in parallel**. Each team is **one Opus 5.5 verifier supervising three Sonnet 5.5 researchers**.

- Researchers search, read and extract.
- Every notable claim (any number, any causal statement about how a subsystem behaves, any count) goes to the team's verifier before it enters a dataset.
- The verifier opens the source itself, checks that the quote and number match and that the claim isn't overstated, assigns a grade, and accepts, corrects or rejects the claim.
- A search snippet is not a source. Only claims backed by a document someone opened are accepted.

**Grades:**
- **A:** primary or measured (an ASML/Cymer paper, filing or patent with the number stated).
- **B:** two or more independent secondary sources agree.
- **C:** a single secondary source, or a derivation from A/B inputs.
- **D:** forum post, rumour, or unclear provenance.

**Provenance tag on every claim:**
- official (OEM or regulator);
- independent (academic or analyst);
- third-party commercial;
- unclear or leaked.

### Workstream 1: Technical literature (the core)
Start with **6–8 major subsystems**, then go deeper wherever the dependency graph shows a subsystem serves as a reference for others:
1. light source (laser chamber, line-narrowing and bandwidth control, gas management);
2. projection lens (including lens heating and its correction models);
3. wafer stage and reticle stage (including interferometer or encoder metrology);
4. alignment and level sensors / metrology;
5. immersion hood and water system;
6. wafer and reticle handling;
7. illumination and dose control;
8. software, calibration models and recipes.

For each subsystem, record:
- **Function.**
- **Consumables and lifetimes**, e.g. laser chamber shot counts, gas refills.
- **Failure modes.** Distinguish discrete part failure from continuous drift.
- **Correction loop class:**
  - **(a)** automated in-tool correction that keeps running without the OEM, e.g. per-lot alignment;
  - **(b)** fab-run process control using the fab's own metrology, which also keeps running;
  - **(c)** periodic OEM calibration or maintenance that needs OEM reference standards, proprietary software, special tooling or OEM engineers. This stops without service.
- For (c): the **spec tolerance**, the **calibration or maintenance interval**, whether the interval is **condition-based or counter-based**, and the **implied drift bound** (tolerance ÷ interval). Explain the derivation.
- **What happens past the interval:** graceful degradation or a cliff, and whether the effect is on **uptime** or on **yield** (overlay, focus, CD, dose).
- **Dependencies:** which other subsystems it corrects or relies on. For example, alignment sensors and interferometers serve as references for stage and lens corrections.

Sources: SPIE Advanced Lithography proceedings; ASML and Cymer technical papers and white papers; patents (ASML, Cymer, Zeiss); conference talks and slides; textbooks; university theses; equipment manuals or training material where available online.

### Workstream 2: Filings
- ASML annual reports and 20-Fs, plus Cymer material. Extract:
  - service and installed-base-management revenue, and its share of total revenue;
  - installed base by product and region where disclosed;
  - customer-support and field-service headcount by region;
  - statements about service contracts, upgrades, remote diagnostics and software licences;
  - statements about China specifically.
- Also: Dutch export-control texts on servicing (the "minimum technology" exception, CTS p. 38), and anything ASML has said publicly about servicing tools in China.

### Workstream 3: Job postings
Map ASML's China service footprint:
- field service, customer support, application and software engineer postings in China;
- locations (which fab clusters);
- required skills;
- language and nationality requirements;
- seniority;
- volume over time.

Sources: ASML careers, LinkedIn, Zhaopin, Liepin, Boss Zhipin, 51job. Also count public LinkedIn profiles listing ASML China service roles, to estimate how large the locally hired share is and how it has changed (B18 found 800+ ASML service engineers in China).

Also look for Chinese third-party service companies hiring ex-ASML engineers for scanner work.

### Workstream 4: Past cases and third parties
Look for evidence of scanners run without OEM service:
- secondary-market refurbishers and third-party servicers of ASML PAS 5500 and older NXT tools, and what they can and cannot do;
- Chinese third-party servicers and upgraders of NXT:1980i (CTS mentions these);
- Russian fabs after 2022;
- any other fleet cut off from OEM support;
- the 2022 withdrawal of US-firm engineers from Chinese fabs and what followed;
- reports of Chinese fabs' scanner uptime, overlay or yield problems since 2023.

### Final step: interview targets
Once workstreams 1–4 have saturated, compile **interview targets**:
- names or roles of people who could answer what the literature cannot, especially what happens past the interval;
- for each: affiliation, why they're relevant, a public contact route if visible, and which subsystem questions to ask them.

Prioritise ex-ASML/Cymer field service engineers, litho process engineers at major fabs, and third-party servicers.

## Outputs (in `research/Q1/`)
- **`claims.csv`**: every verified claim, one row each. Columns:
  - `claim_id`, `workstream`, `subsystem`, `quantity`;
  - `value`, `low`, `high`, `unit`;
  - `uncertainty_type` (stated range / derived bound / point);
  - `source_title`, `url`, `date`, `page_or_figure`, `quote` (verbatim);
  - `source_type`, `provenance`, `grade`;
  - `derivation` (steps, if computed);
  - `verifier_status` (accepted / corrected / rejected), `verifier_notes`.

  Keep rejected claims, with the reason.
- **`subsystems.csv`**: one row per subsystem (and sub-subsystem once you go deeper). Columns: function, consumables, failure modes, correction class (a/b/c), tolerance, interval, condition- or counter-based, implied drift bound, past-interval behaviour, uptime-or-yield channel, with `claim_id` references.
- **`dependencies.csv`**: the directed edges `from_subsystem → to_subsystem`, relation (corrects / references / supplies), and `claim_id`.
- **`drift_estimates.csv`**: per subsystem, a low/central/high drift rate per quarter without OEM service, on uptime and on yield separately, with the derivation and grade.
- **`bracket.md`**: an overall bracket on total scanner drift without service, built two ways:
  - (1) bottom-up from the subsystems, propagated through the dependency graph;
  - (2) top-down from any whole-tool evidence (third-party cases, fab reports).

  Reconcile the two, and say plainly where they disagree and why.
- **`asml_china_service.md`**: the footprint from workstreams 2 and 3, including the estimated locally hired share and its trend.
- **`interview_targets.csv`**.
- **`SUMMARY.md`**, under two pages:
  - what is now known, by grade;
  - what remains unknown;
  - the 5 questions that only interviews can answer;
  - how these results should change the model's subsystem table.

  Don't edit the model yourself.
- **`LOG.md`**: a running log of searches, dead ends and team decisions.

## Rules
- **No prior.** Don't steer toward "scanners die quickly" or "scanners run fine". Report what the sources support, including disagreement.
- **Every number is traceable** to a quote and an opened source. Derived numbers show their steps.
- **Prefer ranges to points.** Where sources conflict, keep both and say so.
- **Checkpoint.** Write the outputs incrementally, so partial results survive an interruption.
