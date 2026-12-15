# AR8a: adversarial review of the re-derivation night: numbers, claims, broadness (brief and card), plus 26 derivations

Block AR8 (docs/hillclimb/briefs/AR8.md), tag AR8a, 2026-10-27, read-only. Lens: items 1, 3, 4 on `docs/DECISION_BRIEF.md` and
`docs/MODEL_CARD.md` (canonical run `p6-5b3e58971e2d`, the latest canonical row of `evidence/tables/runs.csv`); item 2 on a sample of 26
changed derivations (`git diff 1304552..HEAD -- evidence/tables/derivations.csv`). Item 2 was done by a sub-agent; I spot-checked
three of its findings (M3, M6, M1) and they hold. No file other than this one was edited. Scripts used: small read-only pandas reads of
`runs/p6-5b3e58971e2d/outputs/{robustness_draws,draws}.parquet`, the run's CSVs, and `validation/results/*.csv`.

**Summary.** None of the 74 printed numbers I recomputed is wrong (table at the end). Six findings are high-severity:
- H1: the release state has moved past the run (provenance).
- H2: the brief and card still send readers to the retired elicitation (10 instances).
- H3: neither document says that the record does not show China making no further reprioritisation.
- H4: under uniform draws, the full-priority row's conclusion fails at 28 quarters.
- H5: the forecasts named as what would promote the calibrated reading cannot promote it.
- H6: a reader cannot tell what drives the width of the 2.9-to-17.2 band.

The rest are medium or low.

---

## High

### H1. The brief and card describe a parameter state that is no longer the repository's, and their parameter stamp matches neither the run nor HEAD
- **Where:** `docs/DECISION_BRIEF.md:3`, `docs/MODEL_CARD.md:3` ("run p6-5b3e58971e2d · code 7711e14 · parameters 2f136802f244").
- **What the stamp says:**
  - The run's own `param_table_version` in `evidence/tables/runs.csv:151` is `02ed9c692dd6`. That is a SHA of the run's `params_used.csv`, per `pipeline/runs/register.py:67`.
  - The documents print `2f136802f244`. That is `build/param_table_version.txt`, a different hash defined in `pipeline/derivations/generate.py:166`.
  - The current build file reads `7f5eafad0c9d`.
  - So a reader cannot match the document to the run by its parameter id, and two different hashes share one name.
- **What changed since the run:** HEAD `ba754ff7` (D-HC-45) moved `litho.light_src.us_share` 0.15|0.3|0.9 to 0.15|0.525|0.9, drawn uniform, after the canonical run.
  - The run used 0.3 (`runs/p6-5b3e58971e2d/params_used.csv:478`); `params/china_litho.csv:16` now has 0.525.
  - The mean draw rises from 0.375 (PERT) to 0.525.
  - That row sets the US lever's reach on light sources, so it bears on the US-alone figures: "falls to about 1.5 months" (brief l.11, card l.59), the C-none column (brief l.75), and the lever decomposition (brief l.138).
  - Its VOI rank is 464, so the headline effect is probably small. But it has not been measured, and the documents stamp themselves as current.
- **Fix:** re-run the canonical run on HEAD's parameters before publication, or add a dated note that D-HC-45 postdates the run.
  - Stamp the documents with the run's `param_table_version`, or print both hashes under distinct names ("parameter table build" and "run's params_used").
  - Have `stamp.provenance` flag "+params changed since run" when the two differ.

### H2. Ten places still name the retired elicitation as the way to settle a question (D-HC-41)
D-HC-41 (2026-10-26): "Questionnaire versions 9-11 ... are retired; no elicitation is pending". The brief and card still give the
elicitation as the path for the decision that most separates the headline rows (`idle_tools` 4.6 against `idle_tools_net_ai` 8.8) and
for 5 of the top 6 VOI rows. A reader would wait for, or ask about, a study that will not happen. Every instance:

