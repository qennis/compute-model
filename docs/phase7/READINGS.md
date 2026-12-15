# Phase 7: readings and choices (docs/history/TOY_MODEL_PHASE7.md)

Where the prompt, a decision or a handoff left a choice open, the reading taken is recorded here, with the reason. The rule for
handoffs (prompt, "Rules"): where a handoff is ambiguous or conflicts with another, take the reading closest to its text, log it,
and list it as a question; no internal debate. Each entry that is also a question for Quinn says so; `PHASE7_STATUS.md` lists them.

## Decisions on the reorganisation's questions

- **Decision 1 (phase-6 status in docs/RUNLOG.md).** `docs/reorg/p6status_completed.md` is appended verbatim. It begins with the
  session's cycle-3 notes, which belong under phase 6's cycles, and then has the heading `## Phase 6 status (2026-10-15)`, so the
  file's own heading is the `## Phase 6 status` section; the one-line note sits just before it, and nothing in the file was edited
  (its first line, an HTML comment saying it was not appended, is part of the file and stays).
- **Decision 4 (Save Page Now and the Wayback copy pass).** The single test request went to the archive's lookup API
  (`web.archive.org/cdx/search/cdx`, 15:56:23 UTC on 16 October) and was answered (HTTP 200), so the copy pass was started
  (`python -m pipeline.raw.wayback_pass --workers 1 --copy-gap 60`). Its first copy request (`web.archive.org/web/<timestamp>id_/...`,
  15:56:49 UTC) was refused with HTTP 429, and the pass stopped there, as it is built to: the archive still refuses this machine's
  page requests, though it answers lookups. Both steps are therefore skipped, as the decision says for a refusal; nothing was
  submitted to Save Page Now. The one source the pass reached (S-095c209e45) records the refusal in its fetch.json. The commands,
  for when the archive serves this machine again: the copy pass above, then `python -m pipeline.raw.save_page_now` (one request a
  minute at most, stopping at the first refusal), then `python -m pipeline.raw.manifest` and `make reproduce`.
  **Second test (21:04 UTC):** a single lookup and a single copy request were both served (HTTP 200), so the copy pass was run as the
  decision gives it (`--workers 1 --copy-gap 60`, 21:05:29Z). It looked up S-095c209e45 (an SEC 10-K; a capture of 1 April 2026, recorded in its fetch.json), and
  its first copy request was refused (HTTP 429, 21:05:31Z): the pass stopped there (1,368 sources not reached, 37 already done) and,
  the first refusal having come, Save Page Now was not started. The raw layer still verifies (2,646 files; fetch.json is not a hashed
  payload). The same commands stand for when the archive serves this machine for longer.
- **Decision 11 (grades).** The evidence database's grade is computed in one place (`pipeline/derivations/grades.py`) and written
  for every parameter by the derivation generator to `evidence/tables/parameter_grades.csv`, which the model's range audit and
  sensitivity steps read (config key `grades_file`); `model.scenarios.evidence_grade` and `run.ledger_grades` are gone, and the
  pair ledgers are no longer a model input (the pipeline's run id hashes the grades file instead). The width rule now applies to
  every grade below B (C, D and none; the ledger grade had no D). `ally.cert_q` is linked to B17-036/037/038 as a judgement
  informed by evidence (grade C); its values are unchanged. Linking it exposed FIX-007, which regrades 29 more judgement rows from A
  or B to C. Whether to widen `ally.cert_q`'s high end to B17's slowest lag (4.9 quarters, grade A) is listed as a question: the
  range rule would allow it, but the row's quantity (certification under a statutory deadline) is not the record's (voluntary
  alignment), and the decision asked to link or regrade, not to change values.

## A.1: the proposals table, and decision 10 against the range rule

- **The handoffs' proposals are adopted as proposed (decision 10), not in the range rule's widen-only form.** CONVENTIONS.md (binding)
  keeps the range rule: a range may be narrowed or its central moved only on A/B evidence. Quinn's decision 10 adopts the Q3-Q7
  handoffs now; phase 6's decision 7 had likewise re-centred B21's vendor shares on grade-C evidence "by Quinn's explicit decision,
  not by the range rule". Reading decision 10 the same way, a proposal is adopted with the handoff's own values, and
  `evidence/tables/proposals.csv` records for each one what the range rule alone would have allowed (`range_rule_alone`: a new row,
  a widening, A/B evidence, or "the range rule alone would have kept the widen-only union"). The handoffs' own widen-only and
  fallback alternatives are kept beside each proposal (`alternative_*`). **Question for Quinn:** confirm that decision 10 overrides
  the range rule for the handoffs' proposals, or name those to put back to their widen-only form (the column lists them).
- **How the proposals became evidence.** Each handoff's proposals were transcribed (subagents, one per block, then checked by
  `pipeline.evidence.proposals`) into `evidence/proposals/<block>.yaml`; each proposal with values was ingested through the ingest
  script as an evidence row of its own (its id, e.g. Q3-P01; graded as the handoff grades it; its basis as the derivation; the
  claims it cites as depends_on), so a parameter adopts it through a derivation that reads that row (`adopt_claim`). Every claim the
  research teams verified was already in the evidence table (the migration took them all); the 138 proposal rows are the only new
  ones. Q1 has no handoff: its proposals come from its SUMMARY (section 5), bracket.md and drift_estimates.csv; most were
  implemented in phase 6, and only the 7 that were not are listed (Q2: 2).
