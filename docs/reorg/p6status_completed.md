<!-- The phase-6 session's status draft for RUNLOG.md (recovered from its transcript), completed by `python -m pipeline.reports.p6status` with the Sobol table from a run that finished the step. Not appended to RUNLOG.md. -->

### Cycle 3: robustness and sensitivity for `runs/20261015-162419`
- **caffeinate:** PID 11819 held at this cycle's check.
- Robustness: 1,000 draws × 43 specs × 3 bottleneck rules (`ROBUSTNESS.csv`, `mechanism_effects6.csv`). 2,072 claims: 66 robust, 75 in between, 1,931 fragile. The p slices (`p_low`, `p_high`, `gate_fails`) and the litho-limited reading are among the specs, so a robust claim holds at every slice of the grid.
- Sensitivity: Morris, then Sobol (`p6_morris.csv`, `p6_sobol.csv`, `narrow_next.csv`).
- **`hbm_n2` and `node_x` give the same headline (+1.63 months at 16q, paired), and this is not a bug.** In both, the AI subfleet's scanner channels are exp(−D): under `node_x` because the AI subfleet is not slowed, under `hbm_n2` because CXMT's share moves onto the reference curve. The two differ only on the rest, which does not enter the headline (`rest_n16` is 0.00 for the same reason). So R1's cut to the headline comes entirely from putting CXMT's share of the AI subfleet on the G4 curve. The rest's curve moves only the rest's cost.

## Phase 6 status (2026-10-15)

Canonical run `runs/20261015-162419` (`--steps audit,p6,p6robust,p6sens`, 1,000 draws, common random numbers; every comparison below is paired on the same draws). SMIC backtest `runs/20261015-smic-p6`. Lead slice everywhere: **p central (0.4), SMIC defect-limited**. The other five slices are reported beside it, never averaged in.

### 1. R1-R3: implemented as specified, with these deviations
- **R2 (no common severity factor): as specified.** Q1's 22 scanner rows, each drawn on its own (triangular, mode at Q1's central), with coupling U·r·t on Q1's five loop rows as the only link. Two choices of mine:
  - The drift rows also left the `china_soften` copula. That copula is a common factor too, and R2 allows only the reference coupling.
  - Q1's "software: updates" row is left out (central 0; Q1 calls it a brake on node progress, not fade).
  - The common factor survives only as variant `drift_common_factor`.