| # | Location | Text |
|---|---|---|
| 1 | DECISION_BRIEF.md:32 | "which no record measures (the elicitation's target question)" |
| 2 | DECISION_BRIEF.md:38 | "so both rows stay beside "none" and the elicitation decides." |
| 3 | DECISION_BRIEF.md:157 | VOI table, `west.nd_magnet.exposure`: "expert elicitation, question T53" |
| 4 | DECISION_BRIEF.md:158 | `hbm.backend_headroom`: "expert elicitation, question T64; OQ-131 (interview) ..." |
| 5 | DECISION_BRIEF.md:159 | `hbm_thin.wheel_blade.cover_months`: "expert elicitation, question T57; OQ-138 (interview) ..." |
| 6 | DECISION_BRIEF.md:160 | `etch.headroom`: "expert elicitation, question T26; OQ-065 (interview) ..." |
| 7 | DECISION_BRIEF.md:161 | `retal.TC.depth`: "not an elicitation target: set by bounding, not judgement" (the framing presumes an elicitation exists) |
| 8 | DECISION_BRIEF.md:162 | `hbm_thin.wheel_blade.dom_share_end`: "expert elicitation, question T58" |
| 9 | DECISION_BRIEF.md:164 | "the idle share of the AI fabs' other lines, the elicitation's questions T67, T68, T69 under D-HC-38's second leg" |
| 10 | DECISION_BRIEF.md:172 | "so the elicitation's questions on the idle share of the AI fabs' other lines decide between `idle_tools` and `idle_tools_net_ai` (D-HC-38)" |
| 11 | MODEL_CARD.md:94-95 | "the elicitation package (`docs/elicitation/`) targets the judgement parameters among the highest." |

