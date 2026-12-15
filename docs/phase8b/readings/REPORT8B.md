# Phase 8b, block REPORT8B: readings

Section 6 of `docs/prompts/TOY_MODEL_PHASE8B_Q8.md` (the chain, the headline across certification and the BIS response, the value of
information by counsel question, the status). Code: `model/p7out.py` (`old_rows`), `model/p8bout.py`, `model/run.py` (steps p8bchain,
p8bheadline, p8bcounsel), `pipeline/reports/chain_effects.py` (`--phase 8b`), `pipeline/reports/phase8b_status.py`. Data:
`configs/toy.yaml` `phase8b:` and the variants `chain8b_*`, `docs/phase8b/counsel_readings.yaml`, `docs/phase8b/items.yaml`. No model
change, no deviation, no FIX entry.

## 6.1: the chain

- **The pairs.** "The same chain_pairs as phase 8 plus the S4281 pair": phase 8's pairs already hold the S. 4281 headline pair (hold:
  M, TC; fold: M-fold, TCf), so the pair added is the one named S4281, the variant reading of alignment (phase6.allied `S4281`), with the
  retaliation it is reported with (phase6.report.china: `[S4281, R0]`). The certification switch does not act on it (no `leak:` keys:
  CERT.md 2.2), so it shows what the other changes do to the phase-2-row reading.
- **The steps and their settings.** phase 8 (`chain8b_phase8`: cert_legacy, svc_old and FIX-046's old rule) -> Q8 evidence (no values)
  -> certification (`chain8b_cert`: the switch at its default, C-B-fast) -> servicing reach (`chain8b_svc`: q8, bis_response
  unspecified) -> timing (the timing rows' values) -> Q5 supersessions (no values) -> FIX-046 (`default`: the default model). The
  steps that move no value (Q8 evidence, Q5 supersessions) are kept so that the chain shows they move nothing.
- **FIX-046's old rule before the merge.** Block FIX046 adds `model.import_backlog` (`once` | `twice`) and the anchor `&fix046_old`. So that
  this branch parses and runs alone, the chain's variants set `import_backlog: twice` directly (a key the model ignores until FIX046
  merges); after the merge it is the same setting as `*fix046_old` (the lead may write the anchor in its place). If FIX-046 moves
  parameter rows, they go under a change `FIX-046` in configs/phase8b_changes.yaml and the step names it.
- **Rows the structure reads before their step (`old_rows`).** The certification step turns on C-B-fast, whose (c)(3) rule reads
  `cert.rule_q.fast + t.apa_overlay`; `t.apa_overlay` (and `t.allied_rule`, read by C-B-partial) are block EV8B's timing rows, whose
  values the prompt puts in a later step ("timing"). Moving the timing step first would leave it with no effect (nothing reads the rows
  before the switch) and fold the timing values into the certification step. So the timing rows keep their own step and, before it,
  stand at their old values: `t.apa_overlay` 0 (Q5's legal ceiling, row 1: ECRA 1762 removes APA review, so no overlay; the rule before
  Q8-LC-01) and `t.allied_rule` 0 / 1 / 6, its old counterpart `scenario.impose_lag_q` (EV8B.md, "Timing rows"; read only by
  C-B-partial, not at the default). `model.p7out.step_tables` takes them from `phase8b.old_rows`; phase 7's and phase 8's chains have
  none and are unchanged. `cert.rule_q.fast` and `.slow` (new with the certification change) enter at their values in that step: they
  are the switch's rows.

## 6.3: the headline across certification and the BIS response

- **What exists.** Block CERT's `phase6.cert_report` already gives every certification scenario in `headline_grid6.csv` (columns `cert`,
  `cert_bounding`), at every slice and policy, with the all-chips stock. So p8bheadline adds only the BIS-response dimension: the rows
  under the unspecified response are headline_grid6.csv's (lead slice); R-direct, R-component, R-slow and R-modify are run on the same
  draws with `model.bis_response` set. Checked on 200 draws: the unspecified rows taken from headline_grid6.csv and computed directly
  are identical (all 1,248 rows, every quantile, difference 0).
- **"The S4281 pair"** read as CERT read it (CERT.md 2.4): the headline pair, hold and fold, at every reallocation policy
  (`phase8b.headline_pairs`, the same eight pairs as cert_report).
- **Combinations.** From `model.reach.combinations()`: a coherent pair is run; an incoherent one (R-slow with C-B-fast or C-B-partial,
  R-modify with C-B-fast or C-B-slow) is left out and listed (`cert_headline8b_combinations.csv`, "left out"); a response under C-A or
  C-none has no (c)(3) rules to act on, so it is reported once, as the unspecified rows ("as unspecified"), not run again. R-slow and
  R-modify leave the reach as drawn (SVC.md), so their rows equal the unspecified rows of C-B-slow and C-B-partial (a test checks it);
  they are run anyway, so the table shows it rather than asserting it.
- **When a response's coherent scenarios exclude the default** (R-slow, R-modify), the run takes the first of them as its
  `cert_scenario`, so no incoherent pair is computed.