- **R3 (slice p): as specified.** The set-up row is λ × per-event loss × p. p is fixed per slice (0.1 / 0.4 / 0.7) and never drawn. `gate_fails` is p = 1. p replaces the row's Chinese correction outright, as Q1 writes the row.
- **R1 (yield curves replace node_x): as specified for the scanners, with three deviations.**
  1. **node_x is kept for the process tools** (etch, TSV, bonders, other HBM tools). Q2's curves are lithographic and say nothing about them. Question 2.
  2. **The reference curve** (where Q1's yield units are read) is SMIC N+2, defect-limited, in every variant. If the reference moved with the variant, the N+3 variant and the litho-limited reading would lower the AI subfleet's loss, which is backwards.
  3. **The overlay/focus split** of lens ageing and the wafer table is my row (`svc.scanner_q1.overlay_share` 0.25 | 0.5 | 0.75, D); the handoff gives no split.
  - The AI subfleet mixes the N+2 and CXMT G4 curves through `fleet.logic.ai_hbm_share`. That row is mine (0.3 | 0.45 | 0.65, B14, C), and **it is narrower than the grade-C width rule. It should have been built wide** (for example 0.2 | 0.45 | 0.7). It was not re-run. Question 7.
  - The 36 curve rows are P10-P90 as Quinn specified, so the audit flags them as narrow. The same goes for Q1's λ and three B21 shares.
- **Decisions 4-9:** all done as specified. My simplifications:
  - Decision 8: the rest's headroom is one draw for all groups and is not a donor pool.
  - Decision 7 was brought forward into cycle 1, so the single canonical run carries every decision.

### 2. The effect of each change, paired on the same draws
The chain runs phase 5 → R2 → R3 → R1 → decision 9 → decision 8 → default (= + decision 7), all at the lead slice (`chain6.csv`). Relative delay on installed compute, fade + hold, median of the paired difference, months at 8 / 16 / 28 quarters:

| Step | No reallocation | Full priority |
|---|---|---|
| phase 5 (level; reproduces phase 5's canonical 9.8 / 0.6) | 1.88 / 9.79 / 24.77 | 0.57 at 16q, 8.78 at 28q |
| R2: independent rows + coupling | +0.75 / +2.67 / +3.31 | +1.35 at 16q / +6.11 at 28q |
| R3: set-up event at p central | −0.17 / −0.33 / −0.19 | |
| R1: yield curves | −0.42 / −1.53 / −2.31 | −1.33 / −4.27 |
| decision 9: late certification from the deadline | +0.57 / +1.01 / +0.69 | under the fold +2.0 at 16q |
| decision 8: rest headroom | 0 (rest's cost only) | |
| decision 7: B21 HBM vendors | 0 on net | |
| **default (level)** | **3.13 / 12.26 / 28.80** | **0.1 / 1.8 / 14.4** |

- R2 raises the delay because independent triangular draws lift each row's mean above its central. The common factor had also let a low draw pull every row down together. Paired against the common-factor variant: +0.94 at 16q.
- R1's −1.5 comes entirely from CXMT's share of the AI subfleet sitting on the G4 curve (see `hbm_n2` = `node_x` in cycle 3).
- R1's checks (`fade_loss6.csv`, `chain6.csv`):
  - **The rest's loss at 16q:** 0.76 after R2, 0.64 after R1, 0.60 with headroom. The rest's scanner fade: 0.36 (phase 5) → 0.67 (R2) → 0.46 (R1) → 0.50. What remains is mostly uptime, which Q1 says is not node-scaled. Question 1.
  - **The AI subfleet's scanner fade:** 0.63 → 0.86 → 0.72 → 0.74. Its loss relative to the rest's rises from about 1.27× to 1.57×.
  - **The donor pool under full priority:** the share of draws with the litho gap more than 10% unfilled at 16q falls from 0.86 to 0.77 (R1), so the pool binds later.
  - **Decision 7:** the bonders now bind (0 → 0.53 of draws at 16q). The other HBM groups bind less (about 0.69 → 0.55).
- China's own delay (R0, 16q): 10.46 → 12.85.
- Other paired variants at 16q (`mechanism_effects6.csv`, no reallocation / full priority):

| Variant | No reallocation | Full priority |
|---|---|---|
| `p_low` | −0.27 | −0.28 |
| `p_high` | +0.25 | +0.29 |
| `gate_fails` (p = 1) | +0.47 | +0.58 |
| litho-limited | +0.50 | +0.35 |
| `no_coupling` | −0.47 | −0.33 |
| `setup_static` | +0.42 | +0.04 |
| `curve_n3` | +0.95 | +0.78 |
| `overlay_linear` | +0.08 | 0.00 |
| `late_cert_lagged` | −1.02 | −0.09 |
| `phase5` | −2.05 | −0.29 |

### 3. Headline: fade + hold and fade + fold, by policy, at every slice
Relative delay to China's AI compute, months. **Installed compute is the headline; in use is beside it.** Lead slice, median at 8 / 16 / 28 quarters, 5-95% at 16q:

| Case | Policy | Installed | In use, AI share rising | In use, share flat |
|---|---|---|---|---|
| Hold | none | 3.1 / **12.3** (3.4-24.1) / 28.8 | 0 / 8.5 / 24.2 | 0 / 5.4 / 19.2 |
| Hold | mix | 1.0 / 6.7 (−0.8-18.1) / 21.7 | | |
| Hold | floor | 0.9 / 8.8 (−0.1-20.7) / 25.3 | | |
| Hold | full | 0.1 / **1.8** (−3.6-12.7) / 14.4 | 0 / 0 / 9.2 | 0 / 0 / 4.6 |
| Fold | none | 3.0 / **12.4** (3.9-24.1) / 29.0 | 0 / 8.3 / . | 0 / 5.3 / . |
| Fold | full | 0.2 / **2.0** (−0.4-12.4) / 14.7 | 0 / 0 / . | |

- Share of draws above 1 / 3 / 6 / 12 months at 16q: hold, none 0.98 / 0.96 / 0.87 / 0.52; hold, full 0.58 / 0.41 / 0.23 / 0.06.
- **Every slice, installed, 16q, median (5-95%).** Full grid (every case × policy × series × quarter × slice, with shares over thresholds) in `headline_grid6.csv`; each slice's own tables in `slice_p-<p>_op-<op>/`.

| Case | Policy | p low, defect | **p central, defect** | p high, defect | p low, litho | p central, litho | p high, litho |
|---|---|---|---|---|---|---|---|
| hold | none | 11.9 (3.2-23.6) | **12.3 (3.4-24.1)** | 12.6 (3.6-24.7) | 12.5 (3.5-24.4) | 12.8 (3.7-25.1) | 13.0 (3.9-25.6) |
| hold | mix | 6.3 | **6.7** | 7.1 | 6.9 | 7.4 | 7.7 |
| hold | floor | 8.3 | **8.8** | 9.3 | 8.9 | 9.5 | 9.9 |
| hold | full | 1.3 (−3.6-11.9) | **1.8 (−3.6-12.7)** | 2.2 (−3.4-13.3) | 1.9 (−3.3-13.8) | 2.4 (−3.1-14.4) | 2.8 (−2.9-15.2) |
| fold | none | 12.1 (3.7-23.8) | **12.4 (3.9-24.1)** | 12.7 (4.1-24.5) | 12.7 (4.1-24.8) | 13.0 (4.4-25.3) | 13.3 (4.7-25.4) |
| fold | mix | 6.5 | **6.9** | 7.2 | 7.1 | 7.5 | 7.9 |
| fold | floor | 8.2 | **8.8** | 9.4 | 8.8 | 9.4 | 10.0 |
| fold | full | 1.6 (−0.5-11.9) | **2.0 (−0.4-12.4)** | 2.5 (−0.2-13.1) | 2.3 (−0.4-13.5) | 2.7 (−0.2-14.1) | 3.2 (−0.2-14.8) |

- The whole p range moves the 16q median by 0.7 months, and the litho-limited reading adds about 0.5. Both are small against the 5-95% band (about 21 months wide).
- In use, AI share rising, 16q, no reallocation: 8.1-9.4 across slices; under full priority 0 at every slice.
- **The fold now sits slightly above hold** (+0.1 with no reallocation, +0.2 under full priority). On my reading, the US fold eases retaliation on the West. Late certification now counts from the deadline (decision 9), so certification slipping under the fold no longer helps China. Question 5.
- **Which size claims are robust** (`ROBUSTNESS.csv`: robust = holds in ≥ 0.9 of draws under every one of the 43 specs × 3 bottleneck rules, at every slice):
  - **Robust:** a delay above 1 month and above 3 months at 28q, hold and fold, no reallocation (min shares 0.91-0.96). Above 1 month at 28q for each solo fold. Above 1-3 months at 20-28q without retaliation, with and without Japan.
  - **In between:** above 1 month at 16q, hold (min 0.77) and fold (0.79). Above 6 months at 28q (0.80 / 0.81). The weakest specs are `mechanisms_all` (0.77) and `power_stock` (0.82).
  - **Fragile:** every claim at 8q. Above 3, 6 or 12 months at 16q (min 0.64 / 0.41 / 0.12). Every full-priority size claim (even above 1 month at 28q: min 0.54).
  - **Also robust:** Japan adopting or imposed differ by under 3-6 months at every horizon.
  - So the sign is robust by 16q and the size is robust only as "over 3 months by year seven". The 12-month median at 16q is not robust, and neither is any full-priority size.

### 4. Fold by country, with the joint Dutch fold
Policy none, lead slice. The change against hold in the draws where the event happens (`fold_by_country6.csv`), months at 16q / 28q:

| Combination | Share of draws | No reallocation | Full priority |
|---|---|---|---|
| US fold only | 61% | −0.1 / −0.0 | −0.0 / −0.0 |
| US fold, allies following | 46% | −3.5 / −7.6 | −0.3 / −4.9 |
| **The Netherlands folds, drawn jointly with the US fold (decision 4)** | **40%** | **−4.0 / −8.0** | **−1.0 / −8.0** |
| — less the US fold alone, where both happen | 31% | −4.3 / −8.6 | −1.3 / −8.6 |
| — where the US holds | 8% | −4.0 / −7.8 | −1.4 / −8.0 |
| The Netherlands alone, independent draw (phase 5's case, lowered probability) | 18% | −3.7 / −6.9 | −1.4 / −8.3 |
| Japan alone | 26% | −0.0 / −0.1 | 0 |
| The Netherlands alone, then US reimposition (variant, decision 5) | 11% | −1.5 / −1.4 | −0.9 / −1.7 |
| Japan alone, then US reimposition (variant) | 13% | 0 | 0 |
| Phase 4's fold (every lever eased together) | all | −3.6 / −7.9 | |

- The Dutch fold is the one that matters. Drawn jointly, it happens in 40% of draws, mostly right after a US fold (0.55 central where the US folded, 0.1 where it holds). There it takes about 4 months off at 16q and 8 at 28q. Japan's fold takes nothing, because Japan's items are not what binds.

### 5. SMIC backtest with scanner slack (decision 6)
`runs/20261015-smic-p6/smic_backtest6_scores.csv`, 1,000 draws, 2022Q4-2026:

| | With slack (`smic.litho.headroom` 1.3 / 1.8 / 2.3) | Without (variant `no_slack`) |
|---|---|---|
| **Share inside the record's range (1.3-5×)** | **0.918** | 0.862 |
| **Share at or above the record's central (2.7×)** | **0.131** | 0.021 |
| Median growth (5-95%) | 1.97× (1.22-3.17) | 1.72× |

- p and the operating point change nothing: in the replay ASML servicing continued through 2022-26, so the scanner fade never starts.
- With slack the scanners stop binding, but growth still does not follow the etch inflow (rank correlation 0.03). In the replay the US lever cuts US etch imports from October 2022, so the inflow row moves only the Japanese share. The record's 2025 step came from stockpiled US tools moved into SN2 (B20, CSIS), which the model does not have. So the backtest now passes on range, but it has not yet tested the etch channel. Question 6.

### 6. Cost to the rest of the fleet, with the curves and headroom
Share of the rest's output lost, 16q, lead slice (`rest_cost6.csv`):
- No reallocation: **0.60 (0.26-0.84)**, about **$40bn a year** ($22-67bn at the low and high value per wafer).
- Full priority: 0.76 (0.40-0.94), about $50bn a year, of which 0.12 is reallocation (about $8bn).
- Across slices: 0.56-0.63 with no reallocation, 0.74-0.78 under full priority.
- Phase 5 had 0.59. The curves cut the rest's yield loss (R1: −0.11) and the headroom cuts a little more (−0.07). R2 had raised it (+0.16), so the net change is small. What remains is uptime (Q1: not node-scaled) and the new tools the rest also loses. Question 1.

### 7. Top 10 Sobol parameters, and questions for Quinn
Total-order Sobol indices from `runs/p6-c87fc8013f24/p6_sobol.csv` (Saltelli, 1,024 base samples, seed 1; 35 parameters: the top 15 of every outcome by Morris mu*, plus the common factors and correlations), top 10 by the first outcome, with evidence grades (`narrow_next.csv`: the model's own grade, from the pair-ledger ids in each params row, as in `RANGE_AUDIT.csv`; the evidence database grades a parameter from its derivation's evidence rows instead, and the two differ for many parameters: REORG_STATUS.md, question 11). *Filled in by the reorganisation from the pipeline's run of the same command; the rest of this section is the phase-6 session's draft, unchanged.*

| Parameter | relative delay, fade, hold, no reallocation | relative delay, fade, hold, full priority | relative delay, fade, US fold, no reallocation | China's delay, fade, no reallocation | Grade |
|---|---|---|---|---|---|
| `conv.rho` | 0.178 | 0.031 | 0.174 | 0.179 | C |
| `conv.chip_growth_q` | 0.169 | 0.240 | 0.180 | 0.170 | none |
| `conv.N_Z0_quarters` | 0.137 | 0.024 | 0.132 | 0.138 | C |
| `conv.keep_share` | 0.106 | 0.020 | 0.101 | 0.106 | none |
| `nonfab.rented.growth_q` | 0.084 | 0.021 | 0.081 | 0.084 | none |
| `hbm.headroom` | 0.084 | 0.043 | 0.078 | 0.084 | none |
| `nonfab.licensed.growth_q` | 0.075 | 0.016 | 0.078 | 0.075 | none |
| `nonfab.licensed.u` | 0.073 | 0.018 | 0.064 | 0.073 | none |
| `nonfab.smuggled.growth_q` | 0.053 | 0.006 | 0.054 | 0.053 | none |
| `nonfab.rented.share` | 0.048 | 0.017 | 0.045 | 0.048 | none |

**Questions for Quinn**
1. **Should the rest's uptime fade be node-scaled?** R1 took away the rest's yield loss, but uptime is most of its scanner fade now (Q1: "not node-scaled"). This choice decides whether the rest's cost is about 60% or much lower.
2. **node_x for the process tools.** The curves cover scanners only, so etch, TSV, bonders and other HBM tools still use node_x. Is there a process-tool equivalent of Q2, or should node_x stay there?
3. **R2 raised the headline by about 2.7 months at 16q** (+0.94 against the common-factor variant on the same draws). It comes from independent triangular draws whose means sit above their centrals, and from losing the factor that let a low draw pull every row down. Are Q1's centrals meant as modes (as built) or medians?
4. **Bonders now bind under decision 7** (53% of draws at 16q under full priority): Japan's 15% is on a lever and B21's donor reach is small (0 | 0.1 | 0.3). Is that reach right?
5. **The fold now sits slightly above hold** (+0.1 at 16q), because decision 9 removed the certification slip that used to make the fold help China. Is that the intended reading of "late certification counts from the deadline" under the fold?
6. **A diversion-in-place row for SMIC's etch** (stockpiled US tools moved between lines), so the backtest can reproduce the 2025 step and test the etch channel?
7. **Widen `fleet.logic.ai_hbm_share`** to the grade-C width (0.2 | 0.45 | 0.7)? I built it narrower than the rule. It sets how much of the AI subfleet sits on the G4 curve, which is where all of R1's headline effect comes from.

### Not done
- `fleet.logic.ai_hbm_share` was not widened and re-run (question 7).
- No YMTC or light-source re-run: they keep B13b's scanner table and are outside phase 6's scope (tests pass on their configs).
- The rest's headroom is not a donor pool.

