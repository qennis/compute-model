# Fix log: technical files (bracket.md, drift_estimates.csv, subsystems.csv, dependencies.csv)

Each finding was checked against `claims.csv` (quote, value, verifier_notes) before editing. Numbers were recomputed by script from the edited `drift_estimates.csv` and `B13b_subsystems.csv`. CSVs were patched cell by cell (exact-string asserts, byte-identical round trip). `work/synth/s_*.py` are stale: they predate earlier hand edits (the p redefinition, W1-051 removed from claim_ids) and would regenerate pre-fix CSVs. They were not edited or re-run. Pre-fix copies are in the session scratchpad only.

`p` (probability that a post-interruption set-up is NOT restored, p = 1 − china_recal) is used the same way throughout.

## A. Errors

**A1. Mature-fleet p sensitivity.** Agree. Recomputed: mature fleet 0.0195 → 0.0445 per quarter for p 0 → 1 (+0.025; uptime 0.015 of it, not scaled by node_sensitivity; yield 0.04/4 = 0.010). AI subfleet 0.039 → 0.094.
- bracket §5: "changes little" → "≈0.020 to ≈0.045 (uptime 0.015 of the 0.025 rise…); +140% vs +128%, about equal in relative terms".
- §3: mature agreement now quotes 0.020–0.045 across p and is restated as weak (see A4).
- §4 regime (ii) mature column: added "uptime 0.015·p, not scaled".

**A2. Loop-off step.** Agree. W1-182: PM-based control vs weekly BaseLiner on an XT:1700i, not loop-off and not a drift rate. W1-192: GridMapper ran pre-SBC and the debug phase (6.5) beat SBC (7.0), so two levels of fab control are being compared. W1-189: serviced XT:1900i-class tools with SBC off vs on.
- Step restated as "benefit of baseline-loop control vs PM-only control on serviced 2010–11 XT tools (not NXT:1980i)".
- Physical range 0.4 / 1.0 / 1.8 nm → 0.5 / – / 2.9 nm. The low end now comes from W1-189 (A Y 5.3 → 4.8) and the high from W1-189 (B X 8.2 → 5.3). The old high of 1.8 also understated W1-189's own range ("0.5–3" was quoted next to it). No central is given. Ratio form: PM-only is 1.1–2.1× the loop-on value (A Y 1.10 to W1-182 2.06).
- W1-192 is dropped as the low end and the reason is stated.
- Added: without service PM also stops, so the measured "PM on, loop off" state is not the no-service state; the sign of the difference is unknown.
- Grade: A → C for the physical XT comparison (derived from A inputs), D as an NXT loop-off step. Changed in drift_estimates (stability-loop row), the bracket top-down table (row removed from there and moved into §1b and §4 as a labelled proxy), §4 (iii-a), and the subsystems stability-loop row past_interval_behaviour.
- "Removes critical multipatterning layers within weeks" and "brick-like": removed. Replaced with the arithmetic (1.1–2.1 × 2.5 nm matched spec = 2.75–5.1 nm) and "whether that exceeds critical multipatterning budgets is not shown (D)". "Weeks" is labelled reasoning/D.

