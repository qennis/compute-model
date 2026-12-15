# Block SB: why the SMIC backtest and YMTC years 2-4 run low, and what that means for the headline (diagnosis, results-seen)

Brief: docs/hillclimb/briefs/SB.md, with its YMTC addendum. Inputs: AR4 (A3), YM (D236). The data have been seen, so this is a
diagnosis under D-HC-11 item 3. Nothing in the model, configs, params, evidence or tests changed. This file and four scratch scripts
in docs/hillclimb/readings/sb/ are the only commits. Worktree at main's 59d38d9.

Runs:
- Episode replays on the first 300 draws of each episode's own sampler. These are the canonical stream: draw i is the same quantile
  of every row in every config.
- Headline what-ifs on the first 200 draws: M, TC, relative_installed at 16 q, lead slice (p central, op defect), min rule.
- One process at a time, workers 1, no pool. memory_pressure was checked before each run (59-63% free).
- The default what-if reproduces the canonical run's draws exactly (max difference 0.0). On the 200 draws it gives 10.74, P(> 3)
  0.95. On the 300 draws the canonical headline is 10.61, P(> 3) 0.957.
- My replays reproduce AR4 and YM: SMIC growth median 1.977 (AR4 1.96, on 1,000 draws); YMTC O1 median 1.258 with NROY 0.700, and
  O3 median 0.503 (YM: 1.26, 0.700, 0.50).

Scripts (each docstring says what it runs):
- docs/hillclimb/readings/sb/smic_decompose.py
- docs/hillclimb/readings/sb/ymtc_decompose.py
- docs/hillclimb/readings/sb/parts.py
- docs/hillclimb/readings/sb/headline_whatif.py
- docs/hillclimb/readings/sb/join.py

Their CSV outputs are in the session scratchpad, not committed (small, and reproducible in seconds).

## Summary

**1. One mechanism makes the damage deepen in both histories: the OEM service fade and parts depletion, compounding with no matching
domestic catch-up.** The tool-import cut is not that mechanism.

Channels of the cut, in mean log points of output (exact sequential split: service, then tools, then parts):

| Read | Total | Service fade | Tool cut | Parts cut |
|---|---|---|---|---|
| YMTC year 1 (step 4) | 0.144 | 0.091 | 0.022 | 0.032 |
| YMTC 2024Q4 (step 8) | 0.269 | 0.176 | 0.001 | 0.092 |
| YMTC 2026Q1 (step 13) | 0.333 | 0.227 | -0.032 | 0.139 |
| SMIC 2023Q4 (step 4) | 0.071 | 0.047 | 0.015 | 0.010 |
| SMIC 2025Q4 (step 12) | 0.228 | 0.092 | 0.035 | 0.101 |
| SMIC growth 2023Q4-25Q4 (the observable) | 0.157 | 0.046 | 0.020 | 0.091 |

- **In YMTC, the fade and parts are the whole loss.**
  - The tool cut is fully offset by 2024Q4 (domestic tools plus Japanese imports), and slightly over-offset by 2026Q1.
  - The fade is two-thirds of the loss at every step.
  - The parts loss is US electrostatic chucks (0.071) and RF generators (0.024). Together, with their interaction, they give 0.142.
- **In SMIC, parts and the fade make up 87% of the cut's effect on the observable's window.** The parts are US light-source parts
  (0.053) and RF generators (0.019).
- **How each one deepens:**
  - The fade approaches its plateau slowly. In YMTC's single form, etch.service_tau_q is 1|11|20 quarters, so the fade is about 30%
    of its plateau at year 1 and about 70% at 2026Q1. In the toy's and SMIC's subsystems form, the loss exponent grows linearly
    with no ceiling.
  - Part stocks run down (stock.cover_months about 12) before domestic substitutes arrive (<part>.delta_q, alpha).

**2. Most of the SMIC gap is not the controls.**
- The record's central is 0.31 log above the replay's median. Even with no cut at all, the replay's median is 2.26 (19% of draws at
  or above 2.7). So 0.18 of the 0.31 (57%) is the baseline pace, and 0.15 (43%) is the cut.
