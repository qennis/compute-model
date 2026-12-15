# MT2: methods, round 2 (FE8, with FE5, FE6, FE7 and AR8b items), checked in code and measured (2026-10-27)

Agent MT2 (methods, round 2), for the lead. Scope: FE8's method findings (F1-F7), the lead's additions from FE5 (1, 8, 9), FE6 (2, 9),
FE7 (3, 8), PL (allied parts), AR8b (M1-M3) and a scenario label. Two forks of this agent worked the FE5 and FE7/FE6 items in
their own scratch copies; their code is ported here and their findings are summarised under each item.

**How the effects were measured.** Scratch harness (MT's `h.py`, re-pointed; scratchpad `mt2/work/`, not cited, not registered):
`phase2.ensemble` on the `phase6` block at the lead slice (p central, defect-limited), pairs (M, TC), (M-full, TC), (M-fold, TCf),
the canonical seed and sampler, **1,000 draws on a frozen copy of params/ taken at 00:35** (`mt2/frozen/params`), so every
comparison is paired on the same draws and the same parameters. MC noise on a 16q median at 1,000 draws is about +-0.4 months.
"Headline" = median relative delay on installed compute for (M, TC), months, at 16 / 28 quarters since the cut.

## Summary for the lead

| item | verdict | rec. | landed (default unless stated) | measured, M, TC 16q / 28q |
|---|---|---|---|---|
| FE8-3 drift common clip | real: narrows Q1's ranges | (b) | `drift_draws: copula`, `drift_corr: 0.5` (D246); variants drift_common, drift_independent, drift_comonotone | 9.6 / 27.6 (common) -> 10.0 / 28.2; rho 0 and 1: 10.0 / 10.1 |
| FE8-5 West sub-tier double count | bug (FIX-078) | (a) | `subtier_shares: net`; variant subtier_additive | 10.0 -> 10.1; West mean 0.92 -> 0.91 (immaterial) |
| FE8-2 cut_start_q weights | bug against its note (FIX-079) | (a) | `cut_start_draw: uniform`; variant cut_start_pert | +0.1 / +0.1 |
| FE8-2 midpoint switch | real | (b) recommended, not default | variant draws_midpoint_pert (runs on its own) | +0.0 / +0.4 |
| FE8-2 linear PERT on >10x rows | real | (b) recommended, not default | variant draws_log_wide (runs on its own) | +1.0 / +1.0; M-full 16q mean 0.3 -> 0.8 |
| FE8-7 event probabilities at the PERT mean | real | (d) report effective probabilities | none (overrides measure it) | +0.0 / -0.1; M-fold +0.1 |
| FE8-4 bonder shares sum > 1 | real, immaterial | (c) Dirichlet next phase | none | 0.0 / 0.0 |
| FE8-4 same-fact lives | not the same quantity | (d) | none | - |
| FE8-1 west_perf asymmetry | real: an expert would call fleet-wide wrong | (b) | `west_perf: embodied` (D250); variant west_perf_fleet in the set | 10.3 -> 9.9; West mean 0.87 -> 1.30 |
| FE8-6 screens on uniform designs | real | (b) | `morris.design: quantile` (D249); `range` the rule before | screens not rerun |
| FE7-3 one allied leak row for all classes | real | (b) | `ally_leak_scope: part` (D251, lead on PL's customs reading); D248's `service` and `all`, `class` as variants in the set | 9.9 -> **7.1** / 28.6 -> **22.2** |
| FE7-8 AI subfleet's own pre_cut | real as definition, immaterial | (d) | flag `pre_cut_ai: conc` (row available) | < 0.1 |
| FE6-2/9 domestic tools without levered parts | real | (c) needs 8 rows | flag `dom_tool_parts: none` (lever available) | +0.1 at CN2's shares, at most +0.5 |
| FE5-1 scanner uptime double count | not a double count | (e) | none | zeroing the three rows: -0.2 / -0.3 |
| FE5-8 realloc install without the OEM | real in principle, nil | (b) on the merits, lead's call | flag `realloc_install: oem` (unserviced available) | M-full 28q mean +0.1 |
| FE5-9 gallium exposure x origin | feasible | (c) needs 2 rows | flag `gallium_share: joint` (split available) | - |
| AR8b M1-M3 | real, small | done | retal_depth_increment in the set; four unread rules; D240 addendum | - |
| Resist companion label | wording | done | four labels | - |

All MT2 defaults together against round 1's rules (drift common, subtier additive, ally leak all, cut start PERT, west perf fleet),
frozen parameters: **M, TC 16q 9.6 [2.9, 17.2] -> 7.1 [0.5, 14.4]; 28q 27.6 -> 22.2**, almost all from the allied parts rule (D251).
Without D251 (ally_leak_service): 9.9 [2.4, 17.5] and 28.6.

Plan: 129 robustness specs (west_perf_embodied stays beside west_perf_fleet so earlier runs' tables classify), plan sha256 `4a0e20b596feeadd1d5f6d5a6ef0e5c0654ca92ac514bca9b86510039f2a64f7` (D246-D251).
FIX entries: FIX-078, FIX-079 (docs/reorg/FIX_LOG.md). The phase8b chain gains five rule steps after `D-HC-42 values`:
`MT2 drift copula`, `FIX-078`, `MT2 ally leak`, `MT2 west perf embodied`, `FIX-079`, each on the later ones' old rules (anchors
`*mt2d_old *fixsub_old *mt2a_old *wperf_old *fix079_old`, merged into every `chain7_*`, `chain8_*`, `chain8b_*` variant so earlier
steps reproduce their runs; the phase-7 and phase-8 reproduction tests pass).

---

## FE8-3: the common severity scheme clips Q1's drift rows (D238's defect)

**Verified** (`model/china.py drift_rate`, `model/bchina.py _drift_rate`): under `drift_draws: common` a row is
clip(severity x table central x dev, low, high) with severity split triangular 0|1|3.3 and dev triangular 0.5|1|1.5, so no row exceeds
4.95 x its central. 200,000 draws of the sampler's formulas on the 20 scanner_q1 rows (set-up rows excluded):

| scheme | sum mean | 5% / 50% / 95% | CV | P(sum <= Q1 central sum 0.116) | lens_heating max / mean | clamp max |
|---|---|---|---|---|---|---|
| common (D238) | 0.141 | 0.037 / 0.117 / 0.298 | 0.57 | 0.49 | 0.0094 / 0.0024 | 0 |
| copula rho 0 (= independent) | 0.209 | 0.165 / 0.209 / 0.256 | 0.13 | 0.00 | 0.0200 / 0.0073 | 0.002 |
| copula rho 0.5 | 0.209 | 0.091 / 0.203 / 0.349 | 0.38 | 0.11 | 0.0200 / 0.0073 | 0.002 |
| copula rho 1 | 0.209 | 0.056 / 0.194 / 0.410 | 0.52 | 0.22 | 0.0199 / 0.0073 | 0.002 |

FE8 is right, and the defect is larger than the clip: D238 also moved the *location* of the summed fade, to 0.67 of the rows' own
means, which no evidence supports. Every row's marginal under the copula is its stated triangular, so the sum's mean is the sum of
the rows' means whatever rho is; only its spread changes.

**Fix (implemented, default).** `model.drift_draws: copula` (`model/core.py: drift_copula`, `_cdf`, `row_family`; `china.drift_rate`,
`bchina._drift_rate`): each row's own draw is read back as its quantile, coupled with its mechanism's severity quantile
(`svc.severity.scanner` / `.process`, via `china.severity`) through a one-factor Gaussian copula at `model.drift_corr`, and mapped
back through its own range and family. This is done in the model, not the sampler, so every robustness spec reads the base's draws,
and rho 0 reproduces `drift_independent` exactly (tested). The `.dev` rows are unread under copula (unread rule added). The severity
row's value no longer matters, only its rank, so FE8's objection to its 0|1|3.3 range is moot under the default.

**Correlation.** No data pins rho. The errors are correlated because one team, using one method and one set of assumptions
(`china_recal`, the stability-loop residual reading), produced all 22 estimates. They are not perfectly correlated, because several
rows rest on row-specific evidence (light source, immersion, the set-up event). **Recommendation: rho 0.5**, the middle of the full
range the project gives a correlation it has no basis for (`sample.*.corr` 0|0.5|1), with rho 0 (`drift_independent`) and rho 1
(`drift_comonotone`) as the slices in the robustness set. The headline is insensitive to it: 10.0 / 10.0 / 10.1 at 16q for rho 0 /
0.5 / 1, because the fade saturates and its spread is set by reach, cover and the set-up event more than by the drift sum. A
`sample.drift.corr` row can replace the number later (`drift_corr` accepts a row name).

**Measured** (fade on the AI subfleet at 16q, 5/50/95%): common 0.13 / 0.24 / 0.40; copula 0.15 / 0.27 / 0.42. M, TC 16q 9.6 -> 10.0,
28q 27.6 -> 28.2; M-fold 9.1 -> 9.5. Backtest configs (smic, ymtc) follow (`drift_draws: copula`, variant drift_common).

Deviation D246 (in deviations.yaml); robustness set D247.

## FE8-5: the West's effective Chinese shares and the allied nodes' upstream (FIX-078)

FIX-078 was written in this reading at 00:47, before any run (text in docs/reorg/FIX_LOG.md).

**Row by row** (params notes and derivations.csv):

| input | china_share as defined | node rows | double count? |
|---|---|---|---|
| gallium | 0.3/0.7/0.98, "ultimate-origin reading" over the 18% direct share (RGA re-derivation) | JP 0.27 x 0.40, EU 0.30 x 0.30 | yes (GA flagged it) |
| germanium | 0.23/0.4/0.9, upper range "embedded and upstream (Belgian and Canadian refiners)" | JP 0.10 x 0.30 | yes, small |
| InP | 0.1/0.4/0.95, "sub-tier included"; China refines 69% of world indium | JP 0.8 x 0.2 | yes |
| Faraday | 0/0.6/0.95, terbium 100% Chinese counted in | JP 0.6 x 0.7 (terbium again) | yes |
| tungsten | 0.1/0.4/0.95, "chip-grade effective share" against 26% of US imports | JP 0.5 x 0.85 | yes, largest |
| hf, battery, electronics | direct shares (imports from China) | JP hf, KR battery, SEA electronics | no |
| dy_magnet | origin_share by maker, "not the Dy/Tb in them: that is node.<n>.dy_magnet.upstream" | JP, EU | no |

**Fix.** `model.subtier_shares: net` (`core.subtier_rows`, called by `west.simulate` and `bwest.simulate`; inputs in
`west.effective_shares`): with the nodes read (west_nodes, west_mode sites), E = D + (1 - D) k, so D = max(0, (E - k)/(1 - k)), and
where k > E the nodes' upstream is scaled by E/k. A full cascading cut removes E, as the rows state. Variant `subtier_additive`.

**Measured:** immaterial. M, TC 10.0 -> 10.1 at 16q; the West's mean delay under TC 0.92 -> 0.91 at 16q, 0.66 -> 0.69 at 28q; M, R4
West mean 3.29 both; R2w 0.44 -> 0.41. These inputs rarely bind the West's sites. The right long-run fix is still FE8's: re-derive the
five rows as direct shares, once the refiners' feed shares are measured (Japan MOF, Comext, company disclosures).

## FE8-2: how a range becomes a distribution

Measured with the sampler's draws re-mapped from the same quantiles (scratch `mt2/work/fam.py`), against the MT2 default at the time
(10.1 [3.3, 17.6] at 16q, 28.3 at 28q):

| rule | rows | M, TC 16q | 28q | M-full 16q mean / 28q mean |
|---|---|---|---|---|
| default (PERT off the midpoint, uniform at it) | - | 10.1 | 28.3 | 0.3 / 2.1 |
| cut_start_q uniform | 1 | 10.2 | 28.4 | 0.3 / 2.1 |
| PERT at the midpoint too | 119 read rows | 10.1 | 28.8 | 0.3 / 2.2 |
| log-PERT for ratio-scale rows > 10x (low > 0, high > 1) | 101 read rows | 11.1 [3.9, 18.3] | 29.5 | 0.8 / 2.7 |
| event-probability rows held at their centrals | 9 rows | 10.0 | 28.3 | 0.3 / 2.1 |

**`scenario.cut_start_q` (FIX-079, default).** The row's note says its range was widened so that rounding gives each start quarter
from 2027Q1 to 2028Q2 equal weight. That was written when every range was drawn uniform; decision 6 made it PERT without anyone
deciding that for this row (6.6% to 31% per quarter). Now `stochastic.uniform` is read under `model.cut_start_draw: uniform`
(variant `cut_start_pert`), which gives 1/6 each (tested). Its draws differ, so `phase2.robustness` refuses such a spec: its check now
covers every sampling argument after the family, and any family rule other than draws_uniform. I measured the effect before writing
the FIX entry, and the entry says so.

**One family for judged rows; log scale for wide ones (recommendation (b), not defaults tonight, per the lead).** Implemented as
variants `draws_midpoint_pert` (`model.midpoint: pert`) and `draws_log_wide` (`model.wide_scale: log`), through one function
`core.judged`. The principled rule is: PERT with its mode at the central for every judged row, whatever the central's position; on the
log scale for strictly positive ratio-scale rows spanning more than an order of magnitude (counts, lags, multipliers, cover scales);
shares and probabilities stay on their own scale. Tonight's default keeps decision 6. Both variants change the draws, so they run on
their own (`--set model.midpoint=pert` / `model.wide_scale=log`), not as robustness specs. Making them specs needs the robustness
step's second draw (`X_u`, now only for draws_uniform) generalised to any family rule; that is next phase. **The log scale is the
largest distribution effect found: +1.0 month at 16q.** It belongs to Quinn as a change to decision 6.

*Card text:* "A range whose central is its midpoint is drawn uniform, any other PERT on the quantity's own scale. Drawing the 101
ratio-scale ranges that span more than tenfold on the log scale, so that the stated central is the typical value, raises the
16-quarter delay by about one month; drawing midpoint ranges PERT as well changes it by under half a month."

**Event probabilities (FE8-7; recommendation (d)).** Marginally P(event) = E[probability row], not its central: fill_prob acts as
0.20 against 0.12, JP solo_prob as 0.145, fold.prob as 0.48. Holding all nine probability rows at their centrals changes nothing
material (M-fold 9.5 -> 9.6 at 16q). Report the effective probability, (lo + 4c + hi)/6, beside each event row in the parameter
register. Where a derivation meant its central as the event probability (check `nonfab.licensed.fill_prob` first), re-derive the
row so that its mean is the intended value. No model change.

**Widening is not neutral (FE8-2, 4th bullet).** This is real: with PERT, a widen-only union moves the mean toward the side that
widened. It is a CONVENTIONS question (union against mixture pooling) for Quinn, not a code change.

## FE8-4: compositions and same-fact rows

**Bonder shares.** Verified (`china.vendors`: rescaled where the four drawn shares sum above 1, about 40% of draws). Holding the four
at their centrals (sum 0.9) changes nothing (M, TC 10.3 -> 10.3; M-full 28q mean 2.2 -> 2.1): the bonders do not bind in the lead
pairs. **(c)**: draw the four shares and the uncut remainder as a Dirichlet, with means at the PERT means and a concentration
fitted to the rows' average variance (gamma quantiles from each row's stream; the remainder needs a stream of its own, a new
`hbm.bond.share_rest_u` row). Next phase.

**`conv.life_econ_q` vs `west.hw_life_q`: not the same quantity.** The first is the centre of a logistic economic-retirement curve for
a chip-constrained China's accelerators (Q4 handoff, read under `retire_mode: split`). The second is the West's fixed service life,
"the mirror of 1/conv.rho", from Western depreciation policies. They share a common cause, technology obsolescence, but differ by
design: China keeps chips longer under scarcity. **(d)**: state the independence in the card. A common factor would need a
judgement of how much of each life is obsolescence; no source gives one. `conv.chip_growth_q` and `west.perf_growth_q` are a better
candidate for a declared correlation (FE8-1(d)), as slices.

## FE8-1: the West's compute per watt on the whole fleet (D250, default now)

**Would an expert call the fleet-wide default wrong? Yes.** `west.perf_growth_q` is measured on accelerators sold (B9-010, H100e
per kW sold). Applying it to the installed fleet makes old Western hardware faster every quarter. China's per-chip gain enters by
cohort. The asymmetry steepens the West's baseline and shortens its months for the same loss, which raises the relative delay. The
embodied form (`west_perf: embodied`, block MT) carries each quarter's net additions at that quarter's efficiency. Its remaining
simplification (retirements are not replaced at the new efficiency) understates the West's baseline growth slightly, which biases the
relative delay down, the conservative direction for the claim. **Adopted (lead):** default embodied, `west_perf_fleet` in the
robustness set (replacing `west_perf_embodied`), chain step `MT2 west perf embodied`, card and brief texts updated.

**Measured** (on the MT2 defaults before D251): M, TC 10.3 -> 9.9 at 16q, 28q 28.4 -> 28.6; the West's mean delay at 16q 0.87 -> 1.30
(P(> 1 month) 0.27 -> 0.31); M-full 16q mean 0.3 -> -0.1.

FE8-1's other points (months as a ratio over a drawn growth rate; decision on a capped mean) are block MT's FE4-1 finding. The
relative-compute co-headline and the sign-disagreement share are in place (D237). Taking the decision rule on the median or on
P(relative loss > threshold) is a plan change for the lead and Quinn; I did not make it.

## FE8-6: Morris and Sobol on the ensemble's distributions (D249, default)

`morris.design: quantile` (`core.quantile_columns`, `core.screen_design`; `phase2.morris`, `phase2.sobol`, `scenarios.morris`,
`scenarios.sobol`). The designs run on [0, 1]. Each column is mapped through its row's own family (`core.family`, as `sample` draws
it). In Sobol, the copula groups are coupled as in `sample`, with the factor as a quantile column and the correlation as the corr
row's value. Each tied row sits at its anchor's quantile in its own range and family. Morris effects are per unit of quantile, which
makes rows comparable. `range` (`--set morris.design=range`) is the rule before. Tests: columns equal `_from_quantile` of their
family; the copula coupling is present; the Sobol tie test checks both designs.

