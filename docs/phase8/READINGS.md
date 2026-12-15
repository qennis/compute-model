# Phase 8: readings

Where an answer in `docs/prompts/TOY_MODEL_PHASE8.md` needed reading, or two answers met, what was done and why. Quinn's answers are
final; none is reopened here. Each block's own readings are in `docs/phase8/readings/`:

- `EV.md`: sections 1 and 2 (the census-correction rule; handoff values against the range rule), Q2, Q3, Q4, Q6, Q7, Q9, Q97, Q98.
- `STA.md`: Q5, Q8, Q13, Q16, Q100.
- `STB.md`: Q18, Q19, Q20, Q21.
- `VOI.md`: Q96, Q12 and section 4.5 (the reallocation question, and what "conditional EVPPI of the reallocation block" means here).
- `FIX036.md`: the etch service cut that exceeds a smaller cut late in the run (a stated rule, not a bug; the question it raised is
  closed).

## The lead's readings

- **Answers that change nothing.** Q3, Q4, Q6 (keep the handoffs' values), Q10 (RUNLOG.md and ASSUMPTIONS.md stay in `docs/`), Q12
  (losses 9 and 1, the two compound decisions weighted equally), Q14, Q15 and Q17 (phase 7's readings confirmed): no change, recorded in
  the item list.
- **Q8 met Q19.** Block STA decided which flags the backtests carry before block STB made fractional tools the default. Read
  together ("a backtest must test the model as run"; "count every group fractionally, for consistency"), the YMTC and light-source
  backtests count fractionally too (D190); SMIC's already did.
- **The chain's order (4.2).** Phase 7's canonical run, then Q100 (a fix, before any value moves, as the prompt orders it "before the
  canonical rerun"), the census rule, the range-rule reconciliation, the answers that move values (Q2, Q7, Q9), then each structure answer
  in turn (Q5, Q16, Q18, Q19, Q20, Q21, Q13). A row moved by more than one change is listed under the first, with its final values
  (block EV's reading). Q18's rows are read only by the variant stock_in_china, and Q13 adds a reported series without changing a value:
  both are steps so that every change is accounted for, and both show no effect on the frontier-usable series.
- **Q11, the archive.** At the start of the phase (21:23 UTC, 21 October) a single lookup was served, so the copy pass ran as phase 7
  set it (one worker, one copy a minute); its first copy request was refused (HTTP 429), so it stopped and Save Page Now was not
  started. The end-of-phase test is recorded in the item list.
- **Q99.** The rerun on a Linux machine with 16 GB or more is listed as an open item (`docs/phase8/open_items.yaml`), not a question.
- **Questions.** The blocks raised three genuine judgement calls (docs/phase8/questions.yaml); block EV's question about the etch
  service cut was a possible bug, investigated and closed (`FIX036.md`).
