# Hill-climb round 2, block TS: the truce collapse's depth by input group (D-HC-12's split)

D-HC-12 (docs/hillclimb/DECISIONS.md, after debate 2) set retal.TC.depth to 0.5 | 0.9 | 1 and recorded a split of the depth by input
group (minor metals against rare earths and cells) as a candidate needing evidence per group; both sides of debate 2 proposed it
(B.md point 3, A_rebuttal.md point 1). This block makes it. Deviations D217 (the structure: model.tc_depth) and D218 (the variant
tc_depth_shared in the robustness set), the next ids after main's D216. No FIX entry: nothing was a bug. The two new rows go through
their derivations (CONVENTIONS.md section 2); no evidence was ingested (every row cited was already in evidence/tables/evidence.csv).

## 1. Which of TC's inputs are in which group, and why

TC (and TCf, TC6 through `base`) names retal.TC.depth for eight inputs, cascade 1. The quantity, as D-HC-12 fixed it, is the sustained,
all-destination share of China's direct supply withheld. An input joins a group only where the record measures that quantity, or the
same instrument, for the input itself.

| input | group | the record on its own depth |
|---|---|---|
| gallium | metals | B3-009-c1 (A): China's exports -94% in 2025 (GACC, 14,364 kg to 911 kg); B3_episodes-005 (A): the December 2024 ban (MOFCOM Ann. 46) -100% of the direct flow to the US on paper, and 600 kg to all destinations in Jan-Aug 2026, after the Busan suspension |
| germanium | metals | the same ban instrument (Ann. 46 names gallium, germanium and antimony alike; B3_episodes-005.1, A); P4A-010 (A): exports 7,520 kg in Jan-Sep 2025 against 36,656 kg in Jan-Sep 2023, -79.5% |
| dy_magnet | ree | P4S-011 (B, upheld): Y/Dy/Tb exports about -50% against the prior 12 months since April 2025; P4S-051 (B): Dy/Tb to Japan -75% in 2025, zero in H1 2026 |
| nd_magnet | ree | P4S-005 (B): China's magnet exports -77% worldwide in May 2025 against March; P4S-004 (B): -93.3% to the US |
| faraday | ree | its Chinese input on the record is terbium (west.faraday.china_share cites P4S-050: US terbium imports 100% Chinese); terbium is one of P4S-011's three elements |
| tungsten | shared | only a licensing episode (B3_episodes-008, B: tungsten products -18% to -42%, Feb 2025 controls, "R1 sustained"), R1's quantity, not a ban or a TC cut |
| inp | shared | indium is in the same February 2025 licensing package (B3_episodes-008: AXT permits delayed); no ban depth |
| battery | shared | the October 2025 battery controls (MOFCOM No. 58) never took effect: suspended to 10 January 2027 (P3S-019-c1); no depth at all |

Choices and caveats:

- **Battery is not with the rare earths.** The brief and both debaters grouped "rare earths and cells"; no P4S row measures cells, so
  by the rule above battery keeps the shared row. Numerically the shared row and the rare-earth row are both 0.5 | 0.9 | 1, so what
  this decides is only whether battery's depth is drawn with the magnets' or with tungsten's and indium's.
- **Tungsten and indium are minor metals but not in the metals group.** Their kind is the metals', but the only depth on their record
  is a licensing episode (18-42%), which D-HC-12 places in R1's world. B3-009-c1's ban depth does not measure them, and the brief's own
  rule (an input with no evidence of either kind keeps the shared row) applies.
- **Faraday is with the rare earths.** A Faraday rotator's garnet holds terbium and, in its substrate, gallium; the record's Chinese
  input for the row is terbium (P4S-050), so it reads the rare-earth row. Both group rows share the central and high, so the choice
  moves only the low end (0.5 against 0.79).
- **Germanium is with gallium on the instrument**, though B3-009-c1 measures gallium and antimony only. Its own all-destination record
  (P4A-010) is what sets the metals row's low (section 2).

## 2. The rows (params/china_hillclimb_ts.csv; block hillclimb_ts)

**retal.TC.depth.metals 0.79 | 0.9 | 1, grade A** (`covers_evidence` on B3-009-c1 [0.81, 0.9, 1] and B3_episodes-005.1 [1]; cites
B3_episodes-005.7, P4A-010, P4S-021).