- The baseline is scanner-bound by 2025Q4:
  - the scanner fleet grows 1.82x over 2023Q4-25Q4 (B20-007: about 1.6x);
  - the scanner slack at 2023Q4 (median 1.4) is used up by 2025Q4 (1.0);
  - 1.82 x 1.4 is about 2.3 at most.
- Reaching 2.7x needs more scanner throughput per tool (fewer exposures, utilisation) or more scanners (diversion) than the model
  carries. B20-007's own note says this: "the rest is etch, yield and scanner utilisation".
- For YMTC, YM found about a quarter of the O1 gap is baseline pace and three-quarters is the cut.

**3. The same rows drive the headline, and they carry most of it.**
- The headline's largest correlates are the domestic-response and parts rows the two histories exercise:
  - the softening factor;
  - the light-source, RF-generator and SiC-ring alpha and delta_q;
  - the service cover rows.
- Knocking the channels out, paired on 200 draws:

| What-if | Median | Paired median change | P(> 3) |
|---|---|---|---|
| Default | 10.74 | | 0.95 |
| No service fade | 7.96 | -2.5 | 0.90 |
| History-exercised parts off (light sources, SiC rings, ESCs, RF generators) | 8.21 | -1.7 | 0.885 |
| Both of these off | 4.70 | -5.0 | 0.665 |
| All parts off | 5.37 | -4.5 | 0.815 |
| All parts and the fade off | 2.62 | -7.9 | 0.40 |

**4. By how much the histories move the headline.**
- Weighting the canonical draws by both histories' likelihoods (300 draws; SMIC growth, YMTC year 1 and O1-O3) gives **9.30**, P(> 3)
  **0.936**, against 10.61 and 0.957. That is about -1.3 months.
- Under hard NROY on both histories (199 of 300 draws) it gives 10.05, P(> 3) 0.940.
- With YMTC rerun under the toy's fade form, the weighting gives 8.99, P(> 3) 0.942.
- **So the history-consistent headline is about 9 to 10 months, with P(> 3) of 0.94.** It is not 10.5, and it is not the 4.7 that
  removing the mechanism would give.
- The histories cannot ask for removal:
  - both pass with the mechanism at full strength;
  - the record's central lies beyond what removing the mechanism reaches in both, because of baseline pace;
  - year 1 of YMTC (a 10% loss) is fitted with the mechanism in place.

## 1. SMIC: decomposition (brief item 1)

**Robustness variants.** Each variant reruns the replay, on 300 draws:

| Spec | Base median | Replay median | Replay 5-95% | Replay P(>= 2.7) |
|---|---|---|---|---|
| default | 2.259 | 1.977 | 1.40-2.65 | 0.040 |
| fade_single | 2.259 | 1.979 | | 0.040 |
| service_mode none (no fade) | 2.259 | 1.959 | | 0.040 |
| service_recover | 2.259 | 1.977 | | 0.040 |
| service_local | 2.259 | 1.981 | | 0.040 |
| surge | 2.259 | 1.993 | | 0.053 |
| pullforward | 2.161 | 1.900 | | 0.020 |
| ces | 2.269 | 1.927 | | 0.013 |
| yield | 2.077 | 1.831 | | 0.007 |
| no_slack | 1.875 | 1.680 | | 0.003 |
| import_qual_arrival | 2.259 | **2.257** | 1.59-3.18 | 0.230 |
| import_backlog_once | 2.842 | 2.536 | 1.48-7.61 | 0.477 |

Notes on the variants:
- **idle_tools was not run.** `model.idle_pool` is not on main (block IT has not merged). In any case idle_tools acts only under
  fleet_split, which configs/smic.yaml does not use, so it cannot move this replay. mechanisms_all reduces here to surge,
  pullforward and service_local, shown separately above.
- **The fade's form hardly matters to the observable** (single, none or recover all give 1.96-1.98). This is because the observable is
  growth from 2023Q4, and by then the fade has already taken part of its toll. Switching the service denial off keeps the form but
  removes the denial, and moves growth to 2.048.
