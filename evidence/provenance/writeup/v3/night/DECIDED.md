# DECIDED: judge's rulings on night/choices.md (2026-11-04 night)

Every choice is decided here, so nothing is left for Quinn. Debaters: A (bold) and B (defensible).
`night/runs10k/` does not exist, so every number comes from the 1,000 runs of `runs/p6-ccba0cab788e`.
If 10k numbers arrive, re-run `night/ledger_check.py` and change a number only where its rounded wording changes.
I re-read these files directly: `stage_b/coverage_all_three.csv`, `stage_b/headline_table.csv`, `model/gaps_b2/paired_b2.csv`,
`night/ledger.md` (flags 1, 2 and 14), `night/ledger.csv` (rows O11 and P3Fe), and `validation/results/variance_share.csv`
(1,052 rows, 40 graded A or B).
Paths below are relative to `/Users/q/Projects/MATCH/docs/writeup/v3/` unless they start with `validation/` or `runs/`.

Changes to choices.md: A1, A3, A5, B1, B5, D1, E1, E2 and E3 are amended. All other choices stand as written.

## A. Spine and framing

**A1. Spine: Quinn's spine leads. AMENDED: the long-race half always carries its condition.**
Every statement of the spine says the tool denial's months depend on how China's fabs respond, in the same sentence. The
bold line is: "RASA is the bet on a short race; MATCH is the bet on a long one, and a bet on how Beijing's fab managers
respond. We need both." Never write that RASA fades (its add-on is 4.5 at y2 and 4.2 at y4). THESIS_B's third sentence
stays (BIS lease choice, 4.1 vs 1.5 at y1).
Reason: Quinn's own third element ("depends on China's fab response") is the fact that keeps the long half from being
quoted alone. Under first call on every tool, the NDAA as written gives 0.25 at y2 and 0.6 at y4, against 5.5 and 15.6 if
the fabs change nothing.
Evidence: `stage_b/headline_table.csv` (NDAA as written, M-full, q8/q16: 0.250/0.599); `model/gaps_b2/paired_b2.csv`
(ndaa_text M 5.5004/15.611).

**A2. "Under a month", with "at the median; over a month in about 45% of runs" in the same sentence. AGREED.**
Reason: the median is 0.845, so "about 1" would round up in the bill's favour. The 45% stops "under a month" being read
as "never".
Evidence: `stage_b/headline_table.csv` (NDAA as written, M-mix, q8: p50 0.845, share_gt1 0.453).

**A3. Keep the coverage line. AMENDED: built from both debaters' versions plus the ledger's fix.**
- **Nut graf:** "In about nine runs in ten by year 2 (five in six at year 1), the package adds more than a month of
  installed compute gap under all three Chinese responses, if a rule is issued and counting the compute China rents
  abroad; the NDAA as written does so in about one in nine."
- **Condition sentence:** at the first body restatement (P1.3), again in P2.4, and in the f11 caption: "Count only chips
  inside China, or drop licensed imports, and it falls to about one in seven, because those designs remove the rule's
  target by construction."
- **f11 caption also gives:** 57.1% for `power_stock`; 9 of 73 designs under 90% at y2; the default design's minimum over
  the bottleneck rules (84.0 / 90.2 / 89.3 / 88.7% at y1-y4).
- **Never:** "at least 90%"; 49.4% or 90.2% beside 91%.

Reason: B is right that the method sentence would blunt the nut graf. A is right that naming only one low design hands a
critic the other. The "rents abroad" clause in the nut graf discloses the dependence where the number first appears.
Evidence: `stage_b/coverage_all_three.csv` (NDAA + RASA v3: 0.840/0.911/0.914; NDAA as written: 0.115/0.36);
`night/ledger.md` flag 1 (13.2%, 15.6%, 57.1%; 9 of 73).

**A4. Use "the rule adds almost nothing in about one run in ten" for y2 and y4 only, as "the no-bill path already has
such a rule". AGREED.**
State the grade-C `rule_prob` row (3-35%, central 10%) once, in P2.3, next to the D7 rows. Never use the line for y1.
Reason: at y2, 86 of 86 near-zero runs already have a no-bill rental rule, and at y4, 105 of 105. At y1 the figure is only
51 of 104, so the y1 claim would be false.
Evidence: `night/ledger.md` flag 2 (rows X01, X01b).

**A5. Title and dek. AMENDED dek (B's third clause; A's "places" rejected).**
- Title: "Don't Bet the Window on Beijing's Fab Managers".
- Dek: "RASA is the bet on a short race; MATCH the bet on a long one, and on how China's fabs answer. The Senate NDAA as
  written makes only the second."

Reason: the added clause stops the dek being lifted as a MATCH endorsement and states no likelihood. "Places" changes no
meaning and is not needed. Quinn may retitle, but nothing here requires them to.
Evidence: A1, A2; `BRIEF.md` (title direction).

**A6. Hook: the ASML servicing fact alone. AGREED.** The 36% moves to P1.2 with "in the model, under the NDAA's dates".
Reason: the 36% needs day-150 allied rules and has never been observed. The servicing fact cannot be disputed, and it sets
up the B1 caution.
Evidence: `outline/crit_b.md` 16; `allies/ALLIES.md` sec. 2.

