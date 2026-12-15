# Phase 8, block EV: readings

Where the prompt (docs/prompts/TOY_MODEL_PHASE8.md, sections 1-3) left a choice: the answer, what was done, and why.

## Question 98 (C.2's five errors)

- **The five corrections (collection AUD8).** Each is the original row restated with the fresh auditor's correction
  (validation/audit_phase7/corrections_phase8.csv, ingested with `--no-fetch`: the sources were already registered). B14-020's
  corrected range is the cited sources' 0.33-0.42 foreign share of all wafer capacity, with no central (neither source gives an
  etch-specific share), and the row's own reasoning toward a lower etch share stays in its notes; B3_episodes-010.2 keeps its 2 months
  only as an assumption (grade D), since no source gives a trough; B17-022 gains the report's quote (a grade-B row with a URL needs
  one). No derivation reads any of the five rows, so the census rule moves no parameter through them.

## Section 1: the census-correction rule

- **Where it lives.** CONVENTIONS.md section 2 carries the rule as the prompt states it (five points). It is applied by a new
  module, `python -m pipeline.validation.census_rule apply`, rather than a flag on phase 7's `census carry`, because phase 7's carry
  is a one-shot record of the old rule (its effects file is phase 8's before-state) and the new rule needs per-parameter decisions
  that the old one sent to Quinn. The command is re-runnable: once applied, it checks and writes nothing.
- **Which corrections, which derivations.** Every correction of CEN7, AUD7 and AUD8 (215 corrected rows) and every derivation that
  reads the corrected row or its correction, plus every derivation that adopts a handoff's proposal citing it (a proposal row it
  reads, or a keep row naming the parameter): 262 parameters. Derivations of the handoff parameters that phase 7 had left reading
  the old rows now read the corrections.
- **Recompute (point 1) needs the derivation's own arithmetic.** For a derivation the code computes from the correcting row (its
  first row, or a row whose numbers it checks), the generator recomputes it. For a judgement, a handoff's proposal or a row cited but
  not computed from, each value correction has a written decision in validation/census/rule_phase8.yaml: either why the derivation
  used no number the correction changed (most: a reworded quantity, a date inside the same quarter, a stated judgement that differs
  from the row on purpose), or the recomputation. The command refuses a value correction with no decision.
- **The general rule for points 2 and 3** (`census_rule.general`): on A/B evidence the recomputed values replace the old; otherwise
  the range is the union of the old and the recomputed ranges (a widening carries), the central moves only when the old one was
  unsupported (an error), and the ends are kept ("keep the width"), widened to hold the central.
- **Where the prompt's outcomes differ from the general rule, the prompt's are used** (it lists them as checks of intent) and the
  derivation says how they differ: Q24 (litho.light_src.us_share): the general rule keeps the low at 0.2; the prompt widens it to
  0.15, half the new central, which a widening always allows. Q25 (west.germanium.china_share): the general rule would give 0.2 |
  0.23 | 0.9; the prompt reads the direct share 0.23 as a floor (sub-tier Chinese content can only add to it) and puts the central at
  0.4, about China's 41% of germanium-metal imports. Q26 (west.optics_module.soften_full_q): the general rule keeps the low at 4;
  the prompt moves it to 8, since the low rested on the same inversion of Counterpoint as the central (an error, not a narrowing on
  weak evidence). Q22, Q23 and Q28 are what the general rule gives (Q28's recomputation: B21's corrected 1-5 tools give the low 1, a
  widening; the central 4 replaces the erroneous range's 5; the handoff's high 15 for the slow end is kept, as narrowing it on grade
  D evidence is not allowed).
- **Q6-P10's 0.12 (nonfab.licensed.fill_prob) stays.** The census corrected Q6-2-040's central to 0.15 (0.75 x 0.2), but the
  handoff computes 0.15 and rounds it down with its reasons stated: a judgement, not an unsupported central, so point 3 does not
  move it.