- **Low 0.79, not the brief's 0.81.** D-HC-12 set the shared row's low at the shallowest sustained, all-destination depth recorded on
  TC's own inputs. Applied to this group, that is germanium's: 7,520 kg in Jan-Sep 2025 against 36,656 kg in Jan-Sep 2023 (P4A-010,
  grade A), a cut of 0.795, rounded down to 0.79 so the range covers it. B3-009-c1's 0.81 is antimony's oxide line and does not measure
  germanium. Two readings of the germanium base: P4S-021 (A) gives 7.5 t against 18.8 t in Jan-Sep 2024, a cut of 0.60, but 2024 was
  already under the August 2023 licensing (its Jan-Sep was half of 2023's), so 0.60 measures the further cut, not the share withheld
  against an uncontrolled flow. The 2023 base has seven months before the licensing (with buying ahead in June and July) and two near
  zero after it; the two errors pull in opposite directions, and I take 0.795 as the comparable figure.
- **Central 0.9** from B3-009-c1 (A). **High 1**: the ban on paper (B3-009-c1, B3_episodes-005.1).
- **The range rule.** For gallium and germanium the range narrows from the shared row's 0.5 | 0.9 | 1 to 0.79 | 0.9 | 1. The rule
  allows a narrowing on a primary source or two independent secondary sources, grade A/B. B3-009-c1 rests on China's customs data
  (GACC, checked by the census on the local copy) and the ban's text: primary, grade A, and measuring this group's own quantity; P4A-010
  is a second grade-A row on germanium. The narrowing removes only depths below 0.79, where the group's record has none. These depths
  were measured under a ban aimed at the US and licensing elsewhere (R2), so a truce collapse that extends the cut to every destination
  cuts at least as deep: if anything, the low is conservative.

**retal.TC.depth.ree 0.5 | 0.9 | 1, grade B** (`covers_evidence` on P4S-011 [0.5], P4S-005 [0.77], P4S-004 [0.933], P4S-051 [0.75]).
D-HC-12's range, on the same rows: low 0.5 from P4S-011 (the sustained all-destination depth), central and high kept (the range rule:
the B rows lie on both sides of 0.9 and no stronger evidence moves it).

**retal.TC.depth stays 0.5 | 0.9 | 1** (grade B), now read under the split by tungsten, inp and battery; its note and derivation reason
say so (values unchanged). Under tc_depth shared every TC input reads it, as before.

Both group rows join the copula group `fold` as `up`, beside the shared row (pattern "retal.TC.depth.*"): heavier retaliation is still
drawn with more folds, but the groups' depths are now drawn apart (each its own PERT, coupled through the fold factor) instead of
being one number. Draws are keyed by row name, so no other row's draws move. `pipeline.derivations.generate --write`: 1,260
derivations, all reproduce; parameter-table version 82dbf10e896f.

## 3. The model: model.tc_depth split | shared

- `model.core.depth_rows(cfg, c_Z)`: under split, an input listed under a group row in configs/toy.yaml `tc_depth_groups` whose value in
  the text is `tc_depth_groups.shared` (retal.TC.depth) reads that group row; every other key (cascade, node:<n>, the relief keys, other
  rows, numbers) is as written. Under shared it returns the text unchanged. `west._retaliation` and `bwest._retaliation` both call it
  first, so the per-draw and batch blocks resolve the same rows; `bwest.west_flags` now includes tc_depth, so the batch sweep's distinct
  configurations separate the two settings.
- Only TC, TCf and TC6 change (no other text names retal.TC.depth); TC6 keeps battery at 0. The cascade (1.0) multiplies each input's
  own direct cut, so the allied exporters' Chinese material is cut at the group's depth too.
- configs/toy.yaml: `model.tc_depth: split`; `tc_depth_groups`; the variant `tc_depth_shared: &ts_old {tc_depth: shared}`, merged into
  every chain7_*, chain8_* and chain8b_* step (each keeps reproducing its run), and a new `chain8b_rs: {<<: [*ts_old]}` for D-HC-13's
  step; phase6.specs and the plan's robustness_rule.specs gain tc_depth_shared (D218; plan sha256 af916ab2...).
- Phase 8b's chain gains a last step, `TC depth split` (variant default; configs/phase8b_changes.yaml lists the two new rows under it);
  D-HC-13's step now runs on chain8b_rs. validation/robustness/spec_classes.csv regenerated: tc_depth_shared is "superseded on
  evidence" (D217 cites D-HC-12), so it leaves the live set, as leak_runoff_exponential did.
- pipeline/reports/decision_brief.py: plain meanings for the two rows (PARAM_TEXT) and the rare-earth row's further research (SETTLE),
  in case either leads the value-of-information ranking.

## 4. The depth slices (step hcdepth)

D-HC-12's slices held retal.TC.depth at 0.5, 0.75, 0.9 (and the flip grid 0.5-1), which then cut all eight inputs at that depth. Under
the split, holding the shared row alone would hold only tungsten, inp and battery. The configuration now holds the rare-earth row with
it (`depth_slices.with: [retal.TC.depth.ree]`; `model.depthslices.held`) and leaves the metals drawn on their own record (0.79-1):

- every slice and grid depth lies inside the range of each row it holds (0.5-1), so no slice cuts gallium or germanium at a depth the
  record excludes (0.5 for a ban the record shows at 0.79-1);
- depth=d reads "the truce collapse cuts every input whose depth the record leaves open at d", and the flip depth is the depth of those
  six inputs at which the S. 4281 choice changes, gallium and germanium drawn. At d >= 0.79 this differs from D-HC-12's reading only by
  the metals being drawn near d rather than at d; below, by the metals not following d down.