That is 10 elicitation references plus one framing remnant (#7). The OQ "(interview)" items (#4-6) may also need relabelling if the
interviews went with the questionnaire; D-HC-41 does not say.

- **Sources in code:**
  - `pipeline/reports/decision_brief.py`: l.770 (#2), l.1397 (#9), l.1427 (#3-6, #8; driven by `validation/results/elicitation_targets.csv`), l.1436 (#7), l.1457 (#10), and the #1 text.
  - `pipeline/reports/model_card.py:520` (#11).
- **Also stale (from item 2):**
  - `evidence/tables/derivations.csv`: etch.sic_ring.dom_share_end ("the elicitation (T59)"), service.etch.cover, svc.etch.chamber.recal, svc.etch.rf.recal, svc.etch.software.recal.
  - `evidence/tables/parameter_rows.csv`: the hbm_thin.wheel_blade.dom_share_end note ("elicitation T58"), generated into `params/china_hbm.csv:82`.
- **Fix:** replace the "What would narrow it" source (elicitation_targets.csv) with the corpus or record route each row names, or "open: no source in the corpus".
  - For the idle choice, say plainly that nothing scheduled will decide between `idle_tools` and `idle_tools_net_ai`; both stay as reported conditions. c16 leans to net_ai.

### H3. The "In short" leads with the response the record does not show, without saying so
- **Where:** `DECISION_BRIEF.md:7` and :11 ("about **9.6 months**" first and bold; then a 100-word decomposition of "the first figure"). `MODEL_CARD.md:28` labels it "(upper reference)".
- **Why it matters:** the brief's own l.21 says campaign c4 recorded China putting AI work first inside its fabs and moving idle and stockpiled tools to AI fabs.
  - So the record shows the direction of mix and of idle-tool moves.
  - The first bullet is the response the record argues against, and at the "In short" level it is not called an upper reference. The table at l.25 does call it one.
  - A reader quoting "about 9.6 months" would be quoting a case the record argues against. The response the record supports gives 1.4 months, with ">1 month" in only 57% of draws.
- **Fix:** in l.7, label it "upper reference: the record shows China doing at least AI-first allocation", and put the mix and idle rows on the same line.
  - Or order the bullets so the reader sees the range 0.0-1.4-4.6-8.8-9.6 before the decomposition of 9.6.

### H4. The full-priority row's conclusion depends on PERT against uniform at 28 quarters, and neither document says so
- **Where:** `DECISION_BRIEF.md:130`, `MODEL_CARD.md:107` report `draws_uniform` only for "US holds, no reprioritisation" (+0.7 at 16 q, -2.4 at 28 q). `DECISION_BRIEF.md:118` concludes: "With full-priority reallocation the median is under one month: whether China can and will reallocate decides whether the bill buys a delay in AI compute at all."
- **Evidence:** robustness draws, `min` bottleneck, 1,000 draws. Per-draw median change for full priority under `draws_uniform`: +0.25 at 16 q, **+3.15 at 28 q**.

  | Full priority, US holds, 28 q | default | draws_uniform |
  |---|---|---|
  | median (months) | 0.13 | **4.16** |
  | 5-95% | -2.8 to 12.3 | -1.5 to 25.3 |
  | share of draws > 1 month | 37% | **68%** |
  | share of draws > 3 months | 25% | 55% |

  - At 16 q, ">1 month" rises from 28% to 36%.
  - Under uniform draws, the statement that full priority leaves the median under a month fails at 28 quarters.
  - The no-reprioritisation band also widens: 28 q runs 8.8 to 45.1 against 13.3 to 41.8.
- **Fix:** report `draws_uniform` for every response row, at least full priority at 28 q, in brief l.130 and the card's PERT limitation.
  - Qualify l.118's "under one month" with "(under PERT; under uniform draws 4.2 at 28 quarters)".

### H5. The calibrated reading's promotion path names forecasts that cannot promote it
- **Where:** `DECISION_BRIEF.md:56`: "The calibration becomes the lead number only if it scores better on data not yet seen (the 14 registered forecasts, the first resolving on 2027-02-28, or a new logic or HBM episode)". `MODEL_CARD.md:74,79` say much the same.
- **Evidence:** `validation/results/calibration_promotion.csv` scores 6 of the 14 forecasts (F1-F5, F7). Every one has `informative=False`; the Spearman correlation with the calibrated factor is between -0.06 and +0.05. Verdict: "no informative item scored yet".
  - So the forecasts, as registered, cannot tell the calibrated reading from the prior.
  - The brief implies that early 2027 resolutions could change the lead number.
- **Fix:** say "none of the registered forecasts scored so far is informative about the calibrated factor (|rho| < 0.06), so only a new logic or HBM episode could promote it", and state what of the other 8 forecasts is known.

### H6. Neither document says what drives the width of the 2.9-to-17.2 band
- **Where:**
  - `DECISION_BRIEF.md:153-164` ("What would settle it") ranks parameters by the decisions' expected loss.
  - The top three (`west.nd_magnet.exposure`, `hbm.backend_headroom`, `hbm_thin.wheel_blade.cover_months`) have a **0% share of the size claims**. All of their value comes from the S. 4281 choice under full priority (EVPI 0.679 months; `voi_decisions.csv`).
  - Each has a first-order index of about 1% on the headline.
  - So the section answers "what would change the enact/no-bill choice if China gives full priority", not "what would narrow 9.6 (2.9 to 17.2)".
- **What drives the width** (`validation/results/variance_share{,_groups}.csv`, "fade+hold, none, 16q"):

  | Driver | Share of variance |
  |---|---|
  | Group: etch tools and parts | 20% (additive) |
  | Group: litho tools and parts | 12% |
  | Group: domestic response | 12% |
  | Row: `etch.headroom` | 16% (first-order) |
  | Row: `litho.gen_spares.r_keep` | 10% |
  | Row: `sample.china_soften.factor` | 9% |
  | Row: `litho.light_src.delta_q` | 9% |
  | Row: `track.delta_tool_q` | 8% |

  - These rows are almost all grade C, ungraded judgements, or D, and their own "what would settle it" now has no route (H2).
  - The card mentions `etch.headroom` only as a first-order index in passing (l.90), and its etch slices (l.114). The brief has the slices (l.135) but no width statement.
- **Fix:** add one sentence to section 3 of the brief, or a card bullet: "The band's width comes mainly from the etch and lithography tool and parts rows and China's common response factor (first-order: etch.headroom 16%, ...); all are judgements graded C or below. Narrowing them needs line-level equipment counts (OQ-065) and repair and spares records."
  - Say explicitly that the VOI ranking is about the decisions, not the band.

---

## Medium

### M1. "Live set" means two different sets
- **Where:** `MODEL_CARD.md:40` and the floors table's "Live set" column (l.44-53): the full set minus the 35 specifications superseded on evidence, *with* the certification scenarios. `DECISION_BRIEF.md:97-110`: the live specifications *within C-B-fast*, the certification scenarios set aside.
- **Effect:** the same claim reads differently. For ">1 month at 28 q, hold, none":
  - The card's live set gives `in between` (min 0.788; the floors table shows "none").
  - The brief gives "robust (lowest 0.950)".
  - The card's l.23 uses the brief's meaning (`mechanisms_all` 0.70 ...).
- **Fix:** name them differently, for example "live set (all scenarios)" and "live, within C-B-fast", and use one name per meaning in both documents.

### M2. "41% runs through the mechanism both histories read as too strong" mixes the scanner fade, which no history tests, with the process-tool fade and parts, which the histories did exercise
- **Where:** `DECISION_BRIEF.md:11, 178, 190`; `MODEL_CARD.md:73, 104, 106`.
- **The contradiction:**
  - The card's l.106 says the scanner fade "is not calibrated in the years the service is cut", because ASML serviced every scanner in China through the 2022-2026 record.
  - The 41% (`no_hist_mech`: "no service fade" plus the history parts) switches off *all* OEM service fade, scanner fade included (`sb_decomposition.csv`: "model.service_mode none: no OEM service fade anywhere").
  - So the sentence "the mechanism both of the model's historical checks read as too strong" attributes to the histories a judgement on the scanner fade that they cannot make.
  - The card's l.106 says the same 2.2 months is "the scanner and process-tool service fade" under a heading about the scanner fade.
- **Fix:** split `no_fade` into scanner and process-tool parts (the knob exists, `fade_single` and `service_mode`), or word it as "the OEM service fade (scanners, which no history tests, and process tools, which the histories read as too strong) and the parts stocks".

### M3. The brief's own limitations list omits the card's material ones
- **Where:** `DECISION_BRIEF.md:185-191`.
- **What it lacks, compared with `MODEL_CARD.md:105-116`:**
  - The scanner fade is uncalibrated in service-cut years.
  - The PERT/uniform switch, and its effect on full priority (H4).
  - No demand-side response, which **overstates** China's delay.
  - Chinese toolmakers have no capacity limit, and Chinese tools carry no Western subsystems, which flatters China.
  - The US lever's reach applied fleet-wide (ODD l.62-70; small: at most 0.2 months).
  - Compute per chip overstated when HBM binds.
- **Why it matters:** the brief is the page decision-makers read. The two documents point in opposite directions on the delay's bias, and the brief has neither.
- **Fix:** add a line: "Further limitations, two of them biasing the delay up (no demand-side response, ...) and two down (...): `docs/MODEL_CARD.md`, Known limitations", or list the top four.

### M4. History weighting moves the lower tail far more than the median; only the median is reported
- **Where:** `DECISION_BRIEF.md:178`, `MODEL_CARD.md:73`: "8.8 months [MC 95% 6.7, 9.6], P(> 3) 92%".
- **Evidence:** `validation/results/history_weighted.csv`, row "both histories": the 5-95% band is **0.46 to 15.1**, against 2.67 to 17.1 unweighted on the same 300 draws.
  - The 5th percentile falls by 2.2 months, to under 1 month.
  - On the evidence that is, by the documents' own account, the only historical test, the weighted reading's 5th percentile is under the "> 1 month" bar.
  - (Secondary, results seen, ESS 55; still a reader should see it.)
- **Fix:** print the weighted 5-95% beside the median.

### M5. "Both histories point the same way: the model's damage from controls is on the high side" overstates the YMTC half
- **Where:** `DECISION_BRIEF.md:178`, `MODEL_CARD.md:73`.
- **Evidence:** `validation/results/ymtc_y24_scores.csv`, the diagnostic `base_2026q1` (no-control baseline): median 1.67x, 5-95% 1.38 to 2.22, against a record of 1.90x.
  - The model's *baseline* already reads low for YMTC, so part of YMTC's shortfall (1.90 against 1.35) is pace, not damage, as the documents say only for SMIC.
- **Fix:** "for SMIC most of the gap is the baseline's pace; for YMTC about 0.2x of the 0.55x gap is pace (no-control median 1.67x) and the rest is the controls' damage".

### M6. The SMIC backtest's "98% of draws inside the record's range" sounds strong, but the range is 1.3x to 5x
- **Where:** `DECISION_BRIEF.md:176`, `MODEL_CARD.md:71`.
- **Evidence:** `runs/smic6-2a02082da290/smic_backtest6_scores.csv`: 92% of draws fall between 1.3 and the 2.7 central. The model's 95th percentile is 2.74x, about the record's central.
  - Being inside a 4x-wide range is weak evidence. The informative statistic is the 6% at or above central, which is printed second.
- **Fix:** lead with "the model's 95th percentile (2.74x) is at the record's central (about 2.7x); 6% of draws reach it".

### M7. Item 2 (26 derivations): range rule, stale text, missing record (sub-agent findings; three spot-checked)
Every recomputed number and every stored quote checked out (the S- sources' quotes found in their archives; the gallium, Japan and
Dutch customs figures recomputed from `trade_data/clean_v2/china_monthly_spliced.parquet`). Issues:
- **M7a, range rule, `ally.leakage.NL`** (0.1|0.45|0.9 to 0.6|1|1; `params/china_fleet.csv:95`).
  - Converting the old range to the in-window basis gives about 0.30|1|1.
  - The low was raised to 0.6 on B17-027's grade-C low. The grade-A support is qualitative (RS1-003) or covers all Dutch-origin tools (RSC-015), not the controlled class: a narrowing without A or 2xB support.
  - JP (0.2|0.6|1) and KR (0.45|0.7|0.9) remain on the old four-quarter basis, so the allies' leak rows are on different bases.
  - Fix: low to 0.3, unless A/B evidence measures the in-window rate. Convert JP and KR, or record the mismatch.
- **M7b, stale code claims.** Five rows' reasons still say the depth is double-counted "under the code as it stands", for example "the pair (0.5, 0.75) models a total gallium withholding of 0.875" and "coded 0.315 vs 0.28 intended":
  - west.gallium.pre_cut, retal.TC.depth.metals, retal.R1.depth, retal.R2.depth, retal.TC.depth.
  - FIX-077 made `retal_depth: total` the default (configs/toy.yaml:468, variant `retal_depth_increment` at :699).
  - Fix: replace them with "fixed under retal_depth total (FIX-077)".
- **M7c, no record for D-HC-44.** `retal.TC.depth.cells` (new, 0|0.1|0.5) cites D-HC-44, but `docs/hillclimb/DECISIONS.md` has D-HC-41, -42, -43 and -45 and no -44.
  - The narrowing from the shared 0.15|0.9|1 rests on judgement plus the grade-A absence of a precedent.
  - Fix: write the D-HC-44 entry (deviation D244 exists).
- **M7d, stale reader list.** `retal.TC.depth`'s reason says it is "read only by tungsten, inp and battery". With `tc_cells: own` as the default, battery reads `.cells`.
- **M7e, centre move on estimates.** `west.gallium.resp_lag_q`, central 6 to 12: the grade-A USGS cells are marked "e" (estimated), flat and rounded. The central of 12 is a judgement on the absence of a response.
  - Fix: say so, and confirm the range-rule basis.
- **M7f, D-HC-45 `litho.light_src.us_share`.** It invokes census rule 3 with no corrected evidence row, so it is a lead judgement. The "no narrowing" framing hides the mean shift from 0.375 to 0.525 (H1).
- **M7g, wording, `etch.sic_ring.jp_share`.** The reason opens "Narrowed ... to 0.1|0.35|0.6" and argues for a high of 0.6. The adopted value is 0.1|0.35|1.

### M8. The idle-tools gap has no route to resolution and should be presented as a reported condition
- **Where:** `DECISION_BRIEF.md:32, 38, 172`.
- **Why:** with the elicitation retired (H2), `idle_tools` (4.6; ">3" in 67%) against `idle_tools_net_ai` (8.8; 91%) is a 4-month swing with no registered test.
  - The brief should treat it as it treats the certification scenarios: a condition reported side by side.
  - It should give the c16 lean (net_ai) its weight explicitly. The record makes a large parked pool unlikely, which makes 4.6 a lower bound rather than a co-equal row.

---

## Low

- **L1. "Not marginal" wording.** `MODEL_CARD.md:75` puts "Not marginal" right after "its lowest share over every spec and bottleneck rule 0.068". Not-marginal refers to the C-B-fast default share (0.947). Reorder, so a reader does not take the claim as solid.
- **L2. Repeated phrase.** `MODEL_CARD.md:106` says "moves the 16-quarter delay by +0.4 months at 16 quarters".
- **L3. Misplaced sentence.** `MODEL_CARD.md:77-78`: the PERT sentence ("Since phase 7 (decision 6) ...") sits inside the reconciliation bullet. Move it to the PERT limitation.
- **L4. Over-broad label.** `DECISION_BRIEF.md:172` says "The import-response backtest tests the import mechanisms", then lists `mechanisms_all`, which also contains idle tools and local service staff that the import backtest cannot test. Say "tests the import parts of".
- **L5. Unrecorded rows.** `MODEL_CARD.md:63-64`: 798 trace to evidence and 446 are judgements with no evidence, which sums to 1,244 of 1,267. The remaining 23 (judgements with evidence? scenario definitions and constants?) are not described.
- **L6. Spurious precision.** "about **0.0 months**" (`DECISION_BRIEF.md:9`) with "[MC 0.0, 0.0]": the median sits on a point mass at zero (draws where reallocation fully offsets). Say "zero in more than half the draws (> 1 month in 28%)".
- **L7. Stale cited date.** `docs/hillclimb/DECISIONS.md` D-HC-42 says the full-priority S. 4281 cell "flips near 0.75". In this run it flips at 0.90 (`depth_flip.csv`: 0.897, within MC error), and the brief (l.146) has it right. D-HC-42's text is now stale.
- **L8. Unverified checks (item 2).** The `curve.*` rows (36) claim rerun checks that their verifier "did not reproduce". The `retal.TC.depth.ree` derivation (0.75, P4S-051) and D-HC-42 (0.66-0.84) disagree on the deepest sustained depth.

---

## Broadness (item 4): which ranges carry no information

| Reported range (16 q unless stated) | 5-95% | Carries information? |
|---|---|---|
| No reprioritisation, installed | 2.9 to 17.2 (28 q: 13.3 to 41.8) | Sign and "> 1 month" yes (98%); size no: a factor of 6, driven by judgement rows (H6) |
| Idle tools (net), installed | -1.5 to 12.9 | Sign marginal (81% > 1) |
| Mix, installed | -2.7 to 7.4 | **No**: straddles zero; > 1 month in 57% |
| Full priority, installed | -4.0 to 4.8 | **No**: symmetric about zero; the sign is unknown (and PERT-dependent at 28 q, H4) |
| Floor, installed | -2.0 to 15.2 | Weak |
| Compute in use, flat share, none | -2.0 to 10.5 | **No** (> 1 in 51%) |
| Compute in use, mix and full (all) | about -3.4 to 4.0 | **No** |
| Relative compute, none | 7.7 to 47.9% | Sign yes; size a factor of 6 |
| C-A and C-none, none | -2.5 to 4.8; -2.9 to 4.1 | **No** |
| Rest-of-fleet cost, value | $19bn to $63bn | Order of magnitude only |

**Is the report honest about this?**
- It says plainly that no size claim is robust, and that the response row decides.
- It is silent on what drives the width (H6) and on how the PERT choice narrows every off-midpoint row by about a third. That narrowing is visible in `draws_uniform`: the 28 q band runs 8.8 to 45.1 against 13.3 to 41.8.
- It points to a retired elicitation as the way to narrow (H2).
- The months metric's dependence on `conv.chip_growth_q` (1% to 20% a quarter) is disclosed, and the relative-compute measure is printed beside it. That part is honest.

---

## Item 1: numbers recomputed (74; none wrong)

Sources: robustness draws (`spec=default`, `bottleneck=min`, 1,000 draws) unless stated otherwise.

| # | Printed (location) | Recomputed |
|---|---|---|
| 1-5 | 9.6 [9.3, 9.9] (2.9 to 17.2), > 1: 98%, > 3: 95% (B l.25, C l.28) | 9.61 [9.29, 9.93] (2.92 to 17.22), 0.980, 0.947 |
| 6-8 | 28 q: 27.6 (13.3 to 41.8) | 27.55 (13.27 to 41.79) |
| 9-13 | idle_tools: 4.6 (-1.5 to 12.9), 81%, 67%, 28 q 18.4 (3.0 to 35.1) | 4.61 (-1.49 to 12.92), 0.812, 0.668, 18.39 (3.01 to 35.15) |
| 14-18 | net_ai: 8.8 (2.1 to 16.5), 97%, 91%, 28 q 26.3 (12.4 to 39.8) | 8.84 (2.15 to 16.45), 0.972, 0.907, 26.34 (12.40 to 39.79) |
| 19-22 | mix 1.4 [1.2, 1.7] (-2.7 to 7.4), 57%, 31% | 1.42 [1.23, 1.70] (-2.75 to 7.37), 0.573, 0.305 (draws.parquet) |
| 23-25 | full 0.0 (-4.0 to 4.8), 28%, 13%; 28 q 0.1 (-2.8 to 12.3) | 0.00 (-3.96 to 4.78), 0.284, 0.128; 0.13 (-2.76 to 12.29) |
| 26-27 | floor 5.6 [5.1, 6.2] (-2.0 to 15.2), 76%, 66%; 28 q 23.2 (0.4 to 39.1) | 5.61 [5.10, 6.21] (-1.96 to 15.16), 0.759, 0.658; 23.25 (0.36 to 39.06) |
| 28-30 | fold 9.1 (3.1 to 16.4); 28 q 26.8 (12.5 to 40.6); full-fold 0.0 (-2.2 to 4.8) | 9.06 (3.10 to 16.39); 26.80 (12.55 to 40.62); 0.00 (-2.25 to 4.77) |
| 31-34 | compute in use, rising: 5.6 (-0.5 to 13.8), 82%, 70%; flat 1.1 (-2.0 to 10.5), 51%, 40% | 5.62 (-0.53 to 13.75), 0.824, 0.702; 1.15 (-1.99 to 10.47), 0.509, 0.400 |
| 35-36 | full, in use: rising 6%/2%; flat 2%/1% | 0.056/0.022; 0.016/0.007 |
| 37-44 | scenario table: C-B-slow 6.3 (1.0 to 13.1), 5.7; C-B-partial 4.3 (-0.4 to 12.6), 3.8; C-A 1.8 (-2.5 to 4.8), 1.6; C-none 1.5 (-2.9 to 4.1), 1.2 | 6.28 (1.01 to 13.11), 5.75; 4.26 (-0.40 to 12.61), 3.81; 1.80 (-2.55 to 4.77), 1.58; 1.45 (-2.95 to 4.11), 1.23 |
| 45 | cert_CA_mirror 8.4 | 8.38 |
| 46 | allied layer 8.5 of 9.6 (per-draw median, cert_none) | -8.51 |
| 47-50 | 45%, 61%, 64%, 71% min shares (cert_none, cert_CA, idle_tools_gross, mechanisms_all) | 0.445 (yield), 0.609, 0.637, 0.705 |
| 51 | ranges 45%-100% / 79%-100% / fold 37% | 0.445-1.0 / 0.788-1.0 / 0.369 |
| 52-55 | upper tail: spec_v1 32.0, service_reach_broad 17.3, fleet_whole 9.6, phase3 7.8 | 32.02, 17.34, 9.65, 7.84 |
| 56-63 | MT alternatives: drift_independent +0.4/+0.6; draws_uniform +0.7/-2.4; growth_slip +0.3/+1.4; surge -0.8; pullforward -0.2; leak_goods 9.8; esc 9.7; tc_cells 9.5; west_perf 9.3 | +0.37/+0.57; +0.72/-2.38; +0.25/+1.37; -0.80; -0.20; 9.84; 9.71; 9.46; 9.29 |
| 64 | SB: 9.64; -2.21 [-2.49, -2.03]; -1.03 [-1.15, -0.73]; -3.92 [-4.29, -3.68]; 5.11; 0.733/0.943; 41%; 23% | sb_decomposition.csv: identical; 3.92/9.64 = 40.7%; 2.21/9.64 = 22.9% |
| 65 | levers: 1.5; NL 5.4; JP 4.4; both 8.4; US 0.3; interaction -1.8 [-2.1, -1.4] | lever_decomposition.csv: 1.54; 5.40; 4.36; 8.41; -0.29; -1.76 [-2.11, -1.44] |
| 66 | held slices: etch 0.75/1/1.3 = 9.1 (3.0 to 16.2), 11.6 (5.3 to 18.4), 11.9 (5.8 to 18.9); floor 0.3/0.6 = 8.8, 8.1 | held_slices.csv: identical |
| 67 | depth table (9 means, s.e., flip 0.90) | depth_flip.csv: identical (flip 0.897) |
| 68 | calibrated 9.2 (2.7 to 16.8), ESS 934 | headline_calibrated.csv: 9.24 (2.67 to 16.79), 934.4 |
| 69 | history-weighted 8.8 [6.7, 9.6], 92%, shift -0.8 (-2.8 to -0.2), ESS 55 | history_weighted.csv: 8.84 [6.69, 9.59], 0.9185, -0.79 (-2.84 to -0.19), 54.95 |
| 70 | VOI 13/12/10/7/7/4%, the shares, first-order indices; EVPI 0.0343/0.679/0.0167; full-priority shares 27/25/22%; mix.reach 568th, ceiling 558th | worth_learning.csv, voi_decisions.csv: identical (share_ranked) |
| 71 | relative compute 25.6% (7.7 to 47.9); mix 4.3% (-8.7 to 23.4); full 0.0% (-12.5 to 15.1); keeps 0.72 (0.51 to 0.89); China's own delay 10.5; stock_all 10.2 | draws.parquet: identical (exp(d_china)) |
| 72 | rest of the fleet 52-56%, $35-37bn, $19-63bn; BIS reach 7.6/11.7; response thirds 11.2/9.7/7.9 | rest_cost6.csv, cert_headline8b.csv, response_strength5.csv: identical |
| 73 | robustness: 2,072; 29/37/2,006; 168 robust false; per scenario (40/174, 71/1,303, 130/1,416, 180/1,396, 68/1,781); live 33/42/1,829 | ROBUSTNESS_VERDICTS.csv: identical |
| 74 | SMIC 98%, 6%, 2.01x; YMTC 1.26x/70%, 1.35x/83%, 98.7%; HM 100/80/100/94%; 1,267 rows and their methods; 227 deviations; 6.8 over 983 rows; claim-to-watch shares 0.947, 0.668, 0.907, 0.18, 0.12, 0.68, 0.85, 0.068 | the matching files: identical |