- **The other majors (questions 38, 45, 47, 63, 71, 72) were recomputed and keep their values**: fleet.logic.ai_inflow_share
  (the corrected 0.21 is not a number the judgement used), conv.life_econ_q and conv.rho (the handoff reads only the year operating
  profit turns negative; the tier correction strengthens a censored observation), nonfab.licensed.share_fill (the slowest fill is 10.5
  quarters, not 12.6, which raises the handoff's low from 0.11 to 0.13: a narrowing on grade C evidence, not carried),
  fleet.logic.ai_use_share (a regrade only, which now reaches its grade: B -> C).
- **Widenings of judgements that copied an erroneous number carry** (point 2): the five HBM groups' service_tau_q copied B13-002's 1
  | 11 | 20 by analogy and take its corrected high 80, as litho.service_tau_q did (question 23). conv.import_growth_q's low widens to
  B9b-018-c1's computed -0.065; its central 0 is B9-005's judgement (which the census found correct), so it stays.
- **Grade propagation (point 4)** follows the grade rules of pipeline.derivations.grades: a derivation reading a regraded row reads
  its correction, and a derivation adopting a proposal that cites a regraded claim takes the correction among its evidence ids. For a
  transformation or bounding the weakest row sets the grade, so 13 parameters fall one step (listed in the derivations and in
  validation/census/rule_phase8_effects.csv), including Q7's five B21 reach rows, which cite B15's common row (regraded C -> D by the
  census's consistency review); their values stay (question 4). A judgement is C at best whatever it cites, so a regrade below C does
  not lower it.
- **Major moves (point 5).** docs/phase8/census_major_moves.csv lists the major errors that move a central by more than 25%:
  litho.light_src.us_share (-50%) and west.optics_module.soften_full_q (+50%). west.germanium.china_share (-20%) and hbm_tsv.N_W0
  (-20%) move less.
- **Q25's open question** is evidence/tables/open_questions.csv OQ-148 (kind data, low priority as the answer says; appended by hand,
  since phase 7's generator of that table is a one-off).
- **The paired chain.** configs/phase8_changes.yaml lists the rows each change moves; a row moved by the census rule and the range
  rule is listed under the census rule only (the block's instructions), and, generalising, a row moved by several changes is listed
  under the first in the chain's order, with its final values.

## Section 2: the handoffs against the range rule (question 1)

- **Which proposals.** The 61 adopted proposals whose `range_rule_alone` says the range rule alone would have kept the widen-only
  union (4 "narrow or move the central on C/D evidence", 57 that also replaced a placeholder); the prompt says to use that column.
  The other adopted proposals are new rows, widenings, A/B narrowings or keep rows, which the rule leaves as they are.
- **The prior range** is the phase-6 canonical run's (proposals.csv p6_low / p6_high). Where the prior is a fixed value with no low
  or high (the HBM tool counts' placeholder 100), it has no range, so the handoff's range stands: a union with the single value 100
  would have put 100 tools at the high end of every HBM group, which is a placeholder, not evidence, and would contradict Q28's
  stated 1 | 4 | 15 for hbm_tsv.N_W0.
- **Per-end grades.** Where the handoff grades each end apart (Q6-P09, P11, P22, P23 and Q5-P35: low and central B, high C), only
  the ends graded C/D take the union ("narrowing on A/B evidence: keep"); a grade not given per end (e.g. "B/C", "C (D for HBM)")
  counts as C/D at both ends, as the column already reads it.
- **Questions 3 and 4 keep named handoff values**, and the specific answers are taken over the general rule:
  concession.licensed_add and concession.licensed_add_ration (question 3: keep Q6's values) and the five
  realloc.tools.reach.b21.* rows (question 4: keep Q7's reach values) stay as adopted. Without these, the union would have raised
  concession.licensed_add's high from 0.07 to 0.7 and lowered and widened the B21 reach rows back toward B15's. nonfab.licensed.share
  and share_ration are not named in question 3 (it asked about the two concession rows), so their C-graded high ends take the union.
- **Where the census rule recomputed a handoff's values first** (hbm_tsv.N_W0), the union is taken with the recomputed values; the
  row is listed under "census rule" in configs/phase8_changes.yaml. No other row moves under both.
- **Result.** 40 parameters widen; 7 kept by questions 3 and 4; 14 unchanged (the handoff's range already holds the prior at the
  ends that take the union, or the prior has no range).

## Section 3: the design answers that change values (questions 2, 7, 9) and those that keep (3, 4, 6)

- **Question 2.** ally.cert_q's high widens to 4.9 quarters (judgement, informed by B17-036/037/038 as before). ally.cert_q.KR and
  .SG copy it (Q7's levers, "as NL and JP"), so they widen with it; they are listed under Q2.
- **Question 7.** etch.headroom's central moves to 0.75; the ends stay (0.45 | 0.75 | 1.6, as the answer gives).
- **Question 9** names three cases, each taken at its stated rule (new methods `stated_rule` and `shifted_parameter`):
  (1) the SA 6691 and House-substitute goods-relief centrals follow "min(record central 0.6, the ceiling's central)": fold.relief_goods
  .SA6691 0.35 -> 0.4 and .HSUB 0.3 -> 0.35, and the concession rows for those texts, which the handoff sets "as fold.relief_goods",
  follow. The service rows are not changed: their rule is not the goods rows' (the House substitute's servicing central is set at
  the lawful 0.7, above the record central, on purpose), and the question names only the goods centrals. (2) fold.prob's central is
  its arithmetic's 0.44 (0.7 x 0.48 + 0.3 x 0.35 = 0.441, which the handoff itself writes as 0.44); fold.prob.HSUB is the handoff's rule
  "each end plus 0.05" read from fold.prob as it now stands, 0.25 | 0.49 | 0.95 (its high follows fold.prob's high, which section 2
  widened to the phase-6 0.9). (3) The concession goods-relief rows for H.R. 8170, SA 6691 and the House substitute take the low 0
  that the handoff states for the concession under S. 4281 (the question sets "the other texts' 0.05" against "S. 4281's 0"; the 0.05
  was carried over from the fold rows by "as fold.relief_goods for the other texts", a phase-7 reading, not a value the handoff
  wrote). Lows below the ceilings' lawful values (which the handoff's own text calls the low end) are not among the three cases, so
  they stay.
- **fold.prob moves under section 2 (its high) and question 9 (its central)**; it is listed once, under "range rule", with its final
  values (0.2 | 0.44 | 0.9). fold.prob.HSUB is listed under Q9.
- **Two mechanism tests pin etch.headroom at its phase-7 central (1.1).** With question 7's 0.75, etch binds at baseline, so
  tests/test_model.py's late-certification test (written where litho binds) sees the Dutch lag move the quarter-4 delay by 0.08 month,
  under its 0.1 threshold, and the service-vendor test finds the all-vendors service cut leaving up to 0.005% more output than the
  joining-vendors cut (4.8e-5 relative; zero at 1.1). Both tests now set 1.1, as they were written; the small non-monotonicity with
  etch binding is left for the lead (docs/phase8/questions/EV.yaml), not investigated as a bug here.
- **Questions 3, 4 and 6: keep.** Nothing to change beyond section 2's exemptions for 3 and 4 (above); question 6 (Q3's HBM mix
  yield) is a structural reading left as it is.

## Question 97 (the two filings)

- **Ingested** (collection Q97, evidence/phase8/q97_filings.csv, archived through the ingest script: S-7cb5e8e5e0 and S-c2d543dc79,
  both fetched with HTTP 200 and their quotes found in the archived text): P8EV-001 Zhenbao's SiC-ring revenue by year (grade A,
  p. 8-1-15 and 8-1-49), P8EV-002 China's CVD-SiC parts market and its foreign top five (grade B: the filing relays Huajing and
  Frost & Sullivan), P8EV-003 CXMT's equipment vendors stable in 2022-2024 and domestic purchases up sharply in 2025 (grade A,
  p. 8-1-1-95). No request carried a contact address (the archiver's browser user agent only).
- **Linked in the derivations** (rather than only in docs/phase7/nearest_evidence.csv, whose two rows now also name them): the
  judgements etch.sic_ring.delta_q (P8EV-001, P8EV-002) and etch.alpha_tool (P8EV-003) cite them as the evidence that informed them,
  so their database grade becomes C (a judgement informed by evidence) from none. Values unchanged: the range rule would allow a
  narrowing on grade A evidence, but neither filing measures the parameter (one supplier's lag to first revenue, not the market's lag
  to extra domestic supply; a timing, not a share of lost imports replaced).
- The raw files went into the shared raw layer (raw/sources is a link to the main checkout's), with their hashes in
  raw/manifests/sources.csv on this branch.