- **Conflicts and gaps found while transcribing** (each resolved by the reading closest to the handoff's text; questions where marked):
  - Q5 keeps `concession.licensed_add_ration` and `concession.licensed_add` unchanged; Q6, the handoff on licensed flows, proposes
    0 / 0.02 / 0.07 for both on its own measurements (the H20 and H200 concessions). Q6's are adopted (the handoff that proposes a
    change, on the quantity it studied); Q5's keep rows are superseded. Question.
  - Q4's handoff gives per-chip design growth 0.00 / 0.05 / 0.09 (total 0.03 / 0.10 / 0.20); its derivation claim Q4-D-005 still
    shows the earlier 0.04 (its LOG says the rate was recomputed after the independent check). The handoff's values are used.
  - Q6's ration level low end is 0.005 in the handoff and 0.0 in flows.csv; the handoff's is used.
  - Q7 compares its donor reach with B15's common row (0 | 0.1 | 0.4), but the model reads B21's per-group rows under decision 7;
    its values are put on those rows (for TSV etch and deposition, whose rows it says to keep at B15's values, that lowers them).
    Question.
  - Q5's per-text relief rows do not all follow its own rule against legal_ceiling.csv (the SA 6691 and House-substitute goods
    centrals sit 0.05 below the ceiling's, and the lows at 0.05 below the lawful values); the handoff's rows are used as written.
  - Q7 proposes an SG lever but no SG leakage row (see the Q7 block below for the reading taken).

## B: the Q3 handoff (fleet split, idle tools, reallocation; D140-D143)

- **"A lag of about 2-8 quarters on `ai_inflow`" (Q3-P39).** The model has no separate AI inflow: the AI fabs take their share of the
  fleet's imports, and each group's fleet is one pool. The lag is applied to all of a group's Western imports (`import_qual: pipeline`;
  old rule `import_qual_arrival`). Question.
- **"Apply 1/3-1/4 bits per wafer moved" (Q3-P18).** Applied to the mix channel only (it moves the AI fabs' commodity DRAM capacity to
  AI HBM); parts, consumables and whole tools are not wafers converted, and CXMT's own HBM yield is not applied on top. Question.
- **No central stated** for Q3-P39 (2-8 quarters) and Q3-P18 (1/4-1/3): the midpoint, drawn uniform (the handoff gives a range only).
- **`fleet.logic.ai_hbm_share`:** the handoff's own arithmetic gives 42/79 = 0.53 but it proposes 0.50; the proposed value is adopted
  (closest to the text) and the gap noted in the derivation's reason.
- **`etch.headroom`:** the handoff says "keep (B14's 0.45 / 0.75 / 1.15 remains the best estimate ...)", while the row is 0.45 | 1.1 | 1.6.
  "Keep" is read as keeping the row; the parenthesis as a comment. Question (the B.4 review also flags this central against the
  B-grade direction that etch, not litho, binds).
- **Idle tools by kind:** warehoused tools (kind 1, new row `idle.warehoused.share`, 0 | 0 | 0.1) enter the idle pools as under-used
  capacity (kind 3) does, with no installation lag of their own; installed-not-qualified tools (kind 2) are the qualification pipeline
  above, not a pool. The acceptance records behind kind 1 come from fabs that are not AI fabs.
- **Backtests:** the SMIC and YMTC backtests keep the rule before (their configs do not set the new flags). Question: should the SMIC
  backtest carry the import pipeline too?

## B: the Q5 handoff (fold timing, depth and ceilings per bill text; D144-D147)