**A7. Nut graf: about 6 months, plus the coverage pair worded as in A3. AGREED.** 10.8 and 4.7 move to P1.3.
Reason: these are Quinn's spine numbers and stay within the three-number limit. Each number carries one condition
("installed", "if a rule is issued", "AI work first").
Evidence: `model/gaps_b2/paired_b2.csv` (ndaa_rasa M-mix y2 5.893); `stage_b/coverage_all_three.csv`.

**A8. "About 5.5" everywhere for 5.50 (NDAA as written, M, y2). AGREED, with a guard.**
Three quantities now round to about 5.5:
- NDAA as written, M, y2: 5.500.
- Allied imposed, M, y2: 5.498.
- Servicing-variant headline, y2: 5.483.

Each must name its condition in the same sentence.
Reason: rounding 5.5004 down to "about 5" would understate the long bet. The collision guard stops a reader thinking we
quote one number for three things.
Evidence: `model/gaps_b2/paired_b2.csv`.

## B. Model and runs

**B1. Servicing variant: a stated caution, default off. AMENDED: three placements.**
- P2.2.4 and the f04 caption: medians 5.9 to 5.5 (y2) and 9.2 to 7.3 (y4), plus a half-sentence on the shape: "in most
  runs the change is small; in about a quarter it is about half a month or more."
- One clause beside the long-race claim in P1.3: "if allied servicing continues, the NDAA's year-4 months under AI work
  first fall from about 4.2 to about 2.5."

Reason: the variant hits the long bet hardest (about 40% at y4 under AI work first), so leaving it out of the long-race
sentence is the one place an expert could say we oversell MATCH. The per-run median at y2 is only -0.06, so medians
without the shape would overstate the effect.
Evidence: `model/gaps_b2/paired_b2.csv`:
- ndaa_rasa M-mix y2: 5.893 to 5.483, diff_p50 -0.056, diff_p25 -0.460.
- ndaa_rasa M-mix y4: 9.156 to 7.325.
- ndaa_text M-mix y4: 4.2145 to 2.4947.

**B2. One shared range for eff.imposed and eff.aligned. AGREED.** The text says the record does not separate the routes on
tools and parts. The route shows through servicing, timing and the cost of forcing.
Reason: no sourced split exists, and inventing one breaks the range rule. The BRIEF's request is met honestly instead.
Evidence: D-HC-62; `outline/crit_b.md` sec. 1.

**B3. Do not lower fold.prob under west_derisk. AGREED.**
Reason: there is no sourced size for the change. fold.prob is already a grade-C judgement row.
Evidence: range rule; `night/ledger_assumptions.csv`.

**B4. No TC variant with Chinese-made optics. AGREED.** One sentence says TC leaves optics out and R4 cuts them.
Reason: China has no control on optics, so any depth would be judgement. R4 is already the stress case.
Evidence: choices.md B4.

**B5. grades.py fix after the article. AMENDED: the re-read is a closing step tonight, not a decision for Quinn.**
Whoever closes the night re-runs ledger row P3Fe once the rebuild has written `validation/results/variance_share.csv`.
If the count differs, N84 and P3.F take the new count without further review. The fix only lowers C rows, so the A/B
count cannot rise.
Reason: `validation/results/variance_share.csv` is still dated 14:07 (1,052 rows, 40 A/B, recounted now), while
`runs/p6-375d389c1671` is dated 23:53, so tonight's rebuild has not yet written the table.
Evidence: `night/ledger.csv` P3Fe; `validation/results/variance_share.csv`.

**B6. No optional runs tonight. AGREED.** Where P2.1c needs it, the text says once that there is no first-call
broad-cutoff run for S. 4281.
Reason: the no-model-run and three-bills rules apply. The A3 wording replaces the f11 90% test.
Evidence: choices.md B6.

**B7. No commit tonight. AGREED.**
Reason: no git state changes are allowed, and committing does not affect the article.
Evidence: the manifest is `STAGE_B_REPORT.md` sec. 10.

## C. Figures

**C1-C8. RESOLVED; confirmed by both debaters against the figure files and ledger flags 4, 6 and 7.**
f12's "small cost" stays dropped, because the strict pairing gives +3.2/+3.7/+3.4, which fails the ±2.5 bound.
Evidence: `figures/f01..f14/numbers.json` and `CAPTION.md`.

**C9. f07: (a), the two branch lines. AGREED.**
Reason: the spine's third sentence needs the branches drawn, and they are already built.
Evidence: `figures/f07/numbers.json`.

**C10. 11 figures in the body; f10, f11 and f14 in the appendix. AGREED.** The fallback is written into the outline now
as one line: if an editor caps the body at 9, f12 goes into the P2.1b text and f09 to the appendix.
Reason: the BRIEF sets no cap and asks for more on allies, retaliation and China's cost. Writing the fallback down means
an editor's cap is not a decision for Quinn.
Evidence: `BRIEF.md`.

**C11. "Simulated runs" on first use, "runs" after. AGREED.**
Reason: this matches every chart subtitle.