**A3. U, coupling, year-2 line.** Agree.
- U: the "10–100×" had no basis (W1-187 gives no base-calibration interval) and did not match the stated range (10–100 × 0.04 = 0.4–4 vs 0.3–1). U is now labelled an assumption (D): 0.3/0.5/1, shown as 7.5–25× the loop rows' central d (0.01 + 0.01 + 0.005 + 0.01 + 0.005 = 0.04). The XT loop-benefit nm are given as context, with the note that no source maps nm to output.
- Coupling is presented separately, gross and netted. The netting weight is the d-weighted (1 − china_recal) of the loop rows: (0.003 + 0.004 + 0.001 + 0.003 + 0.0015)/0.04 = 0.3125 (the checker's ≈0.3). Year-2 central: gross 0.08, netted 0.025.
- Year-2 line ~0.14 net / ~0.25 gross → 0.086 net (net direct + netted coupling) / 0.25 gross. The 0.14 is kept only as "gross coupling added to net direct", labelled.
- Caveat added: netting may double count mitigation if r already reflects the fab re-making references.
- "By year 2 coupling is about the size of the direct sum" → "about two-thirds of the gross direct yield sum (0.08 vs 0.122)".
- Double counting: an "Overlap" paragraph says coupling, event-row p·v and (iii-a) price the same reference chain, so (ii) + coupling is an upper reading.
- §3 path to the fast reading via coupling: "about two years" → "≈3 q (gross coupling on net direct), ≈9 q (netted)", computed as (0.09 − 0.061)/0.01 = 2.9 and /0.003125 = 9.3.

**A4. Top-down clusters.** Agree, plus one further finding.
- Russia: none of W4-059/062/090 states use 2–3 years on or any output share; they are one Trouw story. The row now says: ≥170 PAS 5500 parts shipments Feb 2022–Dec 2023, ASML denial, five installations counted in 2022; continued use for ~23 months is reasoning, and the row is not quantifiable. The invented "≥30–70% at 10 q → 0.036–0.12" is dropped (it was a premise, not a reading of any source). W4-060 is added as its own row (D, "can break down after only a year" without parts; not quantifiable; parts did flow).
- YMTC (W4-078): removed from the table and moved to "Not used": scanners stayed serviced, so it carries no information on unserviced scanners.
- Xueqiu (W4-089): now not quantifiable, with both readings shown. Additional finding: the quote's subject is 故障机台 (faulty tools), not the fleet, so "≥90% at 4 q" overread it twice. The 28 nm −5–7% has no horizon (−ln(0.95)/4 to −ln(0.93)/4 = 0.013–0.018 if over a year). Read as fleet loss, the two statements are >30× apart (≥0.58 vs ≤0.018).
- Bloomberg: "same order as CNAS" → not quantifiable ("at least some"). The W4-074 silence is noted as silence, not evidence of renewal.
- Clusters: "slow ≈0.02–0.12 / fast ≈0.09–0.3+, bimodal" → two quantified readings, each resting on an assumption: ASML 33% → 0.018–0.055 (T assumed, D) and CNAS → 0.09–0.30 (meaning of "significant" assumed, D). Everything else is unquantified and points in both directions.
- §3 agreement now reads: "mature net central 0.030 (0.020–0.045 across p) inside 0.018–0.055; gross 0.085 above it; agreement between D rows and an ASML assumption over an assumed horizon; it does not test either". The fast ratio (1.5–5×) is unchanged: 0.09/0.061 = 1.48 and 0.30/0.061 = 4.93.

## B. Misattribution

**B1. W1-142.** Agree. It is an ASML patent method with an illustrative 25% residual (C).
- drift_estimates grid row: physical_quantity "non-OEM fast calibration" → "ASML's reference-substrate-free fast calibration (patent illustration 8 → 2 nm)". A note was added that nothing shows a fab can run it.
- Event row step 2: residual 1.25–2 nm (25% × 5, 25% × 8) applies only "if that method is available; otherwise the residual is what alignment leaves of the ~5 nm jump, <5 nm (W1-129)". Physical central 1.5 nm → "not derivable"; high 2 → <5 nm. The range is now open in the slower-recovery direction because the old one assumed the method was available.
- Same relabel in the bracket §4 (ii), the subsystems grid row and the set-up row ("Partial fab substitutes" → "Partial substitutes: ASML's own…, not shown runnable by a fab or third party").

**B2. FT "commissioned … argues p < 1".** Agree. Event row step 6 now quotes "provided on-site engineering to upgrade" and says FT is silent on recalibration and who did it, and that ASML still served China then (the W4-031 note on the BIS probe), so it does not bound p. The bracket FT row reads the same.

**B3. W4-082 "under OEM service".** Agree. The subsystems alignment row now reads "kept the tool down ≤12 days (repairer not stated; W4-082, C)".

**B8. UCSB.** Agree. "Noise floor" → "noise ceiling". "Supports the event-step structure" → "consistent with regime-(ii) steps, not attributed". Lot means are noted as mixing tool, resist, wafer and operator effects.

**B9. W1-150 on alignment → grid edge.** Agree. Dropped from that dependencies row (W1-150;W1-213;W1-223 → W1-213;W1-223). W1-150 stays in the subsystems grid and set-up rows, where it is already described as a Chinese method with the tool unnamed.

**B10. 160 h as central.** Agree. Labelled "ASSUMPTION (D): W1-127's upper figure for one event type (table swap), applied to all major events" in the event-row step 4, physical_central ("160 (assumed)") and the bracket §4. Values unchanged (central uptime 0.015).

## C. Grades and labels

**C2.** Agree. subsystems grade_of_row A → C for gas management, lens heating and clamp ancillaries. Notes say "mechanisms A; row C because past-interval/what-stops are inference". Clamp: "none needs ASML" is marked as inference, since the source of CTC wafers is not stated.

**C3.** Agree. drift_estimates grade C → D for clamp ancillaries (high 0.002 now labelled ASSUMPTION), software updates (values are B13b assumptions; the A source supports direction only) and licence (0 rests on absence of evidence).

**C4.**
- W2-109 is now "undated vendor banner, may predate 2022–24" in the bracket, drift light-source row and subsystems light-source notes. Both serviced baselines are graded "A as vendor claims"; the derived ≤3% downtime is C.
- W4-078: removed (A4).
- W2-061: "A as ASML's stated assumption"; derived loss D.

**C5.** Agree. "this brief's rule" → "the team rule (verifier practice; BRIEF.md's D is forum post, rumour or unclear provenance)".

**C7.** Checked. Derived figures in my files carry C or a reasoning/D label. The serviced-uptime ≤3% derivation was the one unlabelled item; it is now C.

## D. No-prior flags

**D1.** Agree. "A-grade sources contradict that for steady state" → the sources show fab-made references and metrology and in-tool loops, but not that ASML's loop software runs in China without ASML, "so they neither exclude nor show a fast path through regime (iii-a)".

**D2.** Agree. Deleted "the fast claims therefore implicitly assume…" and §5's "silently assume p ≈ 1". Now: "The fast claims state no mechanism, so which of these they rely on, if any, is unknown". §5 item 3: "the bottom-up reaches the CNAS reading only as p → 1 (or in regime iii)".

**D3.** Agree. "Brick-like" was removed from the bracket and drift_estimates and replaced with the explicit comparison (A2). The checker's quadrature figure (1.8 ⊕ 2.5 = 3.1 nm) is not used: 1.8 is a linear difference of totals, not an independent component. The ratio form (1.1–2.1×) avoids that ambiguity.

**D5.** Agree. Xueqiu is now unquantified. CNAS stays as an explicitly labelled reading. The invented Russia band was also removed, so neither direction carries an unsourced number.

## E. Nits (my files)

- Noise floor → ceiling: done (B8).
- Remote diagnostics: "≤0.7" → "~0.73" (2184/150 × 5% = 0.728; the checker's 0.75 uses the rounded 15 interrupts). High 0.7 × 168/2184 = 0.054, written 0.05 → 0.73 × 168/2184 = 0.056. change_vs_b13b updated.
- Light source: "0.25–2 points" → "(2−1)/4 = 0.25 to (8−1)/4 = 1.75". Uptime high 0.02 → 0.0175; change_vs_b13b updated.
- Event-row uptime high 0.07 → 0.069 (0.3 × 500/2184 = 0.0687).
- Resulting uptime gross high sums: (i) 0.152 → 0.1555 (shown as 0.16); (i)+(ii) 0.222 → 0.2245 (0.22). Central and net values are unchanged.
- W1-167's 0.9 nm low end: drift fleet-matching row now notes that it rests on an ambiguous reading of the NXT:2100i parentheticals.
- W2-187 "Does not name models": the phrase is not in my four files (it is in `claims.csv`/`interview_targets.csv`). Not touched.

## Out of scope (other files)

A5, A6, B4–B7, B11, C1, C6, D4 and D6 concern `asml_china_service.md`, `interview_targets.csv` or `claims.csv` and were not touched. One related item: `claims.csv` W4-089's value field still frames "scrap within 12 months" without the 故障机台 qualifier, for whoever owns that file.

## Headline numbers after fixes (per quarter, central)

| | net | gross |
|---|---|---|
| AI subfleet (i) | 0.039 | 0.116 |
| AI subfleet (i)+(ii) | 0.061 | 0.171 |
| Coupling at year 2 | 0.025 | 0.08 |
| AI subfleet (i)+(ii) + coupling, year 2 | 0.086 (was ~0.14) | 0.25 |
| Mature fleet (i)+(ii) | 0.030 | 0.085 |
| p 0 → 1: AI | 0.039 → 0.094 | |
| p 0 → 1: mature | 0.020 → 0.045 (was "changes little") | |

Top-down readings: 0.018–0.055 (ASML 33%, D) and 0.09–0.30 (CNAS, D). They replace the slow 0.02–0.12 and fast 0.09–0.3+ clusters.