Not done (stated limitation): Sobol still holds every row outside its factor list at central, so ST is a share of a conditional
variance. A "rest" group (SALib `groups`) drawn from the ensemble's distributions is the fix, next phase. The ranked output is still
the mean of months over `sobol_quarters`. Ranking on log relative compute is a one-line change in `phase2.outputs` if the lead wants
it. The screens were not rerun before this change.

## FE7-3: one leak row for an allied lever's tools, parts and servicing (D248, D251)

(Fork B's analysis, ported.) **Verified:** `leak_scope: class` split only the US lever. A mirror lever (`leak:<L>`) applied
`1 - leak x window` to tools, parts and servicing alike, so `ally.leakage.NL` (central 1) gave the Dutch lever no bite at all,
servicing included, for `window_q` (1.3 quarters).

**The record.** The window row is a tool-delivery episode: NXT:2000i+ deliveries from 1 Sep 2023 to 1 Jan 2024 (RS1-001/002, A).
Servicing was not controlled then: the Dutch servicing licence dates from Sept 2024, and servicing has been licensed case by case
with no refusal known (B17-031, B). The one servicing denial on record (US persons, Oct 2022) stopped at once. **Parts (block PL's
customs reading):** Dutch-origin 8486.90 parts into China were 2.45x the pre-control year and Japanese 1.36x (all origins 1.19x),
with no stop after the 2023 or 2024 rules. The only origin whose parts fell was the US (0.48x), a reduced, continuing flow under
denial.

**Rule (china.ally_leak_class, both twins):** `ally_leak_scope: part` (default, D251, the lead on PL's evidence): tools in the
row and window, parts at `scenario.cut_effectiveness.part` for good, servicing in full from the start. `service` (D248): parts in
the window too. `class`: parts and servicing at the class rows. `all`: the rule before. C-A's own licensing row covers all three
under every setting. All four are in the set.

| setting | M, TC 16q [5-95%] | 28q | M-fold 16q | M-full 16q mean |
|---|---|---|---|---|
| all (before D248) | 9.8 [2.4, 17.4] | 28.6 | 9.4 | -0.1 |
| service (D248) | 9.9 [2.4, 17.5] | 28.6 | 9.4 | -0.1 |
| **part (D251)** | **7.1 [0.5, 14.4]** | **22.2** | **6.7** | **-1.1** |
| class | 6.3 [1.4, 13.4] | 20.1 | 5.9 | -0.7 |

Servicing at the class row is worth +0.1 months; the allied parts' permanent leak is worth -2.8 at 16q and -6.4 at 28q. **This is the
night's largest change.** The adjudicator (ADJ1) upheld `part` on a different ground: consistency with the US spares denial under the
same Act (the old window-then-stop rule made allied spares tighter than US spares for 14 of 16 quarters with no evidence), not the
customs reading (no 2023-24 allied control denied spares, so those flows cannot show a denial's leak). The lead rewrote D251's reason.
The card (`model_card.py`) and the brief (`decision_brief.allied_spares_lines`, after the headline table; `BESIDE_SPECS`) now carry
ADJ1's texts: the consistency ground first, the leak of allied spares under a denial stated as unmeasured, the rule before
(`ally_leak_service`) read from the run's robustness draws beside the headline, and the disclosure that the direction was known
before the customs evidence was gathered.

## FE7-8: the AI subfleet's own pre_cut (flag, default unchanged)

(Fork B.) At centrals, the concentration rule already puts the AI subfleet at about 0.87 pre-cut (5-95% 0.59-0.97), so FE7's "drawn
0.1-1 fleet-wide" overstates the problem for the AI subfleet. Flag `pre_cut_ai: conc | row` (`china.pre_cut_ai` in `rest_of`, both
twins). A row of 0.7|0.95|1 gives 9.6 -> 9.6. Forced to about 0 it gives 9.8: the whole range moves the headline by under 0.1, because
scanners are on NL, whose pre_cut is 0. **(d)**: card text: "The AI subfleet's share already without US service is the fleet share
concentrated at the AI fabs (median about 0.87); setting it from the advanced-node rules directly (0.7-1) moves the 16-quarter delay
by under 0.1 months."

## FE6-2/9: domestic tool deliveries carry no levered imported parts (flag, default unchanged)

(Fork B, on CN2's filings: RF and plasma sources 88-100% US, gate valves 99.7% JP, robots 55% JP, MFCs 40% US / 60% JP; Hwatsing
imports 94-99% of electrical, fluid and pneumatic parts; 4-6+ month lead times; ACM stockpiling.) Flag `dom_tool_parts: none |
lever` (`china.dom_kit`, both twins): deliveries times the product over levers of (1 - `<g>.dom_imp.<L>` x that lever's part cut x
w(t)), where w is 0 while the makers' stocks last (`dom_imp.stock_q`) and then ramps down over `dom_imp.loc_q` as they localise.
With CN2-based rows tested in memory (etch, hbm_depo, hbm_tsv: US 0.5|0.88|1, JP 0.3|0.6|1; stock 1|3|6 q; localise 4|12|24 q): +0.1 at
16q; upper bound +0.5. **(c)**: make it the default once the eight rows go through derivations (RCN2-018 to -026, RET-008).
Limitation text until then: "Chinese toolmakers are covered facilities under S. 4281 3(g)(9)(B)(iv), and their RF power, MFCs,
valves and robots are mostly US- and Japan-made, but domestic tool deliveries do not depend on the levers. Carrying those parts on
the US and Japanese levers raises the 16-quarter delay by about 0.1 months at the filings' shares and by at most 0.5 months."

## FE5 items (fork A)

**FE5-1, scanner uptime double count: not a double count; (e).** In the code, the fade (`_groups`, `kept`) scales running tools'
throughput, and the parts layer lowers U only when a failed slot finds no spare; neither touches the other's quantity. By design:
the phase-4 brief told Q1 to record either the failure mode (parts layer) or the drift mode. Q1's `light_source` row says
"Chamber/LNM swaps are discrete and sit in the parts layer" (its high was cut from 0.04 to 0.0175 for that reason). `handling`
prices re-teaching after a swap. `immersion_up` has no part slot. Holding the three rows at 0: 9.6 -> 9.4 at 16q. Card sentence:
"The scanner's uptime drift rows price the downtime from losing the OEM's monitoring, fault library and re-teach support; waiting for
a missing part belongs to the parts layer, and the rows were derived to exclude it."

**FE5-8, a reallocated scanner installed without the OEM: real in principle, nil in effect.** Flag `realloc_install: oem |
unserviced` (`china.realloc_derate`, both twins). Under unserviced, the litho derate is multiplied by one set-up event at the slice's
p, which takes 0.9 to about 0.80 at central p. Effect: M-full 28q mean +0.1. (b) on the merits (S. 4281 defines installation as
servicing, Q8-R1-033); the default is left to the lead. Deviation text if adopted: "model.realloc_install unserviced: a scanner moved
into the AI fabs under a reallocation policy is installed, calibrated and matched without the OEM (one set-up event of the scanner
table); process tools keep the row. The rule since phase 4 is the variant realloc_oem."

**FE5-9, gallium exposure x origin: feasible, (c).** `SPLIT_SHARES` gains gallium (flag `gallium_share: joint | split`, variant
`gallium_split`). It needs `west.gallium.exposure` and `.origin_share` through derivations. Adding origin_share changes gallium even
under joint (west_stock_dep and sites mode read any origin_share row), so the rows and the flag must enter in one step. It interacts
with FIX-078: once split, gallium leaves `west.effective_shares`.

## AR8b

- **M1:** `retal_depth_increment` is in the set (D247).
- **M2** (core.unread_rows): `conv.chip_growth_tool_share` is unread unless chip_growth_cut or chip_growth_hbm logic. The set-up
  rows' `.dev` is unread under setup_mode event. `etch.esc.lever` is unread under esc_follow_vendors with the etch group split by
  vendor. The cells row is unread under tc_cells shared; unread wins over tied, and the test is updated.
- **M3:** a flag comment in configs/toy.yaml and an addendum in D240: the chucks follow their vendors only under tool_vendors share.

## Resist companion label

`S4281+JPresist` and the three `M+JPresist` labels now read: "S. 4281 plus Japanese ArF photoresist to covered facilities (within
the text's reach under 3(c)(3)(C) and 3(g)(3); implementation contested; not in the headline)". `JPresist-alone` keeps "NOT IN BILL
TEXT". `tests/test_model.py` is updated.

## Files changed (repo working tree; nothing committed)

- model: `core.py` (drift copula, `_cdf`, `row_family`, `subtier_rows`, `judged`, log-PERT, `quantile_columns`, `screen_design`,
  `sampling_args`' sixth element `uniform`, unread rules), `china.py` (drift_rate; ally_leak_class with part; pre_cut_ai; dom_kit;
  realloc_derate), `bchina.py` (twins), `west.py` and `bwest.py` (subtier_rows), `phase2.py` (screens' quantile design; robustness
  draws check), `scenarios.py` (screens).
- configs: `toy.yaml` (defaults drift_draws copula, drift_corr, subtier_shares net, effective_shares, cut_start_draw uniform,
  stochastic.uniform, midpoint, wide_scale, ally_leak_scope part, west_perf embodied, morris.design quantile, flags pre_cut_ai,
  dom_tool_parts, realloc_install, gallium_share; variants; chain anchors and steps; specs; labels), `smic.yaml`, `ymtc.yaml`,
  `phase8b_changes.yaml`.
- pipeline: `validation/calibrated.py` (draw cache key), `reports/decision_brief.py` (beside texts), `reports/model_card.py`
  (West perf text).
- analysis_plan: `analysis_plan.yaml` (specs), `deviations.yaml` (D246-D251, D240 addendum). docs: `reorg/FIX_LOG.md` (FIX-078,
  FIX-079), this reading. `validation/robustness/spec_classes.csv` regenerated.
- tests: new `test_mt2_methods.py` (17), `test_mt2_leak_precut.py`, `test_mt2_fe5.py`; updated `test_phase8b_chain.py`,
  `test_phase8_stb.py`, `test_phase8b_svc.py`, `test_model.py`, `test_mt_methods.py`, `test_screens_ms.py`, `test_cert.py`.