- A reader who wants the old reading (all eight at d) can set `with: [retal.TC.depth.metals, retal.TC.depth.ree]`: `held` takes any
  list. I did not run both, since each setting is a full ensemble per depth.

## 5. Bite: the decision pairs before and after (ad hoc, not a run)

200 draws, the lead slice (p central, defect-limited), the canonical sampler (seed 1), the same draws under tc_depth_shared and split
(a scratchpad script; not a registered run, not to be cited). Relative delay on installed compute, months:

| pair | q | shared: mean / p50 / P(>3) | split: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|
| M, TC | 8 | 1.885 / 1.810 / 0.230 | 1.849 / 1.770 / 0.235 | -0.036 | 52% | 2.99 |
| M, TC | 16 | 10.529 / 11.074 / 0.955 | 10.502 / 11.088 / 0.955 | -0.027 | 52% | 4.36 |
| M, TC | 28 | 28.708 / 29.158 / 1.000 | 28.689 / 29.147 / 1.000 | -0.018 | 42% | 5.39 |
| M-full, TC | 16 | -0.262 / -0.284 / 0.095 | -0.289 / -0.310 / 0.095 | -0.027 | 52% | 4.36 |
| M-full, TC | 28 | 1.732 / 0.002 / 0.245 | 1.713 / 0.001 / 0.240 | -0.018 | 42% | 5.39 |
| M-fold, TCf | 16 | 10.296 / 10.573 / 0.970 | 10.262 / 10.744 / 0.970 | -0.035 | 30% | 4.36 |
| M-full-fold, TCf | 16 | 0.220 / 0.001 / 0.115 | 0.185 / 0.001 / 0.115 | -0.035 | 30% | 4.36 |

Reading: the split moves about half the draws (those where the West's binding input is one whose depth now differs), by up to 4-5
months in a draw, but the means move by 0.02-0.04 months and no share at 3 months moves by more than 0.005. The means fall slightly,
as expected: gallium's and germanium's low end rises from 0.5 to 0.79, so the West's own loss is on average a little larger and the
relative delay (China's delay less the West's) a little smaller; the rest is the groups' depths drawn apart, which moves single draws
both ways. The S. 4281 policy choice at 16 quarters (enact if the
mean exceeds 0) is unchanged on these draws for every pair: M, TC stays enact (10.5), M-full, TC stays no bill (-0.29), M-fold, TCf
enact, M-full-fold, TCf enact (0.19, a margin that was 0.22). The canonical run (more draws, every slice) is the lead's.

## 6. Tests

- tests/test_tc_depth.py (7): the config and the rows' values, the groups and the copula group; `depth_rows` maps each group, leaves the
  shared rule, other texts and other keys as written; `west._retaliation` and `bwest._retaliation` read each group's row under split and
  the shared row under shared; split with the group rows set to the shared row reproduces shared bit for bit, and shared reads no group
  row; batch equals per-draw on TC, TCf and TC6 under both settings with distinct group rows; the depth slices hold the shared and
  rare-earth rows inside their ranges and leave the metals' draws as they were.
- Updated: tests/test_phase8b_chain.py (the new step; every earlier step's variant names tc_depth shared; chain8b_rs),
  tests/test_fix050.py and tests/test_import_rate.py (chain8b_rs is a later step, so it runs the new rules).
- `python -m pytest -q -n 4 -m "not snapshot and not slow"`: 753 passed, 10 skipped, 1 failed before the fix to
  tests/test_leak_runoff.py (it asserted D-HC-13 was the chain's last step; now it runs on chain8b_rs), which then passes (11 of 11).
  Slow: tests/test_batch_west.py (the full sweep, now with tc_depth_shared as its own configuration), test_depthslices.py and
  test_phase8b_chain.py: 36 passed, 6 skipped (the reference run's outputs are not in a worktree).
- `pipeline.checks --only lint types secrets raw params plan`: all passed; ruff clean on every changed file.

## 7. For the lead at merge

- Deviation ids D217, D218 (renumber if another block took them; the new_plan_sha256 of both is the plan with tc_depth_shared added).
- The canonical run and the chain are yours. The snapshot tests will move with TC, TCf and TC6 (expected: the depths of five inputs
  are now drawn apart from the shared row's, and gallium's and germanium's low end rises from 0.5 to 0.79).
- configs/toy.yaml (variants, chain, specs, the copula group, depth_slices) and deviations.yaml are edited in small local hunks; the
  `*ts_old` anchor is appended to every chain variant's merge list after `*dhc13_old`.
- DECISIONS.md is yours: D-HC-12's last paragraph could note that the split was made (block TS), with the metals' low at 0.79 on
  germanium's record rather than 0.81, and battery, tungsten and indium on the shared row.
- After the canonical run: the value of information ranks three rows where it ranked one. If retal.TC.depth.ree leads, its further
  research is D-HC-12's (the 2025-26 licence record for Dy, Tb, Y and magnets); if retal.TC.depth leads, it is now about tungsten,
  indium and cells, whose depth under a truce collapse has no record at all.
