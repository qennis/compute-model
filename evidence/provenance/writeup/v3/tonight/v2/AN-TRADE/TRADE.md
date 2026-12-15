# MATCH, CSA + OVERWATCH, Commerce's rental rule, and both: the state table (FINAL v2, 17 Nov 2026)

These are model outputs on run p6-26d4113353cf code; dollars are separate estimates. No odds anywhere. Quinn approved the
layout and the timing; the numbers themselves were not reviewed by Quinn. Files: `table_v2.py`, `state_table_v2.csv`,
`state_table_v2_raw.csv`, `reach_slope_v2.csv`, `items_v2.json`; figures in `docs/writeup/v3/figures/f16v2/make.py`, which
writes f16, f16a, f16b and f16c (f15 dropped). Sections further down are the earlier passes, kept for the record and
superseded where they differ.

## A. The table: each rule's own months (median [middle half]; AI work first; years 2 / 4 / 6)

| State | MATCH (yrs after its cuts begin) | CSA + OVERWATCH (same) | Commerce's rule (yrs after 16 Nov 2026) | MATCH + rule (yrs after 16 Nov 2026) |
|---|---|---|---|---|
| **No retaliation; or China cuts and the West holds** (the rule's own months do not change) | 0.6 [0.2-1.9] / 3.9 [1.4-8.0] / 11.5 [5.2-18.2] | 0.2 / 0.2 / 0.2 | **5.6 [4.4-6.9] / 5.0 [3.5-7.1] / 3.8 [2.1-6.5]** | 6.0 [4.8-7.5] / 8.8 [6.1-12.0] / 13.5 [8.6-19.8] |
| ... if China's fabs change nothing | 5.2 / 14.9 / 26.3 | | | 8.0 / 18.2 / 28.9 |
| **Allies fold, US holds** | 0 / 0.3 [0.1-0.6] / 0.7 | no allied layer (= first row) | no allied layer (= first row) | 5.6 / 5.4 / 4.6 |
| **Washington folds back to no rule** (deal after 1-4 quarters) | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| **Fold past baseline:** licences reopened, H200s let in, US cap binds | -1.3 [-2.1 to -0.7] / -0.8 / -0.4 | -1.3 / -0.9 / -0.4 | -1.4 / -0.9 / -0.4 | -1.3 / -0.8 / -0.4 |
| Fold, licences reopened, Beijing keeps rationing | -0.1 / -0.1 / -0.1 | same | same | same |
| **West delay from retaliation, whichever rule set it off** (yrs after the retaliation begins) | truce collapse 0.2 / 0.3 / 0.5 | lasting broad cut 1.4 [0.7-2.5] / 2.1 [1.0-3.7] / 2.1 | buyers named (upper) 2.7 / 4.6 [3.0-6.6] / 5.6 | |

Year 1: MATCH 0.0; CSA + OVERWATCH 0.0; the rule **4.0 [3.1-5.5]**; both 4.1.

**Dollars by state** ($bn cumulative by years 2 / 4 / 6, from when the cuts begin; never added to months):

| State | MATCH | Commerce's rule | Any rule |
|---|---|---|---|
| Holds | toolmaker sales at risk 28 / 58 / 86; allies' cost if Beijing hits them too 12-55 / 25-84 / 31-97 | cloud operators' revenue about 3 / 6 / 9 | US output lost if Beijing cuts: 40-103 / 73-161 / 87-186 |
| Folds | toolmaker sales lost before the deal: about 5 | cloud revenue lost before the deal: under 1 | US output lost while a deal is struck: 5-13 / 5-19 / 7-22; H200s let in: Nvidia regains 15-18, one-off |

CSA + OVERWATCH: small; smuggled chips sell elsewhere.

## B. How the rule's timing was mapped (from IFR_PARSE.md)

> **Correction (2026-11-17 doc check; ADJ-16). This section is kept as written, but its lease rows were not run in v3 (section E).**
> The canonical run p6-935d6759c35c used the generic rows: `nonfab.rented.runoff_gf_prob` 0.1 / 0.3 / 0.5 and `nonfab.rented.wind_q`
> 0.33 / 1.33 / 4 (`params/hillclimb_v3.csv`), `rented_wind_shape` linear and `rented_runoff` mixed (the run's `config.yaml`), and
> `rule_reach` 0.2 / 0.55 / 0.9 (D-HC-69: "wind_q and runoff_gf_prob: re-based, values kept"). The late_ramp, wind 0.67 / 1 / 3.5,
> continuation 0.10 / 0.25 / 0.45 and reach 0.40 / 0.545 / 0.71 below describe the v2 override runs only.

- **Clock.** Years run from 16 Nov 2026, the rule's effective date. The model's first quarter is 2027Q1, half a quarter
  later, so year t is read at model quarter 4t - 0.5 (interpolated). Items `v_ifr*` force the cut start to 2027Q1.
- **New deals and the new rented stream:** cut from the first model step (`rasa_lag_q` about 0).
- **Existing leases** (`rented_runoff` mixed; `rented_wind_shape` late_ramp; `wind_q` 0.67 / 1 / 3.5 quarters from
  2027Q1): nothing comes off for the first half of the window (to about day 90, 14 Feb 2027), then a linear cut. De facto
  continuation past day 90 is 0.10 / 0.25 / 0.45, carried on `runoff_gf_prob`.
- **Reach:** unchanged at 0.40 / 0.545 / 0.71 (scope 0.85 x approvals 0.90 x leakage 0.75, IFR_PARSE section 4).
- **What the quarters cannot hold.** The six weeks from 16 Nov to 31 Dec 2026, when new leases were already barred, are not
  modelled. That biases the rule's months slightly **down**.
- **Check.** The rule run on the bill's own clock, read at quarters since its start minus 0.5, gives 4.7 / 5.5 / 4.6 / 3.4
  against the calendar run's 4.0 / 5.6 / 5.0 / 3.8. They agree within about half a month after year 1; year 1 is lower on
  the calendar because the rented pool at 2027Q1 is smaller.
- **Effect of the timing change.** It barely moves the result: the previous calendar version (from 2027Q1, no day-90
  delay) gave 4.3 / 5.7 / 4.9 / 3.7.

## C. Re-runs on the new basis

- **Reach line** (the rule's timing, reach fixed at each tenth). Each tenth of the rented pool reached is worth about
  **0.8 months at year 1, 1.1 at year 2, 1.0 at year 4 and 0.7 at year 6** (`reach_slope_v2.csv`). At year 2, reach 0.1 gives
  1.0 and reach 1.0 gives 10.7: close to linear. The old "nearly a month per tenth after two years" holds; "about a month"
  is now accurate.
- **MATCH staircase** (MATCH alone, no CSA / OVERWATCH, no rental rule; cumulative; AI work first; years 2 / 4 / 6):
  - tool imports only: 0.1 / **0.7** / 2.0;
  - plus spare parts: 0.2 / **1.1** / 2.6;
  - plus servicing: 0.6 / **3.9** / 11.0;
  - as written: 0.6 / **3.9** / 11.5;
  - allied servicing partly complied with: 0.4 / **1.9** / 5.7.

  If fabs change nothing: 5.7 / 6.3 / 14.8 / 14.9 at year 4 for the four rungs. Replaces "about one month, 1.5 and four
  at year four" with **"under one, about one, and about four"**. Partial servicing compliance takes year 4 from about 4 to
  about 2 (unchanged).
- **First call on every tool:** MATCH alone **0 / 0.3 / 1.1** at years 2 / 4 / 6 ([0.0-1.3] at year 4). "Under one month"
  holds through year 4 (it was 0.7 with CSA + OVERWATCH included).
- **H200 fold past baseline** (sweetener, any rule; years 2 / 4 / 6; median, worst tenth in brackets):

  | Case | Year 2 | Year 4 | Year 6 |
  |---|---|---|---|
  | Licence cap binds | -1.35 (-2.8) | -0.86 (-2.2) | -0.43 |
  | Cap lifted, the same four-quarter landing | -1.7 (-3.6) | -2.6 (-6.8) | -2.6 (-9.0) |
  | Cap lifted, lands in one quarter (the old definition) | **-2.3 (-4.5)** | **-2.9 (-7.5)** | -2.8 (-9.7) |
  | Licences reopened, no release | -0.1 | -0.1 | -0.1 |

  The old "-2 / -2.5, worst tenth -7" becomes **"about -2.5 / -3, worst tenth about -7.5"**. These were the MATCH
  column's own values before; now they hold for any rule's fold.

## D. Article lines that change (new values)

1. **Rental rule months.** "3 to 5 months within two years" becomes **"about 4 to 7 months by year two"** (5.6, middle half
   4.4-6.9), counted from 16 Nov 2026. About 4 at year one, 5 at year four, 4 at year six.
2. **"For every additional tenth … nearly a month after two years"** becomes **"about a month by year two"** (1.1).
3. **"Much of that range is determined by … wind down running leases or let them run to term"** and **"reaches running
   leases, which bumps it to the higher end"**: drop. The rule settles it, and lease handling is worth about a quarter of
   a month.
4. **MATCH, AI work first, year 4: "about four months"** holds (3.9). **Allies servicing in part: "about two"** holds (1.9).
   **First call: "under one month"** holds (0.3 at year 4).
5. **"Upper reference about 16 months after four years"** becomes **"about 15"** (14.9, MATCH alone). The 16 was the NDAA
   as written, with CSA + OVERWATCH.
6. **Staircase:** "Cumulatively, goods alone add about one month at year four, adding spare parts about 1.5, and adding
   servicing about four" becomes **"tools alone under one month at year four, spare parts bring it to about one, servicing to
   about four"**.
7. **H200 paragraph:**
   - "reduces the compute gap by a month at year two and half a month at year four" becomes **"about 1.3 at year two and
     0.8 at year four"**;
   - "negative two months at year two, negative 2.5 months at year four, and roughly negative seven at year four in the
     worst tenth" becomes **"about -2.5 at year two, -3 at year four, worst tenth about -7.5"**;
   - say it holds whichever rule is traded.
8. **"By year six in a no-fold scenario … about 12 months"** becomes **"about 11.5 (12 with Commerce's rule in place)"**.
   On the 16 Nov clock, MATCH given the rule is 8.6 at year 6.
9. **Retaliation paragraph:** "If MATCH buys about four months in the same period that lasting retaliation costs two to
   five" holds (3.9; West delay 2.1, buyers named 4.6). The West delay is now its own row, "whichever rule set it off".
10. **Drop every odds line:**
    - 9 of 14 and 0 of 6 as retaliation odds;
    - fold 0.58, hold 0.145, no cut 0.28, P(supply cut) 0.72;
    - across-states 0.22 / 1.79 / 4.68 and below zero 27 / 22 / 16%;
    - triggered folds 35%;
    - expected dollars $30 / 51 / 67bn and $38 / 63 / 81bn;
    - "typical year-4 payoff about 0.4".
11. **Figures:** f16, f16a, f16b and f16c are rebuilt (four columns plus the West row; no odds column; no across-states
    band). f15 is dropped (`figures/f15/DROPPED.md`). Old scripts are marked `SUPERSEDED.md`.
12. **Unchanged:**
    - CSA "a fifth of a month by year 2" (0.2);
    - the dollar figures (toolmakers $58bn by year 4; US cost $73-161bn; deal $5-19bn; Nvidia $15-18bn);
    - allied retaliation costs.

---

# MATCH, CSA + OVERWATCH, the Commerce rental rule, and both: one state table, no odds

16 Nov 2026. These are model outputs on the canonical code (run p6-26d4113353cf); dollars are separate estimates. Nothing here
was approved by Quinn. No rule-specific retaliation or fold odds are used anywhere: each state is conditional ("if this
happens"), and the West delay is the same whichever rule triggered it, so it is shown once.

## Summary for the article (median [middle half of runs]; AI work first)

**Clocks.** The IFR and "both" count years from **2027Q1** (calendar clock). The rule was published in late Nov 2026, so
about one month is missed. MATCH only and CSA + OVERWATCH count years from the bill's drawn cut start (bill clock,
2027Q1-2028Q2, median about 2027Q4). MATCH on the calendar clock is given as a reference line.

- **Commerce's rule (IFR RIN 0694-AK50) on its own, from 2027Q1:**

  | Year | Months of gap | Middle half |
  |---|---|---|
  | 1 | about 4.5 | 3.3-5.7 |
  | 2 | about 5.5 | 4.4-7.1 |
  | 4 | about 5 | 3.3-7.1 |
  | 6 | about 3.5 | 2.1-6.5 |

  It is front-loaded: the effect fades as China's own fabs supply more. This replaces "3 to 5 months within two years".
  Suggested wording: "about four to seven months by year two".
- **MATCH on its own (bill clock):** about half a month by year 2 (0.2-1.9), 4 by year 4 (1.4-8), 11.5 by year 6 (5-18).
  On the calendar clock: 0.1 / 2.6 / 8.4.
- **CSA + OVERWATCH:** about 0.2 months at every year.
- **Both, MATCH + IFR (calendar clock):** about 6.5 by year 2 (5-7.7), 9 by year 4 (6-12.4), 14 by year 6 (9-20).
- **Lasting broad cut, West holds** (West delay 1.4 / 2.1 / 2.1 at years 2 / 4 / 6, whatever triggered it). Net of that delay:

  | Column | Year 2 | Year 4 | Year 4 below zero |
  |---|---|---|---|
  | The rule | about 4 | about 2.7 | 21% |
  | MATCH | about -0.5 | about 1.5 | 34% |
  | Both | about 4.6 | about 6.3 | 6% |
  | CSA + OVERWATCH | | about -2 | |

- **Allies fold:** MATCH falls to about 0.3 at year 4. The rule and CSA + OVERWATCH have no allied layer, so they are
  unchanged.
- **Washington folds back to no rule:** about 0 left for every column.
- **Fold with licences reopened and the H200 stock released:** about -1.4 at year 2 and -0.8 at year 4 in every column. The
  sweetener sets it, not which rule was traded.

## 1. The table (median [p25 to p75], months of additional compute gap, installed)

| State | MATCH only [bill clock] | CSA + OVERWATCH [bill clock] | IFR only [calendar, from 2027Q1] | Both [calendar] |
|---|---|---|---|---|
| **S1. No retaliation** | y1 0.0; y2 0.6 [0.2-1.9]; y4 3.9 [1.4-8.0]; y6 11.5 [5.2-18.2] | 0.0; 0.2; 0.2; 0.2 | **4.3 [3.3-5.7]; 5.7 [4.4-7.1]; 4.9 [3.3-7.1]; 3.7 [2.1-6.5]** | 4.4; 6.3 [5.0-7.7]; 9.0 [6.1-12.4]; 14.0 [8.8-20.4] |
| S1, fabs change nothing | 1.1; 5.2; 14.9; 26.3 | | | 4.6; 8.6; 18.8; 29.7 |
| S2 net, truce collapse (TC + fab) | 0.0; 0.4; 3.4; 10.8 | 0.0; 0.0; -0.2; -0.4 | 4.3; 5.4; 4.4; 3.0 | 4.4; 5.9; 8.3; 13.1 |
| S2 net, lasting broad cut (R4) | 0.0; -0.5 [-1.7-0.5]; 1.5 [-0.9-5.5]; 8.1 | -0.1; -1.2; -1.9; -1.8 | 3.9; 4.0 [2.5-5.6]; 2.7 [0.5-5.0]; 1.4 | 4.0; 4.6; 6.3 [3.3-10.3]; 11.1 |
| S2 net, R4 targeted + fab (upper) | -0.2; -1.7; -0.8 [-3.6-3.2]; 4.7 | -0.3; -2.5; -4.2; -5.3 | 3.8; 2.8; 0.3 [-2.2-2.7]; -1.8 | 3.8; 3.4; 3.8; 7.7 |
| **S3. Allies fold, US holds** | 0.0; 0.0; 0.3 [0.1-0.6]; 0.7 | = S1 (no allied layer) | = S1 (no allied layer) | 4.3; 5.7; 5.3; 4.7 |
| **S4. Washington folds back to no rule** (deal after 1/2/4 quarters) | about 0 | about 0 | about 0 | about 0 |
| **S5. Fold past baseline** (+ licences reopened + H200 released) | -0.3; -1.3; -0.8; -0.3 | -0.3; -1.4; -0.8; -0.4 | -0.3; -1.4; -0.8; -0.4 | -0.3; -1.4; -0.8; -0.4 |
| S5', licences reopened, Beijing keeps rationing | about -0.1 | about -0.1 | about -0.1 | about -0.1 |

Each cell reads y1; y2; y4; y6.

**Rule-independent rows, shown once:**

| Row | y1 | y2 | y4 | y6 | Clock |
|---|---|---|---|---|---|
| West delay, TC + fab | 0.0 | 0.2 | 0.3 | 0.5 | from the retaliation's start |
| West delay, R4 | 0.1 | 1.4 | 2.1 | 2.1 | same |
| West delay, R4 targeted + fab | 0.3 | 2.7 | 4.6 | 5.6 | same |
| West delay, deal (R4d) | 0.0 | 0.0 | 0.0 | 0.0 | same |
| Sweetener: H200s released | -0.3 | -1.4 | -0.8 | -0.4 | from the deal |
| Sweetener: licences reopened, no release | 0.0 | -0.1 | -0.1 | -0.1 | from the deal |

Nets subtract the West delay at the same year index. The retaliation is assumed to start when the column's first rule takes
effect.

**Reference lines:**

| Line | y1 | y2 | y4 | y6 |
|---|---|---|---|---|
| MATCH only, calendar clock | 0.0 | 0.1 [0.0-0.6] | 2.6 [0.8-5.5] | 8.4 [3.8-14.3] |
| MATCH given the IFR, calendar clock | 0.0 | 0.1 | 2.9 | 9.2 |
| IFR on the bill clock (previous table) | 4.9 | 5.6 | 4.5 | 3.4 |
| Old generic rental rule rows, bill clock | 3.2 | 4.6 | 4.0 | 3.2 |
| IFR with every existing lease wound down (bill clock) | 5.5 | 5.9 | 4.6 | 3.4 |

**Shares below zero, S2 net of R4 (y1 / y2 / y4 / y6):**
- MATCH: 58 / 63 / 34 / 14%.
- The rule: 0 / 4 / 21 / 32%.
- Both: 0 / 3 / 6 / 6%.
- CSA + OVERWATCH: 55 / 88 / 90 / 87%.

**Means for S1 (y1 / y2 / y4 / y6):**
- MATCH: 0.2 / 1.3 / 5.2 / 12.4.
- CSA + OVERWATCH: 0.1 / 0.2 / 0.3 / 0.4.
- The rule: 4.8 / 5.9 / 5.5 / 4.7.
- Both: 4.8 / 6.5 / 9.6 / 15.2.

Full rows: `state_table.csv` and `state_table_raw.csv`.

### How the calendar clock was built, and the check

- **IFR from 2027Q1** (items `c_rental_ifr*`): the same IFR rows as before, with `scenario.cut_start_q` forced to 0 in every
  draw (PERT -0.49 / 0 / 0.49, rounded). The rule's lever and the years then start at 2027Q1, and its lag is 0-0.33
  quarters. Nothing else in a no-retaliation, MATCH-off run reads the cut start.
- **The exogenous rule route does not work.** `rented_rule: drawn` or `enacted` with `rule_prob` 1 puts the rule in the
  baseline too, so a pair against `none` cannot be formed inside one run: the baseline is shared.
- **Check:** the bill-clock IFR, read at quarters since its own start, gives 4.9 / 5.6 / 4.5 / 3.4. The calendar version
  gives 4.3 / 5.7 / 4.9 / 3.7. These match within half a month. The calendar version is a little lower in year 1 and a
  little higher later, because the rule now meets a smaller rented pool at 2027Q1 and is in force over more of China's
  build-out.
- **Both on the calendar clock** = the calendar IFR, plus MATCH-given-the-rule shifted per draw by that draw's own cut start
  (0 before it). MATCH-given-the-rule is the bill-clock pair (both minus IFR, rule starting at the cut start), so the
  interaction between the two is measured with the rule starting at the bill's clock. That is an approximation: the
  interaction is worth about half a month at year 4 (MATCH alone 3.9, given the rule 4.4). The same construction is used
  for allies fold (MATCH's allied layer off) and for fold (MATCH withdrawn; the IFR fold path).
- **Before MATCH's cut start** its contribution is set to 0. The bill-clock series start at the cut, so any China
  buying-ahead before it is not shown.

## 2. Dollars by state (separate estimates, cumulative $bn, median; never combined with months)

| State | MATCH only | Rental rule only | Both |
|---|---|---|---|
| S1 | Toolmakers' China sales at risk (gross): y2 28 / y4 58 / y6 86 (US 14/27/40, ASML 8/17/26, five JP 6/13/19) | Cloud operators' revenue: about $1.5bn a year while in force (0.5-4.5; US operators; foreign operators a little more) | both lines |
| S2 (add) | US retaliation cost (rule-independent): truce collapse 40 / 73 / 87; broad cut 103 / 161 / 186. Allied retaliation if they aligned (Japan, Korea, Netherlands together): truce collapse 12 / 25 / 31; broad cut 55 / 84 / 97 (v2/ALLYCOST, grade C) | US retaliation cost as for MATCH (same cut); no allied line (the rule asks nothing of allies) | as MATCH |
| S3 | US toolmakers 14 / 27 / 40; allies regain theirs | n/a | as MATCH S3 + cloud line |
| S4 | about one deal window of tool sales (about $5bn) + US deal-case cost: truce 5 / 8 / 9, broad cut 13 / 19 / 22 | a quarter or so of cloud revenue + the same deal-case cost | |
| S5 | as S4; Nvidia regains $15-18bn of H200 sales, one-off | as S4 | as S4 |

Sources: AN-FOLD/ext/year6_sources.csv (toolmakers, US costs), v2/ALLYCOST/ALLY_COSTS.md, docs/writeup/v3/rental/ (cloud).

## 3. How the rental column was built from the rule's text

The rule is a measure in the bill's arm (the model's RASA lever, `CHIPS_rented`, reach row `nonfab.rented.rule_reach`), with
`model.rented_rule: none` in both arms. That is "this rule versus no rule": with `rented_rule: drawn` and `rule_prob` 1 the
rule would sit in the baseline too and the gap would be zero by construction, so `rule_prob` and `rule_enact_q` are not
used. `nonfab.rented.reach` (today's rules, 0/0.05/0.2) is the bill's general chip lever; once `CHIPS_rented` exists the rented
stream reads only the rule's reach, so nothing is double-counted. All changes are scenario overrides (`items_p_rental.json`);
no file in params/ was edited. Parameters follow IFR_PARSE.md section 4.

| Row | Old (generic rule) | New (this IFR) | Why | Grade |
|---|---|---|---|---|
| `nonfab.rented.rule_reach` | 0.2 / 0.5 / 0.9 | **0.40 / 0.545 / 0.71** | product below (p01 / median / p99) | C |
| `nonfab.rented.rasa_lag_q` (quarters after the bill's cut start) | 0.33 / 2.33 / 6.33 | 0 / 0.05 / 0.33 | effective on FR publication (late Nov 2026); the bill's cut start is drawn 2027Q1-2028Q2 (central Q3), so the rule is in force at or before it | A (text) / B |
| `model.rented_runoff` | mixed | mixed | keep the branch, with the IFR's numbers below | |
| `nonfab.rented.runoff_gf_prob` | 0.1 / 0.3 / 0.5 | **0.10 / 0.25 / 0.45** | no formal grandfathering (A); this row now carries IFR_PARSE's "existing leases continuing past day 90 in practice". The model draws it all-or-nothing per run, a stand-in for a share (same expectation) | C |
| `nonfab.rented.wind_q` | 0.33 / 1.33 / 4 | **0.33 / 1 / 3.5** | licence needed within 90 days (central about 3 months; 1 month to 9-12 months) | A deadline / C behaviour |
| `nonfab.rented.contract_term_q`, `runoff_now` | unchanged | unchanged | leases that continue run to the end of their term | C |

Reach = scope x (1 - licence approval share) x (1 - enforcement leakage):

| Factor | Low / central / high | Basis (IFR_PARSE) | Grade |
|---|---|---|---|
| Scope (share of the rented pool) | 0.70 / 0.85 / 0.95 | 12M aggregate TPP per data centre summed over all D:5 or Macau-HQ tenants (~760 H100, ~330 B200, ~200 B300), linked sites pooled, all 3A090/4A090 chips, intermediaries covered. Out: US-sited capacity (~0.05), sub-threshold sites, H20-class, true non-D:5 fronts, recommender-only (~0.02). Every reported Chinese offshore arrangement is far above the threshold | B / C |
| Licence approval share | 0 / 0.10 / 0.35 | case by case; BIS expects ~100 licences a year | C |
| Enforcement leakage, years 1-2 | 0.10 / 0.25 / 0.45 | fronts, brokers, splitting, weakly monitored places | C / D |
| **Product (Monte Carlo)** | p05 0.43 / median 0.545 / p95 0.66 | IFR_PARSE's own net: 0.35 / 0.55-0.60 / 0.80 | C |

My own reading, before IFR_PARSE.md landed, put approval at 0 / 0.2 / 0.5 and enforcement leakage at 0.05 / 0.2 / 0.5: a
median reach of 0.51 instead of 0.545, about 0.2 months less at year two. I used IFR_PARSE's numbers.

Sensitivity: every existing lease wound down (no de facto continuation): 5.5 / 5.9 / 4.6 / 3.4 at y1 / y2 / y4 / y6, a
quarter of a month above the main case at year two. Lease handling matters much less than it did under the generic rows,
because the rule bites from the start and the reach is set by scope, approvals and leakage.

## 4. Choices and checks

- **"Neither" is no rule at all** (`rented_rule: none` in both arms, no measures). MATCH only and both carry no CSA or
  OVERWATCH (a reference row: 0.2 months at every year).
- **Checks:** AN-FOLD's S1 (0.96 / 4.36 / 12.08) reproduces exactly (asserted). With MATCH off, the US lever is on but MATCH
  contributes nothing ("Moff": every cut given back from the start), so the measures still run. Moff with no measures is
  exactly 0; the "both" item with MATCH off equals the rule-only item exactly.
- **Rental fold (S4):** the rule ends at `scenario.sunset_q` drawn as `deal.q` (1/2/4 quarters), on its own draw stream (same
  distribution, not the same draw). Rented access is access: when the rule lifts, it comes back at once, so the fold leaves
  about 0. This is the model's structure, not a finding about training runs lost in the meantime.
- **S5** is S4 plus the sweetener measured in AN-FOLD (licences reopened and the H200 stock released, MATCH-withdrawn runs),
  added per draw. That sweetener does not depend on which rule is traded.
- **Clock:** see section 1. The bill clock's cut start is drawn uniformly-ish over 2027Q1-2028Q2 (draw shares 15-19% per quarter; median 2027Q4).

## 5. Surprises

1. **The old "MATCH only" column included CSA and OVERWATCH.** In FIVE_STATES, the "MATCH off" comparison was `M-execignore`,
   which also switches off the measures, so every MATCH-only figure carried about 0.2 months of CSA + OVERWATCH. Its
   fold-back state (0.26 at y4) was almost all CSA + OVERWATCH; MATCH's own lasting residual after a withdrawal is about 0.
2. **The rule is front-loaded and MATCH compounds.** On a common calendar clock the rule leads MATCH until about year five
   (year 4: 4.9 vs 2.6; year 6: 3.7 vs 8.4); on each bill's own clock they cross near year four.
3. **Under the worst retaliation (R4 targeted + fab), the rule alone is about 0 at year four and below zero by year six**, but
   only because the West delay is charged in full whatever triggered it. With no odds, that row says "if China cuts this
   hard, nothing on the table outruns it except the package".
4. **The IFR is more effective than the generic rule rows** (5.6 vs 4.6 at year two), mostly because it is already in force
   and reaches running leases. The reach median barely moved (0.545 vs 0.5).

## 6. Trade-away ladder

No new runs (per the coordinator). From runs already in hand:
- **The rule:** reach is close to linear; the old "each tenth of reach is worth nearly a month at year two" was not re-run
  on the IFR rows. Lease handling (wind vs mixed) is worth about a quarter of a month.
- **MATCH:** allies off (US-only) leaves 0.3 at y4. The goods / spare parts / servicing staircase (about 1 / 1.5 / 4 at y4,
  cumulative) is from earlier runs, not recomputed on this basis (no CSA / OVERWATCH, no rule).
- **Either rule:** a full fold leaves about 0. A fold with the H200 stock released leaves about -1.5 at y2 and -1 at y4.

## 7. Article lines and figures that change

- **"3 to 5 months … within two years" (rental rule):** from 2027Q1, about 4.5 at year one, 5.5 at year two (4.4-7.1), 5 at
  year four, 3.5 at year six. Suggested: "about four to seven months by year two".
- **New column, CSA + OVERWATCH:** about 0.2 months throughout (the article's "a fifth of a month" holds); net of a lasting
  cut it is below zero in about nine runs in ten, which says only that it buys too little to offset anything.
- **"For every additional tenth of the rented pool … nearly a month":** not re-run on the IFR basis. Keep the old wording or
  drop the number.
- **"Much of that range is determined by … leases" / "reaches running leases, which bumps it to the higher end":** lease
  handling now matters about a quarter of a month; drop the claim.
- **MATCH "about four months at four years" (AI first):** 3.9 on its own, 4.4 given the rule. Holds.
- **"Under one month" (first call):** not re-run here (AN-FOLD values stand, about 0.7 incl. CSA/OV).
- **"Upper reference about 16 months after four years":** MATCH alone with fabs changing nothing is 14.9; the NDAA as written
  (with CSA + OVERWATCH) was 16. Say which.
- **"By year six … about 12 months" (no cut):** 11.5 alone, 12.2 given the rule. Holds.
- **H200 paragraph:** "reduces the gap by a month at year two and half a month at year four" becomes about 1.3 and 0.8 (now
  without CSA/OV). The "cap lifted: -2 / -2.5, worst tenth -7" figures come from AN-FOLD's anf_up/hr runs and were not re-run;
  they are sweetener-driven, so the same for either rule.
- **Retaliation paragraph "If MATCH buys about four months in the same period that lasting retaliation costs two to five":**
  holds (MATCH 3.9; West 2.1, upper 4.6 at y4).
- **Five-state table and every odds-weighted line** (re-weighted across states 0.22 / 1.79 / 4.68, below zero 27 / 22 / 16%,
  fold 0.58, hold 0.145, no cut 0.28, P(supply cut) 0.72, 9/14, Jeffreys 0.42-0.82, triggered folds 35%, expected dollars
  $30 / 51 / 67bn and $38 / 63 / 81bn): **drop**. Replace with the table in section 1.
- **f15** (tornado, "MATCH's payoff turns on whether Washington holds"): built on fold odds, so it goes. A state-by-state
  bar of section 1 replaces it.
- **f16 / f16a / f16b / f16c:** the state rows survive with the new values. Remove the odds column and the across-states
  band, and add the rental-rule and both columns. Dollars per state as section 2.
- **ARTICLE_FILL.md lines from FIVE_STATES** (sec. P table spec, the five-state table, secs. 10-14's odds lines, the
  "typical year-4 payoff about 0.4 months (mean 1.9), below zero one run in five" line, the case-B footnote): replace or drop
  as above.

Files: items_trade.json (first pass, with CSA/OV), items_p_match.json, items_p_rental.json, items_cal.json (calendar IFR, CSA+OV fold), gaps/, table.py,
state_table.csv, state_table_raw.csv, IFR_PARSE.md (by another agent; not edited).

## E. v3: the state table on the rebuilt canonical run (D-HC-69, 16 Nov 2026)

This section supersedes sections A-D's numbers. Commerce's rule is now in the model's baseline through derived rows: block IFR,
deviation D287, run p6-935d6759c35c. No `nonfab.rented` row is overridden anywhere.

> **Correction (2026-11-17 doc check; ADJ-16).** "Derived rows" here means the four rule rows D-HC-69 re-derived (`rule_prob`
> 0.8 / 1 / 1, `rule_enact_q` 0, `cut_lag_q` 0 / 0 / 1, `rule_reach` 0.2 / 0.55 / 0.9). The lease rows were re-based with their values
> kept, so v3 ran the generic `runoff_gf_prob` 0.1 / 0.3 / 0.5, `wind_q` 0.33 / 1.33 / 4 and a linear wind shape, not section B's
> IFR_PARSE rows (late_ramp, wind 0.67 / 1 / 3.5, continuation 0.10 / 0.25 / 0.45).
- **The rule's column:** `rule_effect.py` (default against the registered variant `rented_rule_none`, calendar clock from 16 Nov 2026).
- **The other columns:** `items_v3.json` (the v2 items without `rented_rule none`). MATCH is therefore MATCH given the rule.
- **The table:** `table_v3.py`, written to `state_table_v3.csv` and `_raw.csv`.
- **The reach line:** `reach_line_v3.csv`, a held slice of `rule_reach`.
- **The scenario items:** kept as versioned JSON next to their outputs. The repo registers variants (`configs/toy.yaml`), not items.