**C12. Update the figure map to the rendered titles and delete the stale P2.2.4 caution. AGREED.**
Evidence: `night/ledger.md` flags 6-7.

## D. Text beats

**D1. P2.4 gives only the branches in the text; the default 4.7 goes to the caption. AMENDED rounding: "about 5.4" and
"about 3.3", not "about 5.5 / about 3".** The sentence says "under first call on every tool".
Reason: the files say 5.383 and 3.283, and the outline already says 5.4 and 3.3. "About 5.5" would put a fourth quantity
on A8's rounded value and invite "they round whichever way suits".
Evidence: `stage_b/headline_table.csv` (wind / grandfather, M-full, q8); `figures/f07/numbers.json`; `OUTLINE_B.md`
l.516.

**D2. One clause in the text with no number ("a similar share of revenue"); $7bn and 8.5-11% vs 9.6% go in the f05
caption. AGREED.**
Reason: "a similar load" would be false ($7bn vs $5bn), but the revenue shares do match.
Evidence: `us_cost/US_COST.md` sec. 2.

**D3. Fold count 473/1,000 out of the text; use only the 5.8 vs 5.9 pair. AGREED.**
Reason: the count rests on a grade-C judgement row and would read as a forecast that the President folds.
Evidence: `outline/crit_b.md` 14.

**D4. Cut the P2.1a lean toward AI work first. AGREED.**
Reason: the BRIEF forbids likelihood judgements, so past cases appear in P3.F only as history.
Evidence: `BRIEF.md`.

**D5. Keep the 44% line with all three conditions, paired with RASA's 6%. AGREED.**
The three conditions are R4 stress case, AI work first, and the same retaliation charged to every bill. The third is
labelled an assumption in the same sentence.
Reason: this is the sharpest true line in the piece, and it survives only if fully conditioned.
Evidence: `night/ledger.csv` P21c4 / P21c3 (43.8% / 6.1%).

**D6. Pre-empt YMTC "passed" in one clause naming the 300 registered runs. AGREED.** No "1,000 runs" sentence may cover
it.
Reason: the registered test used 300 runs. 97.4% on 1,000 is a different check.
Evidence: `night/ledger.csv` P30b; `figures/f08/numbers.json`.

**D7. State the three D-graded rental rows once, in P2.3, in the same paragraph as A4's rule_prob row. AGREED.**
The rows are `runoff_gf_prob`, `wind_q` and `growth_q_late`.
Reason: keeping RASA's caveats in one paragraph means a sceptic cannot say they were hidden.
Evidence: `night/ledger_assumptions.csv`.

**D8. No table for years 5-7; one method-note sentence. AGREED.**
Evidence: `BRIEF.md`.

**D9. Label the P1.1 range "5-95% of runs". AGREED.**
Evidence: `night/ledger.csv` P11c.

**D10. The caption names `stage_b/gaps/f13_west_delay.csv` (S. 4281, M); the 0.9 to 0.7 number stands. AGREED.**
Evidence: `night/ledger.md` flag 11.

## E. Tone

**E1. Vitriol goes at choices on the record, never at people, motives, allies, China or numbers. AMENDED: one target
added, one rule added.**
- **Added target:** a Senate text that left out the only piece that pays inside two years, after RASA passed the House
  369-22.
- **Added rule:** every hot sentence carries its condition. The number and its condition sit in the same sentence, and
  the heat lands in that sentence or the next, never in place of the condition.

Reason: the House vote and the omission are dated facts with a ledger row, so the attack is on the record. The added rule
stops anger reading as the number's error bar.
Evidence: `night/ledger.csv` O11; `night/tone/t1-t3.md`.

**E2. Anti-overclaim rules as written. AMENDED: two additions.**
- "Installed" is required in every y1 and y2 sentence: in use at y2 the median is 0.79, against 5.89 installed.
- t3's banned-moves list (Part 1) becomes the writer's checklist.

The model's weaknesses go in the body text:
- The backtests ran low.
- 40 of 1,052 rows are graded A or B (subject to the B5 re-read).
- Three D-graded rows sit under RASA's timing.

Reason: the in-use vs installed gap is the easiest overclaim for an expert to catch.
Evidence: `night/ledger.md` T11; `night/tone/t3.md`.

**E3. Who gets angry, and where they lose. AMENDED: two groups added to the four.**
- MATCH backers lose on the 45% printed beside "under a month".
- RASA sceptics lose on the conceded 1.5 vs 4.1.
- Forcing hawks lose because both comparisons are printed.
- Retaliation doves lose on a dollar estimate labelled separate and understating.
- **Added:** MATCH maximalists ("tool denial wins the long race") lose on 36% coverage at y4 and on 4.2 to 2.5 under the
  servicing variant.
- **Added:** "the window is longer than two years" critics. The two-year window is written as "we think", never "the
  model shows", and the y4 numbers are printed so these readers can run the long race themselves.

Reason: each added group has printed ground to lose on, which is the test E3 sets.
Evidence: `stage_b/coverage_all_three.csv` (0.36); `model/gaps_b2/paired_b2.csv`; `night/tone/t2.md`.