- **import_qual_arrival closes the gap to the no-cut path completely, through timing, not damage.**
  - With imports productive on arrival, the cut has taken 26% by 2023Q4 (cut ratio 0.743, against 0.947 under the pipeline). It
    stays about there (0.728 at 2025Q4), so growth inside the window equals the base's.
  - Under the default qualification pipeline (fleet.import_qual_lag_q 2.5-28 months), the import losses land inside the 2023Q4-25Q4
    window.
  - The level loss at 2025Q4 is in fact larger under arrival.
  - So the growth observable reads the deepening between 2023Q4 and 2025Q4, not the level. It is sensitive to the qualification lag.
- **import_backlog_once is FIX-046's rule, which configs/smic.yaml rejects for good reason.** This replay's N_W0 is the working
  fleet. The rule makes the starting working fleet tiny, which inflates growth (p95 7.6).

**Rows** (Spearman with log growth, 300 draws):
- Baseline-pace rows dominate: litho.M0 +0.45, litho.N_W0 -0.35, etch.headroom -0.29, smic.litho.headroom +0.26.
- Rows correlated with the cut ratio alone (replay over base): scenario.cut_effectiveness -0.40 and etch.M0_rel +0.34.
- After those come the copula members of the softening group: *.alpha_tool, *.delta_tool_q, litho.light_src.r_keep,
  etch.rf_gen.delta_q, service.*.cover_growth_q, svc.scanner.lens.recal; sample.china_soften.factor itself is +0.26.
- A one-at-a-time sweep of the top rows was not run separately: the channel knockouts above answer the same question with less
  confounding by the copula.

## 2. SMIC's implied quantities against the record (brief item 2)

Where is the gap: starting level, growth path, binding group, service decay, or tool arrivals?
- **Growth path, through the binding group. This is the main piece (0.18 log).**
  - At 2023Q4 etch binds in 80% of draws (base; 83% in the replay); at 2025Q4 litho binds in 55% (base) or 39% (replay).
  - Capacity growth 2023Q4-25Q4 in the base: litho 1.82x (5-95%: 1.47-2.21), etch 2.74x.
  - The scanner fleet goes from 15.8 to 28.9 (median). B20-007's central is 17 to 27, so the model's scanner arrivals match the
    record.
  - What the model lacks is per-scanner gains beyond the starting slack. The slack at 2023Q4 is chips_litho/made of 1.40 at the
    median, falling to 1.00 by 2025Q4.
  - B20-008 puts 2022 scanner utilisation at 0.25|0.45|0.8, that is, slack of 1.25-4x at 2022Q4. The first year's base growth of
    2.57x uses most of it.
- **Service decay: 0.046 log of the window.**
- **Parts (US light-source parts, RF generators): 0.091 of the window.**
- **Tool arrivals: 0.020 of the window**, plus the timing effect of the qualification pipeline above.
- **Starting level: not tested.** The observable is a ratio.
- **The record's own scale is uncertain.** Two published 2025 levels differ by more than 2x (B20-006: 20k to 45k wpm). The record is
  capacity in wafers a month, while the replay's `made` counts chips and so includes the yield-channel fade. A yield loss does not
  lower wafer capacity, so part of the 0.046 is a definitional mismatch that works against the model.

## 3. YMTC years 2-4 (addendum)

**Why the loss deepens (12% → 21% → 26% in YM): the fade and the ESC and RF-generator stocks.**
- The table in the summary gives the split.
- Without the service denial, the cut ratio is 0.95 / 0.92 / 0.91 at steps 4 / 8 / 13. With it, 0.88 / 0.79 / 0.74.
- The tool cut adds nothing after year 1: domestic deliveries plus Japanese imports replace the lost US tools.
- So YM's O3 flag (the domestic share too low) does not feed the O1 gap. That gap is service and parts.

**Variants** (O1 median; P(O1 >= 1.57)):

