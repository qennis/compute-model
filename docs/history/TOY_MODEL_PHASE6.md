# Prompt for Claude Code: phase 6, finishing what phase 5 left undone (~4–6 hours)

You're working in `~/Projects/MATCH`. Read these first:
- `RUNLOG.md`, `## Phase 5 status`, especially "Not done" and the questions;
- `TOY_MODEL_PHASE5.md`, sections A2 and A7;
- `research/Q1/` (`SUMMARY.md`, `bracket.md`, `drift_estimates.csv`);
- `research/Q2/` (`SUMMARY.md`, `model_handoff.md`, `curves/cliff.csv`, `curves/operating_point_sweep.csv`).

Keep caffeinate running as in phase 5 (detached, checked every cycle, killed at the end). Log every decision, commit after every cycle, and keep tests passing.

## Three phase 5 instructions that were not followed, and are now required
These are Quinn's decisions, not open design questions. **Don't settle them by internal debate.** If something blocks implementation, log exactly what blocked it and implement the closest version that keeps the decision intact.

### R1. Implement A7: yield curves replace `node_x`
Do exactly what `research/Q2/model_handoff.md` specifies.
1. **Remove `node_x`.** Don't widen it or re-centre it. For each fleet segment and each channel (overlay, focus, CD), use Y_rel(Δ) = exp(−ln2·(Δ/Δ50)^β), with Δ50 and β drawn from `curves/cliff.csv` (P10–P90).
   - AI logic: SMIC N+2.
   - AI HBM: CXMT G4.
   - Rest of the fleet: 28nm.
   - Overlay: RSS.
2. **Translate** Q1's yield-unit drift on the AI subfleet to physical error with Δ = Δ50_AI·(D/ln2)^(1/β_AI), then apply the rest's curve. Map subsystems to channels using the handoff's list.
3. **The set-up downtime split** that phase 5's debate wanted first: split calibration's set-up downtime (uptime) from its yield effect as part of this step. Don't treat it as a precondition.
4. **Variants:** SMIC N+3; HBM on the N+2 curve; rest at 16/14nm; linear overlay.
5. **SMIC's operating point** is a scenario slice: the litho-limited reading (effective OPO about 4.1–4.5 nm) and the defect-limited reading (2–2.75 nm). Report both, never averaged.
6. **Check and report:** the rest's loss falls sharply; the AI subfleet's relative loss rises; donor-pool timing under full priority changes.

### R2. No common severity factor
- Remove `svc.severity.*` from the default. Draw each subsystem row independently from its Q1 triangular, centred on Q1's central.
- Physical coupling enters only through the reference-coupling term (U·r·t on the loop-dependent rows, from `dependencies.csv`).
- Keep the severity-factor version as the variant `drift_common_factor`, for robustness only.

### R3. Slice p (the set-up gate)
- Implement the event-driven row as loss = λ × per-event loss × p.
- Report every headline table at **p = low / central / high**, using Q1's bracket. Never average over p.
- `gate_fails` (p = 1) stays as the top slice's check.

## Decisions on phase 5's questions
4. **Dutch solo fold:** draw it **jointly** with the US fold. Raise its probability conditional on a US fold, using Nexperia's timing (9 days after a US concession) as the anchor. Keep an independent Dutch-fold probability only for the case where the US holds, set lower.
5. **US reimposition** after an ally folds alone: a **variant only**, not in the default.
6. **Scanner slack:** add a scanner-slack row for SMIC's advanced lines, so they can be etch-bound. Calibrate it to B20 and CSIS (scanners in slack, etch and deposition binding). Re-run the SMIC backtest and report the share of draws within the record (1.3–5) and at its central (about 2.7).
7. **HBM back end:** re-centre the vendor shares and donor reach on B21 (grade C). TSV etch, deposition and metrology are about half US-origin; thinning is Japanese; bonders are Korean.
8. **Rest headroom:** add a headroom row for the rest of the fleet, with a wide range including zero. Re-report the rest's cost.
9. **Late certification:** "imposed from the deadline" means from the deadline itself, with no added imposition lag.

## Order of work
1. R2.
2. R3.
3. R1.
4. Decisions 4, 6, 8, 9.
5. Headline re-run.
6. Decisions 5 and 7.
7. Sensitivity and the SMIC backtest.

Steps 1–5 are required.

## At the end
Kill caffeinate. Add `## Phase 6 status` to `RUNLOG.md`, with:
1. **Confirmation that R1–R3 were implemented as specified,** or exactly what deviated and why.
2. **The effect of each change** on the headline, paired on the same draws.
3. **Headline:** fade + hold and fade + fold, by reallocation policy, at p low / central / high, under both operating-point readings. Lead with p central and the defect-limited reading. Give installed compute first, in-use beside it, with 5–95% bands, and say which size claims are robust. Put the full grid in a table file.
4. **Fold by country,** with the joint Dutch fold.
5. **SMIC backtest** with scanner slack.
6. **The rest's cost,** with the curves and headroom.
7. **Top 10 Sobol parameters** with grades, and questions for Quinn.
