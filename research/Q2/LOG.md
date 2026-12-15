# Q2 log

## 2026-10-14

**Setup.**
- Read `Q2_PROMPT.md`, `Q1_PROMPT.md`, Q1's work folders, CTS Appendices C and D (equations viewed as images, pp.71–77), B13b, B14, B15 and ASSUMPTIONS Phase 4.
- **Q1 is not consolidated.** Only the `ws1–4/claims_ws*.jsonl` files exist: 495 claims, 481 accepted or corrected. There is no `claims.csv`, `subsystems.csv` or `drift_estimates.csv`, so Q1 claims are cited by their `W#-###` ids. B13b's drift rates are in yield units, not nm.
- Decided to build the yield-versus-nm curves as the main deliverable. The quarters curve uses provisional grade-D rates (Q2-D-011), and the code reads Q1's drift file once it exists. Told Quinn.

**Team.**
- Three Sonnet researchers worked from `work/BRIEF.md`: R1 on EPE and overlay budgets, R2 on process structure, R3 on tool specs, drift mapping and yields. Opus was the verifier and wrote the model.
- Results: R1 42 candidates, R2 42, R3 27. All three reported that the shell had no network and that WebFetch returns model summaries, so every quote arrived flagged "unverified". SPIE was blocked.

**Verification.**
- Re-opened the sources in Quinn's Chrome. HTML text was read through the DOM; PDF text was extracted in the page with pdf.js 4.0.379 from cdnjs, then searched for each quote and number.
- Outcomes: 108 accepted, 20 corrected, 8 rejected (duplicates; one cnyes page showing only an AI summary; one ASAP7 PDF that would not parse).
- Notable corrections:
  - **ASML 2014.** The "3% die loss" is the difference between 4% and <1%, which resolves R1's open question. The node is 20nm, not 16/14.
  - **ASML DRAM OPO** is on slide 20, not 19.
  - **Burn Lin's values** were corrected to 9.6 / 6.6 / 4.8 / 3.3 / 2.4 nm.
  - **R3-023 was misread.** Wafer shape explains up to 25% of overlay variance; it is not an APC removal fraction.
  - **R3-015 overstated focus.** The immersion-heating focus shift is ≤1 nm, not 1–7 nm.
- Added claims: 2 found by the verifier (Mulkens on overlay tolerance as 30% of feature size; Ascend dies per wafer), 11 CTS claims, and 12 derivations (Q2-D-001…012).
- Not re-opened: WikiChip N7 (connection refused; values corroborated by CTS fn 108 and GF IEDM), 3DNews, the SPIE DRAM EPE paper, two IBM abstracts and the ASML 20-F. All are low weight.

**Model.**
- **CTS reproduction.** Within 1 point on Tables 9, 12 and 14.
- **ASML 2018.** Three points fit one curve: W = 2.2 nm, m = 0.79.
- **ASML 2014.** With m = 1 (the slide's geometry), κ = 4.6 fits both points. With m free, reading "<1%" as 0.5–1% gives κ = 4.5–6.9.
- **Focus term, first try.** Calibrating the focus budget to CTS's Y_residual put the focus budget at the edge of DOF/2, an artefact.
- **Focus term, as built.** It uses the measured XT:1900i focus terms instead (RSS 29 nm, 3σ), with the calibration kept as a "tight-window" variant. Δf50 barely changes between the two: 61 against 65 nm at N+2.
- **Grids.** Extended to 20 nm of overlay and 400 nm of focus, so that 28nm and CXMT cross 50% on the grid.
- **Node factor.** Computed per draw as (Δ50_rest / Δ50_AI)^β_rest.

**Consistency flags left open.**
- N+3's focus window at the low DOF end (45 nm) gives today's window yield a P10 of 0.70. That looks implausible for a node in volume, so the low DOF tail is probably pessimistic.
- CXMT's bottom-up and spec-based windows disagree: 1.2 against 3.4 nm.
- The operating-point table rescales Y_random to the 650 mm² die. The curves use CTS's 500 mm² reference die.

**Independent check** (Sonnet agent; `work/check_report.md`).
- No code bugs. CTS hand check 0.885. About 150 numbers matched.
- Fixed after the check:
  - Litho-limited OPO is 4.1–4.5 nm, not 3.75–4.25; the sweep was extended to 4.5 nm.
  - Defect-limited Δ50 ranges.
  - Interview Q5 now states the model's prediction.
  - The κ wording, the scope of the "loss at zero added error" claim, the count of claims not re-opened (13), three parameter grades, and the "order of magnitude" wording.