## 6.4: the value of information by counsel question

- **(a)** The parameters of a question: the `counsel_q:` tags in derivations.csv (the first sentence after the tag, parenthesised
  explanations taken out) and the exact row names (or wildcards) in COUNSEL_MAP.csv's `parameter_or_switch`. Their value of
  information is worth_learning.csv's `voi_score` (conditional EVPPI as phase 8 set it up): the sum and the largest. The ranking on hand
  is phase 8's canonical run's, which predates every phase-8b row, so most tagged rows are "not ranked" until pipeline.validation.voi runs
  on phase 8b's canonical run; the status says so.
- **(b) Readings as settings** (docs/phase8b/counsel_readings.yaml, one entry per question and reading, with the rows of COUNSEL_MAP.csv
  each comes from). The judgements taken in writing it:
  - **Held at the end.** Each tagged parameter a reading moves is held at its own low, high or central (the row's value in the
    canonical table), not mapped onto a half range; the other parameters are drawn as in the canonical run (a held row drops out of the
    draws; every other row keeps its own random stream, so the readings are paired).
  - **Where the map says "at Q8's values" or "the central"** (Q4 distributive: the (c)(1) column at Q8's values; Q10's Act-needed
    reading: "the data- and parts-borne share only (central 0.5)") the reading holds what the map names: Q4's two reach rows at the
    high end (a compelled licence with a denial policy) against the low end (toward today's column), Q10's split at its central.
  - **Questions about which certification limb is lawful** (Q1, Q2, Q9, Q11) set the scenario the reading makes lawful and the other
    does not: Q1 and Q2, C-A against C-B-fast (the same two settings, so the same spread); Q9, NL on C-B-partial against C-none (on
    "does not qualify" the partial adopter's routes are C-A, which is Q1's question, or nothing); Q11, NL on C-A against the default.
    Which limb is filed stays the executive's choice and is reported side by side in 6.3; these spreads say how much the lawful set
    matters, not a weighting.
  - **A base other than the default** where the parameters a question moves are read only under another setting: Q10 (the Dutch split,
    and the Dutch measure's date through ally.cert_q, the row t.NL_measure's union is: CERT.md section 4) with NL on C-A; Q12 likewise
    for Japan. At the default (C-B-fast) these questions move nothing; the status shows the base beside the spread.
  - **What a question moves that the model does not read** at its base is said in the entry's `unread` (t.us_rule, t.cert,
    t.NL_measure, t.JP_measure; ally.imposed_extra.KR and .SG, read only under kr_sg_imposed jp_copy; Q6's "lowering the timing highs
    under 706(1) review", which COUNSEL_MAP itself says is not made before counsel answers). model.bis_response (Q5's rows 14-15) adds
    nothing to Q5's held 3(c)(3) cells, which already sit at the ends the response would map them onto.
  - **Q6** is read as two readings: exempt (no overlay; the fold's goods relief may reach its high, which rests partly on there being no
    APA review) against APA applies (the one-month overlay; the relief toward its low). **Q7**: implied reasonable time (C-B-fast, the
    fold's certification slip at its low) against no enforceable date (C-B-slow, the slip at its high). **Q12**'s two sub-questions
    (non-resident servicing; the Cabinet Order route) are taken together, each reading at the ends that move the delay the same way.
- **The pairs and the measure.** The S. 4281 pair at no reallocation, hold (M, TC) and fold (M-fold, TCf), relative delay on installed
  compute at 8, 16 and 28 quarters. The spread is the largest less the smallest of the readings' medians; beside it the median over the
  draws of each draw's spread. Ranked by the larger of hold's and fold's spreads at 16 quarters.
- **A first look** (200 draws in the scratchpad, not cited; the canonical run gives the numbers): Q8 (J1 against J2) and Q5 (Reading B
  against A/C) move the 16-quarter median by about 9.5 months each, then Q7 (3 to 5), Q10 (4.4, on C-A), Q9 (1.8), Q12 (1.7, on C-A),
  Q1 and Q2 (1.0), Q11 (0.9), Q6 (0.4 to 0.5), Q4 (0.15), Q3 (0: the US-persons cell's low end, 0.85, barely moves the US lever's
  reach).

## 6.5: the status

- `pipeline/reports/phase8b_status.py` runs before phase 8b's canonical run exists: it takes the canonical run from the database where
  the database is here, else from evidence/tables/run_roles.csv, and treats it as phase 8b's only if its folder holds
  cert_headline8b.csv; otherwise each section that needs it says it waits. Headline and robustness are read from the run's own files
  (headline_grid6.csv, ROBUSTNESS.csv): the database's tables carry no cert column yet.
- docs/phase8b/questions.yaml is written by the status from the blocks' files (each entry with its block); a closed question is listed
  with its answer under "Decided during the phase", not as a question.
- docs/phase8b/items.yaml lists every numbered item of sections 1-6 (sub-items included); sections 1-5 are "done" from the blocks'
  readings, section 6 and the general line "pending" for the lead.
