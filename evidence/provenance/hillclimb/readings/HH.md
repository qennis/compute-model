# Hill-climb, block HH: making hbm.headroom elicitable (design study)

Brief: hbm.headroom ranks 3rd by value of information (0.108, canonical run p6-5968ca649b21) but questionnaires 7 to 9 skip it as not
observable. This is a design study: no model, config, parameter or test change. Scratch scripts (outside the repository):
`scratchpad/hh/voi_hh.py` (value of information of candidate quantities on the canonical run's draws, with the module's own estimator),
`floor_boost.py` (noise floors for the boosting check), `dist_hh.py` and `opt_a.py` (the distributions, 400,000 PERT draws).

## 1. What the rows are, and the quantity that pins them

**The code.** `model/china.py` `_groups` (and `model/bchina.py` line 761, the same expression) sets each HBM step's per-tool
throughput so that its capacity at t=0 (2027Q1) is `<step>.headroom x hbm.headroom x conv.cap0 x (d y_L h / y_H)`, i.e. in chips'
worth (`_chain_output`: HBM throughput per chip h / y_H) `hbm.headroom x <step>.headroom x cap0 x d x y_L`. The logic side's
scanner capacity is `litho.headroom x cap0 = cap0` (a unit choice). The conversion rows are all 1. The five steps (hbm_tsv, hbm_depo,
hbm_bond, hbm_thin, hbm_metro) each have a multiplier of 0.6 | 1 | 1.8, PERT, drawn independently. None of the six rows is in a copula
group: the "common factor" is hbm.headroom itself, which multiplies all five. `_bottleneck` (default `min`) takes the chain's
output as the smallest step, plus memory from outside the domestic chain under `memory_tiers` (imported HBM, capacity-tier memory).
hbm.growth_q then grows the whole chain from t=0.

So at t=0 the only thing the baseline sees is

  **B = hbm.headroom x min over the five steps of <step>.headroom**,

the domestic HBM chain's capacity at its tightest back-end step, in AI accelerators' worth, over the accelerators that SMIC's AI
lines' scanners can expose. The other steps' levels matter only under a cut: a cut on step i bites when it takes that step's capacity
below the chain's output, so what matters is each step's slack over the tightest, `<step>.headroom / min <step>.headroom`.