| Variant | O1 median | P(O1 >= 1.57) |
|---|---|---|
| default | 1.258 | 0.150 |
| subsystems fade (the toy's form) | 1.286 | 0.167 |
| service_recover | 1.321 | 0.197 |
| no service denial | 1.526 | 0.413 |
| parts only | 1.505 | 0.400 |
| no cut | 1.668 | 0.640 |

**Defect (minor; for the lead, not fixed).** In configs/ymtc.yaml the etch group has `service_levers: {US: ymtc.us_share}` but no
`vendors`, and the replay runs with tool_vendors off.
- So the fade (model/china.py:414-415) takes the weight `us_share` times the cut on the whole Western fleet at every step. That
  includes the Japanese tools bought after the cut, which keep their service.
- The toy and SMIC weight the fade by each vendor's share of the fleet as it evolves (china.py:418-423).
- The parts follow the same pattern: esc_us has fleet_share ymtc.us_share of every Western tool.
- Size: run with `tool_vendors: share` and `vendors: {US: ymtc.us_share}` (a copy in memory), O1's median moves from 1.258 to 1.276
  and the cut ratio at 2026Q1 from 0.738 to 0.747.
- It is real but small; it does not explain the flag.

**Mismatch (for the lead): YMTC tests a fade form the headline does not read.**
- configs/ymtc.yaml runs `service_fade: single` (the default, because it sets no flag). Its fade rows are etch.service_loss and
  etch.service_tau_q, which YM's residuals single out (-0.38 and +0.29).
- The toy runs `service_fade: subsystems`. Under it, <group>.service_loss and service_tau_q are read only by the fade_single variant.
  The toy's fade reads svc.<table>.<sub>.drift_q, recal and service.<cover>.cover*.
- So YM's "smaller and slower fade" reaches the headline only through the copula factor. That explains why the headline correlates
  +0.26 with etch.service_loss and -0.21 with service_tau_q, rows it does not read.
- Rerun under subsystems, YMTC gives nearly the same damage (cut ratio 0.747 against 0.738). So the reading "the fade is too strong in
  years 2-4" carries over to the toy's form; only the rows it points at differ.
- If the lead registers a fade test on YMTC, it should run the replay under subsystems (the config already has that variant), so that
  the test reads the rows the headline uses.

## 4. The headline (brief item 3 and the addendum)

**Which of the headline's drivers the mechanism touches.** Spearman with the canonical headline, 1,000 draws:
- the largest correlates: etch.headroom +0.37, sample.china_soften.factor -0.35, litho.light_src.delta_q +0.34,
  litho.light_src.alpha -0.31, hbm_tsv.service_tau_q -0.31, litho.gen_spares.r_keep -0.31, etch.sic_ring.delta_q +0.30,
  service.hbm.cover_growth_q -0.30, etch.rf_gen.alpha -0.30;
- also etch.rf_gen.delta_q +0.28, service.scanner.cover_growth_q -0.28, service.etch.cover -0.26.

All but etch.headroom are parts-substitution or service-cover rows, or the factor that moves them together. These are the rows that
make the histories' losses deepen. etch.headroom is SMIC's link through the binding group: its Spearman with SMIC base growth is -0.45.
- The headline's VoI leader, hbm.backend_headroom, is untouched (Spearman +0.03).
- So are the HBM parts: knocking them out moves the headline by 0.0 (paired median).

**How much rests on the mechanism.** The table in the summary gives it.
- The fade carries about 2.5 months (no fade: 7.96, P(> 3) 0.90).
- The history-exercised parts carry about 1.7 months.
- Together they carry about 5 months (4.70, P(> 3) 0.665).
- Smaller moves:
  - fade_single gives 9.04;
  - halving every drift row gives 10.23 (-0.6);
  - holding the softening factor at 0.62 rather than 0.50 (the shift both YMTC readings give) gives 10.33 against 10.91 (-0.6).

**The headline restricted to, or weighted by, the histories.** On 300 draws:

| Subset or weight | n (ESS) | Median | 5-95% | P(> 3) |
|---|---|---|---|---|
| All | 300 | 10.61 | 3.31-18.04 | 0.957 |
| SMIC NROY | 300 | 10.61 | | 0.957 |
| YMTC year-1 NROY | 255 | 10.54 | | 0.953 |
| YMTC years 2-4 NROY | 206 | 9.92 | | 0.942 |
| Both histories NROY | 199 | 10.05 | 2.71-17.17 | 0.940 |
| SMIC >= 2.3 and YMTC O1 >= 1.57 | 14 | 9.30 | 0.43-15.39 | 0.857 |
| Likelihood: SMIC | (256) | 10.16 | | 0.945 |
| Likelihood: YMTC O1-O3 | (73) | 9.69 | | 0.950 |
| **Likelihood: both histories** | **(46)** | **9.30** | 2.56-15.39 | **0.936** |
| Likelihood: both, YMTC under subsystems | (42) | 8.99 | 2.90-15.39 | 0.942 |

- The likelihood weight is exp(-r^2/2) of each observable's signed residual. It uses where the record's central lies, not only its
  range.
- Under the both-histories weight, the rows move as follows:
  - softening factor 0.49 → 0.63;
  - etch.alpha_tool 0.38 → 0.42;
  - etch.delta_tool_q 6.1 → 5.5;
  - etch.rf_gen.delta_q 4.5 → 4.2;
  - service.etch.cover 0.76 → 0.81;
  - etch.headroom 0.81 → 0.78.
- The SMIC residual correlates -0.25 with the headline, the strongest of the five observables (YMTC O1 -0.11).

**Reading.**
- Taken at their centrals, the histories point to a domestic response that catches up in years 2-4, which the model's fade and parts
  depletion do not.
- Weighted in, they take about 1.3 months off the headline (10.6 → 9.3; 9.0 with YMTC under the toy's fade form) and leave P(> 3) near
  0.94.
- Removing the mechanism would take about 5 months (4.7, P(> 3) 0.67). The histories do not support that: both pass with it, YMTC's
  year-1 loss needs it, and the residual gap past the no-cut path is baseline pace.
- The ESS of 42-46 out of 300 says the weighted figure is itself uncertain by about a month.

## What the lead should do

Nothing here changes a default: the data are seen.
1. **Brief and card, history section.** Next to YM's line, add one sentence: "Both histories' losses deepen in years 2-4 through the
   service fade and parts depletion; weighted by both histories, the headline is about 9.3 months (P(> 3) 0.94), not 10.5; the same
   two channels carry about 5 months of the headline."
2. **If a registered test or decision follows** (as YM proposes for the deepening):
   - run YMTC under `service_fade: subsystems`, the config's existing variant, so the test reads the toy's fade rows;
   - consider the parts rows (etch.esc, etch.rf_gen, litho.light_src: alpha, delta_q, r_keep, cover) as the second target.
3. **Defect, minor.** configs/ymtc.yaml lacks the etch `vendors` key and tool_vendors. The US fade and the US ESC share fall on
   Japanese tools bought after the cut. The effect on O1 is +0.018. Fixing it changes a backtest config, so it needs its own FIX entry.
4. **SMIC's observable** reads the deepening inside 2023Q4-25Q4, and is sensitive to fleet.import_qual_lag_q. More than half its gap is
   scanner-bound baseline pace. A better SMIC test would score the level at 2025Q4 against a no-cut path, or the scanner fleet and
   utilisation, which B20 has.
5. **Not done, and why.**
   - idle_tools with idle_pool: not on main, and inert in this replay without fleet_split.
   - A separate one-at-a-time row sweep: the channel knockouts and the weighting answer the question with less copula confounding.

## Correction (2026-10-23, the lead, after block SD)
Block SD re-ran this reading's own script at its commit (420bfc7) on the same draws: the 200-draw headline what-ifs are 10.755
(default), 7.959 (no service fade), 8.256 (parts off) and 4.711 (both off). The figures above, 10.74 / 8.21 / 4.70, were mistyped
from that output (8.21 by more than rounding); P(> 3) and the paired changes above are right. The pipeline's own figures are in
validation/results/sb_decomposition.csv (block SD, 300 draws). The conclusions are unchanged.
