# Block RP: round 11's findings in the reports; the YMTC config's vendors; the idle-tools elicitation question

Brief: docs/hillclimb/briefs/RP.md. Inputs: D-HC-36, IT, VX, YM, SB, AR4. Worktree merged with main at 31ee43a (FX6). FIX-063
(reporting) and FIX-064 (the YMTC config) were written in docs/reorg/FIX_LOG.md before their effects were looked at (commit 3388f52),
then completed with what was made and seen. No deviation: no default, scenario, model structure or plan changes (the YMTC change is a
backtest config defect, as SB proposed). Nothing was registered, no snapshot was edited, make reproduce was not run. Every model run
was one process at <= 300 draws, after memory_pressure (53-62% free).

## 1. The brief and the card (FIX-063)

### What the reports now say
- **The "none" row states its assumption.** Brief and card: "assumes no idle tools beyond the model's own slack at t=0".
- **Two rows beside it** (D-HC-36):
  - "None, plus idle tools at the AI fabs (`idle_tools`: net)";
  - "None, plus the AI lines' own idle tools only (`idle_tools_net_ai`)".
  - Each gives median [MC 95%] (5-95%) at 16 q, P(> 1), P(> 3) and the 28-q band. P(> 3) is marked where it is within 2 binomial
    s.e. of the 0.9 line.
  - Read from runs/<run>/outputs/robustness_draws.parquet: the spec's rows, M|TC|installed|16 and 28, at the run's default
    bottleneck rule. That file holds 1,000 draws per spec at the lead slice; its default median at 16 q, 10.5255, equals the
    grid's lead cell.
  - A run whose config has no `model.idle_pool` predates FIX-060. Its `idle_tools` is the gross pool (3.36 in p6-10a81535e424, as
    IT's gross 3.35) and it has no net_ai. Both rows then read "n/a ... from the next canonical run"; no number is printed for them.
    The brief's existing idle paragraph (idle_lines) gains the same note and the "beyond the model's own slack" wording.
- **A "> 3 months in" column** for every row of the brief's answer-by-response table.
- **"What history says"**, in the brief's section 4 and the card's validation list:
  - YMTC years 2-4 from validation/results/ymtc_y24_scores.csv (verdicts, flags, the record's percentile);
  - the SMIC backtest's low reading (the run's own backtest scores);
  - SB's diagnosis in fixed words: both losses deepen through the service fade and parts depletion; most of the SMIC gap is
    baseline pace. The sentence "both histories point the same way" is printed only while O1 is flagged model low and SMIC's
    median is below 2.7.
  - The history-weighted headline from validation/results/history_weighted.csv, labelled **secondary** (results seen), with ESS,
    its bootstrap MC interval and the paired shift. If the file was computed on another run, the text names that run.

### The scored step: pipeline.validation.history_weighted
SB's join.py, made a tested module.
- It replays SMIC and YMTC on the first 300 draws of the canonical stream (one process) and weights the run's lead-slice headline
  (M, TC, relative_installed, 16 q) by exp(-sum r^2 / 2).
- r is each observable's signed residual: SMIC growth_2325; YMTC year1_loss, out_2026q1, out_2024q4, dom_share_added.
- It writes four weightings: none, SMIC, YMTC years 2-4, and both.
- New beyond SB: 95% bootstrap intervals (1,000 resamples, seed 0) for the weighted median, and for the paired shift from the
  unweighted median.
- Snakefile: rule `history_weighted` (after the run; `--draws 300`). It is an input of the rules model_card and decision_brief,
  beside ymtc_y24_scores.csv.

| Weighting (p6-10a81535e424, 300 draws) | Before FIX-064: median / P(> 3) / ESS | After FIX-064 | After: MC 95% for the median; shift (MC 95%) |
|---|---|---|---|
| none | 10.61 / 0.957 / 300 | 10.61 / 0.957 / 300 | [10.05, 11.11] |
| SMIC | 10.16 / 0.945 / 256 | same | [9.43, 10.68]; -0.46 (-0.81, -0.10) |
| YMTC years 2-4 | 9.69 / 0.950 / 73.3 | 9.69 / 0.948 / 75.7 | [8.89, 11.11]; -0.93 (-1.72, +0.41) |
| both histories | **9.30 / 0.936 / 46.2** | **9.30 / 0.937 / 48.0** | [8.33, 10.51]; **-1.31 (-2.36, -0.11)** |

- Before FIX-064 the step reproduces SB's figures exactly.
- The both-histories shift is distinguishable from 0 at this ESS, but only just.

### Lines touched in the report generators (for the merge with FX6)
- pipeline/reports/decision_brief.py:
  - import `from . import history_idle as HI` (about line 39);
  - idle_lines (about 573-588): the wording and the gross-pool note;
  - section1 (about 674-695): the none label, the new column, the two rows after "M" and the note;
  - section4 (about 968): one line, `out += [f"- {x}" for x in HI.history_lines(s.smic, s.run)]`.
- pipeline/reports/model_card.py:
  - import (line 26);
  - one list item after the "no further reprioritisation" entry (about 276);
  - one starred item after the history-matching line (about 316).
- Everything else is new: pipeline/reports/history_idle.py and pipeline/validation/history_weighted.py.

### Regenerated against p6-10a81535e424 (test only; not committed)
- The idle rows are n/a (the run predates FIX-060).
- "> 3 months in": none 96%, mix 31%, full 11%.
- The history paragraph:
  - YMTC: all three observables pass. Output at 2026Q1 and the domestic share read low (the record's central above 99% of draws,
    and above every draw). Median output at 2026Q1 is 1.28x the start against a record of 1.90x.
  - SMIC: median growth 1.96x.
  - The weighted headline: 9.3 [MC 8.3, 10.5] months, P(> 3) 94%, against 10.6 and 96% unweighted. Shift -1.3 (MC -2.4 to -0.1),
    ESS 48 of 300.
- No other number moved. docs/MODEL_CARD.md and docs/DECISION_BRIEF.md are left as on main, for the lead's regeneration.

## 2. The YMTC config's vendors (FIX-064)
- **The fix.** configs/ymtc.yaml now has model.tool_vendors `share` and, on the etch group, `vendors: {US: ymtc.us_share}`.
  - The rest of the Western fleet is on no lever and is never cut, as in SMIC and the toy.
  - The US lever (1.0 in US_only) stops the US share of new etch tools, exactly as US_TOOLS (= ymtc.us_share) did.
  - The fade is now weighted by the US tools' share of the evolving fleet (china.py, the tool_vendors branch), not by us_share on
    the whole fleet.
  - The ESC parts keep their t=0 split (esc_us, esc_jp).
  - The toy's variant `tool_vendors_lever`, which calibrated.py applies to the YMTC config, now restores the old rule there.
- **ymtc_y24 rerun** (300 draws, one process; validation/results/ymtc_y24_scores.csv and _params.csv refreshed):

| | Before | After |
|---|---|---|
| O1 median (p5-p95) | 1.258 (0.755-1.796) | **1.276** (0.773-1.808): +0.018, as SB expected |
| O1 not ruled out; median signed residual | 0.700; -2.23 | 0.707; -2.15 |
| O1 record's percentile | 98.7th | 98.7th |
| O2 median; not ruled out | 1.109; 0.953 | 1.116; 0.957 |
| O3 | 0.503; 0.973 | unchanged |
| joint; year-1 NROY | 0.687; 0.663 | 0.693; 0.673 |
| cut ratio 2026Q1 (median) | 0.738 | 0.747 (SB: 0.747) |
| Verdicts / flags | PASS x3; O1, O3 model low | unchanged |

- The registration's numbers (YM.md, prereg) are from the old config. The reports read the refreshed file.

## 3. Elicitation (draft, not sent)

### T67 to T69 under `pending_targets` (D-HC-36)
- **T67:** the unused share of the scanners' exposure capacity on the AI fabs' other lines at mid-2027. Row: idle.logic.share,
  0 | 0.2 | 0.55.
- **T68:** the same for etch and deposition tools. Row: idle.etch.share, 0 | 0.05 | 0.25.
- **T69:** the quarters until most of those idle tools produce AI chips or HBM. This is a structural question: `parameter: null`,
  with a `structural:` note. Net assumes 0; net_ai moves the tools through the mix channel, after realloc.mix.lag_q and over
  ramp_q.
- **Why they are pending, not targets** (stated in the file): the value of information is computed under the default
  (idle_tools false), which reads no idle row. So the rows score zero, and T69 has no row at all. These are questions that choose
  between specifications, which the rule (ranked parameters only) does not cover.
- Moving them into the equipment copy needs a documented exception to the rule. That is the lead's decision; sending is Quinn's.
- The file's comments say how an answer maps: at or below the rest's headroom h/(1+h) (fleet.rest.headroom 0.044 | 0.062 | 0.081)
  reads as net_ai; above it sizes net's pool.

### T65's context
- T65 gains a neutral context paragraph from c14's captures (D-HC-35 as amended). The captures: C-493eb4e3a495cab8,
  C-b617230b15df38dd, C-44bcb209c62d9feb and C-6338e7685922d7f7.
- It states both directions (today's 54 V racks and the 800 VDC racks from 2027) and gives no number for the row itself.
- The questionnaire header records this as "Version 10, amended": T65's text changed, its id and parameter did not.

### Package and tests
- `elicitation_package build` rebuilt the copies. Only docs/elicitation/questionnaire_for_experts_west.md changed (T65's text).
  The keys are unchanged, and the seed-leak check passed.
- tests/test_questionnaire_ranges.py now admits a structural pending question, and checks that a pending question is in no key.

## Tests and checks
- New tests:
  - tests/test_history_weighted.py (7): the summary, the residual, the weightings, the bootstraps, and the YMTC vendor split;
  - tests/test_reports_rp.py (6): idle rows from synthetic robustness draws, the MC mark, the pre-FIX-060 case, the label, and the
    history paragraph, including the other-run and no-flag cases;
  - tests/test_questionnaire_ranges.py (+1).
- Changed: tests/test_decision_brief.py, which reads the new "> 3" column.
- Run: ruff; `pipeline.derivations.generate --write` (clean, no change); `pipeline.checks --only lint types secrets raw params
  plan` (ok after two type annotations); the touched tests; the full suite `-n 2 -m "not snapshot and not slow"`: 932 passed,
  13 skipped (10 min).

## What the lead must do at merge
1. **Run the canonical run.** It carries idle_tools (net) and idle_tools_net_ai (FIX-060 is on main). The rows then fill.
2. **Run the reports.** `snakemake validation/results/history_weighted.csv`, then the brief and the card. history_weighted.csv in
   this branch is on p6-10a81535e424; the reports name the run it was computed on if it differs.
3. **Calibration.** History matching and the calibrated reading (rules episodes, calibrate, calibrated) change slightly with
   FIX-064, because the YMTC replay changed. They are rerun by the pipeline; the committed CSVs in validation/results are from
   before.
4. **The elicitation targets.** Decide whether T67 to T69 enter the equipment module as a documented exception to the selection
   rule. They stay pending until then.
5. **FIX ids.** FIX-063 and FIX-064. No deviation.