**What an expert or a record can state.** B, not hbm.headroom. hbm.headroom alone is "the chain's capacity if every step had a
multiplier of 1": no step has a scale of its own, so no record or answer names it. Each step's own capacity over need,
`hbm.headroom x <step>.headroom`, is a real quantity, but nobody has stated one (Q7 handoff section 4: "No source says which step is
tightest"; the multipliers are grade D placeholders).

**The mapping, made exact** (from campaign c9's two rejected packets, verdicts 9f8dfbe9 and 39e1aa87). Both were rejected on
definition fit, not on the number: 2026 annual ratios (SemiAnalysis 0.06, Epoch 0.16) understate the 2027Q1 quantity. A statement
pins B only if it is:
- **dated at 2027Q1** (t=0), a quarterly rate at that date, not a 2026 annual figure. CXMT's HBM wafer starts rise about 16% a quarter
  on the SemiAnalysis path (hbm.growth_q's own source), so a 2026 average sits well below the 2027Q1 rate;
- **the whole domestic chain** (CXMT, XMC, Tongfu and any other Chinese line), not Huawei's share of it;
- **domestic HBM only**: imported and stockpiled HBM are counted apart (`memory_tiers`: mem.import_stock_q, mem.import_flow);
- **capacity, not output held down by something else**: the numerator is what the chain could ship running flat out, the
  denominator is what SMIC's AI lines' scanners could expose (cap0), not Ascend output, which memory itself holds down;
- **in accelerators' worth**: stacks a quarter over the stacks one accelerator carries (the model's h, 1 by normalisation). Experts
  can give stacks per accelerator by product (910C eight stacks; 950DT four), so the question states "accelerator's worth" and lets
  them convert;
- **at the tightest stage, with a stated caveat**: the model has no HBM front end (DRAM wafers allocated to HBM, front-end yield). Q7's
  section 0.3 says the front end may bind. The model's baseline then needs the chain's output capacity whatever limits it, which is
  what an expert will naturally give. A cut, though, acts on the back-end tools: if the front end binds, the back end has slack the
  model does not see, and a cut bites earlier in the model than it would. This is a structural limitation of the model and not of the
  question. The question therefore asks the chain's capacity, and a follow-up note (unscored) asks which stage limits it.

## 2. The options

Value of information below is the ranking's own measure (`pipeline.validation.voi`): the mean over the two compound decisions of the
share of EVPI removed, counted above the permutation floor. It is computed on the canonical run's 1,000 lead-slice draws, with the
module's functions (cross-fitted additive splines; floors claims 0.059, policy 0.025). hbm.headroom reproduces its published score
exactly (0.1082). All of its value is in the policy choice (policy share 0.216, claims 0.0002), almost all of it in one decision:
enact S. 4281 at 16 quarters (M-full, TC), whose expected relative delay is near 0.

| quantity learned | voi_score | policy share | claims share |
|---|---|---|---|
| hbm.headroom (today's row) | **0.108** | 0.216 | 0.000 |
| B = hbm.headroom x min step | **0.104** | 0.207 | 0.000 |
| all six rows together (additive) | 0.106 | 0.213 | 0.001 |
| hbm.headroom and min step together | 0.102 | 0.204 | 0.001 |
| the five step products together | 0.125 | 0.250 | 0.000 |
| one step product, hbm.headroom x <step> | 0.087 (metro) to 0.130 (thin) | 0.17-0.26 | 0.000-0.003 |
| min step alone | 0 (below floor) | 0.004 | 0.002 |
| each step multiplier alone | 0 (bond, depo, metro, tsv); 0.039 (thin) | 0.009-0.078 | |
| B over logic's own tightest group, B / min(1, etch.headroom, track.headroom) | 0.133 | 0.266 | 0.002 |
| B with hbm.growth_q | 0.127 | 0.255 | 0.000 |

Readings:
- **B carries the whole value.** Learning B is worth what learning hbm.headroom is (0.104 against 0.108). Learning all six rows adds
  nothing the additive estimator can see (0.106). The gap is within the estimator's noise (the policy floor alone is 0.025).
- B is 91% hbm.headroom by variance: var(log hbm.headroom) is 91% of var(log B), and corr(hbm.headroom, B) is 0.94. The multipliers'
  minimum is narrow (5-95%: 0.66-1.02).
- **Interactions.** Gradient boosting gives larger numbers (six rows 0.370, B 0.268, hbm.headroom 0.252). These are at or under
  boosting's own permutation floors (10 permutations: one column claims 0.172 and policy 0.337; six columns claims 0.178 and policy
  0.464), so no interaction is detectable on 1,000 draws.
- The ratio to the logic chain's own tightest group scores higher (0.133), since the decision turns on whether HBM or logic binds.
  But etch.headroom is its own target (T26) and track has its own row. Anchoring the question on scanner capacity keeps the two
  questions separable, and the model combines them.
- The date matters, not the growth: B and hbm.growth_q are separable (together 0.127). A 2027Q1 question keeps them apart, which is
  c9's lesson.

**The distributions** (400,000 PERT draws, the canonical sampler's rule; canonical run's 1,000 draws in brackets):

| | p1 | p5 | p25 | p50 | p75 | p95 | p99 | mean | P(< 1) |
|---|---|---|---|---|---|---|---|---|---|
| hbm.headroom | 0.218 | 0.296 | 0.486 | 0.670 | 0.877 | 1.161 | 1.323 | 0.692 | 0.860 |
| one step product | 0.205 | 0.289 | 0.491 | 0.691 | 0.936 | 1.344 | 1.647 | 0.737 | 0.799 |
| min of the five multipliers | 0.631 | 0.663 | 0.738 | 0.809 | 0.890 | 1.020 | 1.116 | 0.821 | |
| **B** | 0.171 | 0.234 | 0.390 | 0.543 | 0.718 | 0.986 | 1.179 | 0.568 | 0.955 |
| B, canonical draws | [0.173] | [0.234] | [0.398] | [0.548] | [0.745] | [1.022] | [1.222] | [0.579] | [0.943] |

Each step binds in about a fifth of the draws (0.18-0.22).

### (a) Elicit B and back hbm.headroom out of it, draw by draw (an own row for B)

**The structure.** A new row, hbm.backend_headroom (B), replaces hbm.headroom as the chain's scale. Each step's capacity is
`B x <step>.headroom / min <step>.headroom`: the tightest step sits at B, the others at their slack over it. Per draw this is
hbm.headroom = B / min step, which is the brief's back-out. It is CS's and SO's pattern, a product replaced by the observable
quantity itself, applied to a minimum.
- The step multipliers keep their rows and values, but only their ratios are read. Their notes say so: "this step's capacity over
  the tightest step's".
- hbm.headroom stays, read only under the old rule.

**The row's values.** D-HC-27's rule is the old product's 5th, 50th and 95th percentiles and its mean. D-HC-32 E7 adds that no
quantile may fall inside the old product's, and the range rule forbids narrowing. A PERT fitted to B's quantiles and mean is
0.133 | 0.462 | 1.423: 5-95% 0.234-0.986, mean 0.568, exact at those points, but thinner at the 1st and 99th (0.177, 1.140 against
0.171, 1.180). Widened outward to **0.12 | 0.44 | 1.6** (the high end is hbm.headroom's own):

| | p0.1 | p1 | p5 | p25 | p50 | p75 | p95 | p99 | p99.9 | mean |
|---|---|---|---|---|---|---|---|---|---|---|
| old B | 0.130 | 0.170 | 0.234 | 0.391 | 0.543 | 0.719 | 0.988 | 1.180 | 1.400 | 0.568 |
| row 0.12 / 0.44 / 1.6 | 0.131 | 0.160 | 0.216 | 0.377 | 0.549 | 0.754 | 1.058 | 1.245 | 1.399 | 0.581 |

Every quantile is at or outside the old product's, except p0.1 (0.131 against 0.130, equal at this precision). The median moves
+1% and the mean +2%. P(B < 1) is 0.955 before and 0.927 after (the wider top), so HBM binds at baseline in about the same share of draws.

**The joint distribution.**
- Each step's own capacity: old 5/50/95% 0.289 / 0.693 / 1.348, new 0.272 / 0.687 / 1.424, slightly wider.
- The implied hbm.headroom: 0.269 / 0.664 / 1.275 against 0.295 / 0.671 / 1.163.
- One dependence is dropped. Today B and the steps' spread (max over min) are correlated at -0.22, since a draw with one low
  multiplier has a low B. Under (a) they are independent (0.00). That is the only structural difference. It is what "B is the stated
  quantity" means, and no record says the spread and the level move together.

**Value of information.** The row would carry B's value, about 0.104 (0.108 now; the gap is noise). The step multipliers' own values
stay at or near zero, as now. hbm.headroom becomes an unread row and scores 0 (block MS's rule), so the ranking shows one HBM-capacity
row, as now.

**The work.** About block CS's size:
- A flag `model.hbm_headroom: binding` (default) with the variant `hbm_headroom_common` (the rule before), in the robustness set.
- The change itself, in `china._groups` and `bchina` (one expression each: the scale for an HBM group is B / min over the chain's
  step rows). The groups loop must see all five step rows, which `p` already holds.
- The new row through derivations.csv (judgement, grade C, hbm.headroom's evidence and c9's two rejected packets in its reason).
- Deviations (structure; robustness set; new plan sha256), a chain step, `configs/phase8b_changes.yaml`.
- Tests: binding with B set to hbm.headroom x min step reproduces common bit for bit; batch equals per-draw; a doubled B moves only
  the HBM groups.
- The questionnaire: drop hbm.headroom's not_observable entry and add the target below. Its current_range is the new row's
  low | central | high, so tests/test_questionnaire_ranges.py holds unchanged.
- An expected snapshot change.

**The risk.** Low:
- the baseline's binding quantity keeps its distribution;
- the old rule stays a named variant;
- the decision pairs' mean outcomes should move little, since B's mean moves 2% and the dropped dependence is weak. The canonical run
  is the reading that counts.

One honest cost: the step multipliers lose their level and keep only their ratios. Under today's rule they had no observable level
either.

### (b) Five own rows, one per step (each the old product's distribution)

**Fitted rows.** Each step's product hbm.headroom x <step>.headroom has 5/50/95% 0.289 / 0.691 / 1.344, mean 0.737. A PERT fitted to
these is 0.184 | 0.540 | 2.076, which reproduces them (loss 2e-7; 1% 0.224 against 0.205, so the low end would need widening as in
D-HC-32 E7).

**Without the common factor** (five independent rows), the chain's minimum collapses:
- B's 5/50/95% become 0.224 / 0.374 / 0.647 (mean 0.397) against 0.234 / 0.543 / 0.986;
- P(B < 1) rises from 0.955 to 0.9996.

That is a new belief, "HBM almost always binds and is a third tighter", that no evidence supports. Today's common factor makes the
five products partly comonotonic (Spearman 0.78, log correlation 0.80): learning one step tells you most of the others. Dropping it
narrows the binding quantity and shifts it, which the range rule forbids.

**With the common factor kept** (a Gaussian copula on the five rows, correlation 0.80, matching the products' rank correlation), B
returns to 0.243 / 0.520 / 1.092, mean 0.574 (P < 1 0.920): close, but wider at the top. The copula needs a new
`stochastic.common` group with a factor row and a correlation row. Under the value-of-information rules this is where (b) fails:
- If the group is held fixed (the plan's `conditional_on_factor`, as china_soften is), the factor carries the signal. The factor is
  structural (`sample.*`), so the learnable ranking loses it. The members keep only their idiosyncratic parts, worth what the
  multipliers are now (0 to 0.039).
- If the group is not held fixed, each member scores on its own (0.087 to 0.130 from the table above), and one uncertainty fills five
  places in the ranking and the questionnaire.

**Elicitation.** Five questions on per-step capacities that no record states and that experts are least likely to know: "no source
says which step is tightest".

**Work and risk.** The most work (five rows, a copula group, two sampler rows, five targets or a combined one, deviations, tests). The
highest risk: a shifted belief without the copula, a hidden or five-fold-counted value with it.

### (c) Keep the rows and ask about B, with a stated mapping

**The structure.** No model change. The target asks for B (the question below), and its answers update hbm.headroom offline: fit
hbm.headroom's range so that hbm.headroom x min step reproduces the elicited B, a deconvolution against the multipliers' minimum.
- **Value of information:** unchanged (0.108 on hbm.headroom; learning B is worth the same, 0.104).
- **The work:** small for the questionnaire, but it needs machinery. The target's current_range would be B's (0.234 / 0.543 /
  0.986 or the row-format 0.12 / 0.44 / 1.6), not hbm.headroom's, so tests/test_questionnaire_ranges.py fails unless targets gain a
  tested `maps_to`/`via` field. The answer's use also needs a tested deconvolution step in the elicitation pipeline, which exists for
  no other target.

**The risk.** Medium:
- **The deconvolution fails for a confident answer.** The minimum of the multipliers spans 0.66-1.02 (a factor 1.54 between its 5th
  and 95th percentiles). An aggregated expert answer whose 95th over 5th is under about 1.5 cannot be reproduced by any hbm.headroom
  without narrowing the five placeholder multipliers, which no evidence supports. Today's B spans a factor of 4.2, but a calibrated
  panel can well be narrower.
- The not_observable entry would still be true of the row the model reads. That is the reason questionnaires 7-9 skipped it, and the
  reason CS and SO chose own rows over mappings.

## 3. Recommendation

**Option (a): an own row for the binding product, hbm.backend_headroom 0.12 | 0.44 | 1.6, under a flag `model.hbm_headroom: binding`,
with today's rule kept as the variant hbm_headroom_common in the robustness set.**

Why:
- **It keeps all the value.** B carries all the value of information that hbm.headroom has (0.104 against 0.108; all six rows
  together 0.106). Learning B loses nothing measurable against learning every row.
- **It is the observable quantity.** B is what an expert or a record can state: China's HBM capacity in accelerators' worth at
  2027Q1 over SMIC's scanner-limited AI output. The model's baseline sees nothing else.
- **It keeps the belief.** (a) keeps the joint distribution: every quantile of B at or outside the old product's, mean +2%, P(binding)
  0.955 to 0.927. The only dependence dropped (B with the steps' spread, -0.22) is one no record supports.
- **It keeps the value learnable and counted once.** (b) either shifts the belief (B's median 0.54 to 0.37 without a copula) or, with
  the copula, moves the value into a structural factor or counts it five times.
- **It is the precedent.** (c) leaves a non-observable row in the model, needs new machinery (a mapped target and a deconvolution), and
  cannot absorb a confident panel. (a) is the precedent CS and SO set, with the same size of work and tests.

This is a structural change (a deviation) for the lead to schedule as a block. Nothing is changed here.

### The elicitation question (for questionnaire.yaml, the recommended row)

```yaml
  - id: T64
    kind: target
    module: equipment
    parameter: hbm.backend_headroom
    question: >-
      China's AI accelerators (Huawei Ascend and others) need high-bandwidth memory (HBM) stacks, which Chinese makers (CXMT, XMC and
      their packaging partners such as Tongfu) are building up: DRAM wafers are made, then through-silicon vias are etched, wafers are
      thinned, dies are stacked and bonded, and stacks are tested. Consider the rate in the first quarter of 2027, just before the
      controls in the scenario take effect. Take (1) the number of AI accelerators a quarter that SMIC's AI-chip lines could make if
      their lithography scanners ran flat out, and (2) the number of those accelerators that Chinese-made HBM could supply a quarter,
      if China's domestic HBM lines ran flat out at whichever stage limits them, counting each accelerator's full complement of
      stacks (for example, eight stacks for a 910C). Leave out imported and stockpiled foreign HBM. What is (2) divided by (1)? 1 means
      domestic HBM could supply exactly every accelerator the scanners allow, 0.5 half of them, 1.2 a fifth more than needed.
    unit: domestic HBM capacity over AI-logic scanner capacity, both in accelerators a quarter (ratio)
    scale: log
    current_range: [0.12, 0.44, 1.6]
```

Notes for the selector, as comments on the target:
- The row's 5/50/95% are 0.22 / 0.55 / 1.06. The canonical run's draws of today's product, hbm.headroom x min step, are 0.234 /
  0.548 / 1.022.
- Unscored follow-up for the record: "Which stage limits (2): DRAM wafers allocated to HBM, front-end yield, or a back-end step
  (TSV etch, deposition, bonding, thinning, test)?" A front-end answer flags the model's limitation in section 1 (a cut on back-end
  tools bites earlier in the model than in fact).
- c9's two packets (0.06 and 0.16, 2026 annual) are the kind of figure this question must not be answered with: they are dated 2026,
  cover Huawei's share, and count output held down by memory. The question's wording excludes each.

**For the lead.** If (a) is scheduled:
- take the next deviation ids;
- give the chain step "hbm binding headroom" with old_rows hbm.headroom;
- update the questionnaire's not_observable entry for hbm.headroom (read only under hbm_headroom_common);
- fix pipeline/evidence/research_lists.py lines 579-584, which name hbm.headroom for the Q7 interview items.

Until then T64 cannot be added, because its parameter does not exist.