- **Fold timing as a mixture (Q5-P04 to P09, P48).** A fold is fast where the draw `fold.q_fast_u` falls below the text's fast share
  (`fold.q_fast_share.<text>`, fixed values as the handoff gives them); the handoff asks the severity coupling to act "on the share,
  with `down` meaning more fast folds"; the share is a fixed value per text, so the coupling acts through the draw, placed in the copula
  group `fold` as `down` (a test checks that a high factor gives more fast folds).
- **Depth capped per text (`fold_ceiling: text`).** Where the handoff gives per-text rows only for S. 4281 and the House substitute
  (`concession.relief_service`, `fold.cert_extra_q`), SA 6691 and H.R. 8170 keep reading the single rows. `fold.prob`'s House-substitute
  row is selected under the same flag though fold.prob is not a depth (the block file's instruction).
- **Values as written where the handoff's own rule gives another number:** the SA 6691 and House-substitute relief centrals sit 0.05
  below "min(record central 0.6, the ceiling's central)"; `fold.prob` is proposed at 0.45 where its arithmetic gives 0.44;
  `concession.relief_goods` for the other texts takes the fold rows' values including their 0.05 low (S. 4281's concession low is 0).
  Question: should the rule's numbers replace the written ones?
- **The Dutch joint fold's sensitivity** (`nl_joint: sensitivity`, row `allyfold.NL.solo_prob_fold.sens`, a judgement citing Q5-P31's
  claims) is a variant, as the handoff suggests, and joins the robustness set with the two old rules.
- **Q5's keep rows on `concession.licensed_add` and `_ration` are rejected** in favour of Q6's proposals on the same rows (see A.1).
- **Possible bug, to be logged before any fix:** under M-fold the Dutch certification lag is `ally.cert_q + fold.cert_extra_q` in every
  draw, folded or not (the phase-4 and phase-5 tests set the extra to zero so that a draw with no fold equals hold).

## B: the Q4 and Q6 handoffs (the chip stock, retirement, non-fab flows; D148-D158)

- **The headline counts the frontier-usable stock** (`stock_def: fu`, threshold `fu_threshold: T2k`; old rule `stock_all`; thresholds
  `fu_1k`, `fu_10k` as variants). This changes what "installed compute" counts in the main outcome (`relative_installed`); the plan
  names the outcome but not which chips count, so the deviation register records it. Question.
- **Scarcity `s_t` is not defined in the handoff** (Q4 section 4: "L_e x (1 + lambda s_t)"; retirement.csv: "h_e x (1 - k x
  s_t/(s_t+eps))"): read as s_t = max(0, 1 - N_Z/N_Z_baseline) at the step before; "capped by conv.life_max_q" is applied at every step.
  Question.
- **In use under the frontier-usable stock** (Q4 section 6 gives rows only): used = min(use x c0, (use + usable x (1 - use)) x c +
  scattered_usable x (1 - use_scattered) x c_scattered).
- **The leased part of the starting stock under `fu`:** `rent_stock0` includes offshore compute, which Q4 counts as frontier-usable;
  kept as rent_stock0 x N_Z0_all x rented.fu_share / the FU stock, capped at 1. Question.
- **The licensed cap** "rises only with US sales": a concession adds within its state but never raises the cap; the cap binds before
  the CHIPS lever's reach. Question: should a concession raise it?
- **The remote-access rule's timing:** "P(in force by end-2027)" and "2 / 4 / 8 quarters from enactment to effect" do not fit
  together; read as enactment within 2027 (0 | 2 | 4 quarters), taking effect after the lag. Question.
- **Deferred:** Q4-P03 and Q4-P07 (the in-China-only stock readings; no structure reads them, and the headline includes offshore
  rental); Q6-P27, P28 (the Chip Security Act: no effect size in the handoff). Rejected: Q6-P26 (`frontier_share`, "a flag, not a
  discount"). Question on the deferrals.
- **Kept Q5 and Q6 rows on the same parameter** (`concession.licensed_add_fill`): the two keep rows' evidence and reasons are joined.

## B: the Q7 handoff (HBM tools, vendors and allied reach; D159-D163)

- **Korean and Singaporean levers on the HBM bonders** (`hbm_kr_sg`; old rule `hbm_kr_sg_off`): "SG/NL (ASMPT, Besi; lever follows the
  exporting site)" puts the whole share on SG, since the handoff adds only KR and SG levers; SG has no leakage row and reads
  `ally.leakage.KR` (the KR reason, no precedent for enforcing the EAR against non-US firms, holds for Singapore); "in the same form as
  NL and JP" makes `ally.cert_q.KR` and `.SG` copies of `ally.cert_q`. Only the mirror scenario M carries the KR and SG keys: M-fold's
  certification slip, M-fold-p4's relief levers and the S4281 scenario are not extended to them. Question.
- **Only the Korean and Singaporean bonders' heads follow their levers;** the US and Japanese bonders' heads stay in the uncut remainder
  ("splits by vendor lever with the uncut remainder as today"). Question.
- **HBM tools counted fractionally** (`hbm_whole_tools: false`, not asked for; old rule the variant `hbm_whole_tools`): with the
  handoff's tool counts (TSV etch 2 | 5 | 15, deposition 3 | 8 | 20, bonders 6 | 25 | 90) whole-tool floors lose 4-20% of a group's
  Western tools at baseline at the centrals and up to 61% in a draw, broke the starting chip stock's calibration and let a scenario's
  AI subfleet exceed its baseline; counted fractionally (as configs/smic.yaml counts its ten-scanner fleet) all three invariants hold.
  The old rule stays a variant but does not join the robustness set: under the adopted counts it is an artefact of rounding, not an
  alternative model. Question (keep, revert, or count every group fractionally).
- **Process tools' node_x** (`process_node_x: q7`, old rule `process_node_x_rows`): the HBM tables (TSV, bonding, other) drift on the
  rest of the fleet as on the AI subfleet; etch keeps its own rows (no evidence on process tolerance at mature against advanced nodes).
- **Keep rows whose live values differ from the handoff's** (Q7-P64 `fleet.hbm.ai_fab_share`: "keep 0.5 | 0.85 | 1.0", live 0.15 | 0.85
  | 1): read as keeps, values unchanged.
- **Rejected:** Q7-P13 `hbm.bond.share_dom` and P21 `hbm.metro.share_il` (on no lever, already in the uncut remainder, read by no
  code). **Deferred:** Q7-P18 (ACM's exposure to US parts; no values in the handoff).

## C: evidence quality

- **Which rows the census covers.** C.1 asks for every row that feeds a derivation after step B. The census first checked the 918 rows
  load-bearing at A.1 (the derivations' rows, the handoffs' proposals and the claims they cite); after the blocks, B.4's links, the fixes
  and the corrections were merged, `census select` found 1,084, and the 187 not yet checked went to five more fresh checkers (batches
  21-25). A correcting row (the census's own, collection CEN7; the first audit's, AUD7) is made from a checker's verdict on the row it
  corrects, so it takes that row's batch and is not checked again.
- **Grades of "own reasoning" rows.** Checkers treated alike rows differently (C or D). The rule applied to all of them in the
  corrections: D when nothing the row cites bears on its value; C when the value is a judgement on cited facts that do bear on it.
- **Corrections and the range rule.** A correction carries into a parameter when it widens it, or narrows it or moves its central on
  grade A/B evidence (CONVENTIONS.md, rule 2). A grade-C correction that would move a central does not: the parameter keeps its range and
  its derivation becomes a judgement informed by the corrected row (litho.light_src.us_share: the corrected central is 0.3, grade C; the
  parameter keeps 0.6). Question.
- **Corrections that bear on the handoffs' adopted values** keep the handoff's values (decision 10 adopts the handoffs as written); each
  is a question for Quinn (between the C.1 markers in docs/phase7/questions.yaml).
- **C.2's population** is the current evidence (rows no later row supersedes) outside the census's rows, the first audit's sample and
  the correction collections, drawn after the corrections (seed 20261017; 15 rows a grade stratum, as the first audit).

## Commits

- `make check` passes at every commit on main's line. The research blocks' agents committed in steps on their own branches with the
  small-replication snapshot test set aside, as instructed: a block's new defaults change the snapshot, which is updated once, in the
  merge commit, after the block's deviations are registered. Those intermediate branch commits pass every other check.

## D: the value of information

- **The common factor.** A copula group's members are drawn together through one factor (sample.<group>.factor), which D.2 reports
  apart as structural, with the group's signal attributed to its members (voi_structural.csv). A member's own EVPPI still includes the
  factor's signal, since its draws track the factor (about 0.65 for china_soften); below the top two, the ranking mostly reflects it
  (found while rebuilding the elicitation targets). The ranking is left as the plan defines it (D139); ranking with the factor held fixed
  is a question.
- **Interactions.** The boosting check on a block's interactions is reported beside its own permutation floor; where its value above
  the floor exceeds the additive value, the gap list says so, block by block (docs/GAP_LIST.md, section 3).
